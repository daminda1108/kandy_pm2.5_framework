"""Frozen scorer for the 2027 prospective test of V6-H (registration draft
docs/prereg_v5_prospective_DRAFT_2026-12-15.md, redesign r2, pre-lodging amendments r3 and r4). Implements, and only
implements:

  Truth   CEA Kandy hourly PM2.5 (local time) from kandy_aqms_hourly.csv. Live-feed rows whose identifier (a UTC Unix
          epoch) is not created_at - 5:30 within 1 h are excluded and counted (time-convention guard); a manual-upload
          hour that collides with a live hour is dropped (live takes precedence). Stamps are floored to the hour;
          values <= 0 dropped; stuck readings dropped: a run of >= 6 identical values among consecutive VALID hours,
          where gaps of up to 2 missing hours do not break the run (r4, review m2); a day is valid with >= 18 valid
          hours; a month counts with >= 8 valid days.
  Matched hours (r4, review m3): every daily mean (model, V5, CAMS, GEOS-CF) is taken over the truth's valid hours
          of that day only.
  P1      within-month error e = (a_model - a_obs)^2, a = log(daily mean) - mean over the calendar month of log(daily
          mean); statistic = mean over valid days in counting months of e(V6-H) - e(blend); 95 % cluster-robust t
          interval, months as clusters, G-1 df (descriptive); month-block bootstrap (4,000) beside it.
          Margin D = 0.10 x mean e(blend).
  Blend   geometric mean of window-mean-normalised CAMS EAC4 and GEOS-CF daily means (bridged v2 in 2027).
  D1      per counting month (>= 8 valid days by construction): mean diurnal profile (24 local hours) of model and
          truth on valid days, each normalised to mean 1; profile error = mean over hours of (log model - log truth)^2.
          Statistic = mean over months of profile error(V6-H) - profile error(V5); cluster-t over months.
  Decision (r4, review M5). Family-wise alpha 0.05, one-sided. Confirmatory family {P1 non-inferiority (H0: mean >= D),
          D1 (H0: mean >= 0)}, Holm-adjusted one-sided t p values. P1 superiority (H0: mean >= 0) is tested in fixed
          sequence after non-inferiority, at the Holm multiplier P1 received: adjusted p = max(adj p_NI, m_P1 x p_sup).
          better: adj p_sup < 0.05; non-inferior: adj p_NI < 0.05; worse: m_P1 x p(H0: mean <= D) < 0.05
          (descriptive); else inconclusive. D1 supported: adj p < 0.05. The intervals are descriptive.
  Sufficiency (r3/r4, review F2/M1). Window starts 2027-01-01 local. Candidate ends: 2027-12-31, then each month end
          to 2028-06-30. An end is eligible when the truth pull covers it (--asof) and the CAMS of the inputs reaches
          it. The first eligible end at which the window holds >= 120 valid days in >= 8 counting months is scored;
          if no eligible end meets it, the status is PENDING while ends up to 2028-06-30 are still to come, and
          NOT SCORABLE after that. Only counts of truth decide the end; no endpoint is computed before it is fixed.
  Phase guard (r4, review M8). The window's mean-1 PM2.5 diurnal profile is compared with the frozen 2019-2025
          reference (phase_reference_r4.json) by circular cross-correlation: pooled best lag |L| >= 2 h, or any
          calendar quarter with >= 300 valid hours at |L| >= 3 h, refuses scoring (PHASE CHECK FAILED); a quarter at
          |L| = 2 h is flagged. More than 5 % of the window's live rows excluded by the identifier guard also refuses.

Modes
  --parity   2019-2023 from stored series (V6-H r2 LOYO series, V5 seed mean, stored grids): the values quoted in the
             registration's "expected" section. Allowed any time.
  --score    the 2027 window. Refuses unless frozen_v6h/REGISTERED.json exists (written after lodging, holding the
             OSF DOI), the frozen manifest sha matches, and the inputs directory written by v6h_predict.py passes its
             sha checks.
  --write-phase-reference   once: freeze the 2019-2025 PM2.5 diurnal reference (refuses to overwrite).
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
import v5_corrected_rebuild as V  # noqa: E402  (CEA path, to_local, GRIDS, EXP, WIN, TZ)

FROZEN = V.EXP / "frozen_v6h"
MANIFEST_SHA = "eb00307345d3c86f0aee83ad90282d2dde6e05099371b9d2cbc5caca9f67ef33"  # r3 (2026-12-17, review F1)
PREDICTOR_SHA = "66df8fe386b672dbeca145951f498df29549734f9beaded4b93693fd1a7f43b2"                                             # scripts/v6h_predict.py
BRIDGE_SHA = "8a4dcd3d175b17c4ab8d85209bc584e73fab1bca6647bb5f34f95039bf9f0f09"    # frozen_v6h/geoscf_bridge_r4.json
PHASE_REF = FROZEN / "phase_reference_r4.json"
PHASE_REF_SHA = "26c60758b42503c8cadfd433971eadeb1476757709ed20183c908c208f584fea"
CEA_CSV = V.CEA / "kandy_aqms_hourly.csv"
WINDOW_START = "2027-01-01"
ENDS = ["2027-12-31"] + [str((pd.Period("2028-01", "M") + i).end_time.date()) for i in range(6)]   # .. 2028-06-30
NBOOT, SEED, MARGIN, ALPHA = 4000, 20261215, 0.10, 0.05
MIN_DAYS, MIN_MONTHS, MIN_MONTH_DAYS, MIN_DAY_HOURS = 120, 8, 8, 18
STUCK_RUN, STUCK_GAP = 6, 2
IDENT_TOL_H, IDENT_MAX_EXCLUDED = 1.0, 0.05


def sha256(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


# ---------- time-zone guard (M6) ----------
def utc_index(x, naive: str | None) -> pd.DatetimeIndex:
    """tz-aware -> converted to UTC; tz-naive -> only with an explicit declaration naive='utc', else refused."""
    idx = pd.DatetimeIndex(pd.to_datetime(x))
    if idx.tz is not None:
        return idx.tz_convert("UTC")
    if naive != "utc":
        raise SystemExit("refusing: tz-naive timestamps with no declared zone (pass naive='utc' only for files "
                         "written by v6h_predict.py / v6h_freeze.py, which store UTC)")
    return idx.tz_localize("UTC")


def local_series(t, values, naive: str | None) -> pd.Series:
    idx = utc_index(t, naive).tz_convert(V.TZ).tz_localize(None).floor("h")
    s = pd.Series(np.asarray(values, float), index=idx)
    return s[~s.index.duplicated()]


def load_series(p: Path, col="mid", naive="utc") -> pd.Series:
    S = pd.read_parquet(p)
    return local_series(S["t"], S[col], naive)


# ---------- truth ----------
def ident_offset_h(c: pd.DataFrame) -> pd.Series:
    live = c.source_set.eq("live")
    ep = pd.to_numeric(c.identifier.where(live), errors="coerce")
    return ((pd.to_datetime(c.created_at) - pd.to_datetime(ep, unit="s")).dt.total_seconds() / 3600).where(live)


def truth_raw(path: Path = CEA_CSV) -> tuple[pd.Series, dict]:
    """hourly PM2.5 on local stamps (mean of duplicates, as V.cea_hourly) + guard counts."""
    c = pd.read_csv(path, usecols=["pm2_5", "t_local", "created_at", "identifier", "source_set"])
    c["t_local"] = pd.to_datetime(c.t_local)
    off = ident_offset_h(c)
    bad = off.notna() & ((off - 5.5).abs() > IDENT_TOL_H)
    hr = c.t_local.dt.floor("h")
    clash = c.source_set.ne("live") & hr.isin(set(hr[c.source_set.eq("live")]))
    info = {"live_rows": int(c.source_set.eq("live").sum()), "live_excluded_ident": int(bad.sum()),
            "live_excluded_t_local": [str(t) for t in c.t_local[bad]][:50],
            "manual_dropped_for_live": int(clash.sum()), "csv_sha256": sha256(path)}
    c = c[~bad & ~clash].dropna(subset=["pm2_5"])
    c = c[c.pm2_5 > 0]
    return c.groupby("t_local").pm2_5.mean(), info


def stuck_mask(h: pd.Series) -> pd.Series:
    """True for values inside a run of >= STUCK_RUN identical values over consecutive valid hours (gaps <= STUCK_GAP h
    do not break the run)."""
    h = h.sort_index()
    gap = h.index.to_series().diff().dt.total_seconds().div(3600).fillna(1.0)
    brk = (h != h.shift()) | (gap > STUCK_GAP + 1)
    run = brk.cumsum()
    size = h.groupby(run).transform("size")
    return size >= STUCK_RUN


def truth_hourly(h: pd.Series, stuck: bool = True) -> pd.Series:
    # stamps floored to the hour first (CEA sends hh:00:01, hh:29:59, hh:59:59; audit 2026-12-16)
    h = h[h > 0]
    h = h.groupby(h.index.floor("h")).mean().sort_index()
    if stuck:
        bad = stuck_mask(h)
        h2 = h[~bad]
        if not bad.any():
            assert len(h2) == len(h)                                        # retention (review m2 / audit 3)
        h = h2
    return h


def daily(s: pd.Series, min_h=MIN_DAY_HOURS) -> pd.Series:
    g = s.groupby(s.index.floor("D")).agg(["mean", "size"])
    return g[g["size"] >= min_h]["mean"]


def counting_days(od: pd.Series, min_days=MIN_MONTH_DAYS) -> pd.Series:
    ym = od.index.to_period("M")
    n = od.groupby(ym).transform("size")
    return od[n >= min_days]


def matched_daily(x: pd.Series, oh: pd.Series, od: pd.Series) -> pd.Series:
    """daily mean of x over the truth's valid hours of each valid day (review m3)."""
    hrs = oh.index[oh.index.floor("D").isin(set(od.index))]
    x = x.reindex(hrs).dropna()
    return x.groupby(x.index.floor("D")).mean()


