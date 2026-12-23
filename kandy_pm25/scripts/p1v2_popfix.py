"""p1v2_popfix.py -- city list and polygons of the 'popfix' set of p1v2_fetch2.py.

GHS-POP stores no-data (water) as -200 inside the band. The population weights of the Earth Engine exports submitted
before 2026-12-24 included it, so averages of cities with water inside their polygon are wrong. This lists every city of
the other sets with at least one no-data cell inside its polygon, from the stored 100 m clips, and writes
  data/processed/p1v2/candidate_centres_popfix.csv      the city's row + n_nodata, pop, weight_error
  data/processed/p1v2/static/uc_polygons_popfix.geojson
weight_error = 200 N / (P - 200 N): the share of the weight that sat on water (P people, N no-data cells); negative =
the total weight itself was negative. No PM2.5 value is read. The files are frozen once written (--force to rebuild).
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import shapely
from pyproj import Transformer
from shapely.geometry import shape

P1 = Path(__file__).resolve().parents[1] / "data" / "processed" / "p1v2"
NODATA = 200.0


def main() -> int:
    out, gj = P1 / "candidate_centres_popfix.csv", P1 / "static" / "uc_polygons_popfix.geojson"
    if out.exists() and "--force" not in sys.argv:
        print(f"{out.name} exists ({len(pd.read_csv(out))} cities); --force to rebuild")
        return 0
    to_moll = Transformer.from_crs(4326, "ESRI:54009", always_xy=True).transform
    rows, feats, n = [], [], 0
    for sfx in ("", "_add13"):
        C = pd.read_csv(P1 / f"candidate_centres{sfx}.csv", dtype={"cand_id": str}).set_index("cand_id")
        for ft in json.loads((P1 / "static" / f"uc_polygons{sfx}.geojson").read_text(encoding="utf-8"))["features"]:
            c = str(ft["properties"]["cand_id"])
            z = np.load(P1 / "static" / "ghs_pop_2025" / f"ucdb{sfx}" / f"{c}.npz", allow_pickle=True)
            n += 1
            v, t = z["value"], z["transform"]
            na = np.isnan(v)
            if not na.any():
                continue
            g = shapely.transform(shape(ft["geometry"]), to_moll, interleaved=False)
            m = shapely.contains_xy(g, t[0] * (z["col"] + 0.5) + t[2], t[4] * (z["row"] + 0.5) + t[5])
            k = int((na & m).sum())
            if k == 0:
                continue
            p = float(np.nansum(v[m]))
            rows.append(dict(cand_id=c, **C.loc[c].to_dict(), n_nodata=k, pop=round(p),
                             weight_error=round(NODATA * k / (p - NODATA * k), 5)))
            feats.append(ft)
    D = pd.DataFrame(rows)
    for path, text in ((gj, json.dumps(dict(type="FeatureCollection", features=feats))), (out, D.to_csv(index=False))):
        tmp = path.with_name(path.name + ".part")
        tmp.write_text(text, encoding="utf-8", newline="")
        os.replace(tmp, path)
    e = D.weight_error.abs()
    print(f"{n} cities checked, {len(D)} with no-data inside the polygon; weight error > 1 %: "
          f"{int(((e > 0.01) | (D.weight_error < 0)).sum())}, > 5 %: {int(((e > 0.05) | (D.weight_error < 0)).sum())}, "
          f"negative total weight: {int((D.weight_error < 0).sum())}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
