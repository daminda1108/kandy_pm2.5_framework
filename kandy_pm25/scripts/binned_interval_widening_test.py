"""binned_interval_widening_test.py -- widen the 90 % interval separately by season and by the model's own level, so it
stops failing on episodes and in the SW monsoon (2026-10-31; plan docs/improvement_plan_2026-10-31.md item 1b; rules
written and committed BEFORE the first run).

Why: one factor k = 1.55 (F.137) gives 87 % held-out coverage overall, but only 0.77 above 35 ug/m3 and 0.71 in JJA
(F.140): the band is too narrow exactly when people look. Same construction as kandy_interval_widen_fit.py (spread of
T's quantiles about T50 widened by k before the split; P, B and eps unchanged), with k looked up per hour from a
(season x level band) table instead of one number.
  season: DJF, MAM, JJA, SON (local month)
  level band (deployable: the hour's basin anchor median T50, never the observation): low < 15, mid 15-35, high >= 35
Fit: per cell, the smallest k on a 0.01 grid in [1, 4] with >= 90 % hourly coverage at the CEA station cell on
calibration hours (2019-01 -> 2021-06); cells with < 300 calibration hours take the global k (1.55).
Held out: 2021-07 -> 2023 station hours (the F.137/F.140 check years). Scored by the OBSERVED level band (as F.140),
by season, and overall.

Rules (fixed before running)
  R1 adopt the binned table if, on held-out hours: coverage when observed > 35 ug/m3 >= 0.85, coverage in JJA >= 0.85,
     overall coverage >= 0.87 (no worse than now), and no season x observed-band cell with >= 300 hours above 0.97.
  R2 otherwise keep k = 1.55 and report.
  Described: mean width change; daily coverage.
Out: data/processed/decomp/binned_interval_widening_test.json (+ the table that a rebuild would read)
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
import kandy_interval_widen_fit as W        # noqa: E402  (same data loading and split assembly as the delivered k)

DEC = REPO / "data" / "processed" / "decomp"
SEASON = {12: "DJF", 1: "DJF", 2: "DJF", 3: "MAM", 4: "MAM", 5: "MAM", 6: "JJA", 7: "JJA", 8: "JJA",
          9: "SON", 10: "SON", 11: "SON"}
K_GLOBAL, MIN_CAL = 1.55, 300


def band(x):
    return np.where(x < 15, "low", np.where(x < 35, "mid", "high"))


def cover(j):
    lo, hi = j.q05.clip(lower=0), j.q95.clip(lower=0)
    return dict(n=int(len(j)), coverage=round(float(((j.obs >= lo) & (j.obs <= hi)).mean()), 4),
                above=round(float((j.obs > hi).mean()), 4), below=round(float((j.obs < lo).mean()), 4),
                width=round(float((hi - lo).mean()), 2))


def main() -> int:
    h = pd.read_csv(W.sc.CEA / "kandy_aqms_hourly.csv", parse_dates=["t_local"]).dropna(subset=["pm2_5"])
    h = h[(h.pm2_5 > 0) & (h.pm2_5 < 500)]
    obs = h.groupby(h.t_local.dt.floor("h")).pm2_5.mean().rename("obs")
    D = pd.concat([W.sc.load_year(y, src=DEC, eps0=W.EPS_NOW)[0] for y in W.sc.YEARS])
    idx = pd.DatetimeIndex(D.tloc.to_numpy())
    D["season"] = [SEASON[m] for m in idx.month]
    D["band"] = band(D.T_q50.to_numpy())
    cal = (idx < W.CAL_END)
    # fit k per (season, band) on calibration hours
    table = {}
    base = W.widened_cell(D, 1.0).join(obs, how="inner")
    for (s, b), g in D[cal].groupby(["season", "band"]):
        gi = pd.DatetimeIndex(g.tloc.to_numpy())
        n = int(base.index.isin(gi).sum())
        if n < MIN_CAL:
            table[f"{s}|{b}"] = {"k": K_GLOBAL, "cal_hours": n, "fallback": True}; continue
        kf = None
        for k in np.round(np.arange(1.0, 4.001, 0.01), 2):
            j = W.widened_cell(g, k).join(obs, how="inner").dropna()
            if cover(j)["coverage"] >= 0.90:
                kf = float(k); break
        table[f"{s}|{b}"] = {"k": kf if kf is not None else 4.0, "cal_hours": n, "fallback": False}
    kh = np.array([table.get(f"{s}|{b}", {"k": K_GLOBAL})["k"] for s, b in zip(D.season, D.band)])
    J = {"single": W.widened_cell(D, K_GLOBAL).join(obs, how="inner").dropna(),
         "binned": W.widened_cell(D, kh).join(obs, how="inner").dropna()}
    res = {"rules": "R1/R2 in the docstring", "table": table}
    for name, j in J.items():
        ho = j[j.index >= W.CAL_END]
        ob = pd.Series(band(ho.obs.to_numpy()), index=ho.index)
        se = pd.Series([SEASON[m] for m in ho.index.month], index=ho.index)
        cells = {f"{s}|{b}": cover(ho[(se == s) & (ob == b)]) for s in ("DJF", "MAM", "JJA", "SON")
                 for b in ("low", "mid", "high") if ((se == s) & (ob == b)).sum() > 0}
        res[name] = {"calibration": cover(j[j.index < W.CAL_END]), "held_out": cover(ho),
                     "held_out_obs_gt35": cover(ho[ho.obs > 35]), "held_out_JJA": cover(ho[se == "JJA"]),
                     "held_out_cells": cells}
    B = res["binned"]
    big = [v["coverage"] for v in B["held_out_cells"].values() if v["n"] >= 300]
    ok = (B["held_out_obs_gt35"]["coverage"] >= 0.85 and B["held_out_JJA"]["coverage"] >= 0.85
          and B["held_out"]["coverage"] >= 0.87 and (max(big) if big else 0) <= 0.97)
    res["verdict"] = "R1 ADOPT binned widening" if ok else "R2 keep k = 1.55"
    p = DEC / "binned_interval_widening_test.json"; tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(res, indent=1), encoding="utf-8"); os.replace(tmp, p)
    print(json.dumps({k: res[k] for k in ("table", "verdict")}, indent=1))
    for name in ("single", "binned"):
        r = res[name]
        print(name, "held-out", r["held_out"]["coverage"], ">35", r["held_out_obs_gt35"]["coverage"],
              "JJA", r["held_out_JJA"]["coverage"], "width", r["held_out"]["width"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
