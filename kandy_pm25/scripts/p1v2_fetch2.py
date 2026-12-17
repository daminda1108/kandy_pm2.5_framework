"""p1v2_fetch2.py -- the remaining Paper 1 v2 acquisitions (docs/p1v2_plan/13_downloads.csv; plan 12_INTEGRATED_PLAN_v2.md).

Companion to p1v2_fetch.py (station feeds; NOT edited here). Same contract: every unit is written atomically (temp file +
os.replace), an existing output means the unit is done, `night_guard.check()` runs before each unit (exit 75 when the
night window closes), a source that fails is logged and left PENDING without blocking the others, and --dry-run touches
only metadata (HEAD, catalogue, Earth Engine asset info, CDS/ADS cost estimates). It writes nothing in a dry run.

  python scripts/p1v2_fetch2.py [--dry-run] ITEM          (ITEM list: `python scripts/p1v2_fetch2.py -h`; `all` = ORDER)

Geometry (gee items). Until the GHS-UCDB R2024A polygons are local, every candidate centre in candidate_centres.csv is a
disc of BUFFER_KM = 10 km (tag `buf10`). Once `ucdb` has run, each centre takes the UCDB polygon that contains it (else
the nearest within 5 km) plus a 2 km buffer (plan §11 "UCDB R2024A + 2 km buffer"; tag `ucdb`); centres with no UC keep
the disc and are flagged. Outputs live under drivers/<tag>/, so a buffer-era result is never mixed with a UCDB result.

Earth Engine series are POPULATION-WEIGHTED over the polygon (GHS-POP R2023A epoch 2025 as weight, reduced at 1 km;
sums of value x pop and of pop are exported, the ratio is taken locally) and exported in UTC, one Drive table per
calendar month (gotchas #44/#110: monthly chunks; edges are first-of-month to first-of-next-month, gotcha #98).
`aggregate` then converts them to LOCAL days (timezonefinder at the centre, DST-aware) -> drivers/<tag>/<src>_daily.parquet.

Exit: 0 = everything done or deliberately skipped; 75 = window closed with work left; 3 = work left (resume next night).
"""
from __future__ import annotations

import argparse
import gzip
import io
import json
import os
import re
import shutil
import sys
import time
import zipfile
from pathlib import Path

import pandas as pd
import requests

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "scripts"))
import night_guard                                                     # noqa: E402

P1 = REPO / "data" / "processed" / "p1v2"
RAW = P1 / "raw"
STATIC = P1 / "static"
DRV = P1 / "drivers"
OSM_DIR = REPO / "data" / "external" / "osm_extracts"
EDGAR_LOCAL = REPO / "data" / "external" / "edgar_v81"
API_TXT = REPO.parent / "API.txt"
UA = "kandy-pm25-research/1.0 (+https://github.com/daminda1108/kandy_pm25_model)"
W0, W1 = pd.Timestamp("2023-07-01"), pd.Timestamp("2026-06-30")
YEARS = list(range(W0.year, W1.year + 1))
# UTC months exported: one month either side of the window so every LOCAL day (UTC-12..+14) and the 30-day trailing
# CAMS means at the burn-in start are complete.
MONTHS = pd.period_range("2023-06", "2026-07", freq="M")
MARGIN_S = 900
TIMEOUT = 120
BUFFER_KM = 10.0            # stated fallback buffer around a candidate centre until UCDB polygons exist
UC_BUFFER_KM = 2.0          # plan §11
GEE_PROJECT = "kandypinn"
GEE_FOLDER = "P1V2_DRIVERS"
GEE_SCALE = 1000            # m, scale at which population weights are applied
POLL_S = 120

DONE, SKIPPED, PENDING = "done", "skipped", "pending"
S = requests.Session()
S.headers.update({"User-Agent": UA})


# ── helpers (same patterns as p1v2_fetch.py) ───────────────────────────────────────────────────
def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def guard() -> None:
    night_guard.check(MARGIN_S)


def write_bytes(dest: Path, data: bytes) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".part")
    tmp.write_bytes(data)
    os.replace(tmp, dest)


def write_df(dest: Path, df: pd.DataFrame) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".part")
    if dest.suffix == ".parquet":
        df.to_parquet(tmp, index=False)
    else:
        df.to_csv(tmp, index=False)
    os.replace(tmp, dest)


def read_json(p: Path, default):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def write_json(p: Path, obj) -> None:
    write_bytes(p, json.dumps(obj, indent=1, default=str).encode())


def download(url: str, dest: Path, tries: int = 4, **kw) -> int:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".part")
    for k in range(tries):
        try:
            with S.get(url, stream=True, timeout=TIMEOUT, **kw) as r:
                r.raise_for_status()
                n = 0
                with open(tmp, "wb") as f:
                    for b in r.iter_content(1 << 20):
                        f.write(b)
                        n += len(b)
            os.replace(tmp, dest)
            return n
        except Exception as e:                                           # noqa: BLE001
            if k == tries - 1:
                raise
            log(f"    retry {k + 1}: {type(e).__name__}: {str(e)[:100]}")
            time.sleep(min(60, 5 * 2 ** k))
    return 0


def head(url: str, **kw) -> tuple[int, int | None]:
    """HEAD; servers that refuse HEAD get a 1-byte ranged GET (still metadata only)."""
    try:
        r = S.head(url, timeout=60, allow_redirects=True, **kw)
        if r.status_code in (403, 405, 501):
            r = S.get(url, timeout=60, headers={"Range": "bytes=0-0"}, stream=True, **kw)
            r.close()
            cr = r.headers.get("Content-Range", "")
            n = cr.rsplit("/", 1)[-1] if "/" in cr else r.headers.get("Content-Length")
            return (200 if r.status_code == 206 else r.status_code), int(n) if n and n.isdigit() else None
        n = r.headers.get("Content-Length")
        return r.status_code, int(n) if n and n.isdigit() else None
    except Exception as e:                                               # noqa: BLE001
        log(f"    HEAD failed {url}: {type(e).__name__}")
        return 0, None


def mb(n) -> str:
    return "?" if n is None else f"{n / 1e6:.1f} MB"


SIZES: dict[str, float] = {}                 # item -> bytes estimated in the dry run


def note_size(item: str, n) -> None:
    if n:
        SIZES[item] = SIZES.get(item, 0) + n


def simple_files(item: str, units: list[tuple[str, Path]], dry: bool) -> str:
    """Plain URL -> file units."""
    status = DONE
    for url, dest in units:
        if dest.exists():
            log(f"  {item} {dest.name}: cached")
            continue
        if dry:
            code, n = head(url)
            note_size(item, n)
            log(f"  {item} {dest.name}: HEAD {code} {mb(n)}  {url}")
            if code != 200:
                status = PENDING
            continue
        guard()
        try:
            log(f"  {item} {dest.name}: {mb(download(url, dest))}")
        except Exception as e:                                           # noqa: BLE001
            log(f"  {item} {dest.name}: FAILED {type(e).__name__}: {str(e)[:120]} (pending)")
            status = PENDING
    return status


def api_key(name: str) -> str | None:
    """Read NAME=<value> from the environment or API.txt. The value is never printed."""
    if os.environ.get(name):
        return os.environ[name].strip()
    if API_TXT.exists():
        for line in API_TXT.read_text(encoding="utf-8", errors="replace").splitlines():
            m = re.match(rf"\s*{name}\s*[=:]\s*(\S+)", line)
            if m:
                return m.group(1)
    return None


# ── geometry ──────────────────────────────────────────────────────────────────────────────────
def centres() -> pd.DataFrame:
    return pd.read_csv(P1 / "candidate_centres.csv")


def ucdb_gpkg() -> Path | None:
    g = sorted((RAW / "ucdb").glob("**/*.gpkg"))
    return g[0] if g else None


_GEOM: dict = {}


def geometry() -> tuple[str, list[dict]]:
    """(tag, [{cand_id, lon, lat, geom (GeoJSON, EPSG:4326), geom_src}]); cached per process and per polygon state."""
    key = (STATIC / "uc_polygons.geojson").exists() or ucdb_gpkg() is not None
    if key not in _GEOM:
        _GEOM[key] = _geometry()
    return _GEOM[key]


def _geometry() -> tuple[str, list[dict]]:
    C = centres()
    poly = STATIC / "uc_polygons.geojson"
    if ucdb_gpkg() is not None and not poly.exists():
        build_uc_polygons()
    if poly.exists():
        fc = json.loads(poly.read_text(encoding="utf-8"))
        return "ucdb", [dict(f["properties"], geom=f["geometry"]) for f in fc["features"]]
    from shapely.geometry import Point, mapping
    out = []
    for r in C.itertuples():
        out.append(dict(cand_id=r.cand_id, lon=float(r.lon), lat=float(r.lat), geom_src=f"centre+{BUFFER_KM:g}km",
                        geom=mapping(_disc(r.lon, r.lat, BUFFER_KM))))
    return f"buf{BUFFER_KM:g}", out


def _disc(lon, lat, km):
    """Geodesic-ish disc: buffer in a local azimuthal-equidistant projection, back to lon/lat."""
    from pyproj import Transformer
    from shapely.geometry import Point
    from shapely.ops import transform
    aeqd = f"+proj=aeqd +lat_0={lat} +lon_0={lon} +units=m"
    fwd = Transformer.from_crs("EPSG:4326", aeqd, always_xy=True).transform
    inv = Transformer.from_crs(aeqd, "EPSG:4326", always_xy=True).transform
    return transform(inv, transform(fwd, Point(lon, lat)).buffer(km * 1000, 64))


def build_uc_polygons() -> None:
    """Match each candidate centre to its GHS-UCDB R2024A polygon (+2 km), write static/uc_polygons.geojson."""
    import geopandas as gpd
    import pyogrio
    gp = ucdb_gpkg()
    layers = pyogrio.list_layers(gp)
    lay = next((l for l, t in layers if t and "Polygon" in str(t)), layers[0][0])
    U = gpd.read_file(gp, layer=lay).to_crs(4326)
    idcol = next((c for c in U.columns if re.match(r"ID_UC_G0|ID_HDC_G0|ID_UC", c, re.I)), U.columns[0])
    C = centres()
    P = gpd.GeoDataFrame(C, geometry=gpd.points_from_xy(C.lon, C.lat), crs=4326)
    J = gpd.sjoin(P, U[[idcol, "geometry"]], how="left", predicate="within")
    J = J[~J.index.duplicated()]
    feats = []
    from shapely.geometry import mapping
    for i, r in J.iterrows():
        uc = r.get(idcol)
        g, src = None, None
        if pd.notna(uc):
            g, src = U.loc[U[idcol] == uc].geometry.iloc[0], "ucdb_r2024a+2km"
        else:                                                            # nearest UC within 5 km
            pt = gpd.GeoSeries([r.geometry], crs=4326)
            utm = pt.estimate_utm_crs()
            near = U.cx[r.lon - 0.2:r.lon + 0.2, r.lat - 0.2:r.lat + 0.2]
            if len(near):
                d = near.to_crs(utm).distance(pt.to_crs(utm).iloc[0])
                k = int(d.values.argmin())
                if d.iloc[k] <= 5000:
                    g, src, uc = near.geometry.iloc[k], "ucdb_r2024a_nearest+2km", near[idcol].iloc[k]
        if g is None:
            g, src = _disc(r.lon, r.lat, BUFFER_KM), f"no_uc:centre+{BUFFER_KM:g}km"
        else:
            s = gpd.GeoSeries([g], crs=4326)
            utm = s.estimate_utm_crs()
            g = s.to_crs(utm).buffer(UC_BUFFER_KM * 1000).simplify(100).to_crs(4326).iloc[0]
        feats.append(dict(type="Feature", geometry=mapping(g),
                          properties=dict(cand_id=r.cand_id, lon=float(r.lon), lat=float(r.lat),
                                          uc_id=None if pd.isna(uc) else str(uc), geom_src=src)))
    write_bytes(STATIC / "uc_polygons.geojson", json.dumps(dict(type="FeatureCollection", features=feats)).encode())
    n = sum(f["properties"]["geom_src"].startswith("ucdb") for f in feats)
    log(f"  uc_polygons: {n}/{len(feats)} centres matched to a UCDB polygon (layer {lay}); rest keep the "
        f"{BUFFER_KM:g} km disc")