def blend_from_hourly(cams_h: pd.Series, geos_h: pd.Series, oh, od) -> pd.Series:
    c, g = matched_daily(cams_h, oh, od), matched_daily(geos_h, oh, od)
    return np.sqrt((c / c.mean()) * (g / g.mean()))


def sufficiency(od: pd.Series) -> tuple[int, int]:
    return int(len(od)), int(od.index.to_period("M").nunique())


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
    return float(stats.t.cdf((r["est"] - bound) / r["se"], r["df"]))


def wm_anom(x: pd.Series) -> pd.Series:
    lx = np.log(x); return lx - lx.groupby(x.index.to_period("M")).transform("mean")


def p1(model_d, blend_d, od) -> dict:
    J = pd.concat([model_d.rename("m"), blend_d.rename("b"), od.rename("o")], axis=1).dropna()
    J = J[(J > 0).all(axis=1)]
    J = J[J.o.groupby(J.index.to_period("M")).transform("size") >= MIN_MONTH_DAYS]
    em = (wm_anom(J.m) - wm_anom(J.o)) ** 2; eb = (wm_anom(J.b) - wm_anom(J.o)) ** 2
    r = cluster_t(em - eb, J.index.to_period("M").astype(str))
    D = MARGIN * float(eb.mean())
    r.update(blend_err=float(eb.mean()), model_err=float(em.mean()), margin=D, p_vs_margin=p_upper_below(r, D),
             p_below_0=p_upper_below(r, 0.0), p_above_margin=1.0 - p_upper_below(r, D))
    return r


