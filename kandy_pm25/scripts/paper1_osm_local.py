"""paper1_osm_local.py -- the Paper 1 road predictors from LOCAL OpenStreetMap extracts instead of Overpass.

Why (2026-10-27): spatial_curve_predictors.osm_city_tiled spends almost all of its time waiting for an Overpass
slot (one city 43-193 min; ~130 h for the 94 cities left). Reading the same ways from Geofabrik extracts gives the
same predictors in minutes. The frozen modules are NOT edited: this file reuses their tile layout (scp._tiles),
classes (blp.ROAD_CLASSES) and feature code (scp._segments, scp._road_features), and replaces only the fetch.

Equivalence with the Overpass route:
  * Overpass query: way[highway~"^(motorway|trunk|primary|secondary|tertiary|residential|unclassified|
    living_street|service)(_link)?$"](tile); out geom.  Only tags in ROAD_CLASSES are kept afterwards, so a
    TagFilter on exactly those tags selects the same ways.
  * A way is kept for a city when any of its segments meets any of the city's tiles (node inside OR segment
    crossing); duplicates across tiles and across extracts are dropped by way id, as osm_city_tiled does.
  * `parity` rebuilds already-finished cities and compares with their Overpass-built files.

Steps (data in data/external/osm_extracts/, work in data/processed/modular/paper1_curve/osm_local/):
  pts      sampling points for every city still without them (same seeded GEE call as the job; reverse order)
  plan     smallest Geofabrik extract(s) covering each city's tiles  -> osm_local/plan.csv
  fetch    download the planned extracts (+ .md5 check), resumable
  extract  one pyosmium pass per extract -> osm_local/ways/<extract>__<city>.pkl
  build    merge a city's ways -> predictors/geo_grid/<city>_osm.csv (skips files that exist unless --force)
  parity   build finished cities into osm_local/parity/ and diff against their Overpass files
Usage: python scripts/paper1_osm_local.py pts|plan|fetch|extract|build|parity [--cities a,b] [--force]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pickle
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "scripts"))
import build_lur_predictors as blp          # noqa: E402
import spatial_curve_predictors as scp      # noqa: E402
from paper1_curve_predictors import PRED, PC, cities   # noqa: E402

GD = PRED / "geo_grid"
EXT = REPO / "data" / "external" / "osm_extracts"
WORK = PC / "osm_local"
WAYS = WORK / "ways"
PLAN = WORK / "plan.csv"
INDEX = EXT / "geofabrik_index-v1.json"
UA = blp.UA
BIG = 1.2e9            # an extract larger than this is replaced by smaller regions when they cover the city
TAGS = [("highway", v) for vs in blp.ROAD_CLASSES.values() for v in vs]
CLASS_OF = {v: c for c, vs in blp.ROAD_CLASSES.items() for v in vs}


def _atomic(path: Path, write) -> None:
    tmp = path.with_name(path.name + ".tmp")
    write(tmp)
    os.replace(tmp, path)


def _pts(cid):
    return GD / f"{cid}_pts.csv"


def boxes(cid):
    """The city's tiles as (s, w, n, e), exactly the boxes osm_city_tiled sends to Overpass."""
    g = pd.read_csv(_pts(cid))
    T = scp.TILE_DEG
    return [(i * T, j * T, i * T + T, j * T + T) for i, j in scp._tiles(g)]


# ── pts ───────────────────────────────────────────────────────────────────────────────────────
def cmd_pts(sel):
    import ee
    import build_static_geo_grid as bsg
    ee.Initialize(project="kandypinn")
    C = cities()
    if sel:
        C = C[C.id.isin(sel)]
    for r in C.iloc[::-1].itertuples():          # reverse: the running job walks forward
        f = _pts(r.id)
        if f.exists():
            continue
        t = time.time()
        d = bsg.points_for(r.id, r.lat, r.lon, 40)
        _atomic(f, lambda p: d.to_csv(p, index=False))
        print(f"pts {r.id}: {len(d)} points in {time.time() - t:.0f} s", flush=True)


