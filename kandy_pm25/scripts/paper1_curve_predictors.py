"""paper1_curve_predictors.py -- PREDICTORS for the station-count-curve confirmation panel. No PM2.5 is read.

Cities = the union of the frozen panels paper1_curve/fresh_panel_ref.csv and fresh_panel_mixed.csv
(registration draft section 2). For each city, by the SAME functions as the lodged confirmation
(confirmation_predictors.py, build_static_geo_grid.py), over the same window 2024-09-01 -> 2026-08-31:
  drivers   daily ERA5-Land t2m/u10/v10/wind + ERA5 BLH 00/06/12/18 UTC  (pull_openaq_drivers.pull_city)
  aod       daily best-quality MAIAC AOD, 5 km buffer                       (build_bud0_maiac.pull_city_year)
  geo grid  40 random points in the GHSL urban centre -> 60 LUR predictors (build_static_geo_grid.points_for,
            build_lur_predictors.gee_city, spatial_curve_predictors.osm_city_tiled), merged to static_geo_grid.csv
One city = one unit of work: night_guard.check() before each, every file written atomically, so the job can be
run by night_window.sh and resumed night after night. Exit 0 only when every city has every stream.

Out: data/processed/modular/paper1_curve/predictors/{drivers,aod,geo_grid}/..., predictors/static_geo_grid.csv
Usage: bash scripts/night_window.sh <log> paper1_curve_predictors .venv/Scripts/python.exe scripts/paper1_curve_predictors.py
       python scripts/paper1_curve_predictors.py --cities id1,id2     (a test on named cities)
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "scripts"))
MOD = REPO / "data" / "processed" / "modular"
PC = MOD / "paper1_curve"
PRED = PC / "predictors"              # every predictor file lives here, so one freeze covers them
W0, W1 = "2024-09-01", "2026-09-01"          # end exclusive, as confirmation_predictors.py


def _write(df, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".csv.tmp"); df.to_csv(tmp, index=False); os.replace(tmp, path)


def cities():
    a = pd.read_csv(PC / "fresh_panel_ref.csv", dtype={"id": str})
    b = pd.read_csv(PC / "fresh_panel_mixed.csv", dtype={"id": str})
    return pd.concat([a, b]).drop_duplicates("id")[["id", "src", "lat", "lon"]].reset_index(drop=True)


def _bounded_months(start, end):
    """Month edges [start, *month starts inside, end] (gotcha #98: never drop the head or tail)."""
    s, e = pd.Timestamp(start), pd.Timestamp(end)
    inner = [d for d in pd.date_range(s, e, freq="MS") if s < d < e]
    return [s, *inner, e]


def pull_city_monthly(lat, lon, years):
    """pull_openaq_drivers.pull_city with MONTHLY instead of quarterly chunks, for coastal cities whose ERA5
    fallback (four variables) exceeds Earth Engine's per-request memory in a quarter. Same collections, bands,
    hours, scales and aggregation; chunking does not change any value (checked against pull_city on a city
    where both run). Since 2026-10-15 the quarterly ERA5 hourly request exceeds the memory cap for inland cities
    too, so this is used for every city. Checked 2026-10-15: re-pulled 2025-01 -> 2025-03 for confirmation cities
    oaq_AM_14 and city091 matches their stored (quarterly, 2026-09) driver files to max |diff| 1.1e-13."""
    import ee
    import numpy as np
    import pull_openaq_drivers as P
    pt = ee.Geometry.Point([float(lon), float(lat)])
    vars4 = ["temperature_2m", "u_component_of_wind_10m", "v_component_of_wind_10m"]
    land = (ee.ImageCollection(P.LAND_DAILY).filterDate(*years)
            .select(vars4 + ["total_precipitation_sum"]))
    d = P._frame(land.getRegion(pt, scale=11132).getInfo())
    for c_ in vars4 + ["total_precipitation_sum"]:
        d[c_] = pd.to_numeric(d[c_], errors="coerce")
    edges = _bounded_months(*years)
    hours = ee.Filter.Or(*[ee.Filter.calendarRange(h, h, "hour") for h in P.SYNOPTIC])
    if d["temperature_2m"].notna().sum() < 30:
        era = (ee.ImageCollection(P.ERA5_HOURLY).filterDate(*years).filter(hours)
               .select(vars4 + ["total_precipitation"]))
        parts = [P._frame(era.filterDate(str(s.date()), str(e.date())).getRegion(pt, scale=27830).getInfo())
                 for s, e in zip(edges[:-1], edges[1:])]
        d = pd.concat(parts, ignore_index=True).rename(columns={"total_precipitation": "total_precipitation_sum"})
        for c_ in vars4 + ["total_precipitation_sum"]:
            d[c_] = pd.to_numeric(d[c_], errors="coerce")
    d = d.groupby("date").agg({"temperature_2m": "mean", "u_component_of_wind_10m": "mean",
                               "v_component_of_wind_10m": "mean", "total_precipitation_sum": "sum"}).reset_index()
    parts = []
    for s, e in zip(edges[:-1], edges[1:]):
        c = (ee.ImageCollection(P.ERA5_HOURLY).filterDate(str(s.date()), str(e.date())).filter(hours)
             .select("boundary_layer_height"))
        parts.append(P._frame(c.getRegion(pt, scale=27830).getInfo()))
    b = pd.concat(parts, ignore_index=True).groupby("date").boundary_layer_height.mean().reset_index()
    m = d.merge(b, on="date", how="left")
    m["wind"] = np.hypot(m.u_component_of_wind_10m.astype(float), m.v_component_of_wind_10m.astype(float))
    return m


def one_city(r, n_pts=40):
    from build_bud0_maiac import pull_city_year
    import build_static_geo_grid as bsg
    import build_lur_predictors as blp
    import spatial_curve_predictors as scp
    fd, fa = PRED / "drivers" / f"{r.id}.csv", PRED / "aod" / f"{r.id}.csv"
    GD = PRED / "geo_grid"
    fp, fg, fo = (GD / f"{r.id}_{s}.csv" for s in ("pts", "gee", "osm"))
    if not fd.exists():
        m = pull_city_monthly(r.lat, r.lon, (W0, W1))
        m.insert(0, "city", r.id); _write(m, fd)
    if not fa.exists():
        parts = []
        for yr in (2024, 2025, 2026):
            d0 = max(W0, f"{yr}-01-01"); d1 = min(W1, f"{yr + 1}-01-01")
            got = pull_city_year(r.lat, r.lon, yr, d0, d1)
            if got is None:
                raise RuntimeError(f"MAIAC {yr} failed after retries")
            parts.append(got)
        d = pd.concat(parts, ignore_index=True); d.insert(0, "city", r.id); _write(d, fa)
    if not fp.exists():
        _write(bsg.points_for(r.id, r.lat, r.lon, n_pts), fp)
    if not fg.exists():
        _write(blp.gee_city(pd.read_csv(fp)), fg)
    if not fo.exists():
        _write(scp.osm_city_tiled(pd.read_csv(fp)), fo)


def merge(C):
    geo_cols = [c for c in pd.read_csv(MOD / "bud0_static_geo.csv").columns if c not in ("city", "geo_n_stations")]
    rows = []
    for r in C.itertuples():
        fp, fg, fo = (PRED / "geo_grid" / f"{r.id}_{s}.csv" for s in ("pts", "gee", "osm"))
        if not (fp.exists() and fg.exists() and fo.exists()):
            continue
        g, o, pts = pd.read_csv(fg), pd.read_csv(fo), pd.read_csv(fp)
        m = pd.concat([g, o.drop(columns=[c for c in o.columns if c in g.columns])], axis=1)
        rows.append({"city": r.id, **m[geo_cols].mean().to_dict(), "grid_points": len(m),
                     "grid_level": int(pts.level.iloc[0]), "grid_area_km2": float(pts.area_km2.iloc[0])})
    _write(pd.DataFrame(rows), PRED / "static_geo_grid.csv")
    return len(rows)


def complete(r):
    return all(p.exists() for p in (PRED / "drivers" / f"{r.id}.csv", PRED / "aod" / f"{r.id}.csv",
                                     *(PRED / "geo_grid" / f"{r.id}_{s}.csv" for s in ("pts", "gee", "osm"))))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cities", default="")
    a = ap.parse_args()
    import ee
    ee.Initialize(project="kandypinn")
    import night_guard
    C = cities()
    if a.cities:
        C = C[C.id.isin(a.cities.split(","))]
    todo = [r for r in C.itertuples() if not complete(r)]
    print(f"{len(C)} cities, {len(todo)} to do", flush=True)
    fails = []
    for i, r in enumerate(todo, 1):
        night_guard.check(margin_s=900)          # a city can take ~10 min (OSM tiles)
        t0 = time.time()
        try:
            one_city(r)
            print(f"  [{i}/{len(todo)}] {r.id:<10} ok ({(time.time() - t0) / 60:.1f} min)", flush=True)
        except Exception as e:                                             # noqa: BLE001
            fails.append((r.id, f"{type(e).__name__}: {str(e)[:120]}"))
            print(f"  [{i}/{len(todo)}] {r.id:<10} FAILED {fails[-1][1]}", flush=True)
    n = merge(cities())
    print(f"merged static geography for {n} cities; failures {len(fails)}: {fails}", flush=True)
    return 0 if (not fails and all(complete(r) for r in cities().itertuples())) else 1


if __name__ == "__main__":
    raise SystemExit(main())