def profile_err(mh: pd.Series, oh: pd.Series, od: pd.Series) -> pd.Series:
    """per counting month: mean over 24 h of (log m - log o)^2 of mean-1 profiles on valid days. Hours with a
    non-positive model value (15 in the 2019-2025 reference) drop out of that month's profile."""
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
    return pd.Series(out, dtype=float)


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
    r["night_midday"] = {"truth": nm_ratio(oh, od), "v6h": nm_ratio(v6h_h, od), "v5": nm_ratio(v5_h, od)}
    return r


def holm(ps: dict) -> tuple[dict, dict]:
    """Holm-adjusted p values and the multiplier each hypothesis received."""
    items = sorted(ps.items(), key=lambda kv: kv[1]); m = len(items); out, mult, run = {}, {}, 0.0
    for i, (k, p) in enumerate(items):
        run = max(run, min(1.0, (m - i) * p)); out[k] = run; mult[k] = m - i
    return out, mult


def decide(P1: dict, D1: dict) -> dict:
    adj, mult = holm({"P1": P1["p_vs_margin"], "D1": D1["p_below_0"]})
    adj_sup = max(adj["P1"], min(1.0, mult["P1"] * P1["p_below_0"]))
    if adj_sup < ALPHA:
        v1 = "better"
    elif adj["P1"] < ALPHA:
        v1 = "non-inferior"
    elif min(1.0, mult["P1"] * P1["p_above_margin"]) < ALPHA:
        v1 = "worse"
    else:
        v1 = "inconclusive"
    return {"alpha_one_sided": ALPHA, "holm_adjusted": {"P1_noninferiority": adj["P1"], "P1_superiority": adj_sup,
                                                        "D1": adj["D1"]},
            "P1_verdict": v1, "D1_verdict": "supported" if adj["D1"] < ALPHA else "not supported",
            "interval_verdicts_descriptive": {
                "P1": ("better" if P1["hi"] < 0 else "non-inferior" if P1["hi"] < P1["margin"] else
                       "worse" if P1["lo"] > P1["margin"] else "inconclusive"),
                "D1": "supported" if D1["hi"] < 0 else "not supported"}}


