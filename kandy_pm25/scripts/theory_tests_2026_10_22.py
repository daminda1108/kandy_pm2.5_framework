"""theory_tests_2026_10_22.py -- seven physical-theory tests of the Kandy model at the CEA station
(spec docs/spec_theory_tests_2026-10-22.md, committed before this script ran; ENS4222 enrichment).

1 ventilation vs emission timing · 2 box-model emission closure vs EDGAR · 3 odd oxygen · 4 wet removal ·
5 AOD -> PM physics · 6 unit audit + standards · 7 two time scales.
Out: data/processed/decomp/theory_tests_2026_10_22.json
"""
from __future__ import annotations

import json
import os
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
sys.path.insert(0, str(REPO))
from local_fraction_e2 import model_hourly, e2  # noqa: E402
from src.stage1_satml.decomp.emission_profile import e_at  # noqa: E402

DEC = REPO / "data" / "processed" / "decomp"
GRID = REPO / "data" / "processed" / "stage1_v3"
CEA = REPO / "data" / "external" / "cea" / "kandy_aqms_hourly.csv"
IMERG = REPO / "data" / "external" / "tier_c" / "gpm_imerg"
EDGAR = REPO / "data" / "external" / "edgar_v81"
OUT = DEC / "theory_tests_2026_10_22.json"
TZ = "Asia/Colombo"
YEARS = range(2019, 2024)
SEED = 20261022
NBOOT = 2000
NIGHT, MIDDAY = [0, 1, 2, 3, 4], [12, 13, 14, 15]
W_DOMAIN = 15_000.0
BBOX = dict(lat_min=7.2230, lat_max=7.3582, lon_min=80.5660, lon_max=80.7014)


def magnus_rh(t2m_k, d2m_k):
    """ENS4222 Part 6 / formula sheet: e_s = 6.112 exp(17.62 T / (243.12 + T)); RH = 100 e_s(Td)/e_s(T)."""
    t, d = t2m_k - 273.15, d2m_k - 273.15
    es = lambda x: 6.112 * np.exp(17.62 * x / (243.12 + x))
    return np.clip(100 * es(d) / es(t), 0, 100)


def block_boot(dates, stat, nboot=NBOOT, block=7, seed=SEED):
    """Moving-block bootstrap over days: `stat(mask_index_array)` gets resampled row positions."""
    rng = np.random.default_rng(seed)
    days = np.array(sorted(pd.unique(dates)))
    pos = {d: np.flatnonzero(dates == d) for d in days}
    nb = int(np.ceil(len(days) / block))
    out = []
    for _ in range(nboot):
        starts = rng.integers(0, max(1, len(days) - block + 1), nb)
        idx = np.concatenate([pos[days[s + k]] for s in starts for k in range(block) if s + k < len(days)])
        v = stat(idx)
        if v is not None and np.isfinite(v):
            out.append(v)
    return [float(x) for x in np.percentile(out, [2.5, 97.5])] if out else None


def load():
    h = pd.read_csv(CEA, parse_dates=["t_local"])
    h = h[h.source_set.isin(["set1", "set2"]) & h.t_local.dt.year.isin(list(YEARS))].copy()
    h["t"] = h.t_local.dt.floor("h")
    h = h.groupby("t")[["pm2_5", "o3", "co", "no2"]].mean()
    M = model_hourly()                                    # local-time index: cell, B, T
    g = []
    for y in YEARS:
        x = pd.read_parquet(GRID / f"inference_grid_{y}_s12451.parquet",
                            columns=["datetime_utc", "blh_m", "u10", "v10", "t2m", "d2m", "aod_maiac"])
        g.append(x)
    g = pd.concat(g)
    g.index = pd.to_datetime(g.datetime_utc, utc=True).dt.tz_convert(TZ).dt.tz_localize(None).dt.floor("h")
    g = g[~g.index.duplicated()].drop(columns="datetime_utc")
    t2m = g.t2m.astype(float); d2m = g.d2m.astype(float)
    if t2m.median() < 100:
        t2m, d2m = t2m + 273.15, d2m + 273.15
    g["rh"] = magnus_rh(t2m, d2m)
    g["ws"] = np.hypot(g.u10, g.v10)
    g["vi"] = g.blh_m * g.ws.clip(lower=0.5)
    J = h.join(M, how="left").join(g, how="left")
    J["E"] = J.pm2_5 - J.B
    J["hour"] = J.index.hour
    J["day"] = J.index.normalize()
    J["set"] = np.where(J.index < "2022-01-01", "set1", "set2")
    return J, M, g


