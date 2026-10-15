"""WP1 (Paper 1 path to A grade): used-city ledger and fresh-city census.

Purpose: before a pre-registered confirmation of the station-count curve, establish which cities the
project has already touched, at what level of access, and which candidate cities remain fresh.

Access levels (per city, highest wins):
  A3 analysed   - appears in any scored frame of the ladder programme, the spatial learning curve,
                  or an older multi-city panel (stage2 per-station products).
  A2 retrieved  - PM2.5 values were downloaded or summarised but never scored for this question
                  (CNEMC panel census computes pm25_mean for every city; OpenAQ archive fetch plans).
  A1 metadata   - only station metadata seen (OpenAQ / CNEMC location lists, counts, dates).

Fresh = not A3, and > FRESH_KM from every A3 city (airshed de-duplication).
Blinding rule followed here: for candidates, ONLY metadata columns are read. The CNEMC census
columns pm25_mean / pm25_p90 / pm25_valid_frac / spatial_signal are never loaded.

Outputs -> data/processed/modular/paper1_wp1/
  used_city_ledger.csv, fresh_city_candidates.csv, wp1_summary.json
"""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "data" / "processed" / "modular"
STAGE2 = ROOT / "data" / "processed" / "stage2"
OUT = MOD / "paper1_wp1"
FRESH_KM = 50.0
SCORING_SITES = 3          # held-out stations needed to score a city
TROPIC = 23.44
IDC = ("city", "cid", "cluster", "city_id")

# Pure input directories: they hold drivers for cities that are analysed elsewhere, so they add no
# new IDs, but they are not themselves evidence of PM access.
INPUT_ONLY = ("blh_", "drivers", "geo_grid", "rich_streams", "lur/gee", "lur/osm", "confirmation/aod",
              "confirmation/drivers", "confirmation/geo_grid", "kandy_model_rung/raw", "bud0_maiac_aod",
              "bud0_satellite_level", "bud0_static_geo", "static_geo_grid")
METADATA_ONLY = ("global_reference_census", "validation_frame", "spatial_curve/candidates",
                 "spatial_curve_full/candidates", "panel_census")
RETRIEVED = ("openaq_archive",)


# Older single-city analyses keyed by city name (10-city transfer panel, Kandy, Colombo). Centres
# are approximate (0.05 deg is ample for a 50 km airshed rule).
NAMED = {
    "kandy": (7.29, 80.63, "LK"), "colombo": (6.93, 79.86, "LK"), "kathmandu": (27.70, 85.32, "NP"),
    "medellin": (6.24, -75.58, "CO"), "chiangmai": (18.79, 98.98, "TH"), "guiyang": (26.65, 106.63, "CN"),
    "panzhihua": (26.58, 101.72, "CN"), "shiyan": (32.63, 110.80, "CN"), "zunyi": (27.72, 106.93, "CN"),
}
NAME_ALIAS = {n: "named:" + n for n in NAMED}
for n in ("baoji", "bazhou", "bogota", "chandigarh", "taian", "xichang", "yichang"):
    NAME_ALIAS[n] = "stage2:" + n


