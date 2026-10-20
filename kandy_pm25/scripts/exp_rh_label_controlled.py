"""exp_rh_label_controlled.py -- Experiment H: the humidity correction of the FECT training label, constant RH 80 %
(control, production) vs hourly ERA5 RH, with everything else held identical (2026-10-20). EXPLORATORY.
Spec, committed before scoring: docs/spec_controlled_rh_kappa_2026-10-20.md (246a89a).

Each arm, from the head of the T(t) chain, all in memory (no production file is written):
  label -> residual = label - c_prior_anchored -> three lag-free LightGBM quantile heads (production params) ->
  monotone q50 on the 2019-2023 inference grids -> additive shift to the satellite level, x beta (production) ->
  sharpening exactly as sharpen_T_diurnal.py (the arm's OWN label hour and month climatologies, then the fixed CEA
  hour factors) -> coherence-capped background via build_B_v2(T_override) -> f.
Parity gate: the control arm must reproduce production T_q50 (relative max |diff| < 1e-4) and B (< 1e-3).
Scoring: the basin anchor T at CEA, level-matched to the station on the calibration window by the same rule for both
arms (equivalent to refitting beta; the spatial pattern is identical across arms, so the cell lift cancels).
Out: data/processed/experiments/rh_kappa_2026-10-20/rh_results.json (+ rh_T_{arm}.parquet)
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
import kandy_cea_baseline_tournament as bt                                   # noqa: E402
import sharpen_T_diurnal as sh                                               # noqa: E402
from kandy_rh_sensitivity import rh_from                                     # noqa: E402
from src.stage1_satml.data.calibrate_fect import CLIM_RH_KANDY, barkjohn     # noqa: E402
from src.stage1_satml.features.vandonkelaar import level_for_year            # noqa: E402
from src.stage1_satml.models.predict_T_anchor_v3 import LGBM_PARAMS, QUANTILES  # noqa: E402
from src.stage1_satml.models.train_lgbm_v3 import DATASET_PATH, get_feature_cols  # noqa: E402

STG = REPO / "data" / "processed" / "stage1_v3"
DEC = REPO / "data" / "processed" / "decomp"
CEA = REPO / "data" / "external" / "cea"
EXP = REPO / "data" / "processed" / "experiments" / "rh_kappa_2026-10-20"
EXP.mkdir(parents=True, exist_ok=True)
TZ = "Asia/Colombo"
YEARS = range(2019, 2024)
ARMS = ("control_const_rh", "hourly_rh")


def data(train_only=True):
    """Both labels. train_only: the rows the anchor is fitted on (residual_target present); otherwise every labelled
    row, which is what sharpen_T_diurnal._obs_norm takes its climatologies from."""
    d = pd.read_parquet(DATASET_PATH).dropna(subset=["residual_target" if train_only else "pm25_observed"])
    d = d.reset_index(drop=True)
    t2m, d2m = d.t2m.astype(float), d.d2m.astype(float)
    if t2m.median() < 100:
        t2m, d2m = t2m + 273.15, d2m + 273.15
    rh = pd.Series(rh_from(t2m, d2m), index=d.index)
    d["rh_missing"] = rh.isna()
    rh = rh.fillna(CLIM_RH_KANDY)          # no meteorology: the label is left at its constant-RH value in both arms
    b0, b1 = barkjohn(0.0, CLIM_RH_KANDY), barkjohn(1.0, CLIM_RH_KANDY)
    cf1 = (d.pm25_observed - b0) / (b1 - b0)                       # the raw signal behind the production label
    d["label_control_const_rh"] = d.pm25_observed
    d["label_hourly_rh"] = barkjohn(cf1, rh)
    return d


def fit(d, arm, feats):
    X, y = d[feats], (d[f"label_{arm}"] - d.c_prior_anchored).values
    models = {}
    for a in QUANTILES:
        m = lgb.LGBMRegressor(alpha=a, **LGBM_PARAMS)
        m.fit(X, y, categorical_feature=["sensor_id"])
        models[a] = m
    return models


def label_clim(d, arm, by):
    t = pd.to_datetime(d.datetime_utc, utc=True).dt.tz_convert(TZ)
    key = t.dt.hour if by == "h" else t.dt.month
    c = d.groupby(key.values)[f"label_{arm}"].mean()
    return c / c.mean()


def build_T(models, feats, year, obs_h, obs_m, cea_r):
    g = pd.read_parquet(STG / f"inference_grid_{year}_s12451.parquet")
    g["datetime_utc"] = pd.to_datetime(g["datetime_utc"], utc=True)
    r = {a: models[a].predict(g[feats]) for a in QUANTILES}
    r05 = np.minimum.reduce([r[0.05], r[0.50], r[0.95]]); r95 = np.maximum.reduce([r[0.05], r[0.50], r[0.95]])
    q50 = g["c_prior_anchored"].values + np.clip(r[0.50], r05, r95)
    L, linfo = level_for_year(year)
    beta = float(linfo["beta"])
    T = pd.DataFrame({"datetime_utc": g["datetime_utc"].values,
                      "T_q50": (q50 + (L / beta - float(np.nanmean(q50)))) * beta})
    T["datetime_utc"] = pd.to_datetime(T["datetime_utc"], utc=True)
    # sharpen_T_diurnal.main, q50 only, same arithmetic
    tl = T.datetime_utc.dt.tz_convert(TZ)
    h, mo = tl.dt.hour, tl.dt.month
    orig = float(T.T_q50.mean())
    mh = T.groupby(h.values).T_q50.mean(); mh /= mh.mean()
    kh = obs_h / mh; kh /= (kh * mh).sum() / mh.sum()
    mm = T.groupby(mo.values).T_q50.mean(); mm /= mm.mean()
    km = obs_m / mm; km /= (km * mm).sum() / mm.sum()
    kv = h.map(kh.to_dict()).values * mo.map(km.to_dict()).values * h.map(cea_r).values
    T["T_q50"] = T.T_q50.values * kv
    T["T_q50"] *= orig / float(T.T_q50.mean())
    return T


def diurnal(s):
    h = s.groupby(s.index.hour).mean(); h = h / h.mean()
    return {"night_over_midday": float(h[[0, 1, 2, 3, 4]].mean() / h[14]), "peak07_over_midday": float(h[7] / h[14])}


def main():
    d = data()
    dall = data(train_only=False)
    assert not d.rh_missing.any(), "training rows without meteorology"
    # features from the UNTOUCHED dataset: the label columns added above must never be features (they would leak)
    raw = pd.read_parquet(DATASET_PATH).dropna(subset=["residual_target"])
    feats = [c for c in get_feature_cols(raw, lag_free=True) if c != "fold" and not c.startswith("fold_")]
    stored = json.loads((REPO / "results" / "models" / "stage1_v3" / "lgbm_lagfree_features.json").read_text())["features"]
    assert feats == stored, "feature list differs from the production booster's"
    assert not any(c.startswith(("label_", "rh_missing")) for c in feats)
    vand = pd.read_csv(STG / "vandonkelaar_kandy_annual.csv").set_index("year")
    cea_r = sh._cea_r()
    res = {"spec": "docs/spec_controlled_rh_kappa_2026-10-20.md (246a89a)", "n_train_rows": int(len(d)), "n_clim_rows_without_met": int(dall.rh_missing.sum()),
           "label_mean": {a: float(d[f"label_{a}"].mean()) for a in ARMS}, "parity": {}, "arms": {}}
    Ts = {}
    for arm in ARMS:
        models = fit(d, arm, feats)
        oh, om = label_clim(dall, arm, "h"), label_clim(dall, arm, "m")
        if arm == "control_const_rh":                                 # same climatology as the production step
            assert np.allclose(oh.values, sh._obs_norm("h").values) and np.allclose(om.values, sh._obs_norm("m").values)
        parts, fs = [], {}
        for y in YEARS:
            T = build_T(models, feats, y, oh, om, cea_r)
            b_annual = (1 - bv.FRAC_LOCAL_YEAR[y]) * float(vand.loc[y, "L_corrected"])
            B = bv.build_B_v2(y, b_annual, T_override=T[["datetime_utc", "T_q50"]]).B.to_numpy()
            fs[y] = float(1 - B.mean() / T.T_q50.mean())
            if arm == "control_const_rh":
                prod = pd.read_parquet(STG / "T_anchor" / f"T_kandy_hourly_{y}.parquet", columns=["T_q50"]).T_q50.to_numpy()
                stored_B = pd.read_parquet(DEC / f"B_background_hourly_{y}_v2.parquet").B.to_numpy()
                dT = float(np.max(np.abs(T.T_q50.to_numpy() - prod)) / np.mean(prod))
                dB = float(np.max(np.abs(B - stored_B)))
                res["parity"][str(y)] = {"T_rel_max": dT, "B_max": dB}
                print(f"  parity {y}: T rel {dT:.2e}  B {dB:.2e}", flush=True)
                if not (dT < 1e-4 and dB < 1e-3):
                    raise SystemExit(f"PARITY GATE FAILED {y}: T {dT}, B {dB}")
            parts.append(T)
        T = pd.concat(parts)
        T.to_parquet(EXP / f"rh_T_{arm}.parquet", index=False)
        T["tloc"] = T.datetime_utc.dt.tz_convert(TZ).dt.tz_localize(None)
        Ts[arm] = T.set_index("tloc").T_q50.groupby(level=0).mean()
        res["arms"][arm] = {"f_by_year": fs, "f_mean": float(np.mean(list(fs.values()))),
                            "label_night_over_midday": float(oh[[0, 1, 2, 3, 4]].mean() / oh[14]),
                            "label_season_swing": float(om.max() / om.min())}
        print(f"  arm {arm} built; f mean {res['arms'][arm]['f_mean']:.3f}", flush=True)

    obs = pd.read_csv(DEC / "kandy_cea_reference_check_daily.csv", parse_dates=["day"]).set_index("day").obs
    h = pd.read_csv(CEA / "kandy_aqms_hourly.csv", parse_dates=["t_local"]).dropna(subset=["pm2_5"])
    h = h[(h.pm2_5 > 0) & (h.pm2_5 < 500)]
    hobs = h.groupby(h.t_local.dt.floor("h")).pm2_5.mean()
    J = pd.DataFrame({"obs": obs, **{a: Ts[a].groupby(Ts[a].index.floor("D")).mean() for a in ARMS}}).dropna()
    cal, ho = J[J.index <= bt.CAL_END], J[J.index > bt.CAL_END]
    scale = {a: cal.obs.mean() / cal[a].mean() for a in ARMS}         # level-matched on the window, same rule
    for a in ARMS:
        J[a] *= scale[a]
    ho = J[J.index > bt.CAL_END]
    mo = J.resample("MS").mean().dropna(); cl = mo.groupby(mo.index.month).mean()
    rng = np.random.default_rng(bt.SEED)
    for a in ARMS:
        A = res["arms"][a]
        A["level_scale_vs_control"] = float(scale[a] / scale["control_const_rh"])
        A["cea_held_out"] = bt.stats(ho.obs, ho[a]) | {"anomaly_r": bt.anomaly_r(ho, a)}
        A["cea_month_climatology_r"] = float(cl.obs.corr(cl[a]))
        th = Ts[a] * scale[a]
        hh = pd.DataFrame({"obs": hobs, "m": th.groupby(th.index.floor("h")).mean()}).dropna()
        hh = hh[hh.index > bt.CAL_END]
        A["held_out_hourly"] = {"n": int(len(hh)), "r": float(hh.obs.corr(hh.m)),
                                "station": diurnal(hh.obs), "model": diurnal(hh.m)}
    dd = (ho["hourly_rh"] - ho.obs) ** 2 - (ho["control_const_rh"] - ho.obs) ** 2
    b = bt.block_boot_mean(dd.values, rng)
    res["paired_treatment_minus_control"] = {"mean": float(dd.mean()), "ci95": [float(np.percentile(b, 2.5)),
                                                                                 float(np.percentile(b, 97.5))],
                                             "n_days": int(len(dd))}
    c0, c1 = res["arms"]["control_const_rh"], res["arms"]["hourly_rh"]
    adopt = (res["paired_treatment_minus_control"]["ci95"][1] < 0 and
             c1["cea_month_climatology_r"] >= c0["cea_month_climatology_r"] - 0.02)
    res["decision"] = ("ADOPT hourly-RH label" if adopt else
                       "KEEP production label (rule not met); report f and diurnal changes as sensitivity")
    p = EXP / "rh_results.json"
    tmp = p.with_suffix(".tmp.json"); tmp.write_text(json.dumps(res, indent=1), encoding="utf-8"); os.replace(tmp, p)
    print(json.dumps({k: v for k, v in res.items() if k != "parity"}, indent=1))


if __name__ == "__main__":
    main()
