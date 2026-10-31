"""build_v4_anchor_seen.py -- plan 3b, EXPLORATORY build of arm V4 on already-seen dates (2026-10-31). Builds the
construction drafted in amendment A of docs/prereg_background_season_DRAFT_2026-10-26.md so it can be inspected and
frozen before lodging. Decides nothing: adoption only through the registration. No production file is written.

Arms, from the head of the T(t) chain, in memory (template: exp_rh_label_controlled.py, F.143):
  control  production label (pm25_observed) -> residual vs c_prior_anchored -> three lag-free LightGBM quantile heads
           (production params, production feature list) -> monotone q50 on the 2019-2023 inference grids -> additive
           shift to the satellite level x beta -> sharpening as sharpen_T_diurnal.py (label hour + month factors x the
           CEA hour factors) -> weekly factors as weekly_cycle_apply.py (F.167).
           PARITY GATE: must reproduce production T_q50 (relative max |diff| < 1e-4) and B (< 1e-3), every year.
  V4       label = F.168 C1: 15.59 + 0.541 cf_1 - 0.155 RH, cf_1 recovered by inverting the production Barkjohn line,
           RH = the PurpleAir's OWN humidity channel (raw records, joined by sensor and UTC hour), capped at 74 %
           (Colombo fit range, 95th pct); training rows without sensor RH are dropped. Same features and params.
           Sharpening: the SAME final hour shape as production (the hour factor aims at the production label's hour
           climatology, then x CEA hour factors), NO month factor (no seasonal sharpening to FECT). Weekly factors as
           control. Level: shifted to beta x satellite like control (beta refit is equivalent to the level match below).
Backgrounds: build_B_v2(T_override) for each arm (coherence cap), f per year.
V3 (F.155 construction, on the anchor) = B0 + (T0 - B0) x clip(mean_year/mean_month of the increment, 0.25, 4).
Scoring, descriptive only: daily basin anchor at the CEA station (the pattern is identical across arms), CEA daily
means (>= 18 h). Periods: fit window 2019-01-01 -> 2021-06-30 and seen-held-out 2022-10-01 -> 2023-12-31. Metric as
confirm_background_season.py H1: each series divided by its window mean, daily squared error; paired V0 - V4 and
V3 - V4 with 95 % month-block intervals (4,000, seed 20261031); monthly max/min swing; daily r; within-month anomaly r.
Out: data/processed/experiments/v4_anchor_2026-10-31/{result.json, T_{arm}.parquet, pre_weekly/ (T and B before the
     weekly step, the extension tier's training target; added 2026-10-31 after the first run, outputs only)}
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "scripts"))
import lightgbm as lgb                                                       # noqa: E402
import build_additive_field_v2 as bv                                         # noqa: E402
import sharpen_T_diurnal as sh                                               # noqa: E402
import weekly_cycle_test as WT                                               # noqa: E402
from src.stage1_satml.data.calibrate_fect import CLIM_RH_KANDY, barkjohn, load_sensor_raw  # noqa: E402
from src.stage1_satml.features.vandonkelaar import level_for_year            # noqa: E402
from src.stage1_satml.models.predict_T_anchor_v3 import LGBM_PARAMS, QUANTILES  # noqa: E402
from src.stage1_satml.models.train_lgbm_v3 import DATASET_PATH, get_feature_cols  # noqa: E402

STG = REPO / "data" / "processed" / "stage1_v3"
DEC = REPO / "data" / "processed" / "decomp"
CEA = REPO / "data" / "external" / "cea"
EXP = REPO / "data" / "processed" / "experiments" / "v4_anchor_2026-10-31"
TZ = "Asia/Colombo"
YEARS = range(2019, 2024)
C1 = (15.587776622584745, 0.5410006800003142, -0.15493773146539366)     # F.168 all-months fit
RH_CAP = 74.0
WINDOWS = {"fit": ("2019-01-01", "2021-06-30"), "held": ("2022-10-01", "2023-12-31")}
NB, SEED = 4000, 20261031
RAWNAME = {12451: "FECT_Akurana", 33495: "FECT_Hantana_TR4"}


def training_frame():
    d = pd.read_parquet(DATASET_PATH).dropna(subset=["residual_target"]).reset_index(drop=True)
    d["t"] = pd.to_datetime(d.datetime_utc, utc=True).dt.floor("h")
    rh = []
    for sid, nm in RAWNAME.items():
        r = load_sensor_raw(sid, nm)
        r = r.assign(t=r.datetime_utc.dt.floor("h"), sensor_id=sid).groupby(["sensor_id", "t"]).humidity.mean()
        rh.append(r)
    d = d.join(pd.concat(rh).rename("rh_sensor"), on=["sensor_id", "t"])
    b0, b1 = barkjohn(0.0, CLIM_RH_KANDY), barkjohn(1.0, CLIM_RH_KANDY)
    cf1 = (d.pm25_observed - b0) / (b1 - b0)
    d["label_control"] = d.pm25_observed
    d["label_v4"] = C1[0] + C1[1] * cf1 + C1[2] * d.rh_sensor.clip(upper=RH_CAP)
    return d


def fit(d, col, feats):
    X, y = d[feats], (d[col] - d.c_prior_anchored).values
    out = {}
    for a in QUANTILES:
        m = lgb.LGBMRegressor(alpha=a, **LGBM_PARAMS); m.fit(X, y, categorical_feature=["sensor_id"]); out[a] = m
    return out


def build_T(models, feats, year, obs_h, obs_m, cea_r, season=True):
    g = pd.read_parquet(STG / f"inference_grid_{year}_s12451.parquet")
    g["datetime_utc"] = pd.to_datetime(g["datetime_utc"], utc=True)
    r = {a: models[a].predict(g[feats]) for a in QUANTILES}
    r05 = np.minimum.reduce([r[0.05], r[0.50], r[0.95]]); r95 = np.maximum.reduce([r[0.05], r[0.50], r[0.95]])
    q50 = g["c_prior_anchored"].values + np.clip(r[0.50], r05, r95)
    L, linfo = level_for_year(year); beta = float(linfo["beta"])
    T = pd.DataFrame({"datetime_utc": g["datetime_utc"].values,
                      "T_q50": (q50 + (L / beta - float(np.nanmean(q50)))) * beta})
    T["datetime_utc"] = pd.to_datetime(T["datetime_utc"], utc=True)
    tl = T.datetime_utc.dt.tz_convert(TZ); h, mo = tl.dt.hour, tl.dt.month
    orig = float(T.T_q50.mean())
    mh = T.groupby(h.values).T_q50.mean(); mh /= mh.mean()
    kh = obs_h / mh; kh /= (kh * mh).sum() / mh.sum()
    kv = h.map(kh.to_dict()).values * h.map(cea_r).values
    if season:
        mm = T.groupby(mo.values).T_q50.mean(); mm /= mm.mean()
        km = obs_m / mm; km /= (km * mm).sum() / mm.sum()
        kv = kv * mo.map(km.to_dict()).values
    T["T_q50"] = T.T_q50.values * kv
    T["T_q50"] *= orig / float(T.T_q50.mean())
    return T


def weekly(Ts):
    """weekly_cycle_apply.py for the locked years: r = w x k_band, k_band over the fit hours, T50 > 0.1 guard."""
    w = {tuple(k.split("|")): v for k, v in json.loads((DEC / "weekly_cycle_test.json").read_text())["w"].items()}
    F = pd.concat(Ts.values())
    t = F.datetime_utc.dt.tz_convert(TZ).dt.tz_localize(None)
    F = F.assign(_t=t.to_numpy(), _type=WT.day_type(t), _band=WT.band_of(t))
    F["_w"] = [w[(a, b)] for a, b in zip(F._type, F._band)]
    keep = F._t < pd.Timestamp("2021-07-01")
    for a, b in WT.CURFEW:
        keep &= ~((F._t >= a) & (F._t < pd.Timestamp(b) + pd.Timedelta(days=1)))
    Fk = F[keep]
    kb = {b: float(Fk.T_q50[Fk._band == b].mean() / (Fk.T_q50 * Fk._w)[Fk._band == b].mean()) for b, _ in WT.BANDS}
    r = np.where(F.T_q50 > 0.1, F._w * F._band.map(kb), 1.0)
    F["T_q50"] = F.T_q50 * r
    return {y: g[["datetime_utc", "T_q50"]].reset_index(drop=True) for y, g in F.groupby(F.datetime_utc.dt.year)}


def cea_daily():
    h = pd.read_csv(CEA / "kandy_aqms_hourly.csv", usecols=["pm2_5", "t_local"]).dropna()
    h = h[h.pm2_5 > 0]; h["day"] = pd.to_datetime(h.t_local).dt.floor("D")
    g = h.groupby("day").pm2_5.agg(["mean", "size"])
    return g[g["size"] >= 18]["mean"].rename("obs")


def month_ci(x, blocks, rng):
    x = np.asarray(x, float); ub = np.unique(blocks); idx = {u: np.where(blocks == u)[0] for u in ub}
    bs = [x[np.concatenate([idx[u] for u in rng.choice(ub, len(ub))])].mean() for _ in range(NB)]
    return [round(float(x.mean()), 4), [round(float(np.percentile(bs, 2.5)), 4), round(float(np.percentile(bs, 97.5)), 4)]]


def score(J, rng):
    out = {}
    for name, (a, b) in WINDOWS.items():
        w = J.loc[a:b].dropna().copy()
        n = {c: w[c] / w[c].mean() for c in ("obs", "V0", "V3", "V4")}
        blocks = (w.index.year * 100 + w.index.month).values
        se = {c: (n[c] - n["obs"]) ** 2 for c in ("V0", "V3", "V4")}
        mo = pd.DataFrame(n).groupby(blocks).mean()
        lg = np.log(w[["obs", "V0", "V3", "V4"]]); an = lg - lg.groupby(blocks).transform("mean")
        out[name] = dict(days=int(len(w)), months=int(len(np.unique(blocks))),
                         sq_err={c: round(float(se[c].mean()), 4) for c in se},
                         V0_minus_V4=month_ci(se["V0"] - se["V4"], blocks, rng),
                         V3_minus_V4=month_ci(se["V3"] - se["V4"], blocks, rng),
                         swing={c: round(float(mo[c].max() / mo[c].min()), 2) for c in mo},
                         daily_r={c: round(float(w.obs.corr(w[c])), 3) for c in ("V0", "V3", "V4")},
                         anomaly_r={c: round(float(an.obs.corr(an[c])), 3) for c in ("V0", "V3", "V4")})
    return out


def main() -> int:
    EXP.mkdir(parents=True, exist_ok=True)
    d = training_frame()
    raw = pd.read_parquet(DATASET_PATH).dropna(subset=["residual_target"])
    feats = [c for c in get_feature_cols(raw, lag_free=True) if c != "fold" and not c.startswith("fold_")]
    stored = json.loads((REPO / "results" / "models" / "stage1_v3" / "lgbm_lagfree_features.json").read_text())["features"]
    assert feats == stored and not any(c.startswith(("label_", "rh_")) for c in feats)
    dv4 = d.dropna(subset=["label_v4"])
    res = {"script": "build_v4_anchor_seen.py", "rows_control": int(len(d)), "rows_v4": int(len(dv4)),
           "rows_v4_by_sensor": dv4.sensor_id.value_counts().to_dict(),
           "label_mean": {"control": float(d.label_control.mean()), "v4": float(dv4.label_v4.mean())},
           "parity": {}, "f": {}}
    obs_h, obs_m, cea_r = sh._obs_norm("h"), sh._obs_norm("m"), sh._cea_r()
    vand = pd.read_csv(STG / "vandonkelaar_kandy_annual.csv").set_index("year")
    T = {}
    for arm, frame, col, season in (("control", d, "label_control", True), ("v4", dv4, "label_v4", False)):
        models = fit(frame, col, feats)
        pre = {y: build_T(models, feats, y, obs_h, obs_m, cea_r, season) for y in YEARS}
        T[arm] = weekly(pre)
        for y, t in pre.items():                    # pre-weekly anchor + its background: the extension tier's target
            (EXP / "pre_weekly").mkdir(exist_ok=True)
            t.to_parquet(EXP / "pre_weekly" / f"T_kandy_hourly_{y}_{arm}.parquet", index=False)
            b_annual = (1 - bv.FRAC_LOCAL_YEAR[y]) * float(vand.loc[y, "L_corrected"])
            bv.build_B_v2(y, b_annual, T_override=t).to_parquet(
                EXP / "pre_weekly" / f"B_background_hourly_{y}_v2_{arm}.parquet", index=False)
        print(f"  {arm} built", flush=True)
    B = {"control": {}, "v4": {}}
    for y in YEARS:
        b_annual = (1 - bv.FRAC_LOCAL_YEAR[y]) * float(vand.loc[y, "L_corrected"])
        for arm in T:
            B[arm][y] = bv.build_B_v2(y, b_annual, T_override=T[arm][y]).B.to_numpy()
        prod = pd.read_parquet(STG / "T_anchor" / f"T_kandy_hourly_{y}.parquet", columns=["T_q50"]).T_q50.to_numpy()
        sB = pd.read_parquet(DEC / f"B_background_hourly_{y}_v2.parquet").B.to_numpy()
        dT = float(np.max(np.abs(T["control"][y].T_q50.to_numpy() - prod)) / np.mean(prod))
        dB = float(np.max(np.abs(B["control"][y] - sB)))
        res["parity"][y] = {"T_rel_max": dT, "B_max": dB}
        print(f"  parity {y}: T rel {dT:.2e}  B {dB:.2e}", flush=True)
        if not (dT < 1e-4 and dB < 1e-3):
            raise SystemExit(f"PARITY GATE FAILED {y}")
        res["f"][y] = {a: round(float(1 - B[a][y].mean() / T[a][y].T_q50.mean()), 4) for a in T}
    S = {}
    for arm in T:
        df = pd.concat([T[arm][y].assign(B=B[arm][y]) for y in YEARS])
        df.to_parquet(EXP / f"T_{arm}.parquet", index=False)
        df["day"] = df.datetime_utc.dt.tz_convert(TZ).dt.tz_localize(None).dt.floor("D")
        S[arm] = df.groupby("day")[["T_q50", "B"]].mean()
    c = S["control"]
    v3 = []
    for y, g in c.groupby(c.index.year):
        E = g.T_q50 - g.B
        fac = (E.mean() / E.groupby(g.index.month).transform("mean")).clip(0.25, 4)
        v3.append(g.B + E * fac)
    J = pd.concat([cea_daily(), c.T_q50.rename("V0"), pd.concat(v3).rename("V3"), S["v4"].T_q50.rename("V4")],
                  axis=1, join="inner")
    res["scores"] = score(J, np.random.default_rng(SEED))
    p = EXP / "result.json"; tmp = p.with_suffix(".tmp.json")
    tmp.write_text(json.dumps(res, indent=1, default=str), encoding="utf-8"); os.replace(tmp, p)
    print(json.dumps({k: res[k] for k in ("rows_v4_by_sensor", "label_mean", "f", "scores")}, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
