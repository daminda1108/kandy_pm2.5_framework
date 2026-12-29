"""p1v2_ledger.py -- freshness ledger of Paper 1 v2 (plan 12.1): which places already have a PM2.5-derived statistic.

WHY A NEW ONE. The earlier ledger (paper1_wp1_ledger.py) looked for four ID column names and skipped tables keyed any
other way, so 12 'fresh' confirmation cities had already been scored (F.186). This one is POSITIONAL: it opens every
stored table and turns each row that carries a PM2.5-derived statistic into evidence at a coordinate.

  1. TABLES   every .csv / .parquet under data/processed, results and the --scratch folders, except EXEMPT (raw
              downloads, drivers, byte copies of tables scanned elsewhere). JSON, text and pickles are NOT read.
  2. SCORED   a table is evidence when one of its columns names a PM2.5-derived quantity (STAT_RX).
  3. PLACE    rows use their own lat/lon; otherwise their ID is looked up in a registry built from every table that has
              both an ID and coordinates. IDs with no coordinates are LISTED in unresolved.csv, never dropped.
  4. MATCH    a candidate city is scored if evidence lies within its radius (default 30 km of its centre).
  5. NETWORK  every network with a scored city is forced to D. Networks at or below 20 % scored cities may be
              randomised, and their scored cities leave Cn (the fallback of 12.1).

TWO READINGS. The proxy panel of 2026-12-17 stored a mean PM2.5 per site (its level screen). Plan 12.1 counts any mean;
plan 12.2 allows QC before the freeze. Every result is therefore given twice: 'strict' counts those files, 'qc_ok' does
not. Which one binds is a decision for the spec, not for this script.

Only names, IDs and coordinates are read into the output; no PM2.5 value is copied.

  python scripts/p1v2_ledger.py scan  [--scratch DIR ...]     -> data/processed/p1v2/ledger/{evidence,unresolved,files}.csv
  python scripts/p1v2_ledger.py match CITIES.csv              -> .../{cities,networks}.csv   (needs city,network,lat,lon)
"""
from __future__ import annotations

import argparse
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

REPO = Path(__file__).resolve().parents[1]
DP = REPO / "data" / "processed"
OUT = DP / "p1v2" / "ledger"
MATCH_KM = 30.0
FALLBACK_SHARE = 0.20

# Raw units, drivers and copies: they hold no PM2.5-derived statistic, or repeat a table scanned elsewhere.
EXEMPT = ("p1v2/raw/", "p1v2/drivers/", "p1v2/static/", "p1v2/cache/", "p1v2/ledger/", "p1v2/logs/",
          "modular/openaq_archive/units/", "cnemc_panel/raw/", "cnemc_panel/roads/", "cnemc_panel/openaq_census/",
          "hysplit/", "modular/geo_grid/", "modular/rich_streams/", "modular/blh_", "modular/drivers",
          "stage2/kaggle_logs/", "pinn_inputs/", "tier_c/", "_backup", "p1v2_synth/", "p1v2_sim/",
          "cnemc_panel/cities/", "modular/openaq/", "modular/confirmation/openaq/", "modular/confirmation/drivers/",
          "modular/confirmation/aod/", "modular/confirmation/geo_grid/", "modular/fullnet/capped/",
          "modular/fullnet/full/", "modular/fullnet/mirror_", "paper1_curve/predictors/", "paper1_curve/osm_local/",
          "spatial_curve/shard_out/", "spatial_curve/kaggle", "spatial_curve_full/kaggle/", "/dl/grids/",
          "decomp/backup_", "decomp/_prerebuild_")
QC_OUTPUT = ("p1v2/panel_proxy", "p1v2/panel/", "p1v2/candidate_centres.csv", "p1v2/census_pool.csv")
STAT_RX = re.compile(
    r"(^|_)(mse|rmse|mae|lmr|theta|skill|rho\d*|bias|r2|cov90|width|exceed|tail|spatial_signal|sd_ratio|seasonal_r|"
    r"obs_mean|mod_mean|annual_mean|static_mean|mean_pm25|pm25_(mean|p\d+|city|station_mean|obs_mean|\w*pred|q\d+)|"
    r"gain|wins|z?E\d+(k\d+)?|ghap|first2|bg|bgm2|s36|Bud\d\w*|gap|th|corr|pearson|spearman|amp|mfrac|tilt|daily)(_|$)"
    r"|^(null|raw|day|cal|k|m)\d+(_|$)|^(pm|r|est|difference_z)$", re.I)
