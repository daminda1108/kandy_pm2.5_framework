"""v6h_geoscf_bridge_pull.py -- Kandy-cell GEOS-CF v1 and v2 hourly PM2.5 over their overlap (review M2, 2026-12-17).

Same geometry and reducer as the training pull (`src/stage1_satml/data/download_geos_cf_kandy.py`: KANDY_PINN_BBOX mean,
scale 27,750 m). Collections and bands verified on the Earth Engine catalogue 2026-12-17:
  v1  NASA/GEOS-CF/v1/rpl/tavg1hr   band PM25_RH35_GCC   (2018-01-01 -> 2026-01-02 11:00 UTC)
  v2  NASA/GEOS-CF/v2/ana/tavg1hr   band PM25_RH35       (2025-08-04 09:00 UTC -> ongoing; analysis stream)
(`v2/fcst` carries the same bands but one image per forecast initialisation; `v2/rpl` does not exist.)
Writes data/external/geos_cf_bridge/{v1,v2}_kandy_hourly.csv atomically (temp + os.replace). A small point series
(~12,000 values), pulled with getInfo in monthly chunks.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from config import GEE_PROJECT, KANDY_PINN_BBOX  # noqa: E402

OUT = REPO / "data" / "external" / "geos_cf_bridge"
SRC = {"v1": ("NASA/GEOS-CF/v1/rpl/tavg1hr", "PM25_RH35_GCC"), "v2": ("NASA/GEOS-CF/v2/ana/tavg1hr", "PM25_RH35")}
SPAN = {"v1": ("2025-07-01", "2026-01-03"), "v2": ("2025-08-01", "2026-12-17")}


def pull(ee, cid, band, a, b):
    geom = ee.Geometry.Rectangle([KANDY_PINN_BBOX["lon_min"], KANDY_PINN_BBOX["lat_min"],
                                  KANDY_PINN_BBOX["lon_max"], KANDY_PINN_BBOX["lat_max"]])
    col = ee.ImageCollection(cid).filterDate(a, b).select([band])
    fc = col.map(lambda img: ee.Feature(None, img.reduceRegion(ee.Reducer.mean(), geom, 27750, bestEffort=True))
                 .set("t", img.date().format("YYYY-MM-dd'T'HH:mm:ss")))
    rows = fc.reduceColumns(ee.Reducer.toList(2), ["t", band]).get("list").getInfo()
    return pd.DataFrame(rows, columns=["datetime_utc", "pm25"])


def main():
    import ee
    ee.Initialize(project=GEE_PROJECT)
    OUT.mkdir(parents=True, exist_ok=True)
    for v, (cid, band) in SRC.items():
        parts = []
        for m in pd.period_range(SPAN[v][0][:7], SPAN[v][1][:7], freq="M"):
            a = max(m.start_time, pd.Timestamp(SPAN[v][0])).strftime("%Y-%m-%d")
            b = min((m + 1).start_time, pd.Timestamp(SPAN[v][1])).strftime("%Y-%m-%d")   # first-of-next-month (gotcha #4)
            if a >= b:
                continue
            d = pull(ee, cid, band, a, b); parts.append(d); print(v, m, len(d), flush=True)
        D = pd.concat(parts).drop_duplicates("datetime_utc").sort_values("datetime_utc")
        p = OUT / f"{v}_kandy_hourly.csv"; t = p.with_suffix(".tmp")
        D.to_csv(t, index=False); os.replace(t, p)
        print(v, cid, band, len(D), D.datetime_utc.min(), D.datetime_utc.max())


if __name__ == "__main__":
    main()
