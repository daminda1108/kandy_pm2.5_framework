"""p1v2_year.py -- the prospective year (2027-04-01 to 2028-03-31, or three months later under the plan's slip rule): downloads,
station days and free-estimate inputs for p1v2_run.py (frozen plan 6, 9.1, 12.3; Amendment 3 A3 and A4; Amendment 11).

Nothing is chosen again. Cities, stations, merges, clocks and number resolution are those of the registered panel; only the
rules on values, days and faulty stations run on the new data. Everything lies in its own folder, so no file of the data
window changes.

  python scripts/p1v2_year.py fetch ITEM [--dry-run]   one item, or `stations`, `inputs`; at night, after 2028-06-30
                                                       (slip year: after 2028-09-28)
  python scripts/p1v2_year.py cache SRC                one direct feed -> one file per station
  python scripts/p1v2_year.py inputs                   the daily input table, plain and with CAMS at the level of 49R1
  python scripts/p1v2_year.py stations                 the daily PM2.5 files (refused before the registration and 2028-07-01)
  python scripts/p1v2_run.py confirm --year data/processed/p1v2/year2027

  --validated   the second round: European and US feeds downloaded again once they are validated, all others as before

Before `stations`, write year2027/cams_cycles.csv by hand (cycle, start, source): every CAMS cycle of the year with the date of
its first run, from ECMWF's cycle pages. The code is frozen by then, so this list cannot live in it.
"""
from __future__ import annotations

import argparse
import contextlib
import json
import os
import shutil
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p1v2_drivers as dr                                              # noqa: E402
import p1v2_io as pio                                                  # noqa: E402
import p1v2_loaders as pl                                              # noqa: E402
import p1v2_panel as pp                                                # noqa: E402
import p1v2_run as pr                                                  # noqa: E402
import p1v2_screens as sc                                              # noqa: E402
import p1v2_spec as sp                                                 # noqa: E402

P1 = pio.P1
ROOT, VALIDATED = P1 / "year2027", P1 / "year2027_validated"
REVALIDATED = ("aqs", "eea")                                           # feeds that publish validated data later
STATION_ITEMS = ("aqs_meta", "eea_meta", "cnemc", "aqs", "eea", "nsw", "rmcab", "monitorar", "openaq")
INPUT_ITEMS = ("cams_nrt", "era5", "supplement", "gfas", "gee_drain")
SECOND = ("aqs_meta", "eea_meta", *INPUT_ITEMS)                        # items of p1v2_fetch2.py
# reasons given before the panel's station screens; every other station of a city took part in them
EARLY = {"not_reference", "invalid_iso", "grade_review", "no_own_position", "outside_urban_centre", "iso_mismatch_in_city", *pp.EXCLUDED_ISO.values()}
COLS = ["city", "site_id", "date", "pm25", "n_hours", "complete", "n_fill", *pp.MARKS, "period"]
MIN_RATIO_CITIES = 3
LAG_DAYS = 90                                                          # the US file of 2026-06-26 held 757 of 778 stations for March, 296 for May


@contextlib.contextmanager
def setting(*pairs):
    """Set module constants for a while. pairs: (module, {name: value}); a name the module does not have is an error."""
    old = [(m, {k: getattr(m, k) for k in kw}) for m, kw in pairs]
    try:
        for m, kw in pairs:
            for k, v in kw.items():
                setattr(m, k, v)
        yield
    finally:
        for m, kw in old:
            for k, v in kw.items():
                setattr(m, k, v)


def span(days: pd.DatetimeIndex) -> dict:
    return dict(W0=days[0], W1=days[-1])


def years(days: pd.DatetimeIndex) -> list:
    return list(range(days[0].year, days[-1].year + 1))


def feed(root: Path, days: pd.DatetimeIndex, src: str = "", base: Path | None = None):
    """Station readers on the year's files. base: the provisional year, from which a validated round takes the other feeds."""
    r = base if base is not None and src not in REVALIDATED else root
    return setting((pl, dict(span(days), YEARS=tuple(years(days)), RAW=r / "raw", CACHE=r / "cache" / "direct")),
                   (pp, dict(span(days), CACHE=r / "cache", UNITS=r / "openaq" / "units", CNEMC_RAW=r / "raw" / "cnemc_months",
                             CNEMC_GAP=r / "raw" / "cnemc_quotsoft", CNEMC_FILL=False)))


