"""v5_baselines_a2.py -- spec addendum A2 (docs/spec_v5_addendum_A2_baselines_2026-12-15.md).
B0 prior alone (c_prior_anchored), B1 ridge MOS on the V5 label and features (LOYO), vs V5 (A1 seed mean) at CEA.
Out: data/processed/experiments/v5_audit_2026-12-15/a2/result_a2.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "scripts"))
import v5_corrected_rebuild as V                                             # noqa: E402

OUT = V.EXP / "a2"
SAT = ["aod_maiac", "tropomi_no2_mol_m2", "no2_blh_ratio"]


def design(df, med, sensors, mu=None, sd=None):
    X = df[[c for c in V.FEATS if c != "sensor_id"]].copy()
    for c in SAT:
        X[f"miss_{c}"] = X[c].isna().astype(float)
    X = X.fillna(med)
    for s in sensors:
        X[f"s_{s}"] = (df.sensor_id == s).astype(float)
    if mu is None:
        mu, sd = X.mean(), X.std().replace(0, 1)
    return ((X - mu) / sd).to_numpy(), mu, sd


def main():
    OUT.mkdir(parents=True, exist_ok=True); rng = np.random.default_rng(V.SEED + 3)
    res = {"spec": (V.EXP / "SPEC_SHA256.txt").read_text().strip().splitlines()}
    d = V.kandy_frame(V.colombo_fit()); sensors = sorted(d.sensor_id.unique())
    grids = {y: pd.read_parquet(V.GRIDS / f"inference_grid_{y}_s12451.parquet") for y in V.YEARS}
    for g in grids.values():
        g["datetime_utc"] = pd.to_datetime(g.datetime_utc, utc=True)
    b0, b1 = [], []
    for y in V.YEARS:
        a = pd.Timestamp(f"{y}-01-01", tz="UTC") - pd.Timedelta(days=14); b = pd.Timestamp(f"{y + 1}-01-01", tz="UTC") + pd.Timedelta(days=14)
        tr = d[(d.datetime_utc < a) | (d.datetime_utc >= b)]
        med = tr[[c for c in V.FEATS if c != "sensor_id"]].median()
        X, mu, sd = design(tr, med, sensors)
        m = Ridge(alpha=1.0).fit(X, (tr.label_v5 - tr.c_prior_anchored).to_numpy())
        g = grids[y]; Xg, _, _ = design(g, med, sensors, mu, sd)
        b1.append(pd.DataFrame({"t": g.datetime_utc, "mid": g.c_prior_anchored.to_numpy() + m.predict(Xg)}))
        b0.append(pd.DataFrame({"t": g.datetime_utc, "mid": g.c_prior_anchored.to_numpy()}))
    vd = V.vand(); target = vd.loc[V.YEARS, "basin_mean"].mean()
    out = {}
    for nm, parts in (("B0_prior", b0), ("B1_ridge_MOS", b1)):
        S = pd.concat(parts, ignore_index=True); S["mid"] = S.mid.clip(lower=0.5) * target / S.mid.clip(lower=0.5).mean()
        out[nm] = S
    oh = V.cea_hourly(); od = V.daily(oh)
    v5 = pd.read_parquet(V.EXP / "a1" / "T_V5_seedmean.parquet"); v5["t"] = pd.to_datetime(v5.t, utc=True)
    v5d = V.daily(V.to_local(v5, "mid"))
    sc = {}
    for nm, S in out.items():
        xh = V.to_local(S, "mid"); xd = V.daily(xh)
        sc[nm] = {w: V.metrics(xd[(xd.index >= a) & (xd.index <= b)], od) for w, (a, b) in V.WIN.items()}
        sc[nm]["diurnal"] = V.diurnal(xh, oh)
        sc[nm]["V5_minus_this"] = {w: V.paired(v5d[(v5d.index >= a) & (v5d.index <= b)], xd, od, rng) for w, (a, b) in V.WIN.items()}
        print(nm, json.dumps(sc[nm]["all"]), json.dumps(sc[nm]["V5_minus_this"]["all"]), flush=True)
    res["scores"] = sc
    (OUT / "result_a2.json").write_text(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
