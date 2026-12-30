"""p1v2_drivers.py -- the daily inputs of the free estimate F1: CAMS, ERA5, fire and calendar, one row per city and local
day (frozen plan 5.1; Amendment 3 A3/A4; Amendment 4 G5). Reads the night exports; needs no station and reads no PM2.5
observation.

Readings where the plan is silent (docs/p1v2_loaders_ledger_2026-12-23.md section 12):
  * local day and time zone are the panel's (all of China on Beijing time); a day needs 75 % of its hours, as for PM2.5;
  * wind speed and humidity are computed hour by hour, then averaged (the mean of u and v understates the speed);
  * ERA5 rain and radiation are totals for the hour ENDING at the stamp, so they are booked one hour earlier;
  * 3-day and 30-day means end on day t and need 1 and 20 days; the ratio is day t over its 30-day mean;
  * the faulty CAMS week of February 2024 (p1v2_free.CAMS_BLANK) is missing, not low;
  * fire: tonnes per UTC day of the same date, cells whose centre lies within 100 or 300 km of the population centroid;
  * weekend per country from `holidays`, minus make-up working days; national public holidays only.

  python scripts/p1v2_drivers.py build [--allow-missing]   writes drivers/f1_daily.parquet and f1_daily.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p1v2_free as fr                                                          # noqa: E402

P1 = Path(__file__).resolve().parents[1] / "data" / "processed" / "p1v2"
DRV, STATIC, FIRE = P1 / "drivers", P1 / "static", P1 / "raw" / "gfas_global"
CACHE, OUT = DRV / "_f1_parts", DRV / "f1_daily.parquet"
W0, W1 = pd.Timestamp("2023-07-01"), pd.Timestamp("2026-06-30")
PAD0 = W0 - pd.Timedelta(days=29)                                               # first day of the first 30-day mean
DAY_SHARE = 0.75
VERSION = 2                                                                     # raise when a partial's content changes
COLS = tuple(fr.FEATURES[:fr.FEATURES.index("edgar_pm25_density")])
AOD = {"cams_aod": "total_aerosol", "cams_aod_dust": "dust_aerosol", "cams_aod_om": "organic_matter_aerosol",
       "cams_aod_bc": "black_carbon_aerosol", "cams_aod_su": "sulphate_aerosol"}
CAMS = {"cams_pm25": "particulate_matter_d_less_than_25_um_surface", "cams_pm10": "particulate_matter_d_less_than_10_um_surface",
        **{k: f"{v}_optical_depth_at_550nm_surface" for k, v in AOD.items()},
        "cams_aod_ni": "var98-0-210-250_surface", "cams_aod_am": "var98-0-210-251_surface"}
KEYS = ["cand_id", "date"]


# ── one raw file -> combinable daily sums ─────────────────────────────────────────────────────
def local_stamp(t_ms: pd.Series, zone: pd.Series) -> pd.Series:
    """Local wall-clock time of each row."""
    t = pd.to_datetime(t_ms, unit="ms", utc=True)
    out = pd.Series(pd.NaT, index=t.index, dtype="datetime64[ns]")
    for z in zone.unique():
        m = zone == z
        out[m] = t[m].dt.tz_convert(z).dt.tz_localize(None).astype("datetime64[ns]")
    return out


def daily_sums(V: pd.DataFrame, extremes: dict) -> pd.DataFrame:
    """V: cand_id, date, values -> sum and count of each value, plus the extremes asked for ({column: 'min' | 'max'})."""
    num = [c for c in V.columns if c not in KEYS]
    g = V.groupby(KEYS)
    P = pd.concat([g[num].sum(min_count=1).add_suffix("__sum"), g[num].count().add_suffix("__n")], axis=1)
    for c, how in extremes.items():
        P[f"{c}__{how}"] = g[c].agg(how)
    return P


def rh_percent(t_k, td_k):
    """Magnus formula (Alduchov and Eskridge 1996), at most 100 %."""
    def e(k):
        c = np.asarray(k, float) - 273.15
        return np.exp(17.625 * c / (243.04 + c))
    return np.minimum(100.0 * e(td_k) / e(t_k), 100.0)


def cams_partial(X: pd.DataFrame, tz: dict) -> pd.DataFrame:
    X = X[(X.kind == "uc") & X.cand_id.isin(tz)].drop_duplicates(["cand_id", "t_ms"]).reset_index(drop=True)
    lo, hi = (pd.Timestamp(x, tz="UTC").timestamp() * 1000 for x in fr.CAMS_BLANK)
    X = X[~X.t_ms.between(lo, hi, inclusive="left")].reset_index(drop=True)
    if (X.fh >= 12).any():
        raise ValueError("a CAMS step of 12 h or more: not the most recent run")
    w = X.w.replace(0, np.nan)
    V = pd.DataFrame({k: X[f"{b}_ws"] / w * (1e9 if k in ("cams_pm25", "cams_pm10") else 1) for k, b in CAMS.items()})
    V["cand_id"], V["date"] = X.cand_id, local_stamp(X.t_ms, X.cand_id.map(tz)).dt.normalize()
    return daily_sums(V, {"cams_pm25": "max"})


def era5_partial(X: pd.DataFrame, tz: dict) -> pd.DataFrame:
    X = X[X.cand_id.isin(tz)].drop_duplicates(["cand_id", "t_ms"]).reset_index(drop=True)
    v = {c[:-3]: X[c] / X.w.replace(0, np.nan) for c in X.columns if c.endswith("_ws")}
    zone = X.cand_id.map(tz)
    t = local_stamp(X.t_ms, zone)
    u, w = v["u_component_of_wind_10m"], v["v_component_of_wind_10m"]
    S = pd.DataFrame(dict(cand_id=X.cand_id, date=t.dt.normalize(), blh=v["boundary_layer_height"], t2m=v["temperature_2m"],
                          rh=rh_percent(v["temperature_2m"], v["dewpoint_temperature_2m"]), ws10=np.hypot(u, w), u10=u, v10=w,
                          msl=v["mean_sea_level_pressure"]))
    S["blhn"] = S.blh.where(t.dt.hour < 6)
    F = pd.DataFrame(dict(cand_id=X.cand_id, date=local_stamp(X.t_ms - 3_600_000, zone).dt.normalize(),
                          tp=v["total_precipitation"].clip(lower=0) * 1000,
                          ssrd=v["surface_solar_radiation_downwards"].clip(lower=0) / 3600))
    return daily_sums(S, {"blhn": "min"}).join(daily_sums(F, {}), how="outer")


def combine(parts: list) -> pd.DataFrame:
    P = pd.concat(parts)
    how = {c: (lambda s: s.sum(min_count=1)) if c.endswith("__sum") else c.rsplit("__", 1)[1].replace("n", "sum")
           if c.endswith("__n") else c.rsplit("__", 1)[1] for c in P.columns}
    if not P.index.duplicated().any():
        return P.sort_index()
    dup = P.index.duplicated(keep=False)                                        # only days split over two files need work
    return pd.concat([P[~dup], P[dup].groupby(level=KEYS).agg(how)]).sort_index()


def part(job) -> pd.DataFrame:
    """Daily sums of one raw file, kept on disk until the file, the city list or the code version changes."""
    src, f, tz = job
    f = Path(f)
    sig = f"{VERSION}_{f.stat().st_mtime_ns}_{abs(hash_text(json.dumps(tz, sort_keys=True)))}"
    dest = CACHE / f"{src}_{f.parent.parent.parent.name}_{f.stem}.parquet"
    mark = dest.with_suffix(".sig")
    if dest.exists() and mark.exists() and mark.read_text() == sig:
        return pd.read_parquet(dest)
    P = dict(cams_nrt=cams_partial, era5=era5_partial)[src](pd.read_csv(f), tz)
    save(dest, lambda t: P.to_parquet(t))
    save(mark, lambda t: Path(t).write_text(sig))
    return P


def hash_text(s: str) -> int:
    import zlib
    return zlib.crc32(s.encode())


def save(dest: Path, write) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    t = dest.with_name(dest.name + ".tmp")
    write(t)
    os.replace(t, dest)


# ── daily values ──────────────────────────────────────────────────────────────────────────────
def means(P: pd.DataFrame, names, hours, unit_h: float) -> pd.DataFrame:
    """Daily means, missing where under 75 % of the day's steps exist. More steps than the day has is an error."""
    need = hours / unit_h
    out = {}
    for c in names:
        if (P[f"{c}__n"] > need + 0.5).any():
            raise ValueError(f"{c}: more values than hours in a day (duplicated rows?)")
        out[c] = (P[f"{c}__sum"] / P[f"{c}__n"].replace(0, np.nan)).where(P[f"{c}__n"] >= DAY_SHARE * need - 1e-9)
    return pd.DataFrame(out, index=P.index)