def input_window(root: Path, days: pd.DatetimeIndex):
    return setting((dr, dict(span(days), PAD0=days[0] - pd.Timedelta(days=29), DRV=root / "drivers", FIRE=root / "raw" / "gfas_global",
                             CACHE=root / "drivers" / "_f1_parts", OUT=root / "drivers" / "f1_daily.parquet")))


# ── downloads ─────────────────────────────────────────────────────────────────────────────────
def registered_sites(panel: Path) -> pd.DataFrame:
    """The stations of the assigned cities; other candidate cities are not downloaded."""
    s = pd.read_csv(panel / "sites.csv", dtype={"src_id": str}, keep_default_na=False, na_values=[""], low_memory=False)
    return s[s.city.isin(json.loads((panel / "assignment.json").read_text(encoding="utf-8"))["cities"])]


def openaq_plan(sites: pd.DataFrame, yrs) -> pd.DataFrame:
    """Every OpenAQ station of the registered cities, both calendar years: its census end date is older than the year."""
    s = sites[(sites.src == "openaq") & sites.city.notna() & ~sites.reason.isin(EARLY)]
    return pd.DataFrame([dict(test="P1V2", panel="p1v2", city=r.city, loc=int(r.src_id), rank=-1, year=y) for r in s.itertuples() for y in yrs])


@contextlib.contextmanager
def fetch_window(root: Path, days: pd.DatetimeIndex, sites: pd.DataFrame):
    """The two download programs, pointed at the year. Their items for the data window are not touched."""
    import openaq_archive as oa
    import p1v2_fetch as f1
    import p1v2_fetch2 as f2
    raw, one = root / "raw", pd.Timedelta(days=1)
    months = pd.period_range((days[0] - 31 * one).to_period("M"), (days[-1] + one).to_period("M"), freq="M")
    # stamps mark the end of the hour: the last hour of the last day lies in the next day's file
    china = dict(gap=list(pd.date_range(days[0], days[-1] + one)), thin=[], overlap=[])
    own = f2.supplement
    funcs = dict(f2.FUNCS, supplement=lambda dry: own(dry, ["cams_nrt", "era5"]))
    with setting((f1, dict(span(days), YEARS=years(days), RAW=raw, PROV=raw / "provenance.jsonl", openaq_plan=lambda: openaq_plan(sites, years(days)),
                           cnemc_gap_days=lambda: china)),
                 (f2, dict(span(days), YEARS=years(days), RAW=raw, DRV=root / "drivers", MONTHS=months, GEE_FOLDER="P1V2_DRIVERS_2027",
                           GEE_ITEMS=["cams_nrt", "era5"], DS_ITEMS=["gfas"], FUNCS=funcs, supp_remote=funcs["supplement"])),
                 (oa, dict(ARCH=root / "openaq", UNITS=root / "openaq" / "units"))):
        yield f1, f2


def download_after(days: pd.DatetimeIndex) -> pd.Timestamp:
    """The plan's scoring date, or LAG_DAYS after the year's last day if that is later (the slip year)."""
    return max(pd.Timestamp(sp.load_spec()["window"]["prospective_scoring_after"]), days[-1] + pd.Timedelta(days=LAG_DAYS))


def fetch(item: str, root: Path, days: pd.DatetimeIndex, sites: pd.DataFrame, dry: bool, today=None) -> int:
    after = download_after(days)
    if not dry and pd.Timestamp(today or pd.Timestamp.now().normalize()) <= after:
        raise SystemExit(f"downloads start after {after.date()}: an unfinished file would be kept as if it were complete")
    items = dict(stations=STATION_ITEMS, inputs=INPUT_ITEMS).get(item, (item,))
    code = 0
    with fetch_window(root, days, sites) as (f1, f2):
        for i in items:
            m = f2 if i in SECOND else f1
            with setting((sys, dict(argv=[m.__name__, dict(cnemc="cnemc_gap").get(i, i), *(["--dry-run"] if dry else [])]))):
                code = max(code, m.main())
    return code


