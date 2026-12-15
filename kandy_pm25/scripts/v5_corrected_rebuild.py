"""v5_corrected_rebuild.py -- V5 corrected rebuild of the temporal anchor + leak-free evaluation (2026-12-15).

Implements docs/spec_v5_corrected_rebuild_2026-12-15.md exactly (sha256 in
data/processed/experiments/v5_audit_2026-12-15/SPEC_SHA256.txt, written before any score). Motivation:
docs/skeptical_audit_2026-12-15.md. Writes ONLY to data/processed/experiments/v5_audit_2026-12-15/.

Steps
  1. Colombo label fit (C3): ref = a + b cf_1 + c RH_ERA5 on PurpleAir 29677 vs BAM 7802; LOMO check (E, swing, night).
  2. Kandy labels: production + V5 on the rebuilt dataset (C1, C2; dataset_v5_hourly.parquet).
  3. LOYO (C10) out-of-fold anchors for 2019-2023 + deployed (all labels) anchors; arms V5 and S-a (production label).
  4. Post-processing: C8 single satellite-level constant (S-c per-year VanD; S-b CEA-scaled; S-d hour sharpening).
  5. Interval C9: split-conformal k per local hour band from out-of-fold FECT residuals.
  6. Scores E1-E6 vs CEA / NBRO / KOALA / FECT, comparators production T, CAMS, GEOS-CF, CEA climatology.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "scripts"))
sys.path.insert(0, str(REPO / "src" / "stage1_satml" / "data"))
import lightgbm as lgb                                                       # noqa: E402
import colombo_collocation_check as CC                                       # noqa: E402
from src.stage1_satml.data.calibrate_fect import CLIM_RH_KANDY, barkjohn    # noqa: E402
from src.stage1_satml.models.predict_T_anchor_v3 import LGBM_PARAMS, QUANTILES  # noqa: E402
from src.stage1_satml.evaluation.compare_senarathna_v3 import SENARATHNA_HOURLY, SENARATHNA_MONTHLY  # noqa: E402

EXP = REPO / "data" / "processed" / "experiments" / "v5_audit_2026-12-15"
STG = REPO / "data" / "processed" / "stage1_v3"
CEA = REPO / "data" / "external" / "cea"
GRIDS = EXP / "grids"   # rebuilt 2026-12-15: stored 2019 and 2024 grids carried the old 1538 m elevation (deviation D1)
TZ, LOCAL = "Asia/Colombo", pd.Timedelta(hours=5, minutes=30)
YEARS = list(range(2019, 2024))
FEATS = json.loads((REPO / "results/models/stage1_v3/lgbm_lagfree_features.json").read_text())["features"]
NB, SEED = 4000, 20261215
BANDS = {h: b for b, hs in {"night": range(0, 6), "morning": range(6, 10), "day": range(10, 17),
                             "evening": range(17, 24)}.items() for h in hs}
WIN = {"pre": ("2019-01-01", "2021-06-30"), "post": ("2022-10-01", "2023-12-31"), "all": ("2019-01-01", "2023-12-31")}


def rh_from(t_k, td_k):
    """Alduchov-Eskridge Magnus form, K in, % out."""
    t, td = np.asarray(t_k, float) - 273.15, np.asarray(td_k, float) - 273.15
    es = lambda x: 6.1094 * np.exp(17.625 * x / (x + 243.04))
    return np.clip(100.0 * es(td) / es(t), 0, 100)


# ── 1. Colombo fit ─────────────────────────────────────────────────────────────────────────────────────────
def colombo_fit():
    lc = CC.lowcost(); ref = CC.reference(7802)
    era = pd.concat([pd.read_csv(f, parse_dates=["datetime"]) for f in
                     sorted((REPO / "data/raw/era5_colombo").glob("colombo_era5_*.csv"))])
    era = era.drop_duplicates("datetime").set_index("datetime")
    era["rh"] = rh_from(era.temperature_2m, era.dewpoint_temperature_2m)
    h = pd.DataFrame({"cf1": lc["pm2.5_cf_1"], "rh_pa": lc["humidity"]}).join(ref.rename("ref"), how="inner")
    h = h.join(era.rh.rename("rh"), how="inner").dropna(subset=["cf1", "ref", "rh"])
    h = h[(h.ref > 0) & (h.ref < 500) & (h.cf1 >= 0)]
    lo, hi = np.percentile(h.rh, [1, 99]); h["rhc"] = h.rh.clip(lo, hi)
    X = lambda d: np.column_stack([np.ones(len(d)), d.cf1, d.rhc])
    beta = np.linalg.lstsq(X(h), h.ref.to_numpy(), rcond=None)[0]
    # LOMO check (reported, not a gate)
    h["tl"] = h.index + LOCAL; h["month"] = h.tl.dt.to_period("M")
    oof = pd.Series(np.nan, index=h.index)
    for m in h.month.unique():
        tr, te = h[h.month != m], h.month == m
        b = np.linalg.lstsq(X(tr), tr.ref.to_numpy(), rcond=None)[0]; oof[te] = X(h[te]) @ b
    prod = 0.524 * h.cf1 - 0.0852 * 80 + 5.72
    chk = {}
    for nm, lab in (("v5", oof), ("production", prod)):
        j = h.assign(lab=lab, day=h.tl.dt.floor("D"), hl=h.tl.dt.hour)
        g = j.groupby("day"); d = pd.DataFrame({"n": g.size(), "lab": g.lab.mean(), "ref": g.ref.mean()})
        for k, hrs in (("night", range(0, 5)), ("mid", range(12, 16))):
            s = j[j.hl.isin(hrs)].groupby("day"); d[f"lab_{k}"] = s.lab.mean(); d[f"ref_{k}"] = s.ref.mean()
        d = d[(d.n >= 18) & (d.lab > 0)]; d["month"] = d.index.to_period("M")
        lr = np.log(d.lab / d.ref); cm = d.groupby(d.index.month)[["lab", "ref"]].mean()
        chk[nm] = {"E_levelfree": round(float(((lr - lr.groupby(d.month).transform("mean")) ** 2).mean()), 4),
                   "swing_ratio": round(float((cm.lab.max() / cm.lab.min()) / (cm.ref.max() / cm.ref.min())), 3),
                   "night_mid_diff": round(float((d.lab_night / d.lab_mid - d.ref_night / d.ref_mid).median()), 3),
                   "level_ratio": round(float(d.lab.mean() / d.ref.mean()), 3), "days": int(len(d))}
    return {"beta": beta.tolist(), "rh_clip": [float(lo), float(hi)], "hours": int(len(h)),
            "rh_era5_vs_purpleair_r": round(float(h[["rh", "rh_pa"]].corr().iloc[0, 1]), 3), "lomo_check": chk}


# ── 2. Kandy labels ───────────────────────────────────────────────────────────────────────────────────────
def kandy_frame(fit):
    d = pd.read_parquet(EXP / "dataset_v5_hourly.parquet").dropna(subset=["residual_target"]).reset_index(drop=True)
    d["datetime_utc"] = pd.to_datetime(d.datetime_utc, utc=True)
    b0, b1 = barkjohn(0.0, CLIM_RH_KANDY), barkjohn(1.0, CLIM_RH_KANDY)
    cf1 = (d.pm25_observed - b0) / (b1 - b0)
    rh = pd.Series(rh_from(d.t2m, d.d2m)).clip(*fit["rh_clip"])
    a, b, c = fit["beta"]
    d["label_prod"] = d.pm25_observed
    d["label_v5"] = a + b * cf1 + c * rh
    d["rh_era5"] = rh
    return d.dropna(subset=["label_v5"])


def train(d, col):
    X, y = d[FEATS], (d[col] - d.c_prior_anchored).to_numpy()
    out = {}
    for q in QUANTILES:
        m = lgb.LGBMRegressor(alpha=q, **LGBM_PARAMS); m.fit(X, y, categorical_feature=["sensor_id"]); out[q] = m
    return out


def predict(models, g):
    r = {q: models[q].predict(g[FEATS]) for q in QUANTILES}
    lo = np.minimum.reduce(list(r.values())); hi = np.maximum.reduce(list(r.values()))
    base = g["c_prior_anchored"].to_numpy()
    return base + lo, base + np.clip(r[0.5], lo, hi), base + hi


# ── 3. LOYO + deployed ────────────────────────────────────────────────────────────────────────────────────
def run_arm(d, col, grids):
    oof, dep, fect_oof = [], [], []
    for y in YEARS:
        a = pd.Timestamp(f"{y}-01-01", tz="UTC") - pd.Timedelta(days=14)
        b = pd.Timestamp(f"{y + 1}-01-01", tz="UTC") + pd.Timedelta(days=14)
        tr = d[(d.datetime_utc < a) | (d.datetime_utc >= b)]
        m = train(tr, col)
        lo, mid, hi = predict(m, grids[y])
        oof.append(pd.DataFrame({"t": grids[y].datetime_utc, "lo": lo, "mid": mid, "hi": hi}))
        te = d[(d.datetime_utc >= pd.Timestamp(f"{y}-01-01", tz="UTC")) & (d.datetime_utc < pd.Timestamp(f"{y + 1}-01-01", tz="UTC"))]
        if len(te):
            l2, m2, h2 = predict(m, te)
            fect_oof.append(pd.DataFrame({"t": te.datetime_utc.values, "sensor": te.sensor_id.values,
                                          "obs": te[col].values, "lo": l2, "mid": m2, "hi": h2}))
    m = train(d, col)
    for y in YEARS:
        lo, mid, hi = predict(m, grids[y]); dep.append(pd.DataFrame({"t": grids[y].datetime_utc, "lo": lo, "mid": mid, "hi": hi}))
    return pd.concat(oof, ignore_index=True), pd.concat(dep, ignore_index=True), pd.concat(fect_oof, ignore_index=True)


def conformal_k(fo):
    hl = (pd.to_datetime(fo.t, utc=True).dt.tz_convert(TZ).dt.hour).map(BANDS)
    ks = {}
    for band in ("night", "morning", "day", "evening"):
        f = fo[hl.values == band]
        grid = np.linspace(0.5, 4.0, 351)
        cov = [((f.obs >= f.mid - k * (f.mid - f.lo)) & (f.obs <= f.mid + k * (f.hi - f.mid))).mean() for k in grid]
        cov = np.array(cov); assert (cov >= 0.90).any(), f"conformal_k: 0.90 not reached in band {band} (max {cov.max():.3f})"
        ks[band] = float(grid[int(np.argmax(cov >= 0.90))])
    return ks


def vand():
    v = pd.read_csv(STG / "vandonkelaar_kandy_annual.csv").set_index("year")
    return v


def post(S, mode, ks, cea_beta=None, sharpen=None):
    S = S.copy(); S["t"] = pd.to_datetime(S.t, utc=True); S["y"] = S.t.dt.year
    v = vand()
    if mode == "C8":
        c = v.loc[YEARS, "basin_mean"].mean() / S.mid.mean(); S[["lo", "mid", "hi"]] *= c
    elif mode == "S-c":
        for y in YEARS:
            mk = S.y == y; S.loc[mk, ["lo", "mid", "hi"]] *= v.loc[y, "basin_mean"] / S.loc[mk, "mid"].mean()
    if sharpen is not None:
        h = S.t.dt.tz_convert(TZ).dt.hour; f = h.map(sharpen).to_numpy(); m0 = S.mid.mean()
        S[["lo", "mid", "hi"]] = S[["lo", "mid", "hi"]].mul(f, axis=0); S[["lo", "mid", "hi"]] *= m0 / S.mid.mean()
    if cea_beta is not None:
        S[["lo", "mid", "hi"]] *= cea_beta
    band = S.t.dt.tz_convert(TZ).dt.hour.map(BANDS).map(ks).to_numpy()
    lo, hi = S.mid - band * (S.mid - S.lo), S.mid + band * (S.hi - S.mid)
    S["lo"], S["hi"] = lo.clip(lower=0), hi
    return S


# ── 6. scoring ────────────────────────────────────────────────────────────────────────────────────────────
def cea_hourly():
    h = pd.read_csv(CEA / "kandy_aqms_hourly.csv", usecols=["pm2_5", "t_local"]).dropna()
    h = h[h.pm2_5 > 0]; h["t_local"] = pd.to_datetime(h.t_local)
    return h.groupby("t_local").pm2_5.mean()


def to_local(S, col):
    s = S.set_index(S.t.dt.tz_convert(TZ).dt.tz_localize(None).dt.floor("h"))[col]
    return s[~s.index.duplicated()]


def daily(s, min_h=18):
    g = s.groupby(s.index.floor("D")).agg(["mean", "size"]); return g[g["size"] >= min_h]["mean"]


def lf_err(x, o):
    """level-free daily squared log error, per day."""
    return (np.log(x / x.mean()) - np.log(o / o.mean())) ** 2


def metrics(x, o):
    J = pd.concat([x.rename("x"), o.rename("o")], axis=1).dropna(); J = J[(J.x > 0) & (J.o > 0)]
    ym = J.index.to_period("M"); a = J.o - J.o.groupby(ym).transform("mean"); b = J.x - J.x.groupby(ym).transform("mean")
    ms = J.groupby(ym).mean(); ms = ms[J.groupby(ym).size() >= 5]
    cm = J.groupby(J.index.month).mean()
    return {"n": int(len(J)), "r": round(float(J.corr().iloc[0, 1]), 3), "within_month_r": round(float(np.corrcoef(a, b)[0, 1]), 3),
            "monthly_r": round(float(ms.corr().iloc[0, 1]), 3), "lf_err": round(float(lf_err(J.x, J.o).mean()), 4),
            "swing_model": round(float(cm.x.max() / cm.x.min()), 2), "swing_obs": round(float(cm.o.max() / cm.o.min()), 2),
            "level_ratio": round(float(J.x.mean() / J.o.mean()), 3)}


def paired(x, y, o, rng):
    """lf_err(x) - lf_err(y) on common days, month-block CI."""
    J = pd.concat([x.rename("x"), y.rename("y"), o.rename("o")], axis=1).dropna(); J = J[(J > 0).all(axis=1)]
    dlt = (lf_err(J.x, J.o) - lf_err(J.y, J.o)).to_numpy(); bl = J.index.to_period("M").astype(str).to_numpy()
    ub = np.unique(bl); idx = {u: np.where(bl == u)[0] for u in ub}
    bs = [dlt[np.concatenate([idx[u] for u in rng.choice(ub, len(ub))])].mean() for _ in range(NB)]
    return {"mean": round(float(dlt.mean()), 4), "ci95": [round(float(np.percentile(bs, 2.5)), 4), round(float(np.percentile(bs, 97.5)), 4)],
            "n_days": int(len(J)), "n_months": int(len(ub))}


def diurnal(xh, oh):
    J = pd.concat([xh.rename("x"), oh.rename("o")], axis=1).dropna()
    p = J.groupby(J.index.hour).mean(); n = lambda s, a, b: s.iloc[list(range(a, b))].mean()
    return {"profile_r": round(float(p.corr().iloc[0, 1]), 3),
            "night_mid_model": round(float(n(p.x, 0, 5) / n(p.x, 12, 16)), 3), "night_mid_obs": round(float(n(p.o, 0, 5) / n(p.o, 12, 16)), 3),
            "peak_model": int(p.x.iloc[:12].idxmax()), "peak_obs": int(p.o.iloc[:12].idxmax())}


def coverage(S, oh):
    lo, hi = to_local(S, "lo"), to_local(S, "hi")
    J = pd.concat([lo.rename("lo"), hi.rename("hi"), oh.rename("o")], axis=1).dropna()
    hc = float(((J.o >= J.lo) & (J.o <= J.hi)).mean())
    d = pd.concat([daily(lo, 1).rename("lo"), daily(hi, 1).rename("hi"), daily(oh).rename("o")], axis=1).dropna()
    return {"hourly": round(hc, 3), "daily": round(float(((d.o >= d.lo) & (d.o <= d.hi)).mean()), 3), "n_hours": int(len(J))}


def main():
    EXP.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    res = {"spec": (EXP / "SPEC_SHA256.txt").read_text().strip()}
    fit = colombo_fit(); res["colombo_label_fit"] = fit; print("Colombo fit", json.dumps(fit))
    d = kandy_frame(fit)
    res["labels"] = {c: {str(s): round(float(g[c].mean()), 2) for s, g in d.groupby("sensor_id")} for c in ("label_prod", "label_v5")}
    grids = {}
    for y in YEARS:
        g = pd.read_parquet(GRIDS / f"inference_grid_{y}_s12451.parquet"); g["datetime_utc"] = pd.to_datetime(g.datetime_utc, utc=True)
        grids[y] = g
    arms = {}
    for name, col in (("V5", "label_v5"), ("S-a", "label_prod")):
        fs = [EXP / f"anchor_{name}_loyo_raw.parquet", EXP / f"anchor_{name}_deployed_raw.parquet", EXP / f"fect_oof_{name}.parquet"]
        if all(f.exists() for f in fs) and "--retrain" not in sys.argv:      # scoring-only rerun reuses the trained anchors
            arms[name] = tuple(pd.read_parquet(f) for f in fs); print(name, "loaded"); continue
        oof, dep, fo = run_arm(d, col, grids); arms[name] = (oof, dep, fo)
        oof.to_parquet(fs[0]); dep.to_parquet(fs[1]); fo.to_parquet(fs[2]); print(name, "trained")
    ks = {n: conformal_k(a[2]) for n, a in arms.items()}; res["conformal_k"] = ks

    oh = cea_hourly(); od = daily(oh)
    # comparators (hourly on the grid, local)
    G = pd.concat([grids[y][["datetime_utc", "cams_pm25_raw", "geos_cf_pm25_raw"]] for y in YEARS]).rename(columns={"datetime_utc": "t"})
    cams, geos = daily(to_local(G, "cams_pm25_raw")), daily(to_local(G, "geos_cf_pm25_raw"))
    prodT = pd.concat([pd.read_parquet(STG / f"T_anchor/T_kandy_hourly_{y}.parquet") for y in YEARS])
    prodT["t"] = pd.to_datetime(prodT.datetime_utc, utc=True); prod_h = to_local(prodT, "T_q50"); prod_d = daily(prod_h)
    pre = od[(od.index >= WIN["pre"][0]) & (od.index <= WIN["pre"][1])]
    clim = od.index.month.map(pre.groupby(pre.index.month).mean()); clim = pd.Series(np.asarray(clim, float), index=od.index)

    # V5 primary + sensitivities
    v5 = post(arms["V5"][0], "C8", ks["V5"])
    beta_cea = float(pre.mean() / daily(to_local(v5, "mid"))[pre.index.intersection(daily(to_local(v5, "mid")).index)].mean())
    # S-d: sharpen to the V5 label hour climatology, sensor-demeaned (training folds = all labels; LOYO is not refit for the
    # factor: declared approximation, the factor is a 24-value climatology)
    lab = d.assign(h=d.datetime_utc.dt.tz_convert(TZ).dt.hour)
    lab["n"] = lab.label_v5 / lab.groupby("sensor_id").label_v5.transform("mean")
    target = lab.groupby("h").n.mean(); target /= target.mean()
    mh = v5.assign(h=v5.t.dt.tz_convert(TZ).dt.hour).groupby("h").mid.mean(); mh /= mh.mean()
    variants = {
        "V5": v5,
        "S-a_prodlabel": post(arms["S-a"][0], "C8", ks["S-a"]),
        "S-b_cea_level": post(arms["V5"][0], "C8", ks["V5"], cea_beta=beta_cea),
        "S-c_peryear_vand": post(arms["V5"][0], "S-c", ks["V5"]),
        "S-d_hour_sharpen": post(arms["V5"][0], "C8", ks["V5"], sharpen=(target / mh).to_dict()),
        "V5_deployed_insample": post(arms["V5"][1], "C8", ks["V5"]),
    }
    res["beta_cea_S-b"] = round(beta_cea, 4)
    sc = {}
    for nm, S in variants.items():
        xh = to_local(S, "mid"); xd = daily(xh)
        sc[nm] = {w: metrics(xd[(xd.index >= a) & (xd.index <= b)], od) for w, (a, b) in WIN.items()}
        sc[nm]["diurnal_cea"] = diurnal(xh, oh)
        sc[nm]["coverage_cea"] = coverage(S, oh)
        sc[nm]["mean_2019_2023"] = round(float(xh.mean()), 2)
        S.to_parquet(EXP / f"T_{nm}.parquet")
    for nm, x in (("production_T", prod_d), ("CAMS", cams), ("GEOS-CF", geos), ("CEA_climatology", clim)):
        sc[nm] = {w: metrics(x[(x.index >= a) & (x.index <= b)], od) for w, (a, b) in WIN.items()}
    sc["production_T"]["diurnal_cea"] = diurnal(prod_h, oh)
    res["scores_cea"] = sc
    # E1 paired vs CAMS (and vs production) per window
    v5d = daily(to_local(v5, "mid"))
    res["E1_paired"] = {w: {"V5_minus_CAMS": paired(v5d[(v5d.index >= a) & (v5d.index <= b)], cams, od, rng),
                            "V5_minus_production": paired(v5d[(v5d.index >= a) & (v5d.index <= b)], prod_d, od, rng),
                            "Sa_minus_CAMS": paired(daily(to_local(variants["S-a_prodlabel"], "mid")).loc[a:b], cams, od, rng)}
                        for w, (a, b) in WIN.items()}
    # E5 NBRO + KOALA
    nb = pd.read_csv(REPO / "data/external/nbro/nirmani2025_kandy_daily_digitised.csv", parse_dates=["date"]).set_index("date").pm25_digitised
    res["E5_nbro"] = {nm: metrics(x, nb) for nm, x in (("V5", v5d), ("production_T", prod_d), ("CAMS", cams))}
    k19 = to_local(v5, "mid"); k19 = k19[k19.index.year == 2019]
    kh = np.array([SENARATHNA_HOURLY[k] for k in sorted(SENARATHNA_HOURLY)], float); km = np.array([SENARATHNA_MONTHLY[k] for k in sorted(SENARATHNA_MONTHLY)], float)
    p19 = prod_h[prod_h.index.year == 2019]
    res["E5_koala_2019"] = {nm: {"diurnal_r": round(float(np.corrcoef(s.groupby(s.index.hour).mean().to_numpy(), kh)[0, 1]), 3),
                                 "monthly_r": round(float(np.corrcoef(s.groupby(s.index.month).mean().to_numpy(), km)[0, 1]), 3)}
                            for nm, s in (("V5", k19), ("production_T", p19))}
    # E6 FECT out-of-fold
    e6 = {}
    for nm, (_, _, fo) in arms.items():
        fo = fo.assign(day=pd.to_datetime(fo.t, utc=True).dt.tz_convert(TZ).dt.floor("D"))
        for s, g in fo.groupby("sensor"):
            dd = g.groupby("day")[["obs", "mid"]].agg(["mean", "size"])
            dd = dd[dd[("obs", "size")] >= 18]; x, o = dd[("mid", "mean")], dd[("obs", "mean")]
            ym = x.index.to_period("M")
            e6[f"{nm}_{s}"] = {"days": int(len(dd)), "r": round(float(np.corrcoef(x, o)[0, 1]), 3),
                               "within_month_r": round(float(np.corrcoef(x - x.groupby(ym).transform("mean"), o - o.groupby(ym).transform("mean"))[0, 1]), 3)}
    res["E6_fect_oof"] = e6
    (EXP / "result.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res, indent=1, default=str)[:20000])


if __name__ == "__main__":
    main()