def regional_boxes() -> pd.DataFrame:
    """Regional request boxes for CDS/ADS (fire within 300 km, 850 hPa regimes): centres grouped on a 20-degree grid,
    each box = members' extent +3 degrees (> 300 km), snapped to 0.25 degrees."""
    import numpy as np
    C = centres()
    C["g"] = (np.floor(C.lat / 20).astype(int).astype(str) + "_" + np.floor(C.lon / 20).astype(int).astype(str))
    rows = []
    for g, d in C.groupby("g"):
        snap = lambda v, f: float(f(v * 4) / 4)                         # noqa: E731
        rows.append(dict(box=f"b{g}".replace("-", "m"), n=len(d),
                         north=min(90, snap(d.lat.max() + 3, np.ceil)), south=max(-90, snap(d.lat.min() - 3, np.floor)),
                         west=max(-180, snap(d.lon.min() - 3, np.floor)), east=min(180, snap(d.lon.max() + 3, np.ceil))))
    return pd.DataFrame(rows)


# ── Earth Engine ──────────────────────────────────────────────────────────────────────────────
_EE = None


def ee_init():
    global _EE
    if _EE is None:
        import warnings
        warnings.filterwarnings("ignore")
        import ee
        ee.Initialize(project=GEE_PROJECT)
        _EE = ee
    return _EE


def ee_polys(rows):
    ee = ee_init()
    return ee.FeatureCollection([ee.Feature(ee.Geometry(r["geom"], None, False), {"cand_id": r["cand_id"]})
                                 for r in rows])


def ee_points(rows):
    ee = ee_init()
    return ee.FeatureCollection([ee.Feature(ee.Geometry.Point([r["lon"], r["lat"]]), {"cand_id": r["cand_id"]})
                                 for r in rows])


def ee_pop():
    ee = ee_init()
    return (ee.ImageCollection("JRC/GHSL/P2023A/GHS_POP").filterDate("2025-01-01", "2026-01-01").first()
            .select("population_count").rename("w"))


def popweighted(img, bands, polys, valid_band=None):
    """Per polygon: sum(v*pop) per band and sum(pop) over pixels where the value exists. Weighted mean = ratio."""
    ee = ee_init()
    v = img.select(bands)
    w = ee_pop()
    if valid_band is not None:
        w = w.updateMask(img.select(valid_band).mask())
    x = v.multiply(w).rename([f"{b}_ws" for b in bands]).addBands(w)
    fc = x.reduceRegions(collection=polys, reducer=ee.Reducer.sum(), scale=GEE_SCALE, tileScale=4)
    t = img.get("system:time_start")
    return fc.map(lambda f: ee.Feature(None, f.toDictionary()).set("t_ms", t))


def drive_service():
    from download_gee_drive_outputs import _get_drive_service
    return _get_drive_service()


DRIVE_MIN_FREE_GB = 3.0


def drive_free_gb() -> float | None:
    try:
        q = drive_service().about().get(fields="storageQuota").execute()["storageQuota"]
        if "limit" not in q:
            return None
        return (int(q["limit"]) - int(q["usage"])) / 1e9
    except Exception:                                                    # noqa: BLE001
        return None


def drive_files(prefix: str) -> dict[str, str]:
    from download_gee_drive_outputs import _find_folder_ids, _list_files
    svc = drive_service()
    out = {}
    for fid in _find_folder_ids(svc, GEE_FOLDER):
        for f in _list_files(svc, fid, [".csv"]):
            if f["name"].startswith(prefix):
                out.setdefault(f["name"].rsplit(".", 1)[0], f["id"])   # first copy wins (gotcha #64)
    return out


class GeeTable:
    """One Drive table per unit (a month, or 'static'); state in <dir>/tasks.json; output <dir>/raw/<unit>.csv."""

    def __init__(self, name: str, units: list[str], build, tag: str):
        self.name, self.units, self.build, self.tag = name, units, build, tag
        self.dir = DRV / tag / name
        self.state_f = self.dir / "tasks.json"

    def out(self, u):
        return self.dir / "raw" / f"{u}.csv"

    def prefix(self, u):
        return f"p1v2_{self.name}_{self.tag}_{u}"

    def selectors(self, fc):
        """All property names of the first feature except system:index (and no .geo: features carry no geometry)."""
        names = ee_init().Feature(fc.first()).propertyNames().getInfo()
        return [x for x in names if not x.startswith("system:")]

    def todo(self):
        return [u for u in self.units if not self.out(u).exists()]

    def run(self, dry: bool, max_submit: int = 40) -> str:
        """Submit / poll / download. Free Drive space is checked before submitting (exports are kept small: no
        system:index or geometry column), and an export is moved to the Drive TRASH (reversible) once its local copy
        has parsed."""
        todo = self.todo()
        st = read_json(self.state_f, {})
        log(f"  {self.name} [{self.tag}]: {len(self.units)} units, {len(self.units) - len(todo)} done, {len(todo)} left; "
            f"{sum(1 for u in todo if u in st)} tasks already submitted")
        if dry or not todo:
            return DONE
        ee = ee_init()
        ids = [st[u]["task"] for u in todo if u in st]
        status = {}
        for i in range(0, len(ids), 50):
            for s in ee.data.getTaskStatus(ids[i:i + 50]):
                status[s["id"]] = s
        ready = []
        for u in todo:
            s = status.get(st.get(u, {}).get("task"))
            if s is None:
                continue
            if s["state"] == "COMPLETED":
                ready.append(u)
            elif s["state"] in ("FAILED", "CANCELLED"):
                log(f"  {self.name} {u}: task {s['state']}: {s.get('error_message', '')[:160]} (resubmitting)")
                st.pop(u)
        if ready:
            files = drive_files(f"p1v2_{self.name}_{self.tag}_")
            svc = drive_service()
            for u in ready:
                fid = files.get(self.prefix(u))
                if not fid:
                    continue
                guard()
                data = svc.files().get_media(fileId=fid).execute()
                pd.read_csv(io.BytesIO(data), nrows=5)                   # must parse before it lands
                write_bytes(self.out(u), data)
                log(f"  {self.name} {u}: {mb(len(data))}")
                try:
                    svc.files().update(fileId=fid, body={"trashed": True}).execute()
                except Exception as e:                                   # noqa: BLE001
                    log(f"  {self.name} {u}: could not move the Drive copy to trash ({type(e).__name__})")
        n = 0
        free = drive_free_gb()
        if free is not None and free < DRIVE_MIN_FREE_GB:
            log(f"  {self.name}: Drive has {free:.1f} GB free (< {DRIVE_MIN_FREE_GB} GB); no new exports this run. "
                "User action if this persists: empty the Drive trash (finished exports are moved there).")
            max_submit = 0
        for u in self.todo():
            if u in st or n >= max_submit:
                continue
            guard()
            fc = self.build(u)
            task = ee.batch.Export.table.toDrive(collection=fc, description=self.prefix(u)[:100], folder=GEE_FOLDER,
                                                 fileNamePrefix=self.prefix(u), fileFormat="CSV",
                                                 selectors=self.selectors(fc))
            task.start()
            st[u] = {"task": task.id, "submitted": time.strftime("%Y-%m-%d %H:%M:%S")}
            write_json(self.state_f, st)
            n += 1
        if n:
            log(f"  {self.name}: submitted {n} export tasks")
        write_json(self.state_f, st)
        return DONE if not self.todo() else PENDING


def month_units():
    return [p.strftime("%Y%m") for p in MONTHS]


def month_range(u):
    ee = ee_init()
    p = pd.Period(u, "M")
    return ee.Date(p.start_time.strftime("%Y-%m-%d")), ee.Date((p + 1).start_time.strftime("%Y-%m-%d"))


def check_ic(asset, bands, first, last, dry_label):
    """Dry-run check: asset exists, bands exist, images at the first and last required dates."""
    ee = ee_init()
    c = ee.ImageCollection(asset)
    d0 = pd.Timestamp(first); d1 = pd.Timestamp(last)
    info = ee.Dictionary({
        "b": c.filterDate(d0.strftime("%Y-%m-%d"), (d0 + pd.Timedelta(days=2)).strftime("%Y-%m-%d")).first().bandNames(),
        "n0": c.filterDate(d0.strftime("%Y-%m-%d"), (d0 + pd.Timedelta(days=2)).strftime("%Y-%m-%d")).size(),
        "n1": c.filterDate((d1 - pd.Timedelta(days=2)).strftime("%Y-%m-%d"), d1.strftime("%Y-%m-%d")).size()}).getInfo()
    miss = [b for b in bands if b not in info["b"]]
    log(f"  {dry_label}: {asset} images at start {info['n0']}, at end {info['n1']}; bands missing {miss or 'none'}")
    return not miss and info["n0"] > 0 and info["n1"] > 0


def gee_series(name, asset, bands, build, dry, rows_per_unit, first=None, last=None, units=None):
    tag, rows = geometry()
    units = units or month_units()
    if dry:
        ok = check_ic(asset, bands, first or MONTHS[0].start_time, last or (MONTHS[-1] + 1).start_time, name)
        cols = 2 * len(bands) + 3
        note_size(name, len(GeeTable(name, units, None, tag).todo()) * rows_per_unit * len(rows) * cols * 11)
        log(f"  {name}: geometry {tag} ({len(rows)} centres); {len(units)} monthly Drive exports; "
            f"~{rows_per_unit * len(rows):,} rows each")
        if not ok:
            log(f"  {name}: asset check FAILED (see above)")
            return PENDING
    polys = None

    def b(u):
        nonlocal polys
        if polys is None:
            polys = ee_polys(rows)
        return build(u, polys, rows)
    return GeeTable(name, units, b, tag).run(dry)


# CAMS NRT ─────────────────────────────────────────────────────────────────────────────────────
CAMS_BANDS = ["particulate_matter_d_less_than_25_um_surface", "particulate_matter_d_less_than_10_um_surface",
              "particulate_matter_d_less_than_1_um_surface", "total_aerosol_optical_depth_at_550nm_surface",
              "dust_aerosol_optical_depth_at_550nm_surface", "organic_matter_aerosol_optical_depth_at_550nm_surface",
              "black_carbon_aerosol_optical_depth_at_550nm_surface", "sulphate_aerosol_optical_depth_at_550nm_surface",
              "sea_salt_aerosol_optical_depth_at_550nm_surface",
              # GRIB 210250 / 210251 = nitrate / ammonium AOD550 [verify against the ECMWF parameter DB]
              "var98-0-210-250_surface", "var98-0-210-251_surface"]


def cams_nrt(dry):
    """ECMWF/CAMS/NRT on GEE is 3-hourly: steps 0,3,6,9 of the 00 and 12 UTC runs = the most recent run for every
    valid time (plan §5.1 F0 'leads 0-11'). Polygon population-weighted + a centroid sample (F0 centroid sensitivity)."""
    ee = None

    def build(u, polys, rows):
        ee = ee_init()
        a, b = month_range(u)
        col = (ee.ImageCollection("ECMWF/CAMS/NRT").filterDate(a, b).filter(ee.Filter.lt("model_forecast_hour", 12))
               .select(CAMS_BANDS))
        pts = ee_points(rows)

        def one(img):
            f1 = popweighted(img, CAMS_BANDS, polys)
            f2 = img.reduceRegions(collection=pts, reducer=ee.Reducer.first(), scale=44528)
            f2 = f2.map(lambda f: ee.Feature(None, f.toDictionary()).set("kind", "centroid"))
            meta = {"t_ms": img.get("system:time_start"), "init": img.get("model_initialization_datetime"),
                    "fh": img.get("model_forecast_hour")}
            return f1.map(lambda f: f.set(meta).set("kind", "uc")).merge(f2.map(lambda f: f.set(meta)))
        return col.map(one).flatten()
    return gee_series("cams_nrt", "ECMWF/CAMS/NRT", CAMS_BANDS, build, dry, rows_per_unit=31 * 8 * 2)


ERA5_BANDS = ["boundary_layer_height", "temperature_2m", "dewpoint_temperature_2m", "u_component_of_wind_10m",
              "v_component_of_wind_10m", "total_precipitation", "surface_solar_radiation_downwards",
              "mean_sea_level_pressure"]