# ── test 1 ───────────────────────────────────────────────────────────────────────────────────────
def test1(J):
    d = J.dropna(subset=["E", "vi"])
    inv = 1 / d.vi
    n, m = d.hour.isin(NIGHT), d.hour.isin(MIDDAY)
    vent = float(inv[n].mean() / inv[m].mean())
    obs = float(d.E[n].mean() / d.E[m].mean())
    e_ship = float(np.mean(e_at(np.array(NIGHT))) / np.mean(e_at(np.array(MIDDAY))))
    out = dict(hours=int(len(d)), vent_ratio_night_over_midday=vent, observed_E_ratio=obs,
               implied_emission_ratio=obs / vent, shipped_emission_ratio=e_ship,
               obs_pm_ratio=float(d.pm2_5[n].mean() / d.pm2_5[m].mean()),
               blh_night_median=float(d.blh_m[n].median()), blh_midday_median=float(d.blh_m[m].median()),
               ws_night_median=float(d.ws[n].median()), ws_midday_median=float(d.ws[m].median()))
    out["timing_explains_night"] = bool(0.5 <= out["implied_emission_ratio"] / e_ship <= 2.0)
    q = d[d.E > 1].copy()
    q["ly"], q["lx"] = np.log(q.E), np.log(1 / q.vi)
    q["grp"] = q.hour.astype(str) + "_" + q.index.month.astype(str)

    def slope(sub):
        y = sub.ly - sub.groupby("grp").ly.transform("mean")
        x = sub.lx - sub.groupby("grp").lx.transform("mean")
        return float((x * y).sum() / (x * x).sum()) if (x * x).sum() > 0 else None

    for name, hrs in (("all", range(24)), ("day", range(8, 18)), ("night", [20, 21, 22, 23, 0, 1, 2, 3, 4, 5])):
        s = q[q.hour.isin(list(hrs))]
        dates = s.day.to_numpy()
        out[f"elasticity_{name}"] = dict(a=slope(s), n=int(len(s)),
                                         ci95=block_boot(dates, lambda i, s=s: slope(s.iloc[i])))
    return out


# ── test 2 ───────────────────────────────────────────────────────────────────────────────────────
def edgar_domain(year, sector):
    import xarray as xr
    z = EDGAR / f"v8.1_FT2022_AP_PM2.5_{year}_{sector}_emi_nc.zip"
    if not z.exists() or not zipfile.is_zipfile(z):
        return None
    with zipfile.ZipFile(z) as f:
        name = [n for n in f.namelist() if n.endswith(".nc")][0]
        tmp = EDGAR / name
        if not tmp.exists():
            f.extract(name, EDGAR)
    ds = xr.open_dataset(tmp)
    v = ds[[k for k in ds.data_vars][0]]
    units = v.attrs.get("units", "")
    lat, lon = ds["lat"].values, ds["lon"].values
    lon = np.where(lon > 180, lon - 360, lon)
    tot = 0.0
    for i in np.flatnonzero((lat + 0.05 > BBOX["lat_min"]) & (lat - 0.05 < BBOX["lat_max"])):
        fy = (min(lat[i] + 0.05, BBOX["lat_max"]) - max(lat[i] - 0.05, BBOX["lat_min"])) / 0.1
        for j in np.flatnonzero((lon + 0.05 > BBOX["lon_min"]) & (lon - 0.05 < BBOX["lon_max"])):
            fx = (min(lon[j] + 0.05, BBOX["lon_max"]) - max(lon[j] - 0.05, BBOX["lon_min"])) / 0.1
            area = (0.1 * 111_320) * (0.1 * 111_320 * np.cos(np.radians(lat[i])))
            val = float(v.isel(lat=i, lon=j).values)
            # v8.1 emi_nc files hold annual TONNES per cell (attr units="Tonnes"); older ones kg m-2 s-1
            tot += val * fx * fy if units.lower().startswith("tonne") else val * area * fx * fy
    ds.close()
    if units.lower().startswith("tonne"):
        return dict(units=units, var=v.name, t_per_yr=tot, g_s=tot * 1e6 / 31_557_600)
    return dict(units=units, var=v.name, kg_s=tot, g_s=tot * 1000)


