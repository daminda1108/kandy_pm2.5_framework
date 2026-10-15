"""WP8a (Paper 1 path to A grade): why does a same-day station help? EXPLORATORY, existing cities only.

Hypothesis (stated before running): a station read on the day helps because it observes the city-wide
day-to-day signal that the free estimate (Bud0) misses. Then the gain is governed by rho_k, the correlation
between the Bud0 residuals of the k input stations' daily mean and of the held-out stations' daily mean.
For an optimal linear combination on top of an affine calibration, RMSE falls by the factor sqrt(1 - rho^2):

    predicted day_k gain (%) = 100 * [1 - (1 - cal_k/100) * sqrt(1 - rho_k^2)]

Averaging k stations raises rho_k only toward the city-common ceiling, which would make the returns
diminish. A second moderator, distance from held-out stations to the nearest input station, tests whether
the gain is local (nearby stations) rather than city-wide.

Same cities, splits (seeds) and pool order as ladder_v2_review_k.py (full frame), so results line up with
review_k_full_percity.csv. rho is computed on the held-out days, so it is a DIAGNOSTIC, not a predictor
available in advance.

Usage: python scripts/paper1_wp8a_mechanism.py [--splits 21] [--boot 4000]
Out:   data/processed/modular/paper1_wp8a/{mechanism_percity_seed.csv, mechanism_percity.csv, mechanism_summary.json}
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
from scipy.stats import spearmanr

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "scripts"))
warnings.filterwarnings("ignore")

import ladder_v2 as L                                        # noqa: E402
from ladder_frames import SEED                               # noqa: E402
from modular_validation_all import _affine                   # noqa: E402

KMAX = 8
DATA = REPO / "data"
OUT = DATA / "processed" / "modular" / "paper1_wp8a"


def station_coords():
    oa = pd.read_csv(DATA / "external" / "openaq" / "discovery" / "global_locations.csv", usecols=["id", "lat", "lon"])
    cn = pd.read_csv(DATA / "external" / "cnemc" / "cnemc_station_mapping.csv", usecols=["stationcode", "lat", "lon"])
    cat = pd.read_csv(DATA / "processed" / "pvaf" / "cnemc_station_catalog.csv", usecols=["stationcode", "lat", "lon"])
    d = {str(i): (la, lo) for i, la, lo in zip(oa.id, oa.lat, oa.lon)}
    for t in (cat, cn):
        d.update({str(i): (la, lo) for i, la, lo in zip(t.stationcode, t.lat, t.lon)})
    return d


def hav(a, b):
    la1, lo1, la2, lo2 = map(np.radians, (a[0], a[1], b[0], b[1]))
    h = np.sin((la2 - la1) / 2) ** 2 + np.cos(la1) * np.cos(la2) * np.sin((lo2 - lo1) / 2) ** 2
    return 6371.0 * 2 * np.arcsin(np.sqrt(h))


def resid(series, b0):
    j = pd.concat([b0, series.rename("v")], axis=1).dropna()
    if len(j) < 30:
        return None
    a, b = _affine(j.v.to_numpy(), j.bud0.to_numpy())
    return (j.v - (a + b * j.bud0)).rename(series.name)


def corr(a, b):
    j = pd.concat([a, b], axis=1).dropna()
    return float(np.corrcoef(j.iloc[:, 0], j.iloc[:, 1])[0, 1]) if len(j) >= 30 else np.nan


def diagnostics(city, st, b0, seed, xy):
    """Same split as ladder_v2_review_k.preds; returns rho_k, rho_ceiling and distances."""
    rng = np.random.default_rng(seed)
    ids = np.array(sorted(st.station_id.unique())); rng.shuffle(ids)
    n_hold = max(3, len(ids) // 3)
    held, pool = ids[:n_hold], ids[n_hold:]
    if len(pool) < KMAX + 2:
        return None
    daily = lambda k: st[st.station_id.isin(k)].groupby("date").pm25.mean()
    p0 = b0[b0.city == city].set_index("date").bud0
    fr = pd.concat([p0, daily(held).rename("obs")], axis=1).dropna()
    if len(fr) < 120:
        return None
    e_obs = resid(fr.obs, p0)
    row = {"city": city, "seed": seed, "n_stations": len(ids), "n_days": len(fr)}
    hxy = [xy[str(s)] for s in held if str(s) in xy]
    for k in range(1, KMAX + 1):
        e_x = resid(daily(pool[:k]).rename("x"), p0)
        row[f"rho{k}"] = corr(e_obs, e_x) if e_x is not None else np.nan
        kxy = [xy[str(s)] for s in pool[:k] if str(s) in xy]
        if hxy and kxy:
            row[f"dist{k}_km"] = float(np.median([min(hav(h, q) for q in kxy) for h in hxy]))
    # city-common ceiling: every pool station except the two fitting-target stations
    e_all = resid(daily(pool[:-2]).rename("x"), p0)
    row["rho_ceiling"] = corr(e_obs, e_all) if e_all is not None else np.nan
    # how much of the held-out signal Bud0 already explains
    row["r_bud0"] = corr(fr.bud0, fr.obs)
    return row


def boot_spearman(x, y, g, rng, n):
    df = pd.DataFrame({"x": x, "y": y, "g": g}).dropna()
    groups = df.g.unique()
    out = []
    for _ in range(n):
        pick = rng.choice(groups, len(groups), replace=True)
        s = pd.concat([df[df.g == q] for q in pick])
        if s.x.nunique() > 2:
            out.append(spearmanr(s.x, s.y).statistic)
    rho = spearmanr(df.x, df.y).statistic
    return dict(n=int(len(df)), spearman=float(rho), cluster95=[float(np.percentile(out, 2.5)),
                                                               float(np.percentile(out, 97.5))])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--splits", type=int, default=21)
    ap.add_argument("--boot", type=int, default=4000)
    a = ap.parse_args()
    import ladder_v2_fullnet as lf
    lf._point(REPO / "data" / "processed" / "modular" / "fullnet" / "mirror_full")
    import ladder_v2_confirm as lvc
    frame, meta, _, _ = lvc.union("maiac")
    st = frame[0]
    b0 = pd.read_parquet(L.OUTD / "review_bud0_full_loco_b5.parquet"); b0["date"] = pd.to_datetime(b0.date)
    curve = pd.read_csv(L.OUTD / "review_k_full_percity.csv", dtype={"city": str}).set_index("city")
    xy = station_coords()
    seeds = [SEED] + [SEED + 1000 * (k + 1) for k in range(a.splits - 1)]
    rows = []
    for c in curve.index:
        if c not in st:
            continue
        for sd in seeds:
            r = diagnostics(c, st[c], b0, sd, xy)
            if r:
                rows.append(r)
    OUT.mkdir(parents=True, exist_ok=True)
    S = pd.DataFrame(rows)
    S.to_csv(OUT / "mechanism_percity_seed.csv", index=False)
    C = S.drop(columns="seed").groupby("city").median()
    C = C.join(curve[[f"{m}{k}_rmse" for m in ("cal", "day") for k in range(1, KMAX + 1)] + ["band"]])
    C = C.join(meta[["cluster", "frac_reference", "lat"]])
    for k in range(1, KMAX + 1):
        r2 = np.clip(C[f"rho{k}"], -0.999, 0.999) ** 2
        C[f"pred_day{k}"] = 100 * (1 - (1 - C[f"cal{k}_rmse"] / 100) * np.sqrt(1 - r2))
        C[f"gap{k}"] = C[f"day{k}_rmse"] - C[f"pred_day{k}"]
    C.to_csv(OUT / "mechanism_percity.csv")

    rng = np.random.default_rng(SEED)
    g = C.cluster.astype(str).to_numpy()
    med = lambda s: float(np.nanmedian(s))
    res = {"config": vars(a), "cities": int(len(C)), "status": "EXPLORATORY (post hoc, existing cities)",
           "dist_coverage_k1": float(C.dist1_km.notna().mean())}
    res["day1_vs_rho1"] = boot_spearman(C.rho1, C.day1_rmse, g, rng, a.boot)
    res["observed_vs_predicted_k1"] = boot_spearman(C.pred_day1, C.day1_rmse, g, rng, a.boot)
    res["curve"] = {f"k{k}": dict(observed=med(C[f"day{k}_rmse"]), predicted=med(C[f"pred_day{k}"]),
                                  gap_median=med(C[f"gap{k}"]), rho=med(C[f"rho{k}"]),
                                  dist_km=med(C.get(f"dist{k}_km", pd.Series(dtype=float))))
                    for k in range(1, KMAX + 1)}
    res["rho_ceiling"] = med(C.rho_ceiling)
    res["share_of_ceiling_k1"] = med(C.rho1 ** 2 / C.rho_ceiling ** 2)
    res["share_of_ceiling_k2"] = med(C.rho2 ** 2 / C.rho_ceiling ** 2)
    res["day1_vs_dist1"] = boot_spearman(np.log(C.dist1_km), C.day1_rmse, g, rng, a.boot)
    res["rho1_vs_dist1"] = boot_spearman(np.log(C.dist1_km), C.rho1, g, rng, a.boot)
    # does distance matter once rho is known? rank-residual of day1 on rho1, then vs distance
    ok = C[["day1_rmse", "rho1", "dist1_km"]].dropna()
    rr = ok.day1_rmse.rank() - np.poly1d(np.polyfit(ok.rho1.rank(), ok.day1_rmse.rank(), 1))(ok.rho1.rank())
    res["day1_resid_on_rho_vs_dist1"] = boot_spearman(np.log(ok.dist1_km), rr, C.loc[ok.index, "cluster"].astype(str),
                                                      rng, a.boot)
    res["by_band_k1"] = {b: dict(n=int(len(d)), observed=med(d.day1_rmse), predicted=med(d.pred_day1), rho=med(d.rho1))
                         for b, d in C.groupby("band")}
    res["day1_vs_frac_reference"] = boot_spearman(C.frac_reference, C.day1_rmse, g, rng, a.boot)
    p = OUT / "mechanism_summary.json"
    tmp = p.with_suffix(".json.tmp"); tmp.write_text(json.dumps(res, indent=2), encoding="utf-8"); os.replace(tmp, p)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