# ---------- phase guard (M8) ----------
def norm_profile(h: pd.Series) -> pd.Series:
    d = h.groupby(h.index.floor("D")).transform("mean")
    return (h / d).groupby(h.index.hour).mean().reindex(range(24))


def best_lag(p: pd.Series, ref: pd.Series) -> int:
    a, r = np.log(p.to_numpy()), np.log(ref.to_numpy())
    return int(max(range(-11, 13), key=lambda L: np.corrcoef(np.roll(r, L), a)[0, 1]))


def write_phase_reference():
    if PHASE_REF.exists():
        raise SystemExit(f"{PHASE_REF.name} exists: frozen once")
    s, info = truth_raw()
    h = truth_hourly(s[(s.index >= "2019-01-01") & (s.index < "2026-01-01")])
    prof = norm_profile(h)
    rec = {"created": pd.Timestamp.now(tz="Asia/Colombo").isoformat(), "span_local": ["2019-01-01", "2025-12-31"],
           "hours": int(len(h)), "csv_sha256": info["csv_sha256"], "pm25_profile_mean1": prof.round(6).tolist(),
           "rule": "pooled |lag| >= 2 h refuses; a quarter with >= 300 valid hours at |lag| >= 3 h refuses; "
                   "|lag| = 2 h in a quarter is flagged"}
    t = PHASE_REF.with_name(PHASE_REF.name + ".tmp"); t.write_text(json.dumps(rec, indent=1)); os.replace(t, PHASE_REF)
    print("phase reference sha256", sha256(PHASE_REF))


def phase_check(oh: pd.Series, ref: list | None = None) -> dict:
    ref = pd.Series(ref if ref is not None else json.loads(PHASE_REF.read_text())["pm25_profile_mean1"])
    pooled = best_lag(norm_profile(oh), ref)
    q = {}
    for per, g in oh.groupby(oh.index.to_period("Q")):
        if len(g) >= 300 and norm_profile(g).notna().all():
            q[str(per)] = best_lag(norm_profile(g), ref)
    refuse = abs(pooled) >= 2 or any(abs(v) >= 3 for v in q.values())
    return {"pooled_lag_h": pooled, "quarter_lags_h": q, "flagged_quarters": [k for k, v in q.items() if abs(v) == 2],
            "status": "PHASE CHECK FAILED" if refuse else "pass"}