NOT_STAT = {"daily", "d_km", "est_loss", "ghap_year"}
PM_RX = re.compile(r"^(pm25|pm2_5|pm2\.5|obs|pm25_observed)$", re.I)       # modelling frames of city means / predictions
PRED_RX = re.compile(r"^(F0|F1|pred|q50|oof|MOS)", re.I)
ID_COLS = ("city", "cid", "cluster", "city_id", "slug", "loc_id", "location_id", "id")
LAT, LON = ("lat", "latitude", "lat_c"), ("lon", "lng", "longitude", "lon_c")
_COORD_ID = re.compile(r"_([+-]\d{2,3}\.\d{2})_([+-]\d{3,4}\.\d{2})$")                          # px_/uc_ city labels


def is_stat(cols) -> list[str]:
    """Columns naming a PM2.5-derived statistic. A bare observed column counts only beside a prediction column."""
    c = [x for x in map(str, cols) if STAT_RX.search(x) and x.lower() not in NOT_STAT]
    if not c and any(PM_RX.match(str(x)) for x in cols) and any(PRED_RX.match(str(x)) for x in cols):
        c = [x for x in map(str, cols) if PRED_RX.match(x)]
    return c


def norm_id(x) -> str | None:
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return None
    s = str(x).strip()
    s = s[:-2] if re.fullmatch(r"\d+\.0", s) else s
    return None if s == "" or s.upper() in ("NAN", "NONE", "MEDIAN", "MEAN", "ALL", "POOLED") else s


def hav(lat1, lon1, lat2, lon2):
    a1, o1, a2, o2 = (np.radians(np.asarray(v, float)) for v in (lat1, lon1, lat2, lon2))
    h = np.sin((a2 - a1) / 2) ** 2 + np.cos(a1) * np.cos(a2) * np.sin((o2 - o1) / 2) ** 2
    return 2 * 6371.0088 * np.arcsin(np.sqrt(np.clip(h, 0, 1)))


def scheme(rel: str) -> str:
    """ID scheme of a table. Cluster numbers restart in each spatial-curve run and in the OpenAQ manifest, so a bare
    number means different cities in different folders."""
    for s in ("spatial_curve_full", "spatial_curve"):
        if f"/{s}/" in "/" + rel:
            return s
    return "ladder"


def classify(rel: str) -> str:
    if any(e in rel for e in EXEMPT):
        return "exempt"
    return "scan"


def kind(rel: str) -> str:
    """'qc' = a per-site mean stored by the panel builder's own level screen (R7); 'stat' = anything else."""
    return "qc" if any(q in rel for q in QC_OUTPUT) else "stat"


def read_table(path: Path, rel: str):
    """(status, rows). rows: id, scheme, lat, lon, scored -- one per distinct place."""
    try:
        cols = list(pd.read_csv(path, nrows=0).columns) if path.suffix == ".csv" else pq.read_schema(path).names
    except Exception as e:                                                       # noqa: BLE001
        return f"unreadable:{type(e).__name__}", None
    low = {str(c).lower(): c for c in cols}
    idc = next((low[c] for c in ID_COLS if c in low), None)
    la, lo = next((low[c] for c in LAT if c in low), None), next((low[c] for c in LON if c in low), None)
    stat = is_stat(cols)
    if idc is None and la is None:
        return ("stat_without_place" if stat else "no_place"), None
    if not stat and (idc is None or la is None):
        return "id_or_place_only", None
    use = list(dict.fromkeys(c for c in (idc, la, lo) if c is not None))
    try:
        d = pd.read_csv(path, usecols=use, dtype=str) if path.suffix == ".csv" else pd.read_parquet(path, columns=use)
    except Exception as e:                                                       # noqa: BLE001
        return f"unreadable:{type(e).__name__}", None
    d = d.drop_duplicates()
    r = pd.DataFrame({"id": [norm_id(x) for x in d[idc]] if idc else None,
                      "lat": pd.to_numeric(d[la], errors="coerce").to_numpy() if la and lo else np.nan,
                      "lon": pd.to_numeric(d[lo], errors="coerce").to_numpy() if la and lo else np.nan})
    r["scheme"], r["scored"] = scheme(rel), bool(stat)
    r = r[r.id.notna() | r.lat.notna()].drop_duplicates()
    return ("scored" if stat else "registry"), r