def day_length(P: pd.DataFrame, tz: dict) -> np.ndarray:
    import p1v2_panel as pp
    out = pd.Series(24.0, index=P.index)
    d, z = P.index.get_level_values("date").to_series().reset_index(drop=True), P.index.get_level_values("cand_id").map(tz)
    for k in pd.unique(z):
        m = np.asarray(z == k)
        out[m] = pp.day_hours(d[m], k).to_numpy()
    return out.to_numpy()


def cams_daily(P: pd.DataFrame, tz: dict, scale=None) -> pd.DataFrame:
    """scale: function of the (cand_id, date) index giving a factor for CAMS PM2.5 (the 2027 harmonisation check)."""
    # 3-hourly: a 23 or 25 hour day still holds 8 steps (7 to 9)
    D = means(P, CAMS, np.ceil(day_length(P, tz) / 3) * 3, 3.0)
    D["cams_pm25_max"] = P["cams_pm25__max"].where(D.cams_pm25.notna())
    if scale is not None:
        D[["cams_pm25", "cams_pm25_max"]] = D[["cams_pm25", "cams_pm25_max"]].mul(scale(D.index), axis=0)
    D = on_calendar(D)
    g = D.groupby(level="cand_id").cams_pm25
    D["cams_pm25_3d"] = g.transform(lambda s: s.rolling(3, min_periods=1).mean())
    D["cams_pm25_r30"] = D.cams_pm25 / g.transform(lambda s: s.rolling(30, min_periods=20).mean())
    return D


