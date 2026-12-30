"""p1v2_loaders.py -- readers for the Paper 1 v2 station feeds fetched by p1v2_fetch.py (AQS, EEA, MonitorAr, NSW,
SIMAT, RMCAB). p1v2_panel.py reads CNEMC and the OpenAQ cache itself.

Every reader gives the same two objects:
  sites : site_id, src, src_id, provider, iso, lat, lon, siting_class
  hourly: site_id, t_utc (tz-aware), value (ug/m3). t_utc is the END of the hour when HOUR_ENDING[src] is True.

CLOCKS (checked 2026-12-23 against the OpenAQ copy of the same station, lag of the smallest median |difference|):
  aqs        'Date GMT'/'Time GMT', hour BEGINNING (AQS convention); 'Date Local' is never used.
  eea        naive stamps in fixed UTC+01, no DST (declared for all 44,523 metadata rows; PL and NO agree); 'End' is used.
             The OpenAQ copy of EEA data runs ONE HOUR LATE from about 2024-04 in DE, ES, FR, NL and BE, and from
             other dates elsewhere: use this feed, not the OpenAQ copy, wherever both exist.
  monitorar  local legal time without DST (Brazil ended DST in 2019); Rio agrees at UTC-3 in every quarter of 2024.
             Hour-ending: confirmed for Rio on 2026-12-25 against the sun (solar radiation, 2023-25). Not national:
             Maranhao reads one hour different, so check any agency before allow-listing it.
  nsw        Hour 1 = '12 am - 1 am': hour-ending, standard time (UTC+10) all year.
  rmcab      'dd-mm-yyyy 24:00': hour-ending, UTC-5.
  simat      hours 1-24 (midnight written as a bare date): hour-ending, UTC-6. NOT independently confirmed: the OpenAQ
             copy sits at 6 h in 2023Q3 and at 7 h in the other quarters, so +-1 h is open.

No PM2.5 statistic is computed or printed here: under the freshness rule (plan 12.1) a stored mean would mark an
untouched network as scored. `python scripts/p1v2_loaders.py census` prints station and hour COUNTS only.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import re
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

REPO = Path(__file__).resolve().parents[1]
RAW = REPO / "data" / "processed" / "p1v2" / "raw"
CACHE = REPO / "data" / "processed" / "p1v2" / "cache" / "direct"
W0, W1 = pd.Timestamp("2023-07-01"), pd.Timestamp("2026-06-30")      # equal to p1v2_panel.W0/W1 (tested)
YEARS = (2023, 2024, 2025, 2026)
SOURCES = ("aqs", "eea", "monitorar", "nsw", "simat", "rmcab")
HOUR_ENDING = dict(aqs=False, eea=True, monitorar=True, nsw=True, simat=True, rmcab=True)
UTC_OFFSET_H = dict(eea=1, nsw=10, simat=-6, rmcab=-5)               # stamp minus UTC, fixed all year
BR_OFFSET_H = {**{s: -4 for s in ("AM", "MS", "MT", "RO", "RR")}, "AC": -5}                        # others -3
AQS_ISO = {"72": "PR", "78": "VI", "66": "GU"}                       # state code -> ISO; 80 (Mexico), CC (Canada) skipped
SITE_COLS = ["site_id", "src", "src_id", "provider", "iso", "lat", "lon", "siting_class"]
# MonitorAr agency -> provider name of p1v2_panel.ALLOW; other agencies keep "MonitorAr: <agency>" (not allow-listed)
BR_AGENCY = {"CETESB": "Sao Paulo CETESB", "PCRJ/SMAC": "Rio City Hall"}
# feeds that replace the OpenAQ copy: OpenAQ family dropped where the direct feed is loaded
# marks of an hour, for the robustness checks (plan 9.3): not validated (EEA Verification other than 1); measured by a T640 or T640X
PRELIM, T640 = 1, 2
T640_CODES = ("236", "238", "636", "638", "736", "738")              # AQS method codes: as read, data alignment, corrected
REPLACES = {"aqs": ("AirNow", {"US", "PR", "VI", "GU"}), "eea": ("EEA", None)}


def to_utc(naive: pd.Series, offset_h) -> pd.Series:
    """Naive stamps at a fixed offset from UTC -> UTC instants."""
    off = pd.to_timedelta(offset_h, unit="h")
    return (pd.to_datetime(naive) - off).dt.tz_localize("UTC")


def _hourly(site_id, t_utc, value, flag=None) -> pd.DataFrame:
    d = pd.DataFrame({"site_id": np.asarray(site_id), "t_utc": pd.Series(t_utc).reset_index(drop=True),
                      "value": pd.to_numeric(pd.Series(np.asarray(value)), errors="coerce")})
    if flag is not None:
        d["flag"] = np.asarray(flag).astype("int8")
    d = d.dropna(subset=["t_utc", "value"])
    lo, hi = W0.tz_localize("UTC") - pd.Timedelta(days=1), W1.tz_localize("UTC") + pd.Timedelta(days=2)
    return d[(d.t_utc >= lo) & (d.t_utc < hi)].reset_index(drop=True)          # a day each side for local days


def _sites(rows) -> pd.DataFrame:
    s = pd.DataFrame(rows, columns=SITE_COLS)
    s["lat"], s["lon"] = pd.to_numeric(s.lat, errors="coerce"), pd.to_numeric(s.lon, errors="coerce")
    ok = s.lat.between(-90, 90) & s.lon.between(-180, 180) & ~((s.lat == 0) & (s.lon == 0))
    return s[ok].drop_duplicates("site_id").reset_index(drop=True)


# ── AQS ───────────────────────────────────────────────────────────────────────────────────────
def aqs_frame(d: pd.DataFrame, settings: dict | None = None):
    """One chunk of hourly_88101 (strings). One site per monitor (POC); co-located POCs are merged by the panel (R3)."""
    d = d[(d["Parameter Code"] == "88101") & ~d["State Code"].isin(["80", "CC"])]
    aid = d["State Code"] + "-" + d["County Code"] + "-" + d["Site Num"]
    sid = "aqs:" + aid + "-" + d["POC"]
    t = pd.to_datetime(d["Date GMT"] + " " + d["Time GMT"], format="%Y-%m-%d %H:%M").dt.tz_localize("UTC")
    first = ~sid.duplicated()
    s = _sites(dict(site_id=sid[first], src="aqs", src_id=sid[first].str[4:], provider="AQS",
                    iso=d["State Code"][first].map(AQS_ISO).fillna("US"), lat=d["Latitude"][first],
                    lon=d["Longitude"][first], siting_class=aid[first].map(settings or {})))
    h = _hourly(sid, t, d["Sample Measurement"], d["Method Code"].isin(T640_CODES) * T640 if "Method Code" in d else None)
    if "Method Code" in d:                               # first hour of every method and position a monitor reported
        h.attrs["segments"] = pd.DataFrame(dict(
            site_id=sid, method=d["Method Code"], lat=d["Latitude"].astype(float), lon=d["Longitude"].astype(float), first=t)).groupby(
            ["site_id", "method", "lat", "lon"], as_index=False)["first"].min()
    return s, h


def aqs_class(m: pd.DataFrame) -> dict:
    """AQS monitor metadata -> traffic / industrial / background per site. Near-road network or microscale siting =
    traffic; every stated objective 'source oriented' = industrial. AQS 'Land Use' is not used: it describes the
    neighbourhood (18 % of all sites read INDUSTRIAL), not a source the monitor was placed at."""
    k = m["State Code"] + "-" + m["County Code"] + "-" + m["Site Number"]
    tr = m["Networks"].fillna("").str.contains("NEAR ROAD") | m["Measurement Scale"].eq("MICROSCALE")
    so = m["Monitoring Objective"].fillna("").eq("SOURCE ORIENTED")
    tr, so = tr.groupby(k).any(), so.groupby(k).all()
    return {i: "traffic" if tr[i] else "industrial" if so[i] else "background" for i in tr.index}


def read_aqs():
    z = zipfile.ZipFile(RAW / "aqs" / "aqs_monitors.zip")
    m = pd.read_csv(z.open(z.namelist()[0]), dtype=str)
    m = m[m["Parameter Code"] == "88101"]
    setting = aqs_class(m)
    use = ["State Code", "County Code", "Site Num", "Parameter Code", "POC", "Latitude", "Longitude", "Date GMT",
           "Time GMT", "Sample Measurement", "Method Code"]
    for y in YEARS:
        z = zipfile.ZipFile(RAW / "aqs" / f"hourly_88101_{y}.zip")
        for c in pd.read_csv(z.open(z.namelist()[0]), dtype=str, usecols=use, chunksize=1_000_000):
            yield aqs_frame(c, setting)


# ── EEA ───────────────────────────────────────────────────────────────────────────────────────
_HREF = re.compile(r"e[12]a/([A-Z]{2})/([^\"/]+)\.parquet")


def eea_station_index(arcgis: dict, meta: pd.DataFrame):
    """(country, file stem) -> EoI code, and EoI code -> (lat, lon, siting class), from the two EEA station lists."""
    by_file, info = {}, {}
    for f in arcgis["features"]:
        a, g = f["attributes"], f.get("geometry") or {}
        code = a.get("AirQualityStationEoICode")
        if code and g.get("y") is not None:
            info[code] = [g["y"], g["x"], None]
        for m in _HREF.findall(a.get("PopupInfo") or ""):
            by_file[m] = code
    k = meta.dropna(subset=["AirQualityStationEoICode"])
    for r in k.drop_duplicates("SamplingPoint").itertuples():
        by_file.setdefault((r.Countrycode, r.SamplingPoint), r.AirQualityStationEoICode)
    for r in k.drop_duplicates("AirQualityStationEoICode").itertuples():
        cls = r.AirQualityStationType if isinstance(r.AirQualityStationType, str) else None
        cur = info.setdefault(r.AirQualityStationEoICode, [r.Latitude, r.Longitude, None])
        cur[2] = cls
        if pd.isna(pd.to_numeric(cur[0], errors="coerce")):
            cur[0], cur[1] = r.Latitude, r.Longitude
    info = {c: v for c, v in info.items() if pd.notna(pd.to_numeric(v[0], errors="coerce"))}
    return by_file, info


def eea_code(country: str, stem: str, by_file: dict, info: dict) -> str | None:
    """EoI code of a file: the EEA's own link, else the sampling-point list, else a code written in the file name."""
    c = by_file.get((country, stem))
    if c in info:
        return c
    return next((t for t in re.split(r"[^0-9A-Z]+", stem) if t[:2] == country and t in info), None)