# ── China: the year comes from the daily files of the second copy alone ───────────────────────
def cnemc_months(root: Path, days: pd.DatetimeIndex, sites: pd.DataFrame) -> int:
    """Daily station files -> the month tables p1v2_panel.cnemc_pass reads (stamps kept as published). Positions are those of the
    registered panel; a station it does not know is left out. Returns the number of days without a file."""
    s = sites[sites.src == "cnemc"]
    pos = s.assign(k=s.site_id.str[6:]).set_index("k")[["lat", "lon"]]
    src, out = root / "raw" / "cnemc_quotsoft", root / "raw" / "cnemc_months"
    out.mkdir(parents=True, exist_ok=True)
    lost, parts = 0, {}
    for t in pd.date_range(days[0], days[-1] + pd.Timedelta(days=1)):
        f = src / f"china_sites_{t:%Y%m%d}.csv"
        if not f.exists():
            lost += 1
            continue
        x = pd.read_csv(f, encoding="utf-8-sig")
        x = x[x.type.isin(["PM2.5", "O3"])].melt(["date", "hour", "type"], var_name="station_id", value_name="v")
        x = x[x.station_id.isin(pos.index)].dropna(subset=["v"])
        if (x.date.astype(str) != f"{t:%Y%m%d}").any() or x.duplicated(["hour", "type", "station_id"]).any():
            raise ValueError(f"{f.name}: another day's rows, or a station-hour twice")
        parts.setdefault(t.strftime("%Y-%m"), []).append(x)
    for m, p in parts.items():
        x = pd.concat(p, ignore_index=True)
        x["datetime_utc"] = (pd.to_datetime(x.date.astype(str), format="%Y%m%d") + pd.to_timedelta(x.hour.astype(int), unit="h")).dt.tz_localize("UTC")
        x = x.pivot(index=["station_id", "datetime_utc"], columns="type", values="v").reindex(columns=["PM2.5", "O3"]).reset_index()
        x = pd.DataFrame(dict(station_id=x.station_id, lat=x.station_id.map(pos.lat), lon=x.station_id.map(pos.lon), pm25=x["PM2.5"].astype(float),
                              o3=x["O3"].astype(float), datetime_utc=x.datetime_utc))
        dr.save(out / f"{m}.parquet", lambda q, x=x: x.to_parquet(q, index=False))
    return lost


def china_daily(root: Path, days: pd.DatetimeIndex, sites: pd.DataFrame) -> pd.DataFrame:
    n = cnemc_months(root, days, sites)
    print(f"  cnemc: {n} days without a file", flush=True)
    city = sites.set_index("site_id").city
    _, D, O = pp.cnemc_pass([str(p) for p in pd.period_range(days[0], days[-1], freq="M")], force=True,
                            city_of=lambda s: ("cnemc:" + s.station_id.astype(str)).map(city), unit="registered")
    if not pp.ozone_phase_ok(O.set_index("hour_local").o3_mean):
        raise ValueError("cnemc: ozone does not peak in the afternoon; the clock of the files has changed")
    return D


# ── station days ──────────────────────────────────────────────────────────────────────────────
def screens(g: pd.DataFrame, D: pd.DataFrame, long_run: pd.Series, cams: pd.Series | None) -> pd.Series:
    """The panel's rules for a faulty station (plan 11.2), on the year's data: site_id -> reason or ''."""
    out = pd.Series("", index=g.site_id)
    out[out.index.map(long_run).fillna(0) > pp.LONG_RUN_SHARE] = "flat_runs_ge72h"
    left = out.index[out == ""]
    m = D[D.complete & D.site_id.isin(left)].groupby("site_id").pm25.mean()
    r = (m / m.median()).reindex(left)
    out[left[(r.notna() & ~r.between(*pp.LEVEL_BAND)).to_numpy()]] = "level_outside_fifth_to_5x"
    left = out.index[out == ""]
    h = g[g.site_id.isin(left)]
    if len(h):
        w = pp.screen_city(h, D[D.site_id.isin(left)], cams)
        out[w.index[w != ""]] = w[w != ""]
    return out


