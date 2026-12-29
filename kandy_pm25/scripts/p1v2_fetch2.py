"""p1v2_fetch2.py -- the remaining Paper 1 v2 acquisitions (docs/p1v2_plan/13_downloads.csv; plan 12_INTEGRATED_PLAN_v2.md).

Companion to p1v2_fetch.py (station feeds; NOT edited here). Same contract: every unit is written atomically (temp file +
os.replace), an existing output means the unit is done, `night_guard.check()` runs before each unit (exit 75 when the
night window closes), a source that fails is logged and left PENDING without blocking the others.

Failure containment (2026-12-19, after a night lost to one item): every item has a circuit breaker (BREAKER_N consecutive
failures -> PENDING, next item); an Earth Engine or CDS/ADS unit whose remote job failed UNIT_MAX_FAILS times is not
resubmitted; the long items have a wall-clock budget per run (ITEM_BUDGET_S); CDS/ADS get one job at a time over
all items (ds_busy). --dry-run checks metadata (HEAD, catalogue, asset info, CDS/ADS cost estimates) AND runs one real test
unit per item where cheap: Earth Engine series = one centre x one day computed synchronously and passed through the
local-day aggregation; static reductions = one centre; clips = one clip. Nothing is stored in a dry run.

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
import contextlib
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


BREAKER_N = 5               # consecutive failures that stop an item for this run (left PENDING; next item starts)
UNIT_MAX_FAILS = 3          # an Earth Engine / CDS unit whose task failed this often is not resubmitted (PENDING)
ITEM_BUDGET_S = {           # wall-clock cap per item per run, so one long item cannot starve the rest of the night
    "osm_targeted": 150 * 60, "ghs_pop": 100 * 60, "landscan": 30 * 60, "worldpop": 90 * 60,
}
_ITEM_DEADLINE: float | None = None


class ItemBudget(BaseException):
    """Raised by guard() when the current item has used its ITEM_BUDGET_S; main() marks the item PENDING."""


class Breaker:
    """N consecutive failures -> tripped. ok() resets the count."""

    def __init__(self, item: str, n: int = BREAKER_N):
        self.item, self.n, self.k = item, n, 0

    def ok(self) -> None:
        self.k = 0

    def fail(self) -> bool:
        self.k += 1
        if self.k >= self.n:
            log(f"  {self.item}: {self.n} consecutive failures - circuit breaker, item left PENDING, moving on")
            return True
        return False


def guard() -> None:
    night_guard.check(MARGIN_S)
    if _ITEM_DEADLINE is not None and time.time() > _ITEM_DEADLINE:
        raise ItemBudget("item time budget used")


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
    br = Breaker(item)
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
                if br.fail():
                    break
            else:
                br.ok()
            continue
        guard()
        try:
            log(f"  {item} {dest.name}: {mb(download(url, dest))}")
            br.ok()
        except Exception as e:                                           # noqa: BLE001
            log(f"  {item} {dest.name}: FAILED {type(e).__name__}: {str(e)[:120]} (pending)")
            status = PENDING
            if br.fail():
                break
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
# Supplementary city sets. A finished weather file holds every city for one time block, so a city added to the main
# list later would be missing from the finished blocks without any error. Each set therefore has its own list, polygons
# and output folders (tag ucdb_<set>); `supplement` runs it inside `all`.
# 'popfix' (2026-12-24) re-exports the population-weighted series of the coastal cities whose first exports counted
# GHS-POP's no-data value (-200, water) as population; its rows REPLACE theirs (scripts/p1v2_popfix.py, popfix_cities()).
SETS = ("add13", "popfix")
POPFIX_ITEMS = ("ghs_built", "viirs", "imerg", "cams_nrt", "era5", "merra2", "maiac", "geoscf", "aggregate")
_SET = ""


@contextlib.contextmanager
def use_set(name: str):
    global _SET
    old, _SET = _SET, name
    try:
        yield
    finally:
        _SET = old


def sfx() -> str:
    return f"_{_SET}" if _SET else ""


def popfix_cities() -> set:
    """Cities whose population-weighted exports in the other sets are superseded by the 'popfix' set."""
    p = P1 / "candidate_centres_popfix.csv"
    return set(pd.read_csv(p, dtype={"cand_id": str}).cand_id) if p.exists() else set()


def centres() -> pd.DataFrame:
    return pd.read_csv(P1 / f"candidate_centres{sfx()}.csv")


def poly_path() -> Path:
    return STATIC / f"uc_polygons{sfx()}.geojson"


def ucdb_gpkg() -> Path | None:
    g = sorted((RAW / "ucdb").glob("**/*.gpkg"))
    return g[0] if g else None


_GEOM: dict = {}


def geometry() -> tuple[str, list[dict]]:
    """(tag, [{cand_id, lon, lat, geom (GeoJSON, EPSG:4326), geom_src}]); cached per process and per polygon state."""
    key = (_SET, poly_path().exists() or ucdb_gpkg() is not None)
    if key not in _GEOM:
        _GEOM[key] = _geometry()
    return _GEOM[key]


def _geometry() -> tuple[str, list[dict]]:
    C = centres()
    poly = poly_path()
    if ucdb_gpkg() is not None and not poly.exists():
        build_uc_polygons()
    if poly.exists():
        fc = json.loads(poly.read_text(encoding="utf-8"))
        return "ucdb" + sfx(), [dict(f["properties"], geom=f["geometry"]) for f in fc["features"]]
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
    write_bytes(poly_path(), json.dumps(dict(type="FeatureCollection", features=feats)).encode())
    n = sum(f["properties"]["geom_src"].startswith("ucdb") for f in feats)
    log(f"  uc_polygons: {n}/{len(feats)} centres matched to a UCDB polygon (layer {lay}); rest keep the "
        f"{BUFFER_KM:g} km disc")


# One latitude band for the CDS/ADS files: every centre plus 3 degrees (> 300 km), all longitudes.
DS_AREA = [70, -180, -48, 180]                                          # north, west, south, east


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


def pop_mask(img):
    """GHS-POP stores no-data (water) as -200 INSIDE the band. The clips drop it since 2026-12-20; the weights of the
    server-side averages did not until 2026-12-24, which bent or reversed the averages of coastal cities."""
    return img.updateMask(img.gte(0))


def ee_pop():
    ee = ee_init()
    return pop_mask(ee.ImageCollection("JRC/GHSL/P2023A/GHS_POP").filterDate("2025-01-01", "2026-01-01").first()
                    .select("population_count")).rename("w")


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


INFLIGHT: dict[str, int] = {}     # item -> export tasks submitted and not yet terminal (read by gee_drain)


class GeeTable:
    """One Drive table per unit (a month, or 'static'); state in <dir>/tasks.json; output <dir>/raw/<unit>.csv.

    Circuit breakers: a unit whose export FAILED UNIT_MAX_FAILS times is not resubmitted (logged, PENDING; delete its
    `fails` entry in tasks.json to retry); BREAKER_N consecutive submit errors stop submitting for this run."""

    def __init__(self, name: str, units: list[str], build, tag: str, sel: list[str] | None = None):
        self.name, self.base_units, self.build, self.tag, self.sel = name, units, build, tag, sel
        self.dir = DRV / tag / name
        self.state_f = self.dir / "tasks.json"
        self.split = set(read_json(self.state_f, {}).get("_split", []))

    @property
    def units(self):
        """Quarter units, except a quarter whose export failed, which is split into its months."""
        out = []
        for u in self.base_units:
            out += unit_months(u) if u in self.split else [u]
        return out

    def out(self, u):
        return self.dir / "raw" / f"{u}.csv"

    def prefix(self, u):
        return f"p1v2_{self.name}_{self.tag}_{u}"

    def selectors(self, fc):
        """Explicit column list when the item gives one (cheap, and keeps columns that the first feature lacks, e.g.
        the CAMS centroid rows); else all property names of the first feature except system:* (computes one row)."""
        if self.sel:
            return list(self.sel)
        names = ee_init().Feature(fc.first()).propertyNames().getInfo()
        return [x for x in names if not x.startswith("system:")]

    def todo(self):
        return [u for u in self.units if not self.out(u).exists()]

    def run(self, dry: bool, max_submit: int | None = None) -> str:
        """Submit / poll / download. Free Drive space is checked before submitting (exports are kept small: no
        system:index or geometry column), and an export is moved to the Drive TRASH (reversible) once its local copy
        has parsed."""
        todo = self.todo()
        st = read_json(self.state_f, {})
        fails = st.setdefault("_fails", {})
        self.split = set(st.setdefault("_split", []))
        log(f"  {self.name} [{self.tag}]: {len(self.units)} units, {len(self.units) - len(todo)} done, {len(todo)} left; "
            f"{sum(1 for u in todo if u in st)} tasks already submitted")
        INFLIGHT[self.name + sfx()] = 0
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
            if u not in st:
                continue
            s = status.get(st[u]["task"])
            if s is None or s["state"] == "UNKNOWN":
                log(f"  {self.name} {u}: task {st[u]['task']} unknown to Earth Engine (resubmitting)")
                st.pop(u)
            elif s["state"] == "COMPLETED":
                ready.append(u)
            elif s["state"] in ("FAILED", "CANCELLED"):
                fails[u] = fails.get(u, 0) + 1
                log(f"  {self.name} {u}: task {s['state']} ({fails[u]}/{UNIT_MAX_FAILS}): "
                    f"{s.get('error_message', '')[:200]}")
                st.pop(u)
                if (u[:1] == "Y" or "Q" in u) and s["state"] == "FAILED":   # a failed quarter is retried as three months
                    self.split.add(u)
                    st["_split"] = sorted(self.split)
                    log(f"  {self.name} {u}: split into months {unit_months(u)}")
            else:
                INFLIGHT[self.name + sfx()] += 1
        if ready:
            files = drive_files(f"p1v2_{self.name}_{self.tag}_")
            svc = drive_service()
            for u in ready:
                fid = files.get(self.prefix(u))
                if not fid:
                    # Drive listing can lag the task by a minute; give it UNIT_MAX_FAILS polls, then resubmit
                    st[u]["nofile"] = st[u].get("nofile", 0) + 1
                    log(f"  {self.name} {u}: task COMPLETED but no Drive file yet (poll {st[u]['nofile']})")
                    if st[u]["nofile"] > UNIT_MAX_FAILS:
                        fails[u] = fails.get(u, 0) + 1
                        st.pop(u)
                    else:
                        INFLIGHT[self.name + sfx()] += 1
                    continue
                guard()
                data = svc.files().get_media(fileId=fid).execute()
                pd.read_csv(io.BytesIO(data), nrows=5)                   # must parse before it lands
                write_bytes(self.out(u), data)
                st.pop(u)
                log(f"  {self.name} {u}: {mb(len(data))}")
                try:
                    svc.files().update(fileId=fid, body={"trashed": True}).execute()
                except Exception as e:                                   # noqa: BLE001
                    log(f"  {self.name} {u}: could not move the Drive copy to trash ({type(e).__name__})")
        write_json(self.state_f, st)
        if max_submit is None:                                       # keep at most GEE_MAX_INFLIGHT per item queued,
            max_submit = max(0, GEE_MAX_INFLIGHT - INFLIGHT[self.name + sfx()])  # so the FIFO queue interleaves the items
        n = 0
        free = drive_free_gb()
        if free is None:
            log(f"  {self.name}: Drive quota unreadable; submitting anyway")
        elif free < DRIVE_MIN_FREE_GB:
            log(f"  {self.name}: Drive has {free:.1f} GB free (< {DRIVE_MIN_FREE_GB} GB); no new exports this run. "
                "User action if this persists: empty the Drive trash (finished exports are moved there).")
            max_submit = 0
        gave_up = [u for u in self.todo() if u not in st and fails.get(u, 0) >= UNIT_MAX_FAILS]
        if gave_up:
            log(f"  {self.name}: {len(gave_up)} units failed {UNIT_MAX_FAILS}x and are not resubmitted: {gave_up[:6]}")
        br = Breaker(self.name)
        for u in self.todo():
            if u in st or u in gave_up or n >= max_submit:
                continue
            guard()
            try:
                fc = self.build(u)
                task = ee.batch.Export.table.toDrive(collection=fc, description=self.prefix(u)[:100],
                                                     folder=GEE_FOLDER, fileNamePrefix=self.prefix(u),
                                                     fileFormat="CSV", selectors=self.selectors(fc))
                task.start()
                br.ok()
            except (SystemExit, ItemBudget):
                raise
            except Exception as e:                                       # noqa: BLE001
                log(f"  {self.name} {u}: submit FAILED {type(e).__name__}: {str(e)[:200]}")
                if br.fail():
                    break
                continue
            st[u] = {"task": task.id, "submitted": time.strftime("%Y-%m-%d %H:%M:%S")}
            write_json(self.state_f, st)
            n += 1
            INFLIGHT[self.name + sfx()] += 1
        if n:
            log(f"  {self.name}: submitted {n} export tasks")
        write_json(self.state_f, st)
        return DONE if not self.todo() else PENDING


GEE_MAX_INFLIGHT = 4        # export tasks queued per item at a time (drain tops up): the Earth Engine batch queue is
                            # FIFO and dispatched ~1 task per 15 min on 2026-12-19, so one item must not fill it


def month_units():
    """Export units: calendar QUARTERS clipped to MONTHS (13 per series instead of 38: on 2026-12-19 the batch queue,
    not compute, was the bottleneck). A quarter whose export fails is split into months (GeeTable)."""
    if _SET:                                    # a few cities: one export per calendar year, 'Y2024'
        return [f"Y{y}" for y in sorted({p.year for p in MONTHS})]
    return [str(q) for q in pd.period_range(MONTHS[0], MONTHS[-1], freq="Q")]


def unit_months(u) -> list[str]:
    a, b = month_bounds(u)
    return [m.strftime("%Y%m") for m in pd.period_range(a, b - pd.Timedelta(days=1), freq="M")]


_PROBE_DAY = False     # dry-run test unit: month_range() returns the first DAY of the unit only


def month_bounds(u) -> tuple[pd.Timestamp, pd.Timestamp]:
    """[start, end) of a unit: 'YYYYQn' or 'Yyyyy' (both clipped to MONTHS), or 'YYYYMM'."""
    if u[:1] == "Y" or "Q" in u:
        q = pd.Period(u[1:], "Y") if u[:1] == "Y" else pd.Period(u, "Q")
        a = max(q.start_time, MONTHS[0].start_time)
        b = min((q + 1).start_time, (MONTHS[-1] + 1).start_time)
    else:
        p = pd.Period(u, "M")
        a, b = p.start_time, (p + 1).start_time
    return a, (a + pd.Timedelta(days=1)) if _PROBE_DAY else b


def month_range(u):
    ee = ee_init()
    a, b = month_bounds(u)
    return ee.Date(a.strftime("%Y-%m-%d")), ee.Date(b.strftime("%Y-%m-%d"))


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


PROBE_CAND = "px_AT_+047.07_+0015.43"     # dry-run test centre (Graz: populated, UTC+1 with DST)


def probe_rows(rows):
    return [r for r in rows if r["cand_id"] == PROBE_CAND] or rows[:1]


def gee_probe(name, fc_fn, sel, rows, src=None) -> bool:
    """Dry-run test unit: ONE centre x ONE day computed synchronously (getInfo; nothing exported or stored), checked
    against the export column list, then run through the same local-day aggregation as the real files."""
    global _PROBE_DAY
    import numpy as np
    _PROBE_DAY = True
    try:
        t0 = time.time()
        feats = fc_fn().getInfo()["features"]
    finally:
        _PROBE_DAY = False
    X = pd.DataFrame([f["properties"] for f in feats])
    if not len(X):
        log(f"  {name}: TEST UNIT returned no rows")
        return False
    if sel:
        X = X[[c for c in sel if c in X.columns]]
        miss = [c for c in sel if c not in X.columns and c not in _CENTROID_ONLY]
        if miss:
            log(f"  {name}: TEST UNIT export columns missing {miss}")
            return False
    D = daily_frame([X], src or name, _tz_map(rows), "uc")
    means = {c: float(f"{float(D[c].iloc[0]):.4g}") for c in D.columns if c.endswith(("_mean", "_mm"))} if D is not None \
        else {}
    ok = D is not None and any(np.isfinite(v) for v in means.values())
    if "kind" in X.columns:
        C = daily_frame([X], src or name, _tz_map(rows), "centroid")
        cm = {c: float(f"{float(C[c].iloc[0]):.4g}") for c in C.columns if c.endswith("_mean")} if C is not None else {}
        ok = ok and any(np.isfinite(v) for v in cm.values())
        log(f"  {name}: TEST UNIT centroid {str(cm)[:300]}")
    log(f"  {name}: TEST UNIT {len(X)} rows in {time.time() - t0:.0f} s -> "
        f"{'none' if D is None else len(D)} local days; {str(means)[:600]} -> {'OK' if ok else 'FAILED'}")
    return ok


_CENTROID_ONLY: set[str] = set()


def pw_sel(bands, extra=()):
    """Export columns of a popweighted() series."""
    return [f"{b}_ws" for b in bands] + ["w", "cand_id", "t_ms"] + list(extra)


def gee_series(name, asset, bands, build, dry, rows_per_unit, first=None, last=None, units=None, sel=None, src=None):
    tag, rows = geometry()
    units = units or month_units()
    if dry:
        ok = check_ic(asset, bands, first or MONTHS[0].start_time, last or (MONTHS[-1] + 1).start_time, name)
        cols = 2 * len(bands) + 3
        months = sum(len(unit_months(u)) for u in GeeTable(name, units, None, tag).todo())
        note_size(name, months * rows_per_unit * len(rows) * cols * 11)
        log(f"  {name}: geometry {tag} ({len(rows)} centres); {len(units)} quarterly Drive exports "
            f"(~{rows_per_unit * len(rows) * 3:,} rows each)")
        if not ok:
            log(f"  {name}: asset check FAILED (see above)")
            return PENDING
        pr = probe_rows(rows)
        u = units[len(units) // 2]
        if not gee_probe(name, lambda: build(u, ee_polys(pr), pr), sel, pr, src):
            return PENDING
    polys = None

    def b(u):
        nonlocal polys
        if polys is None:
            polys = ee_polys(rows)
        return build(u, polys, rows)
    return GeeTable(name, units, b, tag, sel=sel).run(dry)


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
    return gee_series("cams_nrt", "ECMWF/CAMS/NRT", CAMS_BANDS, build, dry, rows_per_unit=31 * 8 * 2,
                      sel=pw_sel(CAMS_BANDS, ("init", "fh", "kind")) + CAMS_BANDS)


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
    return gee_series("era5", "ECMWF/ERA5/HOURLY", ERA5_BANDS, build, dry, rows_per_unit=31 * 24,
                      sel=pw_sel(ERA5_BANDS))


def imerg(dry):
    """GPM IMERG V07 'precipitation' is a RATE (mm/h) on 30-min steps; hourly mm = mean of the two (gotcha #63)."""
    bands = ["precipitation"]

    def build(u, polys, rows):
        ee = ee_init()
        a, b = month_range(u)
        col = ee.ImageCollection("NASA/GPM_L3/IMERG_V07").filterDate(a, b).select(bands)
        return col.map(lambda img: popweighted(img, bands, polys, valid_band="precipitation")).flatten()
    return gee_series("imerg", "NASA/GPM_L3/IMERG_V07", bands, build, dry, rows_per_unit=31 * 48, sel=pw_sel(bands))


MERRA_BANDS = ["TOTEXTTAU", "DUEXTTAU", "OCEXTTAU", "BCEXTTAU", "SUEXTTAU", "SSEXTTAU", "DUSMASS25", "SO4SMASS"]


def merra2(dry):
    """M2T1NXAER is hosted on GEE (NASA/GSFC/MERRA/aer/2, checked 2026-12-17, through 2026-12): no Earthdata login."""
    def build(u, polys, rows):
        ee = ee_init()
        a, b = month_range(u)
        col = ee.ImageCollection("NASA/GSFC/MERRA/aer/2").filterDate(a, b).select(MERRA_BANDS)
        return col.map(lambda img: popweighted(img, MERRA_BANDS, polys)).flatten()
    return gee_series("merra2", "NASA/GSFC/MERRA/aer/2", MERRA_BANDS, build, dry, rows_per_unit=31 * 24,
                      sel=pw_sel(MERRA_BANDS))


def maiac(dry):
    """MCD19A2 granules -> one daily mean image (Terra+Aqua, QA bits 8-11 == 0 'best' [verify mask choice]); exports
    population-weighted AOD over valid pixels, the population share with a valid retrieval (the R17 'CAMS
    observability' input) and the valid area share."""
    def build(u, polys, rows):
        ee = ee_init()
        a, b = month_range(u)
        a0, b0 = month_bounds(u)
        days = ee.List([d.strftime("%Y-%m-%d") for d in pd.date_range(a0, b0 - pd.Timedelta(days=1))])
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
                      rows_per_unit=31, sel=["aod_ws", "w_valid", "w_all", "n_valid", "n_all", "cand_id", "t_ms"])