def era5(dry):
    """ECMWF/ERA5/HOURLY (total_precipitation is per hour here, unlike ERA5-Land: gotcha #60)."""
    def build(u, polys, rows):
        ee = ee_init()
        a, b = month_range(u)
        col = ee.ImageCollection("ECMWF/ERA5/HOURLY").filterDate(a, b).select(ERA5_BANDS)
        return col.map(lambda img: popweighted(img, ERA5_BANDS, polys)).flatten()
    return gee_series("era5", "ECMWF/ERA5/HOURLY", ERA5_BANDS, build, dry, rows_per_unit=31 * 24)


def imerg(dry):
    """GPM IMERG V07 'precipitation' is a RATE (mm/h) on 30-min steps; hourly mm = mean of the two (gotcha #63)."""
    bands = ["precipitation"]

    def build(u, polys, rows):
        ee = ee_init()
        a, b = month_range(u)
        col = ee.ImageCollection("NASA/GPM_L3/IMERG_V07").filterDate(a, b).select(bands)
        return col.map(lambda img: popweighted(img, bands, polys, valid_band="precipitation")).flatten()
    return gee_series("imerg", "NASA/GPM_L3/IMERG_V07", bands, build, dry, rows_per_unit=31 * 48)


MERRA_BANDS = ["TOTEXTTAU", "DUEXTTAU", "OCEXTTAU", "BCEXTTAU", "SUEXTTAU", "SSEXTTAU", "DUSMASS25", "SO4SMASS"]


def merra2(dry):
    """M2T1NXAER is hosted on GEE (NASA/GSFC/MERRA/aer/2, checked 2026-12-17, through 2026-12): no Earthdata login."""
    def build(u, polys, rows):
        ee = ee_init()
        a, b = month_range(u)
        col = ee.ImageCollection("NASA/GSFC/MERRA/aer/2").filterDate(a, b).select(MERRA_BANDS)
        return col.map(lambda img: popweighted(img, MERRA_BANDS, polys)).flatten()
    return gee_series("merra2", "NASA/GSFC/MERRA/aer/2", MERRA_BANDS, build, dry, rows_per_unit=31 * 24)


def maiac(dry):
    """MCD19A2 granules -> one daily mean image (Terra+Aqua, QA bits 8-11 == 0 'best' [verify mask choice]); exports
    population-weighted AOD over valid pixels, the population share with a valid retrieval (the R17 'CAMS
    observability' input) and the valid area share."""
    def build(u, polys, rows):
        ee = ee_init()
        a, b = month_range(u)
        p = pd.Period(u, "M")
        days = ee.List([d.strftime("%Y-%m-%d") for d in pd.date_range(p.start_time, p.end_time.normalize())])
        gran = ee.ImageCollection("MODIS/061/MCD19A2_GRANULES").filterDate(a, b).filterBounds(polys.geometry())
        pop = ee_pop()

        def day(d):
            d = ee.Date(d)
            g = gran.filterDate(d, d.advance(1, "day")).map(
                lambda i: i.select("Optical_Depth_055").multiply(0.001)
                .updateMask(i.select("AOD_QA").rightShift(8).bitwiseAnd(15).eq(0)))
            aod = ee.Image(ee.Algorithms.If(g.size().gt(0), g.mean(), ee.Image.constant(0).updateMask(0)))\
                .rename("aod").set("system:time_start", d.millis())
            valid = aod.mask().gt(0).unmask(0).rename("valid")
            x = (aod.multiply(pop).rename("aod_ws").addBands(pop.updateMask(aod.mask()).rename("w_valid"))
                 .addBands(pop.rename("w_all")).addBands(valid.rename("n_valid")).addBands(ee.Image(1).rename("n_all")))
            fc = x.reduceRegions(collection=polys, reducer=ee.Reducer.sum(), scale=GEE_SCALE, tileScale=4)
            return fc.map(lambda f: ee.Feature(None, f.toDictionary()).set("t_ms", d.millis()))
        return ee.FeatureCollection(days.map(day)).flatten()
    return gee_series("maiac", "MODIS/061/MCD19A2_GRANULES", ["Optical_Depth_055", "AOD_QA"], build, dry,
                      rows_per_unit=31)


V2_START = pd.Timestamp("2025-08-05")      # first v2 analysis image 2025-08-04T09 UTC (checked 2026-12-17)


def geoscf(dry):
    """GEOS-CF (F1+ sensitivity only): v1 replay tavg1hr through 2026-01-02, then v2 analysis tavg1hr. Bands are
    the PM2.5 columns present in each version (matched by name)."""
    v1u = [u for u in month_units() if u <= "202601"]
    v2u = [u for u in month_units() if u >= "202508"]               # overlap months give a v1/v2 bridge
    res = []
    for ver, asset, units in [("v1", "NASA/GEOS-CF/v1/rpl/tavg1hr", v1u), ("v2", "NASA/GEOS-CF/v2/ana/tavg1hr", v2u)]:
        try:
            ee = ee_init()
            d0 = pd.Period(units[0], "M").start_time if ver == "v1" else V2_START
            bn = ee.ImageCollection(asset).filterDate(d0.strftime("%Y-%m-%d"),
                                                      (d0 + pd.Timedelta(days=3)).strftime("%Y-%m-%d")).first().bandNames().getInfo()
        except Exception as e:                                           # noqa: BLE001
            log(f"  geoscf {ver}: asset not readable ({type(e).__name__}: {str(e)[:100]})")
            res.append(PENDING)
            continue
        bands = [b for b in bn if re.match(r"(?i)^PM(25|10)", b)] + [b for b in ("AOD550_DUST", "ZPBL") if b in bn]
        if not bands:
            log(f"  geoscf {ver}: no PM25* band in {asset} ({bn[:12]}...)")
            res.append(PENDING)
            continue

        def build(u, polys, rows, asset=asset, bands=bands):
            ee = ee_init()
            a, b = month_range(u)
            col = ee.ImageCollection(asset).filterDate(a, b).select(bands)
            return col.map(lambda img: popweighted(img, bands, polys)).flatten()
        last = min((pd.Period(units[-1], "M") + 1).start_time, pd.Timestamp("2026-01-02") if ver == "v1"
                   else (pd.Period(units[-1], "M") + 1).start_time)
        res.append(gee_series(f"geoscf_{ver}", asset, bands, build, dry, rows_per_unit=31 * 24, units=units,
                              first=d0, last=last))
    return PENDING if PENDING in res else DONE


def firms(dry):
    """GEE 'FIRMS' (MODIS active fire, 1 km, daily): count of 2 km cells with a detection within 100 and 300 km of the
    centre, all and confidence >= 50. The VIIRS archive itself needs a FIRMS MAP_KEY (see `firms_viirs`)."""
    tag, rows = geometry()

    def build(u, polys, rows=rows):
        ee = ee_init()
        a, b = month_range(u)
        pts = ee_points(rows)
        rings = ee.FeatureCollection(pts.map(lambda f: f.buffer(100000).set("r_km", 100))).merge(
            pts.map(lambda f: f.buffer(300000).set("r_km", 300)))
        col = ee.ImageCollection("FIRMS").filterDate(a, b)

        def one(img):
            x = (img.select("T21").mask().gt(0).unmask(0).rename("fire")
                 .addBands(img.select("confidence").gte(50).unmask(0).rename("fire_c50")))
            fc = x.reduceRegions(collection=rings, reducer=ee.Reducer.sum(), scale=2000, tileScale=4)
            return fc.map(lambda f: ee.Feature(None, f.toDictionary()).set("t_ms", img.get("system:time_start")))
        return col.map(one).flatten()
    if dry:
        check_ic("FIRMS", ["T21", "confidence"], MONTHS[0].start_time, (MONTHS[-1] + 1).start_time, "firms")
        note_size("firms", len(month_units()) * 31 * 2 * len(rows) * 6 * 8)
    return GeeTable("firms", month_units(), lambda u: build(u, None), tag).run(dry)


def firms_viirs(dry):
    key = api_key("FIRMS_MAP_KEY")
    tok = api_key("EARTHDATA_TOKEN")
    if not key:
        log("  firms_viirs: SKIPPED - the VIIRS archive (firms.modaps.eosdis.nasa.gov) is served per MAP_KEY, not by "
            f"the Earthdata token (token {'present' if tok else 'absent'}); needs a FIRMS MAP_KEY (user action, "
            "optional: the GEE FIRMS series above covers smoke-day confirmation)")
        return SKIPPED
    out = RAW / "firms_viirs"
    status = DONE
    for iso in sorted(centres().iso.unique()):
        for y in YEARS:
            dest = out / f"{iso}_{y}.csv"
            url = f"https://firms.modaps.eosdis.nasa.gov/api/country/csv/{key}/VIIRS_SNPP_SP/{iso}/10/{y}-01-01"
            if dest.exists():
                continue
            if dry:
                log(f"  firms_viirs: MAP_KEY present; {len(centres().iso.unique()) * len(YEARS)} country-years planned "
                    "(availability endpoint checked only)")
                r = S.get(f"https://firms.modaps.eosdis.nasa.gov/api/data_availability/csv/{key}/VIIRS_SNPP_SP",
                          timeout=60)
                log(f"  firms_viirs: availability HTTP {r.status_code}")
                return DONE
            guard()
            try:
                download(url, dest)
            except Exception:                                            # noqa: BLE001
                status = PENDING
    return status


# static GEE reductions ────────────────────────────────────────────────────────────────────────
def gee_static(name, build, dry, cols):
    tag, rows = geometry()
    if dry:
        log(f"  {name}: geometry {tag} ({len(rows)} centres); 1 Drive export")
        note_size(name, len(rows) * cols * 12)
    polys = None

    def b(u):
        nonlocal polys
        if polys is None:
            polys = ee_polys(rows)
        return build(polys, rows)
    return GeeTable(name, ["static"], b, tag).run(dry)


def ghs_built(dry):
    def build(polys, rows):
        ee = ee_init()
        out = []
        for ep in (2020, 2025):
            img = ee.ImageCollection("JRC/GHSL/P2023A/GHS_BUILT_S").filterDate(f"{ep}-01-01", f"{ep + 1}-01-01").first()
            pop = ee.ImageCollection("JRC/GHSL/P2023A/GHS_POP").filterDate(f"{ep}-01-01", f"{ep + 1}-01-01").first()
            x = (img.select(["built_surface", "built_surface_nres"]).rename([f"built_{ep}", f"built_nres_{ep}"])
                 .addBands(pop.rename(f"pop_{ep}")).addBands(ee.Image.pixelArea().rename(f"area_{ep}")))
            out.append(x)
        img = out[0].addBands(out[1])
        fc = img.reduceRegions(collection=polys, reducer=ee.Reducer.sum(), scale=100, tileScale=8)
        return fc.map(lambda f: ee.Feature(None, f.toDictionary()))
    if dry:
        ee = ee_init()
        n = ee.ImageCollection("JRC/GHSL/P2023A/GHS_BUILT_S").filterDate("2025-01-01", "2026-01-01").size().getInfo()
        log(f"  ghs_built: GHS_BUILT_S epoch-2025 images {n}")
    return gee_static("ghs_built", build, dry, cols=9)


def dem(dry):
    """GLO-30 (COPERNICUS/DEM/GLO30_2024_1; the old GLO30 asset is deprecated): P5/P50/P95 of elevation over the UC
    and over the UC + 10 km, at 90 m (relief = P95 - P5)."""
    def build(polys, rows):
        ee = ee_init()
        d = ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1").select("DEM").mosaic().rename("z")
        red = ee.Reducer.percentile([5, 50, 95]).combine(ee.Reducer.minMax(), "", True)
        a = d.reduceRegions(collection=polys, reducer=red, scale=90, tileScale=8)
        a = a.map(lambda f: ee.Feature(None, f.toDictionary()).set("zone", "uc"))
        p10 = polys.map(lambda f: f.buffer(10000))
        bb = d.reduceRegions(collection=p10, reducer=red, scale=90, tileScale=8)
        bb = bb.map(lambda f: ee.Feature(None, f.toDictionary()).set("zone", "uc+10km"))
        return a.merge(bb)
    if dry:
        ee = ee_init()
        log(f"  dem: GLO30_2024_1 tiles {ee.ImageCollection('COPERNICUS/DEM/GLO30_2024_1').size().getInfo()}")
    return gee_static("dem", build, dry, cols=8)


