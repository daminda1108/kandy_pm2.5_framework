"""physics_plan_tests_2026_10_26.py -- tests 1-3 of docs/spec_physics_plan_tests_2026-10-26.md (spec committed 31342cd
before this script ran). Exploratory. Writes data/processed/decomp/physics_plan_tests_2026_10_26.json.

Test 1  seasonal amplitude: A0 delivered field, A1 frozen damping (F.152, a = 0.375), A2 local increment made aseasonal
        (season in B only); level-free; NBRO 2021-22 (digitised) and CEA 2024-26 (driver tier).
Test 2  daily cycle conditioned on ERA5 night stability (inversion index) and wind: S0 / S1 / S2 hour factors.
Test 3  kappa-Koehler humidity growth in FECT Akurana: F0 production label, F1 ambient-RH kappa, F2 sensor-RH kappa.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
DEC = ROOT / "data" / "processed" / "decomp"
GRID = ROOT / "data" / "processed" / "stage1_v3"
CEA_H = ROOT / "data" / "external" / "cea" / "kandy_aqms_hourly.csv"
NBRO = ROOT / "data" / "external" / "nbro" / "nirmani2025_kandy_daily_digitised.csv"
FECT = ROOT / "data" / "external" / "purpleair" / "processed" / "fect_kandy_calibrated_hourly.parquet"
OUT = DEC / "physics_plan_tests_2026_10_26.json"
CEA_LL, NBRO_LL = (7.2906, 80.6337), (7.293864, 80.64136)
TZ = "Asia/Colombo"
SEED, NBOOT = 20261026, 4000
A_DAMP = 0.375                                   # frozen from F.152
INPUT = ("2019-01-01", "2021-06-30")
HELD = ("2022-10-08", "2023-08-03")
DZ = 260.0                                       # as F.144


def field_file(y, drv):
    return DEC / f"kandy_decomp_predictions_{y}_additive_v3{'_drv' if drv else ''}.parquet"


def b_file(y, drv):
    return DEC / f"B_background_hourly_{y}_v2{'_drv' if drv else ''}.parquet"


_GRIDLL = {}


def nearest(ll, y, drv):
    f = field_file(y, drv)
    if f not in _GRIDLL:
        t = pq.read_table(f, columns=["lat", "lon"])
        _GRIDLL[f] = (np.unique(t.column("lat").to_numpy()), np.unique(t.column("lon").to_numpy()))
    la, lo = _GRIDLL[f]
    return float(la[np.abs(la - ll[0]).argmin()]), float(lo[np.abs(lo - ll[1]).argmin()])


def cell_daily(ll, years, drv=False):
    """Daily (local) mean of the field's q50 at the nearest cell, plus the background B.
    Hours are pooled across the yearly files BEFORE the daily mean: local 1 January starts at 18:30 UTC on 31 December,
    which lives in the previous year's file (a per-file mean left a 6-hour night-only 1 January; fixed 2026-10-26)."""
    ft, bt = [], []
    for y in years:
        la, lo = nearest(ll, y, drv)
        ft.append(pq.read_table(field_file(y, drv), columns=["time", "lat", "lon", "pm25_q50"],
                                filters=[("lat", "==", la), ("lon", "==", lo)]).to_pandas())
        bt.append(pd.read_parquet(b_file(y, drv)))
    t = pd.concat(ft); b = pd.concat(bt)
    t["day"] = pd.to_datetime(t.time, utc=True).dt.tz_convert(TZ).dt.tz_localize(None).dt.floor("D")
    b["day"] = pd.to_datetime(b.datetime_utc, utc=True).dt.tz_convert(TZ).dt.tz_localize(None).dt.floor("D")
    t = t.drop_duplicates("time"); b = b.drop_duplicates("datetime_utc")
    n = t.groupby("day").size()
    d = t.groupby("day").pm25_q50.mean().rename("field").to_frame().join(b.groupby("day").B.mean())
    return d[n.reindex(d.index).values >= 18]          # partial days at the ends of the span are dropped


def cea_hourly():
    h = pd.read_csv(CEA_H, usecols=["pm2_5", "t_local"])
    h["t"] = pd.to_datetime(h.t_local)
    h = h.dropna(subset=["pm2_5"])
    h = h[h.pm2_5 > 0]
    h["day"] = h.t.dt.floor("D"); h["hour"] = h.t.dt.hour
    n = h.groupby("day").size()
    return h[h.day.isin(n[n >= 18].index)]


