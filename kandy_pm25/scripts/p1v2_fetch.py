"""p1v2_fetch.py -- resumable night-window downloads for Paper 1 v2 (docs/p1v2_DECISION_2026-12-17.md, amendment 1).

Window 2023-07-01 -> 2026-06-30. Every unit (one file, one station-month, one archive unit) is written atomically
(temp file + os.replace): an existing output means the unit is done, so a rerun resumes. `night_guard.check()` runs
before each unit; under night_window.sh the run stops with exit 75 when the window closes.

  python scripts/p1v2_fetch.py [--dry-run] SOURCE         SOURCE in:
    cnemc_gap  China: days our CNEMC archive lacks, from quotsoft.net (same platform), + 3 overlap days   ~80 MB
    monitorar  Brazil MonitorAr annual zips (CKAN package, CC BY)              ~22 MB/yr zipped
    nsw        NSW get_Observations API, PM2.5 hourly, per site x quarter     ~50 MB
               (EndDate exclusive; Hour 1 = "12 am - 1 am", i.e. hour-ENDING local standard time)
    simat      Mexico City SIMAT/RAMA annual hourly files + station catalogue  ~9 MB/yr gz
    taiwan     MOENV aqx_p_547 (PM2.5 only); needs MOENV_API_KEY, else skipped
    rmcab      Bogota RMCAB station report export, <= 1 request / 2 s          < 50 MB
    aqs        EPA AQS pre-generated hourly_88101_{2023..2026}.zip             ~228 MB
    eea        EEA Download Service E1a (verified) + E2a (up-to-date) PM2.5    ~2.4 GB all countries (summary API)
    openaq     OpenAQ archive units for the census pool (plan_p1v2.csv)        ~1-3 GB
    ucdb       GHS-UCDB R2024A V1-2 urban-centre GPKG zip (the frozen plan's city unit)   277 MB
    cpcb       CPCB gap plan (raw/cpcb/gap_plan.csv) + official-host reachability probe; no data pull (no
               verified unauthenticated route, 2026-12-18)
    ghsl       GEE export of GHS-SMOD class-30 polygons for the candidate centres, then the Drive download
    all        the above in this order (small no-account sources first)

Exit: 0 = everything done or deliberately skipped; 75 = window closed with work left; 3 = transient failures left
(night_window.sh resumes the next night). --dry-run resolves every URL (HEAD / metadata only) and prints the plan;
it writes nothing.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path

import pandas as pd
import requests

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "scripts"))
import night_guard                                                     # noqa: E402

P1 = REPO / "data" / "processed" / "p1v2"
RAW = P1 / "raw"
UA = "kandy-pm25-research/1.0 (+https://github.com/daminda1108/kandy_pm25_model)"
W0, W1 = pd.Timestamp("2023-07-01"), pd.Timestamp("2026-06-30")
YEARS = list(range(W0.year, W1.year + 1))
MARGIN_S = 900
TIMEOUT = 120

DONE, SKIPPED, PENDING = "done", "skipped", "pending"
S = requests.Session()
S.headers.update({"User-Agent": UA})


_SECRET_RX = re.compile(r"(?i)([?&](?:api[_-]?key|token|key|password)=)[^&\s'\"]+")


def redact(msg: str) -> str:
    """Strip credentials from anything logged (requests' exception text carries the full URL, query included)."""
    return _SECRET_RX.sub(r"\1REDACTED", str(msg))


def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {redact(msg)}", flush=True)


PROV = P1 / "raw" / "provenance.jsonl"


def provenance(dest: Path, url: str, nbytes: int) -> None:
    """One line per finished unit (url without query, bytes, sha256, UTC time): the data-freeze manifest is built from
    it, and the download date shows which partial-year files (e.g. 2026 annual files) need a later refresh."""
    try:
        h = hashlib.sha256(dest.read_bytes()).hexdigest()
        rec = dict(path=str(dest.relative_to(P1)).replace("\\", "/"), url=redact(url.split("?")[0]), bytes=nbytes,
                   sha256=h, utc=pd.Timestamp.now("UTC").isoformat())
        PROV.parent.mkdir(parents=True, exist_ok=True)
        with open(PROV, "a", encoding="utf-8") as f:                    # append-only, one line per unit
            f.write(json.dumps(rec) + "\n")
    except Exception as e:                                               # noqa: BLE001
        log(f"    provenance not recorded for {dest.name}: {type(e).__name__}")


def guard() -> None:
    night_guard.check(MARGIN_S)


def _replace(tmp: Path, dest: Path) -> None:
    os.replace(tmp, dest)


def write_bytes(dest: Path, data: bytes, url: str | None = None) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".part")
    tmp.write_bytes(data)
    _replace(tmp, dest)
    if url:
        provenance(dest, url, len(data))


def download(url: str, dest: Path, tries: int = 4, **kw) -> int:
    """Stream url -> dest atomically. Returns bytes. Raises after `tries` failures."""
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
            _replace(tmp, dest)
            provenance(dest, url, n)
            return n
        except Exception as e:                                           # noqa: BLE001
            code = getattr(getattr(e, "response", None), "status_code", None)
            if k == tries - 1 or code in (401, 403, 404, 410):           # permanent: do not retry
                raise
            log(f"    retry {k + 1}: {type(e).__name__}: {str(e)[:100]}")
            time.sleep(min(60, 5 * 2 ** k))
    return 0