def viirs(dry):
    def build(polys, rows):
        ee = ee_init()
        img = (ee.ImageCollection("NOAA/VIIRS/DNB/ANNUAL_V22").filterDate("2023-01-01", "2024-01-01").first()
               .select(["average_masked", "average"]))
        a = popweighted(img.set("system:time_start", 0), ["average_masked", "average"], polys)
        return a
    if dry:
        ee = ee_init()
        n = ee.ImageCollection("NOAA/VIIRS/DNB/ANNUAL_V22").filterDate("2023-01-01", "2024-01-01").size().getInfo()
        log(f"  viirs: NOAA/VIIRS/DNB/ANNUAL_V22 2023 images {n} (asset verified)")
        if n == 0:
            return PENDING
    return gee_static("viirs", build, dry, cols=5)


def gee_clips(name, image_fn, scale_note, dry, per_clip_bytes):
    """Per-centre GeoTIFF clips in the image's NATIVE grid (no resampling) via getDownloadURL (small, synchronous)."""
    tag, rows = geometry()
    out = STATIC / name / tag
    todo = [r for r in rows if not (out / f"{r['cand_id']}.tif").exists()]
    log(f"  {name}: {len(rows)} clips ({scale_note}), {len(todo)} to fetch")
    note_size(name, len(todo) * per_clip_bytes if dry else 0)
    if not todo:
        return DONE
    ee = ee_init()
    img = image_fn()
    proj = img.projection().getInfo()
    proj["crs"] = proj.get("crs") or proj.get("wkt")
    status = DONE
    for i, r in enumerate(todo):
        from shapely.geometry import shape
        g = shape(r["geom"]).bounds
        region = ee.Geometry.Rectangle(list(g), None, False)
        if dry:
            url = img.getDownloadURL({"region": region, "crs": proj["crs"], "crs_transform": proj["transform"],
                                      "format": "GEO_TIFF"})
            log(f"  {name}: download URL resolves for {r['cand_id']} (not fetched)")
            return DONE
        guard()
        try:
            url = img.clip(ee.Geometry(r["geom"], None, False).buffer(1000)).getDownloadURL(
                {"region": region, "crs": proj["crs"], "crs_transform": proj["transform"], "format": "GEO_TIFF"})
            download(url, out / f"{r['cand_id']}.tif")
        except Exception as e:                                           # noqa: BLE001
            log(f"  {name} {r['cand_id']}: FAILED {type(e).__name__}: {str(e)[:120]}")
            status = PENDING
        if (i + 1) % 50 == 0:
            log(f"  {name}: {i + 1}/{len(todo)}")
    return status


def ghs_pop(dry):
    """GHS-POP R2023A 100 m clips per centre, epochs 2025 (truth weights) and 2020 (sensitivity)."""
    res = []
    for ep in (2025, 2020):
        def fn(ep=ep):
            ee = ee_init()
            return (ee.ImageCollection("JRC/GHSL/P2023A/GHS_POP").filterDate(f"{ep}-01-01", f"{ep + 1}-01-01").first()
                    .select("population_count").toFloat())
        res.append(gee_clips(f"ghs_pop_{ep}", fn, "100 m Mollweide, native grid", dry, per_clip_bytes=600_000))
    return PENDING if PENDING in res else DONE


def landscan(dry):
    """LandScan Global 2023 (sat-io community catalogue; ORNL licence CC BY 4.0 per the catalogue entry [verify on
    landscan.ornl.gov]); 1 km clips per centre for the truth-weight sensitivity."""
    def fn():
        ee = ee_init()
        return (ee.ImageCollection("projects/sat-io/open-datasets/ORNL/LANDSCAN_GLOBAL")
                .filterDate("2023-01-01", "2024-01-01").first().select("b1").toFloat())
    return gee_clips("landscan_2023", fn, "30 arc-second native grid", dry, per_clip_bytes=40_000)


# ── CDS / ADS ─────────────────────────────────────────────────────────────────────────────────
CDS_URL = "https://cds.climate.copernicus.eu/api"
ADS_URL = "https://ads.atmosphere.copernicus.eu/api"


def ds_client(url):
    """ecmwf.datastores client; key from ~/.cdsapirc (one ECMWF account key serves CDS and ADS). Never printed."""
    from ecmwf.datastores import Client
    rc = Path.home() / ".cdsapirc"
    if not rc.exists():
        raise RuntimeError("~/.cdsapirc missing (user action: ECMWF personal access token)")
    key = next((l.split(":", 1)[1].strip() for l in rc.read_text().splitlines() if l.strip().startswith("key:")), None)
    if not key:
        raise RuntimeError("no key line in ~/.cdsapirc")
    return Client(url=url, key=key, progress=False, maximum_tries=3)


class DsJobs:
    """Async CDS/ADS jobs: submit, remember request_id in state, download when ready. Never blocks on a queue."""

    def __init__(self, name, url, collection, units):
        self.name, self.url, self.collection, self.units = name, url, collection, units   # units: {unit: (req, dest)}
        self.state_f = RAW / name / "jobs.json"

    def run(self, dry):
        todo = {u: v for u, v in self.units.items() if not v[1].exists()}
        log(f"  {self.name}: {len(self.units)} requests, {len(todo)} left")
        if not todo:
            return DONE
        c = ds_client(self.url)
        if dry:
            u0, (req, _) = next(iter(todo.items()))
            try:
                c.check_authentication()
                log(f"  {self.name}: authentication OK at {self.url}")
            except Exception as e:                                       # noqa: BLE001
                log(f"  {self.name}: authentication FAILED ({type(e).__name__}) - user action: check ~/.cdsapirc")
                return PENDING
            try:
                cost = c.estimate_costs(self.collection, req)
                log(f"  {self.name}: request {u0} valid; cost estimate {cost}")
            except Exception as e:                                       # noqa: BLE001
                log(f"  {self.name}: request {u0} REJECTED by the server: {str(e)[:300]}")
                return PENDING
            return DONE
        st = read_json(self.state_f, {})
        status = DONE
        for u, (req, dest) in todo.items():
            guard()
            try:
                if u in st:
                    r = c.get_remote(st[u])
                    s = r.status
                    if s == "successful":
                        tmp = dest.with_name(dest.name + ".part")
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        r.download(str(tmp))
                        os.replace(tmp, dest)
                        log(f"  {self.name} {u}: {mb(dest.stat().st_size)}")
                        st.pop(u)
                    elif s in ("failed", "rejected", "dismissed", "deleted"):
                        log(f"  {self.name} {u}: job {s}; resubmitting next run")
                        st.pop(u)
                        status = PENDING
                    else:
                        status = PENDING
                else:
                    r = c.submit(self.collection, req)
                    st[u] = r.request_id
                    log(f"  {self.name} {u}: submitted")
                    status = PENDING
            except SystemExit:
                raise
            except Exception as e:                                       # noqa: BLE001
                msg = str(e)
                if "licen" in msg.lower():
                    log(f"  {self.name}: licence not accepted for {self.collection} - user action: accept it on the "
                        f"dataset page ({msg[:160]})")
                    write_json(self.state_f, st)
                    return PENDING
                log(f"  {self.name} {u}: {type(e).__name__}: {msg[:200]}")
                status = PENDING
            write_json(self.state_f, st)
        return status


def era5_pl(dry):
    boxes = regional_boxes()
    units = {}
    # three consecutive months per request (cost 6,480 per box-month against a 60,000 limit, checked 2026-12-17 with
    # estimate_costs): 13 chunks x boxes instead of 38 x boxes; a request never crosses a calendar year
    chunks, cur = [], []
    for p in MONTHS:
        if cur and (len(cur) == 3 or cur[0].year != p.year):
            chunks.append(cur); cur = []
        cur.append(p)
    chunks.append(cur)
    for b in boxes.itertuples():
        for ch in chunks:
            req = dict(product_type=["reanalysis"], variable=["u_component_of_wind", "v_component_of_wind",
                                                              "temperature"],
                       pressure_level=["500", "850", "925"], year=[str(ch[0].year)],
                       month=[f"{p.month:02d}" for p in ch], day=[f"{d:02d}" for d in range(1, 32)],
                       time=["00:00", "06:00", "12:00", "18:00"], area=[b.north, b.west, b.south, b.east],
                       data_format="netcdf", download_format="unarchived")
            ym = ch[0].strftime("%Y%m") + "-" + ch[-1].strftime("%Y%m")
            units[f"{b.box}_{ym}"] = (req, RAW / "era5_pl" / b.box / f"{ym}.nc")
    if not dry:
        write_df(STATIC / "regional_boxes.csv", boxes)
    else:
        log(f"  era5_pl: {len(boxes)} regional boxes x {len(MONTHS)} months in 3-month requests")
        area = ((boxes.north - boxes.south) * (boxes.east - boxes.west)).sum() / 0.0625
        note_size("era5_pl", area * 9 * 4 * 30.4 * len(MONTHS) * 2 * 0.5)   # netCDF4 deflate ~2x
    return DsJobs("era5_pl", CDS_URL, "reanalysis-era5-pressure-levels", units).run(dry)


def gfas(dry):
    boxes = regional_boxes()
    units = {}
    for b in boxes.itertuples():
        for y in YEARS:
            a = max(pd.Timestamp(f"{y}-01-01"), W0 - pd.Timedelta(days=31))
            z = min(pd.Timestamp(f"{y}-12-31"), W1)
            req = dict(variable=["wildfire_flux_of_particulate_matter_d_2_5_µm"], date=[f"{a:%Y-%m-%d}/{z:%Y-%m-%d}"],
                       area=[b.north, b.west, b.south, b.east], data_format="netcdf")
            units[f"{b.box}_{y}"] = (req, RAW / "gfas" / b.box / f"{y}.nc")
    if dry:
        area = ((boxes.north - boxes.south) * (boxes.east - boxes.west)).sum() / 0.01
        note_size("gfas", area * 4 * 366 * len(YEARS) * 0.5)
    return DsJobs("gfas", ADS_URL, "cams-global-fire-emissions-gfas", units).run(dry)


def cams_glob_ant(dry):
    """CAMS-GLOB-ANT v6.2 from the ADS. The ADS copy has no PM2.5 total (checked 2026-12-17: 65 species, none PM);
    the carbonaceous and precursor species are fetched here; PM2.5 itself is on ECCAD behind an account (user action)."""
    units = {}
    for y in (2022, 2023):
        req = dict(variable=["black_carbon", "organic_carbon", "sulphur_dioxide", "nitrogen_oxides", "ammonia"],
                   source=["anthropogenic"], version=["v6.2"], year=[str(y)])
        units[str(y)] = (req, RAW / "cams_glob_ant" / f"cams_glob_ant_v6.2_{y}.zip")
    log("  cams_glob_ant: PM2.5 total is not in the ADS copy; ECCAD (eccad.sedoo.fr) needs an account - user action "
        "if the PM2.5 field itself is wanted")
    note_size("cams_glob_ant", 2 * 5 * 60e6 if dry else 0)
    return DsJobs("cams_glob_ant", ADS_URL, "cams-global-emission-inventories", units).run(dry)


# ── direct downloads ──────────────────────────────────────────────────────────────────────────
def eea_meta(dry):
    dest = RAW / "eea" / "PanEuropean_metadata.csv"
    return simple_files("eea_meta", [("https://discomap.eea.europa.eu/map/fme/metadata/PanEuropean_metadata.csv",
                                      dest)], dry)


def aqs_meta(dry):
    b = "https://aqs.epa.gov/aqsweb/airdata"
    return simple_files("aqs_meta", [(f"{b}/aqs_sites.zip", RAW / "aqs" / "aqs_sites.zip"),
                                     (f"{b}/aqs_monitors.zip", RAW / "aqs" / "aqs_monitors.zip")], dry)


def victoria(dry):
    r = S.get("https://discover.data.vic.gov.au/api/3/action/package_show",
              params={"id": "epa-air-watch-all-sites-air-quality-hourly-averages-yearly"}, timeout=60)
    r.raise_for_status()
    units = []
    for x in r.json()["result"]["resources"]:
        m = re.search(r"(\d{4})", x.get("name", ""))
        if m and int(m.group(1)) in YEARS:
            units.append((x["url"], RAW / "victoria" / x["url"].rsplit("/", 1)[-1]))
    log(f"  victoria: CKAN lists {len(units)} files for {YEARS} (CC BY 4.0)")
    return simple_files("victoria", units, dry)


