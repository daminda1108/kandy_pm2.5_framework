"""p1v2_acag.py -- the input of the sensitivity arm F1-ACAG (frozen plan 5.1; Amendment 10 M4): the satellite PM2.5 of Washington
University, V6.GL.02.04, mean of 2019 to 2023, one value per city. The product is calibrated to monitors, so no F* arm may use it.

  fetch   five global annual files, 2.2 GB, only through night_window.sh; resumed by byte range, checked against the size and the
          checksum the archive listed on 2026-12-30
  build   per year the mean over the people of the urban centre (100 m cells of GHS-POP 2025, nearest 0.01 degree cell), then the
          mean of the five years -> drivers/f1_acag.csv. A city needs satellite values for 90 % of its people in every year.
          Prints counts only, no PM2.5 value.
"""
from __future__ import annotations

import hashlib
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

P1 = Path(__file__).resolve().parents[1] / "data" / "processed" / "p1v2"
RAW, OUT = P1 / "raw" / "acag_v6gl0204", P1 / "drivers" / "f1_acag.csv"
URL = "https://satpmdata.s3.us-east-1.amazonaws.com/archive/V6GL0204/CNNPM25/Annual/GL/"
FILES = {2019: (448816333, "48d9307a55453b9a7dd67167fc5cdd16-54"), 2020: (444108063, "cbbb2e5b3f0d752546895b988053b313-53"),
         2021: (443729820, "b2009e3ac757f2be7b915aca101edb14-53"), 2022: (447759699, "97286f1b92756a0df303cf9a4c2fe192-54"),
         2023: (441591337, "05b2d2ee6d78ee38aad0e94fb94bf1af-53")}
COL, PART, MIN_PEOPLE = "acag_pm25_2019_2023", 8 << 20, 0.90


def name(y: int) -> str:
    return f"V6GL02.04.CNNPM25.GL.{y}01-{y}12.nc"


def etag(p: Path) -> str:
    """The archive's checksum of a file uploaded in parts of 8 MB: MD5 of the parts' MD5s."""
    m = []
    with open(p, "rb") as f:
        while b := f.read(PART):
            m.append(hashlib.md5(b).digest())
    return f"{hashlib.md5(b''.join(m)).hexdigest()}-{len(m)}"


def fetch_one(y: int, get, folder: Path | None = None, files: dict | None = None) -> None:
    """get(name, first, last) -> bytes. The file appears under its name only when size and checksum are right."""
    folder, (size, tag) = folder or RAW, (files or FILES)[y]
    p = folder / name(y)
    t = p.with_suffix(".part")
    if p.exists():
        return
    while (have := t.stat().st_size if t.exists() else 0) < size:
        end = min(have + PART, size) - 1
        b = get(name(y), have, end)
        if len(b) != end - have + 1:
            raise OSError("short read")
        with open(t, "ab") as f:
            f.write(b)
    if t.stat().st_size != size or etag(t) != tag:
        t.unlink()
        raise ValueError(f"{y}: size or checksum differs, file dropped")
    os.replace(t, p)


def _http(n: str, first: int, last: int) -> bytes:
    from night_guard import check
    check(120)
    r = urllib.request.Request(URL + n, headers={"Range": f"bytes={first}-{last}", "User-Agent": "research-download/1.0"})
    with urllib.request.urlopen(r, timeout=90) as h:
        if h.status != 206:
            raise OSError(f"server sent status {h.status}, not the part asked for")
        return h.read()


def city_mean(ds, lat, lon, pop) -> float:
    """People-weighted mean of the nearest cells; NaN if fewer than 90 % of the people have a value."""
    g = []
    for k, x in (("lat", lat), ("lon", lon)):
        c = ds[k].values.astype(float)
        i = np.rint((np.asarray(x) - c[0]) / ((c[-1] - c[0]) / (len(c) - 1))).astype(int)
        if i.min() < 0 or i.max() >= len(c):
            return np.nan
        g.append(i)
    (i0, i1), (j0, j1) = ((v.min(), v.max() + 1) for v in g)
    v = ds.PM25.isel(lat=slice(i0, i1), lon=slice(j0, j1)).values[g[0] - i0, g[1] - j0].astype(float)
    ok, w = np.isfinite(v) & (v > 0), np.asarray(pop, float)
    return float(np.average(v[ok], weights=w[ok])) if w[ok].sum() >= MIN_PEOPLE * w.sum() else np.nan


def build(grids: dict | None = None, folder: Path | None = None, out: Path | None = None) -> pd.DataFrame:
    """grids: city -> (cand_id, lat, lon, people)."""
    import xarray as xr
    folder, out = folder or RAW, out or OUT
    if grids is None:
        import p1v2_truth as tr
        grids = {c: (p.stem, *tr.load_grid(p, poly)) for c, (p, poly) in sorted(tr.grids().items())}
    lost = [y for y in FILES if not (folder / name(y)).exists()]
    if lost:
        raise FileNotFoundError(f"years not downloaded yet: {lost}")
    X = pd.DataFrame(index=pd.Index([g[0] for g in grids.values()], name="cand_id"), columns=list(FILES), dtype=float)
    for y in FILES:
        with xr.open_dataset(folder / name(y)) as ds:
            for c, la, lo, pop in grids.values():
                X.loc[c, y] = city_mean(ds, la, lo, pop)
    F = X.mean(axis=1, skipna=False).rename(COL).to_frame()
    out.parent.mkdir(parents=True, exist_ok=True)
    t = out.with_name(out.name + ".tmp")
    F.to_csv(t)
    os.replace(t, out)
    return F


def main() -> int:
    if sys.argv[1:] == ["fetch"]:
        if "NIGHT_DEADLINE" not in os.environ:
            raise SystemExit("only through night_window.sh")
        RAW.mkdir(parents=True, exist_ok=True)
        try:
            for y in FILES:
                fetch_one(y, _http)
                print(y, "complete", flush=True)
        except urllib.error.HTTPError as e:
            print("server answered", e.code, flush=True)
            return 3 if e.code < 500 else 1                                      # a refusal is not repeated the same night
        return 0
    if sys.argv[1:] == ["build"]:
        F = build()
        print(f"{len(F)} cities, {int(F[COL].notna().sum())} with a value -> {OUT}")
        return 0
    raise SystemExit(__doc__)


if __name__ == "__main__":
    raise SystemExit(main())
