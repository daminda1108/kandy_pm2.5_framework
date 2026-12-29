"""p1v2_static.py -- the static inputs of the free estimate F1, one row per city (frozen plan 5.1, 10.3-10.5).

Every value comes from maps and national tables, never from a monitoring site: positions are the population-weighted
centroid, areas the urban-centre polygon + 2 km that also decides which sites belong to the city.

Readings where the plan is silent (docs/p1v2_loaders_ledger_2026-12-23.md section 11):
  * smoothing "at 2 km" = Gaussian with a 2 km standard deviation on 1 km cells; peaks more than 5 km apart, highest first;
  * major roads = motorway, trunk, primary, secondary, without link ramps; both carriageways of a divided road count;
  * closure: a direction counts if terrain within 20 km rises >= 200 m above the mean elevation within 500 m of the centroid;
  * categories are numbers (the estimate takes numbers only): Koeppen A-E = 1-5, World Bank income low-high = 1-4;
  * a cell of the 0.1 degree emission grid counts by the share of its area inside the polygon or the 100 km disc.

  python scripts/p1v2_static.py build [--allow-missing]   writes static/static_city.csv and static_city.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
REPO = Path(__file__).resolve().parents[1]
P1 = REPO / "data" / "processed" / "p1v2"
STATIC, DRV = P1 / "static", P1 / "drivers"
EDGAR = REPO / "data" / "external" / "edgar_v81"
OUT = STATIC / "static_city.csv"
COLS = ("edgar_pm25_density", "edgar_share_rco", "edgar_share_tro", "edgar_share_ene", "edgar_share_ind", "edgar_share_awb",
        "edgar_local_share", "uc_log_pop", "uc_area", "uc_built_share", "uc_built_per_inhab", "uc_polycentric", "pop_25km",
        "vnl_popw", "road_density_major", "relief_p95_p5", "closure", "dist_coast", "abs_lat", "koppen_main", "wb_income",
        "gdp_pc_ppp")
KNOWN_GAPS = {"gdp_pc_ppp": {"TW": "the World Bank series has no Taiwan"}}
MAJOR = ("motorway", "trunk", "primary", "secondary")
SECTORS = ("RCO", "TRO", "ENE", "IND", "AWB")
R_KM = 6371.0088
N_RAYS, RAY_KM, RISE_M, POP_KM, DISC_KM = 16, 20.0, 200.0, 25.0, 100.0


# ── geometry ──────────────────────────────────────────────────────────────────────────────────
def centroid(lat, lon, pop) -> tuple[float, float]:
    return float(np.average(lat, weights=pop)), float(np.average(lon, weights=pop))


def rays(lat: float, lon: float) -> list:
    """[(bearing, [[lon, lat] centre, [lon, lat] end])] for 16 directions of 20 km."""
    from pyproj import Geod
    b = np.arange(N_RAYS) * 360.0 / N_RAYS
    x, y, _ = Geod(ellps="WGS84").fwd([lon] * N_RAYS, [lat] * N_RAYS, b, [RAY_KM * 1000] * N_RAYS)
    return [(float(q), [[lon, lat], [float(u), float(v)]]) for q, u, v in zip(b, x, y)]


def closure(z_max, z0: float) -> float:
    """Share of the directions along which terrain rises >= 200 m above the centre."""
    z = np.asarray(z_max, float)
    if len(z) != N_RAYS or not np.isfinite(z0) or not np.isfinite(z).all():
        return np.nan
    return float((z - z0 >= RISE_M).mean())


def aeqd(lat: float, lon: float):
    from pyproj import Transformer
    return Transformer.from_crs(4326, f"+proj=aeqd +lat_0={lat} +lon_0={lon} +datum=WGS84", always_xy=True)


# ── population form ───────────────────────────────────────────────────────────────────────────
def polycentric(lat, lon, pop) -> int:
    return len(peaks(lat, lon, pop))


def peaks(lat, lon, pop) -> list:
    """Population-density peaks >= 10 % of the highest, more than 5 km apart (1 km cells, 2 km smoothing), highest first:
    (east, north) of the peak cell's centre in km from the population centroid."""
    from scipy.ndimage import gaussian_filter, maximum_filter
    la, lo = centroid(lat, lon, pop)
    x, y = aeqd(la, lo).transform(lon, lat)
    pad = 6
    i, j = (np.floor(np.asarray(a) / 1000).astype(int) for a in (y, x))
    i0, j0 = i.min() - pad, j.min() - pad
    i, j = i - i0, j - j0
    d = np.zeros((i.max() + pad + 1, j.max() + pad + 1))
    np.add.at(d, (i, j), pop)
    s = gaussian_filter(d, 2.0, mode="constant")
    r, c = np.nonzero((s == maximum_filter(s, 3)) & (s >= 0.1 * s.max()))
    keep = []
    for k in np.argsort(-s[r, c], kind="stable"):
        if all((r[k] - r[m]) ** 2 + (c[k] - c[m]) ** 2 > 25 for m in keep):
            keep.append(k)
    return [(float(c[k] + j0 + 0.5), float(r[k] + i0 + 0.5)) for k in keep]