def hk_epic(dry):
    code, _ = head("https://cd.epic.epd.gov.hk/EPICDI/air/station/")
    log(f"  hk_epic: EPIC station page HTTP {code}. History is served only through an interactive JSF form (session "
        "view-state; robots.txt answers 'Invalid Access'); data.gov.hk carries only the past 24 h. SKIPPED - user "
        "action: download the yearly PM2.5 CSVs 2023-2026 for the HK stations from EPIC by hand into "
        f"{RAW / 'hk_epic'} (one candidate centre, HK).")
    return SKIPPED


def japan_sites(dry):
    """Soramame station master (測定局種別: 一般局 = general, 自排局 = roadside), one snapshot on the 1st of every
    month 2023-07..2026-06 (the site list changes; oldest snapshot 2021-01-25). Encoding cp932."""
    units = []
    for p in pd.period_range(W0, W1, freq="M"):
        d = p.start_time
        units.append((f"https://soramame.env.go.jp/data/map/kyokuNoudo/{d:%Y/%m/%d}/01.csv",
                      RAW / "japan_sites" / f"kyoku_{d:%Y%m%d}.csv"))
    if dry:
        u, dest = units[0]
        code, n = head(u)
        log(f"  japan_sites: {len(units)} monthly snapshots; first HEAD {code} {mb(n)}")
        note_size("japan_sites", (n or 175_000) * len(units))
        return DONE
    return simple_files("japan_sites", units, dry)


AK_MANG = {"1": "national_background", "2": "suburban", "3": "urban", "4": "roadside", "23": "port"}


def korea_sites(dry):
    """AirKorea station information pages per network class (측정망). The page lists name + address; coordinates come
    from the OpenAQ/AirKorea feeds when they are joined by name."""
    out = RAW / "korea_sites"
    status = DONE
    for code, cls in AK_MANG.items():
        dest = out / f"stationInfo_mang{code}.html.gz"
        if dest.exists():
            continue
        url = f"https://www.airkorea.or.kr/web/stationInfo?pMENU_NO=93&mang_code={code}"
        if dry:
            c, n = head(url)
            log(f"  korea_sites {cls}: HEAD {c}")
            note_size("korea_sites", 750_000)
            continue
        guard()
        try:
            r = S.get(url, timeout=TIMEOUT)
            r.raise_for_status()
            write_bytes(dest, gzip.compress(r.content))
            time.sleep(2)
        except Exception as e:                                           # noqa: BLE001
            log(f"  korea_sites {cls}: FAILED {type(e).__name__}")
            status = PENDING
    if not dry and status == DONE and not (out / "stations.csv").exists():
        rows = []
        for code, cls in AK_MANG.items():
            h = gzip.decompress((out / f"stationInfo_mang{code}.html.gz").read_bytes()).decode("utf-8", "replace")
            for m in re.finditer(r'<span class="cen">([^<]+)</span></div>\s*<div>([^<]+)<button', h):
                rows.append(dict(mang_code=code, site_class=cls, name=m.group(1).strip(), address=m.group(2).strip()))
        write_df(out / "stations.csv", pd.DataFrame(rows))
        log(f"  korea_sites: {len(rows)} stations parsed")
    return status


UCDB_DIR = "https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_UCDB_GLOBE_R2024A/GHS_UCDB_GLOBE_R2024A/"


def ucdb(dry):
    """GHS-UCDB R2024A: newest version folder (V1-2 on 2026-12-17), zip -> gpkg; then the centre-polygon match."""
    out = RAW / "ucdb"
    if ucdb_gpkg() is None:
        vs = re.findall(r'href="(V\d+-\d+)/"', S.get(UCDB_DIR, timeout=TIMEOUT).text)
        v = sorted(vs, key=lambda s: [int(x) for x in s[1:].split("-")])[-1]
        z = re.findall(r'href="([^"]+\.zip)"', S.get(UCDB_DIR + v + "/", timeout=TIMEOUT).text)[0]
        dest = out / z
        st = simple_files("ucdb", [(UCDB_DIR + v + "/" + z, dest)], dry)
        if dry or st != DONE:
            return st
        guard()
        with zipfile.ZipFile(dest) as zf:
            names = [n for n in zf.namelist() if n.lower().endswith(".gpkg")]
            for n in names:
                tgt = out / Path(n).name
                with zf.open(n) as src, open(tgt.with_name(tgt.name + ".part"), "wb") as f:
                    shutil.copyfileobj(src, f, 1 << 20)
                os.replace(tgt.with_name(tgt.name + ".part"), tgt)
        log(f"  ucdb: extracted {names}")
    if dry:
        log("  ucdb: gpkg local")
        return DONE
    if not (STATIC / "uc_polygons.geojson").exists():
        build_uc_polygons()
    return DONE


EDGAR_B = "https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/EDGAR/datasets/v81_FT2022_AP_new/PM2.5"


def edgar(dry):
    units = []
    for sec in ["TOTALS", "RCO", "TRO", "ENE", "IND", "AWB"]:
        name = f"v8.1_FT2022_AP_PM2.5_2022_{sec}_emi_nc.zip"
        if (EDGAR_LOCAL / name).exists():
            log(f"  edgar {sec}: already local in {EDGAR_LOCAL.name}/")
            continue
        units.append((f"{EDGAR_B}/{sec}/emi_nc/{name}", EDGAR_LOCAL / name))
    return simple_files("edgar", units, dry)


def gppd(dry):
    return simple_files("gppd", [("https://wri-dataportal-prod.s3.amazonaws.com/manual/"
                                  "global_power_plant_database_v_1_3.zip", RAW / "gppd" / "gppd_v1_3.zip")], dry)


def koppen(dry):
    """Beck et al. 2023 Koppen-Geiger 1 km, 1991-2020 (figshare article 21789074); md5 checked after download."""
    js = S.get("https://api.figshare.com/v2/articles/21789074", timeout=60).json()
    f = next(x for x in js["files"] if x["name"] == "koppen_geiger_tif.zip")
    dest = RAW / "koppen" / f["name"]
    st = simple_files("koppen", [(f["download_url"], dest)], dry)
    if dry and not dest.exists() and not SIZES.get("koppen"):
        note_size("koppen", f["size"])
        log(f"  koppen: figshare lists {mb(f['size'])}, md5 {f['computed_md5']}")
    if not dry and dest.exists():
        import hashlib
        h = hashlib.md5()
        with open(dest, "rb") as fh:
            for b in iter(lambda: fh.read(1 << 22), b""):
                h.update(b)
        if h.hexdigest() != f["computed_md5"]:
            log("  koppen: md5 MISMATCH - deleted, retry next run")
            dest.unlink()
            return PENDING
    return st


def worldbank(dry):
    out = RAW / "worldbank"
    st = simple_files("worldbank", [("https://datacatalogfiles.worldbank.org/ddh-published/0037712/DR0090755/CLASS.xlsx",
                                     out / "CLASS_FY2026.xlsx")], dry)
    dest = out / "NY.GDP.PCAP.PP.KD.json"
    url = "https://api.worldbank.org/v2/country/all/indicator/NY.GDP.PCAP.PP.KD"
    if not dest.exists():
        if dry:
            r = S.get(url, params=dict(date="2023", format="json", per_page=5), timeout=60)
            log(f"  worldbank WDI GDP pc PPP 2023: HTTP {r.status_code}, total {r.json()[0].get('total')}")
        else:
            guard()
            try:
                r = S.get(url, params=dict(date="2019:2025", format="json", per_page=20000), timeout=TIMEOUT)
                r.raise_for_status()
                write_bytes(dest, r.content)
            except Exception:                                            # noqa: BLE001
                st = PENDING
    return st


def natearth(dry):
    local = Path.home() / ".local" / "share" / "cartopy" / "shapefiles" / "natural_earth" / "physical"
    out = STATIC / "natural_earth"
    have = sorted(local.glob("ne_10m_coastline.*"))
    if (out / "ne_10m_coastline.shp").exists():
        log("  natearth: cached")
        return DONE
    if have:
        log(f"  natearth: ne_10m_coastline in the local cartopy cache ({len(have)} files) - copied, no download")
        if not dry:
            out.mkdir(parents=True, exist_ok=True)
            for f in have:
                shutil.copy2(f, out / (f.name + ".part"))
                os.replace(out / (f.name + ".part"), out / f.name)
        return DONE
    return simple_files("natearth", [("https://naciscdn.org/naturalearth/10m/physical/ne_10m_coastline.zip",
                                      RAW / "natearth" / "ne_10m_coastline.zip")], dry)


def worldpop(dry):
    """WorldPop R2025A constrained 100 m, 2025, one GeoTIFF per panel country (hub REST API gives the path)."""
    isos = sorted(centres().iso.unique())
    status, units = DONE, []
    for iso2 in isos:
        iso3 = ISO3[iso2]
        dest = RAW / "worldpop" / f"{iso3.lower()}_pop_2025_CN_100m_R2025A_v1.tif"
        if dest.exists():
            continue
        try:
            js = S.get("https://hub.worldpop.org/rest/data/pop/G2_CN_POP_R25A_100m", params={"iso3": iso3},
                       timeout=60).json()["data"]
            rec = next((x for x in js if x.get("popyear") == "2025"), None)
        except Exception:                                                # noqa: BLE001
            rec = None
        if not rec:
            log(f"  worldpop {iso3}: no R2025A 2025 record")
            continue
        units.append(("https://data.worldpop.org/" + rec["data_file"], dest))
    log(f"  worldpop: {len(units)} country files to fetch ({len(isos)} panel countries)")
    if dry:
        code, n = head(units[0][0]) if units else (0, None)
        log(f"  worldpop: HEAD first {code} {mb(n)} (data.worldpop.org reset connections on 2026-12-17; if 0 the "
            "night run retries)")
        note_size("worldpop", 3.0e9)
        return DONE if code == 200 else PENDING
    return simple_files("worldpop", units, dry)


def oni(dry):
    return simple_files("oni", [("https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt",
                                 RAW / "climate" / "oni.ascii.txt")], dry)


def who_gho(dry):
    units = [(f"https://ghoapi.azureedge.net/api/{k}", RAW / "who_gho" / f"{k}.json")
             for k in ("PHE_HHAIR_PROP_POP_POLLUTING_FUELS", "PHE_HHAIR_PROP_POP_CLEAN_FUELS")]
    return simple_files("who_gho", units, dry)


def osm(dry):
    """DEPRECATED 2026-12-17: 93 extracts, ~23.6 GB; no storage or time for it. Replaced by `osm_targeted`, which
    takes only the major roads and industrial landuse the plan needs. Not in `all`; runs only when named explicitly.

    Geofabrik extracts for candidate centres not covered by local extracts. Need = the centre's polygon from
    geometry() (UCDB + 2 km once `ucdb` has run, which precedes `osm` in `all`; the 10 km disc before that). The part of the box outside every local extract is covered greedily by the smallest LEAF
    regions (no sub-regions in the index), so a continent or country parent is never pulled; a sliver under 1 % of the
    box (open water) is ignored, as in paper1_osm_local.py."""
    import math
    from shapely.geometry import box, shape
    from shapely.ops import unary_union
    from shapely.validation import make_valid
    idx = json.loads((OSM_DIR / "geofabrik_index-v1.json").read_text(encoding="utf-8"))["features"]
    parents = {f["properties"].get("parent") for f in idx}
    regs = []
    for f in idx:
        p = f["properties"]
        if "pbf" in p.get("urls", {}) and f.get("geometry"):
            g = make_valid(shape(f["geometry"]))
            local = ((OSM_DIR / f"{p['id'].replace('/', '_')}.osm.ok").exists()
                     or (OSM_DIR / f"{p['id'].split('/')[-1]}.osm.ok").exists())
            regs.append(dict(id=p["id"], url=p["urls"]["pbf"], geom=g, area=g.area, local=local,
                             leaf=p["id"] not in parents))
    regs.sort(key=lambda r: r["area"])
    have = unary_union([g["geom"] for g in regs if g["local"]])
    leaves = [g for g in regs if g["leaf"] and not g["local"]]
    need, uncovered = {}, []
    tag, rows = geometry()
    for r in rows:
        bx = make_valid(shape(r["geom"]))
        left = bx.difference(have)
        for g in leaves:
            if left.is_empty or left.area < 0.01 * bx.area:
                break
            if g["geom"].intersects(left):
                need.setdefault(g["id"], g)
                left = left.difference(g["geom"])
        if not (left.is_empty or left.area < 0.01 * bx.area):
            uncovered.append(r["cand_id"])
    log(f"  osm [{tag}]: {len(need)} leaf extracts needed for centres not covered locally; {len(uncovered)} centres still "
        f"not covered ({uncovered[:5]})")
    units = [(g["url"], OSM_DIR / f"{i.replace('/', '_')}.osm.pbf") for i, g in sorted(need.items())]
    if dry:
        for u, d in units:
            code, n = head(u)
            note_size("osm", n)
            log(f"  osm {d.name}: HEAD {code} {mb(n)}")
        return DONE
    status = DONE
    import hashlib
    for u, dest in units:
        ok = dest.with_name(dest.name.replace(".osm.pbf", ".osm.ok"))
        if ok.exists():
            continue
        guard()
        try:
            md5 = S.get(u + ".md5", timeout=60).text.split()[0]
            download(u, dest)
            h = hashlib.md5()
            with open(dest, "rb") as f:
                for b in iter(lambda: f.read(1 << 22), b""):
                    h.update(b)
            if h.hexdigest() != md5:
                log(f"  osm {dest.name}: md5 mismatch, removed")
                dest.unlink()
                status = PENDING
                continue
            write_bytes(ok, md5.encode())
            log(f"  osm {dest.name}: {mb(dest.stat().st_size)} md5 ok")
        except Exception as e:                                           # noqa: BLE001
            log(f"  osm {dest.name}: FAILED {type(e).__name__}")
            status = PENDING
    return status


