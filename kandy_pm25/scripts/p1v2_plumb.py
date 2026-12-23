"""Paper 1 v2 plumbing check (frozen plan §12.4): replicates of the FULL chain on synthetic data only.

Each replicate builds a small synthetic panel (networks placed on the globe so the 300 km zone bites), a label per
training city built with the scoring-truth rules (R13), the frozen F1 feature columns (driver-like columns derived
from the synthetic CAMS stand-in and ventilation, static columns constant per city), then:
    p1v2_free   F0 / F1 / F1log / F1lin, time-blocked, D-only training, 300 km zone, 5 seeds
    p1v2_score  every city with F* = F1 (D cities via LONO within D; Cn cities trained on D only)
    p1v2_meta   the H1 engine call on Cn with pooled V
and checks: no LeakError, finite outputs, a deterministic re-fit of replicate 0 (A5), and the D/Cn guard.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

import p1v2_arms as pa
import p1v2_free as pf
import p1v2_meta as pm
import p1v2_score as ps
import p1v2_synth as sy

N_NET, N_CITY, N_D = 12, 2, 6
DAYS = 400


def _features(dates, F0, vent, rng, static):
    s = pd.Series(F0)
    f = dict(cams_pm25=F0, cams_pm25_max=F0 * np.exp(rng.normal(0.3, 0.05, len(F0))),
             cams_pm25_3d=s.rolling(3, min_periods=1).mean().to_numpy(),
             cams_pm25_r30=(s / s.rolling(30, min_periods=1).mean()).to_numpy(), cams_pm10=F0 * 1.6,
             cams_aod=0.01 * F0 + rng.normal(0, 0.02, len(F0)), cams_cycle=pf.cams_cycle(dates),
             gfas_version=pf.gfas_version(dates),
             era5_blh_mean=600 * np.exp(0.3 * vent), era5_blh_min_night=200 * np.exp(0.3 * vent),
             era5_ws10=2 + 0.8 * vent + rng.normal(0, 0.3, len(F0)),
             doy_sin=np.sin(2 * np.pi * dates.dayofyear / 365.25), doy_cos=np.cos(2 * np.pi * dates.dayofyear / 365.25),
             dow=dates.dayofweek, weekend=(dates.dayofweek >= 5).astype(int), holiday=0, fireworks=0)
    for c in pf.FEATURES:
        if c not in f:
            f[c] = static[c] if c in static else rng.normal(0, 1, len(F0))
    return pd.DataFrame(f)


def build_panel(seed):
    rng = np.random.default_rng(seed)
    sc = sy.Scenario(seed=seed, n_sites=(9, 16))
    centres = [(rng.uniform(-40, 60), rng.uniform(-100, 140)) for _ in range(N_NET)]
    centres[1] = (centres[0][0] + 1.0, centres[0][1] + 1.0)          # a neighbour network inside 300 km
    cities, frames, inputs = [], [], {}
    dates = pd.date_range("2024-01-01", periods=sy.BURN + DAYS, freq="D")
    for n in range(N_NET):
        net = sy.make_network(sc, rng)
        for c in range(N_CITY):
            for _ in range(20):
                cs = sy.make_city(sc, net, rng)
                pr = sy.draw_partitions(cs, rng, k_try=(3, 1))
                if pr is not None:
                    break
            kc, parts = pr
            lat, lon = centres[n][0] + rng.normal(0, 0.3), centres[n][1] + rng.normal(0, 0.3)
            ci = sy._city_input(sc, cs, parts, kc, n, c, dates, sy.BURN, rng, None, seed=int(rng.integers(2 ** 31)))
            # R13 label: composite over ALL truth-eligible (non-traffic) sites, Voronoi weights, 50 % cap, 80 % rule
            elig = tuple(i for i in range(cs["n"]) if not cs["traffic"][i])
            w = sy.cap_weights(sy.voronoi_pop(cs["sx"][list(elig)], cs["sy"][list(elig)], cs["gx"], cs["gy"],
                                              cs["pop"]))
            T, valid, _ = ps.composite(ci.Y, w, elig, dates, ci.window)
            static = {c_: rng.normal() for c_ in pf.FEATURES}
            vent = rng.normal(0, 1, len(dates))
            fe = _features(dates, ci.F["F0"], vent, rng, static)
            fe.insert(0, "date", dates); fe.insert(0, "city", ci.city)
            fe["label"] = np.where(valid, T, np.nan)
            frames.append(fe)
            cities.append(dict(city=ci.city, network=ci.network, lat=lat, lon=lon, is_d=n < N_D, is_cn=n >= N_D))
            inputs[ci.city] = ci
    return pd.DataFrame(cities), pd.concat(frames, ignore_index=True), inputs


def one_replicate(seed, n_seeds=pf.N_SEEDS):
    t0 = time.time()
    ct, frame, inputs = build_panel(seed)
    meta = pf.CityMeta(ct)
    preds = pf.free_estimates(frame, meta, list(ct.city), n_seeds=n_seeds)
    rows = []
    for city, ci in inputs.items():
        p = preds[preds.city == city].set_index("date").reindex(ci.dates)
        ci.F = {"F1": p.F1.to_numpy(), "F0": p.F0.to_numpy(), "F1log": p.F1log.to_numpy(),
                "F1lin": p.F1lin.to_numpy()}
        r = ps.score_city(ci, "F1", refs=["F1", "F0", "F1log", "F1lin"], B=100)["rows"]
        rows.append(r)
    R = pd.concat(rows, ignore_index=True)
    cn = set(ct[ct.is_cn].network)
    h1 = ps.pick(R, "theta", "M", 1, "F1")
    h1 = h1[h1.network.isin(cn)]
    eng = pm.run_engine(pm.make_job("H1", h1, "less"))
    fF = R[(R.quantity == "thetaF") & (R.arm == "F0")]
    return dict(seed=seed, seconds=time.time() - t0, n_rows=len(R), finite_theta=bool(np.isfinite(h1.est).all()),
                f0_vs_f1_median=float(fF.est.median()), h1_est=float(eng.est.iloc[0]), h1_p=float(eng.p.iloc[0]),
                df_reml=float(eng.df_reml.iloc[0]), n_fits=len(preds.attrs["fits"]),
                pred_hash=pa._hash(np.round(preds[["F1", "F1log", "F1lin"]].to_numpy(), 10)))


def run(out: Path, reps: int, procs: int = 1):
    out.mkdir(parents=True, exist_ok=True)
    res = [one_replicate(20261222 + i) for i in range(reps)]
    again = one_replicate(20261222)
    summary = dict(replicates=res, deterministic_refit=again["pred_hash"] == res[0]["pred_hash"])
    (out / "plumb_summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(dict(deterministic=summary["deterministic_refit"],
                          seconds=[round(r["seconds"]) for r in res],
                          f0_vs_f1=[round(r["f0_vs_f1_median"], 3) for r in res]), indent=1))
    return summary