def station_days(panel: Path, root: Path, days: pd.DatetimeIndex, cams: dict, base: Path | None = None) -> tuple[dict, pd.DataFrame]:
    """({city: daily table}, one row per registered station with what became of it)."""
    S = pd.read_csv(panel / "sites.csv", dtype={"src_id": str}, keep_default_na=False, na_values=[""], low_memory=False)
    C = pd.read_csv(panel / "cities.csv", keep_default_na=False, na_values=[""]).set_index("city")
    cities = json.loads((panel / "assignment.json").read_text(encoding="utf-8"))["cities"]
    S["reason"] = S.reason.fillna("")
    S = S[S.city.isin(cities) & ~S.reason.isin(EARLY)]
    keep = set(S.site_id[S.status == "panel"])
    use = S[S.merged_into.isin(keep)]                                   # the panel's stations and the records merged into them
    file, brk = {}, [pd.DataFrame(columns=["site_id", "t"])]
    for s in sorted(set(S.src) & set(pl.SOURCES)):
        with feed(root, days, s, base):
            c = pl.cached_sites(s)
            file.update(zip(c.site_id, c.file))
            brk.append(pl.cached_breaks(s))
    ending, home = {**pl.HOUR_ENDING, **pp.HOUR_ENDING}, S.set_index("site_id").merged_into
    BR = pd.concat([b for b in brk if len(b)] or brk[:1])
    BR = BR.assign(site_id=BR.site_id.map(home).fillna(BR.site_id))
    CN = pd.DataFrame()
    if (S.src == "cnemc").any():
        with feed(root, days, "cnemc", base):
            CN = china_daily(root if base is None else base, days, S)
            cs = pd.read_parquet(pp.CACHE / "cnemc_stations.parquet").set_index("site_id").long_run_share
    out, log = {}, []
    for city in sorted(cities):
        g, tz, whole = S[S.city == city], C.tz[city], bool(C.integer_network[city])
        raws, mine = {}, use[use.city == city]
        for r in g[g.src != "cnemc"].itertuples():
            with feed(root, days, r.src, base):
                if r.src == "openaq":
                    x = pp.openaq_load(r.src_id, years(days))
                else:
                    x = pl.cached_hourly(r.src, file[r.site_id]) if r.site_id in file else pd.DataFrame()
            if len(x):
                lo, hi = days[0].tz_localize("UTC") - pd.Timedelta(days=1), days[-1].tz_localize("UTC") + pd.Timedelta(days=2)
                x = x[(x.t_utc >= lo) & (x.t_utc < hi)].reset_index(drop=True)
            if len(x):
                raws[r.site_id] = x
        if raws:
            pp.drop_high(raws, g.set_index("site_id").src.map(ending))
        parts, runs = [], {}
        for r in mine[mine.site_id.isin(list(raws))].itertuples():
            d, st = pp.hourly_to_daily(raws[r.site_id].assign(site_id=r.site_id), tz, whole, hour_ending=ending[r.src])
            m = pp.day_marks(raws[r.site_id], tz, ending[r.src]).set_index("date")
            parts.append(d.assign(**{c: d.date.map(m[c]).eq(True).astype(int) for c in pp.MARKS}))
            runs[r.site_id] = float(st.long_run_share.iloc[0])
        if len(CN):
            x = CN[CN.site_id.isin(mine.site_id)]
            parts.append(x)
            runs |= cs.reindex(x.site_id.unique()).to_dict()
        D = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=["site_id", "date", "pm25", "n_hours", "complete"])
        D = D[(D.date >= days[0]) & (D.date <= days[-1])]
        why = pd.Series("no_data_in_window", index=mine.site_id)
        h = mine[mine.site_id.isin(D.site_id.unique())]
        if len(h):
            w = screens(h, D, pd.Series(runs), cams.get(city))
            why[w.index] = w
        good = mine[mine.site_id.map(why) == ""]
        n = D[D.complete.astype(bool)].groupby("site_id").size()
        # a merged station: its own record first, then the city's own network, then the fuller record (as p1v2_panel.merge_sites)
        order = good.assign(own=good.site_id != good.merged_into, other=good.network != good.city_network, n=-good.site_id.map(n).fillna(0)).sort_values(
            ["merged_into", "own", "other", "n", "site_id"])
        M = pp._fill(D[D.site_id.isin(good.site_id)], {k: list(v.site_id) for k, v in order.groupby("merged_into")})
        M = M.sort_values(["site_id", "date"]).assign(city=city, period=0)
        for c in ("n_fill", *pp.MARKS):
            M[c] = pd.to_numeric(M[c]).fillna(0).astype(int) if c in M else 0
        for s_, b_ in BR[BR.site_id.isin(M.site_id.unique())].groupby("site_id"):
            k = M.site_id == s_
            M.loc[k, "period"] = sc.period_of(M.date[k], b_.t.dt.tz_convert(tz).dt.tz_localize(None))
        out[city] = M[COLS].astype(dict(pm25=float, n_hours=int, complete=bool)).assign(date=lambda x: pd.to_datetime(x.date)).reset_index(drop=True)
        log.append(pd.DataFrame(dict(city=city, site_id=mine.site_id.to_numpy(), station=mine.merged_into.to_numpy(), result=mine.site_id.map(why).replace("", "used").to_numpy(),
                                     complete_days=mine.site_id.map(n).fillna(0).astype(int).to_numpy())))
    return out, pd.concat(log, ignore_index=True)