# ── osm_targeted: the plan's OSM needs without the 93 Geofabrik extracts ─────────────────────────
# Needs (12_INTEGRATED_PLAN_v2 §5.2 form, §8.6 siting; 02_emissions §measurement + §siting):
#   * major-road length density in the UC, and its CV over 1 km cells  -> road lines, clipped to UC (+2 km)
#   * siting class per site: distance to the nearest motorway/trunk/primary (< 50 m), major-road length within 100 m
#     (> 200 m), landuse=industrial share of a 500 m disk (> 20 %)              -> the same layers in 1 km site discs
#   * industrial footprint: landuse=industrial area share in the UC          -> industrial polygons, clipped to UC
#   (power plants come from GPPD, not OSM.)
# Source per centre: one local Geofabrik extract that contains the whole need area (pyosmium, one pass per extract
# for all its centres), else the Overpass API (tag-filtered, tiled, one request at a time, mirror fallback).
# Output: STATIC/osm_targeted/<geometry tag>/<cand_id>.parquet (GeoParquet, EPSG:4326, clipped to the need area;
# kind = road | industrial, highway class kept so downstream can choose with or without *_link and secondary).
# A centre is done when its file exists for the CURRENT geometry tag (ucdb after `ucdb` has run, buf10 before).
OSMT = STATIC / "osm_targeted"
OSMT_ROAD = ("motorway", "motorway_link", "trunk", "trunk_link", "primary", "primary_link", "secondary",
             "secondary_link")
OSMT_SITE_KM = 1.0          # disc around each monitoring site (covers the 50 m / 100 m / 500 m siting rules)
OSMT_TILE_DEG = 0.5         # Overpass request tile (side, degrees); clipped to the need bounds, split on a remark
OSMT_LOCAL_MAX_MB = 400     # a local pass costs ~0.55 s per MB of pbf; above this many MB per centre, Overpass is cheaper
OSMT_EST_KB_PER_KM2 = 6.0   # Overpass JSON per km2 of tile: 1.5 measured at Calama (sparse, 2026-12-17), x4 for cities
OVERPASS_EPS = ["https://overpass-api.de/api/interpreter",
                "https://overpass.private.coffee/api/interpreter",
                "https://overpass.kumi.systems/api/interpreter"]
GRIP4 = "https://dataportaal.pbl.nl/downloads/GRIP4/{}.zip"   # Meijer et al. 2018, 5 arcmin road density (fallback)
GRIP4_FILES = ["GRIP4_density_total", "GRIP4_density_tp1", "GRIP4_density_tp2", "GRIP4_density_tp3"]


def _osmt_need(rows):
    """{cand_id: (need geometry, n_sites)}: the centre geometry (UCDB+2 km or the 10 km disc) united with a 1 km disc
    around every census-pool site assigned to the centre."""
    from shapely.geometry import shape
    from shapely.ops import unary_union
    from shapely.validation import make_valid
    pool = pd.read_csv(P1 / "census_pool.csv", usecols=["site_id", "lat", "lon", "cand"])
    by = {c: d for c, d in pool.groupby("cand")}
    out = {}
    for r in rows:
        d = by.get(r["cand_id"])
        parts = [make_valid(shape(r["geom"]))]
        if d is not None:
            parts += [_small_disc(lo, la, OSMT_SITE_KM) for lo, la in zip(d.lon, d.lat)]
        out[r["cand_id"]] = (make_valid(unary_union(parts)), 0 if d is None else len(d))
    return out


def _small_disc(lon, lat, km):
    """A km-scale disc in lon/lat (equirectangular; error << 1 % at 1 km below 70 degrees). Much faster than _disc."""
    import math
    from shapely.affinity import scale
    from shapely.geometry import Point
    r = km / 111.32
    return scale(Point(lon, lat).buffer(r, 32), xfact=1 / max(0.05, math.cos(math.radians(lat))), yfact=1.0)


def _osmt_local_regions():
    from shapely.geometry import shape
    from shapely.validation import make_valid
    idx = json.loads((OSM_DIR / "geofabrik_index-v1.json").read_text(encoding="utf-8"))["features"]
    regs = []
    for f in idx:
        p = f["properties"]
        if not f.get("geometry"):
            continue
        for stem in (p["id"].replace("/", "_"), p["id"].split("/")[-1]):
            pbf = OSM_DIR / f"{stem}.osm.pbf"
            if (OSM_DIR / f"{stem}.osm.ok").exists() and pbf.exists():
                g = make_valid(shape(f["geometry"]))
                regs.append(dict(id=p["id"], pbf=pbf, geom=g, area=g.area, mb=pbf.stat().st_size / 1e6))
                break
    return sorted(regs, key=lambda r: r["area"])


def _osmt_plan(need):
    """Assign each centre to the smallest local extract containing its whole need area, unless that extract is so
    large for so few centres that Overpass is cheaper; everything else goes to Overpass."""
    from shapely.geometry import box
    from shapely.prepared import prep
    regs = _osmt_local_regions()
    for r in regs:
        r["prep"] = prep(r["geom"])
    pick = {}
    for c, (g, _) in need.items():
        bb = box(*g.bounds)
        pick[c] = next((r for r in regs if r["prep"].contains(bb) or (r["prep"].intersects(bb) and r["geom"].contains(g))),
                       None)
    cnt = {}
    for c, r in pick.items():
        if r is not None:
            cnt[r["id"]] = cnt.get(r["id"], 0) + 1
    local, over = {}, []
    for c, r in pick.items():
        if r is not None and r["mb"] / cnt[r["id"]] <= OSMT_LOCAL_MAX_MB:
            local.setdefault(r["id"], (r, []))[1].append(c)
        else:
            over.append(c)
    return local, sorted(over)


def _osmt_tiles(g):
    """Overpass tiles (s, w, n, e): the need bounds split into equal parts no larger than OSMT_TILE_DEG a side, kept
    where they intersect the need geometry (a 10 km disc is one request)."""
    import math
    from shapely.geometry import box
    w, s, e, n = g.bounds
    ny, nx = max(1, math.ceil((n - s) / OSMT_TILE_DEG)), max(1, math.ceil((e - w) / OSMT_TILE_DEG))
    dy, dx = (n - s) / ny, (e - w) / nx
    out = []
    for i in range(ny):
        for j in range(nx):
            b = (s + i * dy, w + j * dx, s + (i + 1) * dy, w + (j + 1) * dx)
            if g.intersects(box(b[1], b[0], b[3], b[2])):
                out.append(tuple(round(v, 6) for v in b))
    return out


def _tile_km2(b):
    import math
    s, w, n, e = b
    return (n - s) * 111.32 * (e - w) * 111.32 * math.cos(math.radians((s + n) / 2))


def _overpass_query(b):
    bb = ",".join(f"{v:.6f}" for v in b)
    hw = "|".join(sorted({h.replace("_link", "") for h in OSMT_ROAD}))
    return (f'[out:json][timeout:180];(way["highway"~"^({hw})(_link)?$"]({bb});way["landuse"="industrial"]({bb});'
            f'relation["landuse"="industrial"]["type"="multipolygon"]({bb}););out geom qt;')


def _overpass_get(b, depth=0):
    """One tile, one request at a time; backoff on 429/504/timeouts, then the next mirror. A server-side timeout or
    memory remark splits the tile in four (twice at most). Returns (elements, osm_base, endpoint, bytes)."""
    q = _overpass_query(b)
    last = None
    for ep in OVERPASS_EPS:
        for k in range(4):
            guard()
            try:
                r = S.post(ep, data={"data": q}, timeout=240)
                if r.status_code in (429, 502, 503, 504):
                    last = f"HTTP {r.status_code}"
                    log(f"    overpass {ep.split('/')[2]}: {last}, retry {k + 1}")
                    time.sleep(min(240, 30 * 2 ** k))
                    continue
                r.raise_for_status()
                j = r.json()
                rem = j.get("remark", "")
                if "runtime error" in rem or "out of memory" in rem.lower() or "timed out" in rem.lower():
                    if depth >= 2:
                        raise RuntimeError(f"Overpass remark on a small tile: {rem[:120]}")
                    s, w, n, e = b
                    ms, mw = (s + n) / 2, (w + e) / 2
                    els, base, used, nb = [], None, ep, 0
                    for sub in ((s, w, ms, mw), (s, mw, ms, e), (ms, w, n, mw), (ms, mw, n, e)):
                        a, base, used, x = _overpass_get(sub, depth + 1)
                        els += a
                        nb += x
                    return els, base, used, nb
                time.sleep(2)                                    # etiquette: never back to back
                return j.get("elements", []), j.get("osm3s", {}).get("timestamp_osm_base"), ep, len(r.content)
            except (requests.ConnectionError, requests.Timeout, ValueError) as e:
                last = f"{type(e).__name__}"
                log(f"    overpass {ep.split('/')[2]}: {last}, retry {k + 1}")
                time.sleep(min(240, 30 * 2 ** k))
        log(f"    overpass {ep.split('/')[2]}: giving up on this mirror ({last})")
    raise RuntimeError(f"all Overpass mirrors failed ({last})")


def _overpass_features(els):
    """Overpass `out geom` elements -> [(osm_type, osm_id, kind, highway, shapely geometry)]."""
    from shapely.geometry import LineString, Polygon
    from shapely.ops import linemerge, polygonize, unary_union
    from shapely.validation import make_valid
    out = []
    for el in els:
        t = el.get("tags", {})
        if el["type"] == "way" and el.get("geometry"):
            xy = [(p["lon"], p["lat"]) for p in el["geometry"]]
            if len(xy) < 2:
                continue
            if t.get("highway") in OSMT_ROAD:
                out.append(("way", el["id"], "road", t["highway"], LineString(xy)))
            if t.get("landuse") == "industrial" and len(xy) >= 4 and xy[0] == xy[-1]:
                out.append(("way", el["id"], "industrial", None, make_valid(Polygon(xy))))
        elif el["type"] == "relation" and t.get("landuse") == "industrial":
            rings = {"outer": [], "inner": []}
            for m in el.get("members", []):
                if m.get("type") == "way" and m.get("geometry") and len(m["geometry"]) >= 2:
                    rings["inner" if m.get("role") == "inner" else "outer"].append(
                        LineString([(p["lon"], p["lat"]) for p in m["geometry"]]))
            if not rings["outer"]:
                continue
            outer = unary_union(list(polygonize(linemerge(rings["outer"]))))
            if rings["inner"]:
                outer = outer.difference(unary_union(list(polygonize(linemerge(rings["inner"])))))
            if not outer.is_empty:
                out.append(("relation", el["id"], "industrial", None, make_valid(outer)))
    return out