# ── plan ──────────────────────────────────────────────────────────────────────────────────────
def _index():
    if not INDEX.exists():
        EXT.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request("https://download.geofabrik.de/index-v1.json", headers=UA)
        data = urllib.request.urlopen(req, timeout=120).read()
        _atomic(INDEX, lambda p: p.write_bytes(data))
    from shapely.geometry import shape
    out = []
    for f in json.loads(INDEX.read_text(encoding="utf-8"))["features"]:
        p = f["properties"]
        if "pbf" in p.get("urls", {}):
            g = shape(f["geometry"])
            out.append(dict(id=p["id"], url=p["urls"]["pbf"], geom=g, area=g.area))
    return sorted(out, key=lambda r: r["area"])


_SIZES = {}


def _size(url):
    if url not in _SIZES:
        req = urllib.request.Request(url, method="HEAD", headers=UA)
        _SIZES[url] = int(urllib.request.urlopen(req, timeout=60).headers.get("Content-Length", 0))
    return _SIZES[url]


def cmd_plan(sel):
    from shapely.geometry import box
    from shapely.ops import unary_union
    regs = _index()
    rows = []
    for r in cities().itertuples():
        if sel and r.id not in sel:
            continue
        if not _pts(r.id).exists():
            print(f"plan {r.id}: no pts yet, skipped", flush=True)
            continue
        need = unary_union([box(w, s, e, n) for s, w, n, e in boxes(r.id)])
        single = next((g for g in regs if g["geom"].contains(need)), None)
        chosen = [single] if single and _size(single["url"]) <= BIG else None
        if chosen is None:                       # smallest regions that together cover the tiles
            cand = [g for g in regs if g["geom"].intersects(need) and _size(g["url"]) <= BIG]
            chosen, left = [], need
            for g in cand:                       # smallest first; skip a region inside one already chosen
                if left.is_empty or left.area < 1e-9:
                    break
                if g["geom"].intersects(left) and not any(c["geom"].contains(g["geom"]) for c in chosen):
                    chosen.append(g)
                    left = left.difference(g["geom"])
            # a sliver under 1 % is open water outside every land region (Chicago: Lake Michigan); it has no roads,
            # and falling back to the multi-GB parent (us-midwest) stalled the extract pass for hours on this disk
            if not (left.is_empty or left.area < 0.01 * need.area):
                chosen = [single] if single else []
                print(f"plan {r.id}: small regions do not cover it; using {single and single['id']}", flush=True)
        for g in chosen:
            rows.append(dict(city=r.id, extract=g["id"], url=g["url"], bytes=_size(g["url"])))
    p = pd.DataFrame(rows)
    WORK.mkdir(parents=True, exist_ok=True)
    _atomic(PLAN, lambda f: p.to_csv(f, index=False))
    u = p.drop_duplicates("extract")
    print(f"plan: {p.city.nunique()} cities, {len(u)} extracts, {u.bytes.sum() / 1e9:.2f} GB", flush=True)


