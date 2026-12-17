"""f1_proto.py -- EXPLORATORY prototype of the Paper 1 v2 free estimate F1 on the OLD, spent frames.

Never quote anything this writes as a Paper 1 v2 finding: the frame is the 2026-09 ladder union
(47 old-discovery + 72 ueyfr-confirmation cities, 49 country networks), every one already spent, and the
driver set is a subset of the frozen F1 list (see LIMITS). It exists to stress-test the DESIGN.

Arms (all trained leave-one-network-out + R km footprint exclusion, cap 10 cities/network, city weight 1):
  F0          raw CAMS NRT (centroid, 00 UTC run leads 0-21, UTC day -- the old pull)
  F1          LightGBM, frozen hyper-parameters, monotone +1 on CAMS, L2 linear target, seeds averaged
  F1_nomono   same, no monotone constraint
  F1_log      log target + Duan smearing (per training set)
  F1_dyn      no static (city-constant) features
  F1_nolag    no CAMS derived (lag / trailing / ratio) features
  F1_lin      ridge (alpha 1) on the same standardised features (+ log CAMS)
  MOS_glob    y = a + b*CAMS pooled
  MOS_reg     y = a + b*CAMS within the target's region (global fallback if < 3 training cities)
  QM_reg      quantile mapping of CAMS onto training obs, region pool (global fallback)
  F1_R0/F1_R600  exclusion radius 0 (plain LONO) and 600 km
  (variants use 1 seed; F1 uses --seeds, default 3)
  F1_LOCO     leave-one-CITY-out only (same network kept) -- the leaky reference
  F1_q05/q95  quantile LightGBM, interval coverage

Usage: python scripts/p1v2_f1_proto/f1_proto.py [--seeds 3] [--quick]
Out:   data/processed/modular/p1v2_f1_proto_exploratory/{preds.parquet, percity.csv, summary.json}
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

import holidays
import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge

REPO = Path(__file__).resolve().parents[2]
OUT = Path(os.environ.get("P1V2_OUT", REPO / "data" / "processed" / "modular" / "p1v2_f1_proto_exploratory"))
RS = REPO / "data" / "processed" / "modular" / "rich_streams"
SEED0 = 20261217
C49, C50 = pd.Timestamp("2024-11-12"), pd.Timestamp("2026-05-12")
HP = dict(objective="regression", n_estimators=500, learning_rate=0.03, num_leaves=15,
          min_child_samples=200, colsample_bytree=0.8, subsample=0.8, subsample_freq=1,
          n_jobs=int(os.environ.get("LGB_NJOBS", "4")), verbose=-1)

CAMS_F = ["cams", "cams_max_proxy_lag1", "cams_3d", "cams_r30", "cycle49", "cycle50"]
MET_F = ["temperature_2m", "u_component_of_wind_10m", "v_component_of_wind_10m", "wind",
         "boundary_layer_height", "total_precipitation_sum", "dT2m_24h"]
FIRE_F = ["fire_n100", "fire_n300", "fire_n100_l1", "fire_n300_l1"]
CAL_F = ["doy_sin", "doy_cos", "dow", "weekend", "holiday"]
STAT_F = ["log_pop_1000", "log_pop_2400", "built_1000", "ntl_1000", "road_major_1000", "elev_m",
          "relief_10", "relief_30", "enclosure", "water_2400", "abs_lat"]
LIMITS = ("CAMS: centroid pixel, PM2.5 only (no PM10, AOD species, max hour); ERA5: no RH, SSRD, MSLP; "
          "fire: FIRMS counts not GFAS; no EDGAR, Koppen, income, UCDB form; day = UTC day; "
          "label = equal-weight mean over all complete stations (not the R13 background/Voronoi truth)")

REGION = {  # coarse M49-style regions
    **{k: "Europe" for k in "AT BE BG CH CZ DE ES FR GB HU IE IT JE MT NL NO PL RO RS".split()},
    **{k: "N_America" for k in "US CA".split()}, "MX": "LatAm", "CL": "LatAm", "BR": "LatAm",
    "CO": "LatAm", "PE": "LatAm", **{k: "E_Asia" for k in "CNEMC JP KR TW HK".split()},
    **{k: "S_Asia" for k in "IN PK".split()}, **{k: "SE_Asia" for k in "TH VN LA PH SG".split()},
    **{k: "Africa" for k in "ZA GH NG SN UG GM CD CI".split()}, "AU": "Oceania",
    "AM": "W_C_Asia", "KZ": "W_C_Asia"}
HOL_ISO = {"CNEMC": "CN", "JE": "GB"}


def hav(lat1, lon1, lat2, lon2):
    p = np.pi / 180
    a = (np.sin((lat2 - lat1) * p / 2) ** 2 + np.cos(lat1 * p) * np.cos(lat2 * p)
         * np.sin((lon2 - lon1) * p / 2) ** 2)
    return 12742 * np.arcsin(np.sqrt(a))


def _calendar_stream(name, cols):
    fs = sorted((RS / name).glob("*.csv"))
    d = pd.concat([pd.read_csv(f).assign(city=f.stem.rsplit("_", 1)[0]) for f in fs], ignore_index=True)
    d["date"] = pd.to_datetime(d.date)
    return d[["city", "date", *cols]].drop_duplicates(["city", "date"]).sort_values(["city", "date"])


def build():
    q = pd.read_parquet(OUT / "frame.parquet")
    q = q[(q.pm25_city > 0) & (q.pm25_city <= 500)].copy()          # crude QC stand-in (R: sentinels)
    # CAMS-derived features on the FULL CAMS calendar, before any PM merge (no row-set leakage)
    c = _calendar_stream("cams", ["cams_pm25"]).rename(columns={"cams_pm25": "cams"})
    g = c.groupby("city").cams
    c["cams_max_proxy_lag1"] = g.shift(1)
    c["cams_3d"] = g.transform(lambda s: s.rolling(3, min_periods=2).mean())
    c["cams_r30"] = c.cams / g.transform(lambda s: s.rolling(30, min_periods=15).mean())
    f = _calendar_stream("firms", ["fire_n100", "fire_n300"])
    for k in ("fire_n100", "fire_n300"):
        f[k + "_l1"] = f.groupby("city")[k].shift(1)
    # the same features computed on the PM-valid rows only (the trap) -- kept for the audit
    qq = q[["city", "date", "cams_pm25"]].sort_values(["city", "date"])
    qq["cams_3d_rowwise"] = qq.groupby("city").cams_pm25.transform(lambda s: s.rolling(3, min_periods=2).mean())
    q = q.drop(columns=["fire_n100", "fire_n300", "fire3_n300"]).merge(c, on=["city", "date"], how="left")
    q = q.merge(f.drop(columns=["fire_n100", "fire_n300"]).merge(
        f[["city", "date", "fire_n100", "fire_n300"]], on=["city", "date"]), on=["city", "date"], how="left")
    q = q.merge(qq[["city", "date", "cams_3d_rowwise"]], on=["city", "date"], how="left")
    q = q.sort_values(["city", "date"])
    # dT2m over consecutive CALENDAR days only
    prev = q[["city", "date", "temperature_2m"]].copy(); prev["date"] += pd.Timedelta(days=1)
    q = q.merge(prev.rename(columns={"temperature_2m": "t2_prev"}), on=["city", "date"], how="left")
    q["dT2m_24h"] = q.temperature_2m - q.t2_prev
    q["cycle49"] = (q.date >= C49).astype(float); q["cycle50"] = (q.date >= C50).astype(float)
    q["dow"] = q.date.dt.dayofweek.astype(float)
    q["weekend"] = q.dow.isin([5, 6]).astype(float)
    hol = np.zeros(len(q))
    for net, idx in q.groupby("network").groups.items():
        iso = HOL_ISO.get(net, net)
        try:
            h = holidays.country_holidays(iso, years=range(2021, 2027))
            hol[q.index.get_indexer(idx)] = q.loc[idx, "date"].dt.date.map(lambda d: d in h).to_numpy()
        except NotImplementedError:
            pass
    q["holiday"] = hol
    q["log_pop_1000"] = np.log1p(q.pop_1000); q["log_pop_2400"] = np.log1p(q.pop_2400)
    q["abs_lat"] = q.lat.abs()
    q["region"] = q.network.map(REGION)
    assert q.region.notna().all(), sorted(set(q.network[q.region.isna()]))
    keep = ["city", "date", "pm25_city", "network", "region", "lat", "lon", "cams_3d_rowwise",
            *CAMS_F, *MET_F, *FIRE_F, *CAL_F, *STAT_F]
    q = q[keep].copy()
    fc = q.select_dtypes("float64").columns
    q[fc] = q[fc].astype("float32")                      # memory: the box is shared
    return q.reset_index(drop=True)


class Design:
    def __init__(self, q, cap=10, seed=SEED0):
        self.q = q
        cm = q.groupby("city").agg(lat=("lat", "first"), lon=("lon", "first"), net=("network", "first"),
                                   region=("region", "first"))
        self.cm = cm
        rng = np.random.default_rng(seed)
        keep = []
        for n, g in cm.groupby("net"):                         # size-blind cap of 10 per network
            ids = sorted(g.index)
            keep += list(rng.choice(ids, min(cap, len(ids)), replace=False))
        self.trainable = set(keep)
        la, lo = cm.lat.to_numpy(), cm.lon.to_numpy()
        self.D = pd.DataFrame(hav(la[:, None], lo[:, None], la[None, :], lo[None, :]),
                              index=cm.index, columns=cm.index)

    def train_cities(self, net, R, loco_city=None):
        if loco_city is not None:
            return sorted(c for c in self.trainable if c != loco_city)
        tgt = self.cm.index[self.cm.net == net]
        dmin = self.D.loc[:, tgt].min(axis=1)
        ok = (self.cm.net != net) & (dmin > R)
        out = sorted(c for c in self.cm.index[ok] if c in self.trainable)
        # assertion (coverage-assertion pattern): no target-network row, nothing within R
        assert not set(out) & set(tgt) and (dmin[out] > R).all()
        return out


def weights(tr):
    return (1.0 / tr.groupby("city").city.transform("size")).to_numpy()


def fit_lgb(tr, te, feats, seed, mono=True, log=False, obj=None, alpha=None):
    hp = dict(HP, random_state=seed)
    if obj:
        hp.update(objective=obj, alpha=alpha)
    if mono:
        hp["monotone_constraints"] = [1 if f == "cams" else 0 for f in feats]
    y = np.log(tr.pm25_city.to_numpy()) if log else tr.pm25_city.to_numpy()
    m = lgb.LGBMRegressor(**hp).fit(tr[feats], y, sample_weight=weights(tr))
    p = m.predict(te[feats])
    if log:
        res = y - m.predict(tr[feats])
        p = np.exp(p) * np.average(np.exp(res), weights=weights(tr))   # Duan smearing
    return p, m


def fit_ridge(tr, te, feats):
    X = tr[feats].assign(lcams=np.log1p(tr.cams)); Xt = te[feats].assign(lcams=np.log1p(te.cams))
    med = X.median(); X = X.fillna(med); Xt = Xt.fillna(med)
    mu, sd = X.mean(), X.std().replace(0, 1)
    m = Ridge(alpha=1.0).fit((X - mu) / sd, tr.pm25_city, sample_weight=weights(tr))
    return m.predict((Xt - mu) / sd)


def mos(tr, te):
    t = tr.dropna(subset=["cams"])
    A = np.vstack([np.ones(len(t)), t.cams]).T
    w = np.sqrt(weights(t))
    c, *_ = np.linalg.lstsq(A * w[:, None], t.pm25_city.to_numpy() * w, rcond=None)
    return c[0] + c[1] * te.cams.to_numpy()


def qmap(tr, te):
    t = tr.dropna(subset=["cams"])
    qs = np.linspace(0.005, 0.995, 199)
    xc, yo = np.quantile(t.cams, qs), np.quantile(t.pm25_city, qs)
    p = np.interp(te.cams, xc, yo)
    hi = te.cams > xc[-1]                                     # linear tail beyond the training range
    p[hi] = yo[-1] + (te.cams[hi] - xc[-1]) * (yo[-1] - yo[-10]) / max(xc[-1] - xc[-10], 1e-6)
    return p


def run(q, seeds, quick=False, shard=(0, 1)):
    feats = CAMS_F + MET_F + FIRE_F + CAL_F + STAT_F
    dyn = [f for f in feats if f not in STAT_F]
    nolag = [f for f in feats if f not in ("cams_max_proxy_lag1", "cams_3d", "cams_r30")]
    # coverage assertion: every listed feature exists and is not all-missing
    for f in feats:
        assert f in q.columns and q[f].notna().any(), f"require_covers: {f}"
    Dz = Design(q)
    outs, diag = [], []
    nets = sorted(q.network.unique())
    nets = [n for i, n in enumerate(nets) if i % shard[1] == shard[0]]
    for n in nets:
        t0 = time.time()
        te = q[q.network == n]
        tr = q[q.city.isin(Dz.train_cities(n, 300))]
        P = pd.DataFrame({"city": te.city.values, "date": te.date.values, "obs": te.pm25_city.values,
                          "F0": te.cams.values})
        ps = [fit_lgb(tr, te, feats, SEED0 + s)[0] for s in range(seeds)]
        P["F1"] = np.mean(ps, axis=0)
        for s, p in enumerate(ps):
            P[f"F1_s{s}"] = p
        if not quick:
            P["F1_nomono"] = fit_lgb(tr, te, feats, SEED0, mono=False)[0]          # variants: 1 seed (box load)
            P["F1_log"] = fit_lgb(tr, te, feats, SEED0, log=True)[0]
            P["F1_dyn"] = fit_lgb(tr, te, dyn, SEED0)[0]
            P["F1_nolag"] = fit_lgb(tr, te, nolag, SEED0)[0]
            P["F1_lin"] = fit_ridge(tr, te, feats)
            P["MOS_glob"] = mos(tr, te)
            reg = te.region.iloc[0]
            trr = tr[tr.region == reg]
            P["MOS_reg"] = mos(trr, te) if trr.city.nunique() >= 3 else P.MOS_glob
            P["QM_reg"] = qmap(trr, te) if trr.city.nunique() >= 3 else qmap(tr, te)
            for R in (0, 600):
                trR = q[q.city.isin(Dz.train_cities(n, R))]
                P[f"F1_R{R}"] = fit_lgb(trR, te, feats, SEED0)[0]
            P["F1_q05"] = fit_lgb(tr, te, feats, SEED0, mono=False, obj="quantile", alpha=0.05)[0]
            P["F1_q95"] = fit_lgb(tr, te, feats, SEED0, mono=False, obj="quantile", alpha=0.95)[0]
            # missing-driver robustness: BLH absent at prediction time only
            te_nb = te.assign(boundary_layer_height=np.nan)
            P["F1_noBLH_test"] = fit_lgb(tr, te_nb, feats, SEED0)[0]
            # extrapolation: share of target days with CAMS above the training max
            # applicability: standardised distance of the city-mean feature vector to the nearest training city
            cmf = q.groupby("city")[feats].mean()
            mu, sd = cmf.loc[tr.city.unique()].mean(), cmf.loc[tr.city.unique()].std().replace(0, 1)
            Z = (cmf - mu) / sd
            Ztr = Z.loc[tr.city.unique()].fillna(0).to_numpy()
            dbar = np.mean([np.linalg.norm(a - b) for i, a in enumerate(Ztr) for b in Ztr[i + 1:]])
            for c in te.city.unique():
                z = Z.loc[c].fillna(0).to_numpy()
                diag.append(dict(city=c, network=n, n_train_cities=tr.city.nunique(),
                                 n_train_networks=tr.network.nunique(),
                                 DI=float(np.min(np.linalg.norm(Ztr - z, axis=1)) / dbar),
                                 frac_cams_gt_trainmax=float((te[te.city == c].cams > tr.cams.max()).mean()),
                                 frac_obs_gt_trainmax=float((te[te.city == c].pm25_city > tr.pm25_city.max()).mean())))
        # LOCO leaky reference, per city (one seed to save time)
        if not quick and te.city.nunique() == 1:
            P["F1_LOCO"] = fit_lgb(q[q.city.isin(Dz.train_cities(n, 0, loco_city=te.city.iloc[0]))], te, feats, SEED0)[0]
        elif not quick:
            # LOCO approximated by 2-fold within the network: the other half of the network stays in training
            cs = sorted(te.city.unique()); rr = np.random.default_rng(SEED0).permutation(len(cs))
            half = [set(np.array(cs)[rr[: len(cs) // 2]]), set(np.array(cs)[rr[len(cs) // 2:]])]
            P["F1_LOCO"] = np.nan
            for h in half:
                trc = q[q.city.isin([c for c in Dz.trainable if c not in h])]
                m = te.city.isin(h).to_numpy()
                P.loc[m, "F1_LOCO"] = fit_lgb(trc, te[m], feats, SEED0)[0]
        P["network"] = n; P["region"] = te.region.iloc[0]
        outs.append(P)
        print(f"{n:<6} {te.city.nunique():>2} cities  train {tr.city.nunique():>3} cities/"
              f"{tr.network.nunique():>2} nets  {time.time() - t0:5.1f}s", flush=True)
    return pd.concat(outs, ignore_index=True), pd.DataFrame(diag)


def city_metrics(P, arms):
    rows = []
    P = P.copy(); P["ym"] = pd.to_datetime(P.date).dt.to_period("M")
    for c, g in P.groupby("city"):
        r = dict(city=c, network=g.network.iloc[0], region=g.region.iloc[0], n=len(g),
                 obs_mean=g.obs.mean())
        o = g.obs.to_numpy(); oa = (g.obs - g.groupby("ym").obs.transform("mean")).to_numpy()
        mse0 = np.mean((g.F0 - o) ** 2)
        for a in arms:
            x = g[a].to_numpy()
            ok = np.isfinite(x) & np.isfinite(g.F0.to_numpy())      # score every arm on the same days
            e = x[ok] - o[ok]
            r[f"{a}_mse"] = np.mean(e ** 2)
            r[f"{a}_lmr"] = np.log(np.mean(e ** 2) / np.mean((g.F0.to_numpy()[ok] - o[ok]) ** 2))
            r[f"{a}_level"] = x[ok].mean() / o[ok].mean()
            xa = (g[a] - g.groupby("ym")[a].transform("mean")).to_numpy()
            r[f"{a}_r"] = np.corrcoef(x[ok], o[ok])[0, 1]
            oka = ok & np.isfinite(xa)
            r[f"{a}_ar"] = np.corrcoef(xa[oka], oa[oka])[0, 1]
        rows.append(r)
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--shard", default="0/1", help="i/k: run networks i, i+k, ... and write a shard file")
    ap.add_argument("--merge", type=int, default=0, help="merge k shard files and score")
    ap.add_argument("--built", default=None, help="read a pre-built frame (for Kaggle) instead of build()")
    ap.add_argument("--write-built", action="store_true", help="write built.parquet and stop")
    a = ap.parse_args()
    if a.merge:
        P = pd.concat([pd.read_parquet(OUT / f"preds_shard{i}.parquet") for i in range(a.merge)], ignore_index=True)
        diag = pd.concat([pd.read_parquet(OUT / f"diag_shard{i}.parquet") for i in range(a.merge)], ignore_index=True)
        return score(P, diag, a.seeds)
    i, k = map(int, a.shard.split("/"))
    q = pd.read_parquet(a.built) if a.built else build()
    if a.write_built:
        q.to_parquet(OUT / "built.parquet", index=False); print("built written"); return
    print(f"frame {len(q):,} city-days, {q.city.nunique()} cities, {q.network.nunique()} networks", flush=True)
    # row-set leakage audit of trailing features
    dd = (q.cams_3d - q.cams_3d_rowwise).abs()
    print(f"cams_3d calendar vs row-wise: {(dd > 1e-6).mean():.1%} of rows differ", flush=True)
    P, diag = run(q, a.seeds, a.quick, (i, k))
    if k > 1:
        P.to_parquet(OUT / f"preds_shard{i}.parquet", index=False)
        diag.to_parquet(OUT / f"diag_shard{i}.parquet", index=False)
        print("shard done", flush=True)
        return
    score(P, diag, a.seeds)


def score(P, diag, seeds):
    arms = [c for c in P.columns if c in ("F0",) or c.startswith(("F1", "MOS", "QM"))
            and c not in ("F1_q05", "F1_q95")]
    C = city_metrics(P, arms)
    if len(diag):
        C = C.merge(diag.drop(columns="network"), on="city", how="left")
    if "F1_q05" in P:
        P["cov90"] = ((P.obs >= P.F1_q05) & (P.obs <= P.F1_q95)).astype(float)
    P["era"] = np.where(pd.to_datetime(P.date) >= C50, "50R1",
                        np.where(pd.to_datetime(P.date) >= C49, "49R1", "48R1"))
    for nm, d in (("preds.parquet", P), ("percity.csv", C)):
        tmp = OUT / (nm + ".tmp")
        (d.to_parquet(tmp, index=False) if nm.endswith("parquet") else d.to_csv(tmp, index=False))
        os.replace(tmp, OUT / nm)
    json.dump({"limits": LIMITS, "seeds": seeds, "label": "EXPLORATORY -- old spent frames"},
              open(OUT / "run_meta.json", "w"), indent=1)
    print("done")


if __name__ == "__main__":
    main()