def head(url: str, **kw) -> tuple[int, int | None]:
    try:
        r = S.head(url, timeout=60, allow_redirects=True, **kw)
        n = r.headers.get("Content-Length")
        return r.status_code, int(n) if n and n.isdigit() else None
    except Exception as e:                                               # noqa: BLE001
        log(f"    HEAD failed {url}: {type(e).__name__}")
        return 0, None


def mb(n) -> str:
    return "?" if n is None else f"{n / 1e6:.1f} MB"


# ── monitorar ─────────────────────────────────────────────────────────────────────────────────
MONITORAR_PKG = "5be05b46-3bda-4f6e-9bf2-810e716fff33"


QUOTSOFT = "https://quotsoft.net/air/data/china_sites_{:%Y%m%d}.csv"


def cnemc_gap_days() -> dict[str, list[pd.Timestamp]]:
    """Days absent from the HeQinWill CNEMC archive inside the window (checked 2026-12-25). 2026-05-22 is there only to
    15:00; 2026-07-01 is needed for its 00:00 stamp, the last hour of 30 June. `overlap` = days we hold in full, for
    comparing the two archives before anything is merged. `thin` (found 2026-12-27) = days on which under 90 % of the usual
    number of stations are complete in our archive, each with the day after it for the 00:00 stamp."""
    r = lambda a, b: list(pd.date_range(a, b))                                        # noqa: E731
    thin = [t for a, b in (("2023-08-28", "2023-08-29"), ("2023-11-14", "2023-11-15"), ("2024-03-27", "2024-03-28"),
                           ("2025-06-10", "2025-06-11"), ("2025-06-15", "2025-06-16"), ("2025-11-06", "2025-11-08"),
                           ("2026-05-08", "2026-05-09"), ("2026-05-12", "2026-05-13"), ("2026-05-15", "2026-05-19"))
            for t in r(a, b)]
    return dict(gap=r("2023-11-10", "2023-11-13") + r("2026-05-22", "2026-07-01"), thin=thin,
                overlap=r("2023-11-09", "2023-11-09") + r("2026-05-20", "2026-05-21"))


def cnemc_gap(dry: bool) -> str:
    out = RAW / "cnemc_quotsoft"
    d = cnemc_gap_days()
    days = d["overlap"] + d["gap"] + d["thin"]
    todo = [t for t in days if not (out / f"china_sites_{t:%Y%m%d}.csv").exists()]
    log(f"  cnemc_gap: {len(todo)} of {len(days)} day files to fetch")
    status = DONE
    for t in todo:
        url, dest = QUOTSOFT.format(t), out / f"china_sites_{t:%Y%m%d}.csv"
        code, n = head(url)
        if dry:
            if code != 200:
                log(f"  cnemc_gap {t:%Y-%m-%d}: HTTP {code}")
                status = PENDING
            continue
        guard()
        try:
            got = download(url, dest)
            with open(dest, encoding="utf-8-sig", errors="replace") as f:
                h = f.readline()
            if not h.startswith("date,hour,type,") or (n and got != n):               # error page or cut file
                dest.unlink()
                raise ValueError("not a complete station file")
        except Exception as e:                                                        # noqa: BLE001
            log(f"  cnemc_gap {t:%Y-%m-%d}: FAILED {type(e).__name__}: {str(e)[:80]}")
            status = PENDING
        time.sleep(1)
    return status


def monitorar(dry: bool) -> str:
    out = RAW / "monitorar"
    r = S.get(f"https://dados.mma.gov.br/api/3/action/package_show?id={MONITORAR_PKG}", timeout=60)
    r.raise_for_status()
    res = r.json()["result"]["resources"]
    urls = {}
    for x in res:
        m = re.search(r"(\d{4})\s*$", x.get("name", ""))
        if m and int(m.group(1)) in YEARS:
            urls[int(m.group(1))] = x["url"]
    dic = [x["url"] for x in res if str(x.get("format", "")).upper() == "PDF"]
    status = DONE
    for y in YEARS:
        if y not in urls:
            log(f"  monitorar {y}: not published in the CKAN package (skip; rerun later)")
            continue
        dest = out / f"dados_monitorar_{y}.zip"
        if dest.exists():
            log(f"  monitorar {y}: cached")
            continue
        if dry:
            code, n = head(urls[y])
            log(f"  monitorar {y}: HEAD {code} {mb(n)} {urls[y]}")
            continue
        guard()
        try:
            log(f"  monitorar {y}: {mb(download(urls[y], dest))}")
        except Exception as e:                                           # noqa: BLE001
            log(f"  monitorar {y}: FAILED {type(e).__name__}: {str(e)[:120]}")
            status = PENDING
    if dic and not (out / "dicionario_monitorar.pdf").exists() and not dry:
        guard()
        try:
            download(dic[0], out / "dicionario_monitorar.pdf")
        except Exception:                                                # noqa: BLE001
            status = PENDING
    return status


