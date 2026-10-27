"""hysplit_batch.py -- 72-h HYSPLIT back-trajectories from Kandy, every 6 h, 2019-2023 (spec
docs/hysplit_origin_check_spec_2026-10-27.md, committed before this ran).

One hyts_std run per arrival time and vertical-motion mode (0 = model vertical velocity, 1 = isobaric), three starting
heights (500/1500/3000 m AGL). Met: NCEP/NCAR reanalysis in ARL format, the arrival month and the month before.
Each worker runs in its own directory (HYSPLIT writes CONTROL, MESSAGE and scratch files to the working directory);
finished tdumps are kept as runs/m{mode}/tdump_YYYYMMDDHH and skipped on restart.
Arrivals whose 72 h reach before the first met month (early Jan 2019) come back shorter; the analysis drops them.
Usage: python scripts/hysplit_batch.py [--workers 3] [--modes 0 1] [--start 2019-01-01 --end 2023-12-31]
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[1]
EXE = Path(r"D:\Programs\HYSPLIT\exec\hyts_std.exe")
BDY = "D:/Programs/HYSPLIT/bdyfiles/"
MET = REPO / "data" / "external" / "arl_reanalysis"
OUT = REPO / "data" / "processed" / "hysplit"
KANDY = (7.29, 80.63)
HEIGHTS = (500.0, 1500.0, 3000.0)
HOURS = -72
TOP = 10000.0

ASCDATA = f"""-90.0  -180.0  lat/lon of lower left corner (last record in file)
1.0     1.0    lat/lon spacing in degrees between data points
180     360    lat/lon number of data points
2              default land use category
0.2            default roughness length (meters)
'{BDY}' directory location of data files
"""


def met_files(t: pd.Timestamp) -> list[str]:
    months = [t.to_period("M"), (t - pd.Timedelta(hours=-HOURS)).to_period("M")]
    out = []
    for m in dict.fromkeys(months):
        f = MET / f"RP{m.year}{m.month:02d}.gbl"
        if f.exists():
            out.append(f.name)
    return out


def control(t: pd.Timestamp, mode: int, tdump: str) -> str:
    mets = met_files(t)
    lines = [t.strftime("%y %m %d %H"), str(len(HEIGHTS))]
    lines += [f"{KANDY[0]} {KANDY[1]} {h}" for h in HEIGHTS]
    lines += [str(HOURS), str(mode), str(TOP), str(len(mets))]
    for m in mets:
        lines += [MET.as_posix() + "/", m]
    lines += ["./", tdump]
    return "\n".join(lines) + "\n"


def work(args) -> tuple[int, int]:
    wid, mode, times = args
    wd = OUT / "work" / f"w{wid}_m{mode}"
    wd.mkdir(parents=True, exist_ok=True)
    (wd / "ASCDATA.CFG").write_text(ASCDATA, encoding="ascii")
    dest = OUT / "runs" / f"m{mode}"
    dest.mkdir(parents=True, exist_ok=True)
    ok = bad = 0
    for t in times:
        name = f"tdump_{t:%Y%m%d%H}"
        if (dest / name).exists():
            continue
        (wd / "CONTROL").write_text(control(t, mode, name), encoding="ascii")
        r = subprocess.run([str(EXE)], cwd=wd, capture_output=True, text=True)
        f = wd / name
        if r.returncode == 0 and f.exists() and f.stat().st_size > 0:
            os.replace(f, dest / name)
            ok += 1
        else:
            bad += 1
            (OUT / "runs" / "failed.log").open("a").write(f"m{mode} {t} rc={r.returncode} {r.stdout[-200:]!r}\n")
    return ok, bad


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--modes", type=int, nargs="+", default=[0, 1])
    ap.add_argument("--start", default="2019-01-01")
    ap.add_argument("--end", default="2023-12-31 18:00")
    a = ap.parse_args()
    if not EXE.exists():
        sys.exit(f"HYSPLIT not found at {EXE}")
    times = list(pd.date_range(a.start, a.end, freq="6h"))
    jobs = []
    for mode in a.modes:
        for w in range(a.workers):
            jobs.append((w, mode, times[w::a.workers]))
    print(f"{len(times)} arrivals x {len(a.modes)} modes, {len(jobs)} workers", flush=True)
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        for (w, mode, _), (ok, bad) in zip(jobs, ex.map(work, jobs)):
            print(f"  worker {w} mode {mode}: {ok} new, {bad} failed", flush=True)
    shutil.rmtree(OUT / "work", ignore_errors=True)
    print("done", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