def era5_daily(P: pd.DataFrame, tz: dict) -> pd.DataFrame:
    h = day_length(P, tz)
    D = means(P, ("blh", "t2m", "rh", "ws10", "u10", "v10", "msl", "tp", "ssrd"), h, 1.0)
    D["tp"] = D.tp * h                                                          # mm per day; a gap counts as average rain
    D["blhn"] = P["blhn__min"].where(P["blhn__n"] >= DAY_SHARE * 6)
    D = on_calendar(D)
    D["dt2m"] = D.t2m - D.groupby(level="cand_id").t2m.shift(1)
    return D.rename(columns=dict(blh="era5_blh_mean", blhn="era5_blh_min_night", dt2m="era5_dt2m_24h",
                                 **{c: f"era5_{c}" for c in ("t2m", "rh", "ws10", "u10", "v10", "msl", "tp", "ssrd")}))


def on_calendar(D: pd.DataFrame) -> pd.DataFrame:
    """Every city on every day from the first to the last, so that 'the day before' is never an older day."""
    d = pd.date_range(PAD0 - pd.Timedelta(days=1), W1)
    return D.reindex(pd.MultiIndex.from_product([sorted(D.index.unique("cand_id")), d], names=KEYS))


# ── fire ──────────────────────────────────────────────────────────────────────────────────────
def circle_matrix(lat, lon, glat, glon, radii=(100.0, 300.0)):
    """Sparse (cities x radii, cells): cell area in m2 where the cell centre lies inside the circle."""
    from scipy.sparse import csr_matrix
    step = abs(glat[1] - glat[0])
    area = (np.radians(step) * 6371008.8) ** 2 * np.cos(np.radians(glat))
    r, c, a = [], [], []
    for i, (la, lo) in enumerate(zip(lat, lon, strict=True)):
        if not glat.min() <= la - radii[-1] / 111 < la + radii[-1] / 111 <= glat.max():
            raise ValueError("a fire circle leaves the downloaded area")
        y = np.flatnonzero(abs(glat - la) <= radii[-1] / 111)
        d = fr.haversine_km(la, lo, glat[y][:, None], glon[None])
        for k, R in enumerate(radii):
            u, v = np.nonzero(d <= R)
            r.append(np.full(len(u), i * len(radii) + k))
            c.append(y[u] * len(glon) + v)
            a.append(area[y[u]])
    return csr_matrix((np.concatenate(a), (np.concatenate(r), np.concatenate(c))), (len(lat) * len(radii), len(glat) * len(glon)))


