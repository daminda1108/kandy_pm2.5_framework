"""paper1_curve_predictors_reverse.py -- a SECOND worker for paper1_curve_predictors, walking the city list from the end.

Calls the frozen paper1_curve_predictors.one_city unchanged (same files, same atomic writes); only the order differs.
The main job walks forward, so the two meet in the middle. A city with any predictor file written in the last
--busy-min minutes is taken to be in the main job's hands and skipped. Stops before --until (local HH:MM).
Usage: python scripts/paper1_curve_predictors_reverse.py [--until 23:15] [--busy-min 20]
"""
from __future__ import annotations

import argparse
import sys
import time
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "scripts"))
import paper1_curve_predictors as pcp   # noqa: E402


def files(cid):
    g = pcp.PRED / "geo_grid"
    return [pcp.PRED / "drivers" / f"{cid}.csv", pcp.PRED / "aod" / f"{cid}.csv",
            *(g / f"{cid}_{s}.csv" for s in ("pts", "gee", "osm"))]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--until", default="23:15")
    ap.add_argument("--busy-min", type=float, default=20)
    a = ap.parse_args()
    import ee
    ee.Initialize(project="kandypinn")
    hh, mm = map(int, a.until.split(":"))
    stop = datetime.now().replace(hour=hh, minute=mm, second=0).timestamp()
    C = list(pcp.cities().itertuples())[::-1]
    n, failed = 0, set()
    while time.time() < stop:
        left = [r for r in C if not pcp.complete(r) and r.id not in failed]
        if not left:
            break
        # only cities whose road file paper1_osm_local has already built: otherwise one_city would use Overpass
        ready = [r for r in left if (pcp.PRED / "geo_grid" / f"{r.id}_osm.csv").exists()]
        r = next(iter(ready), None)
        if r is None:
            time.sleep(300)
            continue
        recent = [p for p in files(r.id) if p.exists() and time.time() - p.stat().st_mtime < a.busy_min * 60]
        # pts and osm are pre-built by paper1_osm_local, so only drivers/aod/gee mark the main job's activity
        if any(p.name.endswith((f"{r.id}.csv", "_gee.csv")) for p in recent):
            print(f"reverse: {r.id} looks busy (recent files), stopping here", flush=True)
            break
        t0 = time.time()
        try:
            pcp.one_city(r)
            n += 1
            print(f"reverse: {r.id} ok ({(time.time() - t0) / 60:.1f} min)", flush=True)
        except Exception as e:                                             # noqa: BLE001
            failed.add(r.id)
            print(f"reverse: {r.id} FAILED {type(e).__name__}: {str(e)[:120]}", flush=True)
    print(f"reverse: {n} cities done, failed {sorted(failed)}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