# ── fetch ─────────────────────────────────────────────────────────────────────────────────────
def _md5(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def _pbf(name):
    return EXT / f"{name.replace('/', '_')}.osm.pbf"


def cmd_fetch(sel):
    import subprocess
    p = pd.read_csv(PLAN).drop_duplicates("extract").sort_values("bytes")
    EXT.mkdir(parents=True, exist_ok=True)
    for r in p.itertuples():
        dest = _pbf(r.extract)
        if dest.exists() and dest.with_suffix(".ok").exists():
            continue
        for attempt in range(6):                 # this network drops connections; a timeout here killed a run
            try:
                md5 = urllib.request.urlopen(urllib.request.Request(r.url + ".md5", headers=UA),
                                             timeout=60).read().decode().split()[0]
                break
            except Exception as e:                                         # noqa: BLE001
                print(f"fetch {r.extract}: md5 read failed ({e}), retry", flush=True)
                time.sleep(30 * (attempt + 1))
        else:
            raise SystemExit(f"fetch {r.extract}: md5 unreadable")
        part = dest.with_suffix(".part")
        for attempt in range(12):
            t = time.time()
            rc = subprocess.call(["curl", "-sS", "-L", "-C", "-", "--retry", "5", "--retry-delay", "10",
                                  "-A", UA["User-Agent"], "-o", str(part), r.url])
            if rc == 0 and _md5(part) == md5:
                os.replace(part, dest)
                dest.with_suffix(".ok").write_text(md5)
                print(f"fetch {r.extract}: {dest.stat().st_size / 1e6:.0f} MB in {time.time() - t:.0f} s, md5 ok",
                      flush=True)
                break
            if rc == 0:                          # complete but wrong: start over
                print(f"fetch {r.extract}: attempt {attempt + 1} md5 mismatch; restarting clean", flush=True)
                part.unlink(missing_ok=True)
            else:                                # network error: curl -C - resumes the partial file
                print(f"fetch {r.extract}: attempt {attempt + 1} failed (rc {rc}); resuming", flush=True)
                time.sleep(60)
        else:
            raise SystemExit(f"fetch {r.extract} failed 12 times")


# ── extract ───────────────────────────────────────────────────────────────────────────────────
def _hits(xy, bx):
    """True when the polyline xy (lat, lon) meets any (s, w, n, e) box: a node inside, or a segment crossing."""
    la, lo = xy[:, 0], xy[:, 1]
    for s, w, n, e in bx:
        if ((la >= s) & (la <= n) & (lo >= w) & (lo <= e)).any():
            return True
    if len(xy) < 2:
        return False
    from shapely.geometry import LineString, box
    line = LineString(xy[:, ::-1])
    return any(line.intersects(box(w, s, e, n)) for s, w, n, e in bx)


def cmd_extract(sel):
    import osmium
    p = pd.read_csv(PLAN)
    if sel:
        p = p[p.city.isin(sel)]
    WAYS.mkdir(parents=True, exist_ok=True)
    for ext, grp in p.groupby("extract"):
        todo = [c for c in grp.city if not (WAYS / f"{ext.replace('/', '_')}__{c}.pkl").exists()]
        if not todo:
            continue
        pbf = _pbf(ext)
        if not pbf.with_suffix(".ok").exists():
            print(f"extract {ext}: not downloaded yet, skipped", flush=True)
            continue
        bx = {c: boxes(c) for c in todo}
        env = {c: (min(b[0] for b in v), min(b[1] for b in v), max(b[2] for b in v), max(b[3] for b in v))
               for c, v in bx.items()}
        got = {c: {} for c in todo}
        store = WORK / f"nodes_{ext.replace('/', '_')}.idx"
        store.unlink(missing_ok=True)
        t = time.time()
        fp = (osmium.FileProcessor(str(pbf), osmium.osm.NODE | osmium.osm.WAY)
              .with_locations(f"sparse_file_array,{store}")
              .with_filter(osmium.filter.EntityFilter(osmium.osm.WAY))
              .with_filter(osmium.filter.TagFilter(*TAGS)))
        n = 0
        for w in fp:
            pts = [(nd.lat, nd.lon) for nd in w.nodes if nd.location.valid()]
            if not pts:
                continue
            xy = np.asarray(pts, float)
            s0, w0, n0, e0 = xy[:, 0].min(), xy[:, 1].min(), xy[:, 0].max(), xy[:, 1].max()
            for c in todo:
                s, ww, nn, e = env[c]
                if n0 < s or s0 > nn or e0 < ww or w0 > e:
                    continue
                if _hits(xy, bx[c]):
                    got[c][w.id] = (CLASS_OF[w.tags["highway"]], pts)
            n += 1
        for c in todo:
            f = WAYS / f"{ext.replace('/', '_')}__{c}.pkl"
            _atomic(f, lambda q, d=got[c]: q.write_bytes(pickle.dumps(d, protocol=5)))
        del fp                                   # releases the node store; on Windows it stays open until then
        import gc
        gc.collect()
        try:
            store.unlink(missing_ok=True)
        except PermissionError:
            print(f"extract {ext}: node store still open, left at {store.name}", flush=True)
        print(f"extract {ext}: {n:,} road ways read in {(time.time() - t) / 60:.1f} min; "
              + ", ".join(f"{c} {len(got[c]):,}" for c in todo), flush=True)


# ── build ─────────────────────────────────────────────────────────────────────────────────────
def features(cid, exts):
    ways = {}
    for ext in exts:
        ways.update(pickle.loads((WAYS / f"{ext.replace('/', '_')}__{cid}.pkl").read_bytes()))
    g = pd.read_csv(_pts(cid))
    mids, lens, cls_of = [], [], []
    for cls, pts in ways.values():               # same post-processing as scp.osm_city_tiled
        m, l_ = scp._segments(pts)
        if len(m):
            mids.append(m); lens.append(l_); cls_of += [cls] * len(m)
    if not mids:
        return scp._road_features(g, np.empty((0, 2)), np.empty(0), np.empty(0, dtype=object)), 0
    return scp._road_features(g, np.vstack(mids), np.concatenate(lens), np.asarray(cls_of)), len(ways)


def _ready(p):
    ok = {}
    for c, grp in p.groupby("city"):
        if all((WAYS / f"{e.replace('/', '_')}__{c}.pkl").exists() for e in grp.extract):
            ok[c] = list(grp.extract)
    return ok


def cmd_build(sel, force=False):
    p = pd.read_csv(PLAN)
    for c, exts in _ready(p).items():
        if sel and c not in sel:
            continue
        f = GD / f"{c}_osm.csv"
        if f.exists() and not force:
            continue
        d, nw = features(c, exts)
        _atomic(f, lambda q: d.to_csv(q, index=False))
        _provenance(c, exts, nw)
        print(f"build {c}: {nw:,} ways from {'+'.join(exts)}", flush=True)


def _osm_base(ext):
    import osmium
    h = osmium.io.Reader(str(_pbf(ext)), osmium.osm.NOTHING).header()
    return h.get("osmosis_replication_timestamp", "")


def _provenance(cid, exts, nw):
    """One row per city built here: which extracts, their md5 and OSM data date (a city absent from this file got
    its roads from Overpass, dated by its file time)."""
    f = WORK / "provenance.csv"
    old = pd.read_csv(f, dtype=str) if f.exists() else pd.DataFrame()
    row = pd.DataFrame([dict(city=cid, source="geofabrik", extracts="+".join(exts),
                             md5="+".join(_pbf(e).with_suffix(".ok").read_text().strip() for e in exts),
                             osm_base="+".join(_osm_base(e) for e in exts), ways=nw,
                             built=time.strftime("%Y-%m-%dT%H:%M:%S"))])
    new = pd.concat([old[old.city != cid] if len(old) else old, row], ignore_index=True)
    _atomic(f, lambda q: new.to_csv(q, index=False))


def cmd_parity(sel):
    p = pd.read_csv(PLAN)
    out = WORK / "parity"
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for c, exts in _ready(p).items():
        ref = GD / f"{c}_osm.csv"
        if (sel and c not in sel) or not ref.exists():
            continue
        d, nw = features(c, exts)
        d.to_csv(out / f"{c}_osm_local.csv", index=False)
        r = pd.read_csv(ref)
        num = [k for k in r.columns if k.startswith(("road_", "dist_"))]
        a, b = r[num].to_numpy(float), d[num].to_numpy(float)
        rel = np.abs(a - b) / np.maximum(np.abs(a), 1e-9)
        rows.append(dict(city=c, ways=nw, max_abs=float(np.nanmax(np.abs(a - b))),
                         median_rel=float(np.nanmedian(rel)), p95_rel=float(np.nanpercentile(rel, 95)),
                         share_exact=float(np.mean(np.isclose(a, b, rtol=1e-9, atol=1e-9)))))
    s = pd.DataFrame(rows)
    s.to_csv(out / "parity_summary.csv", index=False)
    print(s.to_string(index=False))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["pts", "plan", "fetch", "extract", "build", "parity"])
    ap.add_argument("--cities", default="")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    sel = [c for c in a.cities.split(",") if c]
    {"pts": cmd_pts, "plan": cmd_plan, "fetch": cmd_fetch, "extract": cmd_extract,
     "parity": cmd_parity}.get(a.cmd, lambda s: cmd_build(s, a.force))(sel)
    return 0


if __name__ == "__main__":
    sys.exit(main())