def test2(M, g):
    out = {}
    X = M.join(g[["vi"]], how="inner").dropna(subset=["T", "B", "vi"])
    X = X[X.index.hour.isin(range(10, 17))]
    for y in (2019, 2022):
        s = X[X.index.year == y]
        q = float(((s["T"] - s.B) * 1e-6 * s.vi * W_DOMAIN).mean())
        r = dict(Q_implied_g_s=q, hours=int(len(s)), mean_excess=float((s["T"] - s.B).mean()),
                 mean_vi=float(s.vi.mean()))
        for sec in ("TOTALS", "TRO", "RCO"):
            e = edgar_domain(y, sec)
            r[f"edgar_{sec}"] = e
        tot = r.get("edgar_TOTALS")
        if tot and tot["g_s"] > 0:
            r["ratio_implied_over_edgar"] = q / tot["g_s"]
            rr = r["ratio_implied_over_edgar"]
            r["reading"] = ("consistent" if 1 / 3 <= rr <= 3 else "excess exceeds primary emissions" if rr > 3
                            else "inconsistent (too little)")
        out[str(y)] = r
    return out


# ── test 3 ───────────────────────────────────────────────────────────────────────────────────────
def test3(J):
    out = {}
    d = J.dropna(subset=["o3", "no2"]).copy()
    d["ox"] = d.o3 + d.no2
    for s in ("set1", "set2"):
        x = d[d.set == s]
        prof = x.groupby("hour")[["o3", "no2", "ox", "pm2_5"]].mean()
        cv = lambda c: float(prof[c].std() / prof[c].mean())
        out[s] = dict(hours=int(len(x)), o3_min_hour=int(prof.o3.idxmin()), o3_max_hour=int(prof.o3.idxmax()),
                      no2_max_hour=int(prof.no2.idxmax()), pm_max_hour=int(prof.pm2_5.idxmax()),
                      cv_o3=cv("o3"), cv_no2=cv("no2"), cv_ox=cv("ox"),
                      titration_signature=bool(cv("ox") < cv("o3")),
                      profile={c: [round(float(v), 3) for v in prof[c]] for c in prof})
    cnt = d.groupby("day").ox.count()
    keep = cnt[cnt >= 18].index
    D = d[d.day.isin(keep)].groupby("day")[["ox", "B", "E"]].mean().dropna()
    rB, rE = D.ox.corr(D.B), D.ox.corr(D.E)
    dates = D.index.to_numpy()
    ci = block_boot(dates, lambda i: D.iloc[i].ox.corr(D.iloc[i].B) - D.iloc[i].ox.corr(D.iloc[i].E))
    out["daily"] = dict(days=int(len(D)), r_ox_B=float(rB), r_ox_E=float(rE), diff=float(rB - rE), diff_ci95=ci,
                        regional_indicator=bool(ci is not None and ci[0] > 0))
    return out


# ── test 4 ───────────────────────────────────────────────────────────────────────────────────────
def imerg_daily():
    r = []
    for y in YEARS:
        x = pd.read_csv(IMERG / f"gpm_imerg_{y}.csv", parse_dates=["datetime"])
        r.append(x)
    x = pd.concat(r)
    x.index = x.datetime.dt.tz_localize("UTC").dt.tz_convert(TZ).dt.tz_localize(None)
    hourly = x.precipitation.resample("h").mean()            # mm/h rate averaged over the two half-hours = mm
    return hourly.resample("D").sum(min_count=20)


