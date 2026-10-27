# Download audit: Kandy PM2.5 and ENSO (2026-10-27)

Read-only audit of plans, logs and disk. "On disk" was checked against files, not docs.

## Already done or running (no action)

| item | state |
|---|---|
| ARL reanalysis 2019–23 (HYSPLIT met) | 60 files, 6.8 GB, finished 01:51 |
| Geofabrik OSM extracts (Paper 1 roads) | 65/65 verified; road files 86/111, US pass running |
| Paper 1 predictors (Earth Engine) | 62/111 cities; two workers until 23:15/23:30 |
| ERA5 WAM2layers (ENSO P2) | CDS-queue bound; season requests from tonight |
| GEOS-CF daily speciation 2019–23 | pulled 2026-09-01 (`decomp/kandy_geoscf_speciation_daily.csv`) |
| Back-trajectories | built in June with our own integrator (W2) |
| ENSO: DEM (MERIT 90 m, GLO-30), ERA5-Land forcing 2001–26, IMERG, SYNOP, SMAP zones, SWOT, IGRA, C3S, NMME | complete |

## A. Downloadable now (free, no account, no Earth Engine)

| # | item | project | why (source) | on disk | size | value |
|---|---|---|---|---|---|---|
| 1 | **HYSPLIT (NOAA ARL, unregistered Windows build)** | Kandy (+ENSO P6) | physics plan item 5: 3-D check of the isobaric sectors; the 6.8 GB of ARL met is useless without it | not installed (physics plan, 10-26) | ~100 MB | high: unlocks data already downloaded |
| 2 | **GloFAS v4 river-discharge reanalysis** (CDS `cems-glofas-historical`) | ENSO hydrology | HYDROLOGY_PLAN §4.4 "benchmark discharge: to pull (night window)" | absent | 100s of MB for Sri Lanka 2001–26 | high: only independent runoff benchmark for GR4J |
| 3 | **ESA WorldCover 10 m 2021** (AWS S3 tiles, no account) | ENSO hydrology | §4.4 "soil, land cover: to pull" | absent | ~6 tiles, ~0.5 GB | medium |
| 4 | **SoilGrids 250 m** (ISRIC WCS, no account) for 79 catchments | ENSO hydrology | §4.4 same row | absent | tens of MB clipped | medium |
| 5 | **Impact layers:** DesInventar Sri Lanka, DCS paddy statistics (Maha/Yala by district), Epidemiology Unit weekly dengue | ENSO | data survey §A ("web only", not pulled) | absent (no script or file) | MB | medium: grant/MPhil impact framing |
| 6 | **EGU26-9786 abstract** (competitor) | Kandy Paper 1/2 | Paper 2 outline "must cite and position" | not in any bib or library | <1 MB | high, trivial |
| 7 | **Rerun ENSO reference builder with the Semantic Scholar fallback** added today to the Kandy builder | ENSO | catalogue: ~41 of 112 marked "paywalled (library)" from OpenAlex only | — | small | medium: some will have arXiv/repository copies |
| 8 | **33 open-access PDFs** in `references/library/MISSING_PDFS.md` §A | Kandy | publisher blocks scripts | absent | ~100 MB | medium: browser, user action |

### Outcome (same day)

| # | result |
|---|---|
| 1 HYSPLIT | **blocked on the user:** NOAA's download page requires accepting the HYSPLIT use agreement and giving an email (https://www.ready.noaa.gov/HYSPLIT_hytrial.php). Also install Tcl/Tk for the GUI (not needed for command-line runs). |
| 2 GloFAS | GloFAS moved from the CDS to the **EWDS**; v5.0 operational since 2026-07-15. Script ready (`#el nino/scripts/hydro/fetch_glofas.py`); **blocked on the user accepting the EWDS terms of use (rev. 11)** once at https://ewds.climate.copernicus.eu |
| 3 WorldCover | done: 5 land tiles, 150 MB (`#el nino/data/hydro/static/worldcover/`) |
| 4 SoilGrids | done: 36 layers (6 properties × 6 depths), 33 MB |
| 5 impact layers | done: DesInventar (18 MB), DCS paddy (11 Excel series), NDCU weekly dengue 2026 (41), OpenDengue V1.3 (Sri Lanka national + provinces to 2024-08). District dengue 2010–25 still missing (epid.gov.lk HTTP 500) |
| 6 EGU26-9786 | done: Aunan et al. 2026, `references/library/Aunan2026EGU.pdf`, bib entry in Paper 1 bib |
| 7 ENSO references | rerun with Semantic Scholar: 37 PDFs (+1), 40 paywalled |
| — Kandy library | rerun: 219 works, 79 PDFs (official documents via their cited URLs: Dayananda, EPA AQI, World Bank KMTT) |
| — Paper 1 roads | Chicago's plan fell back to the 2.5 GB us-midwest file (Lake Michigan sliver), which stalled the extract pass on the HDD; now Illinois + Indiana, planner tolerates a < 1 % water sliver; US pass re-run |

## B. Downloadable after the Earth Engine quota resets (1 Nov)

| item | project | why | value |
|---|---|---|---|
| GEOS-CF speciation 2024–26 (+ hourly 2019–23) | Kandy | physics plan item 4 "open: 2024–26 not pulled" | medium |
| CHIRPS daily 1981– for 79 catchments | ENSO hydrology | CLAUDE.md "waits for the 1 Nov quota reset" | high (long calibration record) |
| SMAP per catchment (zones exist) | ENSO hydrology | §4.4 "to pull" | low–medium |

## C. Needs an account (user creates; Claude cannot)

IMDAA 12 km reanalysis (NCMRWF) · ECMWF S2S reforecasts · IAEA WISER isotopes (P5 dropped, low) · DAHITI altimetry (free login).

## D. Needed but NOT downloadable (letters/agreements; don't chase online)

Kandy: CEA full record + station met (R&D agreement) · KOALA multi-site 2019–20 archive (outreach draft B) ·
FECT raw follow-up · Kandy speciation series (none exists). ENSO: DoM long daily station network · Irrigation and
Mahaweli historical storage (letter drafted) · tank cascade maps (Agrarian Dept / IWMI) · SLRainGrid-D05 grid
(authors; the abstract PDF is held) · reservoir releases.

## Not worth downloading (checked before; do not re-check)

GEMS (gotcha #66) · GRACE/GLDAS/PERSIANN on GEE (stale) · Lakes_cci water quality · PDN Uni sensor network
(does not exist) · Colombo radiosondes for the Kandy inversion (coastal, 100 km away; already held in ENSO data).