# ── NSW ───────────────────────────────────────────────────────────────────────────────────────
NSW = "https://data.airquality.nsw.gov.au/api/Data"


def _quarters():
    q = pd.period_range(W0, W1, freq="Q")
    return [(max(p.start_time, W0), min(p.end_time.normalize(), W1)) for p in q]


def nsw(dry: bool) -> str:
    out = RAW / "nsw"
    sites = S.get(f"{NSW}/get_SiteDetails", timeout=60).json()
    if not dry:
        write_bytes(out / "sites.json", json.dumps(sites).encode())
    qs = _quarters()
    todo = [(s["Site_Id"], a, b) for s in sites for a, b in qs
            if not (out / f"site{s['Site_Id']}_{a:%Y%m%d}.json.gz").exists()]
    log(f"  nsw: {len(sites)} sites x {len(qs)} quarters, {len(todo)} requests to make")
    if dry:
        body = dict(Parameters=["PM2.5"], Sites=[sites[0]["Site_Id"]], StartDate=f"{W1:%Y-%m-%d}",
                    EndDate=f"{W1 + pd.Timedelta(days=1):%Y-%m-%d}", Categories=["Averages"], SubCategories=["Hourly"],
                    Frequency=["Hourly average"])
        r = S.post(f"{NSW}/get_Observations", json=body, timeout=60)
        v = r.json() if r.ok else {}
        n = len(v) if isinstance(v, list) else len(v.get("Values", [])) if isinstance(v, dict) else 0
        log(f"  nsw: probe 1 site-day -> HTTP {r.status_code}, {n} rows (expect ~24)")
        return DONE
    status = DONE
    for sid, a, b in todo:
        guard()
        body = dict(Parameters=["PM2.5"], Sites=[sid], StartDate=f"{a:%Y-%m-%d}",
                    EndDate=f"{b + pd.Timedelta(days=1):%Y-%m-%d}",                 # EndDate is exclusive (checked)
                    Categories=["Averages"], SubCategories=["Hourly"], Frequency=["Hourly average"])
        try:
            r = S.post(f"{NSW}/get_Observations", json=body, timeout=TIMEOUT)
            r.raise_for_status()
            write_bytes(out / f"site{sid}_{a:%Y%m%d}.json.gz", gzip.compress(r.content),
                        f"{NSW}/get_Observations#site{sid}_{a:%Y%m%d}")
        except Exception as e:                                           # noqa: BLE001
            log(f"  nsw site {sid} {a:%Y-%m}: FAILED {type(e).__name__}")
            status = PENDING
        time.sleep(0.5)
    return status


# ── SIMAT ─────────────────────────────────────────────────────────────────────────────────────
SIMAT = "http://datosabiertos.aire.cdmx.gob.mx:8080/opendata"


def simat(dry: bool) -> str:
    out = RAW / "simat"
    status = DONE
    units = [("cat_estacion.csv", f"{SIMAT}/catalogos/cat_estacion.csv")]
    for y in YEARS:
        units.append((f"contaminantes_{y}.csv.gz", f"{SIMAT}/anuales_horarios_gz/contaminantes_{y}.csv.gz"))
    for name, url in units:
        dest = out / name
        if dest.exists():
            log(f"  simat {name}: cached")
            continue
        code, n = head(url)
        if code == 404:
            log(f"  simat {name}: not published yet (HTTP 404; skip, rerun later)")
            continue
        if dry or code != 200:
            log(f"  simat {name}: HEAD {code} {mb(n)} {url}")
            if code != 200 and not dry:
                status = PENDING
            continue
        guard()
        try:
            log(f"  simat {name}: {mb(download(url, dest))}")
        except Exception as e:                                           # noqa: BLE001
            log(f"  simat {name}: FAILED {type(e).__name__}")
            status = PENDING
    return status


# ── Taiwan MOENV ──────────────────────────────────────────────────────────────────────────────
MOENV = "https://data.moenv.gov.tw/api/v2/aqx_p_547"


def _moenv_key() -> str | None:
    k = os.environ.get("MOENV_API_KEY")
    if k:
        return k.strip()
    f = REPO.parent / "API.txt"
    if f.exists():
        for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
            m = re.match(r"\s*MOENV_API_KEY\s*[=:]\s*(\S+)", line)
            if m:
                return m.group(1)
    return None