def eea_frame(d: pd.DataFrame, site_id: str) -> pd.DataFrame:
    """Hourly valid values (Validity > 0: 1 valid, 2 / 3 below detection) at 'End', fixed UTC+01."""
    d = d[(d.AggType == "hour") & (d.Validity > 0) & (d.Unit == "ug.m-3")]
    return _hourly(np.repeat(site_id, len(d)), to_utc(d.End, UTC_OFFSET_H["eea"]), d.Value.astype(float), (d.Verification != 1) * PRELIM)


def _eea_file(p: Path) -> pd.DataFrame:
    t = pq.read_table(p, columns=["End", "Value", "Unit", "AggType", "Validity", "Verification"], use_threads=False)
    i = t.schema.get_field_index("Value")                               # decimal128 -> double in Arrow (fast)
    return t.set_column(i, "Value", t.column(i).cast(pa.float64())).to_pandas()


def read_eea():
    by_file, info = eea_station_index(
        json.loads((RAW / "eea" / "eea_stations_arcgis.json").read_text(encoding="utf-8")),
        pd.read_csv(RAW / "eea" / "eea_metadata.csv", sep="\t", dtype=str))
    files: dict = {}
    for e in ("e1a", "e2a"):                                            # validated first, then up-to-date
        for p in sorted((RAW / "eea" / e).glob("*/*.parquet")):
            files.setdefault((p.parent.name, p.stem), []).append(p)
    code = {k: eea_code(*k, by_file, info) for k in files}
    unlocated = [k for k, c in code.items() if c is None]

    def one(k):
        sid = f"eea:{k[0]}/{k[1]}"
        h = pd.concat([eea_frame(_eea_file(p), sid) for p in files[k]], ignore_index=True)
        la, lo, cls = info[code[k]]
        return _sites([[sid, "eea", f"{k[0]}/{k[1]}", "EEA", k[0], la, lo, cls]]), h.drop_duplicates("t_utc", keep="first")

    with ThreadPoolExecutor(3) as ex:
        yield from ex.map(one, [k for k in files if code[k] is not None])
    if unlocated:
        print(f"  eea: {len(unlocated)} of {len(files)} sampling points have no station coordinates; left out",
              flush=True)


