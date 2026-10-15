"""Freeze the fresh panel and member lists for the station-count-curve confirmation (registration draft
docs/prereg_station_count_curve_confirmation_DRAFT.md, section 2). METADATA ONLY: no PM2.5 value is read.

Rule (fixed in the registration):
  candidates  = paper1_wp1/fresh_city_candidates.csv (not analysed, > 50 km from every analysed city)
  window      = 2024-09-01 -> 2026-08-31 (as the lodged confirmation, OSF ueyfr)
  OpenAQ      = locations within 25 km of the candidate centre, active >= 365 days in the window
                (global_locations.csv first/last); reference panel: is_monitor only; mixed panel: all
  CNEMC       = the city's stations (cnemc_station_mapping.csv, area == city name)
  eligibility = n members >= 7 (k <= 2: held-out max(3, n//3) + k + 2 fitting target)
Each panel keeps the max k its member count supports (same rule as the estimator).

Out: data/processed/modular/paper1_curve/{fresh_panel_ref.csv, fresh_panel_mixed.csv, fresh_members_ref.csv,
     fresh_members_mixed.csv, panel_freeze.json (sha256 of each file + counts)}
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "data" / "processed" / "modular"
OUT = MOD / "paper1_curve"
W0, W1 = pd.Timestamp("2024-09-01", tz="UTC"), pd.Timestamp("2026-08-31", tz="UTC")
RADIUS_KM, MIN_DAYS, MIN_N = 25.0, 365, 7
A_MAX = 40                     # openaq_archive.A_MAX: the full-network arm the 86-city curve was computed on


def hav(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 6371.0 * 2 * np.arcsin(np.sqrt(a))


def max_k(n):
    n = np.asarray(n, int)
    return np.clip(n - np.maximum(3, n // 3) - 2, 0, 8)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write(df, name):
    p = OUT / name
    tmp = p.with_suffix(".tmp")
    df.to_csv(tmp, index=False)
    os.replace(tmp, p)
    return p


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cand = pd.read_csv(MOD / "paper1_wp1" / "fresh_city_candidates.csv", dtype={"id": str})
    gl = pd.read_csv(ROOT / "data" / "external" / "openaq" / "discovery" / "global_locations.csv",
                     usecols=["id", "lat", "lon", "is_monitor", "first", "last"])
    f = pd.to_datetime(gl["first"], errors="coerce", utc=True).clip(lower=W0)
    l = pd.to_datetime(gl["last"], errors="coerce", utc=True).clip(upper=W1)
    gl["days_in_window"] = (l - f).dt.days
    gl = gl[gl.days_in_window >= MIN_DAYS]
    # station metadata only: the catalogue's pm25 / n_obs columns are never loaded
    cn = pd.concat([
        pd.read_csv(ROOT / "data" / "processed" / "pvaf" / "cnemc_station_catalog.csv",
                    usecols=["stationcode", "lat", "lon", "area"]),
        pd.read_csv(ROOT / "data" / "external" / "cnemc" / "cnemc_station_mapping.csv",
                    usecols=["stationcode", "lat", "lon", "area"])]).drop_duplicates("stationcode")

    mem = {"ref": [], "mixed": []}
    for _, c in cand.iterrows():
        if c.src == "OpenAQ":
            d = hav(c.lat, c.lon, gl.lat.values, gl.lon.values)
            near = gl[d <= RADIUS_KM]
            for grade, sub in (("ref", near[near.is_monitor.astype(bool)]), ("mixed", near)):
                mem[grade] += [dict(city=c.id, src="OpenAQ", member=str(r.id), lat=r.lat, lon=r.lon,
                                    is_monitor=bool(r.is_monitor)) for r in sub.itertuples()]
        else:
            sub = cn[cn.area == c["name"]]
            for grade in ("ref", "mixed"):
                mem[grade] += [dict(city=c.id, src="CNEMC", member=str(r.stationcode), lat=r.lat, lon=r.lon,
                                    is_monitor=True) for r in sub.itertuples()]

    freeze = {"rule": {"window": [str(W0.date()), str(W1.date())], "radius_km": RADIUS_KM,
                       "min_days_in_window": MIN_DAYS, "min_members": MIN_N},
              "metadata_only": True, "files": {}, "counts": {}}
    for grade in ("ref", "mixed"):
        M = pd.DataFrame(mem[grade]).drop_duplicates(["city", "member"])
        # a station may sit within 25 km of two candidates: keep it with the nearer one
        M["d"] = [hav(r.lat, r.lon, *cand.set_index("id").loc[r.city, ["lat", "lon"]]) for r in M.itertuples()]
        M = M.sort_values("d").drop_duplicates("member").drop(columns="d")
        # full-network rule of the 86-city curve (openaq_archive.A_MAX): at most 40 OpenAQ locations per city,
        # ranked by record span, longest first (openaq_archive._rank); CNEMC keeps every station
        span = gl.set_index(gl.id.astype(str))
        sp = (pd.to_datetime(span["last"], errors="coerce", utc=True)
              - pd.to_datetime(span["first"], errors="coerce", utc=True)).dt.days
        M["span_days"] = M.member.map(sp).where(M.src == "OpenAQ")
        oa_m = (M[M.src == "OpenAQ"].sort_values(["city", "span_days"], ascending=[True, False])
                .groupby("city").head(A_MAX))
        M = pd.concat([oa_m, M[M.src == "CNEMC"]]).drop(columns="span_days")
        n = M.groupby("city").size().rename("n_members")
        P = cand.merge(n, left_on="id", right_index=True, how="inner")
        P["max_k"] = max_k(P.n_members)
        P = P[P.n_members >= MIN_N].sort_values(["src", "id"])
        M = M[M.city.isin(P.id)].sort_values(["city", "member"])
        keep = ["id", "name", "src", "country", "lat", "lon", "band", "access", "n_members", "max_k",
                "nearest_used_km"]
        pf = write(P[[k for k in keep if k in P]], f"fresh_panel_{grade}.csv")
        mf = write(M, f"fresh_members_{grade}.csv")
        freeze["files"][pf.name] = sha(pf)
        freeze["files"][mf.name] = sha(mf)
        freeze["counts"][grade] = {
            "cities_k2": int((P.max_k >= 2).sum()), "cities_k5": int((P.max_k >= 5).sum()),
            "cities_k8": int((P.max_k >= 8).sum()), "members": int(len(M)),
            "by_src": P.src.value_counts().to_dict(), "by_band": P.band.value_counts().to_dict(),
            "clusters": int(P.assign(c=np.where(P.src == "CNEMC", "CNEMC", P.country)).c.nunique()),
            "A1_cities": int((P.access == "A1").sum())}
    p = OUT / "panel_freeze.json"
    tmp = p.with_suffix(".json.tmp"); tmp.write_text(json.dumps(freeze, indent=2), encoding="utf-8"); os.replace(tmp, p)
    print(json.dumps(freeze, indent=2))


if __name__ == "__main__":
    main()