# ── emissions ─────────────────────────────────────────────────────────────────────────────────
def edgar_grid(sector: str) -> np.ndarray:
    """Tonnes per 0.1 degree cell in 2022, row 0 = -89.95."""
    import netCDF4
    n = f"v8.1_FT2022_AP_PM2.5_2022_{sector}_emi"
    with zipfile.ZipFile(EDGAR / f"{n}_nc.zip") as z:
        d = netCDF4.Dataset("m", memory=z.read(f"{n}.nc"))
    v = d["emissions"]
    if v.units != "Tonnes" or abs(float(d["lat"][0]) + 89.95) > 1e-6 or abs(float(d["lon"][0]) + 179.95) > 1e-6:
        raise ValueError(f"{sector}: unexpected unit or grid")
    return np.ma.filled(v[:], 0.0).astype(float)


def cell_weights(inside, bounds, n: int):
    """(rows, cols, share of the cell inside) on the 0.1 degree grid, from n x n points per cell."""
    x0, y0, x1, y1 = bounds
    c = np.arange(np.floor((x0 + 180) * 10), np.floor((x1 + 180) * 10) + 1).astype(int)
    r = np.arange(np.floor((y0 + 90) * 10), np.floor((y1 + 90) * 10) + 1).astype(int)
    o = (np.arange(n) + 0.5) / n
    lon = ((c[:, None] + o) / 10 - 180).ravel()
    lat = ((r[:, None] + o) / 10 - 90).ravel()
    X, Y = np.meshgrid(lon, lat)
    f = inside(X, Y).reshape(len(r), n, len(c), n).mean((1, 3))
    i, j = np.nonzero(f)
    return r[i], c[j] % 3600, f[i, j]


def emissions(poly, lat: float, lon: float, area_km2: float, G: dict) -> dict:
    import shapely
    r, c, w = cell_weights(lambda x, y: shapely.contains_xy(poly, x, y), poly.bounds, 20)
    e = {k: float((g[r, c] * w).sum()) for k, g in G.items()}
    dy = DISC_KM / 111.0
    dx = dy / np.cos(np.radians(abs(lat) + dy))

    def disc(x, y):
        a = np.sin(np.radians(y - lat) / 2) ** 2 + np.cos(np.radians(lat)) * np.cos(np.radians(y)) * np.sin(np.radians(x - lon) / 2) ** 2
        return 2 * R_KM * np.arcsin(np.sqrt(a)) <= DISC_KM
    r, c, w = cell_weights(disc, (lon - dx, lat - dy, lon + dx, lat + dy), 5)
    e100 = float((G["TOTALS"][r, c] * w).sum())
    t = e["TOTALS"]
    return dict(edgar_pm25_density=t / area_km2, edgar_local_share=t / e100 if e100 else np.nan,
                **{f"edgar_share_{s.lower()}": e[s] / t if t else np.nan for s in SECTORS})


# ── roads and coast ───────────────────────────────────────────────────────────────────────────
def road_density(path: Path, poly, lat: float, lon: float, area_km2: float) -> float:
    """km of major road per km2 inside the polygon."""
    import geopandas as gpd
    import shapely
    d = gpd.read_parquet(path)
    g = d.geometry[(d.kind == "road") & d.highway.isin(MAJOR)].to_numpy()
    g = shapely.from_wkb(np.unique(shapely.to_wkb(shapely.normalize(g))))          # a road can sit in two request tiles
    shapely.prepare(poly)
    g = g[shapely.intersects(poly, g)]
    whole = shapely.covers(poly, g)
    g = np.concatenate([g[whole], shapely.intersection(g[~whole], poly)])
    if not len(g):
        return 0.0
    tr = aeqd(lat, lon)
    x = shapely.transform(g, lambda p: np.column_stack(tr.transform(p[:, 0], p[:, 1])))
    return float(shapely.length(x).sum() / 1000 / area_km2)


