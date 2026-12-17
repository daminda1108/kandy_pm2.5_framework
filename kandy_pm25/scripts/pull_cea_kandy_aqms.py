"""pull_cea_kandy_aqms.py -- the CEA Kandy regulatory station (AAQMS) from the public AirShare platform
(https://aq.cea.lk, Central Environmental Authority). 2026-10-11, ledger F.130. Hardened 2026-12-17 (review M7/M8 of
the V6-H 2027 registration, docs/audit_2026-12-16/review_v6h_2027_model.md).

The platform's own charts read `/public/sensor-data/history` without authentication; this script uses the same
endpoint at a polite rate (one request per second). Kandy is `locationId=4`; the reference station is equipment `1`
("AAQMS - Ambient Air Quality Monitoring System"). A one-day window returns hourly records; a month returns daily records.

  --daily   one request per month, 2019-01 .. today  -> data/external/cea/kandy_aqms_daily.csv
  --hourly  fetch the days in --start .. --end (default: the last --refetch-days days .. today) that are missing from
            the cache, RE-FETCH the last --refetch-days days (default 35) and every cached empty live-era day, then
            REBUILD data/external/cea/kandy_aqms_hourly.csv from the WHOLE cache (2019-01-01 .. today), never from
            the requested range only.

Record safety (M7):
  * every write is temp file + os.replace (gotcha #81); raw JSON per day is cached under data/external/cea/raw/;
  * append-only by date: every row of the existing CSV dated before the re-fetch window must reappear unchanged in the
    rebuilt CSV, or the pull refuses (`--allow-revision` archives and accepts it, and the pull log says so);
  * the previous CSV is archived under data/external/cea/history/ (by sha256) before it is replaced, and every pull
    appends {time, sha256, rows, range, refetched, revised} to data/external/cea/pull_log.jsonl;
  * precedence: when a live-feed hour and a manual-upload hour fall in the same local hour, the live value is kept and
    the manual one is written to kandy_aqms_hourly_manual_overlap.csv (reported separately, never averaged).
Time convention (gotcha #106, M8): manual uploads (`...set<N>...xlsx`) are stamped in UTC; the live feed is stamped in
LOCAL time and its identifier is the hour's Unix epoch (UTC). `t_local` applies the right shift per record; for live
rows `ident_offset_h` = created_at - epoch (expected 5.5) is written so that a change of convention is detectable.
Data are CEA's; cite the Central Environmental Authority and observe its conditions for academic use.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import time
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "data" / "external" / "cea"
RAW = OUT / "raw"
HIST = OUT / "history"
CSV = OUT / "kandy_aqms_hourly.csv"
OVERLAP = OUT / "kandy_aqms_hourly_manual_overlap.csv"
LOG = OUT / "pull_log.jsonl"
URL = "https://aq.cea.lk/public/sensor-data/history"
LOC, EQ = 4, 1
FIELDS = ["pm2_5", "pm10", "o3", "co", "no2", "so2", "pm2_5_status", "pm10_status", "created_at", "identifier", "type"]
FIRST_DAY = "2019-01-01"
LIVE_START = "2025-09-01"          # live feed era: a cached empty day here may be a silent day that later filled
LOCAL = pd.Timedelta(hours=5, minutes=30)


def sha256(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def atomic_csv(df: pd.DataFrame, p: Path):
    t = p.with_name(p.name + ".tmp"); df.to_csv(t, index=False); os.replace(t, p)


def session():
    import requests
    s = requests.Session()
    s.headers.update({"User-Agent": "Mozilla/5.0 (academic research; University of Peradeniya PM2.5 thesis)",
                      "Accept": "application/json", "X-Requested-With": "XMLHttpRequest"})
    s.get("https://aq.cea.lk/", timeout=60)
    return s


def cache_path(tag, start, end) -> Path:
    return RAW / f"{tag}_{start}_{end}.json"


def fetch(s, start, end, tag, force=False):
    """cached GET; force=True re-fetches and replaces the cache only after a successful response."""
    p = cache_path(tag, start, end)
    if p.exists() and not force:
        return json.loads(p.read_text(encoding="utf-8"))
    for attempt in range(4):
        try:
            r = s.get(URL, params={"locationId": LOC, "equipmentId": EQ, "startTime": start, "endTime": end}, timeout=90)
            r.raise_for_status()
            j = r.json()
            tmp = p.with_name(p.name + ".tmp"); tmp.write_text(json.dumps(j), encoding="utf-8"); os.replace(tmp, p)
            time.sleep(1.0)
            return j
        except Exception as e:                                       # noqa: BLE001
            print(f"  retry {attempt + 1} {start}: {str(e)[:80]}", flush=True); time.sleep(5 * (attempt + 1))
    raise SystemExit(f"failed {start}..{end}")


def rows(j):
    out = []
    for x in j.get("result", []):
        if "pm2_5" not in x and "pm10" not in x:
            continue                                                 # an empty slot (created_at only)
        out.append({k: x.get(k) for k in FIELDS})
    return out


def frame(R) -> pd.DataFrame:
    """rows -> the stored CSV layout (+ t_local, source_set, ident_offset_h)."""
    h = pd.DataFrame(R, columns=FIELDS).drop_duplicates("created_at")
    if h.empty:
        return h.assign(source_set=pd.Series(dtype=str), t_local=pd.Series(dtype=str))
    ts = pd.to_datetime(h.created_at)
    manual = h.identifier.astype(str).str.contains(".xlsx", regex=False)
    h["source_set"] = h.identifier.astype(str).str.extract(r"(set\d)")[0].where(manual, "live")
    h["t_local"] = ts.where(~manual, ts + LOCAL)
    return h


def ident_offset_h(h: pd.DataFrame) -> pd.Series:
    """live rows: created_at minus the identifier read as a UTC Unix epoch, in hours (5.5 under the known convention)."""
    live = h.source_set.eq("live")
    ep = pd.to_numeric(h.identifier.where(live), errors="coerce")
    utc = pd.to_datetime(ep, unit="s")
    return ((pd.to_datetime(h.created_at) - utc).dt.total_seconds() / 3600).where(live)


def cached_days(end: str) -> list[str]:
    days = []
    for p in sorted(RAW.glob("hourly_*_*.json")):
        k = p.stem.split("_")[1]
        if FIRST_DAY <= k <= end:
            days.append(k)
    return sorted(set(days))


def build_from_cache(end: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """the whole hourly record from the cache, with the live-over-manual precedence rule."""
    R = []
    for k in cached_days(end):
        R += rows(json.loads(cache_path("hourly", k, k).read_text(encoding="utf-8")))
    h = frame(R)
    return precedence(h)


def precedence(h: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    if h.empty:
        return h, h
    hr = pd.to_datetime(h.t_local).dt.floor("h")
    live_hours = set(hr[h.source_set.eq("live")])
    clash = h.source_set.ne("live") & hr.isin(live_hours)
    return h[~clash].reset_index(drop=True), h[clash].reset_index(drop=True)


KEY = ["created_at", "source_set"]
VALS = ["pm2_5", "pm10", "o3", "co", "no2", "so2"]


def revision_check(old: pd.DataFrame, new: pd.DataFrame, protect_before: str) -> pd.DataFrame:
    """rows of `old` dated (local) before protect_before that are missing from, or changed in, `new`."""
    o = old[pd.to_datetime(old.t_local) < pd.Timestamp(protect_before)].copy()
    if o.empty:
        return o
    n = new.copy()
    for d in (o, n):
        d["created_at"] = d.created_at.astype(str)
        for c in VALS:
            d[c] = pd.to_numeric(d[c], errors="coerce").round(6)
    m = o[KEY + VALS].merge(n[KEY + VALS], on=KEY, how="left", suffixes=("", "_new"), indicator=True)
    gone = m["_merge"].eq("left_only")
    changed = pd.Series(False, index=m.index)
    for c in VALS:
        a, b = m[c], m[c + "_new"]
        changed |= ~((a == b) | (a.isna() & b.isna()))
    return m[gone | changed]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--daily", action="store_true")
    ap.add_argument("--hourly", action="store_true")
    ap.add_argument("--start", default=None, help="first day to fetch if missing (default: end - refetch-days)")
    ap.add_argument("--end", default=pd.Timestamp.today().strftime("%Y-%m-%d"))
    ap.add_argument("--refetch-days", type=int, default=35)
    ap.add_argument("--allow-revision", action="store_true",
                    help="accept changes to rows older than the re-fetch window (old CSV archived; logged)")
    ap.add_argument("--rebuild-only", action="store_true", help="no network: rebuild the CSV from the cache")
    a = ap.parse_args()
    RAW.mkdir(parents=True, exist_ok=True); HIST.mkdir(parents=True, exist_ok=True)
    s = None if a.rebuild_only else session()
    if a.daily and not a.rebuild_only:
        R = []
        for m in pd.period_range("2019-01", pd.Timestamp.today().strftime("%Y-%m"), freq="M"):
            last = m.end_time.strftime("%Y-%m") >= pd.Timestamp.today().strftime("%Y-%m")
            j = fetch(s, m.start_time.strftime("%Y-%m-%d"), m.end_time.strftime("%Y-%m-%d"), "daily", force=last)
            assert j.get("type") == "daily", (m, j.get("type"))
            R += rows(j)
        d = pd.DataFrame(R).drop_duplicates("created_at")
        atomic_csv(d, OUT / "kandy_aqms_daily.csv")
        print(f"daily: {len(d)} days with values; PM2.5 non-null {d.pm2_5.notna().sum()}")
    if not a.hourly:
        return
    end = pd.Timestamp(a.end)
    win0 = (end - pd.Timedelta(days=a.refetch_days - 1)).strftime("%Y-%m-%d")
    refetched = []
    if not a.rebuild_only:
        start = a.start or win0
        for i, day in enumerate(pd.date_range(start, end, freq="D")):
            k = day.strftime("%Y-%m-%d")
            p = cache_path("hourly", k, k)
            force = k >= win0
            if not force and p.exists() and k >= LIVE_START:
                force = not rows(json.loads(p.read_text(encoding="utf-8")))      # cached silent day: ask again
            if force or not p.exists():
                j = fetch(s, k, k, "hourly", force=force); refetched.append(k)
                if j.get("type") != "hourly":
                    print(f"  {k}: type {j.get('type')}", flush=True)
            if i % 100 == 0:
                print(f"  {i + 1} {k}", flush=True)
        for k in cached_days(win0):                                               # older silent live-era days
            if k >= LIVE_START and k < win0 and k not in refetched and not rows(
                    json.loads(cache_path("hourly", k, k).read_text(encoding="utf-8"))):
                fetch(s, k, k, "hourly", force=True); refetched.append(k)
    h, ov = build_from_cache(end.strftime("%Y-%m-%d"))
    h["ident_offset_h"] = ident_offset_h(h)
    bad = h.ident_offset_h.notna() & ((h.ident_offset_h - 5.5).abs() > 1.0)
    if bad.any():
        print(f"WARNING: {int(bad.sum())} live rows whose created_at is not epoch + 5:30 (time convention changed?)")
    revised = 0
    if CSV.exists():
        old = pd.read_csv(CSV)
        rev = revision_check(old, h, win0)
        revised = int(len(rev))
        if revised and not a.allow_revision:
            raise SystemExit(f"refusing: {revised} stored rows dated before {win0} would be lost or changed "
                             f"(first: {rev.iloc[0][KEY].tolist()}); rerun with --allow-revision to archive and accept")
        old_sha = sha256(CSV)
        arch = HIST / f"kandy_aqms_hourly_{old_sha[:12]}.csv"
        if not arch.exists():
            t = arch.with_name(arch.name + ".tmp"); t.write_bytes(CSV.read_bytes()); os.replace(t, arch)
    atomic_csv(h, CSV)
    if len(ov):
        atomic_csv(ov, OVERLAP)
    rec = {"time": pd.Timestamp.now(tz="Asia/Colombo").isoformat(), "sha256": sha256(CSV), "rows": int(len(h)),
           "t_local_min": str(h.t_local.min()), "t_local_max": str(h.t_local.max()), "refetched_days": len(refetched),
           "revised_rows": revised, "manual_overlap_rows": int(len(ov)), "ident_offset_bad": int(bad.sum())}
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec) + "\n")
    print(json.dumps(rec))


if __name__ == "__main__":
    main()