def taiwan(dry: bool) -> str:
    key = _moenv_key()
    if not key:
        log("  taiwan: SKIPPED - aqx_p_547 needs an API key (server: 'api_key 不存在'). Register at "
            "data.moenv.gov.tw and put MOENV_API_KEY=<key> in API.txt or the environment.")
        return SKIPPED
    out = RAW / "taiwan"
    if (out / "COMPLETE").exists():
        log("  taiwan: complete (cached)")
        return DONE
    limit, page, status = 1000, 0, DONE
    while True:
        dest = out / f"page_{page:05d}.json.gz"
        if dest.exists():
            page += 1
            continue
        params = dict(api_key=key, limit=limit, offset=page * limit, format="json",
                      filters="itemengname,EQ,PM2.5")
        if dry:
            r = S.get(MOENV, params=dict(params, limit=2), timeout=60)
            log(f"  taiwan: probe HTTP {r.status_code}, {r.text[:120]!r}")
            return DONE
        guard()
        try:
            r = S.get(MOENV, params=params, timeout=TIMEOUT)
            r.raise_for_status()
            js = r.json()
            recs = js.get("records", js if isinstance(js, list) else [])
            write_bytes(dest, gzip.compress(r.content))
        except Exception as e:                                           # noqa: BLE001
            log(f"  taiwan page {page}: FAILED {type(e).__name__}")
            return PENDING
        if len(recs) < limit:
            write_bytes(out / "COMPLETE", b"")
            break
        page += 1
        time.sleep(1.0)
    return status


# ── Bogota RMCAB ──────────────────────────────────────────────────────────────────────────────
RMCAB = "http://rmcab.ambientebogota.gov.co"
RMCAB_GAP_S = 2.0


def _ticks(ts: pd.Timestamp) -> int:
    """.NET ticks of a wall-clock time (the page builds them from the browser's LOCAL time; we pass Bogota time)."""
    return int((ts - pd.Timestamp("1970-01-01")).total_seconds()) * 10_000_000 + 621355968000000000


def rmcab(dry: bool) -> str:
    out = RAW / "rmcab"
    rb = S.get(f"{RMCAB}/robots.txt", timeout=60)
    if rb.status_code == 200 and re.search(r"(?im)^\s*disallow:\s*/\s*$", rb.text):
        log("  rmcab: SKIPPED - robots.txt disallows /")
        return SKIPPED
    log(f"  rmcab: robots.txt HTTP {rb.status_code} (no disallow rule)")
    page = S.get(f"{RMCAB}/Report/stationreport", timeout=60).text
    cands = re.findall(r"all_stations\s*=\s*(\[.*?\]);\s*\n", page, re.S)   # the page declares [] first
    m = max(cands, key=len) if cands else None
    if not m or len(m) < 10:
        log("  rmcab: SKIPPED - station list not found in the report page (layout changed; check by hand)")
        return SKIPPED
    st = json.loads(m)
    pm = [(s["stationId"], s["name"], c["channelId"], s["location"]) for s in st for c in s["monitors"]
          if c.get("name") == "PM2.5"]
    if not dry:
        write_bytes(out / "stations.json", json.dumps(st).encode())
    months = pd.period_range(W0, W1, freq="M")
    todo = [(sid, nm, ch, p) for sid, nm, ch, _ in pm for p in months
            if not (out / f"st{sid}_{p.strftime('%Y%m')}.json.gz").exists()]
    log(f"  rmcab: {len(pm)} PM2.5 stations x {len(months)} months, {len(todo)} requests "
        f"(>= {RMCAB_GAP_S:g} s apart, ~{len(todo) * (RMCAB_GAP_S + 1) / 60:.0f} min)")
    status = DONE
    for i, (sid, nm, ch, p) in enumerate(todo):
        a, b = p.start_time, p.end_time.floor("h")
        q = {"ListStationId": json.dumps([sid]), "ListMonitorIds": json.dumps([f"S_{sid}_{ch}"]),
             "FDate": _ticks(a), "TDate": _ticks(b), "TB": json.dumps([60]), "ToTB": 60, "ReportType": "Average",
             "first": "true", "ListStationsNames": json.dumps([nm]), "take": 0, "skip": 0, "page": 1, "pageSize": 0}
        if dry:
            r = S.get(f"{RMCAB}/Report/GetMultiStationsReportNewAsync", params=q, timeout=60)
            log(f"  rmcab: probe st{sid} {p}: HTTP {r.status_code}, {len(r.content)} bytes, "
                f"{r.headers.get('Content-Type', '')[:40]}")
            return DONE
        guard()
        t0 = time.time()
        try:
            r = S.get(f"{RMCAB}/Report/GetMultiStationsReportNewAsync", params=q, timeout=TIMEOUT)
            r.raise_for_status()
            write_bytes(out / f"st{sid}_{p.strftime('%Y%m')}.json.gz", gzip.compress(r.content),
                        f"{RMCAB}/Report/GetMultiStationsReportNewAsync#st{sid}_{p.strftime('%Y%m')}")
        except Exception as e:                                           # noqa: BLE001
            log(f"  rmcab st{sid} {p}: FAILED {type(e).__name__}")
            status = PENDING
        time.sleep(max(0.0, RMCAB_GAP_S - (time.time() - t0)))
    return status


# ── EPA AQS ───────────────────────────────────────────────────────────────────────────────────
AQS = "https://aqs.epa.gov/aqsweb/airdata"