def haversine(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 6371.0 * 2 * np.arcsin(np.sqrt(a))


def read_ids(f):
    if f.suffix == ".csv":
        cols = [c for c in pd.read_csv(f, nrows=0).columns if c.lower() in IDC]
        return pd.read_csv(f, usecols=cols[:1], dtype=str).iloc[:, 0] if cols else None
    cols = [c for c in pq.read_schema(f).names if c.lower() in IDC]
    return pd.read_parquet(f, columns=cols[:1]).iloc[:, 0].astype(str) if cols else None


# ---------------------------------------------------------------- 1. ladder-scheme IDs and their use
def ladder_usage():
    use = {}
    for f in sorted(list(MOD.rglob("*.csv")) + list(MOD.rglob("*.parquet"))):
        rel = f.relative_to(MOD).as_posix()
        if rel.startswith(("_backup", "verify_2026", "paper1_wp1", "spatial_curve")):
            continue
        if f.suffix == ".csv" and f.stat().st_size > 300e6:
            continue
        if any(rel.startswith(p) or p in rel for p in INPUT_ONLY + METADATA_ONLY):
            continue
        try:
            ids = read_ids(f)
        except Exception:
            continue
        if ids is None:
            continue
        level = "A2" if rel.startswith(RETRIEVED) else "A3"
        # test B's fetch plan is keyed by spatial-curve cluster numbers, not ladder IDs
        prefix = "spatial_curve_full:" if rel == "openaq_archive/plan_b.csv" else ""
        for i in set(ids.dropna().astype(str)):
            i = i[:-2] if i.endswith(".0") else i
            if i.upper() == "MEDIAN":
                continue
            i = NAME_ALIAS.get(i.lower(), prefix + i)
            prev = use.get(i)
            if prev is None or (level == "A3" and prev[0] == "A2"):
                use[i] = [level, set()]
            if use[i][0] == level:
                use[i][1].add(rel)
    return use


def ladder_coords():
    rows = []
    b = pd.read_csv(MOD / "kandy_model_rung" / "city_boxes.csv", dtype={"city": str})
    rows.append(pd.DataFrame({"id": b.city, "lat": (b.lat0 + b.lat1) / 2, "lon": (b.lon0 + b.lon1) / 2,
                              "coord_src": "kandy_model_rung/city_boxes"}))
    c = pd.read_csv(MOD / "confirmation" / "confirmation_panel.csv", dtype={"cid": str})
    rows.append(pd.DataFrame({"id": c.cid, "lat": c.lat, "lon": c.lon, "coord_src": "confirmation_panel",
                              "country": c.country, "n_stations": c.n, "n_ref": c.n_ref}))
    m = pd.read_csv(MOD / "openaq_manifest.csv", dtype={"cluster": str})
    rows.append(pd.DataFrame({"id": m.cluster, "lat": m.lat, "lon": m.lon, "coord_src": "openaq_manifest",
                              "country": m.country, "n_stations": m.stations}))
    g = pd.read_csv(MOD / "global_reference_census.csv", dtype={"cluster": str})
    rows.append(pd.DataFrame({"id": g.cluster, "lat": g.lat, "lon": g.lon, "coord_src": "global_reference_census",
                              "country": g.country, "n_ref": g.n_ref}))
    v = pd.read_csv(MOD / "validation_frame.csv")
    v["cid"] = v.cluster.map(lambda x: str(int(x)) if pd.notna(x) else None)
    v = v[v.cid.notna() & (v.src == "OpenAQ")]
    rows.append(pd.DataFrame({"id": v.cid, "lat": v.lat, "lon": v.lon, "coord_src": "validation_frame",
                              "country": v.country, "n_stations": v.n_stations}))
    p = pd.read_csv(MOD / "panel_census.csv", usecols=["slug", "area", "n_stations", "t_start", "t_end", "lat", "lon"])
    rows.append(pd.DataFrame({"id": p.slug, "lat": p.lat, "lon": p.lon, "coord_src": "panel_census",
                              "country": "CN", "n_stations": p.n_stations, "name": p.area}))
    rows.append(pd.DataFrame({"id": ["named:" + n for n in NAMED], "lat": [v[0] for v in NAMED.values()],
                              "lon": [v[1] for v in NAMED.values()], "country": [v[2] for v in NAMED.values()],
                              "coord_src": "named city centre"}))
    sc = pd.read_csv(MOD / "spatial_curve_full" / "candidates.csv", usecols=["cluster", "lat", "lon", "country"])
    sc = sc.groupby("cluster").agg(lat=("lat", "median"), lon=("lon", "median"), country=("country", "first"),
                                   n_stations=("lat", "size")).reset_index()
    rows.append(pd.DataFrame({"id": "spatial_curve_full:" + sc.cluster.astype(str), "lat": sc.lat, "lon": sc.lon,
                              "country": sc.country, "n_stations": sc.n_stations,
                              "coord_src": "spatial_curve_full/candidates (site median)"}))
    allc = pd.concat(rows, ignore_index=True)
    # first source with coordinates wins; keep metadata columns filled from any source
    return allc.groupby("id").first().reset_index()


# ---------------------------------------------------------------- 2. spatial-curve and stage2 panels
def other_analysed():
    out = []
    for d in ("spatial_curve", "spatial_curve_full"):
        for fn in ("frame_cities.csv", "frame_cities_s70.csv"):
            f = MOD / d / fn
            if f.exists():
                fc = pd.read_csv(f)
                out.append(pd.DataFrame({"id": d + ":" + fc.cluster.astype(str), "lat": fc.lat, "lon": fc.lon,
                                         "country": fc.country, "n_stations": fc.sites, "level": "A3",
                                         "used_in": f"{d}/{fn}"}))
    for f in sorted(STAGE2.glob("*_station_metadata.csv")):
        md = pd.read_csv(f)
        la = next((c for c in md.columns if c.lower() in ("lat", "latitude")), None)
        lo = next((c for c in md.columns if c.lower() in ("lon", "lng", "longitude")), None)
        if la is None or lo is None:
            continue
        city = f.name.replace("_station_metadata.csv", "")
        out.append(pd.DataFrame({"id": ["stage2:" + city], "lat": [md[la].median()], "lon": [md[lo].median()],
                                 "n_stations": [len(md)], "level": ["A3"], "used_in": [f"stage2/{f.name}"]}))
    return pd.concat(out, ignore_index=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    use = ladder_usage()
    coords = ladder_coords()
    led = pd.DataFrame([{"id": k, "level": v[0], "n_products": len(v[1]),
                         "used_in": ";".join(sorted(v[1])[:6])} for k, v in use.items()])
    led = led.merge(coords, on="id", how="left")
    led = pd.concat([led, other_analysed()], ignore_index=True)
    # one row per id: keep the highest access level, fill coordinates from any row that has them
    led["_rank"] = led.level.map({"A3": 0, "A2": 1})
    filled = led.groupby("id")[["lat", "lon", "country", "n_stations"]].first()
    led = led.sort_values("_rank").drop_duplicates("id").drop(columns=["lat", "lon", "country", "n_stations", "_rank"])
    led = led.merge(filled, left_on="id", right_index=True, how="left")

    # CNEMC census: every city had its PM summarised -> at least A2
    p = pd.read_csv(MOD / "panel_census.csv", usecols=["slug", "area", "n_stations", "t_start", "t_end", "lat", "lon"])
    cn = pd.DataFrame({"id": p.slug, "lat": p.lat, "lon": p.lon, "country": "CN", "n_stations": p.n_stations,
                       "name": p.area, "level": "A2", "used_in": "panel_census (pm25_mean computed)"})
    cn = cn[~cn.id.isin(led.id)]
    led = pd.concat([led, cn], ignore_index=True)
    led["abs_lat"] = led.lat.abs()
    led["band"] = np.where(led.abs_lat < 15, "deep_tropical", np.where(led.abs_lat < TROPIC, "tropical", "extra_tropical"))
    led.loc[led.lat.isna(), "band"] = "unresolved"
    led.sort_values(["level", "id"], ascending=[False, True]).to_csv(OUT / "used_city_ledger.csv", index=False)

    a3 = led[(led.level == "A3") & led.lat.notna()]
    a3_ids = set(led.loc[led.level == "A3", "id"])

    # ------------------------------------------------------------ 3. candidate pools (metadata only)
    pools = []
    pc = pd.read_csv(MOD / "panel_census.csv", usecols=["slug", "area", "n_stations", "t_start", "t_end", "lat", "lon"])
    pools.append(pd.DataFrame({"id": pc.slug, "name": pc.area, "src": "CNEMC", "country": "CN", "lat": pc.lat,
                               "lon": pc.lon, "n_stations": pc.n_stations, "n_ref": pc.n_stations,
                               "period": pc.t_start + " to " + pc.t_end, "access": "A2"}))
    g = pd.read_csv(MOD / "global_reference_census.csv", dtype={"cluster": str})
    pools.append(pd.DataFrame({"id": g.cluster, "src": "OpenAQ", "country": g.country, "lat": g.lat, "lon": g.lon,
                               "n_stations": g.n_ref, "n_ref": g.n_ref,
                               "period": g.overlap_days.astype(str) + " overlap days", "access": "A1"}))
    v = pd.read_csv(MOD / "validation_frame.csv")
    v = v[v.src == "OpenAQ"].copy()
    v["cid"] = v.cluster.map(lambda x: str(int(x)) if pd.notna(x) else None)
    pools.append(pd.DataFrame({"id": v.cid, "src": "OpenAQ", "country": v.country, "lat": v.lat, "lon": v.lon,
                               "n_stations": v.n_stations, "period": v.win_days.astype(str) + " window days",
                               "access": "A1"}))
    cand = pd.concat(pools, ignore_index=True).dropna(subset=["lat", "lon"])
    cand = cand.sort_values("n_stations", ascending=False).drop_duplicates("id")
    # access upgrade from the ledger (A2 OpenAQ fetches)
    lvl = dict(zip(led.id, led.level))
    cand["access"] = [max(a, lvl.get(i, "A0")) if lvl.get(i) else a for i, a in zip(cand.id, cand.access)]
    d = haversine(cand.lat.values[:, None], cand.lon.values[:, None], a3.lat.values[None, :], a3.lon.values[None, :])
    j = d.argmin(axis=1)
    cand["nearest_used_km"] = d[np.arange(len(cand)), j].round(1)
    cand["nearest_used_id"] = a3.id.values[j]
    cand["abs_lat"] = cand.lat.abs()
    cand["band"] = np.where(cand.abs_lat < 15, "deep_tropical", np.where(cand.abs_lat < TROPIC, "tropical", "extra_tropical"))
    # the estimator (ladder_v2_review_k.preds) holds out max(3, n // 3) stations and keeps the last two pool
    # stations as the fitting target, so k input stations need n - max(3, n // 3) >= k + 2
    n = cand.n_stations.fillna(0).astype(int)
    pool = n - np.maximum(SCORING_SITES, n // 3)
    cand["max_k"] = (pool - 2).clip(lower=0, upper=8).astype(int)
    cand["fresh"] = (~cand.id.isin(a3_ids)) & (cand.nearest_used_km > FRESH_KM)
    fresh = cand[cand.fresh & (cand.max_k >= 1)].copy()
    # de-duplicate fresh candidates among themselves (keep the larger network within FRESH_KM)
    keep = []
    for _, r in fresh.sort_values("n_stations", ascending=False).iterrows():
        if all(haversine(r.lat, r.lon, k.lat, k.lon) > FRESH_KM for k in keep):
            keep.append(r)
    fresh = pd.DataFrame(keep)
    # station grade for OpenAQ candidates (metadata only): reference monitors vs low-cost sensors within 25 km,
    # counting locations active on or after 2024-09-01 (the window the confirmation would use)
    gl = pd.read_csv(ROOT / "data" / "external" / "openaq" / "discovery" / "global_locations.csv",
                     usecols=["lat", "lon", "is_monitor", "last"])
    gl = gl[pd.to_datetime(gl["last"], errors="coerce", utc=True) >= pd.Timestamp("2024-09-01", tz="UTC")]
    oa = fresh.src == "OpenAQ"
    if oa.any():
        dd = haversine(fresh.loc[oa, "lat"].values[:, None], fresh.loc[oa, "lon"].values[:, None],
                       gl.lat.values[None, :], gl.lon.values[None, :]) <= 25
        mon = gl.is_monitor.values.astype(bool)
        fresh.loc[oa, "oaq_ref_25km"] = (dd & mon).sum(axis=1)
        fresh.loc[oa, "oaq_lcs_25km"] = (dd & ~mon).sum(axis=1)
    # reference-grade eligibility (primary design): CNEMC stations are all regulatory; OpenAQ counts only
    # reference monitors active in the window. Same estimator rule as max_k.
    nref = np.where(fresh.src == "CNEMC", fresh.n_stations, fresh.get("oaq_ref_25km", np.nan))
    nref = pd.Series(nref, index=fresh.index).fillna(0).astype(int)
    fresh["n_ref_grade"] = nref
    fresh["max_k_ref"] = ((nref - np.maximum(SCORING_SITES, nref // 3)) - 2).clip(lower=0, upper=8).astype(int)
    cols = ["id", "name", "src", "country", "lat", "lon", "band", "n_stations", "n_ref", "max_k", "period",
            "access", "nearest_used_km", "nearest_used_id", "oaq_ref_25km", "oaq_lcs_25km", "n_ref_grade",
            "max_k_ref"]
    fresh[[c for c in cols if c in fresh]].to_csv(OUT / "fresh_city_candidates.csv", index=False)

    def counts(df):
        return {f"k>={k}": {b: int(((df.max_k >= k) & (df.band == b)).sum())
                            for b in ("deep_tropical", "tropical", "extra_tropical")} for k in (1, 2, 4, 8)}

    summ = {
        "fresh_km": FRESH_KM, "scoring_sites": SCORING_SITES,
        "ledger": {lv: int((led.level == lv).sum()) for lv in ("A3", "A2")},
        "ledger_unresolved_coords": sorted(led.loc[led.lat.isna(), "id"].astype(str).tolist()),
        "a3_by_band": led[led.level == "A3"].band.value_counts().to_dict(),
        "fresh_total": int(len(fresh)),
        "fresh_by_access": fresh.access.value_counts().to_dict(),
        "fresh_counts_by_k_and_band": counts(fresh),
        "fresh_A1_counts_by_k_and_band": counts(fresh[fresh.access == "A1"]),
        "blinding_note": "Candidate pools read with metadata columns only; CNEMC PM summary columns never loaded. "
                         "CNEMC cities are nonetheless A2: their PM was retrieved and summarised in panel_census.",
    }
    (OUT / "wp1_summary.json").write_text(json.dumps(summ, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(summ, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