def named_places() -> dict:
    """Older single-city analyses are keyed by name (centres from the earlier ledger, plus the station tables)."""
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from paper1_wp1_ledger import NAMED
    out = {k: (v[0], v[1]) for k, v in NAMED.items()}
    for f in sorted((DP / "stage2").glob("*_station_metadata.csv")):
        m = pd.read_csv(f)
        la, lo = (next((c for c in m.columns if c.lower() in s), None) for s in (LAT, LON))
        if la and lo:
            out.setdefault(f.name.replace("_station_metadata.csv", ""), (m[la].median(), m[lo].median()))
    return out


def plain(x: str) -> str:
    import unicodedata
    return re.sub(r"[^a-z]", "", unicodedata.normalize("NFKD", x).encode("ascii", "ignore").decode().lower())


def by_name(k: str, names: dict):
    """'Kathmandu Valley', "Tai'an (foot of Mt Tai, Shandong)" -> the named place whose name starts the label."""
    if not re.match(r"[^\W\d_]{4,}|Tai'an", k):
        return None
    return next((v for n, v in names.items() if len(n) >= 5 and plain(k).startswith(plain(n))), None)


def resolve(rows: pd.DataFrame, names: dict):
    """Fill missing coordinates from the registry (same scheme first, then any). Returns (evidence, unresolved)."""
    have = rows[rows.lat.notna() & rows.id.notna()]
    reg = have.groupby(["scheme", "id"])[["lat", "lon"]].median()
    anyreg = have[~have.id.astype(str).str.fullmatch(r"\d+")].groupby("id")[["lat", "lon"]].median()
    ev = rows[rows.scored].copy()
    for i in ev.index[ev.lat.isna()]:
        s, k = ev.at[i, "scheme"], ev.at[i, "id"]
        m = _COORD_ID.search(k)
        if (s, k) in reg.index:
            p = reg.loc[(s, k)]
        elif k in anyreg.index:
            p = anyreg.loc[k]
        elif m:
            p = (float(m.group(1)), float(m.group(2)))
        elif by_name(k, names) is not None:
            p = by_name(k, names)
        else:
            continue
        la, lo = tuple(p)
        ev.at[i, "lat"], ev.at[i, "lon"] = float(la), float(lo)
    return ev[ev.lat.notna()], ev[ev.lat.isna()]


def scan(scratch=(), roots=None, out: Path = OUT):
    roots = roots or [(DP, ""), (REPO / "results", "results/")] + [(Path(s), f"scratch:{Path(s).name}/") for s in scratch]
    todo, log = [], []
    for root, pre in roots:
        if not Path(root).exists():
            raise SystemExit(f"scan root missing: {root}")               # a silent skip would call places fresh
        for p in sorted(Path(root).rglob("*")):
            if p.suffix.lower() in (".csv", ".parquet") and p.is_file():
                rel = pre + p.relative_to(root).as_posix()
                k = classify(rel)
                (todo.append((p, rel)) if k == "scan" else log.append((rel, k)))
    rows = []
    with ThreadPoolExecutor(4) as ex:
        for (p, rel), (st, r) in zip(todo, ex.map(lambda t: read_table(*t), todo)):
            log.append((rel, st))
            if r is not None and len(r):
                rows.append(r.assign(file=rel, kind=kind(rel)))
    rows = pd.concat(rows, ignore_index=True)
    ev, un = resolve(rows, named_places())
    ev = ev.assign(lat=ev.lat.round(3), lon=ev.lon.round(3))
    ev = ev.groupby(["kind", "lat", "lon"]).agg(n_files=("file", "nunique"), id=("id", "first"),
                                        files=("file", lambda s: ";".join(sorted(set(s))[:4]))).reset_index()
    un = un.groupby(["scheme", "id"]).agg(n_files=("file", "nunique"), file=("file", "first")).reset_index()
    lg = pd.DataFrame(log, columns=["file", "status"])
    out.mkdir(parents=True, exist_ok=True)
    for d, n in ((ev, "evidence.csv"), (un, "unresolved.csv"), (lg, "files.csv")):
        d.to_csv(out / (n + ".tmp"), index=False)
        (out / (n + ".tmp")).replace(out / n)
    return ev, un, lg


