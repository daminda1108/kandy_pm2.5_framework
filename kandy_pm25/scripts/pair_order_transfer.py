"""pair_order_transfer.py -- can a model learned in OTHER cities tell which of two neighbouring places is dirtier?
(2026-10-29, exploratory; rules below written and committed BEFORE the first run.)

Question (user): the programme's aim is to learn pollution behaviour where sensors are dense and apply it to Kandy.
For two Kandy towns 3-10 km apart (Peradeniya vs Kandy, Halloluwa vs Katugastota) the useful quantity is not a
correlation over all stations but the PAIRWISE ORDER: how often does a transferred model pick the dirtier one?

Data: data/processed/modular/lur_predictors.csv -- 636 stations, 47 cities, long-run mean PM2.5 (`pm`) and ~60
sensorless predictors (NDVI, tree, water, population, built-up, non-residential, night lights, land cover at
100/300/1000/2400 m; major/medium/minor road length at 50-1000 m; distance to a major road). As in lur_fit.py R3,
predictors are standardised WITHIN each city, and the target is the station's log departure from its city mean, so the
model can only learn within-city contrasts.

Models (each fitted leave-one-CITY-out, i.e. on the 46 other cities):
  M_ridge  ridge regression on all predictors (alpha 10, fixed in advance)
  M_three  ridge on three a-priori predictors: pop_2400, ntl_1000, road_major_1000
  M_pop    single proxy pop_2400 (the R3 benchmark)
Pairs: every pair of stations in the held-out city 3-10 km apart (sensitivity: all pairs; pairs whose true ratio > 1.10).
Score: pairwise accuracy = share of pairs where the predicted order matches the observed order; 95 % interval by
bootstrap over cities (4,000 draws, seed 20261029). Calibration: accuracy by tercile of |predicted log difference|.

Decision rules (fixed before running):
  R1  M_ridge accuracy lower bound > 0.55 -> weak transferable ordering: the webapp may show a calibrated chance
      ("about k in 10 that A is the dirtier") taken from the calibration bin, once Kandy town predictors exist.
  R2  interval includes 0.50 -> no transferable ordering; the webapp keeps "cannot tell".
  R3  reported also for the tropical + deep-tropical subset (Kandy's band) and, separately, for pairs with a real
      contrast (> 10 %); a pass that holds only in one of these is described, not adopted.
Out: data/processed/modular/pair_order_transfer.json, pair_order_pairs.csv
"""
from __future__ import annotations

import json
import os
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
MOD = REPO / "data" / "processed" / "modular"
ALPHA, NB, SEED = 10.0, 4000, 20261029
THREE = ["pop_2400", "ntl_1000", "road_major_1000"]


def km(la1, lo1, la2, lo2):
    p = np.pi / 180
    a = np.sin((la2 - la1) * p / 2) ** 2 + np.cos(la1 * p) * np.cos(la2 * p) * np.sin((lo2 - lo1) * p / 2) ** 2
    return 12742 * np.arcsin(np.sqrt(a))


def ridge(X, y, alpha):
    Xc = np.column_stack([np.ones(len(X)), X])
    I = np.eye(Xc.shape[1]); I[0, 0] = 0
    return np.linalg.solve(Xc.T @ Xc + alpha * I, Xc.T @ y)


def prepare():
    d = pd.read_csv(MOD / "lur_predictors.csv")
    d = d[d.pm > 0].copy()
    feats = [c for c in d.columns if c not in ("city", "band", "src", "station_id", "lat", "lon", "pm")]
    d["y"] = np.log(d.pm) - d.groupby("city").pm.transform(lambda s: np.log(s).mean())
    Z = d.groupby("city")[feats].transform(lambda s: (s - s.mean()) / s.std() if s.std() > 0 else s * 0)
    d[feats] = Z.fillna(0.0)
    return d, feats


