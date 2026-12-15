"""v5_seeds_forward.py -- spec addendum A1 (docs/spec_v5_addendum_seeds_forward_2026-12-15.md, sha in SPEC_SHA256.txt).

A1-a: V5 leave-one-year-out with LightGBM random_state 1, 2, 3; per-seed and seed-mean scores; month-block bootstrap
      intervals on r, within-month r, monthly r (V5 seed mean and CAMS) and on the within-month r difference.
A1-b: out-of-time test. V5 trained on labels before 2023-12-18 UTC (3 seeds), predicted on 2024-01 -> 2025-08, scored
      against CEA. Writes only to data/processed/experiments/v5_audit_2026-12-15/a1/.
Usage: python scripts/v5_seeds_forward.py [--retrain]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "scripts"))
import lightgbm as lgb                                                       # noqa: E402
import v5_corrected_rebuild as V                                             # noqa: E402

OUT = V.EXP / "a1"
SEEDS = (1, 2, 3)
FWD_CUT = pd.Timestamp("2023-12-18", tz="UTC")
FWD_WIN = ("2024-01-01", "2025-08-31")


def train(d, col, seed):
    X, y = d[V.FEATS], (d[col] - d.c_prior_anchored).to_numpy()
    return {q: lgb.LGBMRegressor(alpha=q, random_state=seed, **V.LGBM_PARAMS).fit(X, y, categorical_feature=["sensor_id"])
            for q in V.QUANTILES}


def loyo(d, grids, seed):
    oof, fo = [], []
    for y in V.YEARS:
        a = pd.Timestamp(f"{y}-01-01", tz="UTC") - pd.Timedelta(days=14)
        b = pd.Timestamp(f"{y + 1}-01-01", tz="UTC") + pd.Timedelta(days=14)
        m = train(d[(d.datetime_utc < a) | (d.datetime_utc >= b)], "label_v5", seed)
        lo, mid, hi = V.predict(m, grids[y]); oof.append(pd.DataFrame({"t": grids[y].datetime_utc, "lo": lo, "mid": mid, "hi": hi}))
        te = d[(d.datetime_utc >= pd.Timestamp(f"{y}-01-01", tz="UTC")) & (d.datetime_utc < pd.Timestamp(f"{y + 1}-01-01", tz="UTC"))]
        l2, m2, h2 = V.predict(m, te)
        fo.append(pd.DataFrame({"t": te.datetime_utc.values, "sensor": te.sensor_id.values, "obs": te.label_v5.values,
                                "lo": l2, "mid": m2, "hi": h2}))
    return pd.concat(oof, ignore_index=True), pd.concat(fo, ignore_index=True)


def mean_frames(fs):
    out = fs[0][[c for c in ("t", "sensor", "obs") if c in fs[0].columns]].copy()
    for f in fs[1:]:
        assert (f["t"].to_numpy() == out["t"].to_numpy()).all()
    for c in ("lo", "mid", "hi"):
        out[c] = np.mean([f[c].to_numpy() for f in fs], axis=0)
    return out


def boot_r(x, o, rng, nb=V.NB):
    """month-block bootstrap of r, within-month r, monthly r."""
    J = pd.concat([x.rename("x"), o.rename("o")], axis=1).dropna(); J = J[(J > 0).all(axis=1)]
    ym = J.index.to_period("M").astype(str).to_numpy(); ub = np.unique(ym); idx = {u: np.where(ym == u)[0] for u in ub}

    def stats(K, blocks):
        a = K.o - K.o.groupby(blocks).transform("mean"); b = K.x - K.x.groupby(blocks).transform("mean")
        ms = K.groupby(blocks).mean()
        return np.corrcoef(K.x, K.o)[0, 1], np.corrcoef(a, b)[0, 1], np.corrcoef(ms.x, ms.o)[0, 1]
    pt = stats(J, ym); bs = []
    for _ in range(nb):
        pick = rng.choice(ub, len(ub)); ii = np.concatenate([idx[u] for u in pick])
        lab = np.concatenate([[f"{k}_{u}"] * len(idx[u]) for k, u in enumerate(pick)])   # resampled blocks stay distinct
        K = J.iloc[ii].reset_index(drop=True); bs.append(stats(K, lab))
    bs = np.array(bs)
    return {k: {"est": round(float(pt[i]), 3), "ci95": [round(float(np.nanpercentile(bs[:, i], 2.5)), 3),
                                                         round(float(np.nanpercentile(bs[:, i], 97.5)), 3)]}
            for i, k in enumerate(("r", "within_month_r", "monthly_r"))}, bs


def build_grid(year):
    p = OUT / f"inference_grid_{year}_s12451.parquet"
    if p.exists():
        return pd.read_parquet(p)
    from src.stage1_satml.features.build_dataset_v3_hourly import build
    g = build(dry_run=True, inference_grid={"year": year, "sensor_id": 12451})
    g.to_parquet(p, index=False); return g


def score_window(S, oh, od, cams, geos, clim, prod, rng, win):
    a, b = win; xh = V.to_local(S, "mid"); xh = xh[(xh.index >= a) & (xh.index < pd.Timestamp(b) + pd.Timedelta(days=1))]
    xd = V.daily(xh); o = od[(od.index >= a) & (od.index <= b)]
    r = {"V5": V.metrics(xd, o)}
    for nm, x in (("CAMS", cams), ("GEOS-CF", geos), ("CEA_climatology", clim), ("production_T_desc", prod)):
        if x is not None:
            r[nm] = V.metrics(x[(x.index >= a) & (x.index <= b)], o)
    r["E1_V5_minus_CAMS"] = V.paired(xd, cams, o, rng)
    r["E1_V5_minus_GEOSCF"] = V.paired(xd, geos, o, rng)
    r["diurnal"] = V.diurnal(xh, oh); r["coverage"] = V.coverage(S, oh[(oh.index >= a) & (oh.index < pd.Timestamp(b) + pd.Timedelta(days=1))])
    r["bootstrap_V5"], _ = boot_r(xd, o, rng); r["bootstrap_CAMS"], _ = boot_r(cams, o, rng)
    return r


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(V.SEED + 1)
    res = {"spec": (V.EXP / "SPEC_SHA256.txt").read_text().strip().splitlines()}
    fit = V.colombo_fit(); d = V.kandy_frame(fit)
    grids = {y: pd.read_parquet(V.GRIDS / f"inference_grid_{y}_s12451.parquet") for y in V.YEARS}
    for g in grids.values():
        g["datetime_utc"] = pd.to_datetime(g.datetime_utc, utc=True)
    oh = V.cea_hourly(); od = V.daily(oh)
    pre = od[(od.index >= V.WIN["pre"][0]) & (od.index <= V.WIN["pre"][1])]

    # ---- A1-a ----
    runs = {}
    for s in SEEDS:
        f1, f2 = OUT / f"loyo_seed{s}.parquet", OUT / f"fectoof_seed{s}.parquet"
        if f1.exists() and f2.exists() and "--retrain" not in sys.argv:
            runs[s] = (pd.read_parquet(f1), pd.read_parquet(f2))
        else:
            runs[s] = loyo(d, grids, s); runs[s][0].to_parquet(f1); runs[s][1].to_parquet(f2)
        print("seed", s, "done", flush=True)
    G = pd.concat([grids[y][["datetime_utc", "cams_pm25_raw", "geos_cf_pm25_raw"]] for y in V.YEARS]).rename(columns={"datetime_utc": "t"})
    cams, geos = V.daily(V.to_local(G, "cams_pm25_raw")), V.daily(V.to_local(G, "geos_cf_pm25_raw"))
    a1 = {}
    for s in SEEDS:
        ks = V.conformal_k(runs[s][1]); S = V.post(runs[s][0], "C8", ks); xd = V.daily(V.to_local(S, "mid"))
        a1[f"seed{s}"] = {"conformal_k": ks, "metrics_all": V.metrics(xd, od),
                          "E1": {w: V.paired(xd[(xd.index >= a) & (xd.index <= b)], cams, od, rng) for w, (a, b) in V.WIN.items()},
                          "coverage": V.coverage(S, oh), "diurnal": V.diurnal(V.to_local(S, "mid"), oh)}
    fo_mean = mean_frames([runs[s][1] for s in SEEDS]); ks_m = V.conformal_k(fo_mean)
    Sm = V.post(mean_frames([runs[s][0] for s in SEEDS]), "C8", ks_m); Sm.to_parquet(OUT / "T_V5_seedmean.parquet")
    xd = V.daily(V.to_local(Sm, "mid"))
    bv, bsv = boot_r(xd, od, np.random.default_rng(7)); bc, bsc = boot_r(cams, od, np.random.default_rng(7))
    a1["seed_mean"] = {"conformal_k": ks_m, "metrics": {w: V.metrics(xd[(xd.index >= a) & (xd.index <= b)], od) for w, (a, b) in V.WIN.items()},
                       "E1": {w: V.paired(xd[(xd.index >= a) & (xd.index <= b)], cams, od, rng) for w, (a, b) in V.WIN.items()},
                       "coverage": V.coverage(Sm, oh), "diurnal": V.diurnal(V.to_local(Sm, "mid"), oh),
                       "bootstrap_V5": bv, "bootstrap_CAMS": bc}
    # same-draw difference (same rng seed -> same month draws, same common-day set needed)
    J = pd.concat([xd.rename("x"), cams.rename("c"), od.rename("o")], axis=1).dropna(); J = J[(J > 0).all(axis=1)]
    _, b1 = boot_r(J.x, J.o, np.random.default_rng(11)); _, b2 = boot_r(J.c, J.o, np.random.default_rng(11))
    dd = b1[:, 1] - b2[:, 1]
    a1["seed_mean"]["within_month_r_diff_V5_minus_CAMS"] = {"ci95": [round(float(np.nanpercentile(dd, 2.5)), 3), round(float(np.nanpercentile(dd, 97.5)), 3)]}
    res["A1a"] = a1; print(json.dumps(a1["seed_mean"]["E1"]), flush=True)

    # ---- A1-b ----
    grids_f = {}
    for y in (2024, 2025):
        g = pd.read_parquet(V.GRIDS / f"inference_grid_{y}_s12451.parquet")
        g["datetime_utc"] = pd.to_datetime(g.datetime_utc, utc=True)
        grids_f[y] = g[g.datetime_utc < pd.Timestamp("2025-08-31 18:30", tz="UTC")].reset_index(drop=True)
    res["A1b_grid_nonnull"] = {y: {c: round(float(g[c].notna().mean()), 3) for c in V.FEATS + ["c_prior_anchored"]} for y, g in grids_f.items()}
    dtr = d[d.datetime_utc < FWD_CUT]
    res["A1b_train_rows"] = int(len(dtr)); res["A1b_train_last"] = str(dtr.datetime_utc.max())
    fw, ins = [], []
    for s in SEEDS:
        p = OUT / f"forward_seed{s}.parquet"; p2 = OUT / f"forward_insample_seed{s}.parquet"
        if p.exists() and p2.exists() and "--retrain" not in sys.argv:
            fw.append(pd.read_parquet(p)); ins.append(pd.read_parquet(p2)); continue
        m = train(dtr, "label_v5", s)
        a = []
        for y, g in grids_f.items():
            lo, mid, hi = V.predict(m, g); a.append(pd.DataFrame({"t": g.datetime_utc, "lo": lo, "mid": mid, "hi": hi}))
        b = []
        for y in V.YEARS:
            lo, mid, hi = V.predict(m, grids[y]); b.append(pd.DataFrame({"t": grids[y].datetime_utc, "lo": lo, "mid": mid, "hi": hi}))
        fw.append(pd.concat(a, ignore_index=True)); ins.append(pd.concat(b, ignore_index=True))
        fw[-1].to_parquet(p); ins[-1].to_parquet(p2); print("forward seed", s, flush=True)
    F, I = mean_frames(fw), mean_frames(ins)
    vd = V.vand(); c8 = float(vd.loc[V.YEARS, "basin_mean"].mean() / I.mid.mean())
    F[["lo", "mid", "hi"]] *= c8; F["t"] = pd.to_datetime(F.t, utc=True)
    band = F.t.dt.tz_convert(V.TZ).dt.hour.map(V.BANDS).map(ks_m).to_numpy()
    F["lo"] = (F.mid - band * (F.mid - F.lo)).clip(lower=0); F["hi"] = F.mid + band * (F.hi - F.mid)
    F.to_parquet(OUT / "T_V5_forward_2024_2025-08.parquet"); res["A1b_c8"] = round(c8, 4)
    Gf = pd.concat([g[["datetime_utc", "cams_pm25_raw", "geos_cf_pm25_raw"]] for g in grids_f.values()]).rename(columns={"datetime_utc": "t"})
    camsf, geosf = V.daily(V.to_local(Gf, "cams_pm25_raw")), V.daily(V.to_local(Gf, "geos_cf_pm25_raw"))
    climf = pd.Series(np.asarray(od.index.month.map(pre.groupby(pre.index.month).mean()), float), index=od.index)
    prod = []
    for f in ("T_kandy_hourly_2024.parquet", "T_kandy_hourly_2025_drv.parquet"):
        p = V.STG / "T_anchor" / f
        if p.exists():
            t = pd.read_parquet(p); t["t"] = pd.to_datetime(t.datetime_utc, utc=True); prod.append(t[["t", "T_q50"]])
    prodd = V.daily(V.to_local(pd.concat(prod), "T_q50")) if prod else None
    res["A1b"] = {}
    for nm, w in (("all", FWD_WIN), ("2024", ("2024-01-01", "2024-12-31")), ("2025_jan_aug", ("2025-01-01", "2025-08-31"))):
        res["A1b"][nm] = score_window(F, oh, od, camsf, geosf, climf, prodd, rng, w)
    e = res["A1b"]["all"]["E1_V5_minus_CAMS"]
    res["A1b_verdict"] = "better" if e["ci95"][1] < 0 else ("worse" if e["ci95"][0] > 0 else "tie")
    (OUT / "result_a1.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({k: res[k] for k in ("A1b_verdict", "A1b_c8", "A1b_train_rows")}, default=str))
    print(json.dumps(res["A1b"]["all"], indent=1, default=str)[:6000])


if __name__ == "__main__":
    main()