def newer_than(t: float, roots=None) -> list[str]:
    """Result tables on disk written after time t that a scan would read (the panel's own files apart)."""
    out = []
    for root, pre in roots or [(DP, ""), (REPO / "results", "results/")]:
        for p in Path(root).rglob("*"):
            if p.suffix.lower() in (".csv", ".parquet") and p.is_file() and p.stat().st_mtime > t:
                rel = pre + p.relative_to(root).as_posix()
                if classify(rel) == "scan" and kind(rel) != "qc":
                    out.append(rel)
    return sorted(out)


def nearest(c: pd.DataFrame, ev: pd.DataFrame):
    if not len(ev):
        return np.full(len(c), np.inf), np.array([""] * len(c), dtype=object)
    d = hav(c.lat.to_numpy()[:, None], c.lon.to_numpy()[:, None], ev.lat.to_numpy()[None], ev.lon.to_numpy()[None])
    j = d.argmin(axis=1)
    return d[np.arange(len(c)), j].round(1), ev.files.to_numpy()[j]


def match(cities: pd.DataFrame, ev: pd.DataFrame, km: float = MATCH_KM):
    """Per city: nearest evidence and scored flag. Per network: scored share and status (12.1 rules 2 and 3), under
    both readings of the panel builder's own QC means."""
    c = cities.reset_index(drop=True).copy()
    c["nearest_km"], c["evidence_file"] = nearest(c, ev[ev.kind == "stat"])
    c["qc_km"], _ = nearest(c, ev[ev.kind == "qc"])
    c["scored_qc_ok"] = c.nearest_km <= km
    c["scored_strict"] = c.scored_qc_ok | (c.qc_km <= km)
    n = c.groupby("network").agg(cities=("city", "size"), scored_qc_ok=("scored_qc_ok", "sum"),
                                 scored_strict=("scored_strict", "sum")).reset_index()
    for r in ("qc_ok", "strict"):
        k = n[f"scored_{r}"]
        n[f"status_{r}"] = np.where(k == 0, "untouched", np.where(k / n.cities <= FALLBACK_SHARE, "fallback", "forced_D"))
        n[f"fresh_{r}"] = np.where(n[f"status_{r}"] == "forced_D", 0, n.cities - k)
    return c, n


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan")
    s.add_argument("--scratch", nargs="*", default=[])
    m = sub.add_parser("match")
    m.add_argument("cities")
    m.add_argument("--km", type=float, default=MATCH_KM)
    a = ap.parse_args()
    if a.cmd == "scan":
        ev, un, lg = scan(a.scratch)
        print(lg.status.str.split(":").str[0].value_counts().to_string())
        print(f"evidence points {len(ev):,}; unresolved IDs {len(un):,} (see {OUT / 'unresolved.csv'})")
        return 0
    c, n = match(pd.read_csv(a.cities), pd.read_csv(OUT / "evidence.csv"), a.km)
    c.to_csv(OUT / "cities.csv", index=False)
    n.to_csv(OUT / "networks.csv", index=False)
    print(n.sort_values(["status_qc_ok", "network"]).to_string(index=False))
    for r in ("qc_ok", "strict"):
        print(f"fresh ({r}): {int((n[f'status_{r}'] != 'forced_D').sum())} networks, {int(n[f'fresh_{r}'].sum())} cities")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