def build(panel: Path, root: Path, days: pd.DatetimeIndex, base: Path | None = None, registered: Path = pio.REGISTERED, today=None) -> dict:
    """The year's folder as p1v2_run.py reads it. Prints and stores counts only."""
    panel, root = Path(panel), Path(root)
    pio.assert_year_open(registered, panel, today)
    if (root / "manifest.json").exists():
        raise SystemExit(f"{root}/manifest.json exists: the year is built once")
    root.mkdir(parents=True, exist_ok=True)
    where = base or root
    for f in ("f1_daily.parquet", "f1_daily_harmonised.parquet"):       # A4 (iii): the CAMS check is fixed before any PM2.5 is read
        if not (where / "drivers" / f).exists():
            raise SystemExit(f"make the inputs first: {where / 'drivers' / f} is missing")
    pr.cycle_views(pd.read_csv(where / "cams_cycles.csv"), days)        # refuses a list that does not cover the year
    if base is not None:
        shutil.copyfile(base / "cams_cycles.csv", root / "cams_cycles.csv")
    d = pd.read_parquet(where / "drivers" / "f1_daily.parquet", columns=["city", "date", "cams_pm25"])
    out, log = station_days(panel, root, days, {c: g.set_index("date").cams_pm25 for c, g in d.groupby("city")}, base)
    A = json.loads((panel / "assignment.json").read_text(encoding="utf-8"))["cities"]
    sha = {}
    for c, x in out.items():
        n = pio.file_name(c)
        p = root / ("daily" if A[c] == "D" else "sealed") / n
        (root / "daily").mkdir(exist_ok=True)
        dr.save(p, lambda t, x=x: x.to_parquet(t, index=False))
        sha[f"daily/{n}"] = pio.sha256(p)
    shutil.copyfile(panel / "assignment.json", root / "assignment.json")
    dr.save(root / "sites_year.csv", lambda t: log.to_csv(t, index=False))
    sha |= {n: pio.sha256(root / n) for n in ("sites_year.csv", "cams_cycles.csv")}
    sha |= {f"drivers/{n}": pio.sha256(where / "drivers" / n) for n in ("f1_daily.parquet", "f1_daily_harmonised.parquet")}
    man = dict(feeds="provisional" if base is None else "validated", window=[str(days[0].date()), str(days[-1].date())], cities=len(out),
               stations=log.result.value_counts().to_dict(), built_utc=pd.Timestamp.now("UTC").isoformat(), sha256=sha,
               inputs_in=os.path.relpath(where / "drivers", root).replace("\\", "/"))
    dr.save(root / "manifest.json", lambda t: Path(t).write_text(json.dumps(man, indent=1), encoding="utf-8", newline="\n"))
    print(f"{len(out)} cities, {len(log)} station records: {man['stations']} -> {root}", flush=True)
    return man


