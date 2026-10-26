"""download_arl_reanalysis.py — NOAA ARL NCEP/NCAR reanalysis archive for HYSPLIT (W2-D1).

Monthly RP{YYYY}{MM}.gbl files (HYSPLIT-packed global 2.5 deg, ~123 MB each),
2018-01..2025-12 = 96 files ~ 11.8 GB -> data/external/arl_reanalysis/.
This is THE met archive the PSCF/CWT literature standard runs on (SERENDIB plan §2 D1).

Resumable: skips files already present with the right size (verified via HEAD).
Sequential + retries; safe to re-run anytime; designed for overnight background.
`--years 2019 2023` limits the range (inclusive). Under night_window.sh it stops cleanly before the deadline
(night_guard, exit 75); a file in progress at the backstop is left as .part and redone next run.
"""
from __future__ import annotations

import argparse
import sys
import time
from datetime import datetime
from pathlib import Path

import requests

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "data" / "external" / "arl_reanalysis"
BASE = "https://www.ready.noaa.gov/data/archives/reanalysis"
YEARS = range(2018, 2026)
RETRIES = 4
CHUNK = 1 << 20


def fetch(name: str) -> str:
    url = f"{BASE}/{name}"
    dst = OUT / name
    try:
        head = requests.head(url, timeout=60, allow_redirects=True)
        size = int(head.headers.get("Content-Length", 0))
    except Exception:  # noqa: BLE001
        size = 0
    if dst.exists() and size and dst.stat().st_size == size:
        return "skip"
    for attempt in range(RETRIES):
        try:
            with requests.get(url, stream=True, timeout=120) as r:
                if r.status_code == 404:
                    return "404"
                r.raise_for_status()
                tmp = dst.with_suffix(".part")
                with tmp.open("wb") as f:
                    for chunk in r.iter_content(CHUNK):
                        f.write(chunk)
            if size and tmp.stat().st_size != size:
                raise IOError(f"size mismatch {tmp.stat().st_size} != {size}")
            tmp.replace(dst)
            return f"ok {dst.stat().st_size/1e6:.0f} MB"
        except Exception as e:  # noqa: BLE001
            time.sleep(20 * (attempt + 1))
            err = str(e)
    return f"FAIL {err[:80]}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--years", type=int, nargs=2, metavar=("FIRST", "LAST"),
                    default=(YEARS.start, YEARS.stop - 1))
    a = ap.parse_args()
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import night_guard
    OUT.mkdir(parents=True, exist_ok=True)
    names = [f"RP{y}{m:02d}.gbl" for y in range(a.years[0], a.years[1] + 1) for m in range(1, 13)]
    print(f"{len(names)} files -> {OUT}")
    n_ok = n_skip = n_fail = 0
    for i, name in enumerate(names, 1):
        night_guard.check(margin_s=600)          # a ~123 MB file needs a few minutes on the fibre line
        s = fetch(name)
        n_ok += s.startswith("ok"); n_skip += (s == "skip"); n_fail += s.startswith(("FAIL", "404"))
        print(f"[{i:2d}/{len(names)}] {name}: {s}", flush=True)
    print(f"\n{datetime.now():%F %T}  done: {n_ok} downloaded, {n_skip} skipped, {n_fail} failed")
    return 1 if n_fail else 0


if __name__ == "__main__":
    sys.exit(main())