def fire_file(job) -> pd.DataFrame:
    """Tonnes of PM2.5 per day within 100 and 300 km. The field of day D is stamped D+1, 00 UTC."""
    import netCDF4
    f, C = job
    f = Path(f)
    sig = f"{VERSION}_{f.stat().st_mtime_ns}_{hash_text(C.to_csv())}"
    dest = CACHE / f"gfas_{f.stem}.parquet"
    mark = dest.with_suffix(".sig")
    if dest.exists() and mark.exists() and mark.read_text() == sig:
        return pd.read_parquet(dest)
    with netCDF4.Dataset(f) as d:
        v = d["pm2p5fire"]
        if v.units != "kg m**-2 s**-1":
            raise ValueError(f"{f.name}: unexpected unit {v.units}")
        glat, glon = np.asarray(d["latitude"][:], float), np.asarray(d["longitude"][:], float)
        t = pd.to_datetime(netCDF4.num2date(d["valid_time"][:], d["valid_time"].units, only_use_cftime_datetimes=False))
        W = circle_matrix(C.lat.to_numpy(), C.lon.to_numpy(), glat, glon)
        rows = []
        for i, s in enumerate(t):
            day = s.normalize() - pd.Timedelta(days=1)
            x = fr.gfas_blank(np.ma.filled(v[i].astype(float), np.nan), day, glat, glon)
            q = (W @ x.ravel()).reshape(len(C), 2) * 86400 / 1000
            rows.append(pd.DataFrame(dict(cand_id=C.index, date=day, f100=q[:, 0], f300=q[:, 1])))
    P = pd.concat(rows, ignore_index=True)
    save(dest, lambda p: P.to_parquet(p))
    save(mark, lambda p: Path(p).write_text(sig))
    return P


def fire_daily(parts: list) -> pd.DataFrame:
    P = pd.concat(parts).drop_duplicates(KEYS).set_index(KEYS)
    D = on_calendar(P)
    B = D.groupby(level="cand_id").shift(1)
    return pd.DataFrame(dict(gfas_pm25_100km_d0=D.f100, gfas_pm25_100km_d1=B.f100, gfas_pm25_300km_d0=D.f300,
                             gfas_pm25_300km_d1=B.f300))


