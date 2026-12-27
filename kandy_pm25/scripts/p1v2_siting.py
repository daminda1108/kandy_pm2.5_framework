"""p1v2_siting.py -- siting class of every monitoring site and the background-truth rule D6 (plan 3.1, 8.6 / v1 10.6).

  declared  EEA station type; AQS networks, scale and objective (set by p1v2_loaders).
  derived   traffic    a motorway / trunk / primary road closer than 30 m, or > 400 m of them within 100 m
            industrial landuse=industrial over > 50 % of a 500 m disk
            (tuned once, 2026-12-23, p1v2_siting_tune.py; the plan had 50 m, 200 m, 20 % and a combustion plant
            >= 100 MW within 3 km, which the tuning switched off: PLANT_KM = 0)
            background otherwise; NaN where the OSM layer does not cover the site's 500 m disk
  class     declared where it exists, else derived. Traffic is tested before industrial.

D6: industrial sites leave the truth and the input draws; traffic sites leave the truth and stay in the draws. This
background truth is PRIMARY if, after the cap, it keeps >= 80 % of the P1 cities and >= 90 % of the networks.
An unknown class counts as background and is reported. Metadata and maps only; no PM2.5 is read.

  python scripts/p1v2_siting.py agreement      declared vs derived on sites that have both (kappa)
"""
from __future__ import annotations

import argparse
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
P1 = Path(__file__).resolve().parents[1] / "data" / "processed" / "p1v2"
OSM = P1 / "static" / "osm_targeted"
GPPD = P1 / "raw" / "gppd" / "gppd_v1_3.zip"
ROADS = ("motorway", "motorway_link", "trunk", "trunk_link", "primary", "primary_link")
NEAR_M, LEN_M, LEN_R = 30.0, 400.0, 100.0
IND_SHARE, IND_R = 0.50, 500.0
PLANT_MW, PLANT_KM = 100.0, 0.0
FUELS = ("Coal", "Gas", "Oil", "Biomass", "Waste", "Petcoke", "Cogeneration")     # solar, hydro, wind emit no PM2.5
CITY_SHARE, NETWORK_SHARE = 0.80, 0.90


def derive(near_road_m: float, road_len_m: float, ind_share: float, plant_km: float) -> str:
    if near_road_m < NEAR_M or road_len_m > LEN_M:
        return "traffic"
    return "industrial" if ind_share > IND_SHARE or plant_km <= PLANT_KM else "background"


def plants() -> pd.DataFrame:
    z = zipfile.ZipFile(GPPD)
    d = pd.read_csv(z.open("global_power_plant_database.csv"), low_memory=False)
    return d[(d.capacity_mw >= PLANT_MW) & d.primary_fuel.isin(FUELS)][["latitude", "longitude"]]


def site_metrics(sites: pd.DataFrame, layer, plant: pd.DataFrame) -> pd.DataFrame:
    """Road distance, road length, industrial share and plant distance of sites (lat, lon) near one OSM layer
    (GeoDataFrame, EPSG:4326). Work in a local equirectangular metre frame: exact enough over 500 m."""
    from shapely import affinity, make_valid
    from shapely.geometry import Point
    from shapely.ops import unary_union
    rows = []
    road, ind = layer[layer.kind.eq("road") & layer.highway.isin(ROADS)], layer[layer.kind.eq("industrial")]
    for i, r in sites.iterrows():
        kx, ky = 111320.0 * np.cos(np.radians(r.lat)), 111320.0
        b = (r.lon - 520 / kx, r.lat - 520 / ky, r.lon + 520 / kx, r.lat + 520 / ky)

        def local(g):
            g = [make_valid(affinity.affine_transform(x, [kx, 0, 0, ky, -kx * r.lon, -ky * r.lat])) for x in g]
            return unary_union(g) if g else None
        o = Point(0, 0)
        rd, inn = local(road.cx[b[0]:b[2], b[1]:b[3]].geometry), local(ind.cx[b[0]:b[2], b[1]:b[3]].geometry)
        disk = o.buffer(IND_R, 64)
        km = 6371.0088 * 2 * np.arcsin(np.sqrt(np.sin(np.radians(plant.latitude - r.lat) / 2) ** 2 + np.cos(
            np.radians(r.lat)) * np.cos(np.radians(plant.latitude)) * np.sin(np.radians(plant.longitude - r.lon) / 2) ** 2))
        rows.append(dict(idx=i, near_road_m=rd.distance(o) if rd is not None else np.inf,
                         road_len_m=rd.intersection(o.buffer(LEN_R, 64)).length if rd is not None else 0.0,
                         ind_share=inn.intersection(disk).area / disk.area if inn is not None else 0.0,
                         plant_km=float(km.min()) if len(km) else np.inf))
    return pd.DataFrame(rows).set_index("idx")


