"""Cluster-bootstrap CIs for the DEPLOYED temporal anchor: the lag-free LGBM (pooled hourly LOMO R2 0.327).

Companion to bootstrap_v3_r2.py, which covers the retired lagged blend (0.581). Resamples station-month folds
(rows within a fold are not independent), B=2000, three seeds. Coverage is reported pre-conformal over all
rows and post-conformal over the rows the split-conformal file scores. Writes
data/processed/stage1_v3/training/bootstrap_lagfree_ci.json.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TR = ROOT / "data/processed/stage1_v3/training"
B, SEEDS = 2000, (20261026, 1, 2)

r2 = lambda a, b: 1 - ((a - b) ** 2).sum() / ((a - a.mean()) ** 2).sum()
rmse = lambda a, b: float(np.sqrt(np.mean((a - b) ** 2)))


def daily_r(df):
    g = df.assign(day=pd.to_datetime(df.datetime_utc).dt.floor("D")).groupby(["sensor_id", "day"])
    d = g[["pm25_observed", "pm25_pred_q50"]].mean()
    return float(np.corrcoef(d.pm25_observed, d.pm25_pred_q50)[0, 1])


def boot(df, stats):
    folds = df.fold.to_numpy(); uf = np.unique(folds)
    idx = {f: np.where(folds == f)[0] for f in uf}
    out = {k: [] for k in stats}
    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        for _ in range(B):
            sub = df.iloc[np.concatenate([idx[f] for f in rng.choice(uf, len(uf), replace=True)])]
            for k, fn in stats.items():
                out[k].append(fn(sub))
    res = {}
    for k, fn in stats.items():
        v = np.array(out[k]); per_seed = v.reshape(len(SEEDS), B)
        res[k] = {"point": round(fn(df), 4), "ci95": [round(float(x), 4) for x in np.percentile(v, [2.5, 97.5])],
                  "ci95_by_seed": [[round(float(x), 4) for x in np.percentile(s, [2.5, 97.5])] for s in per_seed]}
    return res, len(uf)


lf = pd.read_parquet(TR / "predictions_lomo_v3_lgbm_lagfree.parquet").dropna(subset=["pm25_observed", "pm25_pred_q50"])
stats = {
    "r2": lambda d: r2(d.pm25_observed.to_numpy(), d.pm25_pred_q50.to_numpy()),
    "rmse": lambda d: rmse(d.pm25_observed.to_numpy(), d.pm25_pred_q50.to_numpy()),
    "cov90_preconformal": lambda d: float(((d.pm25_observed >= d.pm25_pred_q05) & (d.pm25_observed <= d.pm25_pred_q95)).mean()),
}
res_all, nf = boot(lf, stats)

cf = pd.read_parquet(TR / "predictions_lomo_v3_lgbm_conformal.parquet").dropna(subset=["pm25_observed"])
res_cf, nf_cf = boot(cf, {"cov90_postconformal": lambda d: float(d.covered_post.mean())})

# daily r is slower (groupby); fewer replicates, one seed
rng = np.random.default_rng(SEEDS[0]); folds = lf.fold.to_numpy(); uf = np.unique(folds)
idx = {f: np.where(folds == f)[0] for f in uf}
dr = [daily_r(lf.iloc[np.concatenate([idx[f] for f in rng.choice(uf, len(uf), replace=True)])]) for _ in range(500)]

out = {"model": "lgbm_v3_quantile lag-free (deployed T anchor)", "n_obs": int(len(lf)), "n_folds": int(nf),
       "B_per_seed": B, "seeds": list(SEEDS), **res_all,
       "cov90_postconformal": {**res_cf["cov90_postconformal"], "n_obs": int(len(cf)), "n_folds": int(nf_cf)},
       "daily_r": {"point": round(daily_r(lf), 4), "ci95": [round(float(x), 4) for x in np.percentile(dr, [2.5, 97.5])],
                   "B": 500}}
(TR / "bootstrap_lagfree_ci.json").write_text(json.dumps(out, indent=2))
print(json.dumps(out, indent=2))