# ── MonitorAr (Brazil) ────────────────────────────────────────────────────────────────────────
def monitorar_provider(agency: str) -> str:
    for k, v in BR_AGENCY.items():
        if k in agency:
            return v
    return f"MonitorAr: {agency}"


def monitorar_frame(d: pd.DataFrame):
    """One chunk of the national file (strings). Status column: st_situacao_item (2024), st_situacao (2023, 2025)."""
    st = "st_situacao_item" if "st_situacao_item" in d else "st_situacao"
    d = d[(d.cd_normalizado.str.strip() == "MP2,5") & (d[st].str.strip() == "VA")]
    d = d.dropna(subset=["no_fonte_dados", "id_estacao", "nu_latitude", "nu_longitude"])
    sid = "monitorar:" + d.id_estacao
    first = ~sid.duplicated()
    s = _sites(dict(site_id=sid[first], src="monitorar", src_id=d.id_estacao[first],
                    provider=d.no_fonte_dados[first].map(monitorar_provider), iso="BR", lat=d.nu_latitude[first],
                    lon=d.nu_longitude[first], siting_class=None))
    off = d.sg_uf.map(BR_OFFSET_H).fillna(-3).astype(float)
    return s, _hourly(sid, to_utc(pd.to_datetime(d.dh_medicao), off), d.nu_concentracao)