V1_END = pd.Timestamp("2026-01-02")
V2_START = pd.Timestamp("2025-08-05")      # first v2 analysis image 2025-08-04T09 UTC (checked 2026-12-17)


def geoscf(dry):
    """GEOS-CF (F1+ sensitivity only): v1 replay tavg1hr through 2026-01-02, then v2 analysis tavg1hr. Bands are
    the PM2.5 columns present in each version (matched by name)."""
    v1u = [u for u in month_units() if month_bounds(u)[0] < V1_END]
    v2u = [u for u in month_units() if month_bounds(u)[1] > V2_START]  # overlap gives a v1/v2 bridge
    res = []
    for ver, asset, units in [("v1", "NASA/GEOS-CF/v1/rpl/tavg1hr", v1u), ("v2", "NASA/GEOS-CF/v2/ana/tavg1hr", v2u)]:
        try:
            ee = ee_init()
            d0 = month_bounds(units[0])[0] if ver == "v1" else V2_START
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
        last = min(month_bounds(units[-1])[1], V1_END) if ver == "v1" else month_bounds(units[-1])[1]
        res.append(gee_series(f"geoscf_{ver}", asset, bands, build, dry, rows_per_unit=31 * 24, units=units,
                              first=d0, last=last, sel=pw_sel(bands)))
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
    sel = ["fire", "fire_c50", "r_km", "cand_id", "t_ms"]
    if dry:
        ok = check_ic("FIRMS", ["T21", "confidence"], MONTHS[0].start_time, (MONTHS[-1] + 1).start_time, "firms")
        note_size("firms", len(MONTHS) * 31 * 2 * len(rows) * 6 * 8)
        pr = probe_rows(rows)
        u = month_units()[len(month_units()) // 2]
        if not (ok and gee_probe("firms", lambda: build(u, None, pr), sel, pr)):
            return PENDING
    return GeeTable("firms", month_units(), lambda u: build(u, None), tag, sel=sel).run(dry)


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
def gee_static(name, build, dry, cols, sel=None):
    tag, rows = geometry()
    if dry:
        log(f"  {name}: geometry {tag} ({len(rows)} centres); 1 Drive export")
        note_size(name, len(rows) * cols * 12)
        pr = probe_rows(rows)
        t0 = time.time()
        feats = build(ee_polys(pr), pr).getInfo()["features"]          # test unit: one centre, synchronous
        props = [f["properties"] for f in feats]
        num = {k: float(f"{v:.4g}") for p in props for k, v in p.items() if isinstance(v, (int, float))}
        ok = bool(props) and any(v not in (0, None) for v in num.values())
        log(f"  {name}: TEST UNIT {len(props)} rows in {time.time() - t0:.0f} s: {str(num)[:500]} -> "
            f"{'OK' if ok else 'FAILED'}")
        if not ok:
            return PENDING
    polys = None

    def b(u):
        nonlocal polys
        if polys is None:
            polys = ee_polys(rows)
        return build(polys, rows)
    return GeeTable(name, ["static"], b, tag, sel).run(dry)


def ghs_built(dry):
    def build(polys, rows):
        ee = ee_init()
        out = []
        for ep in (2020, 2025):
            img = ee.ImageCollection("JRC/GHSL/P2023A/GHS_BUILT_S").filterDate(f"{ep}-01-01", f"{ep + 1}-01-01").first()
            pop = ee.ImageCollection("JRC/GHSL/P2023A/GHS_POP").filterDate(f"{ep}-01-01", f"{ep + 1}-01-01").first()
            pop = pop_mask(pop)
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


def terrain_pop(dry):
    """Two frozen F1 inputs that no other item delivers (found 2026-12-27): highest terrain along 16 rays of 20 km from
    the population-weighted centroid (closure) and the population within 25 km. Long table: cand_id, what, bearing, v."""
    def build(polys, rows):
        from shapely.geometry import shape
        import p1v2_static as ps
        import p1v2_truth as pt
        ee = ee_init()
        z = ee.ImageCollection("COPERNICUS/DEM/GLO30_2024_1").select("DEM").mosaic()
        ray, pts = [], []
        for r in rows:
            la, lo = ps.centroid(*pt.load_grid(STATIC / "ghs_pop_2025" / geometry()[0] / f"{r['cand_id']}.npz", shape(r["geom"])))
            pts.append(ee.Feature(ee.Geometry.Point([lo, la]), {"cand_id": r["cand_id"], "bearing": -1}))
            ray += [ee.Feature(ee.Geometry.LineString(xy), {"cand_id": r["cand_id"], "bearing": b, "what": "ray"})
                    for b, xy in ps.rays(la, lo)]
        pts = ee.FeatureCollection(pts)

        def around(img, m, what, reducer, scale):
            fc = pts.map(lambda f: f.buffer(m).set("what", what))
            return img.reduceRegions(collection=fc, reducer=reducer.setOutputs(["v"]), scale=scale, tileScale=8)
        fc = (z.reduceRegions(collection=ee.FeatureCollection(ray), reducer=ee.Reducer.max().setOutputs(["v"]), scale=90,
                              tileScale=8)
              .merge(around(z, 500, "centre", ee.Reducer.mean(), 30))
              .merge(around(ee_pop(), ps.POP_KM * 1000, "pop25", ee.Reducer.sum(), 100)))
        return fc.map(lambda f: ee.Feature(None, f.toDictionary(["cand_id", "what", "bearing", "v"])))
    # columns named here: reading them off the first row timed out for the 469 centres (59 failed submits, 28-29 Dec 2026)
    return gee_static("terrain_pop", build, dry, cols=18 * 4, sel=["cand_id", "what", "bearing", "v"])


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


def gee_clips(name, image_fn, scale_note, dry, per_clip_bytes, nodata=None):
    """Per-centre clips in the image's NATIVE grid (no resampling), via getDownloadURL (small, synchronous).

    Earth Engine cannot write GeoTIFFs in some native projections (GHS-POP's Mollweide WKT: HTTP 400 "Unable to write
    GeoTIFFs in projection"), so every clip is fetched as NPY over the centre's bounding rectangle, together with the
    native-grid pixel indices (ee.Image.pixelCoordinates), and stored as `<cand_id>.npz` with keys `value`, `col`,
    `row` plus the projection (wkt or crs, transform). The rectangle is not masked: mask to the centre polygon
    locally; source-masked pixels are NaN. A circuit breaker stops the item after 5 consecutive failures, so one broken item cannot use a night."""
    import io
    import json
    import numpy as np
    tag, rows = geometry()
    out = STATIC / name / tag
    todo = [r for r in rows if not (out / f"{r['cand_id']}.npz").exists()]
    log(f"  {name}: {len(rows)} clips ({scale_note}), {len(todo)} to fetch")
    note_size(name, len(todo) * per_clip_bytes if dry else 0)
    if not todo:
        return DONE
    ee = ee_init()
    img = image_fn()
    pr = img.projection()
    proj = pr.getInfo()
    crs = proj.get("crs") or proj.get("wkt")
    band = img.bandNames().getInfo()[0]
    full = img.unmask(-9999).rename("value").addBands(ee.Image.pixelCoordinates(pr).toInt32().rename(["col", "row"]))
    status, fails = DONE, 0
    out.mkdir(parents=True, exist_ok=True)

    def fetch(r):
        from shapely.geometry import shape
        region = ee.Geometry.Rectangle(list(shape(r["geom"]).buffer(0.01).bounds), None, False)
        url = full.getDownloadURL({"region": region, "crs": crs, "crs_transform": proj["transform"], "format": "NPY"})
        resp = S.get(url, timeout=300)
        resp.raise_for_status()
        a = np.load(io.BytesIO(resp.content))
        v = np.asarray(a["value"], dtype="float32")
        v[v <= -9998] = np.nan                                           # Earth Engine mask
        if nodata is not None:
            v[v == nodata] = np.nan                                      # in-band no-data (GHS-POP: -200)
        return dict(value=v, col=np.asarray(a["col"], dtype="int32"),
                    row=np.asarray(a["row"], dtype="int32"))

    for i, r in enumerate(todo):
        if dry:
            d = fetch(r)                                                 # one real clip: the dry run tests the path
            log(f"  {name}: test clip {r['cand_id']} {d['value'].shape}, sum {float(np.nansum(d['value'])):.4g} "
                f"(not stored)")
            return DONE
        guard()
        try:
            d = fetch(r)
            if not np.isfinite(d["value"]).any():
                raise ValueError("clip is entirely masked")
            tmp = out / f"{r['cand_id']}.tmp.npz"
            np.savez_compressed(tmp, **d, crs=crs, transform=np.asarray(proj["transform"], dtype="float64"),
                                band=band, meta=json.dumps(dict(source=name, cand_id=r["cand_id"], tag=tag)))
            os.replace(tmp, out / f"{r['cand_id']}.npz")
            fails = 0
        except Exception as e:                                           # noqa: BLE001
            fails += 1
            log(f"  {name} {r['cand_id']}: FAILED {type(e).__name__}: {str(e)[:160]}")
            status = PENDING
            if fails >= 5:
                log(f"  {name}: 5 consecutive failures; item stopped (PENDING), moving on")
                break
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
        # GHS-POP stores no-data as the value -200 inside the band (not masked in Earth Engine): 185 of 469 clips
        # carried it (sea, outside the data), and summing them gave negative populations (2026-12-20)
        res.append(gee_clips(f"ghs_pop_{ep}", fn, "100 m Mollweide, native grid", dry, per_clip_bytes=600_000,
                             nodata=-200.0))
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
    return Client(url=url, key=key, progress=False, maximum_tries=3, retry_after=20)


def host_up(url: str, timeout: float = 10.0) -> bool:
    """TCP check. On 2026-12-24 both stores stopped answering at 03:36 and each call then spent 10 min in retries,
    which also held up the Earth Engine downloads in the same loop."""
    import socket
    from urllib.parse import urlparse
    try:
        socket.create_connection((urlparse(url).hostname, 443), timeout=timeout).close()
        return True
    except OSError:
        return False


def _check_download(p: Path) -> str:
    """A downloaded CDS/ADS file must open: zip -> member list; netCDF -> variables (times not decoded: the
    CAMS-GLOB-ANT files use 'months since', which pandas cannot decode). Raises on a bad file."""
    if zipfile.is_zipfile(p):
        with zipfile.ZipFile(p) as z:
            bad = z.testzip()
            if bad:
                raise ValueError(f"corrupt zip member {bad}")
            return f"zip {len(z.namelist())} members"
    import xarray as xr
    with xr.open_dataset(p, decode_times=False) as ds:
        return f"netCDF vars {list(ds.data_vars)[:6]} dims {dict(ds.sizes)}"


def ds_busy() -> int:
    """Our CDS/ADS jobs not yet collected, over ALL items and both stores. A new job is submitted only at 0: ECMWF asks
    for sequential requests and suspends accounts it flags (forum 15481, 2026-10-22), and the account is shared with
    another project (whose jobs are not counted here)."""
    return sum(1 for p in RAW.glob("*/jobs.json") for k in read_json(p, {}) if not k.startswith("_"))


DS_HOLD_S = 3600             # after a "queue full" rejection, no new submission for this item for an hour (2026-12-24:
                            # resubmitting every few minutes gave 96 rejections in one night)
DS_HOLD: dict[str, float] = {}


def drop_superseded(c, name: str, folder: str) -> None:
    """Cancel our own still-queued jobs of a replaced request design. Only ids recorded in raw/<folder>/jobs.json are
    touched: the ECMWF account is shared with another project. Queued leftovers count against the per-user limit."""
    p = RAW / folder / "jobs.json"
    st = read_json(p, {})
    for u in [k for k in st if not k.startswith("_")]:
        try:
            r = c.get_remote(st[u])
            s = r.status
            if s in ("accepted", "running"):
                r.delete()
                log(f"  {name}: cancelled superseded job {u} ({s})")
            else:
                log(f"  {name}: superseded job {u} is {s}, nothing to cancel")
        except Exception as e:                                           # noqa: BLE001
            code = getattr(getattr(e, "response", None), "status_code", None)
            if code != 404:
                log(f"  {name}: superseded job {u} not cancelled ({type(e).__name__}); tried again next poll")
                continue
        st.pop(u)
        write_json(p, st)


class DsJobs:
    """Async CDS/ADS jobs: submit, remember request_id in state, download when ready. Never blocks on a queue.
    Circuit breakers: a unit whose job failed UNIT_MAX_FAILS times is not resubmitted; BREAKER_N consecutive errors
    (submit, poll or download) stop the item for this run."""

    def __init__(self, name, url, collection, units, folder=None, superseded=None):
        self.superseded = superseded
        self.name, self.url, self.collection, self.units = name, url, collection, units   # units: {unit: (req, dest)}
        self.state_f = RAW / (folder or name) / "jobs.json"

    def run(self, dry):
        todo = {u: v for u, v in self.units.items() if not v[1].exists()}
        log(f"  {self.name}: {len(self.units)} requests, {len(todo)} left")
        INFLIGHT[self.name + sfx()] = 0
        st = read_json(self.state_f, {})
        stale = [k for k in st if not k.startswith("_") and k not in todo]
        if stale and not dry:                                            # file already here: its job must not hold the slot
            for k in stale:
                st.pop(k)
            write_json(self.state_f, st)
        if not todo:
            return DONE
        if not host_up(self.url):
            n = sum(1 for k in read_json(self.state_f, {}) if not k.startswith("_"))
            INFLIGHT[self.name + sfx()] = max(1, n)                      # keep the drain polling: the host may return
            log(f"  {self.name}: {self.url.split('/')[2]} does not answer; left PENDING, checked again next poll")
            return PENDING
        c = ds_client(self.url)
        if self.superseded and not dry:
            drop_superseded(c, self.name, self.superseded)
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
        fails = st.setdefault("_fails", {})
        status = DONE
        br = Breaker(self.name)
        queue_full = collected = False
        for u, (req, dest) in todo.items():
            if u not in st and fails.get(u, 0) >= UNIT_MAX_FAILS:
                log(f"  {self.name} {u}: failed {fails[u]}x, not resubmitted (delete its _fails entry in "
                    f"{self.state_f.name} to retry)")
                status = PENDING
                continue
            guard()
            try:
                if u in st:
                    r = c.get_remote(st[u])
                    s = r.status
                    if s == "successful":
                        tmp = dest.with_name(dest.name + ".part")
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        r.download(str(tmp))
                        info = _check_download(tmp)
                        os.replace(tmp, dest)
                        log(f"  {self.name} {u}: {mb(dest.stat().st_size)} ({info})")
                        st.pop(u)
                        collected = True                         # the next waiting item goes first, so
                        status = PENDING                         # one item cannot keep the slot to itself
                    elif s in ("failed", "rejected", "dismissed", "deleted"):
                        why = ""
                        try:
                            r.get_results()
                        except Exception as e:                       # noqa: BLE001
                            why = str(e)
                        st.pop(u)
                        status = PENDING
                        if "maximum number queued" in why.lower() or "queued requests" in why.lower():
                            # the service's per-user queue was full: not a fault of the request, so not counted
                            log(f"  {self.name} {u}: job {s} (service queue full; not counted); resubmitting later")
                            queue_full = True
                            DS_HOLD[self.name] = time.time() + DS_HOLD_S
                        else:
                            fails[u] = fails.get(u, 0) + 1
                            log(f"  {self.name} {u}: job {s} ({fails[u]}/{UNIT_MAX_FAILS}): {why[-200:]!r}; "
                                f"resubmitting next run")
                    else:
                        status = PENDING
                        INFLIGHT[self.name + sfx()] += 1
                else:
                    if time.time() < DS_HOLD.get(self.name, 0):
                        queue_full = True
                    if queue_full or collected or ds_busy():
                        queue_full = True                        # wait for the one slot; the drain keeps polling
                        status = PENDING
                        continue
                    r = c.submit(self.collection, req)
                    st[u] = r.request_id
                    log(f"  {self.name} {u}: submitted")
                    status = PENDING
                    INFLIGHT[self.name + sfx()] += 1
                br.ok()
            except (SystemExit, ItemBudget):
                write_json(self.state_f, st)
                raise
            except Exception as e:                                       # noqa: BLE001
                msg = str(e)
                if u in st and getattr(getattr(e, "response", None), "status_code", None) == 404:
                    st.pop(u)                                    # the server no longer knows this job
                    write_json(self.state_f, st)
                    log(f"  {self.name} {u}: job expired on the server; resubmitting later")
                    status = PENDING
                    queue_full = True
                    continue
                if "licen" in msg.lower():
                    log(f"  {self.name}: licence not accepted for {self.collection} - user action: accept it on the "
                        f"dataset page ({msg[:160]})")
                    write_json(self.state_f, st)
                    return PENDING
                log(f"  {self.name} {u}: {type(e).__name__}: {msg[:200]}")
                status = PENDING
                if br.fail():
                    write_json(self.state_f, st)
                    break
            write_json(self.state_f, st)
        if queue_full and INFLIGHT[self.name + sfx()] == 0:
            INFLIGHT[self.name + sfx()] = 1                              # on hold, not given up: the drain keeps polling
        return status


def era5_pl(dry):
    """ERA5 u, v, t at 500/850/925 hPa, 6-hourly, as ONE band per three months on a 1-degree grid.

    Changed 2026-12-23. The first version asked for 34 regional boxes x 14 blocks = 476 requests at 0.25 degrees. The
    CDS now queues each request ~10 h and accepts about three per user for this dataset, i.e. ~3 per day: months of
    waiting. A whole band costs the same as a box (cost 39,312 of 60,000 for three months, estimate_costs), so 14
    requests replace them. 1 degree is enough for the regime uses (850 hPa wind sector, synoptic wind, 850 hPa theta).
    A request never crosses a calendar year."""
    units, chunks, cur = {}, [], []
    for p in MONTHS:
        if cur and (len(cur) == 3 or cur[0].year != p.year):
            chunks.append(cur); cur = []
        cur.append(p)
    chunks.append(cur)
    for ch in chunks:
        ym = ch[0].strftime("%Y%m") + "-" + ch[-1].strftime("%Y%m")
        units[ym] = (dict(product_type=["reanalysis"], variable=["u_component_of_wind", "v_component_of_wind",
                                                                 "temperature"],
                          pressure_level=["500", "850", "925"], year=[str(ch[0].year)],
                          month=[f"{p.month:02d}" for p in ch], day=[f"{d:02d}" for d in range(1, 32)],
                          time=["00:00", "06:00", "12:00", "18:00"], area=DS_AREA, grid=["1.0", "1.0"],
                          data_format="netcdf", download_format="unarchived"),
                     RAW / "era5_pl_global" / f"{ym}.nc")
    if dry:
        note_size("era5_pl", 119 * 361 * 9 * 4 * 30.4 * len(MONTHS) * 2)
    return DsJobs("era5_pl", CDS_URL, "reanalysis-era5-pressure-levels", units, "era5_pl_global",
                  superseded="era5_pl").run(dry)


def gfas(dry):
    """GFAS daily PM2.5 wildfire flux (kg m-2 s-1) at the native 0.1 degree, one band per half-year (99 % zeros, so the
    files stay small). Tested 2026-12-19: a request for dates D1/D2 returns valid_time D1+1 and D2+1 at 00 UTC (cfgrib
    stamps the END of the daily mean): the field for day D is at valid_time D+1.
    Changed 2026-12-23 from 136 box-years: the ADS rejects further submissions ("maximum number queued requests for this
    dataset ... request data sequentially"), so few requests, one at a time."""
    units, a, end = {}, W0 - pd.Timedelta(days=31), W1
    while a <= end:
        z = min(pd.Timestamp(a.year, 6, 30) if a.month <= 6 else pd.Timestamp(a.year, 12, 31), end)
        units[f"{a:%Y%m%d}-{z:%Y%m%d}"] = (
            dict(variable=["wildfire_flux_of_particulate_matter_d_2_5_µm"], date=[f"{a:%Y-%m-%d}/{z:%Y-%m-%d}"],
                 area=DS_AREA, data_format="netcdf"), RAW / "gfas_global" / f"{a:%Y%m%d}-{z:%Y%m%d}.nc")
        a = z + pd.Timedelta(days=1)
    if dry:
        note_size("gfas", 0.3e9)
    return DsJobs("gfas", ADS_URL, "cams-global-fire-emissions-gfas", units, "gfas_global",
                  superseded="gfas").run(dry)


def cams_overlap(dry):
    """PM2.5 of the CAMS 50R1 test run while 49R1 was operational (Amendment 3 A4 iv): the same steps 0, 3, 6, 9 of the
    00 and 12 UTC runs as cams_nrt, one band per month. A hidden, API-only ADS dataset; ECMWF does not say how long it
    stays. Only PM2.5, the one field the rule rescales."""
    units = {}
    for p in pd.period_range("2025-06", "2026-05", freq="M"):
        z = min(p.end_time.normalize(), pd.Timestamp("2026-05-11"))            # last full day of 49R1
        units[p.strftime("%Y%m")] = (
            dict(variable=["particulate_matter_2.5um"], date=[f"{p.start_time:%Y-%m-%d}/{z:%Y-%m-%d}"],
                 time=["00:00", "12:00"], leadtime_hour=["0", "3", "6", "9"], type=["forecast"],
                 data_format="netcdf_zip", area=DS_AREA), RAW / "cams_overlap" / f"{p.strftime('%Y%m')}.zip")
    if dry:
        note_size("cams_overlap", 345 * 8 * 296 * 900 * 2)
    return DsJobs("cams_overlap", ADS_URL, "cams-global-atmospheric-composition-forecasts-test", units).run(dry)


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
    note_size("cams_glob_ant", 2 * 5 * 445e6 if dry else 0)       # measured 2026-12-19: 445 MB per species-year (global 0.1 deg, monthly)
    return DsJobs("cams_glob_ant", ADS_URL, "cams-global-emission-inventories", units).run(dry)


# ── direct downloads ──────────────────────────────────────────────────────────────────────────
EEA_META_URL = "https://ereporting.blob.core.windows.net/downloadservice/metadata.csv"
EEA_STATIONS = ("https://air.discomap.eea.europa.eu/arcgis/rest/services/AirQuality/"
                "AirQualityDownloadServiceEUMonitoringStations/MapServer/0/query")


def eea_meta(dry):
    """EEA station metadata. The old discomap FME path answers 403 (2026-12-19). (1) the e-Reporting download-service
    metadata.csv (tab-separated, sampling-point level, station type/area, coordinates; Last-Modified 2022-11-03, so
    stations added since are missing); (2) the current station layer of the EEA download service (ArcGIS REST,
    ~7,000 stations, EoI code + stationClass + point), paged 2,000 at a time -> eea_stations_arcgis.json."""
    st = simple_files("eea_meta", [(EEA_META_URL, RAW / "eea" / "eea_metadata.csv")], dry)
    dest = RAW / "eea" / "eea_stations_arcgis.json"
    if dest.exists():
        return st
    base = dict(where="1=1", outFields="*", outSR="4326", f="json", orderByFields="OBJECTID")
    if dry:
        r = S.get(EEA_STATIONS, params=dict(where="1=1", returnCountOnly="true", f="json"), timeout=60)
        n = r.json().get("count")
        r = S.get(EEA_STATIONS, params=dict(base, resultRecordCount=2), timeout=60)
        f = r.json().get("features", [])
        log(f"  eea_meta stations layer: {n} stations; test page {len(f)} rows, fields {list(f[0]['attributes'])[:9] if f else '-'}")
        return st if (n and f) else PENDING
    guard()
    feats, off = [], 0
    try:
        while True:
            r = S.get(EEA_STATIONS, params=dict(base, resultOffset=off, resultRecordCount=2000), timeout=TIMEOUT)
            r.raise_for_status()
            j = r.json()
            if "error" in j:
                raise RuntimeError(str(j["error"])[:200])
            feats += j.get("features", [])
            if not j.get("exceededTransferLimit") or not j.get("features"):
                break
            off += len(j["features"])
        write_json(dest, dict(source=EEA_STATIONS, retrieved=time.strftime("%Y-%m-%d"), features=feats))
        log(f"  eea_meta stations layer: {len(feats)} stations")
    except Exception as e:                                               # noqa: BLE001
        log(f"  eea_meta stations layer: FAILED {type(e).__name__}: {str(e)[:160]} (pending)")
        return PENDING
    return st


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
    if not poly_path().exists():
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


WP_FILE = "GIS/Population/Global_2015_2030/R2025A/2025/{}/v1/100m/constrained/{}_pop_2025_CN_100m_R2025A_v1.tif"


def worldpop(dry):
    """WorldPop R2025A constrained 100 m, 2025, one GeoTIFF per panel country (hub REST API gives the path)."""
    isos = sorted(centres().iso.unique())
    status, units = DONE, []
    br = Breaker("worldpop")
    for iso2 in isos:
        iso3 = ISO3[iso2]
        dest = RAW / "worldpop" / f"{iso3.lower()}_pop_2025_CN_100m_R2025A_v1.tif"
        if dest.exists():
            continue
        try:
            js = S.get("https://hub.worldpop.org/rest/data/pop/G2_CN_POP_R25A_100m", params={"iso3": iso3},
                       timeout=60).json()["data"]
            rec = next((x for x in js if x.get("popyear") == "2025"), None)
        except Exception as e:                                           # noqa: BLE001
            log(f"  worldpop {iso3}: hub lookup FAILED {type(e).__name__}")
            status = PENDING
            if br.fail():
                return PENDING
            continue
        br.ok()
        if not rec:                                 # the hub index lacks Kosovo, the file is there (found 2026-12-27)
            rec = dict(data_file=WP_FILE.format(iso3, iso3.lower()))
            code, _ = head("https://data.worldpop.org/" + rec["data_file"])
            if code != 200:
                log(f"  worldpop {iso3}: not in the hub index and no file at the usual address (HTTP {code})")
                status = status if code == 404 else PENDING
                continue
        units.append(("https://data.worldpop.org/" + rec["data_file"], dest))
    log(f"  worldpop: {len(units)} country files to fetch ({len(isos)} panel countries)")
    if dry:
        code, n = head(units[0][0]) if units else (0, None)
        log(f"  worldpop: HEAD first {code} {mb(n)} (data.worldpop.org reset connections on 2026-12-17; if 0 the "
            "night run retries)")
        note_size("worldpop", 3.0e9)
        return DONE if code == 200 else PENDING
    st = simple_files("worldpop", units, dry)
    return PENDING if PENDING in (st, status) else DONE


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
OSMT_TILE_DEG = 0.25        # Overpass request tile (side, degrees); 0.5 deg returned 502/HTML errors over dense
                            # cities (Melbourne, 2026-12-20); heavy tiles are also split on any overload signal
OSMT_LOCAL_MAX_MB = 400     # a local pass costs ~0.55 s per MB of pbf; above this many MB per centre, Overpass is cheaper
OSMT_EST_KB_PER_KM2 = 6.0   # Overpass JSON per km2 of tile: 1.5 measured at Calama (sparse, 2026-12-17), x4 for cities
OVERPASS_EPS = ["https://overpass-api.de/api/interpreter",
                "https://overpass.kumi.systems/api/interpreter"]
# overpass.private.coffee dropped 2026-12-20: it answers HTTP 200 with an HTML page "runtime error: open64 ...
# osm3s_osm_base" (its database is missing), which read as JSONDecodeError and burned the night's budget.
OVERPASS_HEAVY = ("timed out", "timeout", "out of memory", "runtime limit", "dispatcher")
GRIP4 = "https://dataportaal.pbl.nl/downloads/GRIP4/{}.zip"   # Meijer et al. 2018, 5 arcmin road density (fallback)
GRIP4_FILES = ["GRIP4_density_total", "GRIP4_density_tp1", "GRIP4_density_tp2", "GRIP4_density_tp3"]


def _osmt_need(rows):
    """{cand_id: (need geometry, n_sites)}: the centre geometry (UCDB+2 km or the 10 km disc) united with a 1 km disc
    around every census-pool site assigned to the centre."""
    from shapely.geometry import shape
    from shapely.ops import unary_union
    from shapely.validation import make_valid
    pool = pd.read_csv(P1 / f"census_pool{sfx()}.csv", usecols=["site_id", "lat", "lon", "cand"])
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


class OverpassRefused(RuntimeError):
    pass


def _overpass_split(b, depth, why):
    if depth >= 3:
        raise RuntimeError(f"Overpass overloaded even on a small tile ({why})")
    s, w, n, e = b
    ms, mw = (s + n) / 2, (w + e) / 2
    log(f"    overpass: splitting tile ({why}), depth {depth + 1}")
    els, base, used, nb = [], None, None, 0
    for sub in ((s, w, ms, mw), (s, mw, ms, e), (ms, w, n, mw), (ms, mw, n, e)):
        a, base, used, x = _overpass_get(sub, depth + 1)
        els += a
        nb += x
    return els, base, used, nb


def _overpass_get(b, depth=0):
    """One tile, one request at a time. A heavy-tile signal (HTTP 502/504, or a 200 whose body is an Overpass error
    page or remark mentioning a timeout/memory limit) splits the tile in four, up to three times, instead of repeating
    the same request. 429 and connection errors back off, then go to the next mirror. A 200 that is HTML for any
    other reason (a broken mirror) skips that mirror at once. Returns (elements, osm_base, endpoint, bytes)."""
    q = _overpass_query(b)
    last, heavy = None, 0
    for ep in OVERPASS_EPS:
        host = ep.split('/')[2]
        for k in range(3):
            guard()
            try:
                r = S.post(ep, data={"data": q}, timeout=240)
            except (requests.ConnectionError, requests.Timeout) as e:
                last = type(e).__name__
                log(f"    overpass {host}: {last}, retry {k + 1}")
                if isinstance(e, requests.Timeout):
                    heavy += 1
                    if heavy >= 2:
                        return _overpass_split(b, depth, "client timeout")
                time.sleep(min(120, 20 * 2 ** k))
                continue
            if "automated or high-volume use" in r.text[:2000] or "browser-based and human-operated" in r.text[:2000]:
                # overpass-api.de policy (seen 2026-12-20): the public endpoint refuses automated use. Respect it.
                raise OverpassRefused(f"{host} refuses automated use")
            if r.status_code in (502, 504):
                last = f"HTTP {r.status_code}"
                heavy += 1
                log(f"    overpass {host}: {last} (heavy tile?)")
                if heavy >= 2:
                    return _overpass_split(b, depth, last)
                time.sleep(20)
                continue
            if r.status_code in (429, 503):
                last = f"HTTP {r.status_code}"
                log(f"    overpass {host}: {last}, retry {k + 1}")
                time.sleep(min(240, 30 * 2 ** k))
                continue
            r.raise_for_status()
            try:
                j = r.json()
            except ValueError:
                body = r.text[:2000].lower()
                if any(h in body for h in OVERPASS_HEAVY):
                    return _overpass_split(b, depth, "error page: timeout/memory")
                last = "non-JSON error page"
                log(f"    overpass {host}: {last} ({r.text[-300:].strip()[:120]!r}); next mirror")
                break
            rem = j.get("remark", "") or ""
            if any(h in rem.lower() for h in OVERPASS_HEAVY) or "runtime error" in rem:
                return _overpass_split(b, depth, f"remark: {rem[:60]}")
            time.sleep(2)                                    # etiquette: never back to back
            return j.get("elements", []), j.get("osm3s", {}).get("timestamp_osm_base"), ep, len(r.content)
        log(f"    overpass {host}: giving up on this mirror ({last})")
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


# ohsome API v2 (HeiGIT; key HEIGIT_OHSOME_KEY in API.txt), added 2026-12-20 after overpass-api.de began refusing
# automated use and both mirrors broke. Checked by hand the same day: POST JSON {filter, aoi = GeoJSON geometry,
# time = "latest", clip} returns GeoParquet (osm_type, osm_id, tags, geom, plus editor metadata that is NOT kept);
# a form-encoded POST is refused (422). Quota: header x-ratelimit-limit 250 per rolling day, and 15 requests a minute.
OHSOME_URL = "https://api.heigit.org/ohsome-api/v2/extraction/features.parquet"
OHSOME_FILTER = ("(type:way and highway in (" + ", ".join(OSMT_ROAD) + ")) or "
                 "(landuse=industrial and geometry:polygon)")
OHSOME_GAP_S = 4.5          # 15 requests a minute
OHSOME_KEEP = 3             # stop with this many requests of the day's quota left


class OhsomeQuota(RuntimeError):
    pass


_ohsome_last = [0.0]
_ohsome_stop = [None]       # set when the quota is nearly spent: the response in hand is kept, the next request refused


def _ohsome_post(geom, depth=0):
    """One area -> [(osm_type, osm_id, kind, highway, geometry)]. A server timeout or 413/504 splits the area into
    four bounding-box quarters (up to depth 3); 429 waits for the minute window."""
    import geopandas as gpd
    from shapely.geometry import box, mapping
    key = api_key("HEIGIT_OHSOME_KEY")
    if not key:
        raise RuntimeError("no HEIGIT_OHSOME_KEY in API.txt")
    g = geom.simplify(0.0002, preserve_topology=True)
    body = {"filter": OHSOME_FILTER, "aoi": mapping(g), "time": "latest", "clip": True}
    for k in range(4):
        guard()
        if _ohsome_stop[0]:
            raise OhsomeQuota(_ohsome_stop[0])
        time.sleep(max(0.0, OHSOME_GAP_S - (time.time() - _ohsome_last[0])))
        _ohsome_last[0] = time.time()
        try:
            r = S.post(OHSOME_URL, json=body, headers={"Authorization": key}, timeout=300)
        except requests.Timeout:
            r = None
        except requests.ConnectionError as e:
            log(f"    ohsome: {type(e).__name__}, retry {k + 1}")
            time.sleep(30 * (k + 1))
            continue
        rem = None if r is None else r.headers.get("x-ratelimit-remaining")
        if rem is not None and int(rem) < OHSOME_KEEP:
            _ohsome_stop[0] = (f"daily quota nearly spent ({rem} left, resets "
                               f"{time.strftime('%Y-%m-%d %H:%M', time.localtime(int(r.headers.get('x-ratelimit-reset', 0))))})")
            if r.status_code != 200 or not r.content.endswith(b"PAR1"):
                raise OhsomeQuota(_ohsome_stop[0])
            # else: this complete response is already paid for, so it is used; the next request raises
        if r is not None and r.status_code == 429:
            log("    ohsome: HTTP 429, waiting 65 s")
            time.sleep(65)
            continue
        cut = r is not None and r.status_code == 200 and not r.content.endswith(b"PAR1")
        if r is None or r.status_code in (413, 504, 502) or cut:
            # A 200 whose body is not a complete parquet: the stream was cut (seen 2026-12-20 at 10.6 MB over a
            # Tokyo-area centre). Treated as an over-large area, like a timeout.
            why = ("client timeout" if r is None else
                   f"truncated body ({len(r.content) / 1e6:.1f} MB)" if cut else f"HTTP {r.status_code}")
            if depth >= 3:
                raise RuntimeError(f"ohsome: {why} even on a small area")
            w, s, e, n = g.bounds
            mx, my = (w + e) / 2, (s + n) / 2
            log(f"    ohsome: {why}; splitting area, depth {depth + 1}")
            out = []
            for q in (box(w, s, mx, my), box(mx, s, e, my), box(w, my, mx, n), box(mx, my, e, n)):
                part = geom.intersection(q)
                if not part.is_empty and part.area > 0:
                    out += _ohsome_post(part, depth + 1)
            return out
        if r.status_code != 200:
            raise RuntimeError(f"ohsome HTTP {r.status_code}: {r.text[:200]}")
        _ohsome_bytes[0] += len(r.content)
        df = gpd.read_parquet(io.BytesIO(r.content))
        feats = []
        for ot, oid, tags, gg in zip(df.osm_type, df.osm_id, df["tags"], df.geometry):
            t = dict(tags) if tags is not None else {}
            if gg is None or gg.is_empty:
                continue
            hw = t.get("highway")
            if hw in OSMT_ROAD and gg.geom_type in ("LineString", "MultiLineString"):
                feats.append((ot, oid, "road", hw, gg))
            elif t.get("landuse") == "industrial" and gg.geom_type in ("Polygon", "MultiPolygon"):
                feats.append((ot, oid, "industrial", None, gg))
        return feats
    raise RuntimeError("ohsome: retries exhausted")


_ohsome_bytes = [0]


def _osmt_ohsome_centre(c, g, tag):
    _ohsome_bytes[0] = 0
    feats = _ohsome_post(g)
    df, km = _osmt_write(c, g, feats, f"ohsome:api.heigit.org@latest {time.strftime('%Y-%m-%d')}", tag)
    log(f"    {c}: ohsome {mb(_ohsome_bytes[0])} -> {int((df.kind == 'road').sum())} road ways ({km:.0f} km), "
        f"{int((df.kind == 'industrial').sum())} industrial")
    return _ohsome_bytes[0]


def osm_targeted(dry, only=None):
    """One process at a time (2026-12-20): the nightly `all` run and a dedicated `osm_targeted` run can overlap in the
    same window, and two writers would redo the same centres, double-spend the ohsome quota and race on
    provenance.csv. An OS file lock (released by the OS when the process ends, so it can never go stale) decides;
    the loser logs it and returns PENDING."""
    if dry:
        return _osm_targeted(dry, only)
    OSMT.mkdir(parents=True, exist_ok=True)
    fh = open(OSMT / ".lock", "a+b")
    try:
        if os.name == "nt":
            import msvcrt
            fh.seek(0)
            msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        fh.close()
        log("  osm_targeted: another process holds the lock (running osm_targeted now); skipped here (pending)")
        return PENDING
    try:
        return _osm_targeted(dry, only)
    finally:
        fh.close()


def _osm_targeted(dry, only=None):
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
        except (SystemExit, ItemBudget):
            raise
        except Exception as e:                                           # noqa: BLE001
            log(f"  osm_targeted local {i}: FAILED {type(e).__name__}: {str(e)[:160]} (pending)")
            status = PENDING
    if only is None:
        # GRIP4 density fallback first: it must not wait behind the ohsome daily quota (2026-12-20)
        st = simple_files("osm_targeted", [(GRIP4.format(f), OSMT / "grip4" / f"{f}.zip") for f in GRIP4_FILES], dry)
        status = PENDING if st == PENDING else status
    use_ohsome = bool(api_key("HEIGIT_OHSOME_KEY"))
    br = Breaker(f"osm_targeted ({'ohsome' if use_ohsome else 'Overpass'})")
    if use_ohsome:
        log(f"  osm_targeted: {len(over)} centres via the ohsome API (one request each unless split)")
    for c in sorted(over, key=lambda c: (len(tiles[c]), c)):   # cheapest first
        guard()
        try:
            if use_ohsome:
                _osmt_ohsome_centre(c, todo[c][0], tag)
            else:
                _osmt_overpass_centre(c, todo[c][0], tag)
            br.ok()
        except (SystemExit, ItemBudget):
            raise
        except OhsomeQuota as e:
            log(f"  osm_targeted: ohsome {e}; the rest stay PENDING for the next run")
            return PENDING
        except OverpassRefused as e:
            log(f"  osm_targeted: {e}; remaining {len(over)} Overpass centres left PENDING (needs another source)")
            return PENDING
        except Exception as e:                                           # noqa: BLE001
            log(f"  osm_targeted {c}: FAILED {type(e).__name__}: {str(e)[:160]} (pending)")
            status = PENDING
            if br.fail():
                break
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
DAILY_SRC = ("maiac", "firms")          # one image per UTC day (time_start 00 UTC): the UTC date IS the day (the MODIS
                                        # overpasses ~10:30/13:30 local fall on the same calendar date for |UTC offset| < 10 h)
STATIC_SRC = ("ghs_built", "dem", "viirs", "terrain_pop")
META_COLS = {"cand_id", "t_ms", "init", "fh", "kind", "w", "r_km"}
PRECIP_MM = (("total_precipitation", 1000.0), ("precipitation", 0.5))   # ERA5 m per hour; IMERG mm/h per 30-min step


def _tz_map(rows):
    """The panel's own rule (all of China on Beijing time): until 2026-12-27 Urumqi's days were 2 h off its PM2.5 days."""
    import p1v2_panel as pp
    iso = centres().set_index("cand_id").iso
    return {r["cand_id"]: pp.city_tz(r["lat"], r["lon"], iso.get(r["cand_id"])) for r in rows}


def _values(X, src, kind):
    """Raw export rows (UTC) -> per-row values: pop-weighted means = sum(v*pop)/sum(pop); centroid rows as sampled."""
    import numpy as np
    vals = {}
    if kind == "centroid":
        for c in X.columns:
            if c not in META_COLS and not c.endswith("_ws") and pd.api.types.is_numeric_dtype(X[c]):
                vals[c] = X[c]
    else:
        wcol = "w_valid" if "w_valid" in X.columns else ("w" if "w" in X.columns else None)
        for c in [c for c in X.columns if c.endswith("_ws")]:
            vals[c[:-3]] = X[c] / X[wcol].replace(0, np.nan)
        for c in ("fire", "fire_c50", "n_valid", "n_all", "w_valid", "w_all"):
            if c in X.columns:
                vals[c] = X[c]
    V = pd.DataFrame(vals, index=X.index)
    V["cand_id"] = X.cand_id.values
    if "r_km" in X.columns:
        V["r_km"] = X.r_km.values
    return V


def _local_days(X, V, src, tz):
    t = pd.to_datetime(X.t_ms, unit="ms", utc=True)
    if src in DAILY_SRC:
        V["local_date"] = t.dt.date.values
        V["local_hour"] = 12
        return V
    V["local_date"], V["local_hour"] = None, -1
    zones = X.cand_id.map(tz).fillna("UTC").values
    for z in pd.unique(zones):                                           # vectorised per time zone (DST-aware)
        m = zones == z
        lt = t[m].dt.tz_convert(z)
        V.loc[m, "local_date"] = lt.dt.date.values
        V.loc[m, "local_hour"] = lt.dt.hour.values
    return V


def _partial(V):
    """Combinable per-file partials: sum / n / min / max per (centre, local day[, ring])."""
    keys = ["cand_id", "local_date"] + (["r_km"] if "r_km" in V.columns else [])
    num = [c for c in V.columns if c not in keys + ["local_hour"]]
    g = V.groupby(keys)[num]
    P = pd.concat({"sum": g.sum(min_count=1), "n": g.count(), "min": g.min(), "max": g.max()}, axis=1)
    P.columns = [f"{v}__{s}" for s, v in P.columns]
    if "boundary_layer_height" in V.columns:                              # plan: BLH min 00-06 local
        P["blh0006__min"] = V[V.local_hour.between(0, 5)].groupby(keys).boundary_layer_height.min()
    return P


def _combine(parts):
    import numpy as np
    P = pd.concat(parts)
    keys = list(P.index.names)
    how = {c: ("sum" if c.endswith(("__sum", "__n")) else "min" if c.endswith("__min") else "max") for c in P.columns}
    S = P.groupby(level=keys).agg(how)
    # sum(min_count=1) per column: a NaN partial must not turn into 0
    for c in [c for c in S.columns if c.endswith("__sum")]:
        S.loc[P[c].groupby(level=keys).count() == 0, c] = np.nan
    out = pd.DataFrame(index=S.index)
    for v in sorted({c.split("__")[0] for c in S.columns if c.endswith("__n")}):
        out[f"{v}_mean"] = S[f"{v}__sum"] / S[f"{v}__n"].replace(0, np.nan)
        out[f"{v}_min"], out[f"{v}_max"], out[f"{v}_count"] = S[f"{v}__min"], S[f"{v}__max"], S[f"{v}__n"]
        for c, f in PRECIP_MM:
            if v == c:
                out[f"{c}_mm"] = S[f"{v}__sum"] * f
    if "blh0006__min" in S.columns:
        out["blh_min_0006"] = S["blh0006__min"]
    return out.reset_index()


def daily_frame(files_or_frames, src, tz, kind="uc"):
    """Stream raw monthly exports -> local-day table (memory: one month at a time)."""
    parts = []
    for f in files_or_frames:
        X = pd.read_csv(f) if not isinstance(f, pd.DataFrame) else f
        if "kind" in X.columns:
            X = X[X.kind.fillna("uc") == kind]
        elif kind != "uc":
            continue
        if not len(X):
            continue
        X = X.reset_index(drop=True)
        parts.append(_partial(_local_days(X, _values(X, src, kind), src, tz)))
    return _combine(parts) if parts else None


def aggregate(dry):
    """drivers/<tag>/<src>/raw/*.csv (UTC, sums) -> drivers/<tag>/<src>_daily.parquet (local day, DST-aware) and, for
    CAMS, <src>_centroid_daily.parquet. Daily products (MAIAC, FIRMS) keep their UTC date as the day."""
    tag, rows = geometry()
    tz = _tz_map(rows)
    status = DONE
    for d in sorted((DRV / tag).glob("*/raw")):
        src = d.parent.name
        files = sorted(d.glob("*.csv"))
        if not files or src in STATIC_SRC:
            continue
        dest = DRV / tag / f"{src}_daily.parquet"
        sig = f"v4:{len(files)}:{max(f.stat().st_mtime for f in files):.0f}"
        mark = dest.with_suffix(".sig")
        if dest.exists() and mark.exists() and mark.read_text() == sig:
            continue
        log(f"  aggregate {src}: {len(files)} monthly files")
        if dry:
            continue
        guard()
        try:
            for kind, out in (("uc", dest), ("centroid", DRV / tag / f"{src}_centroid_daily.parquet")):
                agg = daily_frame(files, src, tz, kind)
                if agg is None:
                    continue
                if _SET != "popfix" and kind == "uc" and src != "firms":       # fire counts carry no population weight
                    agg = agg[~agg.cand_id.isin(popfix_cities())].copy()
                agg["tz"] = agg.cand_id.map(tz)
                agg["geom_tag"] = tag
                write_df(out, agg)
                log(f"  aggregate {src} [{kind}]: {len(agg):,} centre-days -> {out.name}")
            write_bytes(mark, sig.encode())
        except (SystemExit, ItemBudget):
            raise
        except Exception as e:                                           # noqa: BLE001
            log(f"  aggregate {src}: FAILED {type(e).__name__}: {str(e)[:200]} (pending)")
            status = PENDING
    return status


SUPP_ITEMS = ["ghs_built", "dem", "viirs", "imerg", "cams_nrt", "era5", "merra2", "maiac", "geoscf", "firms",
              "osm_targeted", "ghs_pop", "terrain_pop", "landscan", "worldpop_clip", "aggregate"]


def supplement(dry, items=None):
    """Every per-city item for each supplementary set. Country and global files (WorldPop, ERA5 pressure levels, GFAS)
    are shared with the main set."""
    global _ITEM_DEADLINE
    res = []
    for name in SETS:
        if not (P1 / f"candidate_centres_{name}.csv").exists():
            log(f"  supplement {name}: no city list (run p1v2_add_centres.py)")
            res.append(PENDING)
            continue
        with use_set(name):
            for k in items or SUPP_ITEMS:
                if name == "popfix" and k not in POPFIX_ITEMS:
                    continue
                log(f"-- {name}: {k}")
                b = ITEM_BUDGET_S.get(k)
                _ITEM_DEADLINE = None if (dry or b is None) else time.time() + b
                try:
                    res.append(FUNCS[k](dry))
                except SystemExit:
                    raise
                except ItemBudget:
                    res.append(PENDING)
                except Exception as e:                                   # noqa: BLE001
                    log(f"  {name} {k}: ERROR {type(e).__name__}: {str(e)[:240]} (left pending)")
                    res.append(PENDING)
                finally:
                    _ITEM_DEADLINE = None
    return PENDING if PENDING in res else DONE


def supplement_inflight() -> int:
    n = 0
    for name in SETS:
        with use_set(name):
            n += sum(inflight(k) for k in GEE_ITEMS)
    return n


def supp_remote(dry):
    """Drain step: poll the supplementary sets' exports, then rebuild their daily files."""
    st = supplement(dry, GEE_ITEMS)
    supplement(dry, ["aggregate"])
    return st


def gee_drain(dry):
    """After everything else: poll the Earth Engine export queues (submitting further months as slots free) and the
    CDS/ADS jobs until all are downloaded, nothing is in flight any more, or 2 x MARGIN_S before the deadline (so
    `aggregate` still runs)."""
    if dry:
        return DONE
    srcs = list(GEE_ITEMS) + list(DS_ITEMS) + ["supp_remote"]
    for _ in range(10_000):
        res = {}
        for s in srcs:
            try:
                res[s] = supp_remote(False) if s == "supp_remote" else FUNCS[s](False)
            except (SystemExit, ItemBudget):
                raise
            except Exception as e:                                       # noqa: BLE001
                log(f"  drain {s}: {type(e).__name__}: {str(e)[:120]}")
                res[s] = PENDING
        srcs = [s for s, v in res.items() if v == PENDING]
        waiting = [s for s in srcs if (supplement_inflight() if s == "supp_remote" else inflight(s)) > 0]
        if not srcs:
            return DONE
        if not waiting:
            log(f"  drain: nothing in flight; still pending (blocked or given up): {srcs}")
            return PENDING
        if night_guard.remaining() < 2 * MARGIN_S + POLL_S:
            log(f"  drain: stopping to leave time for aggregate; in flight {waiting}")
            return PENDING
        log(f"  drain: waiting on {waiting}" + (f"; blocked {sorted(set(srcs) - set(waiting))}"
                                                if set(srcs) - set(waiting) else ""))
        guard()
        time.sleep(POLL_S)
        guard()
    return PENDING


def inflight(item: str) -> int:
    """Tasks/jobs of an item still running remotely (GEE exports, CDS/ADS jobs), as of its last run()."""
    if item == "geoscf":
        return INFLIGHT.get("geoscf_v1" + sfx(), 0) + INFLIGHT.get("geoscf_v2" + sfx(), 0)
    return INFLIGHT.get(item + sfx(), 0)


def worldpop_clip(dry):
    """Local, no download: cut each centre's bounding rectangle (+0.01 deg, as gee_clips) out of the WorldPop country
    GeoTIFF that covers it, in the file's native grid, and store `<cand_id>.npz` in the gee_clips format (value, col,
    row, crs, transform, band, meta; no-data -> NaN). A centre whose rectangle crosses a border is cut from every country
    file it touches, the grids are aligned through the shared WorldPop global 3 arc-second lattice, and summed where
    both have data. Once every centre is clipped the country files are only needed to re-clip.
    A clip without any data is finished only if the centre's OWN country file was read: then `<cand_id>.nodata.json`
    says so and no .npz is written, so a reader finds the population missing, never zero. Without that file it stays
    PENDING (Kosovo was cut from the Serbian file only, which is blank there)."""
    import json
    import numpy as np
    import rasterio
    from rasterio.windows import from_bounds
    from shapely.geometry import box, shape
    tag, rows = geometry()
    out = STATIC / "worldpop_2025" / tag
    tifs = sorted((RAW / "worldpop").glob("*_pop_2025_CN_100m_R2025A_v1.tif"))
    todo = [r for r in rows if not (out / f"{r['cand_id']}.npz").exists()
            and not (out / f"{r['cand_id']}.nodata.json").exists()]
    iso = centres().set_index("cand_id").iso
    log(f"  worldpop_clip: {len(rows)} centres, {len(todo)} to clip from {len(tifs)} country files")
    if not todo or dry:
        return DONE
    out.mkdir(parents=True, exist_ok=True)
    srcs = [rasterio.open(t) for t in tifs]
    status = DONE
    try:
        for i, r in enumerate(todo):
            guard()
            w, s_, e, n = shape(r["geom"]).buffer(0.01).bounds
            hits = [d for d in srcs if box(*d.bounds).intersects(box(w, s_, e, n))]
            if not hits:
                log(f"  worldpop_clip {r['cand_id']}: no country file covers it (PENDING)")
                status = PENDING
                continue
            ref = hits[0]
            px = ref.transform.a
            col0 = int(np.floor((w - ref.transform.c) / px + 1e-6))
            row0 = int(np.floor((ref.transform.f - n) / px + 1e-6))
            col1 = int(np.ceil((e - ref.transform.c) / px - 1e-6))
            row1 = int(np.ceil((ref.transform.f - s_) / px - 1e-6))
            v = np.full((row1 - row0, col1 - col0), np.nan, dtype="float32")
            for d in hits:
                if abs(d.transform.a - px) > 1e-12 or abs(d.transform.e + px) > 1e-12:
                    raise ValueError(f"{d.name}: pixel size differs from {ref.name}")
                oc = (d.transform.c - ref.transform.c) / px
                orr = (ref.transform.f - d.transform.f) / px
                if abs(oc - round(oc)) > 1e-3 or abs(orr - round(orr)) > 1e-3:
                    raise ValueError(f"{d.name}: grid not aligned with {ref.name}")
                oc, orr = int(round(oc)), int(round(orr))
                c0, r0 = max(col0 - oc, 0), max(row0 - orr, 0)
                c1, r1 = min(col1 - oc, d.width), min(row1 - orr, d.height)
                if c1 <= c0 or r1 <= r0:
                    continue
                a = d.read(1, window=((r0, r1), (c0, c1)), masked=True).astype("float32").filled(np.nan)
                sl = (slice(r0 + orr - row0, r1 + orr - row0), slice(c0 + oc - col0, c1 + oc - col0))
                cur = v[sl]
                v[sl] = np.where(np.isnan(cur), a, np.where(np.isnan(a), cur, cur + a))
            if not np.isfinite(v).any():
                own = f"{ISO3[iso[r['cand_id']]].lower()}_pop_"
                used = [os.path.basename(d.name) for d in hits]
                if any(u.startswith(own) for u in used):
                    write_bytes(out / f"{r['cand_id']}.nodata.json", json.dumps(dict(
                        cand_id=r["cand_id"], source="worldpop_2025", population=None, files=used,
                        reason="WorldPop has no data inside this city; missing, not zero")).encode())
                    log(f"  worldpop_clip {r['cand_id']}: no data in its own country file; recorded as missing")
                else:
                    log(f"  worldpop_clip {r['cand_id']}: clip entirely no-data, own country file not held (PENDING)")
                    status = PENDING
                continue
            cols, rws = np.meshgrid(np.arange(col0, col1, dtype="int32"), np.arange(row0, row1, dtype="int32"))
            tmp = out / f"{r['cand_id']}.tmp.npz"
            tr = np.asarray([px, 0.0, ref.transform.c, 0.0, -px, ref.transform.f], dtype="float64")
            np.savez_compressed(tmp, value=v, col=cols, row=rws, crs=str(ref.crs), transform=tr, band="population",
                                meta=json.dumps(dict(source="worldpop_2025", cand_id=r["cand_id"], tag=tag,
                                                     files=[os.path.basename(d.name) for d in hits])))
            os.replace(tmp, out / f"{r['cand_id']}.npz")
            if (i + 1) % 100 == 0:
                log(f"  worldpop_clip: {i + 1}/{len(todo)}")
    finally:
        for d in srcs:
            d.close()
    return status


# Order (2026-12-19): quick priority-1 metadata first; then every ASYNC submission (Earth Engine exports, CDS/ADS jobs)
# so the remote queues work while the rest downloads; then small direct files; then the long, budgeted items
# (ITEM_BUDGET_S: osm_targeted, ghs_pop, landscan, worldpop) so none can starve the others; finally the drain (polls
# and keeps submitting) and the local-day aggregation.
ORDER = [
    # priority 1, fast
    "fireworks", "ucdb", "aqs_meta", "eea_meta", "japan_sites", "korea_sites", "victoria", "hk_epic", "turkiye",
    # async submissions: Earth Engine (statics first, then series by priority), CDS/ADS
    "ghs_built", "dem", "viirs", "terrain_pop", "imerg", "cams_nrt", "era5", "merra2", "maiac", "geoscf", "firms",
    "gfas", "cams_overlap", "era5_pl", "cams_glob_ant",
    # the same per-city items for cities added after the main list was frozen
    "supplement",
    # small direct downloads
    "natearth", "worldbank", "gppd", "oni", "who_gho", "edgar", "koppen", "firms_viirs",
    # long, time-budgeted
    "osm_targeted", "ghs_pop", "landscan", "worldpop", "worldpop_clip",
    # local finish
    "gee_drain", "aggregate",
]
GEE_ITEMS = ["ghs_built", "dem", "viirs", "terrain_pop", "imerg", "cams_nrt", "era5", "merra2", "maiac", "geoscf", "firms"]
DS_ITEMS = ["gfas", "cams_overlap", "era5_pl", "cams_glob_ant"]
EXPLICIT_ONLY = ["osm"]   # deprecated: 93 Geofabrik extracts, ~23.6 GB; never part of `all`
FUNCS = {k: globals()[k] for k in ORDER + EXPLICIT_ONLY}


def main() -> int:
    global _ITEM_DEADLINE
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true",
                    help="metadata checks plus ONE real test unit per item where cheap (nothing stored)")
    ap.add_argument("item", choices=ORDER + EXPLICIT_ONLY + ["all"])
    a = ap.parse_args()
    items = ORDER if a.item == "all" else [a.item]
    dl = night_guard.deadline()
    log(f"p1v2_fetch2 {'DRY RUN ' if a.dry_run else ''}{len(items)} items; window {W0.date()} -> {W1.date()}; "
        f"deadline {'none' if dl is None else time.strftime('%H:%M', time.localtime(dl))}")
    res = {}
    for s in items:
        log(f"== {s}")
        b = ITEM_BUDGET_S.get(s)
        _ITEM_DEADLINE = None if (a.dry_run or b is None) else time.time() + b
        t0 = time.time()
        try:
            res[s] = FUNCS[s](a.dry_run)
        except SystemExit:
            raise                                                        # night_guard: exit 75
        except ItemBudget:
            log(f"  {s}: time budget {b / 60:.0f} min used; left PENDING, next item")
            res[s] = PENDING
        except Exception as e:                                           # noqa: BLE001
            log(f"  {s}: ERROR {type(e).__name__}: {str(e)[:240]} (left pending)")
            res[s] = PENDING
        finally:
            _ITEM_DEADLINE = None
        log(f"  {s}: {res.get(s)} ({time.time() - t0:.0f} s)")
    log("summary: " + ", ".join(f"{k}={v}" for k, v in res.items()))
    if a.dry_run:
        tot = sum(SIZES.values())
        log("sizes (estimated, bytes not yet local): " + ", ".join(f"{k} {v / 1e9:.2f} GB" for k, v in
                                                                     sorted(SIZES.items(), key=lambda x: -x[1])))
        log(f"total estimated {tot / 1e9:.2f} GB")
        bad = [k for k, v in res.items() if v == PENDING]
        log(f"dry run: {'ALL ITEMS PASSED' if not bad else 'FAILED: ' + ', '.join(bad)}")
    return 3 if PENDING in res.values() else 0


if __name__ == "__main__":
    sys.exit(main())