def aqs(dry: bool) -> str:
    out = RAW / "aqs"
    status, tot = DONE, 0
    for y in YEARS:
        name = f"hourly_88101_{y}.zip"
        dest, url = out / name, f"{AQS}/{name}"
        if dest.exists():
            log(f"  aqs {name}: cached")
            continue
        if dry:
            code, n = head(url)
            tot += n or 0
            log(f"  aqs {name}: HEAD {code} {mb(n)}")
            continue
        guard()
        try:
            log(f"  aqs {name}: {mb(download(url, dest))}")
        except Exception as e:                                           # noqa: BLE001
            if getattr(getattr(e, "response", None), "status_code", None) == 404:
                log(f"  aqs {name}: not published (HTTP 404; skip, rerun later)")
                continue
            log(f"  aqs {name}: FAILED {type(e).__name__}")
            status = PENDING
    if dry:
        log(f"  aqs: total {mb(tot)}")
    return status


# ── EEA ───────────────────────────────────────────────────────────────────────────────────────
EEA = "https://eeadmz1-downloads-api-appservice.azurewebsites.net"
EEA_DATASETS = {2: "e1a", 1: "e2a"}            # 2 = E1a verified, 1 = E2a up-to-date (checked 2026-12-17)
EEA_META = "https://discomap.eea.europa.eu/map/fme/metadata/PanEuropean_metadata.csv"


def _eea_body(countries, ds):
    return dict(countries=countries, cities=[], pollutants=["PM2.5"], dataset=ds, source="API",
                dateTimeStart=f"{W0:%Y-%m-%d}T00:00:00Z", dateTimeEnd=f"{W1 + pd.Timedelta(days=1):%Y-%m-%d}T00:00:00Z",
                aggregationType="hour")


def _eea_meta_held(out: Path) -> bool:
    """The two files p1v2_loaders.read_eea reads: the sampling-point table (tab-separated; its coordinates are blank for
    PM2.5) and the station layer that gives the coordinates. An error page or an empty file does not count."""
    try:
        with open(out / "eea_metadata.csv", encoding="utf-8-sig") as f:
            head_, row = f.readline().rstrip("\n").split("\t"), f.readline()
        ok = {"SamplingPoint", "AirQualityStationEoICode", "AirPollutant", "AirQualityStationType"} <= set(head_) and row
        return bool(ok) and (out / "eea_stations_arcgis.json").stat().st_size > 1e6
    except OSError:
        return False


def eea(dry: bool) -> str:
    out = RAW / "eea"
    countries = [c["countryCode"] for c in S.get(f"{EEA}/Country", timeout=60).json()]
    status = DONE
    for ds, tag in EEA_DATASETS.items():
        sm = S.post(f"{EEA}/DownloadSummary", json=_eea_body([], ds), timeout=120).json()
        log(f"  eea {tag}: DownloadSummary all {len(countries)} countries: {sm.get('numberFiles')} files, "
            f"size {sm.get('size')} (MB per the service)")
        for c in countries:
            lst = out / tag / f"urls_{c}.csv"
            if not lst.exists():
                r = S.post(f"{EEA}/ParquetFile/urls", json=_eea_body([c], ds), timeout=120)
                if not r.ok:
                    log(f"  eea {tag} {c}: url list HTTP {r.status_code}")
                    status = PENDING
                    continue
                urls = [u.strip().lstrip("﻿") for u in r.text.splitlines()[1:] if u.strip().startswith("http")]
                if dry:
                    if c == countries[0]:
                        code, n = head(urls[0]) if urls else (0, None)
                        log(f"  eea {tag} {c}: {len(urls)} files; HEAD first {code} {mb(n)}")
                    continue
                write_bytes(lst, ("url\n" + "\n".join(urls) + "\n").encode())
            if dry:
                continue
            urls = pd.read_csv(lst).url.tolist()
            for u in urls:
                dest = out / tag / c / u.rsplit("/", 1)[-1]
                if dest.exists():
                    continue
                guard()
                try:
                    download(u, dest)
                except Exception as e:                                   # noqa: BLE001
                    log(f"  eea {tag} {c} {dest.name}: FAILED {type(e).__name__}")
                    status = PENDING
            log(f"  eea {tag} {c}: {len(urls)} files present")
        if dry:
            log(f"  eea {tag}: url lists resolve for {len(countries)} countries (only the first HEAD-checked)")
    meta = out / "PanEuropean_metadata.csv"
    if _eea_meta_held(out):
        log("  eea metadata: held from the other EEA addresses (p1v2_fetch2.py eea_meta); the refused list is not needed")
    elif not meta.exists():
        code, n = head(EEA_META)
        if code != 200:
            log(f"  eea metadata: HTTP {code} at {EEA_META} (EEA services disrupted on 2026-12-17); retry next night")
            if not dry:
                status = PENDING
        elif not dry:
            guard()
            try:
                download(EEA_META, meta)
            except Exception:                                            # noqa: BLE001
                status = PENDING
    return status


