"""cams_stacking_test.py -- can a same-day blend with CAMS reanalysis give the 2019-2023 map day-to-day skill beyond its
season? (2026-10-31; plan item 1d; rules written and committed BEFORE the first run.)

Why: on held-out CEA days the field tracks daily PM2.5 about as well as scaled CAMS, and by squared error beats neither
(F.139); the two make partly independent errors (different drivers: the field is GBM-on-GEOS-CF + met, CAMS EAC4
assimilates MODIS AOD). A level-free blend of their WITHIN-MONTH daily anomalies may beat both.

Quantity: within-month daily log anomaly a(d) = log x(d) - mean of log x over the station's reporting days of that
calendar month (common day set), for the station (o), the delivered field at the station cell (f), CAMS EAC4 daily (c)
and GEOS-CF daily (g, described only).
Blend: a_hat = alpha * a_f + beta * a_c, (alpha, beta) by least squares (no intercept) on the fit period.
Fit: CEA days 2019-01-01 -> 2021-06-30 (the level calibration window, already seen). Held out: 2021-07 -> 2023.
95 % intervals by bootstrap over 7-day blocks (4,000, seed 20261031).

Rules (fixed before running)
  R1 adopt the blend for 2019-2023 if the held-out paired squared error (blend - field) has its 95 % upper bound < 0.
  R2 otherwise no change. Described: held-out anomaly r of each source and the blend; the same with GEOS-CF added.
  Adopt -> a build step (like extension_network_timing.py): replace the 2019-2023 field's within-month daily anomaly with
  the blend, month means unchanged, T and B scaled together by day.
Out: data/processed/decomp/cams_stacking_test.json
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
import kandy_cea_baseline_tournament as BT     # noqa: E402  (CAMS / GEOS-CF daily loaders used by F.139)

DEC = REPO / "data" / "processed" / "decomp"
FIT_END, HELD_START = "2021-06-30", "2021-07-01"
NB, SEED = 4000, 20261031


def anomaly(df):
    lg = np.log(df)
    return lg - lg.groupby([df.index.year, df.index.month]).transform("mean")


def block_ci(x, rng):
    blk = ((x.index - x.index.min()).days // 7).to_numpy()
    groups = [x.to_numpy()[blk == b] for b in np.unique(blk)]
    bs = [np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))]).mean() for _ in range(NB)]
    return [round(float(v), 5) for v in np.percentile(bs, [2.5, 97.5])]


def main() -> int:
    rng = np.random.default_rng(SEED)
    J = pd.read_csv(DEC / "kandy_cea_reference_check_daily.csv", index_col=0, parse_dates=True)[["obs", "delivered"]]
    J = J.rename(columns={"obs": "o", "delivered": "f"})
    J["c"] = BT.cams_daily().reindex(J.index)
    J["g"] = BT.geoscf_daily().reindex(J.index)
    J = J[(J > 0).all(axis=1)].dropna()
    J = J[J.groupby([J.index.year, J.index.month]).o.transform("size") >= 3]
    A = anomaly(J)
    fit, held = A.loc[:FIT_END], A.loc[HELD_START:]
    X = fit[["f", "c"]].to_numpy(); coef = np.linalg.lstsq(X, fit.o.to_numpy(), rcond=None)[0]
    X3 = fit[["f", "c", "g"]].to_numpy(); coef3 = np.linalg.lstsq(X3, fit.o.to_numpy(), rcond=None)[0]
    bl = held[["f", "c"]].to_numpy() @ coef
    bl3 = held[["f", "c", "g"]].to_numpy() @ coef3
    e_f = (held.o - held.f) ** 2
    d = pd.Series((held.o - bl) ** 2 - e_f, index=held.index)
    d3 = pd.Series((held.o - bl3) ** 2 - e_f, index=held.index)
    ci = block_ci(d, rng)
    res = {"rules": "R1/R2 in the docstring", "days_fit": int(len(fit)), "days_held": int(len(held)),
           "coef_field_cams": [round(float(x), 3) for x in coef],
           "held_r": {"field": round(float(held.o.corr(held.f)), 3), "cams": round(float(held.o.corr(held.c)), 3),
                      "geoscf": round(float(held.o.corr(held.g)), 3),
                      "blend": round(float(np.corrcoef(held.o, bl)[0, 1]), 3),
                      "blend_with_geoscf": round(float(np.corrcoef(held.o, bl3)[0, 1]), 3)},
           "held_mse": {"field": round(float(e_f.mean()), 5), "blend": round(float(((held.o - bl) ** 2).mean()), 5)},
           "R1_paired_blend_minus_field": {"mean": round(float(d.mean()), 5), "ci95": ci, "adopt": bool(ci[1] < 0)},
           "described_with_geoscf": {"coef": [round(float(x), 3) for x in coef3],
                                     "mean": round(float(d3.mean()), 5), "ci95": block_ci(d3, rng)}}
    res["verdict"] = "R1 ADOPT field+CAMS blend for 2019-2023" if res["R1_paired_blend_minus_field"]["adopt"] else "R2 no change"
    p = DEC / "cams_stacking_test.json"; tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(res, indent=1), encoding="utf-8"); os.replace(tmp, p)
    print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