def unit(lat, lon) -> np.ndarray:
    a, o = np.radians(np.asarray(lat, float)), np.radians(np.asarray(lon, float))
    return np.column_stack([np.cos(a) * np.cos(o), np.cos(a) * np.sin(o), np.sin(a)])


def dist_coast(lat, lon) -> np.ndarray:
    """km from each point to the Natural Earth 10 m coastline (points every 0.01 degrees along it: error < 0.6 km)."""
    import geopandas as gpd
    import shapely
    from scipy.spatial import cKDTree
    g = gpd.read_file(STATIC / "natural_earth" / "ne_10m_coastline.shp").geometry.to_numpy()
    p = shapely.get_coordinates(shapely.segmentize(g, 0.01))
    d, _ = cKDTree(unit(p[:, 1], p[:, 0])).query(unit(lat, lon))
    return 2 * R_KM * np.arcsin(d / 2)


# ── tables ────────────────────────────────────────────────────────────────────────────────────
def exported(name: str, required: bool = True) -> pd.DataFrame:
    """The static export of one item over the sets; `popfix` rows replace the others (Amendment 5, H3)."""
    import p1v2_fetch2 as f2
    if name in f2.POPFIX_ITEMS:                        # a missing correction would leave water counted as people, unseen
        p, f = P1 / "candidate_centres_popfix.csv", DRV / "ucdb_popfix" / name / "raw" / "static.csv"
        want = set(pd.read_csv(p, dtype={"cand_id": str}).cand_id) if p.exists() else None
        got = set(pd.read_csv(f, dtype={"cand_id": str}).cand_id) if f.exists() else set()
        if want is None or want - got:
            raise FileNotFoundError(f"{name}: the coastal correction " + ("list is missing" if want is None else f"lacks {len(want - got)} cities"))
    parts = [pd.read_csv(f) for s in ("ucdb", "ucdb_add13", "ucdb_popfix") if (f := DRV / s / name / "raw" / "static.csv").exists()]
    if not parts:
        if required:
            raise FileNotFoundError(f"no static export of {name}")
        return pd.DataFrame(columns=["cand_id"])
    keys = ["cand_id"] + [k for k in ("zone", "what", "bearing") if k in parts[0]]
    return pd.concat(parts).drop_duplicates(keys, keep="last")


def gdp_2023() -> dict:
    J = json.loads((P1 / "raw" / "worldbank" / "NY.GDP.PCAP.PP.KD.json").read_text(encoding="utf-8"))
    recs = J[1] if isinstance(J, list) and len(J) == 2 and isinstance(J[1], list) else J
    return {r["country"]["id"]: r["value"] for r in recs if r["date"] == "2023" and r["value"] is not None}


def terrain_pop(T: pd.DataFrame) -> pd.DataFrame:
    """cand_id -> closure, pop_25km from the night item `terrain_pop` (rows: ray x 16, centre, pop25)."""
    out = {}
    for c, g in T.groupby("cand_id"):
        v = {w: x.sort_values("bearing").v.to_numpy() for w, x in g.groupby("what")}
        out[c] = dict(closure=closure(v.get("ray", []), float(v["centre"][0]) if "centre" in v else np.nan),
                      pop_25km=float(v["pop25"][0]) if "pop25" in v else np.nan)
    return pd.DataFrame.from_dict(out, orient="index", columns=["closure", "pop_25km"])


def one_city(city: str, path: Path, poly, iso: str, G: dict, B, D, V) -> dict:
    import p1v2_truth as tr
    lat, lon, pop = tr.load_grid(path, poly)
    la, lo = centroid(lat, lon, pop)
    c = path.stem
    b, v = B.loc[c], V.loc[c]
    area = b.area_2025 / 1e6
    return dict(city=city, cand_id=c, iso=iso, lat_popw=la, lon_popw=lo, gee_pop=b.pop_2025, uc_log_pop=np.log(pop.sum()),
                uc_area=area, uc_built_share=b.built_2025 / b.area_2025, uc_built_per_inhab=b.built_2025 / pop.sum(),
                uc_polycentric=polycentric(lat, lon, pop), vnl_popw=v.average_masked_ws / v.w, relief_p95_p5=D.p95[c] - D.p5[c],
                abs_lat=abs(la), road_density_major=road_density(
                    STATIC / "osm_targeted" / path.parent.name / f"{c}.parquet", poly, la, lo, area),
                **emissions(poly, la, lo, area, G))