def classify(sites: pd.DataFrame, metrics: bool = False) -> pd.DataFrame:
    """Adds `derived`, `class`, `class_source`. Sites need lat, lon, siting_class (declared or NaN). metrics=True also
    keeps the map metrics and the OSM layer key."""
    import geopandas as gpd
    from shapely.geometry import Point
    from shapely.strtree import STRtree

    import p1v2_fetch2 as f2
    need, layer = {}, {}
    for name in ("",) + f2.SETS:                                         # main cities, then the supplementary sets
        if name == "popfix":                     # repeats cities of the other sets; has no sites or OSM layer of its own
            continue
        with f2.use_set(name):
            if not f2.poly_path().exists():
                continue
            tag, rows = f2.geometry()
            for k, (g, _) in f2._osmt_need(rows).items():
                if (OSM / tag / f"{k}.parquet").exists():
                    need[k], layer[k] = g, OSM / tag / f"{k}.parquet"
    keys = list(need)
    tree = STRtree([need[k] for k in keys])
    where = {}
    for i, r in sites.iterrows():
        disk = f2._small_disc(r.lon, r.lat, 0.5)
        hit = [keys[j] for j in tree.query(Point(r.lon, r.lat)) if need[keys[j]].buffer(1e-5).contains(disk)]
        if hit:
            where.setdefault(hit[0], []).append(i)
    out = sites.copy()
    out["derived"] = pd.Series(np.nan, index=out.index, dtype=object)
    pl = plants()
    for k, idx in where.items():
        m = site_metrics(sites.loc[idx], gpd.read_parquet(layer[k]), pl)
        out.loc[m.index, "derived"] = [derive(*v) for v in m.to_numpy()]
        if metrics:
            out.loc[m.index, list(m.columns)] = m
            out.loc[m.index, "osm_key"] = k
    dec = out.siting_class.where(out.siting_class.isin(["traffic", "industrial", "background"]))
    out["class"] = dec.fillna(out.derived)
    out["class_source"] = np.where(dec.notna(), "declared", np.where(out.derived.notna(), "derived", "unknown"))
    return out


def d6(sites: pd.DataFrame, eligible, share_city: float = CITY_SHARE, share_net: float = NETWORK_SHARE) -> dict:
    """Apply D6 to the capped P1 panel. sites: city, network, class. eligible(truth_sites, input_sites) -> bool says
    whether a city still meets the P1 rule with those sites."""
    s = sites.copy()
    s["in_truth"] = ~s["class"].isin(["industrial", "traffic"])
    s["in_draws"] = s["class"] != "industrial"
    keep = {c: bool(eligible(g[g.in_truth], g[g.in_draws])) for c, g in s.groupby("city")}
    net = s.groupby("city").network.first()
    kept = [c for c, v in keep.items() if v]
    rc, rn = len(kept) / len(keep), net[kept].nunique() / net.nunique()
    return dict(cities=len(keep), cities_kept=len(kept), city_share=rc, networks=int(net.nunique()),
                networks_kept=int(net[kept].nunique()), network_share=rn, unknown_sites=int(s["class"].isna().sum()),
                primary="background" if rc >= share_city - 1e-9 and rn >= share_net - 1e-9 else "all_sites",
                kept=kept, sites=s)


def kappa(a: pd.Series, b: pd.Series) -> float:
    t = pd.crosstab(a, b)
    k = t.index.union(t.columns)
    t = t.reindex(index=k, columns=k, fill_value=0).to_numpy(float)
    n = t.sum()
    pe = (t.sum(0) * t.sum(1)).sum() / n ** 2
    return float((np.trace(t) / n - pe) / (1 - pe))


def main() -> int:
    argparse.ArgumentParser(description=__doc__).parse_known_args()
    import p1v2_loaders as pl
    s = pd.concat([pl.cached_sites(x) for x in ("aqs", "eea")], ignore_index=True)
    c = classify(s)
    c.to_csv(P1 / "cache" / "siting_check.csv", index=False)
    b = c[c.siting_class.isin(["traffic", "industrial", "background"]) & c.derived.notna()]
    print(f"{len(b):,} of {len(c):,} sites have a declared and a derived class")
    for src, g in b.groupby("src"):
        print(src, f"kappa {kappa(g.siting_class, g.derived):.2f}; traffic vs rest "
              f"{kappa(g.siting_class == 'traffic', g.derived == 'traffic'):.2f}")
        print(pd.crosstab(g.siting_class, g.derived).to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
