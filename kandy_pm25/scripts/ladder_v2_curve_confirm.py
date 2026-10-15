"""ladder_v2_curve_confirm.py -- estimator for the registered confirmation of the same-day station-count curve
(docs/prereg_station_count_curve_confirmation_DRAFT.md). Built on ladder_v2_review_k.py with two changes only:

  1. per-k eligibility: a city contributes every k its pool supports (k <= len(pool) - 2) instead of being dropped
     unless it reaches k = 8. For cities whose pool reaches 10 the arithmetic is identical to review_k.
  2. the M1/M2 mechanism diagnostics (residual coherence rho_1, oracle prediction, distance to the input station)
     from scripts/paper1_wp8a_mechanism.py, computed on the same split.

Modes:
  --parity   run on the 86 discovery cities of review_k_full_percity.csv and require every cal_k / day_k value to
             match it (max |diff| < 1e-9). This is the gate before the code is frozen.
  --score ref|mixed   score the registered fresh panel (refuses unless paper1_curve/REGISTERED.json exists): union
             frame + fresh frame (paper1_curve_ingest.curve_frame), Bud0 refit leave-one-city-out over the union
             (5 learner seeds), the curve on the fresh cities, endpoints() = registration section 5.
  --dry-run-score     endpoints() on the 86 discovery cities from the parity run (no fresh data).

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


R_MARGIN = {"ref": 0.5, "mixed": 0.3}       # H3 margins fixed in the registration (6x and 10x cost per point)
ALPHA, BOOT = 0.05, 4000


def _boot(v, g, rng, n=BOOT):
    v, g = np.asarray(v, float), np.asarray(g).astype(str)
    ok = np.isfinite(v)
    return v[ok], g[ok], L.boot_cluster(v[ok], g[ok], rng, n)


def _holm(p):
    order = np.argsort(p)
    adj = np.empty(len(p))
    run_max = 0.0
    for i, j in enumerate(order):
        run_max = max(run_max, min(1.0, (len(p) - i) * p[j]))
        adj[j] = run_max
    return adj


def endpoints(C, meta, grade, seed=SEED):
    """Registration section 5: H1-H4 (one-sided, Holm), M1, M2, strata. C: per-city table from run()."""
    from paper1_wp8a_mechanism import boot_spearman
    rng = np.random.default_rng(seed)
    C = C.join(meta[["cluster", "band"] + [c for c in ("access",) if c in meta]], how="left")
    g = C.cluster.astype(str)
    r = R_MARGIN[grade]
    stats = {"H1": (C.day1_rmse, True), "H2": (C.day2_rmse - C.day1_rmse, True),
             "H3": ((C.day5_rmse - C.day2_rmse) - r * C.day1_rmse, False) if "day5_rmse" in C else (None, False),
             "H4": (C.day2_rmse - C.cal2_rmse, True)}
    res, pv = {}, []
    for h, (v, greater) in stats.items():
        if v is None or v.notna().sum() < 3:
            res[h] = {"n": int(0 if v is None else v.notna().sum()), "status": "not testable"}
            pv.append(1.0)
            continue
        vv, gg, b = _boot(v, g, rng)
        p = float(np.mean(b <= 0)) if greater else float(np.mean(b >= 0))
        res[h] = {"n": int(len(vv)), "clusters": int(len(set(gg))), "median": float(np.median(vv)),
                  "cluster95": [float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))],
                  "p_one_sided": p, "direction": "> 0" if greater else "< 0"}
        pv.append(p)
    adj = _holm(np.array(pv))
    for h, a_ in zip(stats, adj):
        if "median" in res[h]:
            res[h]["p_holm"] = float(a_)
            res[h]["supported"] = bool(a_ <= ALPHA)
    res["H3"]["margin_r"] = r
    res["H3"]["cost_ratio"] = 3 / r
    if "pred_day1" in C and C[["day1_rmse", "pred_day1"]].dropna().shape[0] >= 4:
        m1 = boot_spearman(C.pred_day1, C.day1_rmse, g.to_numpy(), rng, BOOT)
        res["M1"] = {**m1, "supported": bool(m1["cluster95"][0] > 0.5)}
    if "dist1_km" in C and C.dist1_km.notna().sum() >= 4:
        m2 = boot_spearman(np.log(C.dist1_km), C.day1_rmse, g.to_numpy(), rng, BOOT)
        res["M2"] = {**m2, "supported": bool(-0.3 < m2["cluster95"][0] and m2["cluster95"][1] < 0.3)}
    strata = {"tropical": C.band.isin(["tropical", "deep_tropical"])}
    if "access" in C:
        strata["A1_only"] = C.access == "A1"
    res["strata"] = {}
    for name, mask in strata.items():
        res["strata"][name] = {"n": int(mask.sum()),
                               **{k: (float(v[mask].median()) if v is not None and v[mask].notna().any() else None)
                                  for k, (v, _) in stats.items()}}
    res["curve_median"] = {f"k{k}": float(C[f"day{k}_rmse"].median()) for k in range(1, KMAX + 1)
                           if f"day{k}_rmse" in C and C[f"day{k}_rmse"].notna().any()}
    return res


def _dump(obj, name):
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / name
    tmp = p.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(obj, indent=2), encoding="utf-8")
    os.replace(tmp, p)
    print(json.dumps(obj, indent=2))


def score(grade, splits):
    import paper1_curve_ingest as pci
    reg = pci.require_registered()
    import ladder_v2_fullnet as lf
    lf._point(REPO / "data" / "processed" / "modular" / "fullnet" / "mirror_full")
    import ladder_v2_confirm as lvc
    frame, meta, _, _ = lvc.union("maiac")
    st, p, met, geo_f, sat = frame
    fst, fp, fmeta, dropped = pci.curve_frame(grade, "maiac", met, geo_f, sat)
    feats = met + geo_f + sat
    p_all = pd.concat([p, fp[[c for c in p.columns if c in fp.columns]]], ignore_index=True)
    cache = OUT / f"bud0_union_{grade}_b5.parquet"
    if cache.exists():
        b0 = pd.read_parquet(cache)
        b0["date"] = pd.to_datetime(b0.date)
    else:
        b0 = L.bagged_bud0(p_all, feats, 5)
        tmp = cache.with_suffix(".tmp.parquet")
        b0.to_parquet(tmp)
        os.replace(tmp, cache)
    C = run(list(fst), {**st, **fst}, b0, splits, station_coords())
    C.to_csv(OUT / f"curve_score_{grade}_percity.csv")
    res = {"grade": grade, "registration": reg, "cities_scored": int(len(C)),
           "dropped": dropped, **endpoints(C, fmeta, grade)}
    _dump(res, f"curve_score_{grade}_summary.json")


def dry_run_score():
    """No fresh data: endpoints() on the 86 discovery cities from the parity run (exercises every code path)."""
    C = pd.read_csv(OUT / "curve_parity_percity.csv", dtype={"city": str}).set_index("city")
    ref = pd.read_csv(L.OUTD / "review_k_full_percity.csv", dtype={"city": str}).set_index("city")
    meta = ref[["cluster", "band"]].assign(access="A3")
    _dump({"status": "DRY RUN on discovery cities (no fresh data)", **endpoints(C, meta, "ref")},
          "curve_dryrun_score_summary.json")


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--parity", action="store_true")
    g.add_argument("--score", choices=["ref", "mixed"])
    g.add_argument("--dry-run-score", action="store_true")
    ap.add_argument("--splits", type=int, default=21)
    a = ap.parse_args()
    if a.score:
        return score(a.score, a.splits)
    if a.dry_run_score:
        return dry_run_score()
    import ladder_v2_fullnet as lf
    lf._point(REPO / "data" / "processed" / "modular" / "fullnet" / "mirror_full")
    import ladder_v2_confirm as lvc
    frame, meta, _, _ = lvc.union("maiac")
    st = frame[0]
    b0 = pd.read_parquet(L.OUTD / "review_bud0_full_loco_b5.parquet")
    b0["date"] = pd.to_datetime(b0.date)
    ref = pd.read_csv(L.OUTD / "review_k_full_percity.csv", dtype={"city": str}).set_index("city")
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
    _dump(res, "curve_parity_summary.json")
    if not res["passed"]:
        raise SystemExit("PARITY FAILED")


if __name__ == "__main__":
    main()