# ── calendar ──────────────────────────────────────────────────────────────────────────────────
def calendar(isos, fireworks: pd.DataFrame | None = None, a=W0, b=W1) -> pd.DataFrame:
    """(iso, date) -> doy_sin, doy_cos, dow, weekend, holiday, fireworks. Fireworks: the frozen list of p1v2_calendar, whose
    '*' rows count for every country; a country without rows of its own has only those."""
    import holidays

    import p1v2_calendar as pc
    if holidays.__version__ != "0.107":
        raise RuntimeError(f"holidays {holidays.__version__}: the plan pins 0.107")
    fireworks = pc.load_fireworks() if fireworks is None else fireworks
    if not {"iso2", "date"} <= set(fireworks.columns) or not (fireworks.iso2 == "*").any():
        raise ValueError("not the frozen fireworks list")
    if a.date() < pc.RANGE[0] or b.date() > pc.RANGE[1]:
        raise ValueError(f"the fireworks list covers {pc.RANGE[0]} to {pc.RANGE[1]}")
    d = pd.date_range(a, b)
    ang = 2 * np.pi * (d.dayofyear - 1) / np.where(d.is_leap_year, 366, 365)
    out = []
    for iso in sorted(isos):
        h = holidays.country_holidays(iso, years=range(a.year, b.year + 1))
        work = getattr(h, "weekend_workdays", None) or set()
        out.append(pd.DataFrame(dict(
            iso=iso, date=d, doy_sin=np.sin(ang), doy_cos=np.cos(ang), dow=d.dayofweek,
            weekend=[int(x.weekday() in h.weekend and x.date() not in work) for x in d],
            holiday=[int(x.date() in h) for x in d], fireworks=pc.fireworks_flag(iso, d, fireworks).to_numpy())))
    return pd.concat(out, ignore_index=True)


# ── the build ─────────────────────────────────────────────────────────────────────────────────
def cities() -> pd.DataFrame:
    """cand_id -> city, iso, tz, tag of the export to use (coastal cities: only the water-corrected one), lat, lon."""
    import p1v2_fetch2 as f2
    import p1v2_panel as pp
    import p1v2_static as ps
    import p1v2_truth as tr
    M = pd.concat([pd.read_csv(P1 / f"candidate_centres{s}.csv", keep_default_na=False) for s in ("", "_add13")]).set_index("cand_id")
    fixed = f2.popfix_cities()
    rows = []
    for c, (p, poly) in sorted(tr.grids().items()):
        m = M.loc[p.stem]
        la, lo = ps.centroid(*tr.load_grid(p, poly))
        rows.append(dict(cand_id=p.stem, city=c, iso=m.iso, tz=pp.city_tz(m.lat, m.lon, m.iso), lat=la, lon=lo,
                         tag="ucdb_popfix" if p.stem in fixed else p.parent.name))
    return pd.DataFrame(rows).set_index("cand_id")


def assemble(C: pd.DataFrame, D: dict, cal: pd.DataFrame, freeze_at: str | None = None) -> pd.DataFrame:
    """Join the four groups on every city and day of the window. freeze_at: the CAMS cycle no day may exceed (2027 rule, A4)."""
    F = pd.MultiIndex.from_product([C.index, pd.date_range(W0, W1)], names=KEYS).to_frame(index=False)
    F["city"], F["iso"] = F.cand_id.map(C.city), F.cand_id.map(C.iso)
    for x in D.values():
        F = F.merge(x, left_on=KEYS, right_index=True, how="left", validate="1:1")
    F = F.merge(cal, on=["iso", "date"], how="left", validate="m:1")
    F["cams_cycle"], F["gfas_version"] = fr.cams_cycle(F.date, freeze_at), fr.gfas_version(F.date)
    return F[["city", "cand_id", "iso", "date", *COLS, *fr.OPTIONAL]]


def coverage(F: pd.DataFrame) -> dict:
    """Days missing per group: for every city at once (a hole in the archive) and for single cities."""
    out = {}
    for g, c in (("cams", "cams_pm25"), ("era5", "era5_t2m"), ("gfas", "gfas_pm25_300km_d1")):
        m = F.pivot(index="date", columns="city", values=c).isna()
        everywhere = m.all(axis=1)
        part_ = m[~everywhere].sum()
        out[g] = dict(days_missing_everywhere=[str(x.date()) for x in m.index[everywhere]],
                      cities_with_other_gaps={k: int(v) for k, v in part_[part_ > 0].items()})
    return out


