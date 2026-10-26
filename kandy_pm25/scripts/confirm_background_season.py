"""confirm_background_season.py -- confirmatory analysis for docs/prereg_background_season_DRAFT_2026-10-26.md.

Frozen with the registration. Scores the background-carried season (V3) against the delivered field (V0) at the CEA
Kandy station over one scoring window, plus the secondary comparisons. Nothing here is fitted to the scoring window:
V3 has no parameters; scaled CAMS is refitted exactly as in F.139 on CEA 2019-01-01 .. 2021-06-30.

  python scripts/confirm_background_season.py --start 2022-10-01 --end 2023-08-31 --parity     # must reproduce F.155 P4
  python scripts/confirm_background_season.py --start YYYY-MM-01 --end YYYY-MM-DD [--cea FILE] [--years ...] [--drv ...]

Inputs: delivered field + background at the CEA cell (additive_v3[_drv]); CEA hourly (default: the public pull,
data/external/cea/kandy_aqms_hourly.csv; --cea points at the agreement record in the same columns: pm2_5, t_local);
CAMS daily (data/raw/cams). Output: data/processed/decomp/confirm_background_season_<start>_<end>.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import physics_plan_tests_2026_10_26 as P

SEED, NBOOT, CAL = 20261026, 4000, ("2019-01-01", "2021-06-30")
PARITY_P4 = 0.0698          # F.155 P4 (2022-10 .. 2023-08) V0 - V3, rounded as stored: must match to 3 decimals


def cea_daily(path):
    h = pd.read_csv(path, usecols=["pm2_5", "t_local"])
    h["t"] = pd.to_datetime(h.t_local); h = h.dropna(subset=["pm2_5"]); h = h[h.pm2_5 > 0]
    h["day"] = h.t.dt.floor("D")
    g = h.groupby("day").pm2_5.agg(["mean", "size"])
    return g[g["size"] >= 18]["mean"].rename("obs")


def v3(f):
    out = []
    for y, g in f.groupby(f.index.year):                     # calendar-year climatology of the increment, as F.155
        E = g.field - g.B
        fac = (E.mean() / E.groupby(g.index.month).transform("mean")).clip(0.25, 4)
        out.append(g.assign(V0=g.field, V3=g.B + E * fac))
    return pd.concat(out)


def month_ci(x, blocks, rng, one_sided=False):
    x = np.asarray(x, float); ub = np.unique(blocks); idx = {u: np.where(blocks == u)[0] for u in ub}
    bs = [x[np.concatenate([idx[u] for u in rng.choice(ub, len(ub))])].mean() for _ in range(NBOOT)]
    lo = np.percentile(bs, 5 if one_sided else 2.5)
    return dict(mean=round(float(x.mean()), 4), lower=round(float(lo), 4),
                upper=round(float(np.percentile(bs, 97.5)), 4), n_days=int(len(x)), n_months=int(len(ub)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", required=True); ap.add_argument("--end", required=True)
    ap.add_argument("--cea", default=str(ROOT / "data/external/cea/kandy_aqms_hourly.csv"))
    ap.add_argument("--years", type=int, nargs="+", default=[2019, 2020, 2021, 2022, 2023])
    ap.add_argument("--drv", type=int, nargs="*", default=[2024, 2025, 2026])
    ap.add_argument("--parity", action="store_true")
    a = ap.parse_args()
    rng = np.random.default_rng(SEED)
    parts = [P.cell_daily(P.CEA_LL, a.years)]
    if a.drv:
        parts.append(P.cell_daily(P.CEA_LL, a.drv, drv=True))
    f = pd.concat(parts); f = f[~f.index.duplicated(keep="first")]
    d = v3(f).join(cea_daily(a.cea), how="inner")
    # scaled CAMS, frozen as F.139: obs = b*cams + a on the calibration window
    cams = pd.concat([pd.read_csv(ROOT / "data/raw/cams" / f"cams_pm25_daily_{y}.csv", parse_dates=["date"])
                      .set_index("date").cams_pm25 for y in range(2019, 2030)
                      if (ROOT / "data/raw/cams" / f"cams_pm25_daily_{y}.csv").exists()]).rename("cams")
    d = d.join(cams, how="left")
    cal = d.loc[CAL[0]:CAL[1]].dropna(subset=["cams", "obs"])
    b, c0 = np.polyfit(cal.cams, cal.obs, 1)
    d["cams_lin"] = b * d.cams + c0
    w = d.loc[a.start:a.end].dropna(subset=["obs", "V0", "V3"]).copy()
    for c in ("obs", "V0", "V3"):
        w[c + "_n"] = w[c] / w[c].mean()
    blocks = (w.index.year * 100 + w.index.month).values
    res = dict(window=[a.start, a.end], cea_file=a.cea, days=int(len(w)), months=int(len(np.unique(blocks))))
    # H1 primary: level-free paired squared error V0 - V3, one-sided 95 % lower bound > 0
    dif = (w.V0_n - w.obs_n) ** 2 - (w.V3_n - w.obs_n) ** 2
    res["H1_V0_minus_V3"] = month_ci(dif, blocks, rng, one_sided=True)
    res["H1_supported"] = bool(res["H1_V0_minus_V3"]["lower"] > 0)
    # H2 secondary: seasonal swing closer to the station (|log max/min ratio| smaller for V3)
    mo = w.groupby(blocks)[["obs_n", "V0_n", "V3_n"]].mean()
    mm = {c: float(mo[c].max() / mo[c].min()) for c in mo}
    res["H2_monthly_maxmin"] = {k: round(v, 3) for k, v in mm.items()}
    res["H2_supported"] = bool(abs(np.log(mm["V3_n"] / mm["obs_n"])) < abs(np.log(mm["V0_n"] / mm["obs_n"])))
    # H3 secondary: level-free daily squared error, V3 vs scaled CAMS (days with CAMS only). Level-free because the
    # prospective window is scored on the driver-anchored tier, whose level is known to be off (F.132); the question
    # here is the day-to-day and seasonal shape, not the level.
    wc = w.dropna(subset=["cams_lin"]).copy()
    if len(wc) >= 60:
        for c in ("obs", "V3", "cams_lin"):
            wc[c + "_m"] = wc[c] / wc[c].mean()
        bc = (wc.index.year * 100 + wc.index.month).values
        dif3 = (wc.cams_lin_m - wc.obs_m) ** 2 - (wc.V3_m - wc.obs_m) ** 2
        res["H3_cams_minus_V3"] = month_ci(dif3, bc, rng)
        res["H3_supported"] = bool(res["H3_cams_minus_V3"]["lower"] > 0)
    else:
        res["H3_cams_minus_V3"] = None; res["H3_supported"] = None
        res["H3_note"] = f"only {len(wc)} days with CAMS in the window: not adjudicable"
    res["descriptive"] = {k: dict(r=round(float(np.corrcoef(w.obs, w[k])[0, 1]), 3),
                                  rmse=round(float(np.sqrt(np.mean((w.obs - w[k]) ** 2))), 2)) for k in ("V0", "V3")}
    if a.parity:
        got = res["H1_V0_minus_V3"]["mean"]
        res["parity"] = dict(expected=PARITY_P4, got=got, ok=bool(abs(got - PARITY_P4) < 5e-4))
        print("PARITY", res["parity"])
        if not res["parity"]["ok"]:
            raise SystemExit("parity with F.155 failed: do not use this script for confirmation")
    out = ROOT / "data/processed/decomp" / f"confirm_background_season_{a.start}_{a.end}.json"
    tmp = out.with_suffix(".tmp.json"); tmp.write_text(json.dumps(res, indent=2), encoding="utf-8"); os.replace(tmp, out)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