# ── OpenAQ ────────────────────────────────────────────────────────────────────────────────────
def openaq_plan() -> pd.DataFrame:
    pool = P1 / "census_pool.csv"
    if not pool.exists():
        import p1v2_panel
        p1v2_panel.candidates()
    P = pd.read_csv(pool)
    P = P[P.src == "openaq"].copy()
    P["loc"] = P.site_id.str.split(":").str[1].astype(int)
    C = pd.read_csv(p1v2_panel_census(), low_memory=False).drop_duplicates("loc_id").set_index("loc_id")
    rows = []
    for r in P.itertuples():
        a = pd.to_datetime(C.dt_first.get(r.loc), errors="coerce", utc=True)
        b = pd.to_datetime(C.dt_last.get(r.loc), errors="coerce", utc=True)
        y0 = max(W0.year, a.year) if pd.notna(a) else W0.year
        y1 = min(W1.year, b.year) if pd.notna(b) else W1.year
        for y in range(y0, y1 + 1):
            rows.append(dict(test="P1V2", panel="p1v2", city=r.cand, loc=int(r.loc), rank=-1, year=int(y)))
    return pd.DataFrame(rows)


def p1v2_panel_census() -> Path:
    return REPO / "data" / "processed" / "cnemc_panel" / "openaq_census" / "locations_flat.csv"


