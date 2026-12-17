"""Frozen scorer for the 2027 prospective test of V6-H (registration draft
docs/prereg_v5_prospective_DRAFT_2026-12-15.md, redesign r2). Implements, and only implements:

  Truth   CEA Kandy hourly PM2.5 (local time), stamps floored to the hour; values <= 0 dropped; runs of >= 6 identical consecutive hourly values
          dropped (stuck readings); a day is valid with >= 18 valid hours; a month counts with >= 8 valid days.
  P1      within-month error e = (a_model - a_obs)^2, a = log(daily mean) - mean over the calendar month of log(daily
          mean); statistic = mean over valid days in counting months of e(V6-H) - e(blend); 95 % cluster-robust t
          interval, months as clusters, G-1 df; month-block bootstrap (4,000) reported beside it.
          Margin D = 0.10 x mean e(blend). better: hi < 0; non-inferior: hi < D; worse: lo > D; else inconclusive.
  Blend   geometric mean of window-mean-normalised CAMS EAC4 and GEOS-CF daily means.
  D1      per counting month with >= 5 valid days: mean diurnal profile (24 local hours) of model and truth on valid
          days, each normalised to mean 1; profile error = mean over hours of (log model - log truth)^2. Statistic =
          mean over months of profile error(V6-H) - profile error(V5); cluster-t over months. Supported: hi < 0.
  Holm    over P1 (one-sided against D: p for hi < D) and D1 (p for hi < 0), reported beside the interval verdicts.

Modes
  --parity   2019-2023 from stored series (V6-H r2 reference predictions, V5 seed mean, stored grids): the values
             quoted in the registration's "expected" section. Allowed any time.
  --score    the 2027 window. Refuses unless frozen_v6h/REGISTERED.json exists (written after lodging, holding the
             OSF DOI) and the frozen manifest sha matches.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "scripts"))
import v5_corrected_rebuild as V  # noqa: E402  (cea_hourly, to_local, GRIDS, EXP)

FROZEN = V.EXP / "frozen_v6h"
MANIFEST_SHA = "eb00307345d3c86f0aee83ad90282d2dde6e05099371b9d2cbc5caca9f67ef33"  # r3 (2026-12-17, review F1)
WINDOW_2027 = ("2027-01-01", "2027-12-31")
NBOOT, SEED, MARGIN = 4000, 20261215, 0.10


# ---------- truth ----------
def truth_hourly(h: pd.Series, stuck: bool = True) -> pd.Series:
    # stamps are floored to the hour first (CEA sends hh:00:01, hh:29:59, hh:59:59; audit 2026-12-16, defect fixed
    # before lodging: without this the grid below dropped every off-hour stamp)
    h = h[h > 0]
    h = h.groupby(h.index.floor("h")).mean().sort_index()
    if stuck:
        full = h.asfreq("h")
        run = (full != full.shift()).cumsum()
        size = full.groupby(run).transform("size")
        bad = (size >= 6) & full.notna()
        h = full[~bad].dropna()
    return h


def daily(s: pd.Series, min_h=18) -> pd.Series:
    g = s.groupby(s.index.floor("D")).agg(["mean", "size"])
    return g[g["size"] >= min_h]["mean"]


def counting_days(od: pd.Series, min_days=8) -> pd.Series:
    ym = od.index.to_period("M")
    n = od.groupby(ym).transform("size")
    return od[n >= min_days]


# ---------- statistics ----------
def cluster_t(d: pd.Series, grp) -> dict:
    d = pd.Series(np.asarray(d, float), index=np.asarray(grp))
    g = d.groupby(level=0); sums, cnt = g.sum(), g.size(); G = len(sums)
    est = d.mean()
    res = sums - cnt * est
    se = np.sqrt(G / (G - 1) * (res ** 2).sum()) / cnt.sum()
    tq = stats.t.ppf(0.975, G - 1)
    rng = np.random.default_rng(SEED); keys = sums.index.to_numpy()
    bs = [sums[p].sum() / cnt[p].sum() for p in (rng.choice(keys, G) for _ in range(NBOOT))]
    return {"est": float(est), "lo": float(est - tq * se), "hi": float(est + tq * se), "se": float(se), "G": int(G),
            "df": int(G - 1), "boot": [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))], "n": int(len(d))}


def p_upper_below(r: dict, bound: float) -> float:
    """one-sided p for H0: mean >= bound against mean < bound."""
    t = (r["est"] - bound) / r["se"]
    return float(stats.t.cdf(t, r["df"]))


def wm_anom(x: pd.Series) -> pd.Series:
    lx = np.log(x); return lx - lx.groupby(x.index.to_period("M")).transform("mean")


def p1(model_d, blend_d, od) -> dict:
    J = pd.concat([model_d.rename("m"), blend_d.rename("b"), od.rename("o")], axis=1).dropna()
    J = J[(J > 0).all(axis=1)]
    J = J[J.o.groupby(J.index.to_period("M")).transform("size") >= 8]
    em = (wm_anom(J.m) - wm_anom(J.o)) ** 2; eb = (wm_anom(J.b) - wm_anom(J.o)) ** 2
    r = cluster_t(em - eb, J.index.to_period("M").astype(str))
    D = MARGIN * float(eb.mean())
    r.update(blend_err=float(eb.mean()), model_err=float(em.mean()), margin=D, p_vs_margin=p_upper_below(r, D))
    r["verdict"] = ("better" if r["hi"] < 0 else "non-inferior" if r["hi"] < D else
                    "worse" if r["lo"] > D else "inconclusive")
    return r


def profile_err(mh: pd.Series, oh: pd.Series, od: pd.Series) -> pd.Series:
    """per month: mean over 24 h of (log m - log o)^2 of mean-1 profiles on valid days."""
    valid = set(od.index)
    J = pd.concat([mh.rename("m"), oh.rename("o")], axis=1).dropna()
    J = J[(J > 0).all(axis=1) & J.index.floor("D").isin(valid)]
    out = {}
    for ym, g in J.groupby(J.index.to_period("M")):
        if g.index.floor("D").nunique() < 5:
            continue
        pr = g.groupby(g.index.hour).mean()
        if len(pr) < 24:
            continue
        m, o = pr.m / pr.m.mean(), pr.o / pr.o.mean()
        out[str(ym)] = float(np.mean((np.log(m) - np.log(o)) ** 2))
    return pd.Series(out)


def nm_ratio(h: pd.Series, od) -> float:
    h = h[h.index.floor("D").isin(set(od.index))]
    pr = h.groupby(h.index.hour).mean()
    return float(pr.loc[0:4].mean() / pr.loc[12:15].mean())


def d1(v6h_h, v5_h, oh, od) -> dict:
    a, b = profile_err(v6h_h, oh, od), profile_err(v5_h, oh, od)
    J = pd.concat([a.rename("a"), b.rename("b")], axis=1).dropna()
    d = J.a - J.b
    G = len(d); est = float(d.mean()); se = float(d.std(ddof=1) / np.sqrt(G)); tq = stats.t.ppf(0.975, G - 1)
    r = {"est": est, "lo": est - tq * se, "hi": est + tq * se, "se": se, "G": G, "df": G - 1,
         "v6h_profile_err": float(J.a.mean()), "v5_profile_err": float(J.b.mean())}
    r["p_below_0"] = p_upper_below(r, 0.0)
    r["verdict"] = "supported" if r["hi"] < 0 else "not supported"
    r["night_midday"] = {"truth": nm_ratio(oh, od), "v6h": nm_ratio(v6h_h, od), "v5": nm_ratio(v5_h, od)}
    return r


def holm(ps: dict) -> dict:
    items = sorted(ps.items(), key=lambda kv: kv[1]); m = len(items); out, run = {}, 0.0
    for i, (k, p) in enumerate(items):
        run = max(run, min(1.0, (m - i) * p)); out[k] = run
    return out


MIN_DAYS, MIN_MONTHS = 120, 8


def score(v6h_h, v5_h, blend_d, oh_raw, win, stuck=True) -> dict:
    a, b = pd.Timestamp(win[0]), pd.Timestamp(win[1]) + pd.Timedelta(hours=23)
    sl = lambda s: s[(s.index >= a) & (s.index <= b)]
    oh = truth_hourly(sl(oh_raw), stuck)
    od = counting_days(daily(oh))
    n_d, n_m = int(len(od)), int(od.index.to_period("M").nunique())
    if n_d < MIN_DAYS or n_m < MIN_MONTHS:                         # review F2 (2026-12-17): registered minimum data
        return {"window": list(win), "valid_days": n_d, "months": n_m, "status": "NOT SCORABLE",
                "rule": f">= {MIN_DAYS} valid days in >= {MIN_MONTHS} months (a month counts with >= 8 valid days)"}
    res = {"window": list(win), "valid_days": n_d, "months": n_m, "status": "scored",
           "P1": p1(daily(sl(v6h_h)), sl(blend_d), od), "D1": d1(sl(v6h_h), sl(v5_h), oh, od)}
    res["holm"] = holm({"P1": res["P1"]["p_vs_margin"], "D1": res["D1"]["p_below_0"]})
    res["P1_vs_V5_wm"] = p1(daily(sl(v6h_h)), daily(sl(v5_h)), od)["est"]
    return res


# ---------- inputs ----------
def load_series(p: Path, col="mid") -> pd.Series:
    S = pd.read_parquet(p); S["t"] = pd.to_datetime(S.t, utc=True); return V.to_local(S, col)


def blend_from_grids(years) -> pd.Series:
    G = pd.concat([pd.read_parquet(V.GRIDS / f"inference_grid_{y}_s12451.parquet")[["datetime_utc", "cams_pm25_raw",
                   "geos_cf_pm25_raw"]] for y in years]).rename(columns={"datetime_utc": "t"})
    G["t"] = pd.to_datetime(G.t, utc=True)
    c, g = daily(V.to_local(G, "cams_pm25_raw")), daily(V.to_local(G, "geos_cf_pm25_raw"))
    return np.sqrt((c / c.mean()) * (g / g.mean()))


def manifest_ok():
    h = hashlib.sha256((FROZEN / "MANIFEST.json").read_bytes()).hexdigest()
    if h != MANIFEST_SHA:
        raise SystemExit(f"frozen manifest sha {h} != {MANIFEST_SHA}")


def rnd(o):
    if isinstance(o, dict): return {k: rnd(v) for k, v in o.items()}
    if isinstance(o, list): return [rnd(v) for v in o]
    return round(o, 4) if isinstance(o, float) else o


def main():
    ap = argparse.ArgumentParser()
    m = ap.add_mutually_exclusive_group(required=True)
    m.add_argument("--parity", action="store_true")
    m.add_argument("--score", action="store_true")
    ap.add_argument("--v6h"); ap.add_argument("--v5"); ap.add_argument("--blend")
    a = ap.parse_args()
    manifest_ok()
    oh = V.cea_hourly()
    if a.parity:
        v6h = load_series(V.EXP / "v6/T_V6-H.parquet"); v5 = load_series(V.EXP / "a1/T_V5_seedmean.parquet")
        bl = blend_from_grids(range(2019, 2024))
        out = {w: {"rules": score(v6h, v5, bl, oh, V.WIN[w]), "no_stuck_filter": score(v6h, v5, bl, oh, V.WIN[w], False)}
               for w in ("pre", "post", "all")}
        dest = V.EXP / "prospective_2027_parity.json"
    else:
        if not (FROZEN / "REGISTERED.json").exists():
            raise SystemExit("refusing: frozen_v6h/REGISTERED.json missing (write it after lodging, with the DOI)")
        if not (a.v6h and a.v5 and a.blend):
            raise SystemExit("--score needs --v6h, --v5 (hourly parquets with t, mid) and --blend (daily parquet)")
        bl = pd.read_parquet(a.blend).iloc[:, 0]; bl.index = pd.to_datetime(bl.index)
        out = score(load_series(Path(a.v6h)), load_series(Path(a.v5)), bl, oh, WINDOW_2027)
        dest = V.EXP / "prospective_2027_result.json"
    t = dest.with_suffix(".tmp"); t.write_text(json.dumps(rnd(out), indent=1), encoding="utf-8"); os.replace(t, dest)
    print(json.dumps(rnd(out), indent=1)[:4000])


if __name__ == "__main__":
    main()