def test4(J):
    cnt = J.dropna(subset=["pm2_5"]).groupby("day").pm2_5.count()
    D = J.groupby("day")[["pm2_5", "cell", "B"]].mean()
    D.loc[~D.index.isin(cnt[cnt >= 18].index), "pm2_5"] = np.nan
    rain = imerg_daily()
    D["rain"] = rain.reindex(D.index)
    for c in ("pm2_5", "cell", "B"):
        D[f"a_{c}"] = D[c] / D[c].rolling(31, center=True, min_periods=15).median()
    D = D.dropna(subset=["a_pm2_5", "a_cell", "a_B", "rain"])
    dry, wet = D.rain < 0.5, D.rain >= 10
    rng = np.random.default_rng(SEED)
    out = dict(days=int(len(D)), dry_days=int(dry.sum()), wet_days=int(wet.sum()))
    for c in ("pm2_5", "cell", "B"):
        out[f"effect_{c}"] = float(D[f"a_{c}"][wet].median() - D[f"a_{c}"][dry].median())
    D["diff"] = D.a_pm2_5 - D.a_cell
    out["paired_wet_median_cea_minus_field"] = float(D["diff"][wet].median())
    out["paired_dry_median_cea_minus_field"] = float(D["diff"][dry].median())
    months = D.index.month.to_numpy()
    bs = {k: [] for k in ("pm2_5", "cell", "B", "pw", "dd")}
    for _ in range(NBOOT):
        idx = np.concatenate([rng.choice(np.flatnonzero(months == mo), (months == mo).sum())
                              for mo in np.unique(months)])
        S = D.iloc[idx]; w, dr = S.rain >= 10, S.rain < 0.5
        for c in ("pm2_5", "cell", "B"):
            bs[c].append(S[f"a_{c}"][w].median() - S[f"a_{c}"][dr].median())
        bs["pw"].append(S["diff"][w].median())
        bs["dd"].append(S["diff"][w].median() - S["diff"][dr].median())
    for k, v in bs.items():
        out[f"ci95_{k}"] = [float(x) for x in np.nanpercentile(v, [2.5, 97.5])]
    out["wet_minus_dry_cea_minus_field"] = float(out["paired_wet_median_cea_minus_field"]
                                                 - out["paired_dry_median_cea_minus_field"])
    out["model_misses_washout"] = bool(out["ci95_pw"][1] < 0)
    return out


# ── test 5 ───────────────────────────────────────────────────────────────────────────────────────
def test5(J):
    cnt = J.dropna(subset=["pm2_5"]).groupby("day").pm2_5.count()
    mid = J[J.hour.isin(range(10, 15))]
    D = pd.DataFrame(dict(pm=J.groupby("day").pm2_5.mean(), aod=J.groupby("day").aod_maiac.mean(),
                          H=mid.groupby("day").blh_m.mean(), rh=mid.groupby("day").rh.mean()))
    D = D[D.index.isin(cnt[cnt >= 18].index)].dropna()
    D = D[(D.aod > 0.02) & (D.rh < 99)]
    y = np.log(D.pm / D.aod)
    X = np.column_stack([np.ones(len(D)), np.log(D.H), np.log(1 / (1 - D.rh / 100))])
    beta = np.linalg.lstsq(X, y, rcond=None)[0]
    rng = np.random.default_rng(SEED)
    bs = []
    for _ in range(NBOOT):
        i = rng.integers(0, len(D), len(D))
        bs.append(np.linalg.lstsq(X[i], y.to_numpy()[i], rcond=None)[0])
    bs = np.array(bs)
    return dict(days=int(len(D)), slope_logH=float(beta[1]), ci95_logH=[float(x) for x in np.percentile(bs[:, 1], [2.5, 97.5])],
                slope_logRHgrowth=float(beta[2]), ci95_logRHgrowth=[float(x) for x in np.percentile(bs[:, 2], [2.5, 97.5])],
                r_pm_aod=float(D.pm.corr(D.aod)), median_eta=float((D.pm / D.aod).median()))


