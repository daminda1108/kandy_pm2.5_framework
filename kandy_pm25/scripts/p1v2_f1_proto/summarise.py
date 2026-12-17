"""summarise.py -- EXPLORATORY tables for 21_review_ml_free_estimate.md from f1_proto outputs (old spent frames).

Per-arm medians over cities of: log MSE ratio vs raw CAMS (lmr; < 0 = better than CAMS), level ratio
(mean pred / mean obs), Pearson r and within-month anomaly r; network-weighted means of lmr (each network
weight 1, as the plan's F* rule); by region; by CAMS era; seed spread; interval coverage; DI and
extrapolation diagnostics.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parents[2] / "data" / "processed" / "modular" / "p1v2_f1_proto_exploratory"


def main():
    C = pd.read_csv(OUT / "percity.csv")
    P = pd.read_parquet(OUT / "preds.parquet")
    arms = [c[:-4] for c in C.columns if c.endswith("_lmr") and not c.startswith("F1_s")]
    rows = []
    for a in arms:
        nw = C.groupby("network")[f"{a}_lmr"].mean().mean()
        rows.append(dict(arm=a, lmr_med=C[f"{a}_lmr"].median(), lmr_netw=nw,
                         win_vs_F0=(C[f"{a}_lmr"] < 0).mean(),
                         level_med=C[f"{a}_level"].median(),
                         level_absdev=np.median(np.abs(np.log(C[f"{a}_level"]))),
                         r_med=C[f"{a}_r"].median(), ar_med=C[f"{a}_ar"].median()))
    T = pd.DataFrame(rows).set_index("arm").round(3)
    print(T.to_string())
    # paired F1 vs alternatives (median of within-city difference, network bootstrap)
    rng = np.random.default_rng(20261217)
    nets = C.network.unique()
    pair = {}
    for a in arms:
        if a == "F1":
            continue
        d = C.set_index("city")[f"{a}_lmr"] - C.set_index("city")["F1_lmr"]
        dn = d.groupby(C.set_index("city").network).mean()
        bs = [rng.choice(dn.values, len(dn)).mean() for _ in range(2000)]
        pair[a] = dict(mean_net=float(dn.mean()), lo=float(np.quantile(bs, .05)), hi=float(np.quantile(bs, .95)))
    print(pd.DataFrame(pair).T.round(3).to_string())
    R = C.groupby("region").agg(n=("city", "size"), F1_lmr=("F1_lmr", "median"), F1lin=("F1_lin_lmr", "median"),
                                MOSreg=("MOS_reg_lmr", "median"), QM=("QM_reg_lmr", "median"),
                                F1_level=("F1_level", "median"), F0_level=("F0_level", "median"),
                                F1_ar=("F1_ar", "median"), F0_ar=("F0_ar", "median"),
                                F1_R0=("F1_R0_lmr", "median"), F1_R600=("F1_R600_lmr", "median"),
                                F1_LOCO=("F1_LOCO_lmr", "median")).round(3)
    print(R.to_string())
    # eras
    P["sq1"] = (P.F1 - P.obs) ** 2; P["sq0"] = (P.F0 - P.obs) ** 2
    E = P.groupby(["city", "era"])[["sq1", "sq0"]].mean()
    E["lmr"] = np.log(E.sq1 / E.sq0)
    Eg = E.reset_index().groupby("era").lmr.agg(["median", "size"]).round(3)
    print(Eg.to_string())
    # seeds
    sc = [c for c in C.columns if c.startswith("F1_s") and c.endswith("_lmr")]
    seed_sd = C[sc].std(axis=1)
    print("seed sd of per-city lmr: median", round(seed_sd.median(), 4), "max", round(seed_sd.max(), 4))
    # coverage
    cov = P.groupby("region").cov90.mean().round(3) if "cov90" in P else None
    print("cov90 overall", round(P.cov90.mean(), 3)); print(cov.to_string())
    covc = P.groupby("city").cov90.mean()
    # DI / extrapolation
    rho = C[["DI", "F1_lmr"]].corr(method="spearman").iloc[0, 1]
    rho_lvl = pd.concat([C.DI, np.abs(np.log(C.F1_level))], axis=1).corr(method="spearman").iloc[0, 1]
    print("spearman DI vs F1_lmr", round(rho, 3), " DI vs |log level|", round(rho_lvl, 3))
    print("frac obs > train max: median", C.frac_obs_gt_trainmax.median(), "max", C.frac_obs_gt_trainmax.max(),
          "; cams > train max: max", C.frac_cams_gt_trainmax.max())
    # missing BLH at test
    d_blh = (C.F1_noBLH_test_lmr - C.F1_lmr)
    print("BLH missing at test: median d lmr", round(d_blh.median(), 3), "q90", round(d_blh.quantile(.9), 3))
    summ = dict(label="EXPLORATORY -- old spent frames; never a finding", arms=T.reset_index().to_dict("records"),
                paired_vs_F1=pair, by_region=R.reset_index().to_dict("records"),
                era=Eg.reset_index().to_dict("records"), seed_sd_median=float(seed_sd.median()),
                seed_sd_max=float(seed_sd.max()), cov90=float(P.cov90.mean()),
                cov90_by_region=cov.to_dict(), cov90_city_q10_q90=[float(covc.quantile(.1)), float(covc.quantile(.9))],
                spearman_DI_lmr=float(rho), spearman_DI_abslevel=float(rho_lvl),
                blh_missing_dlmr_median=float(d_blh.median()), blh_missing_dlmr_q90=float(d_blh.quantile(.9)))
    (OUT / "summary.json").write_text(json.dumps(summ, indent=1, default=float), encoding="utf-8")


if __name__ == "__main__":
    main()