def build(allow_missing: bool = False, cities=None) -> pd.DataFrame:
    import p1v2_assign as asg
    import p1v2_truth as tr
    T = exported("terrain_pop", required=not allow_missing)
    B, V = exported("ghs_built").set_index("cand_id"), exported("viirs").set_index("cand_id")
    D = exported("dem").query("zone == 'uc+10km'").set_index("cand_id")
    iso = pd.concat([pd.read_csv(P1 / f"candidate_centres{s}.csv", keep_default_na=False) for s in ("", "_add13")]).set_index("cand_id").iso
    G = {s: edgar_grid(s) for s in ("TOTALS",) + SECTORS}
    grids = tr.grids()
    S = pd.DataFrame([one_city(c, *grids[c], iso[grids[c][0].stem], G, B, D, V) for c in (cities or sorted(grids))])
    S["dist_coast"] = dist_coast(S.lat_popw, S.lon_popw)
    S["koppen_main"] = [np.nan if k is None else "ABCDE".index(k) + 1 for k in asg.koppen(S.lat_popw, S.lon_popw)]
    inc = {"Low income": 1, "Lower middle income": 2, "Upper middle income": 3, "High income": 4}
    S["wb_income"] = S.iso.map(asg.world_bank().income.map(inc))
    S["gdp_pc_ppp"] = S.iso.map(gdp_2023())
    S = S.join(terrain_pop(T), on="cand_id")
    check(S, {"closure", "pop_25km"} if allow_missing else set())
    return S[["city", "cand_id", "iso", "lat_popw", "lon_popw", "gee_pop", *COLS]]


def check(S: pd.DataFrame, waived=frozenset()) -> None:
    """Every column present and filled, except declared gaps; values inside their possible range."""
    import p1v2_free as fr
    fr.require_covers(S.columns, features=COLS)
    fr.assert_admissible(COLS)
    bad = []
    for c in set(COLS) - set(waived):
        m = S[c].isna() & ~S.iso.isin(KNOWN_GAPS.get(c, {}))
        if m.any():
            bad.append(f"{c}: missing for {S.city[m].tolist()[:5]} ({int(m.sum())})")
    for c in [c for c in COLS if "share" in c or c == "closure"]:
        if ((S[c] < 0) | (S[c] > 1 + 1e-6)).any():
            bad.append(f"{c} outside 0-1")
    if (S[[f"edgar_share_{s.lower()}" for s in SECTORS]].sum(axis=1) > 1 + 1e-3).any():
        bad.append("emission sector shares add up to more than 1")
    r = np.exp(S.uc_log_pop) / S.gee_pop
    if (abs(r - 1) > 0.05).any():
        bad.append(f"population differs from the Earth Engine sum by > 5 %: {S.city[abs(r - 1) > 0.05].tolist()[:8]}")
    if S.city.duplicated().any():
        bad.append("a city appears twice")
    if bad:
        raise ValueError("; ".join(bad))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build"])
    ap.add_argument("--allow-missing", action="store_true", help="trial table without closure and pop_25km")
    a = ap.parse_args()
    S = build(a.allow_missing)
    out = OUT.with_name("static_city_trial.csv") if a.allow_missing else OUT
    for p, txt in ((out, S.to_csv(index=False, lineterminator="\n")),
                   (out.with_suffix(".json"), json.dumps(dict(cities=len(S), known_gaps=KNOWN_GAPS, missing={
                       c: int(S[c].isna().sum()) for c in COLS if S[c].isna().any()}), indent=1))):
        t = p.with_name(p.name + ".tmp")
        t.write_text(txt, encoding="utf-8", newline="\n")
        os.replace(t, p)
    print(S[list(COLS)].describe().T[["count", "min", "50%", "max"]].to_string(float_format=lambda x: f"{x:.4g}"))
    print(f"{len(S)} cities -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