def openaq(dry: bool, workers: int = 48) -> str:
    import openaq_archive as oa
    from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
    plan = openaq_plan()
    U = plan.drop_duplicates(["loc", "year"])
    todo = [(int(r.loc), int(r.year)) for r in U.itertuples() if not oa.unit_path(r.loc, r.year).exists()]
    log(f"  openaq: plan {plan.city.nunique()} candidate cities, {U['loc'].nunique():,} locations, {len(U):,} "
        f"location-years; {len(U) - len(todo):,} cached, {len(todo):,} to fetch "
        f"(~{len(todo) * 1.0 / 1e3:.1f}-{len(todo) * 2.5 / 1e3:.1f} GB at 1-2.5 MB/unit)")
    if dry:
        s3 = oa.client(4)
        if todo:
            yrs = oa.list_years(s3, todo[0][0])
            log(f"  openaq: S3 list probe loc {todo[0][0]} -> years {yrs}")
        return DONE
    oa.ARCH.mkdir(parents=True, exist_ok=True)
    tmp = oa.ARCH / "plan_p1v2.csv.tmp"
    plan.to_csv(tmp, index=False)
    os.replace(tmp, oa.ARCH / "plan_p1v2.csv")
    s3 = oa.client(workers)
    errors, n, outer_n = 0, 0, max(4, workers // 8)
    with ThreadPoolExecutor(workers) as pool, ThreadPoolExecutor(outer_n) as outer:
        it, live = iter(todo), {}
        while True:
            while len(live) < outer_n:
                nxt = next(it, None)
                if nxt is None:
                    break
                guard()
                live[outer.submit(oa.fetch_unit, s3, pool, *nxt)] = nxt
            if not live:
                break
            done, _ = wait(live, return_when=FIRST_COMPLETED)
            for fu in done:
                live.pop(fu)
                n += 1
                try:
                    fu.result()
                except Exception:                                        # noqa: BLE001
                    errors += 1
                if n % 100 == 0:
                    log(f"  openaq: {n:,}/{len(todo):,} units, {errors} errors")
    left = sum(not oa.unit_path(l, y).exists() for l, y in todo)
    log(f"  openaq: {n:,} units this run, {errors} errors, {left:,} still missing")
    return DONE if left == 0 else PENDING


# ── India CPCB CCR (gap pull) ─────────────────────────────────────────────────────────────────
# Gap analysis 2026-12-18: the OpenAQ S3 archive holds NO CPCB rows before 2025-02-19 for any of the 640 Indian
# CPCB/caaqm locations fetched (2023 and 2024 units all empty); 158 coordinate groups (<= 100 m) of the pool lose
# 94,880 site-days before 2025-03 and 15,979 after. The official CCR host (airquality.cpcb.gov.in, 115.112.199.4)
# timed out on 443 and 80 from Sri Lanka and from a US fetcher (2026-12-18 daytime). app.cpcbccr.com is a Vercel
# front page of unclear provenance (ad-supported) and is NOT used. data.gov.in needs an API key (an account) and
# serves current values only. No request format was verified, so this step only (1) writes the gap plan and
# (2) records whether the official host answers in the night window. It never pulls data until a route is checked
# by hand and the hour convention verified (O3/PM phase vs the OpenAQ copy, then HOUR_ENDING in p1v2_panel).
CPCB_HOST = "https://airquality.cpcb.gov.in"
CPCB_MERGE_KM = 0.1


def cpcb_gap_plan() -> pd.DataFrame:
    """Per coordinate group (<= 100 m, churned OpenAQ IDs pooled) x month: local days with no complete OpenAQ day
    in the eligibility window (stored units only; nothing is downloaded)."""
    import numpy as np
    import p1v2_panel as pp
    P = pd.read_csv(P1 / "census_pool.csv")
    P = P[(P.iso == "IN") & (P.network == "CPCB|IN")].reset_index(drop=True)
    P["loc"] = P.site_id.str[4:].astype(int)
    P["grp"] = -1
    g = 0
    for _, q in P.groupby("cand"):
        lab = pp.complete_link(q.lat.to_numpy(), q.lon.to_numpy(), CPCB_MERGE_KM)
        for k in np.unique(lab):
            P.loc[q.index[lab == k], "grp"] = g
            g += 1
    days = pd.date_range(pp.ELIG_W0, pp.ELIG_W1, freq="D")
    have = []
    for r in P.itertuples():
        raw = pp.openaq_load(str(r.loc), YEARS)
        if raw.empty:
            continue
        dd, _ = pp.hourly_to_daily(raw.assign(site_id=r.site_id), "Asia/Kolkata", False,
                                   hour_ending=pp.HOUR_ENDING["openaq"])
        have.append(pd.DataFrame(dict(grp=r.grp, date=dd.loc[dd.complete, "date"])))
    H = pd.concat(have).drop_duplicates() if have else pd.DataFrame(columns=["grp", "date"])
    rows = []
    for grp, q in P.groupby("grp"):
        got = set(H.loc[H.grp == grp, "date"])
        miss = pd.Series([d not in got for d in days], index=days)
        for p, m in miss.groupby(days.to_period("M")):
            if m.any():
                rows.append(dict(grp=grp, cand=q.cand.iat[0], lat=q.lat.mean(), lon=q.lon.mean(),
                                 oaq_ids=",".join(map(str, q["loc"])), month=str(p), missing_days=int(m.sum()),
                                 days=int(len(m))))
    return pd.DataFrame(rows)


def cpcb(dry: bool) -> str:
    out = RAW / "cpcb"
    try:
        plan = cpcb_gap_plan()
    except Exception as e:                                               # noqa: BLE001 (analysis only; no data lost)
        log(f"  cpcb: gap plan failed ({type(e).__name__}: {str(e)[:120]})")
        plan = pd.DataFrame(columns=["grp", "missing_days"])
    n_sm, n_d = len(plan), int(plan.missing_days.sum()) if len(plan) else 0
    log(f"  cpcb: gap plan {plan.grp.nunique() if len(plan) else 0} coordinate groups, {n_sm:,} station-months, "
        f"{n_d:,} site-days missing (~{n_d * 96 * 25 / 1e9:.2f} GB at 15-min, ~{n_d * 24 * 40 / 1e6:.0f} MB hourly)")
    if not dry:
        out.mkdir(parents=True, exist_ok=True)
        tmp = out / "gap_plan.csv.tmp"
        plan.to_csv(tmp, index=False)
        _replace(tmp, out / "gap_plan.csv")
        guard()
    rec = dict(utc=pd.Timestamp.now("UTC").isoformat(), host=CPCB_HOST)
    try:
        r = S.get(f"{CPCB_HOST}/robots.txt", timeout=30)
        rec.update(status=r.status_code, robots=r.text[:500] if r.status_code == 200 else None)
    except Exception as e:                                               # noqa: BLE001
        rec.update(status=None, error=type(e).__name__)
    log(f"  cpcb: official host probe -> {rec.get('status') or rec.get('error')}")
    if not dry:
        with open(out / "reachability.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")
    log("  cpcb: SKIPPED - no verified, unauthenticated CCR route (request format and hour convention unchecked); "
        "gap plan + reachability recorded only")
    return SKIPPED


# ── GHS-UCDB R2024A (the frozen plan's city unit, §16 / 10_INTEGRATED_PLAN D19) ─────────────────────────
UCDB_URL = ("https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_UCDB_GLOBE_R2024A/GHS_UCDB_GLOBE_R2024A/"
            "V1-2/GHS_UCDB_GLOBE_R2024A_V1_2.zip")                       # HEAD 200, 276,662,440 B (2026-12-17)
UCDB_BYTES = 276_662_440


def ucdb(dry: bool) -> str:
    dest = RAW / "ucdb" / UCDB_URL.rsplit("/", 1)[-1]
    if dest.exists():
        log(f"  ucdb: cached ({mb(dest.stat().st_size)})")
        return DONE
    code, n = head(UCDB_URL)
    log(f"  ucdb: HEAD {code} {mb(n)} {UCDB_URL}")
    if dry:
        return DONE
    if code != 200:
        return PENDING
    guard()
    try:
        got = download(UCDB_URL, dest)
    except Exception as e:                                               # noqa: BLE001
        log(f"  ucdb: FAILED {type(e).__name__}")
        return PENDING
    if n and got != n:                                                   # truncated transfer: redo next night
        log(f"  ucdb: size {got} != Content-Length {n}; removed")
        dest.unlink(missing_ok=True)
        return PENDING
    log(f"  ucdb: {mb(got)}")
    return DONE


# ── GHSL (GEE export + Drive download) ────────────────────────────────────────────────────────
SMOD = "JRC/GHSL/P2023A/GHS_SMOD_V2-0"
GHSL_FOLDER = "P1V2_GHSL"
GHSL_PREFIX = "ghsl_ucdb_p1v2"
GHSL_REGION_M = 75_000


def ghsl(dry: bool) -> str:
    dest = P1 / "ghsl_ucdb.geojson"
    if dest.exists():
        log("  ghsl: cached")
        return DONE
    cand = P1 / "candidate_centres.csv"
    if not cand.exists():
        import p1v2_panel
        p1v2_panel.candidates()
    C = pd.read_csv(cand)
    import ee
    ee.Initialize(project="kandypinn")
    state_f = P1 / "ghsl_task.json"
    st = json.loads(state_f.read_text()) if state_f.exists() else {}
    if dry:
        n = ee.ImageCollection(SMOD).filterDate("2020-01-01", "2021-01-01").size().getInfo()
        log(f"  ghsl: {len(C)} candidate centres; {SMOD} epoch-2020 images: {n}; task state {st or 'none'}")
        return DONE
    if not st.get("task_id"):
        img = ee.ImageCollection(SMOD).filterDate("2020-01-01", "2021-01-01").first().select("smod_code")
        mask = img.eq(30).selfMask()
        feats = [ee.Feature(ee.Geometry.Point([float(r.lon), float(r.lat)]), {"cand_id": r.cand_id})
                 for r in C.itertuples()]

        def one(f):
            pt = f.geometry()
            # vectorise over 75 km so an urban centre up to ~90 km across is NOT clipped to the region (a 30 km
            # region capped every polygon at a 60 km diameter, i.e. exactly the R7 cap); the nearest patch must
            # still lie <= 30 km from the candidate (rules §9). `edge_km` lets the panel flag a clipped polygon.
            vec = mask.reduceToVectors(geometry=pt.buffer(GHSL_REGION_M), scale=1000, geometryType="polygon",
                                       eightConnected=True, maxPixels=1e9, bestEffort=True)
            vec = vec.map(lambda p: p.set("d_km", p.geometry().distance(pt, 10).divide(1000)))
            vec = vec.filter(ee.Filter.lte("d_km", 30))
            best = ee.Feature(vec.sort("d_km").first())
            return ee.Algorithms.If(vec.size().gt(0),
                                    best.set({"cand_id": f.get("cand_id"),
                                              "area_km2": best.geometry().area(10).divide(1e6)}),
                                    ee.Feature(None, {"cand_id": f.get("cand_id"), "d_km": -1}))
        fc = ee.FeatureCollection(feats).map(one)
        task = ee.batch.Export.table.toDrive(collection=fc, description=GHSL_PREFIX, folder=GHSL_FOLDER,
                                             fileNamePrefix=GHSL_PREFIX, fileFormat="GeoJSON")
        guard()
        task.start()
        st = {"task_id": task.id, "submitted": time.strftime("%Y-%m-%d %H:%M:%S")}
        write_bytes(state_f, json.dumps(st).encode())
        log(f"  ghsl: export task {task.id} submitted ({len(C)} centres)")
    for _ in range(60):                                                  # poll up to ~30 min
        s = ee.data.getTaskStatus(st["task_id"])[0]
        if s["state"] == "COMPLETED":
            break
        if s["state"] in ("FAILED", "CANCELLED"):
            log(f"  ghsl: task {s['state']}: {s.get('error_message', '')[:200]}")
            state_f.unlink(missing_ok=True)
            return PENDING
        guard()
        time.sleep(30)
    else:
        log("  ghsl: export still running; resume next run")
        return PENDING
    from download_gee_drive_outputs import _find_folder_ids, _get_drive_service, _list_files
    svc = _get_drive_service()
    files = [f for fid in _find_folder_ids(svc, GHSL_FOLDER) for f in _list_files(svc, fid, [".geojson"])
             if f["name"].startswith(GHSL_PREFIX)]
    if not files:
        log("  ghsl: task completed but no file found in Drive yet")
        return PENDING
    data = svc.files().get_media(fileId=files[0]["id"]).execute()
    json.loads(data)                                                     # must parse before it lands
    write_bytes(dest, data)
    log(f"  ghsl: {mb(len(data))} -> {dest}")
    return DONE


ORDER = ["cnemc_gap", "monitorar", "nsw", "simat", "taiwan", "rmcab", "aqs", "ucdb", "eea", "openaq", "cpcb", "ghsl"]
FUNCS = dict(cnemc_gap=cnemc_gap, monitorar=monitorar, nsw=nsw, simat=simat, taiwan=taiwan, rmcab=rmcab, aqs=aqs, ucdb=ucdb, eea=eea,
             openaq=openaq, cpcb=cpcb, ghsl=ghsl)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("source", choices=ORDER + ["all"])
    a = ap.parse_args()
    srcs = ORDER if a.source == "all" else [a.source]
    log(f"p1v2_fetch {'DRY RUN ' if a.dry_run else ''}{srcs}; window {W0.date()} -> {W1.date()}; "
        f"deadline {'none' if night_guard.deadline() is None else time.strftime('%H:%M', time.localtime(night_guard.deadline()))}")
    res = {}
    for s in srcs:
        log(f"== {s}")
        if not a.dry_run:
            guard()                                                      # a re-run near the deadline stops at once
        try:
            res[s] = FUNCS[s](a.dry_run)
        except SystemExit:
            raise                                                        # night_guard: exit 75
        except Exception as e:                                           # noqa: BLE001
            log(f"  {s}: ERROR {type(e).__name__}: {str(e)[:200]} (left pending)")
            res[s] = PENDING
    log("summary: " + ", ".join(f"{k}={v}" for k, v in res.items()))
    return 3 if PENDING in res.values() else 0


if __name__ == "__main__":
    sys.exit(main())
