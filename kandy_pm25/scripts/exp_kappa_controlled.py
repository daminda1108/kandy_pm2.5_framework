"""exp_kappa_controlled.py -- Experiment K: the confinement strength kappa of the assumed spatial pattern, varied with
everything else held at production values (2026-10-20). EXPLORATORY. Spec, committed before scoring:
docs/spec_controlled_rh_kappa_2026-10-20.md (246a89a).

Non-destructive: arms are built in data/processed/experiments/rh_kappa_2026-10-20/kappa/ and only per-arm summaries
are kept. Each arm runs the PRODUCTION functions: unit_mean_pattern (build_decomp_map), the v2 increment split with
the production interval widening (build_additive_field_v2.widen), and build_v3_from_v2 with the production eps0.
Parity gate: the kappa = 0.15 arm must reproduce additive_v3 pm25_q50 to max |diff| < 1e-3.

  --years 2019 2020 ...   default 2019-2023
Out: experiments/rh_kappa_2026-10-20/kappa_results.json (+ kappa_cells_{arm}.parquet)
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
import build_additive_field_v2 as bv                                       # noqa: E402
import build_additive_field_v3 as bv3                                      # noqa: E402
import kandy_cea_baseline_tournament as bt                                 # noqa: E402
from src.stage1_satml.decomp.build_decomp_map import unit_mean_pattern     # noqa: E402
from src.stage1_satml.decomp import exposure_weighting as ew               # noqa: E402

DEC = REPO / "data" / "processed" / "decomp"
STG = REPO / "data" / "processed" / "stage1_v3"
EXP = REPO / "data" / "processed" / "experiments" / "rh_kappa_2026-10-20"
SAND = EXP / "kappa"
SAND.mkdir(parents=True, exist_ok=True)
TZ = "Asia/Colombo"
ARMS = [0.0, 0.075, 0.15, 0.30, 0.45]
CONTROL = 0.15
CEA_LL = (7.2906, 80.6337)
ATTAN_LL = (7.2731, 80.6117)
ATTAN_SPAN = ("2022-11-02", "2023-12-31")
ATTAN_OBS = 19.49
YEARS = [int(a) for a in sys.argv[sys.argv.index("--years") + 1:]] if "--years" in sys.argv else list(range(2019, 2024))


def pattern(year, kappa):
    """The undispersed pattern P (time, lat, lon) exactly as build_decomp_map.build makes it, for any kappa."""
    T = pd.read_parquet(STG / "T_anchor" / f"T_kandy_hourly_{year}.parquet", columns=["datetime_utc"])
    T["datetime_utc"] = pd.to_datetime(T["datetime_utc"], utc=True)
    grid = pd.read_parquet(STG / f"inference_grid_{year}_s12451.parquet", columns=["datetime_utc", "blh_m"])
    grid["datetime_utc"] = pd.to_datetime(grid["datetime_utc"], utc=True)
    T = T.merge(grid, on="datetime_utc", how="left").sort_values("datetime_utc").reset_index(drop=True)
    Sz, Mz = np.load(DEC / "S_emit_kandy.npz"), np.load(DEC / "M_confinement_kandy.npz")
    S, c = Sz["S_emit"].astype(np.float32), Mz["c"].astype(np.float32)
    H = float(Mz["H_ridge_m"])
    assert abs(float(Mz["kappa"]) - CONTROL) < 1e-9, "production kappa is not the control value"
    blh = T["blh_m"].to_numpy(dtype=np.float32)
    blh = np.where(np.isnan(blh), np.nanmedian(blh), blh)
    w = np.clip((H - blh) / H, 0.0, 1.0)
    SM = unit_mean_pattern(S.ravel()[None, :], c.ravel()[None, :], kappa, w)
    LA, LO = np.meshgrid(Sz["lats"], Sz["lons"], indexing="ij")
    n_t = len(T)
    return pd.DataFrame({"time": np.repeat(T["datetime_utc"].to_numpy(), 256),
                         "lat": np.tile(LA.ravel(), n_t), "lon": np.tile(LO.ravel(), n_t), "P": SM.ravel()})


def assemble_v2(year, P):
    """build_additive_field_v2.assemble_v2 with the pattern supplied (PATTERN == 'undispersed' branch)."""
    m = pd.read_parquet(DEC / f"kandy_decomp_predictions_{year}_4factor.parquet")
    b = pd.read_parquet(DEC / f"B_background_hourly_{year}_v2.parquet")
    b["time"] = pd.to_datetime(b.datetime_utc); m["time"] = pd.to_datetime(m.time)
    Ta = pd.read_parquet(bv.TANCHOR / f"T_kandy_hourly_{year}.parquet", columns=["datetime_utc", "T_q05", "T_q50", "T_q95"])
    Ta["time"] = pd.to_datetime(Ta.datetime_utc); Ta = Ta.set_index("time")
    m["T50"] = m.time.map(Ta.T_q50); m["T05"] = m.time.map(Ta.T_q05); m["T95"] = m.time.map(Ta.T_q95)
    m["T05"], m["T95"] = bv.widen(m["T05"], m["T50"], m["T95"])
    bmap = b.set_index("time")
    m["B"] = m.time.map(bmap["B"]); m["B_lo"] = m.time.map(bmap["B_lo"]); m["B_hi"] = m.time.map(bmap["B_hi"])
    P = P.copy(); P["time"] = pd.to_datetime(P.time)
    m = m.merge(P, on=["time", "lat", "lon"], how="left", validate="one_to_one")
    assert m.P.notna().all(), "pattern missing for some cells/hours"
    Pv = m["P"]

    def split(Tq, Bq):
        inc = Tq - Bq
        return Bq + np.maximum(inc, 0.0) * Pv + np.minimum(inc, 0.0)
    out = m[["time", "lat", "lon"]].copy()
    out["pm25_q50"] = split(m["T50"], m["B"])
    out["pm25_q05"] = split(m["T05"], m["B"]).clip(lower=0.0)
    out["pm25_q95"] = split(m["T95"], m["B"])
    out["pm25_blo"] = split(m["T50"], m["B_hi"])
    out["pm25_bhi"] = split(m["T50"], m["B_lo"])
    return out


def nearest(lats, lons, ll):
    return lats[np.abs(lats - ll[0]).argmin()], lons[np.abs(lons - ll[1]).argmin()]


def main():
    eps0 = float(json.loads((DEC / "additive_v3_eps.json").read_text())["eps0"])
    res = {"spec": "docs/spec_controlled_rh_kappa_2026-10-20.md (246a89a)", "eps0": eps0, "years": YEARS,
           "parity": {}, "arms": {}}
    cells = {k: [] for k in ARMS}
    maps = {k: {"ann": [], "night": []} for k in ARMS}
    for y in YEARS:
        for k in ARMS:
            v2p, v3p = SAND / f"v2_{y}_{k}.parquet", SAND / f"v3_{y}_{k}.parquet"
            assemble_v2(y, pattern(y, k)).to_parquet(v2p, index=False)
            out, ann, hourly = bv3.build_v3_from_v2(v2p, DEC / f"B_background_hourly_{y}_v2.parquet", eps0, v3p)
            out["time"] = pd.to_datetime(out.time, utc=True)
            if k == CONTROL:
                prod = pd.read_parquet(DEC / f"kandy_decomp_predictions_{y}_additive_v3.parquet",
                                       columns=["time", "lat", "lon", "pm25_q50"])
                prod["time"] = pd.to_datetime(prod.time, utc=True)
                j = out.merge(prod, on=["time", "lat", "lon"], suffixes=("", "_prod"), validate="one_to_one")
                d = float(np.abs(j.pm25_q50 - j.pm25_q50_prod).max())
                res["parity"][str(y)] = d
                print(f"  parity {y}: max |diff| {d:.2e}", flush=True)
                if not (d < 1e-3 and len(j) == len(prod)):
                    raise SystemExit(f"PARITY GATE FAILED for {y}: {d}")
            lats, lons = np.sort(out.lat.unique()), np.sort(out.lon.unique())
            tl = out.time.dt.tz_convert(TZ)
            Z = out.groupby(["lat", "lon"]).pm25_q50.mean().unstack("lon").reindex(index=lats, columns=lons).values
            nz = out[tl.dt.hour.isin(range(0, 6))].groupby(["lat", "lon"]).pm25_q50.mean().unstack("lon") \
                .reindex(index=lats, columns=lons).values
            maps[k]["ann"].append(Z); maps[k]["night"].append(nz)
            for tag, ll in (("cea", CEA_LL), ("attan", ATTAN_LL)):
                la, lo = nearest(lats, lons, ll)
                c = out[(out.lat == la) & (out.lon == lo)][["time", "pm25_q50"]].assign(site=tag)
                cells[k].append(c)
            res.setdefault("tlock_annual_abs", {})[f"{y}_{k}"] = ann
            for p in (v2p, v3p):
                p.unlink()
            print(f"  {y} kappa={k} done", flush=True)
    wr, wa, wc = ew._microenv_weights(lats, lons)
    obs = pd.read_csv(DEC / "kandy_cea_reference_check_daily.csv", parse_dates=["day"]).set_index("day").obs
    rng = np.random.default_rng(bt.SEED)
    daily = {}
    for k in ARMS:
        C = pd.concat(cells[k])
        C["tloc"] = C.time.dt.tz_convert(TZ).dt.tz_localize(None)
        C.to_parquet(EXP / f"kappa_cells_{k}.parquet", index=False)
        cea = C[C.site == "cea"].set_index("tloc").pm25_q50
        cea = cea.groupby(level=0).mean()
        daily[k] = cea.groupby(cea.index.floor("D")).mean()
        att = C[(C.site == "attan")]
        att = att[(att.tloc >= ATTAN_SPAN[0]) & (att.tloc <= ATTAN_SPAN[1] + " 23:59")].pm25_q50.mean()
        Zm = np.mean(maps[k]["ann"], axis=0); Nm = np.mean(maps[k]["night"], axis=0)
        q = lambda a: float(np.quantile(a.ravel(), 0.9) / np.quantile(a.ravel(), 0.1))
        res["arms"][str(k)] = {"annual_p90_p10": q(Zm), "night_p90_p10": q(Nm), "basin_mean": float(Zm.mean()),
                               "exposure_dynamic_uplift_pct": 100 * (ew.dynamic_exposure(Zm, wr, wa, wc) / Zm.mean() - 1),
                               "exposure_residential_uplift_pct": 100 * (float((Zm * wr).sum()) / Zm.mean() - 1),
                               "attanayake_model": float(att), "attanayake_diff_pct": 100 * (float(att) / ATTAN_OBS - 1),
                               "cea_cell_lift_pct": 100 * (float(daily[k].mean()) / float(Zm.mean()) - 1)}
    J = pd.DataFrame({"obs": obs, **{str(k): daily[k] for k in ARMS}}).dropna()
    ho = J[J.index > bt.CAL_END]
    for k in ARMS:
        a = res["arms"][str(k)]
        a["cea_held_out"] = bt.stats(ho.obs, ho[str(k)]) | {"anomaly_r": bt.anomaly_r(ho, str(k))}
        if k != CONTROL:
            d = (ho[str(k)] - ho.obs) ** 2 - (ho[str(CONTROL)] - ho.obs) ** 2
            b = bt.block_boot_mean(d.values, rng)
            a["paired_vs_control"] = {"mean": float(d.mean()), "ci95": [float(np.percentile(b, 2.5)),
                                                                        float(np.percentile(b, 97.5))]}
    p = EXP / "kappa_results.json"
    tmp = p.with_suffix(".tmp.json"); tmp.write_text(json.dumps(res, indent=1), encoding="utf-8"); os.replace(tmp, p)
    for k in ARMS:
        a = res["arms"][str(k)]; h = a["cea_held_out"]
        pv = a.get("paired_vs_control")
        print(f"kappa {k:<5} contrast {a['annual_p90_p10']:.3f} night {a['night_p90_p10']:.3f} "
              f"expo {a['exposure_dynamic_uplift_pct']:+.1f}% attan {a['attanayake_diff_pct']:+.1f}% "
              f"cea r {h['r']:.3f} rmse {h['rmse']:.2f} bias {h['bias_pct']:+.1f}% "
              + ("" if pv is None else "paired %+.2f [%+.2f, %+.2f]" % (pv["mean"], pv["ci95"][0], pv["ci95"][1])))


if __name__ == "__main__":
    main()
