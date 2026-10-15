"""WP1 helper: survey which modular products carry per-city IDs (read-only).

Prints, per product path, how many files and distinct city IDs it holds. Reads only ID columns.
"""
from pathlib import Path
import collections
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1] / "data" / "processed" / "modular"
IDC = ("city", "cid", "cluster", "city_id")

agg = collections.defaultdict(lambda: [0, set()])
for f in list(ROOT.rglob("*.csv")) + list(ROOT.rglob("*.parquet")):
    rel = f.relative_to(ROOT).as_posix()
    if rel.startswith("_backup") or rel.startswith("verify_2026"):
        continue
    try:
        if f.suffix == ".csv":
            if f.stat().st_size > 300e6:
                continue
            cols = [c for c in pd.read_csv(f, nrows=0).columns if c.lower() in IDC]
            if not cols:
                continue
            ids = pd.read_csv(f, usecols=cols[:1], dtype=str).iloc[:, 0]
        else:
            cols = [c for c in pq.read_schema(f).names if c.lower() in IDC]
            if not cols:
                continue
            ids = pd.read_parquet(f, columns=cols[:1]).iloc[:, 0].astype(str)
    except Exception:
        continue
    parts = rel.split("/")
    if len(parts) == 1 or (parts[0] == "ladder_v2" and len(parts) == 2):
        key = rel
    elif len(parts) == 2:
        key = parts[0] + "/*"
    else:
        key = "/".join(parts[:2]) + "/*"
    agg[key][0] += 1
    agg[key][1] |= set(ids.dropna())

for k in sorted(agg):
    print(f"{k:80s} files={agg[k][0]:4d} ids={len(agg[k][1])}")