# ---------- scoring ----------
def score_window(v6h_h, v5_h, cams_h, geos_h, oh_raw, win, stuck=True, phase_ref=None, gate=True) -> dict:
    """gate=False is for descriptive sensitivity analyses only (never for the registered verdict)."""
    a, b = pd.Timestamp(win[0]), pd.Timestamp(win[1]) + pd.Timedelta(hours=23)
    sl = lambda s: s[(s.index >= a) & (s.index <= b)]
    oh = truth_hourly(sl(oh_raw), stuck)
    od = counting_days(daily(oh))
    n_d, n_m = sufficiency(od)
    if gate and (n_d < MIN_DAYS or n_m < MIN_MONTHS):            # review F2 (2026-12-17): registered minimum data
        return {"window": list(win), "valid_days": n_d, "months": n_m, "status": "NOT SCORABLE",
                "rule": f">= {MIN_DAYS} valid days in >= {MIN_MONTHS} months (a month counts with >= 8 valid days)"}
    ph = phase_check(oh, phase_ref)
    if ph["status"] != "pass":
        return {"window": list(win), "valid_days": n_d, "months": n_m, "status": ph["status"], "phase": ph}
    oh_c = oh[oh.index.floor("D").isin(set(od.index))]
    m6, m5 = matched_daily(v6h_h, oh_c, od), matched_daily(v5_h, oh_c, od)
    bl = blend_from_hourly(cams_h, geos_h, oh_c, od)
    res = {"window": list(win), "valid_days": n_d, "months": n_m, "status": "scored", "phase": ph,
           "P1": p1(m6, bl, od), "D1": d1(sl(v6h_h), sl(v5_h), oh, od)}
    res["decision"] = decide(res["P1"], res["D1"])
    res["P1_vs_V5_wm"] = p1(m6, m5, od)["est"]
    return res


def choose_end(oh_raw, asof: str, inputs_last_local: pd.Timestamp, stuck=True) -> dict:
    """M1: the first eligible candidate end with sufficient truth, or PENDING / NOT SCORABLE. Counts only."""
    trail = []
    for e in ENDS:
        eligible = pd.Timestamp(e) <= pd.Timestamp(asof) and pd.Timestamp(e) + pd.Timedelta(hours=23) <= inputs_last_local
        if not eligible:
            return {"status": "PENDING", "next_end": e, "trail": trail}
        a, b = pd.Timestamp(WINDOW_START), pd.Timestamp(e) + pd.Timedelta(hours=23)
        oh = truth_hourly(oh_raw[(oh_raw.index >= a) & (oh_raw.index <= b)], stuck)
        n_d, n_m = sufficiency(counting_days(daily(oh)))
        trail.append({"end": e, "valid_days": n_d, "months": n_m})
        if n_d >= MIN_DAYS and n_m >= MIN_MONTHS:
            return {"status": "end fixed", "end": e, "trail": trail}
    return {"status": "NOT SCORABLE", "trail": trail}


# ---------- inputs ----------
def manifest_ok():
    h = sha256(FROZEN / "MANIFEST.json")
    if h != MANIFEST_SHA:
        raise SystemExit(f"frozen manifest sha {h} != {MANIFEST_SHA}")


def grid_comparators(years) -> tuple[pd.Series, pd.Series]:
    G = pd.concat([pd.read_parquet(V.GRIDS / f"inference_grid_{y}_s12451.parquet")[["datetime_utc", "cams_pm25_raw",
                   "geos_cf_pm25_raw"]] for y in years])
    return (local_series(G.datetime_utc, G.cams_pm25_raw, None), local_series(G.datetime_utc, G.geos_cf_pm25_raw, None))