def loco(d, cols):
    pred = pd.Series(np.nan, index=d.index)
    for c in d.city.unique():
        tr, te = d[d.city != c], d[d.city == c]
        if cols == ["pop_2400"]:
            pred[te.index] = te["pop_2400"].to_numpy()
            continue
        b = ridge(tr[cols].to_numpy(), tr.y.to_numpy(), ALPHA)
        pred[te.index] = b[0] + te[cols].to_numpy() @ b[1:]
    return pred


def pairs(d, preds):
    rows = []
    for c, g in d.groupby("city"):
        for i, j in combinations(g.index, 2):
            dist = float(km(g.lat[i], g.lon[i], g.lat[j], g.lon[j]))
            r = dict(city=c, band=g.band[i], km=dist, true=g.y[i] - g.y[j])
            for m, p in preds.items():
                r[m] = p[i] - p[j]
            rows.append(r)
    return pd.DataFrame(rows)


def acc(p, m):
    ok = np.sign(p[m]) == np.sign(p.true)
    return float(ok[p[m] != 0].mean()) if len(p) else float("nan")


def boot(p, m, rng):
    groups = [g for _, g in p.groupby("city")]
    vals = [acc(pd.concat([groups[k] for k in rng.integers(0, len(groups), len(groups))]), m) for _ in range(NB)]
    return [round(float(x), 3) for x in np.nanpercentile(vals, [2.5, 97.5])]


def main() -> int:
    rng = np.random.default_rng(SEED)
    d, feats = prepare()
    preds = {"M_ridge": loco(d, feats), "M_three": loco(d, THREE), "M_pop": loco(d, ["pop_2400"])}
    P = pairs(d, preds)
    P.to_csv(MOD / "pair_order_pairs.csv", index=False)
    subsets = {"3-10 km": P[(P.km >= 3) & (P.km <= 10)], "all distances": P,
               "3-10 km, true contrast > 10 %": P[(P.km >= 3) & (P.km <= 10) & (P.true.abs() > np.log(1.10))],
               "3-10 km, tropical + deep tropical": P[(P.km >= 3) & (P.km <= 10) & P.band.isin(["tropical", "deep_tropical"])]}
    out = {"stations": int(len(d)), "cities": int(d.city.nunique()), "rules": "R1/R2/R3 in the docstring", "results": {}}
    for name, s in subsets.items():
        out["results"][name] = {"pairs": int(len(s)), "cities": int(s.city.nunique())}
        for m in preds:
            out["results"][name][m] = {"accuracy": round(acc(s, m), 3), "ci95": boot(s, m, rng)}
        print(f"{name:36s} pairs {len(s):5d}  " + "  ".join(
            f"{m} {out['results'][name][m]['accuracy']:.3f} {out['results'][name][m]['ci95']}" for m in preds), flush=True)
    s = subsets["3-10 km"]
    q = s.M_ridge.abs().quantile([1 / 3, 2 / 3]).to_numpy()
    cal = []
    for lo, hi, lab in ((0, q[0], "small"), (q[0], q[1], "medium"), (q[1], np.inf, "large")):
        b = s[(s.M_ridge.abs() >= lo) & (s.M_ridge.abs() < hi)]
        cal.append({"predicted_gap": lab, "log_gap_range": [round(float(lo), 3), round(float(min(hi, 9)), 3)],
                    "pairs": int(len(b)), "accuracy": round(acc(b, "M_ridge"), 3), "ci95": boot(b, "M_ridge", rng)})
    out["calibration_3_10km_M_ridge"] = cal
    print("calibration:", cal, flush=True)
    lb = out["results"]["3-10 km"]["M_ridge"]["ci95"][0]
    out["verdict"] = "R1 weak transferable ordering" if lb > 0.55 else ("R2 no transferable ordering" if lb <= 0.5 else
                                                                         "between: above chance but below the R1 bar")
    print("verdict:", out["verdict"], flush=True)
    p = MOD / "pair_order_transfer.json"; tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(out, indent=1), encoding="utf-8"); os.replace(tmp, p)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