def tables(root: Path) -> dict:
    """What p1v2_run.py needs from the year's folder; the input tables must be those of the manifest."""
    root = Path(root)
    m, out = json.loads((root / "manifest.json").read_text(encoding="utf-8")), dict(year_panel=root)
    for k, n in (("year_daily", "f1_daily.parquet"), ("year_harmonised", "f1_daily_harmonised.parquet")):
        p = root / m["inputs_in"] / n
        if pio.sha256(p) != m["sha256"][f"drivers/{n}"]:
            raise SystemExit(f"{p} changed after the year was built")
        out[k] = pd.read_parquet(p)
    return out


# ── CAMS at the level of the frozen cycle (A4 iii and iv) ─────────────────────────────────────
def overlap_series(zips: list, C: pd.DataFrame) -> pd.DataFrame:
    """PM2.5 (ug/m3) of the 50R1 test run in the grid cell of each candidate centre: cand_id, t_ms, v50."""
    import netCDF4
    out = []
    for f in zips:
        with zipfile.ZipFile(f) as z:
            b = z.read(z.namelist()[0])
        with netCDF4.Dataset("x", memory=b) as d:
            v = d["pm2p5"]
            if v.dimensions != ("forecast_period", "forecast_reference_time", "latitude", "longitude") or v.units != "kg m**-3":
                raise ValueError(f"{f}: another layout or unit")
            la, lo = np.asarray(d["latitude"][:], float), np.asarray(d["longitude"][:], float)
            iy = np.abs(la[:, None] - C.lat.to_numpy()).argmin(0)
            ix = np.abs((lo[:, None] - C.lon.to_numpy() + 180) % 360 - 180).argmin(0)
            t = np.asarray(d["valid_time"][:], "int64").T.ravel() * 1000                         # (run, step) -> (step, run)
            x = np.ma.filled(v[:].astype(float), np.nan)[:, :, iy, ix].reshape(len(t), len(C)) * 1e9
        out.append(pd.DataFrame(dict(cand_id=np.tile(C.index, len(t)), t_ms=np.repeat(t, len(C)), v50=x.ravel())))
    return pd.concat(out, ignore_index=True)


def cycle_ratio(new: pd.DataFrame, old: pd.DataFrame, region: pd.Series, min_share: float = 0.75) -> pd.DataFrame:
    """Median over the cities of a subregion of (monthly mean 50R1 / monthly mean 49R1), same stamps. new, old: cand_id, t_ms, v50 or v49.
    A subregion with fewer than MIN_RATIO_CITIES cities takes the median of all cities."""
    x = new.merge(old, on=["cand_id", "t_ms"], validate="1:1").dropna()
    x["month"] = pd.to_datetime(x.t_ms, unit="ms").dt.month
    n = x.groupby("month").t_ms.nunique()
    m = x.groupby(["cand_id", "month"]).agg(a=("v50", "mean"), b=("v49", "mean"), n=("t_ms", "size")).reset_index()
    m = m[m.n >= min_share * m.month.map(n)].assign(r=lambda d: d.a / d.b, region=lambda d: d.cand_id.map(region))
    if set(m.month) != set(range(1, 13)):
        raise ValueError(f"the overlap lacks calendar months {sorted(set(range(1, 13)) - set(m.month))}")
    every, g = m.groupby("month").r.median(), m.groupby(["region", "month"]).r.agg(["median", "size"])
    out = g.reindex(pd.MultiIndex.from_product([sorted(region.unique()), range(1, 13)], names=["region", "month"])).reset_index()
    few = ~(out["size"] >= MIN_RATIO_CITIES)
    return out.assign(ratio=out["median"].where(~few, out.month.map(every)), cities=out["size"].fillna(0).astype(int), all_cities=few)[
        ["region", "month", "ratio", "cities", "all_cities"]]