def read_monitorar():
    want = {"no_fonte_dados", "dh_medicao", "nu_concentracao", "st_situacao", "st_situacao_item", "cd_normalizado",
            "id_estacao", "nu_latitude", "nu_longitude", "sg_uf"}
    for y in YEARS:
        p = RAW / "monitorar" / f"dados_monitorar_{y}.zip"
        if not p.exists():
            continue
        z = zipfile.ZipFile(p)
        for c in pd.read_csv(z.open(z.namelist()[0]), dtype=str, usecols=lambda x: x in want, chunksize=1_000_000,
                             encoding="utf-8", encoding_errors="replace"):
            yield monitorar_frame(c)


# ── NSW ───────────────────────────────────────────────────────────────────────────────────────
def nsw_frame(rows: list, coords: dict):
    d = pd.DataFrame(rows)
    if d.empty:
        return _sites([]), _hourly([], pd.Series(dtype="datetime64[ns, UTC]"), [])
    sid = "nsw:" + d.Site_Id.astype(str)
    s = _sites([["nsw:" + str(i), "nsw", str(i), "Australia - New South Wales", "AU", *coords.get(i, (None, None)), None]
                for i in d.Site_Id.unique()])
    t = pd.to_datetime(d.Date) + pd.to_timedelta(d.Hour.astype(int), unit="h")          # Hour 1 ends at 01:00
    return s, _hourly(sid, to_utc(t, UTC_OFFSET_H["nsw"]), d.Value)


def read_nsw():
    co = {s["Site_Id"]: (s.get("Latitude"), s.get("Longitude"))
          for s in json.loads((RAW / "nsw" / "sites.json").read_text(encoding="utf-8"))}
    for p in sorted((RAW / "nsw").glob("site*_*.json.gz")):
        rows = json.loads(gzip.decompress(p.read_bytes()))
        if rows:
            yield nsw_frame(rows, co)


# ── SIMAT (Mexico City) ───────────────────────────────────────────────────────────────────────
def simat_frame(d: pd.DataFrame, cat: pd.DataFrame):
    d = d[(d.id_parameter == "PM2.5") & d.value.notna()]
    sid = "simat:" + d.id_station
    c = cat[cat.cve_estac.isin(d.id_station)]
    s = _sites(dict(site_id="simat:" + c.cve_estac, src="simat", src_id=c.cve_estac, provider="SIMAT", iso="MX",
                    lat=c.latitud, lon=c.longitud, siting_class=None))
    return s, _hourly(sid, to_utc(pd.to_datetime(d.date, format="mixed"), UTC_OFFSET_H["simat"]), d.value)


