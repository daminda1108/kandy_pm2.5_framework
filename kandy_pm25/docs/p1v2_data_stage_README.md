# Paper 1 v2, data stage

Design: `docs/p1v2_DECISION_2026-12-17.md` (with amendment 1: window **2023-07-01 → 2026-06-30**; Brazil network =
state agency × BR). Rules: `docs/audit_2026-12-16/p1_review_data_panel.md` §9, with the decision's changes. Sources:
`docs/audit_2026-12-16/p1v2_data_availability.md` §4.

## Files

| file | role |
|---|---|
| `scripts/p1v2_panel.py` | panel builder: pure rule functions and a CLI (`candidates`, `build`) |
| `scripts/tests/test_p1v2_panel.py` | 23 synthetic unit tests: each rule and the past defects |
| `scripts/p1v2_fetch.py` | resumable night downloads; every unit is atomic; exit 0 = done, 75 = window closed, 3 = transient failures left |

## Commands

```bash
cd D:/ProjectCD/kandy_pm25
.venv/Scripts/python.exe -m pytest -q scripts/tests/test_p1v2_panel.py
.venv/Scripts/python.exe scripts/p1v2_panel.py candidates            # metadata only -> data/processed/p1v2/candidate_centres.csv, census_pool.csv
.venv/Scripts/python.exe scripts/p1v2_fetch.py --dry-run all         # resolves every URL (HEAD/metadata), writes nothing
.venv/Scripts/python.exe scripts/p1v2_panel.py build --proxy         # local-data dry run (PROXY city unit) -> data/processed/p1v2/panel_proxy/
.venv/Scripts/python.exe scripts/p1v2_panel.py build                 # GHSL unit; needs data/processed/p1v2/ghsl_ucdb.geojson
```

`build` parameters for the station-count curve, all on the CLI: `--min-sites` (default 5), `--k-max` (default 1; the
effective per-city minimum is max(min-sites, k-max + truth-min)), `--truth-min` (3), `--block-km` (2), `--cap`
(6 cities per network), `--max-diam-km` (60), `--min-scored-days` (180), `--min-site-days` (180).

## Night launch

```bash
bash scripts/night_window.sh data/processed/p1v2/fetch_night.log p1v2_fetch .venv/Scripts/python.exe scripts/p1v2_fetch.py all
```

Scheduled as `P1v2_fetch_night` (23:58, via `scripts/p1v2_night_task.sh`); the window is 00:05–06:45.

## Order and expected sizes (dry run 2026-12-17)

| # | source | unit | size | notes |
|---|---|---|---|---|
| 1 | `monitorar` | annual zip 2023–2025 | ~22 MB/yr zipped (scout) | HEAD 200, no Content-Length; 2026 not yet in the CKAN package |
| 2 | `nsw` | site × quarter (140 sites × 12) | ~50 MB | `EndDate` is exclusive; `Hour` 1 = "12 am–1 am" (hour-ending, local standard time) |
| 3 | `simat` | annual `contaminantes_{y}.csv.gz` | 8.6 + 9.1 MB | 2025 and 2026 return 404 (not published); host is `datosabiertos.aire.cdmx.gob.mx:8080` |
| 4 | `taiwan` | 1,000-row pages | ~0.3 GB | **skipped**: needs `MOENV_API_KEY` (in `API.txt` or the environment) |
| 5 | `rmcab` | station × month (19 × 36) | < 50 MB | ≤ 1 request / 2 s (~34 min); no robots.txt (404); datetimes are Bogotá local, hour-ending ("30-06-2023 24:00") |
| 6 | `aqs` | `hourly_88101_{2023..2026}.zip` | 77.0 + 66.3 + 68.6 + 16.4 = **228 MB** | HEAD verified |
| 7 | `eea` | per-sampling-point parquet | E1a 3,209 files **1,966 MB**; E2a 2,054 files **417 MB** (service DownloadSummary, all 38 countries) | dataset 2 = E1a, 1 = E2a. Station metadata (`PanEuropean_metadata.csv`) returned 503 today |
| 8 | `openaq` | (location, year) archive unit | 4,107 units to fetch (6,122 cached), ~4–10 GB | plan `openaq_archive/plan_p1v2.csv`; reuses `openaq_archive.fetch_unit` |
| 9 | `cpcb` | — | — | **skipped**: CCR gap pull needs the post-OpenAQ de-duplication analysis |
| 10 | `ghsl` | one GEE export + Drive download | < 20 MB | 469 candidate centres; task id kept in `p1v2/ghsl_task.json`, polled up to 30 min a run |

Total ~7–13 GB, dominated by OpenAQ, well inside the 80 GB allowance. Raw files land in `data/processed/p1v2/raw/<source>/`.

## What remains

1. **Loaders not yet wired into `p1v2_panel.py`:** AQS, EEA, MonitorAr, NSW, SIMAT, RMCAB, Taiwan. The panel currently
   reads CNEMC and the OpenAQ cache. Each loader must emit `site_id, t_utc, value` plus coordinates and, where given,
   `siting_class` (AQS Location Setting, EEA station type/area). After wiring: drop OpenAQ AirNow-US where AQS exists,
   and OpenAQ EEA where the EEA download exists.
2. **Time conventions to verify on the first downloaded file before wiring:** EEA `Start` time zone; AQS `Date GMT`
   (use it, not `Date Local`); NSW/RMCAB/SIMAT hour-ending local standard time.
3. **EEA station metadata:** discomap returned 503 (EEA service disruption on 2026-12-17); the fetch retries it every
   night.
4. **Taiwan key:** register at data.moenv.gov.tw (user action), then rerun `p1v2_fetch.py taiwan`.
5. **Brazil:** split MonitorAr by operating agency (network = agency × BR); check whether CETESB is present.
6. **Provider allow-list:** providers marked `review` (Hanoi, HCMC, Peru OEFA/Senamhi, Mongolia, Trinidad, Rwanda,
   ACUMAR, Cyprus DLI, Bosnia Tuzlanski) stay out of the primary set until their instruments are confirmed.
7. Run the GHSL `build`, freeze the panel and the D/Cn split by hash, then commit and tag (order of work, step 3).

## Existing local data used as well (2026-12-17, the author's direction: "utilize existing data")

- **Already used by `p1v2_panel.py`:** the CNEMC archive (2022-01 → 2026-05) and the OpenAQ unit cache (6,122
  location-years). `p1v2_fetch.py openaq` fetches only units missing from the cache.
- **To be added by the readers, next step:**
  - SIATA Medellín (`data/external/medellin/pm25/siata_entregadata_pm25_pull2026-07.json`): 17 stations, hourly,
    2023-07-31 → 2024-07-31. Values −9999 → NaN; `calidad` flag. Use it where the OpenAQ copy is missing or shorter,
    and de-duplicate by coordinates.
  - `medellin_bam_clean.csv`: check its span and use it if it extends the record.
- **Not usable for the panel:** single-site records (AirNow Colombo, CEA Kandy). They are Kandy-paper data and fail the
  ≥ 5-site city rule.