def inputs_ok(d: Path) -> dict:
    run = json.loads((d / "run.json").read_text())
    if sha256(REPO / "scripts" / "v6h_predict.py") != PREDICTOR_SHA or run["predictor_sha256"] != PREDICTOR_SHA:
        raise SystemExit("predictor sha does not match the frozen one")
    if run["bridge_sha256"] != BRIDGE_SHA:
        raise SystemExit("bridge sha does not match the frozen one")
    if not all(v < 1e-9 for v in run["reference_check"].values()):
        raise SystemExit("the predictor's reference check did not pass")
    for n, h in run["outputs_sha256"].items():
        if sha256(d / n) != h:
            raise SystemExit(f"{n} changed after the predictor wrote it")
    return run


def rnd(o):
    if isinstance(o, dict): return {k: rnd(v) for k, v in o.items()}
    if isinstance(o, list): return [rnd(v) for v in o]
    return round(o, 4) if isinstance(o, float) else o


def main():
    ap = argparse.ArgumentParser()
    m = ap.add_mutually_exclusive_group(required=True)
    m.add_argument("--parity", action="store_true")
    m.add_argument("--score", action="store_true")
    m.add_argument("--write-phase-reference", action="store_true")
    ap.add_argument("--inputs", default=str(V.EXP / "prospective_2027_inputs"), help="directory written by v6h_predict")
    ap.add_argument("--asof", help="last local day the CEA pull covers (score mode)")
    a = ap.parse_args()
    if a.write_phase_reference:
        write_phase_reference(); return
    manifest_ok()
    if sha256(PHASE_REF) != PHASE_REF_SHA:
        raise SystemExit("phase reference sha does not match the frozen one")
    oh, tinfo = truth_raw()
    if a.parity:
        v6h = load_series(V.EXP / "v6/T_V6-H.parquet"); v5 = load_series(V.EXP / "a1/T_V5_seedmean.parquet")
        cams, geos = grid_comparators(range(2019, 2024))
        out = {w: {"rules": score_window(v6h, v5, cams, geos, oh, V.WIN[w]),
                   "no_stuck_filter": score_window(v6h, v5, cams, geos, oh, V.WIN[w], False)}
               for w in ("pre", "post", "all")}
        out["truth_guard"] = tinfo
        dest = V.EXP / "prospective_2027_parity.json"
    else:
        if not (FROZEN / "REGISTERED.json").exists():
            raise SystemExit("refusing: frozen_v6h/REGISTERED.json missing (write it after lodging, with the DOI)")
        if not a.asof:
            raise SystemExit("--score needs --asof (the last local day covered by the CEA pull)")
        d = Path(a.inputs); run = inputs_ok(d)
        v6h, v5 = load_series(d / "v6h_hourly.parquet"), load_series(d / "v5_hourly.parquet")
        C = pd.read_parquet(d / "comparator_hourly.parquet")
        cams = local_series(C.t, C.cams_pm25_raw, "utc"); geos = local_series(C.t, C.geos_cf_pm25_raw, "utc")
        w = oh[oh.index >= WINDOW_START]
        n_live = int(tinfo["live_rows"]) or 1
        if tinfo["live_excluded_ident"] / n_live > IDENT_MAX_EXCLUDED and len(w):
            raise SystemExit(f"refusing: {tinfo['live_excluded_ident']} live rows fail the identifier time guard")
        ch = choose_end(oh, a.asof, cams.dropna().index.max())
        out = {"end_choice": ch, "truth_guard": tinfo, "inputs_run": run}
        if ch["status"] == "end fixed":
            out.update(score_window(v6h, v5, cams, geos, oh, (WINDOW_START, ch["end"])))
        else:
            out["status"] = ch["status"]
        dest = V.EXP / "prospective_2027_result.json"
    t = dest.with_name(dest.name + ".tmp"); t.write_text(json.dumps(rnd(out), indent=1), encoding="utf-8"); os.replace(t, dest)
    print(json.dumps(rnd(out), indent=1)[:6000])


if __name__ == "__main__":
    main()