def read_simat():
    cat = pd.read_csv(RAW / "simat" / "cat_estacion.csv", skiprows=1, encoding="latin1")
    for p in sorted((RAW / "simat").glob("contaminantes_*.csv.gz")):
        raw = p.read_bytes()                                            # served as .gz but the bytes are a zip
        if raw[:2] == b"PK":
            z = zipfile.ZipFile(io.BytesIO(raw))
            raw = z.read(z.namelist()[0])
        else:
            raw = gzip.decompress(raw)
        yield simat_frame(pd.read_csv(io.BytesIO(raw), skiprows=9, dtype=str, encoding="latin1"), cat)


# ── RMCAB (Bogota) ────────────────────────────────────────────────────────────────────────────
def rmcab_frame(rows: list, st: dict):
    d = pd.DataFrame(rows)
    sid = f"rmcab:{st['stationId']}"
    col = [c for c in d.columns if c != "datetime"]
    s = _sites([[sid, "rmcab", str(st["stationId"]), "Bogota", "CO", st["location"]["latitude"],
                 st["location"]["longitude"], None]])
    if d.empty or not col:
        return s, _hourly([], pd.Series(dtype="datetime64[ns, UTC]"), [])
    d = d[d.datetime.astype(str).str.fullmatch(r"\d\d-\d\d-\d{4} \d\d:\d\d")]           # drops 'Summary:' rows
    t = (pd.to_datetime(d.datetime.str[:10], format="%d-%m-%Y")
         + pd.to_timedelta(d.datetime.str[11:13].astype(int), unit="h"))                # 24:00 -> next day 00:00
    return s, _hourly(np.repeat(sid, len(d)), to_utc(t, UTC_OFFSET_H["rmcab"]), d[col[0]])


def read_rmcab():
    st = {s["stationId"]: s for s in json.loads((RAW / "rmcab" / "stations.json").read_text(encoding="utf-8"))}
    for p in sorted((RAW / "rmcab").glob("st*_*.json.gz")):
        i = int(p.name[2:].split("_")[0])
        rows = (json.loads(gzip.decompress(p.read_bytes())) or {}).get("Data") or []
        if i in st:
            yield rmcab_frame(rows, st[i])


# ── common ────────────────────────────────────────────────────────────────────────────────────
READERS = dict(aqs=read_aqs, eea=read_eea, monitorar=read_monitorar, nsw=read_nsw, simat=read_simat, rmcab=read_rmcab)


def load(src: str, near=None, near_km: float = 75.0):
    """(sites, hourly) of one feed; `near` = (lats, lons) keeps only sites within near_km of one of the centres."""
    S, H = [], []
    for s, h in READERS[src]():
        if near is not None and len(s):
            la, lo = np.radians(np.asarray(near[0], float)), np.radians(np.asarray(near[1], float))
            a, b = np.radians(s.lat.to_numpy(float))[:, None], np.radians(s.lon.to_numpy(float))[:, None]
            x = np.sin((a - la) / 2) ** 2 + np.cos(a) * np.cos(la) * np.sin((b - lo) / 2) ** 2
            s = s[(2 * 6371.0088 * np.arcsin(np.sqrt(x))).min(axis=1) <= near_km]
        S.append(s)
        H.append(h[h.site_id.isin(s.site_id)])
    sites = pd.concat(S, ignore_index=True).drop_duplicates("site_id").reset_index(drop=True)
    hourly = pd.concat(H, ignore_index=True)
    return sites, hourly[hourly.site_id.isin(sites.site_id)].reset_index(drop=True)


def replaced_by_direct(openaq: pd.DataFrame, srcs) -> pd.Series:
    """True for OpenAQ sites (family, iso) whose network is loaded from the direct feed instead."""
    out = pd.Series(False, index=openaq.index)
    for s in srcs:
        if s in REPLACES:
            fam, isos = REPLACES[s]
            out |= (openaq.family == fam) & (openaq.iso.isin(isos) if isos else True)
    return out


def _signature(src: str) -> str:
    """Changes when a raw file of the feed or this module changes."""
    h = hashlib.sha256(Path(__file__).read_bytes())
    for p in sorted((RAW / src).rglob("*")):
        if p.is_file():
            h.update(f"{p.relative_to(RAW).as_posix()}|{p.stat().st_size}".encode())
    return h.hexdigest()