def check(F: pd.DataFrame, max_archive_days: int = 10, max_city_days: int = 10) -> None:
    fr.require_covers(F.columns, features=COLS)
    fr.assert_admissible(COLS)
    bad = []
    for g, v in coverage(F).items():
        n = len(v["days_missing_everywhere"])
        c = {k: x for k, x in v["cities_with_other_gaps"].items() if x > max_city_days}
        if n > max_archive_days:
            bad.append(f"{g}: {n} days missing for every city, {v['days_missing_everywhere'][0]} to {v['days_missing_everywhere'][-1]}")
        if c:
            bad.append(f"{g}: {len(c)} cities lack more than {max_city_days} days, e.g. {list(c.items())[:3]}")
    if bad:
        raise ValueError("; ".join(bad))


LIMITS = dict(cams_pm25=(0, 5000), cams_aod=(0, 10), era5_blh_mean=(5, 6000), era5_t2m=(210, 325), era5_rh=(1, 100),
              era5_ws10=(0, 40), era5_tp=(0, 1000), era5_ssrd=(0, 450), era5_msl=(9e4, 1.09e5), gfas_pm25_300km_d0=(0, 1e6))


def check_ranges(F: pd.DataFrame) -> None:
    """A value outside its physical range means a wrong unit or a wrong column."""
    bad = [f"{c}: {F[c].min():.4g} to {F[c].max():.4g}" for c, (lo, hi) in LIMITS.items() if ((F[c] < lo) | (F[c] > hi)).any()]
    if (F.cams_pm25_max < F.cams_pm25 * (1 - 1e-9)).any() or (F.era5_ws10 < np.hypot(F.era5_u10, F.era5_v10) - 1e-6).any():
        bad.append("a maximum below its mean, or a wind speed below the mean vector")
    m = F.groupby("date").cams_aod.agg(["median", "count"])
    m = m["median"].where(m["count"] >= 50)
    low = m[m < 0.2 * m.rolling(31, center=True, min_periods=10).median()]
    if len(low):
        bad.append(f"CAMS loses its particles in every region at once on {[str(x.date()) for x in low.index[:8]]}: a faulty run?")
    if bad:
        raise ValueError("out of range: " + "; ".join(bad))


def use(**kw) -> None:
    """Set the window and folders of this module, here and in worker processes (p1v2_year.py)."""
    globals().update(kw)


def _worker(kw: dict) -> None:
    use(**kw)


def build(workers: int = 3, freeze_at: str | None = None, scale=None) -> pd.DataFrame:
    C = cities()
    jobs = {s: [(s, str(f), C.tz[C.tag == tag].to_dict()) for tag in sorted(C.tag.unique())
                for f in sorted((DRV / tag / s / "raw").glob("*.csv"))] for s in ("era5", "cams_nrt")}
    fires = [(str(f), C[["lat", "lon"]]) for f in sorted(FIRE.glob("*.nc"))]
    with ProcessPoolExecutor(workers, initializer=_worker, initargs=(dict(W0=W0, W1=W1, PAD0=PAD0, CACHE=CACHE),)) as ex:
        fe, fc, fg = ex.map(part, jobs["era5"]), ex.map(part, jobs["cams_nrt"]), ex.map(fire_file, fires)
        era, cam, fire = list(fe), list(fc), list(fg)
    tz = C.tz.to_dict()
    D = dict(cams=cams_daily(combine(cam), tz, scale), era5=era5_daily(combine(era), tz), gfas=fire_daily(fire))
    F = assemble(C, D, calendar(C.iso.unique(), a=W0, b=W1), freeze_at)
    check_ranges(F)
    return F.assign(tz=F.city.map(C.set_index("city").tz))                 # the clock of "date"; the join compares it with the panel's


