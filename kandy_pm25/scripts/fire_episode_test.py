"""fire_episode_test.py -- plan item 2a: does upwind fire activity tell the map WHEN the Kandy station has a pollution
episode that the background misses? (2026-10-31; rules written and committed BEFORE any fire count is read.)

Why: the tail correction fixes how OFTEN episodes occur, not WHEN (gotcha #76); in 2019-2023 the delivered field has no
day-to-day skill beyond the season (F.139). Transported smoke is the candidate missing driver.

Scored quantity, LEVEL-FREE (the station's post-2022 step, F.164, cannot matter): within-month daily log anomaly at the
CEA Kandy station, a_s, and of the delivered field at the station cell's valley average, a_F (webapp daily.json, as in
network_daily_timing_test.py). Target y = a_s - a_F (what the field misses).
Predictors: for each sector k, X_k(d) = log(1 + fires on d, d-1, d-2), as a within-month anomaly on the common day set.
Days with a missing FIRMS day in the 3-day window are dropped.
  SECTORS (lat0, lat1, lon0, lon1), fixed now:
    sl     Sri Lanka                        5.9-9.9 N, 79.5-81.9 E
    s_ind  south India (SW-monsoon upwind)  8.0-14.0 N, 74.0-80.0 E
    e_ind  east India (NE-monsoon upwind)   14.0-22.0 N, 78.0-87.0 E
Model: y = sum_k c_k X_k (OLS, no intercept), fitted on 2019-01-01 -> 2021-06-30 only (the F.132/F.137 split).
Held out: 2022-10-01 -> 2023-12-31 (the station restarted after its 2021-07 -> 2022-10 gap). 95 % intervals by
bootstrap over 7-day blocks (4,000 draws, seed 20261101).

Rules (fixed before running)
  R1 held-out paired squared error, (y - yhat)^2 - y^2 (the fire term against no term): ADOPT if the upper bound < 0.
  R2 described: on held-out station top-decile anomaly days, mean y and mean yhat (does the term point the right way on
     episode days?); per-sector coefficients and their sign (smoke should raise the station: c_k > 0 expected).
  R3 described: the same on 2024-01-01 -> 2025-06-30 (driver tier before the network timing, F.165).
  Adopt -> a separate, specified build step adding the fire anomaly term to B's daily modulation. Not done here.
Out: data/processed/decomp/fire_episode_test.json
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
FIRMS = REPO / "data" / "external" / "firms" / "firms_sector_daily.csv"
OUT = REPO / "data" / "processed" / "decomp" / "fire_episode_test.json"
SECTORS = {"sl": (5.9, 9.9, 79.5, 81.9), "s_ind": (8.0, 14.0, 74.0, 80.0), "e_ind": (14.0, 22.0, 78.0, 87.0)}
FIT = ("2019-01-01", "2021-06-30")
HELD = ("2022-10-01", "2023-12-31")
R3 = ("2024-01-01", "2025-06-30")
NB, SEED = 4000, 20261101


def fire_predictors() -> pd.DataFrame:
    f = pd.read_csv(FIRMS, parse_dates=["day"]).pivot_table(index="day", columns="sector", values="n_fire",
                                                             dropna=False)
    f = f.reindex(pd.date_range(f.index.min(), f.index.max(), freq="D"))
    s3 = f.rolling(3, min_periods=3).sum()                           # NaN if any of d, d-1, d-2 missing
    return np.log1p(s3)[list(SECTORS)]


def frame() -> pd.DataFrame:
    sys.path.insert(0, str(REPO / "scripts"))
    import network_daily_timing_test as NT
    j = pd.concat([NT.station_daily(), NT.field_daily(), fire_predictors()], axis=1, join="inner").dropna()
    j = j[j.groupby([j.index.year, j.index.month]).station.transform("size") >= 3]
    g = [j.index.year, j.index.month]
    lg = np.log(j[["station", "F"]])
    a = lg - lg.groupby(g).transform("mean")
    X = j[list(SECTORS)] - j[list(SECTORS)].groupby(g).transform("mean")
    return pd.concat([(a.station - a.F).rename("y"), a.station.rename("a_s"), X], axis=1)


def block_ci(x: pd.Series, rng) -> list:
    blk = ((x.index - x.index.min()).days // 7).to_numpy()
    groups = [x.to_numpy()[blk == b] for b in np.unique(blk)]
    bs = [np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))]).mean() for _ in range(NB)]
    return [round(float(v), 5) for v in np.percentile(bs, [2.5, 97.5])]


def score(D, c, rng):
    yhat = D[list(SECTORS)].to_numpy() @ c
    diff = pd.Series((D.y - yhat) ** 2 - D.y ** 2, index=D.index)
    top = D.a_s >= D.a_s.quantile(0.9)
    return dict(days=int(len(D)), paired=[round(float(diff.mean()), 5), block_ci(diff, rng)],
                r_y_yhat=round(float(np.corrcoef(D.y, yhat)[0, 1]), 3),
                top_decile=dict(n=int(top.sum()), mean_y=round(float(D.y[top].mean()), 3),
                                mean_yhat=round(float(yhat[top.to_numpy()].mean()), 3)))


def main() -> int:
    rng = np.random.default_rng(SEED)
    D = frame()
    fit, held, r3 = D.loc[FIT[0]:FIT[1]], D.loc[HELD[0]:HELD[1]], D.loc[R3[0]:R3[1]]
    c, *_ = np.linalg.lstsq(fit[list(SECTORS)].to_numpy(), fit.y.to_numpy(), rcond=None)
    res = dict(coef=dict(zip(SECTORS, [round(float(v), 4) for v in c])), fit_days=int(len(fit)),
               held=score(held, c, rng), r3=score(r3, c, rng) if len(r3) > 30 else None)
    res["R1"] = "ADOPT" if res["held"]["paired"][1][1] < 0 else "NOT ADOPTED"
    print(json.dumps(res, indent=1))
    tmp = OUT.with_suffix(".tmp.json"); tmp.write_text(json.dumps(res, indent=1), encoding="utf-8"); os.replace(tmp, OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
