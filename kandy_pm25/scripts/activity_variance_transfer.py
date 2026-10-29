"""activity_variance_transfer.py -- can activity layers (roads, buildings, population, night lights) tell HOW FAR a
place departs from its city average, even though they cannot tell which of two places is dirtier (F.159)?
(2026-10-29, exploratory; rules written and committed BEFORE the first run.)

User's idea: use road maps, buildings, traffic and cooking activity to gauge spatial VARIANCE. F.159 tested direction
(coin flip at 3-10 km). This tests size: for a station, the magnitude of its log departure from the city mean, |y|.

Data: data/processed/modular/lur_predictors.csv (636 stations, 47 cities), predictors standardised within city.
Model: ridge (alpha 10) predicting |y| from the predictors, leave-one-CITY-out; also |y| from activity intensity alone
(the mean of the within-city z-scores of pop_1000, built_1000, ntl_1000, road_major_1000, road_minor_1000).
Score: (a) Spearman rho between predicted and true |y| in each held-out city, median over cities with >= 8 stations;
(b) pairwise: for station pairs in the held-out city, how often the model picks the one that departs MORE.
95 % intervals by bootstrap over cities (4,000 draws, seed 20261029).

Rules (fixed before running):
  V1 pairwise accuracy lower bound > 0.55 -> activity layers can gauge where departures are larger: the app may show
     a place's likely spread as wider or narrower than the 13 % typical value (F.158), never its direction.
  V2 interval includes 0.50 -> activity layers do not gauge spatial variance either; the app keeps one typical spread.
Out: data/processed/modular/activity_variance_transfer.json
"""
from __future__ import annotations

import json
import os
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

REPO = Path(__file__).resolve().parents[1]
MOD = REPO / "data" / "processed" / "modular"
ALPHA, NB, SEED = 10.0, 4000, 20261029
ACT = ["pop_1000", "built_1000", "ntl_1000", "road_major_1000", "road_minor_1000"]


def ridge(X, y, alpha):
    Xc = np.column_stack([np.ones(len(X)), X]); I = np.eye(Xc.shape[1]); I[0, 0] = 0
    return np.linalg.solve(Xc.T @ Xc + alpha * I, Xc.T @ y)


def main() -> int:
    rng = np.random.default_rng(SEED)
    d = pd.read_csv(MOD / "lur_predictors.csv"); d = d[d.pm > 0].copy()
    feats = [c for c in d.columns if c not in ("city", "band", "src", "station_id", "lat", "lon", "pm")]
    d["y"] = np.log(d.pm) - d.groupby("city").pm.transform(lambda s: np.log(s).mean())
    d["ay"] = d.y.abs()
    d[feats] = d.groupby("city")[feats].transform(lambda s: (s - s.mean()) / s.std() if s.std() > 0 else s * 0).fillna(0)
    pred = pd.Series(np.nan, index=d.index)
    for c in d.city.unique():
        tr, te = d[d.city != c], d[d.city == c]
        b = ridge(tr[feats].to_numpy(), tr.ay.to_numpy(), ALPHA)
        pred[te.index] = b[0] + te[feats].to_numpy() @ b[1:]
    d["p_ridge"] = pred
    d["p_act"] = d[ACT].mean(axis=1)                      # no fitting: activity intensity itself
    res = {"stations": int(len(d)), "cities": int(d.city.nunique()), "rules": "V1/V2 in the docstring"}
    for m in ("p_ridge", "p_act"):
        rhos = {c: stats.spearmanr(g[m], g.ay).statistic for c, g in d.groupby("city") if len(g) >= 8}
        rows = []
        for c, g in d.groupby("city"):
            for i, j in combinations(g.index, 2):
                if g.ay[i] != g.ay[j] and g[m][i] != g[m][j]:
                    rows.append((c, (g[m][i] > g[m][j]) == (g.ay[i] > g.ay[j])))
        P = pd.DataFrame(rows, columns=["city", "ok"])
        groups = [x.ok.to_numpy() for _, x in P.groupby("city")]
        bs = [np.concatenate([groups[k] for k in rng.integers(0, len(groups), len(groups))]).mean() for _ in range(NB)]
        rv = np.array(list(rhos.values()))
        rb = [np.nanmedian(rv[rng.integers(0, len(rv), len(rv))]) for _ in range(NB)]
        res[m] = {"pairwise_accuracy": round(float(P.ok.mean()), 3),
                  "pairwise_ci95": [round(float(x), 3) for x in np.percentile(bs, [2.5, 97.5])],
                  "median_city_spearman": round(float(np.nanmedian(rv)), 3),
                  "spearman_ci95": [round(float(x), 3) for x in np.nanpercentile(rb, [2.5, 97.5])],
                  "cities_scored": int(len(rv)), "pairs": int(len(P))}
        print(m, res[m], flush=True)
    lb = res["p_ridge"]["pairwise_ci95"][0]
    res["verdict"] = "V1 activity gauges spatial variance" if lb > 0.55 else (
        "V2 no" if lb <= 0.5 else "between: above chance, below the V1 bar")
    print("verdict:", res["verdict"])
    p = MOD / "activity_variance_transfer.json"; tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(res, indent=1), encoding="utf-8"); os.replace(tmp, p)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