def build_cache(src: str) -> pd.DataFrame:
    """One parquet per site (t_utc, value, flag) under cache/direct/<src>/, plus sites.csv written last."""
    d = CACHE / src
    d.mkdir(parents=True, exist_ok=True)
    (d / "sites.csv").unlink(missing_ok=True)
    S, buf, seg = [], {}, []
    for s, h in READERS[src]():
        S.append(s)
        seg.append(h.attrs.get("segments"))
        if len(h):
            t = h.t_utc.astype("datetime64[ns, UTC]").astype("int64").to_numpy() // 10 ** 9
            fl = h.flag.to_numpy("int8") if "flag" in h else np.zeros(len(h), "int8")
            for k, ix in h.groupby("site_id", sort=False).indices.items():
                buf.setdefault(k, []).append((t[ix].astype("int32"), h.value.to_numpy("float32")[ix], fl[ix]))
    S = pd.concat(S, ignore_index=True).drop_duplicates("site_id").reset_index(drop=True)
    n = []
    for i, k in enumerate(S.site_id):
        v = buf.pop(k, None)
        if v is None:
            n.append(0)
            continue
        x = pd.DataFrame({c: np.concatenate(a) for c, a in zip(("t", "value", "flag"), zip(*v))})
        x = x.drop_duplicates("t", keep="first").sort_values("t")
        x.to_parquet(d / f"{i}.parquet", index=False)
        n.append(len(x))
    S = S.assign(file=np.arange(len(S)), hours=n)
    if any(x is not None for x in seg):                  # documented changes of a station (p1v2_screens.break_segments)
        import p1v2_screens as sc
        sc.break_segments(pd.concat(seg)).to_csv(d / "breaks.csv", index=False)
    tmp = d / "sites.tmp"
    S.to_csv(tmp, index=False)
    tmp.replace(d / "sites.csv")
    (d / "signature.txt").write_text(_signature(src))
    return S


def cached_sites(src: str) -> pd.DataFrame:
    d = CACHE / src
    sig = d / "signature.txt"
    if not (d / "sites.csv").exists() or not sig.exists() or sig.read_text() != _signature(src):
        raise SystemExit(f"{src}: cache missing or older than its raw files; run `p1v2_loaders.py cache {src}`")
    s = pd.read_csv(d / "sites.csv", dtype={"src_id": str}, keep_default_na=False, na_values=[""])
    return s[s.hours > 0].reset_index(drop=True)


def cached_breaks(src: str) -> pd.DataFrame:
    """site_id, t (UTC) of the documented changes; empty for a feed that gives none."""
    p = CACHE / src / "breaks.csv"
    if not p.exists():
        return pd.DataFrame(columns=["site_id", "t"])
    return pd.read_csv(p).assign(t=lambda x: pd.to_datetime(x.t, utc=True, format="ISO8601"))


def cached_hourly(src: str, file: int) -> pd.DataFrame:
    x = pd.read_parquet(CACHE / src / f"{int(file)}.parquet")
    return pd.DataFrame({"t_utc": pd.to_datetime(x.t, unit="s", utc=True), "value": x.value.astype(float), "flag": x.flag})


def census(src: str) -> pd.DataFrame:
    """Counts only: hours on record per site in the window (no PM2.5 value is summarised)."""
    n, S = {}, []
    for s, h in READERS[src]():
        S.append(s)
        for k, v in h.site_id.value_counts().items():
            n[k] = n.get(k, 0) + int(v)
    S = pd.concat(S, ignore_index=True).drop_duplicates("site_id")
    return S.assign(hours=S.site_id.map(n).fillna(0).astype(int))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["census", "cache"])
    ap.add_argument("src", choices=SOURCES)
    ap.add_argument("--out")
    a = ap.parse_args()
    if a.cmd == "cache":
        c = build_cache(a.src)
        print(f"{a.src}: cached {int((c.hours > 0).sum()):,} sites with data; "
              f"class {c.siting_class.value_counts(dropna=False).to_dict()}")
        return 0
    c = census(a.src)
    if a.out:
        c.to_csv(a.out, index=False)
    half = 0.5 * 24 * ((pd.Timestamp("2026-05-11") - W0).days + 1)
    print(f"{a.src}: {len(c):,} sites, {int((c.hours > 0).sum()):,} with data, "
          f"{int((c.hours >= half).sum()):,} with >= half of the eligibility window")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
