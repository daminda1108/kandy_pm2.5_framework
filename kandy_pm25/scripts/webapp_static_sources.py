"""webapp_static_sources.py -- measured context layers for the explorer (redesign phase 1, honest-spatial rules,
docs/webapp_redesign_plan_2026-10-27.md §6a). These describe WHERE SOURCES ARE and HOW THE TERRAIN IS SHAPED; they
are not concentrations and do not touch the model or its payload.

Writes kandy_webapp/data/static/:
  sources.json  VIIRS night-time lights (NOAA/VIIRS/DNB/ANNUAL_V22, 2022 'average', native ~460 m) clipped to the
                field bbox, and OSM points (bus stations, markets, railway stations) from Overpass
  terrain.json  elevation contours every 100 m and the valley-floor outline (below 500 m), from the 100 m DEM
Usage: python scripts/webapp_static_sources.py
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

import numpy as np
import requests

REPO = Path(__file__).resolve().parents[1]
OUT = Path(r"D:/ProjectCD/kandy_webapp/data/static")
META = Path(r"D:/ProjectCD/kandy_webapp/data/meta.json")
UA = {"User-Agent": "kandy-pm25-research/1.0 (academic; University of Peradeniya)"}
FLOOR_M = 500


def write(name, obj):
    p = OUT / name
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, separators=(",", ":")), encoding="utf-8")
    os.replace(tmp, p)
    print(f"  {name}: {p.stat().st_size / 1e3:.0f} kB")


def bbox():
    return json.loads(META.read_text(encoding="utf-8"))["grid"]["bbox"]       # lon0, lat0, lon1, lat1


def night_lights(b):
    import ee
    ee.Initialize(project="kandypinn")
    img = ee.ImageCollection("NOAA/VIIRS/DNB/ANNUAL_V22").filterDate("2022-01-01", "2023-01-01").first().select("average")
    reg = ee.Geometry.Rectangle(b)
    arr = img.sampleRectangle(region=reg, defaultValue=0).get("average").getInfo()
    a = np.array(arr, float)[::-1]                                              # rows south -> north
    return dict(product="NOAA/VIIRS/DNB/ANNUAL_V22 'average' 2022", units="nW/cm2/sr", nlat=a.shape[0],
                nlon=a.shape[1], v=[round(float(x), 2) for x in a.ravel()])


def osm_points(b):
    q = (f'[out:json][timeout:60];('
         f'nwr["amenity"="bus_station"]({b[1]},{b[0]},{b[3]},{b[2]});'
         f'nwr["amenity"="marketplace"]({b[1]},{b[0]},{b[3]},{b[2]});'
         f'nwr["railway"="station"]({b[1]},{b[0]},{b[3]},{b[2]});'
         f');out center tags;')
    for attempt in range(4):
        try:
            r = requests.post("https://overpass-api.de/api/interpreter", data={"data": q}, headers=UA, timeout=120)
            r.raise_for_status()
            break
        except Exception as e:                                                  # noqa: BLE001
            print(f"  overpass retry {attempt + 1}: {e}")
            time.sleep(30)
    else:
        raise SystemExit("overpass failed")
    pts = []
    for el in r.json()["elements"]:
        c = el.get("center", el)
        t = el.get("tags", {})
        kind = "bus" if t.get("amenity") == "bus_station" else "market" if t.get("amenity") == "marketplace" else "rail"
        pts.append(dict(k=kind, n=t.get("name:en") or t.get("name") or "", c=[round(c["lon"], 5), round(c["lat"], 5)]))
    return pts


def terrain():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    z = np.load(REPO / "data" / "processed" / "pinn_inputs" / "kandy_elev_grid_100m.npz")
    E, LA, LO = z["elev"], z["lat_grid"], z["lon_grid"]
    if LA[0, 0] > LA[-1, 0]:
        E, LA, LO = E[::-1], LA[::-1], LO[::-1]
    levels = list(range(500, int(np.nanmax(E)) + 1, 100))
    cs = plt.contour(LO, LA, E, levels=levels)
    lines = []
    for lev, segs in zip(cs.levels, cs.allsegs):
        for s in segs:
            if len(s) >= 4:
                lines.append(dict(z=int(lev), c=[[round(float(x), 5), round(float(y), 5)] for x, y in s[::2]]))
    fl = plt.contourf(LO, LA, E, levels=[float(np.nanmin(E)) - 1, FLOOR_M])
    floor = [[[round(float(x), 5), round(float(y), 5)] for x, y in s[::2]] for s in fl.allsegs[0] if len(s) >= 4]
    plt.close("all")
    return dict(source="100 m DEM (SRTM-derived, kandy_elev_grid_100m)", step_m=100, floor_m=FLOOR_M,
                contours=lines, floor=floor)


def terrain3d():
    """the 100 m elevation grid for the 3-D stage (rows south -> north), integer metres"""
    z = np.load(REPO / "data" / "processed" / "pinn_inputs" / "kandy_elev_grid_100m.npz")
    E, LA, LO = z["elev"], z["lat_grid"], z["lon_grid"]
    if LA[0, 0] > LA[-1, 0]:
        E, LA, LO = E[::-1], LA[::-1], LO[::-1]
    E = np.nan_to_num(E, nan=float(np.nanmin(E)))
    return dict(source="100 m DEM (SRTM-derived, kandy_elev_grid_100m)", n=int(E.shape[0]),
                lat0=float(LA.min()), lat1=float(LA.max()), lon0=float(LO.min()), lon1=float(LO.max()),
                zmin=float(E.min()), zmax=float(E.max()), elev=[int(round(v)) for v in E.ravel()])


def main():
    import sys
    b = bbox()
    OUT.mkdir(parents=True, exist_ok=True)
    write("terrain3d.json", terrain3d())
    if "--only-terrain3d" in sys.argv:
        return
    write("terrain.json", terrain())
    src = dict(bbox=b, built=time.strftime("%Y-%m-%d"))
    src["ntl"] = night_lights(b)
    src["poi"] = osm_points(b)
    print(f"  night lights {src['ntl']['nlat']}x{src['ntl']['nlon']}, max {max(src['ntl']['v']):.1f}; "
          f"POI {len(src['poi'])}")
    write("sources.json", src)


if __name__ == "__main__":
    main()