def overlap_ratio() -> pd.DataFrame:
    """The table for the real files: test run against the operational run at the same grid cells, June 2025 to 11 May 2026."""
    import p1v2_frame as fm
    M = pd.concat([pd.read_csv(P1 / f"candidate_centres{s}.csv", keep_default_na=False) for s in ("", "_add13")]).set_index("cand_id")
    zips = sorted((P1 / "raw" / "cams_overlap").glob("*.zip"))
    if len(zips) != 12:
        raise SystemExit(f"cams_overlap: {len(zips)} of 12 months are here")
    col = dr.CAMS["cams_pm25"]
    old = []
    for tag in ("ucdb", "ucdb_add13"):
        for f in sorted((P1 / "drivers" / tag / "cams_nrt" / "raw").glob("*.csv")):
            if f.stem[:4] in ("2025", "2026") or f.stem[1:] in ("2025", "2026"):
                x = pd.read_csv(f, usecols=["cand_id", "t_ms", "kind", col])
                old.append(x[x.kind == "centroid"])
    old = pd.concat(old).drop_duplicates(["cand_id", "t_ms"]).assign(v49=lambda x: x[col] * 1e9, t_ms=lambda x: x.t_ms.astype("int64"))
    return cycle_ratio(overlap_series(zips, M), old[["cand_id", "t_ms", "v49"]], M.iso.map(fm.SUBREGION).fillna("other"))


def scale_by(ratio: pd.DataFrame, region: pd.Series):
    """Function for p1v2_drivers.cams_daily: 1 / ratio by the city's subregion and the day's calendar month."""
    r = ratio.set_index(["region", "month"]).ratio
    if (~(r > 0)).any():
        raise ValueError("a ratio is missing or not positive")

    def f(ix):
        k = pd.MultiIndex.from_arrays([ix.get_level_values("cand_id").map(region), ix.get_level_values("date").month])
        return pd.Series(1 / r.reindex(k).to_numpy(), ix)
    return f


def inputs(root: Path, days: pd.DatetimeIndex, workers: int = 3, ratio: pd.DataFrame | None = None) -> None:
    import p1v2_frame as fm
    out = root / "drivers"
    if (root / "manifest.json").exists():
        raise SystemExit("the year is already built on the inputs that are there")
    ratio = overlap_ratio() if ratio is None else ratio
    dr.save(out / "cams_cycle_ratio.csv", lambda t: ratio.to_csv(t, index=False))
    with input_window(root, days):
        C = dr.cities()
        for name, s in (("f1_daily.parquet", None), ("f1_daily_harmonised.parquet", scale_by(ratio, C.iso.map(fm.SUBREGION).fillna("other")))):
            F = dr.build(workers, freeze_at=pr.FROZEN_CYCLE, scale=s)
            dr.check(F)
            dr.save(out / name, lambda t, F=F: F.to_parquet(t, index=False))
            print(f"  {name}: {F.city.nunique()} cities x {F.date.nunique()} days", flush=True)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["fetch", "cache", "inputs", "stations"])
    ap.add_argument("item", nargs="?")
    ap.add_argument("--panel", type=Path, default=pio.PANEL)
    ap.add_argument("--validated", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    root, base = (VALIDATED, ROOT) if a.validated else (ROOT, None)
    days = pr.year_days(*sp.prospective_year(pio.frozen_on()))
    if a.cmd == "fetch":
        ok = ("aqs_meta", "eea_meta", "aqs", "eea") if a.validated else ("stations", "inputs", *STATION_ITEMS, *INPUT_ITEMS)
        if a.item not in ok:
            ap.error(f"item: one of {ok}")
        return fetch(a.item, root, days, registered_sites(a.panel), a.dry_run)
    if a.cmd == "cache":
        if a.item not in (REVALIDATED if a.validated else pl.SOURCES):
            ap.error(f"item: one of {REVALIDATED if a.validated else pl.SOURCES}")
        pio.assert_year_open(panel=a.panel)
        with feed(root, days, a.item):
            c = pl.build_cache(a.item)
        print(f"{a.item}: {int((c.hours > 0).sum()):,} sites with data")
    elif a.cmd == "inputs":
        if a.validated:
            ap.error("the validated round uses the inputs of the first one")
        inputs(root, days)
    else:
        build(a.panel, root, days, base)
    return 0


if __name__ == "__main__":
    sys.exit(main())
