"""pull_firms_sectors.py -- daily active-fire counts in three fixed upwind sectors, for plan item 2a (fire episode term
for the background; docs/improvement_plan_2026-10-31.md). Earth Engine `FIRMS` (MODIS-based active fire, 1 km, daily);
a pixel counts when its `confidence` >= 50. Sectors are fixed in fire_episode_test.py (imported from there so the two
cannot disagree). Output: data/external/firms/firms_sector_daily.csv (day, sector, n_fire). Days with no FIRMS image are
written as missing, not zero.
Run (after the Earth Engine monthly reset): .venv/Scripts/python.exe scripts/pull_firms_sectors.py [--start 2019-01-01]
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
from fire_episode_test import SECTORS  # noqa: E402

OUT = REPO / "data" / "external" / "firms" / "firms_sector_daily.csv"


def month_counts(ee, start: str, end: str) -> list[dict]:
    regions = {k: ee.Geometry.Rectangle([lo0, la0, lo1, la1]) for k, (la0, la1, lo0, lo1) in SECTORS.items()}
    col = ee.ImageCollection("FIRMS").filterDate(start, end).select("confidence")

    def per_image(img):
        m = img.gte(50).selfMask()
        props = {"day": img.date().format("YYYY-MM-dd")}
        for k, g in regions.items():
            props[k] = m.reduceRegion(ee.Reducer.count(), g, 1000, maxPixels=1e9, tileScale=4).get("confidence")
        return ee.Feature(None, props)

    feats = col.map(per_image).getInfo()["features"]
    return [f["properties"] for f in feats]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2019-01-01")
    ap.add_argument("--end", default="2026-01-01")
    a = ap.parse_args()
    import ee
    ee.Initialize(project="kandypinn")
    rows = []
    edges = [*pd.date_range(a.start, a.end, freq="MS").strftime("%Y-%m-%d")]
    if edges[0] != a.start:
        edges.insert(0, a.start)                                    # gotcha #98
    if edges[-1] != a.end:
        edges.append(a.end)
    for s, e in zip(edges[:-1], edges[1:]):
        r = month_counts(ee, s, e)
        rows += r
        print(f"  {s}: {len(r)} images", flush=True)
    d = pd.DataFrame(rows)
    d = d.groupby("day", as_index=False).sum(min_count=1)           # several granules per day
    long = d.melt(id_vars="day", var_name="sector", value_name="n_fire")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    tmp = OUT.with_suffix(".tmp.csv"); long.to_csv(tmp, index=False); os.replace(tmp, OUT)
    print(f"wrote {OUT} ({long.day.nunique()} days)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