def block_ci(x, groups, rng):
    """Mean of x with a 95 % interval from resampling whole groups."""
    x = np.asarray(x, float); g = np.asarray(groups)
    ug = np.unique(g); idx = {u: np.where(g == u)[0] for u in ug}
    bs = np.empty(NBOOT)
    for i in range(NBOOT):
        pick = rng.choice(ug, len(ug), replace=True)
        bs[i] = x[np.concatenate([idx[u] for u in pick])].mean()
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return dict(mean=round(float(x.mean()), 4), ci95=[round(float(lo), 4), round(float(hi), 4)],
                n=int(len(x)), n_blocks=int(len(ug)))


# ------------------------------------------------------------------ Test 1
def test1(rng):
    # A1's month climatology of the field at the CEA cell, input period, all days
    f_in = cell_daily(CEA_LL, [2019, 2020, 2021]).loc[INPUT[0]:INPUT[1]]
    s_m = f_in.groupby(f_in.index.month).field.mean() / f_in.field.mean()

    def arms(d):
        d = d.copy()
        d["A0"] = d.field
        d["A1"] = d.field * d.index.month.map(s_m).values ** (A_DAMP - 1)
        out = []
        for y, g in d.groupby(d.index.year):
            E = g.field - g.B
            em = E.groupby(g.index.month).transform("mean")
            fac = (E.mean() / em).clip(0.25, 4)
            g = g.assign(A2=g.B + E * fac)
            out.append(g)
        return pd.concat(out)

    res = {}
    # (N) NBRO 2021-22
    nb = pd.read_csv(NBRO, parse_dates=["date"]).set_index("date").pm25_digitised.rename("obs")
    dN = arms(cell_daily(NBRO_LL, [2021, 2022])).join(nb, how="inner").dropna(subset=["obs"])
    # (C) CEA 2024-01-01 -> 2026-10-10, driver tier
    h = cea_hourly()
    cd = h.groupby("day").pm2_5.mean().rename("obs")
    dC = arms(cell_daily(CEA_LL, [2024, 2025, 2026], drv=True).loc[:"2026-10-10"]).join(cd, how="inner")
    dC = dC.loc["2024-01-01":"2026-10-10"].dropna(subset=["obs"])
    for name, d in (("NBRO_2021_22", dN), ("CEA_2024_26", dC)):
        d = d.copy()
        for c in ("obs", "A0", "A1", "A2"):                      # level-free: divide by own mean per year
            d[c + "_n"] = d[c] / d.groupby(d.index.year)[c].transform("mean")
        blocks = d.index.year * 100 + d.index.month
        r = dict(days=int(len(d)), months=int(len(np.unique(blocks))))
        mo = d.groupby([d.index.year, d.index.month])[[c + "_n" for c in ("obs", "A0", "A1", "A2")]].mean()
        r["monthly_maxmin"] = {c: round(float(mo[c + "_n"].max() / mo[c + "_n"].min()), 3) for c in ("obs", "A0", "A1", "A2")}
        r["r_daily"] = {c: round(float(np.corrcoef(d.obs, d[c])[0, 1]), 3) for c in ("A0", "A1", "A2")}
        se = {c: (d[c + "_n"] - d.obs_n) ** 2 for c in ("A0", "A1", "A2")}
        r["mse_norm"] = {c: round(float(se[c].mean()), 4) for c in se}
        for arm in ("A1", "A2"):
            r[f"paired_A0_minus_{arm}"] = block_ci(se["A0"] - se[arm], blocks, rng)
        res[name] = r
    ok = lambda arm: all(res[k][f"paired_A0_minus_{arm}"]["ci95"][0] > 0 for k in res)
    res["decision"] = ("adopt A2 (season in the background only)" if ok("A2") else
                       "adopt A1 (amplitude damping)" if ok("A1") else
                       "keep production; F.152 not confirmed on independent data")
    res["s_m_input"] = {int(k): round(float(v), 3) for k, v in s_m.items()}
    return res


# ------------------------------------------------------------------ drivers
def drivers(years):
    out = []
    for y in years:
        g = pd.read_parquet(GRID / f"inference_grid_{y}_s12451.parquet",
                            columns=["datetime_utc", "t925_K", "t2m", "d2m", "wind_speed_10m"])
        g["t"] = pd.to_datetime(g.datetime_utc, utc=True).dt.tz_convert(TZ).dt.tz_localize(None)
        out.append(g)
    g = pd.concat(out).drop_duplicates("t").set_index("t").sort_index()
    g["dth"] = g.t925_K - g.t2m + 0.0098 * DZ
    tc, td = g.t2m - 273.15, g.d2m - 273.15
    es = lambda T: 6.112 * np.exp(17.62 * T / (243.12 + T))
    g["rh"] = (100 * es(td) / es(tc)).clip(0, 100)
    return g