def _osmt_write(cand, g, feats, source, tag):
    """Clip to the need area, de-duplicate by (type, id, kind) and write GeoParquet atomically."""
    import geopandas as gpd
    from shapely.prepared import prep
    seen, rows = set(), []
    pg = prep(g)
    for ot, oid, kind, hw, geom in feats:
        key = (ot, oid, kind)
        if key in seen or geom.is_empty or not pg.intersects(geom):
            continue
        seen.add(key)
        c = geom if pg.contains(geom) else geom.intersection(g)
        if c.is_empty:
            continue
        if kind == "road":
            c = c if c.geom_type in ("LineString", "MultiLineString") else \
                _lines_only(c)
        else:
            c = c if c.geom_type in ("Polygon", "MultiPolygon") else _polys_only(c)
        if c is None or c.is_empty:
            continue
        rows.append(dict(osm_type=ot, osm_id=int(oid), kind=kind, highway=hw, geometry=c))
    df = gpd.GeoDataFrame(rows, columns=["osm_type", "osm_id", "kind", "highway", "geometry"], geometry="geometry",
                          crs=4326)
    dest = OSMT / tag / f"{cand}.parquet"
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".part")
    df.to_parquet(tmp, index=False)
    os.replace(tmp, dest)
    km = df[df.kind == "road"].to_crs(df.estimate_utm_crs()).length.sum() / 1000 if len(df) else 0.0
    prov = OSMT / tag / "provenance.csv"
    line = pd.DataFrame([dict(cand_id=cand, source=source, n_road=int((df.kind == "road").sum()),
                              n_industrial=int((df.kind == "industrial").sum()), road_km=round(km, 2),
                              bytes=dest.stat().st_size, written=time.strftime("%Y-%m-%dT%H:%M:%S"))])
    old = pd.read_csv(prov) if prov.exists() else None
    write_df(prov, line if old is None else pd.concat([old[old.cand_id != cand], line]))
    return df, km


def _lines_only(c):
    from shapely.geometry import MultiLineString
    ls = [x for x in getattr(c, "geoms", [c]) if x.geom_type == "LineString"]
    ls += [y for x in getattr(c, "geoms", []) if x.geom_type == "MultiLineString" for y in x.geoms]
    return MultiLineString(ls) if ls else None


def _polys_only(c):
    from shapely.geometry import MultiPolygon
    ps = [x for x in getattr(c, "geoms", [c]) if x.geom_type == "Polygon"]
    ps += [y for x in getattr(c, "geoms", []) if x.geom_type == "MultiPolygon" for y in x.geoms]
    return MultiPolygon(ps) if ps else None


def _osmt_local_pass(reg, cands, need, tag):
    """One tag-filtered pyosmium pass over a local extract for all its centres (pattern: paper1_osm_local.py; the
    EntityFilter/KeyFilter after with_areas keeps multipolygon relations: checked on ningxia, same counts unfiltered).
    Node locations in memory (flex_mem): a sparse_file_array store stays open on Windows and would leave GBs on disk."""
    import gc
    import osmium
    from shapely import wkb
    from shapely.prepared import prep
    base = osmium.io.Reader(str(reg["pbf"]), osmium.osm.NOTHING).header().get("osmosis_replication_timestamp", "")
    env = {c: need[c][0].bounds for c in cands}
    pg = {c: prep(need[c][0]) for c in cands}
    got = {c: [] for c in cands}
    wf = osmium.geom.WKBFactory()
    fp = (osmium.FileProcessor(str(reg["pbf"])).with_locations("flex_mem")
          .with_areas(osmium.filter.TagFilter(("landuse", "industrial")))
          .with_filter(osmium.filter.EntityFilter(osmium.osm.WAY | osmium.osm.AREA))
          .with_filter(osmium.filter.KeyFilter("highway", "landuse")))
    t0 = time.time()
    for o in fp:
        try:
            if o.is_area():
                if o.tags.get("landuse") != "industrial":
                    continue
                g = wkb.loads(wf.create_multipolygon(o), hex=True)
                rec = ("way" if o.from_way() else "relation", o.orig_id(), "industrial", None)
            elif o.is_way() and o.tags.get("highway") in OSMT_ROAD:
                g = wkb.loads(wf.create_linestring(o), hex=True)
                rec = ("way", o.id, "road", o.tags.get("highway"))
            else:
                continue
        except Exception:                                        # noqa: BLE001  (invalid/missing locations)
            continue
        w, s, e, n = g.bounds
        for c in cands:
            W, S_, E, N = env[c]
            if e < W or w > E or n < S_ or s > N:
                continue
            if pg[c].intersects(g):
                got[c].append((*rec, g))
    del fp
    gc.collect()
    log(f"  osm_targeted local {reg['id']} ({reg['mb']:.0f} MB): pass {(time.time() - t0) / 60:.1f} min")
    for c in cands:
        df, km = _osmt_write(c, need[c][0], got[c], f"local:{reg['id']}@{base}", tag)
        log(f"    {c}: {int((df.kind == 'road').sum())} road ways ({km:.0f} km), "
            f"{int((df.kind == 'industrial').sum())} industrial")


def _osmt_overpass_centre(c, g, tag):
    from shapely.geometry import box
    feats, bases, eps, nb = [], set(), set(), 0
    for b in _osmt_tiles(g):
        els, base, ep, n = _overpass_get(b)
        feats += _overpass_features(els)
        bases.add(base)
        eps.add(ep.split("/")[2])
        nb += n
    df, km = _osmt_write(c, g, feats, f"overpass:{'|'.join(sorted(eps))}@{'|'.join(sorted(map(str, bases)))}", tag)
    log(f"    {c}: overpass {mb(nb)} -> {int((df.kind == 'road').sum())} road ways ({km:.0f} km), "
        f"{int((df.kind == 'industrial').sum())} industrial")
    return nb


def osm_targeted(dry, only=None):
    """Replaces `osm` (2026-12-17). Major roads (motorway, trunk, primary, secondary, + links) and landuse=industrial,
    clipped to each centre's need area = UC polygon (+2 km; the 10 km disc before UCDB exists) united with a 1 km disc
    around each of its monitoring sites. Local Geofabrik extracts where one contains the need area; the Overpass API
    otherwise. Then the GRIP4 road-density rasters (~11 MB) as a density-only fallback. `only` = cand_ids (testing)."""
    tag, rows = geometry()
    if only:
        rows = [r for r in rows if r["cand_id"] in only]
    need = _osmt_need(rows)
    done = {c for c in need if (OSMT / tag / f"{c}.parquet").exists()}
    todo = {c: v for c, v in need.items() if c not in done}
    local, over = _osmt_plan(todo)
    tiles = {c: _osmt_tiles(todo[c][0]) for c in over}
    n_req = sum(len(v) for v in tiles.values())
    est = sum(_tile_km2(b) for v in tiles.values() for b in v) * OSMT_EST_KB_PER_KM2 * 1e3
    n_loc = sum(len(v[1]) for v in local.values())
    log(f"  osm_targeted [{tag}]: {len(need)} centres, {len(done)} done; local {n_loc} centres in {len(local)} extracts "
        f"({sum(v[0]['mb'] for v in local.values()) / 1e3:.1f} GB read, nothing downloaded); Overpass {len(over)} "
        f"centres, {n_req} tile requests, ~{est / 1e6:.0f} MB transfer (output: clipped GeoParquet, a few MB)")
    if dry:
        note_size("osm_targeted", est)
        for i, (r, cs) in sorted(local.items(), key=lambda x: x[1][0]["mb"]):
            log(f"    local {i}: {len(cs)} centres, {r['mb']:.0f} MB pass")
        big = sorted(tiles.items(), key=lambda x: -len(x[1]))[:5]
        log("    largest Overpass centres (tiles): " + ", ".join(f"{c} {len(v)}" for c, v in big))
        for f in GRIP4_FILES:
            dest = OSMT / "grip4" / f"{f}.zip"
            if not dest.exists():
                code, n = head(GRIP4.format(f))
                note_size("osm_targeted", n)
                log(f"    grip4 {f}.zip: HEAD {code} {mb(n)}")
        return DONE
    status = DONE
    for i, (r, cs) in sorted(local.items(), key=lambda x: x[1][0]["mb"]):
        guard()
        try:
            _osmt_local_pass(r, cs, need, tag)
        except SystemExit:
            raise
        except Exception as e:                                           # noqa: BLE001
            log(f"  osm_targeted local {i}: FAILED {type(e).__name__}: {str(e)[:160]} (pending)")
            status = PENDING
    for c in over:
        guard()
        try:
            _osmt_overpass_centre(c, todo[c][0], tag)
        except SystemExit:
            raise
        except Exception as e:                                           # noqa: BLE001
            log(f"  osm_targeted {c}: FAILED {type(e).__name__}: {str(e)[:160]} (pending)")
            status = PENDING
    if only is None:
        st = simple_files("osm_targeted", [(GRIP4.format(f), OSMT / "grip4" / f"{f}.zip") for f in GRIP4_FILES], dry)
        status = PENDING if st == PENDING else status
    return status


def turkiye(dry):
    """SİM (sim.csb.gov.tr). Checked 2026-12-17: /robots.txt is not served (an HTML page comes back, so no rule
    either way); no published terms of use or API; the Veri Bankası export is a CSRF-protected interactive form whose
    station list is loaded by script. Automating it would mean reverse-engineering an interactive form without a
    stated permission, so it is not done."""
    r = S.get("https://sim.csb.gov.tr/robots.txt", timeout=60)
    is_robots = r.ok and "text/plain" in r.headers.get("Content-Type", "") and "<html" not in r.text[:500].lower()
    dis = is_robots and re.search(r"(?im)^\s*disallow:\s*/\s*$", r.text)
    log(f"  turkiye: robots.txt {'served' if is_robots else 'not served (HTML page)'}; "
        f"{'disallows /' if dis else 'no disallow rule'}; no terms of use or API found")
    log("  turkiye: SKIPPED - the only bulk route is the interactive Veri Bankası form (CSRF token, script-loaded "
        "station list). User action: export PM2.5 hourly 2023-07..2026-06 per station from "
        "sim.csb.gov.tr/STN/STN_Report/StationDataDownloadNew (or ask CSB for bulk access) into "
        f"{RAW / 'turkiye'}")
    return SKIPPED


# ── fireworks / festival days ─────────────────────────────────────────────────────────────────
FEST = [  # (regex on holidays-package names, event, kind)
    (r"Diwali|Deepavali", "Diwali", "fireworks"),
    (r"^Korean New Year$", "Lunar New Year", "fireworks"),        # KR day 1 (KASI calendar in `holidays`)
    (r"Eid al-Fitr|Eid al-Adha|Hari Raya|Bayram", "Eid", "festival"),
    (r"^New Year's Eve", "New Year's Eve", "fireworks"),
]
# Fixed-date national days with customary public fireworks, by statute (date is the law's date, not observed shift).
NATIONAL = {"US": [("07-04", "Independence Day")], "CA": [("07-01", "Canada Day")], "FR": [("07-14", "Fête nationale")],
            "MX": [("09-15", "Grito de Independencia (eve)"), ("09-16", "Independence Day")],
            "CL": [("09-18", "Fiestas Patrias"), ("09-19", "Día de las Glorias del Ejército")],
            "AU": [("01-26", "Australia Day")], "CN": [("10-01", "National Day")], "TW": [("10-10", "National Day")],
            "SG": [("08-09", "National Day")], "IS": [("01-06", "Þrettándinn (Twelfth Night bonfires)")],
            "GB": [("11-05", "Bonfire Night")], "IN": [("08-15", "Independence Day")],
            "KR": [], "JP": [], "TH": [], "HK": [("07-01", "HKSAR Establishment Day"), ("10-01", "National Day")]}
NATIONAL_SRC = {"GB": "custom (Gunpowder Plot anniversary), not a statutory holiday",
                "IS": "custom (Þrettándinn), not a statutory holiday",
                "MX": "Ley sobre el Escudo, la Bandera y el Himno Nacionales, art. 18 (15-16 Sep)"}