def extras(C: pd.DataFrame | None = None, allow_missing: bool = False) -> pd.DataFrame:
    """Inputs of the sensitivity arms only (Amendment 10, M4), never of F*: CAMS at the city's central point, MAIAC AOD, and
    GEOS-CF PM2.5 (version 1, then version 2 where version 1 has ended). A coastal city takes its water-corrected export.
    ACAG (p1v2_acag.py) is one value per city; without its table there is no column, and the run lists the arm as skipped."""
    C = cities() if C is None else C
    src = dict(cams_pm25_centroid=[("cams_nrt_centroid", "particulate_matter_d_less_than_25_um_surface_mean", 1e9)], maiac_aod=[("maiac", "aod_mean", 1.0)],
               geoscf_pm25=[("geoscf_v1", "PM25_RH35_GCC_mean", 1.0), ("geoscf_v2", "PM25_RH35_mean", 1.0)])
    F = pd.MultiIndex.from_product([C.index, pd.date_range(W0, W1)], names=KEYS).to_frame(index=False).set_index(KEYS)
    lost = []
    for out, files in src.items():
        F[out] = np.nan
        for name, col, scale in files:
            for tag, c in C.groupby("tag"):
                p = DRV / tag / f"{name}_daily.parquet"
                if not p.exists():
                    lost.append(f"{tag}/{name}")
                    continue
                d = pd.read_parquet(p, columns=["cand_id", "local_date", col])
                d = d[d.cand_id.isin(c.index)].assign(date=lambda x: pd.to_datetime(x.local_date)).set_index(KEYS)[col] * scale
                F[out] = F[out].fillna(d[~d.index.duplicated()].reindex(F.index))
    a = DRV / "f1_acag.csv"
    if not a.exists():
        lost.append(a.name)
    if lost and not allow_missing:
        raise ValueError(f"exports of the sensitivity arms still missing: {lost}")
    F = F.reset_index()
    if a.exists():
        A = pd.read_csv(a, dtype={"cand_id": str}).set_index("cand_id")
        F[list(A.columns)] = A.reindex(F.cand_id).to_numpy()
    return F.assign(city=F.cand_id.map(C.city)).drop(columns="cand_id")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build", "extras"])
    ap.add_argument("--allow-missing", action="store_true", help="trial table while exports are still arriving")
    a = ap.parse_args()
    t0 = time.time()
    if a.cmd == "extras":
        X = extras(allow_missing=a.allow_missing)
        out = OUT.with_name("f1_extra_trial.parquet" if a.allow_missing else "f1_extra.parquet")
        save(out, lambda t: X.to_parquet(t, index=False))
        print(X.notna().groupby(X.date.dt.year).mean().round(3).to_string(), f"\n-> {out}")
        return 0
    F = build()
    cov = coverage(F)
    if not a.allow_missing:
        check(F)
    out = OUT.with_name("f1_daily_trial.parquet") if a.allow_missing else OUT
    save(out, lambda t: F.to_parquet(t, index=False))
    save(out.with_suffix(".json"), lambda t: Path(t).write_text(json.dumps(dict(
        cities=int(F.city.nunique()), days=int(F.date.nunique()), window=[str(W0.date()), str(W1.date())], coverage=cov), indent=1),
        encoding="utf-8", newline="\n"))
    print(F[[*COLS, *fr.OPTIONAL]].describe().T[["count", "min", "50%", "max"]].to_string(float_format=lambda x: f"{x:.4g}"))
    for g, v in cov.items():
        d = v["days_missing_everywhere"]
        full = sum(x >= F.date.nunique() - len(d) for x in v["cities_with_other_gaps"].values())
        print(f"{g}: {len(d)} days missing everywhere" + (f" (first {d[0]}, last {d[-1]})" if d else "") +
              f"; {full} cities with nothing yet; {len(v['cities_with_other_gaps']) - full} with other gaps")
    print(f"{F.city.nunique()} cities x {F.date.nunique()} days -> {out} ({time.time() - t0:.0f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