# ── test 6 ───────────────────────────────────────────────────────────────────────────────────────
def test6(J):
    h = pd.read_csv(CEA, parse_dates=["t_local"])
    h = h[(h.t_local.dt.year >= 2019) & (h.t_local.dt.year <= 2023)].copy()
    f1 = e2(h, "co", 5)["f"]
    h2 = h.copy(); h2["co"] = h2.co * 1.145
    f2 = e2(h2, "co", 5)["f"]
    out = dict(f_co_p5=f1, f_co_p5_rescaled=f2, invariant=bool(abs(f1 - f2) < 1e-9))
    cnt = J.dropna(subset=["pm2_5"]).groupby("day").pm2_5.count()
    D = J.groupby("day")[["pm2_5", "cell"]].mean()
    D = D[D.index.isin(cnt[cnt >= 18].index)].dropna()
    for s, (a, b) in dict(set1=("2019-01-01", "2021-07-01"), set2=("2022-10-01", "2024-01-01")).items():
        x = D[(D.index >= a) & (D.index < b)]
        out[s] = dict(days=int(len(x)), cea_mean=float(x.pm2_5.mean()), field_mean=float(x.cell.mean()),
                      cea_days_over_SL50=int((x.pm2_5 > 50).sum()), field_days_over_SL50=int((x.cell > 50).sum()),
                      cea_days_over_WHO15=int((x.pm2_5 > 15).sum()), field_days_over_WHO15=int((x.cell > 15).sum()),
                      cea_frac_over_WHO15=float((x.pm2_5 > 15).mean()), field_frac_over_WHO15=float((x.cell > 15).mean()))
    for y in YEARS:
        x = D[D.index.year == y]
        months = x.groupby(x.index.month).size()
        q = x.groupby((x.index.month - 1) // 3).size()
        ok = bool((months >= 1).sum() >= 9 and len(q) == 4)  # gazette: 9 monthly means, >= 2 per quarter (checked below)
        mq = x.groupby([(x.index.month - 1) // 3, x.index.month]).size().groupby(level=0).size()
        ok = bool(ok and (mq >= 2).all())
        out[f"annual_{y}"] = dict(cea=float(x.pm2_5.mean()) if len(x) else None, field=float(x.cell.mean()) if len(x) else None,
                                  months=int(len(months)), gazette_complete=ok)
    return out


# ── test 7 ───────────────────────────────────────────────────────────────────────────────────────
def efold(s, maxlag):
    s = s - s.mean()
    v = (s * s).mean()
    for k in range(1, maxlag):
        if (s * s.shift(k)).mean() / v < np.exp(-1):
            return k
    return None


def test7(J, g):
    full = pd.date_range(J.index.min(), J.index.max(), freq="h")
    E = J.E.reindex(full)
    an = E - E.groupby([E.index.month, E.index.hour]).transform("mean")    # remove the climatological cycles
    Bd = J.B.resample("D").mean()
    Ba = Bd - Bd.groupby(Bd.index.month).transform("mean")
    ws = g.ws.clip(lower=0.5)
    tf = W_DOMAIN / ws / 3600
    return dict(E_efold_hours=efold(an, 72), B_efold_days=efold(Ba, 60),
                flush_h_day_median=float(tf[tf.index.hour.isin(range(10, 17))].median()),
                flush_h_night_median=float(tf[tf.index.hour.isin(NIGHT)].median()))


def main():
    J, M, g = load()
    out = {"spec": "docs/spec_theory_tests_2026-10-22.md"}
    for k, fn in (("t1_ventilation", lambda: test1(J)), ("t2_box_closure", lambda: test2(M, g)),
                  ("t3_odd_oxygen", lambda: test3(J)), ("t4_wet_removal", lambda: test4(J)),
                  ("t5_aod_physics", lambda: test5(J)), ("t6_units_standards", lambda: test6(J)),
                  ("t7_time_scales", lambda: test7(J, g))):
        out[k] = fn()
        print(k, json.dumps({a: b for a, b in out[k].items() if a != "per_month"}, default=str)[:1500])
    tmp = OUT.with_suffix(".tmp.json")
    tmp.write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    os.replace(tmp, OUT)


if __name__ == "__main__":
    main()