# Lunar New Year day 1 (1st day of the 1st lunar month, UTC+8 calendar) from the Hong Kong Observatory
# Gregorian-Lunar conversion tables. Used for CN/TW/HK/SG: the `holidays` CN calendar lists the official DAYS OFF
# (2027 starts on 02-08), not the festival day. KR comes from `holidays` (KASI, UTC+9; may differ by a day).
LNY_DAY1 = ["2023-01-22", "2024-02-10", "2025-01-29", "2026-02-17", "2027-02-06", "2028-01-26"]
LNY_SRC = "Hong Kong Observatory Gregorian-Lunar calendar conversion table"
# Cross-check against officially gazetted dates; a disagreement stops the build.
CHECK = {("IN", "Diwali"): ["2023-11-12", "2024-10-31", "2025-10-20"],          # GoI DoPT gazetted holiday lists
         ("SG", "Lunar New Year"): ["2023-01-22", "2024-02-10", "2025-01-29"],  # MOM public-holiday lists
         ("KR", "Lunar New Year"): ["2023-01-22", "2024-02-10", "2025-01-29"]}
ISO3 = dict(AT="AUT", AU="AUS", BE="BEL", CA="CAN", CL="CHL", CN="CHN", CO="COL", CZ="CZE", DE="DEU", ES="ESP",
            FI="FIN", FR="FRA", GB="GBR", GR="GRC", HK="HKG", HU="HUN", IE="IRL", IN="IND", IS="ISL", IT="ITA",
            JP="JPN", KR="KOR", MK="MKD", MT="MLT", MX="MEX", NL="NLD", NO="NOR", PL="POL", PT="PRT", RO="ROU",
            RS="SRB", SE="SWE", SG="SGP", SI="SVN", SK="SVK", TH="THA", TW="TWN", US="USA", XK="XKX")


def fireworks(dry):
    """static/fireworks_days.csv 2023-2028 (plan §5.1; frozen at p1v2-spec, before panel PM2.5 is loaded).
    Rows: date (local), iso, event, kind, source, estimated. NYE is flagged on Dec 31 AND Jan 1 (fireworks straddle
    local midnight). Lunar New Year: eve + day 1 (and day 15, Lantern Festival, for CN/TW/HK)."""
    import holidays
    dest = STATIC / "fireworks_days.csv"
    if dest.exists():
        log("  fireworks: cached (frozen file; delete by hand to rebuild)")
        return DONE
    isos = sorted(centres().iso.unique())
    rows = []
    hv = holidays.__version__
    for iso in isos:
        try:
            h = holidays.country_holidays(iso, years=range(2023, 2029), language="en_US")
        except Exception:                                                # noqa: BLE001
            try:
                h = holidays.country_holidays(iso, years=range(2023, 2029))
            except Exception as e:                                       # noqa: BLE001
                log(f"  fireworks {iso}: no holidays calendar ({type(e).__name__}); NYE only")
                h = {}
        for d, name in sorted(h.items()):
            if "observed" in name.lower() or "in lieu" in name.lower() or "alternative" in name.lower():
                continue
            for rx, ev, kind in FEST:
                if re.search(rx, name, re.I):
                    rows.append(dict(date=str(d), iso=iso, event=ev, kind=kind,
                                     source=f"python holidays {hv} ({iso}: '{name}')",
                                     estimated="estimated" in name.lower()))
        for y in range(2023, 2029):
            rows.append(dict(date=f"{y}-12-31", iso=iso, event="New Year's Eve", kind="fireworks",
                             source="Gregorian calendar; midnight fireworks", estimated=False))
            rows.append(dict(date=f"{y}-01-01", iso=iso, event="New Year (after midnight)", kind="fireworks",
                             source="Gregorian calendar; midnight fireworks", estimated=False))
            for md, ev in NATIONAL.get(iso, []):
                rows.append(dict(date=f"{y}-{md}", iso=iso, event=ev, kind="fireworks",
                                 source=NATIONAL_SRC.get(iso, f"statutory fixed date (python holidays {hv} lists it)"),
                                 estimated=False))
    for iso in [i for i in ("CN", "TW", "HK", "SG") if i in isos]:
        for d in LNY_DAY1:
            rows.append(dict(date=d, iso=iso, event="Lunar New Year", kind="fireworks", source=LNY_SRC,
                             estimated=False))
    D = pd.DataFrame(rows)
    # Lunar New Year's Eve (day before day 1; fireworks peak at midnight) and, for CN/TW/HK, the Lantern Festival
    # (15th day of the 1st lunar month = day 1 + 14)
    extra = []
    for r in D[D.event == "Lunar New Year"].itertuples():
        d = pd.Timestamp(r.date)
        extra.append(dict(date=str((d - pd.Timedelta(days=1)).date()), iso=r.iso, event="Lunar New Year's Eve",
                          kind="fireworks", source=f"day before day 1 ({r.source})", estimated=False))
        if r.iso in ("CN", "TW", "HK"):
            extra.append(dict(date=str((d + pd.Timedelta(days=14)).date()), iso=r.iso, event="Lantern Festival",
                              kind="fireworks", source=f"day 1 + 14 ({r.source})", estimated=False))
    D = pd.concat([D, pd.DataFrame(extra)], ignore_index=True)
    D = D.drop_duplicates(["date", "iso", "event"]).sort_values(["iso", "date"]).reset_index(drop=True)
    for (iso, ev), dates in CHECK.items():
        got = set(D[(D.iso == iso) & (D.event == ev)].date)
        miss = [d for d in dates if d not in got]
        if miss:
            raise RuntimeError(f"fireworks: {iso} {ev} disagrees with the official cross-check table: missing {miss}")
    log(f"  fireworks: {len(D)} rows, {D.iso.nunique()} countries, {D.estimated.sum()} estimated (Islamic calendar); "
        f"cross-checks passed ({len(CHECK)} series)")
    if dry:
        return DONE
    write_df(dest, D)
    return DONE


# ── local-day aggregation ─────────────────────────────────────────────────────────────────────
def aggregate(dry):
    """drivers/<tag>/<src>/raw/*.csv (UTC, sums) -> drivers/<tag>/<src>_daily.parquet (local day, DST-aware)."""
    import numpy as np
    from timezonefinder import TimezoneFinder
    tag, rows = geometry()
    tf = TimezoneFinder()
    tz = {r["cand_id"]: tf.timezone_at(lng=r["lon"], lat=r["lat"]) or "UTC" for r in rows}
    status = DONE
    for d in sorted((DRV / tag).glob("*/raw")):
        src = d.parent.name
        files = sorted(d.glob("*.csv"))
        dest = DRV / tag / f"{src}_daily.parquet"
        if not files or src in ("ghs_built", "dem", "viirs"):
            continue
        sig = f"{len(files)}:{max(f.stat().st_mtime for f in files):.0f}"
        mark = dest.with_suffix(".sig")
        if dest.exists() and mark.exists() and mark.read_text() == sig:
            continue
        log(f"  aggregate {src}: {len(files)} monthly files")
        if dry:
            continue
        guard()
        X = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
        if "kind" in X.columns:
            X = X[X.kind.fillna("uc") == "uc"]
        X["t"] = pd.to_datetime(X.t_ms, unit="ms", utc=True)
        wcol = "w_valid" if "w_valid" in X.columns else ("w" if "w" in X.columns else None)
        vals = {}
        for c in [c for c in X.columns if c.endswith("_ws")]:
            vals[c[:-3]] = X[c] / X[wcol].replace(0, np.nan)
        for c in ("fire", "fire_c50", "n_valid", "n_all", "w_valid", "w_all", "r_km"):
            if c in X.columns:
                vals[c] = X[c]
        V = pd.DataFrame(vals)
        V["cand_id"] = X.cand_id.values
        V["local_date"], V["local_hour"] = None, -1
        zones = X.cand_id.map(tz).fillna("UTC").values
        for z in pd.unique(zones):                                       # vectorised per time zone (DST-aware)
            m = zones == z
            lt = X.t[m].dt.tz_convert(z)
            V.loc[m, "local_date"] = lt.dt.date.values
            V.loc[m, "local_hour"] = lt.dt.hour.values
        keys = ["cand_id", "local_date"] + (["r_km"] if "r_km" in V.columns else [])
        num = [c for c in V.columns if c not in keys + ["local_hour"]]
        agg = V.groupby(keys)[num].agg(["mean", "min", "max", "count"])
        agg.columns = [f"{a}_{b}" for a, b in agg.columns]
        agg = agg.reset_index()
        if "boundary_layer_height" in V.columns:                          # plan: BLH min 00-06 local
            n = V[V.local_hour < 6].groupby(keys).boundary_layer_height.min().rename("blh_min_0006")
            agg = agg.merge(n.reset_index(), on=keys, how="left")
        # daily totals in mm: ERA5 tp is metres per hour; IMERG is a rate (mm/h) per 30-min step
        for c, f in (("total_precipitation", 1000.0), ("precipitation", 0.5)):
            if c in V.columns:
                s = (V.groupby(keys)[c].sum(min_count=1) * f).rename(f"{c}_mm").reset_index()
                agg = agg.merge(s, on=keys, how="left")
        agg["tz"] = agg.cand_id.map(tz)
        agg["geom_tag"] = tag
        write_df(dest, agg)
        mark.write_text(sig)
        log(f"  aggregate {src}: {len(agg):,} centre-days -> {dest.name}")
    return status


def gee_drain(dry):
    """After everything else: poll the Earth Engine export queues until all are downloaded or the window closes."""
    if dry:
        return DONE
    srcs = [s for s in GEE_ITEMS]
    for _ in range(10_000):
        res = {}
        for s in srcs:
            try:
                res[s] = FUNCS[s](False)
            except SystemExit:
                raise
            except Exception as e:                                       # noqa: BLE001
                log(f"  drain {s}: {type(e).__name__}: {str(e)[:120]}")
                res[s] = PENDING
        srcs = [s for s, v in res.items() if v == PENDING]
        if not srcs:
            return DONE
        log(f"  drain: still waiting on {srcs}")
        guard()
        time.sleep(POLL_S)
        guard()
    return PENDING


# priority (13_downloads.csv) then size
ORDER = [
    # priority 1
    "fireworks", "ucdb", "aqs_meta", "eea_meta", "japan_sites", "korea_sites", "victoria", "hk_epic", "turkiye",
    "ghs_pop",
    # priority 2
    "natearth", "worldbank", "gppd", "ghs_built", "dem", "viirs", "imerg", "cams_nrt", "era5", "edgar", "koppen",
    "merra2", "gfas", "osm_targeted",
    # priority 3
    "oni", "who_gho", "landscan", "maiac", "geoscf", "firms", "firms_viirs", "cams_glob_ant", "era5_pl", "worldpop",
    # local finish
    "gee_drain", "aggregate",
]
GEE_ITEMS = ["ghs_built", "dem", "viirs", "imerg", "cams_nrt", "era5", "merra2", "maiac", "geoscf", "firms"]
EXPLICIT_ONLY = ["osm"]   # deprecated: 93 Geofabrik extracts, ~23.6 GB; never part of `all`
FUNCS = {k: globals()[k] for k in ORDER + EXPLICIT_ONLY}


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("item", choices=ORDER + EXPLICIT_ONLY + ["all"])
    a = ap.parse_args()
    items = ORDER if a.item == "all" else [a.item]
    dl = night_guard.deadline()
    log(f"p1v2_fetch2 {'DRY RUN ' if a.dry_run else ''}{len(items)} items; window {W0.date()} -> {W1.date()}; "
        f"deadline {'none' if dl is None else time.strftime('%H:%M', time.localtime(dl))}")
    res = {}
    for s in items:
        log(f"== {s}")
        try:
            res[s] = FUNCS[s](a.dry_run)
        except SystemExit:
            raise                                                        # night_guard: exit 75
        except Exception as e:                                           # noqa: BLE001
            log(f"  {s}: ERROR {type(e).__name__}: {str(e)[:240]} (left pending)")
            res[s] = PENDING
    log("summary: " + ", ".join(f"{k}={v}" for k, v in res.items()))
    if a.dry_run:
        tot = sum(SIZES.values())
        log("sizes (estimated, bytes not yet local): " + ", ".join(f"{k} {v / 1e9:.2f} GB" for k, v in
                                                                     sorted(SIZES.items(), key=lambda x: -x[1])))
        log(f"total estimated {tot / 1e9:.2f} GB")
    return 3 if PENDING in res.values() else 0


if __name__ == "__main__":
    sys.exit(main())
