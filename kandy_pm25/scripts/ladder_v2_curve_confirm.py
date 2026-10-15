"""ladder_v2_curve_confirm.py -- estimator for the registered confirmation of the same-day station-count curve
(docs/prereg_station_count_curve_confirmation_DRAFT.md). Built on ladder_v2_review_k.py with two changes only:

  1. per-k eligibility: a city contributes every k its pool supports (k <= len(pool) - 2) instead of being dropped
     unless it reaches k = 8. For cities whose pool reaches 10 the arithmetic is identical to review_k.
  2. the M1/M2 mechanism diagnostics (residual coherence rho_1, oracle prediction, distance to the input station)
     from scripts/paper1_wp8a_mechanism.py, computed on the same split.

Modes:
  --parity   run on the 86 discovery cities of review_k_full_percity.csv and require every cal_k / day_k value to
             match it (max |diff| < 1e-9). This is the gate before the code is frozen.
  --score    score the registered fresh panel; refuses unless paper1_curve/REGISTERED.json exists. (Not wired to
             fresh-city ingest yet: see section 9 of the registration draft.)

Out: data/processed/modular/paper1_curve/{curve_<mode>_percity.csv, curve_<mode>_summary.json}
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "scripts"))
warnings.filterwarnings("ignore")

import ladder_v2 as L                                        # noqa: E402
from ladder_frames import SEED                               # noqa: E402
from modular_validation_all import _affine                   # noqa: E402
from src.modular import shrinkage as sh                      # noqa: E402
from paper1_wp8a_mechanism import station_coords, hav, resid, corr   # noqa: E402

KMAX = 8
OUT = REPO / "data" / "processed" / "modular" / "paper1_curve"


def preds(city, st, b0, seed, xy=None):
    rng = np.random.default_rng(seed)
    ids = np.array(sorted(st.station_id.unique())); rng.shuffle(ids)
    n_hold = max(3, len(ids) // 3)
    held, pool = ids[:n_hold], ids[n_hold:]
    kmax = min(KMAX, len(pool) - 2)
    if kmax < 1:
        return None
    daily = lambda k: st[st.station_id.isin(k)].groupby("date").pm25.mean()
    p0 = b0[b0.city == city].set_index("date").bud0
    fr = pd.concat([p0, daily(held).rename("obs")], axis=1).dropna().sort_index()
    if len(fr) < 120:
        return None
    y = daily(pool[-2:]).rename("y")
    j0 = pd.concat([p0, y], axis=1).dropna()
    a0, a1 = _affine(j0.y.to_numpy(), j0.bud0.to_numpy())
    aff = a0 + a1 * fr.bud0.to_numpy()
    P = {"Bud0": fr.bud0.to_numpy()}
    for k in range(1, kmax + 1):
        x = daily(pool[:k]).rename("x")
        j = pd.concat([p0, x, y], axis=1).dropna()
        a, b = _affine(j.y.to_numpy(), j.bud0.to_numpy()) if len(j) >= 30 else (a0, a1)
        P[f"cal{k}"] = a + b * fr.bud0.to_numpy()
        if len(j) > 60:
            A = np.vstack([np.ones(len(j)), j.bud0.to_numpy(), j.x.to_numpy()]).T
            c, *_ = np.linalg.lstsq(A, j.y.to_numpy(), rcond=None)
            xs = x.reindex(fr.index).to_numpy()
            P[f"day{k}"] = np.where(np.isfinite(xs), c[0] + c[1] * fr.bud0.to_numpy() + c[2] * np.nan_to_num(xs), aff)
    diag = {}
    e_obs = resid(fr.obs, p0)
    e_x = resid(daily(pool[:1]).rename("x"), p0)
    diag["rho1"] = corr(e_obs, e_x) if (e_obs is not None and e_x is not None) else np.nan
    if xy is not None:
        hxy = [xy[str(s)] for s in held if str(s) in xy]
        q = xy.get(str(pool[0]))
        if hxy and q:
            diag["dist1_km"] = float(np.median([hav(h, q) for h in hxy]))
    return fr, P, diag


def run(cities, st, b0, splits, xy):
    seeds = [SEED] + [SEED + 1000 * (k + 1) for k in range(splits - 1)]
    arms = [f"{m}{k}" for m in ("cal", "day") for k in range(1, KMAX + 1)]
    cache_p, own, diags = {}, [], []
    for c in cities:
        if c not in st or c not in set(b0.city):
            continue
        for sd in seeds:
            r = preds(c, st[c], b0, sd, xy)
            if r is None:
                continue
            fr, P, dg = r
            cache_p[(c, sd)] = (fr, P)
            diags.append({"city": c, "seed": sd, **dg})
            obs, days = fr.obs.to_numpy(), fr.index.astype(str).to_numpy()
            own.append({"city": c, **{k: sh.optimal_weight(P["Bud0"], P[k], obs, groups=days, seed=sd).w
                                       for k in arms if k in P}})
    W = pd.DataFrame(own).set_index("city")
    rows = []
    for (c, sd), (fr, P) in cache_p.items():
        wg = W.drop(index=c, errors="ignore").median()
        obs = fr.obs.to_numpy()
        r0 = L.losses(P["Bud0"], obs)
        row = {"city": c, "seed": sd}
        for k in arms:
            if k in P and np.isfinite(wg.get(k, np.nan)):
                x = sh.combine(P["Bud0"], P[k], float(wg[k]))
                for Ls, v in L.losses(x, obs).items():
                    row[f"{k}_{Ls}"] = 100 * (r0[Ls] - v) / r0[Ls] if r0[Ls] else np.nan
        rows.append(row)
    S = pd.DataFrame(rows).replace([np.inf, -np.inf], np.nan)
    cols = [c for c in S.columns if c not in ("city", "seed")]
    C = S.groupby("city")[cols].median()
    D = pd.DataFrame(diags).drop(columns="seed").groupby("city").median()
    C = C.join(D)
    if "cal1_rmse" in C and "rho1" in C:
        r2 = np.clip(C.rho1, -0.999, 0.999) ** 2
        C["pred_day1"] = 100 * (1 - (1 - C.cal1_rmse / 100) * np.sqrt(1 - r2))
    return C


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--parity", action="store_true")
    g.add_argument("--score", action="store_true")
    ap.add_argument("--splits", type=int, default=21)
    a = ap.parse_args()
    if a.score and not (OUT / "REGISTERED.json").exists():
        raise SystemExit("refusing to score: paper1_curve/REGISTERED.json missing (registration not lodged)")
    import ladder_v2_fullnet as lf
    lf._point(REPO / "data" / "processed" / "modular" / "fullnet" / "mirror_full")
    import ladder_v2_confirm as lvc
    frame, meta, _, _ = lvc.union("maiac")
    st = frame[0]
    b0 = pd.read_parquet(L.OUTD / "review_bud0_full_loco_b5.parquet"); b0["date"] = pd.to_datetime(b0.date)
    ref = pd.read_csv(L.OUTD / "review_k_full_percity.csv", dtype={"city": str}).set_index("city")
    if a.score:
        raise SystemExit("--score: fresh-panel ingest not wired yet (registration section 9)")
    C = run(list(ref.index), st, b0, a.splits, station_coords())
    OUT.mkdir(parents=True, exist_ok=True)
    C.to_csv(OUT / "curve_parity_percity.csv")
    cols = [f"{m}{k}_rmse" for m in ("cal", "day") for k in range(1, KMAX + 1)]
    common = C.index.intersection(ref.index)
    diff = (C.loc[common, cols] - ref.loc[common, cols]).abs()
    res = {"cities_ref": int(len(ref)), "cities_new": int(len(C)), "common": int(len(common)),
           "max_abs_diff": float(np.nanmax(diff.to_numpy())),
           "nan_mismatch": int((C.loc[common, cols].isna() != ref.loc[common, cols].isna()).to_numpy().sum()),
           "passed": bool(np.nanmax(diff.to_numpy()) < 1e-9 and len(common) == len(ref))}
    p = OUT / "curve_parity_summary.json"
    tmp = p.with_suffix(".json.tmp"); tmp.write_text(json.dumps(res, indent=2), encoding="utf-8"); os.replace(tmp, p)
    print(json.dumps(res, indent=2))
    if not res["passed"]:
        raise SystemExit("PARITY FAILED")


if __name__ == "__main__":
    main()