# ------------------------------------------------------------------ Test 2
def test2(rng):
    h = cea_hourly()
    h["r"] = h.pm2_5 / h.groupby("day").pm2_5.transform("mean")
    g = drivers([2019, 2020, 2021, 2022, 2023])
    night = g[g.index.hour <= 5]
    cls_day = night.groupby(night.index.floor("D")).dth.mean().rename("dth_night")
    wind_day = g.groupby(g.index.floor("D")).wind_speed_10m.mean().rename("wind")
    dd = pd.concat([cls_day, wind_day], axis=1)
    inp = dd.loc[INPUT[0]:INPUT[1]]
    q1, q2 = inp.dth_night.quantile([1 / 3, 2 / 3])
    wmed = inp.wind.median()
    dd["sc"] = np.where(dd.dth_night <= q1, 0, np.where(dd.dth_night <= q2, 1, 2))
    dd["wc"] = (dd.wind > wmed).astype(int)
    h = h.join(dd[["sc", "wc", "dth_night"]], on="day").dropna(subset=["sc"])
    h["daymean"] = h.groupby("day").pm2_5.transform("mean")
    fit = h[(h.day >= INPUT[0]) & (h.day <= INPUT[1])]
    test = h[(h.day >= HELD[0]) & (h.day <= HELD[1])].copy()
    S0 = fit.groupby("hour").r.mean()

    def factors(keys):
        f = fit.groupby(keys + ["hour"]).r.mean()
        ndays = fit.groupby(keys + ["hour"]).day.nunique()
        return f.where(ndays >= 20)

    S1, S2 = factors(["sc"]), factors(["sc", "wc"])
    test["S0"] = test.hour.map(S0)
    test["S1"] = [S1.get((s, hh), np.nan) for s, hh in zip(test.sc, test.hour)]
    test["S2"] = [S2.get((s, w, hh), np.nan) for s, w, hh in zip(test.sc, test.wc, test.hour)]
    test["S1"] = test.S1.fillna(test.S0); test["S2"] = test.S2.fillna(test.S0)
    for a in ("S0", "S1", "S2"):
        test["se_" + a] = (test[a] - test.r) ** 2
    day = test.groupby("day")[["se_S0", "se_S1", "se_S2", "daymean"]].mean()
    blocks = ((day.index - day.index.min()).days // 7).values
    res = dict(held_out_days=int(len(day)), fit_days=int(fit.day.nunique()),
               terciles_dth_night=[round(float(q1), 2), round(float(q2), 2)], wind_median=round(float(wmed), 2),
               mse={a: round(float(day["se_" + a].mean()), 5) for a in ("S0", "S1", "S2")})
    res["paired_S0_minus_S1"] = block_ci(day.se_S0 - day.se_S1, blocks, rng)
    res["paired_S0_minus_S2"] = block_ci(day.se_S0 - day.se_S2, blocks, rng)
    res["paired_S1_minus_S2"] = block_ci(day.se_S1 - day.se_S2, blocks, rng)
    ep = day[day.daymean > 35]
    res["episodes"] = dict(days=int(len(ep)),
                           S0_minus_S1=round(float((ep.se_S0 - ep.se_S1).mean()), 5) if len(ep) else None,
                           S0_minus_S2=round(float((ep.se_S0 - ep.se_S2).mean()), 5) if len(ep) else None)
    nm = {}
    for s in (0, 1, 2):
        hs = h[h.sc == s]
        ni = hs[hs.hour.between(0, 4)].groupby("day").r.mean()
        md = hs[hs.hour.between(12, 14)].groupby("day").r.mean()
        j = pd.concat([ni, md], axis=1, keys=["n", "m"]).dropna()
        nm[["weak", "medium", "strong"][s] + "_inversion"] = dict(days=int(len(j)),
                                                                   night_over_midday=round(float(j.n.mean() / j.m.mean()), 3))
    res["observed_night_midday_by_class"] = nm
    sup1 = res["paired_S0_minus_S1"]["ci95"][0] > 0 and (res["episodes"]["S0_minus_S1"] or 0) >= 0
    sup2 = res["paired_S1_minus_S2"]["ci95"][0] > 0 and (res["episodes"]["S0_minus_S2"] or 0) >= 0
    res["decision"] = ("S2 supported" if sup1 and sup2 else "S1 supported" if sup1 else
                       "not supported: fixed hour factors (F.137) stay")
    return res


# ------------------------------------------------------------------ Test 3
def test3(rng):
    f = pd.read_parquet(FECT)
    f = f[(f.sensor_id == 12451) & (f.qc_flag == 0)].copy()
    f["t"] = pd.to_datetime(f.datetime_utc, utc=True).dt.tz_convert(TZ).dt.tz_localize(None)
    f = f.set_index("t")[["pm2.5_cf_1", "humidity", "pm25_observed_barkjohn_clim_rh"]]
    f.columns = ["cf1", "rh_sensor", "F0"]
    g = drivers([2019, 2020, 2021, 2022, 2023])[["rh"]]
    f = f.join(g, how="inner")
    # FECT and ERA5 stamps are whole UTC hours = :30 local; CEA t_local is on the hour. Floor to the local hour
    # (a 30-min alignment uncertainty, stated in the output) so the series can be joined at all.
    f.index = f.index.floor("h")
    f = f[~f.index.duplicated(keep="first")]
    h = cea_hourly().set_index("t")[["pm2_5", "day", "hour"]]
    j = h.join(f, how="inner")
    j = j[(j.cf1 > 0) & (j.F0 > 0)]
    nday = j.groupby("day").size()
    j = j[j.day.isin(nday[nday >= 18].index)].copy()
    j["r_cea"] = j.pm2_5 / j.groupby("day").pm2_5.transform("mean")

    def shape(series):
        return series / series.groupby(j.day).transform("mean")

    def corrected(rh, k):
        rh = np.clip(rh, 0, 98)
        return j.cf1 / (1 + k * rh / (100 - rh))

    fit = (j.day >= INPUT[0]) & (j.day <= INPUT[1])
    held = (j.day >= HELD[0]) & (j.day <= HELD[1])
    grid = np.round(np.arange(0, 1.0001, 0.01), 2)
    res = dict(fit_days=int(j[fit].day.nunique()), held_out_days=int(j[held].day.nunique()), hours=int(len(j)),
               alignment_note="FECT/ERA5 :30 local stamps floored to the hour to match CEA t_local")
    if res["fit_days"] < 20 or res["held_out_days"] < 20:
        res["statistical_reading"] = "not testable: too few days with both FECT and CEA"
        return res
    kap = {}
    for arm, col in (("F1", "rh"), ("F2", "rh_sensor")):
        errs = [float(((shape(corrected(j[col], k)) - j.r_cea)[fit] ** 2).mean()) for k in grid]
        kap[arm] = float(grid[int(np.argmin(errs))])
        j[arm] = corrected(j[col], kap[arm])
    res["kappa_fitted"] = kap
    for a in ("F0", "F1", "F2"):
        j["r_" + a] = shape(j[a]); j["se_" + a] = (j["r_" + a] - j.r_cea) ** 2
    hd = j[held].groupby("day")[["se_F0", "se_F1", "se_F2"]].mean()
    blocks = ((hd.index - hd.index.min()).days // 7).values
    res["mse_held"] = {a: round(float(hd["se_" + a].mean()), 5) for a in ("F0", "F1", "F2")}
    res["paired_F0_minus_F1"] = block_ci(hd.se_F0 - hd.se_F1, blocks, rng)
    res["paired_F0_minus_F2"] = block_ci(hd.se_F0 - hd.se_F2, blocks, rng)
    nm = {}
    for a in ("cea", "F0", "F1", "F2"):
        jj = j[held]
        ni = jj[jj.hour.between(0, 4)].groupby("day")["r_" + a].mean()
        md = jj[jj.hour.between(12, 14)].groupby("day")["r_" + a].mean()
        nm[a] = round(float(ni.mean() / md.mean()), 3)
    res["night_over_midday_held"] = nm
    res["rh_median"] = dict(ambient_era5=round(float(j.rh.median()), 1), sensor=round(float(j.rh_sensor.median()), 1))
    better = [a for a in ("F1", "F2") if res[f"paired_F0_minus_{a}"]["ci95"][0] > 0]
    res["statistical_reading"] = (f"{', '.join(better)} beat F0 (interval excludes zero); kappa range check pending"
                                  if better else "no arm beats F0")
    return res


def main():
    rng = np.random.default_rng(SEED)
    out = dict(spec="docs/spec_physics_plan_tests_2026-10-26.md (31342cd)")
    for name, fn in (("test1_seasonal_amplitude", test1), ("test2_stability_daily_cycle", test2),
                     ("test3_humidity_growth", test3)):
        print(f"--- {name}", flush=True)
        out[name] = fn(rng)
        print(json.dumps(out[name], indent=1), flush=True)
    tmp = OUT.with_suffix(".tmp.json")
    tmp.write_text(json.dumps(out, indent=2), encoding="utf-8")
    os.replace(tmp, OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
