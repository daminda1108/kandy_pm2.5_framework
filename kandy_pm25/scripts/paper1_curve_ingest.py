"""paper1_curve_ingest.py -- PM2.5 ingest and frame for the station-count-curve confirmation
(docs/prereg_station_count_curve_confirmation_DRAFT.md). Fresh-city PM2.5 may be touched ONLY after the
registration is lodged: --plan, --fetch and --build REFUSE unless paper1_curve/REGISTERED.json exists and names an
OSF id (written by hand after lodging, as for the confirmation).

  --plan     units (location, year) for every frozen OpenAQ member (fresh_members_mixed.csv, a superset of the
             reference members), years 2024-2026, written as openaq_archive/plan_c.csv
  --fetch    openaq_archive.fetch("c") unchanged: resumable, atomic units, night_guard-aware. Run it with
             scripts/night_window.sh (free-data window).
  --build    per city and grade, ladder_v2_fullnet.hourly() unchanged on the frozen members (reference grade:
             is_monitor members only; mixed: all) -> paper1_curve/pm/{grade}/{city}.parquet. Full networks, no cap.
  --dry-run  NO fresh data: rebuilds discovery cities whose units are already cached (test A plan) through the same
             build function and requires equality with their stored full-network station files.

curve_frame(grade, ...) is the confirmation's frame builder (ladder_v2_confirm.confirmation_frame) with this panel's
paths and its minimum of 7 stations; CNEMC cities are read by modular_validation_all.stations_cnemc.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "scripts"))
MOD = REPO / "data" / "processed" / "modular"
PC = MOD / "paper1_curve"
PRED = PC / "predictors"              # every predictor file lives here, so one freeze covers them
YEARS = (2024, 2025, 2026)
MIN_STATIONS, MIN_DAYS = 7, 200


def require_registered() -> dict:
    f = PC / "REGISTERED.json"
    if not f.exists():
        raise SystemExit("REFUSED: fresh-city PM2.5 may be touched only after the registration is lodged; "
                         "paper1_curve/REGISTERED.json is missing")
    j = json.loads(f.read_text(encoding="utf-8"))
    if not j.get("osf"):
        raise SystemExit("REFUSED: REGISTERED.json names no OSF id")
    return j


def members(grade: str) -> pd.DataFrame:
    M = pd.read_csv(PC / f"fresh_members_{grade}.csv", dtype={"city": str, "member": str})
    return M


def plan() -> int:
    require_registered()
    M = members("mixed")
    M = M[M.src == "OpenAQ"]
    P = pd.DataFrame([dict(test="c", panel="paper1_curve", city=r.city, loc=int(r.member), rank=0, year=y)
                      for r in M.itertuples() for y in YEARS])
    import openaq_archive as oa
    f = oa.ARCH / "plan_c.csv"
    tmp = f.with_suffix(".tmp"); P.to_csv(tmp, index=False); os.replace(tmp, f)
    print(f"plan c: {len(P):,} units over {P.loc.nunique()} locations, {P.city.nunique()} cities")
    return 0


def fetch(workers: int) -> int:
    require_registered()
    import openaq_archive as oa
    return oa.fetch("c", workers, 0)


def build_city(city: str, M: pd.DataFrame, years=YEARS) -> pd.DataFrame | None:
    """ladder_v2_fullnet.hourly() on the frozen members of one city."""
    import ladder_v2_fullnet as lf
    used = pd.DataFrame({"loc_id": M.member.astype(int).to_numpy(), "lat": M.lat.to_numpy(),
                         "lon": M.lon.to_numpy(), "provider": np.nan, "is_monitor": M.is_monitor.to_numpy()})
    return lf.hourly(used, list(years))


def build() -> int:
    require_registered()
    rows, missing = [], 0
    for grade in ("ref", "mixed"):
        M = members(grade)
        for city, m in M[M.src == "OpenAQ"].groupby("city"):
            f = PC / "pm" / grade / f"{city}.parquet"
            if f.exists():
                continue
            try:
                g = build_city(city, m)
            except FileNotFoundError as e:
                missing += 1
                print(f"  {grade} {city:<10} NOT BUILT: {e}")
                continue
            if g is not None:
                f.parent.mkdir(parents=True, exist_ok=True)
                tmp = f.with_suffix(".tmp"); g.to_parquet(tmp, index=False); os.replace(tmp, f)
            rows.append(dict(grade=grade, city=city, members=len(m),
                             stations=0 if g is None else int(g.station_id.nunique()),
                             rows=0 if g is None else len(g)))
    man = PC / "build_manifest.csv"
    old = pd.read_csv(man) if man.exists() else pd.DataFrame()
    pd.concat([old, pd.DataFrame(rows)], ignore_index=True).to_csv(man, index=False)
    print(f"built {len(rows)} city-grades, {missing} not built (units missing)")
    return 0 if missing == 0 else 3


def dry_run(n: int = 3) -> int:
    """Rebuild n discovery/confirmation cities from cached test-A units through build_city and compare with the
    stored full-network station files (mirror_full). No fresh data is read."""
    import openaq_archive as oa
    FN = MOD / "fullnet"
    done = 0
    for c in oa.a_cities():
        stored = FN / "full" / c["panel"] / f"{c['city']}.parquet"
        if not stored.exists():
            continue
        used = c["locs"].head(oa.A_MAX)
        M = pd.DataFrame({"member": used.loc_id.astype(int).astype(str), "lat": used.lat, "lon": used.lon,
                          "is_monitor": used.is_monitor})
        years = range(c["w0"].year, c["w1"].year + 1)
        g = build_city(c["city"], M, years)
        s = pd.read_parquet(stored)
        k = ["station_id", "datetime_utc"]
        a = g.sort_values(k).reset_index(drop=True)[k + ["pm25"]]
        b = s.sort_values(k).reset_index(drop=True)[k + ["pm25"]]
        same = len(a) == len(b) and (a[k].to_numpy() == b[k].to_numpy()).all() and \
            float(np.abs(a.pm25.to_numpy() - b.pm25.to_numpy()).max()) == 0.0
        print(f"  {c['city']:<14} rows {len(a):,} vs stored {len(b):,}  identical={same}")
        if not same:
            return 1
        done += 1
        if done >= n:
            break
    return 0


def curve_frame(grade, stream, met, geo_f, sat_feats):
    """Fresh-city part of the frame (registration section 3), as ladder_v2_confirm.confirmation_frame."""
    from ladder_v2 import complete_station_days
    from ladder_v2_confirm import band
    from modular_validation_all import stations_cnemc
    from src.modular.schemas import AOD_RANGE, validate_ladder_frame
    require_registered()
    P = pd.read_csv(PC / f"fresh_panel_{grade}.csv", dtype={"id": str})
    M = members(grade)
    G = pd.read_csv(PRED / "static_geo_grid.csv", dtype={"city": str})
    st, parts, meta, dropped = {}, [], [], []
    for r in P.itertuples():
        cid = r.id
        if r.src == "CNEMC":
            s = stations_cnemc(cid)
            keep = set(M[M.city == cid].member)
            s = s[s.station_id.astype(str).isin(keep)] if keep else s
            s = s.assign(is_monitor=True)
        else:
            f = PC / "pm" / grade / f"{cid}.parquet"
            if not f.exists():
                dropped.append((cid, "no OpenAQ data built")); continue
            s = pd.read_parquet(f)
            s["date"] = pd.to_datetime(s.datetime_utc).dt.floor("D")
            s = s[["station_id", "date", "pm25", "is_monitor"]]
        if s.empty or s.station_id.nunique() < MIN_STATIONS:
            dropped.append((cid, f"{s.station_id.nunique() if len(s) else 0} stations < {MIN_STATIONS}")); continue
        frac_ref = float(s.drop_duplicates("station_id").is_monitor.astype(float).mean())
        sd = complete_station_days(s[["station_id", "date", "pm25"]])
        city = sd.groupby("date").pm25.mean().rename("pm25_city").reset_index()
        drv = pd.read_csv(PRED / "drivers" / f"{cid}.csv"); drv["date"] = pd.to_datetime(drv.date)
        m = city.merge(drv, on="date", how="inner")
        if len(m) < MIN_DAYS:
            dropped.append((cid, f"{len(m)} driver-matched days < {MIN_DAYS}")); continue
        m["city"] = cid
        doy = m.date.dt.dayofyear
        m["doy_sin"] = np.sin(2 * np.pi * doy / 365.25); m["doy_cos"] = np.cos(2 * np.pi * doy / 365.25)
        g = G[G.city == cid]
        if g.empty:
            dropped.append((cid, "no grid geography")); continue
        for c in geo_f:
            m[c] = float(g[c].iloc[0])
        if stream != "maiac":
            raise SystemExit("registered on MAIAC only")
        a = pd.read_csv(PRED / "aod" / f"{cid}.csv"); a["date"] = pd.to_datetime(a.date)
        m = m.merge(a[["date", "aod"]], on="date", how="left")
        m = m.dropna(subset=met + ["pm25_city"])
        st[cid] = sd
        parts.append(m)
        meta.append(dict(city=cid, band=band(r.lat), cluster=("CNEMC" if r.src == "CNEMC" else r.country),
                         frac_reference=frac_ref, lat=r.lat, src=r.src, access=r.access))
    p = pd.concat(parts, ignore_index=True)
    p = validate_ladder_frame(p, met=met, static=geo_f, daily={"aod": AOD_RANGE},
                              allow_null={"dist_major_km": "censored: no major road in query"})
    return st, p, pd.DataFrame(meta).set_index("city"), dropped


def main() -> int:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--plan", action="store_true")
    g.add_argument("--fetch", action="store_true")
    g.add_argument("--build", action="store_true")
    g.add_argument("--dry-run", action="store_true")
    ap.add_argument("--workers", type=int, default=64)
    a = ap.parse_args()
    if a.plan:
        return plan()
    if a.fetch:
        return fetch(a.workers)
    if a.build:
        return build()
    return dry_run()


if __name__ == "__main__":
    raise SystemExit(main())
