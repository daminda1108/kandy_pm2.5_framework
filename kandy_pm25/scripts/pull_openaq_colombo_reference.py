"""pull_openaq_colombo_reference.py -- hourly PM2.5 from the two Colombo reference records on OpenAQ (2026-10-29).

  7802 "Colombo"                    AirNow, Government Monitor, 6.909445 N 79.875341 E  (sensor 22655)
  8054 "US Diplomatic Post: Colombo" StateAir, Government Monitor, 6.913253 N 79.848684 E (sensor 23360)

For the low-cost-sensor collocation check (spec docs/colombo_collocation_spec_2026-10-29.md): PurpleAir 29677
"Gregorys_Road" sits at 6.909 N 79.875 E. One request per (sensor, month) to /v3/sensors/{id}/hours, raw JSON cache,
polite rate. Key from API.txt (OpenAQ line), never printed.

Out: data/external/openaq/colombo_reference_hourly.csv  (location_id, sensor_id, t_utc, pm25, coverage_pct)
"""
from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path

import pandas as pd
import requests

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "data" / "external" / "openaq"
RAW = OUT / "raw_colombo_reference"
SENSORS = {7802: 22655, 8054: 23360}
MONTHS = pd.period_range("2019-06", "2025-04", freq="M")


def api_key():
    lines = (REPO.parent / "API.txt").read_text(encoding="utf-8", errors="replace").splitlines()
    for i, ln in enumerate(lines):
        if "openaq" in ln.lower():
            for cand in lines[i:i + 3]:
                m = re.search(r"[0-9a-f]{64}", cand)
                if m:
                    return m.group(0)
    raise SystemExit("OpenAQ key not found in API.txt")


def get_month(s, sensor, m):
    cache = RAW / f"s{sensor}_{m}.json"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    a = m.start_time.strftime("%Y-%m-%dT00:00:00Z")
    b = (m + 1).start_time.strftime("%Y-%m-%dT00:00:00Z")
    out, page = [], 1
    while True:
        for attempt in range(5):
            r = s.get(f"https://api.openaq.org/v3/sensors/{sensor}/hours",
                      params={"datetime_from": a, "datetime_to": b, "limit": 1000, "page": page}, timeout=90)
            if r.status_code == 429 or r.status_code >= 500:
                time.sleep(30 * (attempt + 1)); continue
            r.raise_for_status(); break
        else:
            print(f"  giving up on sensor {sensor} {m} (HTTP {r.status_code}); month left uncached", flush=True)
            return out
        res = r.json().get("results", [])
        out += res
        time.sleep(1.1)
        if len(res) < 1000:
            break
        page += 1
    tmp = cache.with_suffix(".tmp"); tmp.write_text(json.dumps(out), encoding="utf-8"); os.replace(tmp, cache)
    return out


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    s = requests.Session(); s.headers.update({"X-API-Key": api_key(), "Accept": "application/json"})
    rows = []
    for loc, sensor in SENSORS.items():
        n0 = len(rows)
        for m in MONTHS:
            for x in get_month(s, sensor, m):
                rows.append(dict(location_id=loc, sensor_id=sensor,
                                 t_utc=x["period"]["datetimeFrom"]["utc"], pm25=x["value"],
                                 coverage_pct=(x.get("coverage") or {}).get("percentComplete")))
        print(f"  location {loc}: {len(rows) - n0} hours", flush=True)
    d = pd.DataFrame(rows).drop_duplicates(["location_id", "t_utc"])
    tmp = OUT / "colombo_reference_hourly.tmp.csv"; d.to_csv(tmp, index=False)
    os.replace(tmp, OUT / "colombo_reference_hourly.csv")
    print(f"colombo_reference_hourly.csv: {len(d)} rows")


if __name__ == "__main__":
    main()
