"""v6gl03_level_check.py -- does the newer satellite level (ACAG V6.GL.03, 1998-2024) see the rise the CEA Kandy
station shows after 2023? (2026-10-31; rules written and committed BEFORE any V6.GL.03 value is read.)

Why: the 2024-26 extension reads ~40 % low against the CEA station (F.132); two thirds of its daily error is level.
The station's own level jumped (2019-21: 14-16.5 ug/m3; 2024: 28.8 on Oct-Dec days). Unresolved: a real rise, or a
change at the station (instrument, siting, method)? V6.GL.03 (Shen et al., satpmdata open bucket) adds 2024 and was
recalibrated against ground monitors for the whole series. A satellite level that rises with the station supports a
real rise; one that does not points to the station.

Data
  V6.GL.03 0.01 deg, Asia tile, s3://satpmdata/V6GL03/CNNPM25/{Annual,Monthly}/AS/ (unsigned, us-west-2). Only the
  Kandy window is read, by HTTP range reads of the chunks that cover it (--pull); written to
  data/processed/v6gl03/kandy_v6gl03_{annual,monthly}.csv: per year/month, the basin mean over KANDY_PINN_BBOX and
  the 3 x 3-cell (~3 km) mean at the CEA station (7.2906 N, 80.6337 E).
  V6.GL.02.04 annual (held vintage, data/raw/van_donkelaar) for the same quantities, 2019-2023.
  CEA AAQMS hourly (data/external/cea/kandy_aqms_hourly.csv, t_local): daily means of days with >= 18 hours; monthly
  means of months with >= 10 such days.
Quantity: q(m) = log(CEA monthly mean / V6.GL.03 monthly mean at the station), month m.

Rules (fixed before the run)
  R1 (is the 2024 station level seen by the satellite?) Compare q in the 2024 months that have CEA data with q in the
     SAME calendar months of 2019-2023 (paired by calendar month; 95 % interval by bootstrap over months, 4,000 draws,
     seed 20261031).
     V1 interval includes 0 -> the satellite rises with the station: treat the 2024 rise as real; 2024 can join the
        anchored years at the V6.GL.03 level (after beta is refitted on V6.GL.03, a separate step).
     V2 interval above 0 -> the station rose and the satellite did not: the post-2023 station level is not explained
        by the regional/satellite level; keep 2024 as extension, and ask CEA about a change at the station.
     V3 interval below 0 -> the satellite rose more than the station: report, no adoption.
  R2 (described, not a decision) Same comparison for 2022-10 -> 2023-12 vs the same calendar months of 2019-2021
     (does the jump start in 2022, when the second upload set begins?).
  R3 (described) V6.GL.03 vs V6.GL.02.04 annual basin means 2019-2023 (the recalibration's effect on the level, i.e.
     how far beta would move) and the annual year-to-year correlation of each with the station.
  No model change in this script. Adopting V6.GL.03 means refitting beta and rebuilding the chain (gotcha #53), a
  separate decision for the user.
AMENDMENT 1 (2026-10-31, before any value was read; method only, rules unchanged): s3fs is broken in this
  environment, so files are read over HTTPS (bucket region us-east-1) by range requests. Each 0.01 deg file stores the
  Kandy window inside one gzip chunk (1,750 x 2,000 cells, ~6 MB), so the 72 monthly 0.01 deg files would cost ~0.5 GB.
  MONTHLY values therefore come from the 0.1 deg files (CNNPM25c0p10, ~1 MB each, read whole): station = the 0.1 deg
  cell containing the station (no 3 x 3), basin = the 0.1 deg cells whose centres fall within the PINN box widened by
  0.05 deg. R1/R2 compare a ratio over time at one fixed cell, so a consistent 11 km cell is sufficient. ANNUAL values
  stay at 0.01 deg (6 files, range reads).
Out: data/processed/v6gl03/v6gl03_level_check.json
Usage: python scripts/v6gl03_level_check.py --pull   then   python scripts/v6gl03_level_check.py --score
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from config import KANDY_PINN_BBOX as BB  # noqa: E402

OUT = REPO / "data" / "processed" / "v6gl03"
CEA = REPO / "data" / "external" / "cea" / "kandy_aqms_hourly.csv"
VAND = REPO / "data" / "raw" / "van_donkelaar"
STATION = (7.2906, 80.6337)
YEARS = range(2019, 2025)
NB, SEED = 4000, 20261031


def _window(ds, key, coarse=False):
    """Basin mean over the PINN box and the station value, reading only the Kandy window.
    Fine (0.01 deg): box cells and the 3 x 3 mean at the station. Coarse (0.1 deg): cells whose centres fall within
    the box widened by 0.05 deg, and the single cell containing the station (amendment 1)."""
    lat, lon = ds["lat"][:], ds["lon"][:]
    pad = 0.06 if coarse else 0.02
    li = np.where((lat >= BB["lat_min"] - pad) & (lat <= BB["lat_max"] + pad))[0]
    lj = np.where((lon >= BB["lon_min"] - pad) & (lon <= BB["lon_max"] + pad))[0]
    sub = np.asarray(ds[key][li.min():li.max() + 1, lj.min():lj.max() + 1], float)
    sla, slo = lat[li.min():li.max() + 1], lon[lj.min():lj.max() + 1]
    w = 0.05 if coarse else 0.0
    box = sub[np.ix_((sla >= BB["lat_min"] - w) & (sla <= BB["lat_max"] + w),
                     (slo >= BB["lon_min"] - w) & (slo <= BB["lon_max"] + w))]
    i, j = int(np.abs(sla - STATION[0]).argmin()), int(np.abs(slo - STATION[1]).argmin())
    stn = sub[i, j] if coarse else np.nanmean(sub[i - 1:i + 2, j - 1:j + 2])
    return float(np.nanmean(box)), float(stn)


BASE = "https://satpmdata.s3.us-east-1.amazonaws.com/V6GL03"


def pull() -> None:
    import fsspec
    import h5py
    fs = fsspec.filesystem("http")
    OUT.mkdir(parents=True, exist_ok=True)
    for kind in ("Annual", "Monthly"):
        rows = []
        coarse = kind == "Monthly"                       # amendment 1
        for y in YEARS:
            months = [None] if kind == "Annual" else range(1, 13)
            for m in months:
                tag = f"{y}01-{y}12" if m is None else f"{y}{m:02d}-{y}{m:02d}"
                url = (f"{BASE}/CNNPM25c0p10/{kind}/AS/V6GL03.CNNPM25.0p10.AS.{tag}.nc" if coarse
                       else f"{BASE}/CNNPM25/{kind}/AS/V6GL03.CNNPM25.AS.{tag}.nc")
                with fs.open(url, "rb", block_size=2 ** 20) as fh, h5py.File(fh, "r") as ds:
                    basin, stn = _window(ds, "PM25", coarse)
                rows.append({"year": y, "month": m, "basin": basin, "station": stn})
                print(kind, tag, round(basin, 2), round(stn, 2), flush=True)
        df = pd.DataFrame(rows)
        p = OUT / f"kandy_v6gl03_{kind.lower()}.csv"; tmp = p.with_suffix(".tmp")
        df.to_csv(tmp, index=False); os.replace(tmp, p)


def cea_monthly() -> pd.Series:
    c = pd.read_csv(CEA, usecols=["pm2_5", "t_local"]).dropna()
    c["t"] = pd.to_datetime(c.t_local)
    d = c.groupby(c.t.dt.floor("D")).pm2_5.agg(["mean", "size"])
    d = d[d["size"] >= 18]["mean"]
    g = d.groupby([d.index.year, d.index.month]).agg(["mean", "size"])
    g = g[g["size"] >= 10]["mean"]
    g.index.names = ["year", "month"]
    return g


def paired(q: pd.Series, late, early, rng) -> dict:
    """Mean over calendar months of (q in late months) - (mean q of the same calendar month in early years)."""
    L = q[q.index.get_level_values(0).isin(late)]
    E = q[q.index.get_level_values(0).isin(early)].groupby(level=1).mean()
    diffs = np.array([v - E[m] for (y, m), v in L.items() if m in E.index])
    if not len(diffs):
        return {"months": 0}
    bs = [rng.choice(diffs, len(diffs)).mean() for _ in range(NB)]
    ci = np.percentile(bs, [2.5, 97.5])
    return {"months": int(len(diffs)), "late_months": [f"{y}-{m:02d}" for (y, m) in L.index if m in E.index],
            "mean_log_diff": round(float(diffs.mean()), 4), "ratio": round(float(np.exp(diffs.mean())), 3),
            "ci95_log": [round(float(x), 4) for x in ci], "ci95_ratio": [round(float(np.exp(x)), 3) for x in ci]}


def score() -> int:
    rng = np.random.default_rng(SEED)
    mon = pd.read_csv(OUT / "kandy_v6gl03_monthly.csv").set_index(["year", "month"])
    ann = pd.read_csv(OUT / "kandy_v6gl03_annual.csv").set_index("year")
    cm = cea_monthly()
    j = pd.concat([cm.rename("cea"), mon.station.rename("sat")], axis=1, join="inner").dropna()
    q = np.log(j.cea / j.sat)
    res = {"rules": "R1-R3 in the docstring", "matched_months": int(len(j)),
           "months_by_year": {int(y): int((j.index.get_level_values(0) == y).sum()) for y in sorted(set(j.index.get_level_values(0)))}}
    r1 = paired(q, [2024], range(2019, 2024), rng)
    v = "V1 satellite rises with the station" if r1.get("months") and r1["ci95_log"][0] <= 0 <= r1["ci95_log"][1] else \
        "V2 station rose, satellite did not" if r1.get("months") and r1["ci95_log"][0] > 0 else \
        "V3 satellite rose more" if r1.get("months") else "no 2024 months"
    res["R1_2024_vs_same_months_2019_2023"] = {**r1, "verdict": v}
    res["R2_2022_23_vs_2019_21"] = paired(q, [2022, 2023], [2019, 2020, 2021], rng)
    # R3: annual levels by version, and the annual station mean on matched months
    import xarray as xr
    old = {}
    for y in range(2019, 2024):
        with xr.open_dataset(VAND / f"V6GL02.04.CNNPM25.AS.{y}01-{y}12.nc") as ds:
            da = ds["PM25"]
            sub = da.sel(lat=slice(BB["lat_min"], BB["lat_max"]), lon=slice(BB["lon_min"], BB["lon_max"]))
            old[y] = float(sub.mean())
    res["R3_annual_basin"] = {int(y): {"v6gl03": round(float(ann.basin[y]), 2), "v6gl0204": round(old.get(y, np.nan), 2),
                                       "v6gl03_station": round(float(ann.station[y]), 2)} for y in ann.index}
    st_year = j.groupby(level=0).cea.mean()
    res["R3_station_matched_month_mean"] = {int(y): round(float(v), 1) for y, v in st_year.items()}
    sat_year = j.groupby(level=0).sat.mean()
    res["R3_sat_matched_month_mean"] = {int(y): round(float(v), 1) for y, v in sat_year.items()}
    res["monthly_r_cea_vs_v6gl03"] = round(float(j.cea.corr(j.sat)), 3)
    p = OUT / "v6gl03_level_check.json"; tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(res, indent=1), encoding="utf-8"); os.replace(tmp, p)
    print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    if "--pull" in sys.argv:
        pull()
    if "--score" in sys.argv:
        raise SystemExit(score())
