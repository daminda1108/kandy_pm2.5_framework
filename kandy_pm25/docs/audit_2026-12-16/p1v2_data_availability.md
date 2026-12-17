# Paper 1 v2: data availability scout (2026-12-17)

**Scope.** This scout looks for reference-grade hourly PM2.5 networks for 2022–2025 beyond the work other agents
already hold: OpenAQ S3 pulls, the EEA download service, EPA AQS 88101 and GHSL. It also checks whether the free-estimate
drivers will exist through 2027. Nothing was bulk-downloaded. Two small probes were made:
- the MonitorAr 2024 zip (4.5 MB of a 22 MB file);
- the CKAN metadata for MonitorAr.

The scripts are in the scratchpad (`p1v2_avail/`).

**Evidence tags:**
- **[V]**: verified on the provider's page or by a probe (URL given).
- **[S]**: from a search snippet or a third-party page; check before scheduling.
- **[L]**: from the local OpenAQ census, `data/processed/cnemc_panel/openaq_census/locations_flat.csv`. This holds
  metadata only and dates from 2026-07-26. The per-provider summary is `p1v2_avail/oaq_providers.csv`.
- **[K]**: from prior knowledge, not re-checked today.

"Tropical" means |lat| ≤ 23.44°.

---

## 1. Headline findings

1. **OpenAQ is truncated for several networks the panel relies on [L].** The census gives the first year of record per
   location:
   - **Japan MoE.** 1,094 of 1,121 locations start in **2023**, so **2022 is missing**.
   - **Korea MoE.** All 758 locations start in **2024**, so **2022–2023 are missing**.
   - **CPCB.** 220 of 566 locations first appear in 2025. Old IDs continue alongside them, so many sites appear to be
     **duplicate re-registrations**; the census uptime of 0.49 fits that.
   - **Taiwan.** 39 locations are new in 2024, and 24 old ones end in 2021 (an ID change).

   The download agent should know this. For 2022–23, Japan and Korea need their **native archives** (NIES time-value
   files; AirKorea final confirmed data), not OpenAQ.
2. **Networks that stop inside 2022–2025 in OpenAQ [L]:**

   | network | last record in OpenAQ | sites |
   |---|---|---|
   | NSW Australia | 2022-11 | 35 |
   | Bogotá RMCAB | 2022-04 | 19 |
   | Quito REMMAQ | 2021-11 | 8 |
   | CETESB São Paulo | 2023-04 | 31 |
   | Türkiye | 2023-10 | 189 |
   | South Africa | 2024-03 | 138 |
   | Medellín SIATA | 2024-09 | 25 |
   | Hanoi | 2024-12 | 37, starting 2024 |
   | GIOS Poland | 2022-12 | |
   | Peru OEFA | 2025-12 | |
   | Serbia | 2025-12 | |

   The OpenAQ "Australia - New South Wales" provider and the "Bogota" provider are dead feeds; the native sources are
   live.
3. **The single largest new tropical supply is Brazil's national MonitorAr open data [V].**
   - Annual zips for **2022, 2023, 2024 and 2025** under **CC BY**, about **22 MB zipped per year (816 MB unzipped
     for 2024)**.
   - Hourly, with validation status (`st_situacao_item` VA/IV/IM/IN) and flag columns, plus station coordinates and
     the source agency.
   - The 2024 sample holds hourly MP2.5 from at least 10 state and municipal agencies: FEAM-MG, PCRJ/SMAC (Rio),
     CETREL/INEMA (BA), IEMA (ES), SEMA-PR, IMA-SC, FEPAM-RS, SEMAS-PA, SEMA-MA and others.
   - Landing page: https://dados.mma.gov.br/dataset/5be05b46-3bda-4f6e-9bf2-810e716fff33.
   - **CETESB did not appear in the first 5 % of the file; check whether São Paulo is included.**
4. **Not one new reference network in sub-Saharan Africa can give a city ≥ 5 reference sites [S].**
   - South Africa (SAAQIS) is the only one with depth. It is subtropical and needs a data request.
   - The US Embassy BAMs were the African reference supply. That feed stopped in **March 2025**, and the
     `dosairnowdata.org` host **no longer resolves in DNS (checked today) [V]**.
   - OpenAQ holds the StateAir series up to 2025-03-04 [L].
5. **The tropics remain thin even after every addition.** Realistically, new tropical cities with ≥ 5 reference sites
   number about **10–20**, from four sources: CPCB completion, Brazil MonitorAr, Bogotá and Mexico City, and south
   Taiwan and Hong Kong. That roughly doubles the 16 tropical cities in the census. It is not enough for a powered
   tropical moderator, which agrees with the data-panel review §8.

---

## 2. Ranked network table

Value is ranked on three things: networks added (provider × country), tropical gain, and ease. Abbreviations: Ref = reference grade (FEM/BAM/TEOM or the
national equivalent); OAQ = how the network appears in OpenAQ.

| rank | network | Ref | res. | years | PM2.5 sites | tropical | access | licence / key | 2022–25 size | OAQ dup? | cities ≥ 5 sites (plausible) | tag |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **Brazil MonitorAr (national, multi-state)** | yes (state AQMS; check instrument per station) | hourly | 2022–2025 files (system since 2022) | ~60–100 MP2.5 (sample: ≥ 40 in 5 % of file) | **yes** (Rio, BH, Salvador, Vitória, São Luís, Belém) | bulk zip per year | CC BY, no key | ~90 MB zipped (~3 GB unzipped) | partly: OAQ "Rio City Hall" only from 2025; "Sao Paulo CETESB" ends 2023-04 | 3–5: BH metro, Rio, Vitória/Serra, Salvador–Camaçari (check); São Luís has 4 | V |
| 2 | **India CPCB CAAQMS (complete)** | yes (BAM) | 15-min / hourly | 2015–present | ~550 active | **mostly** (Mumbai, Chennai, Bengaluru, Hyderabad, Pune, Kolkata, Ahmedabad) | OAQ (live, but duplicate IDs) or the CPCB CCR portal (per-station query; "advance search", day limits) | none stated; no key on CCR | ~1–2 GB for 15-min raw | **yes, but OAQ has duplicate locations and gaps** | 12–15 (Delhi 40, Mumbai ~25, Hyderabad ~14, Bengaluru ~10, Chennai ~8, Kolkata ~7, Pune, Ahmedabad, Lucknow, Patna, Jaipur…) | S (portal), L (OAQ) |
| 3 | **Taiwan MOENV** | yes | hourly | 1982–; QA'd annual (`aqx_p_547`) | ~78 active in OAQ; ~80 national | **south only** (Kaohsiung 22.6 N, Tainan just N of the tropic) | API (data.moenv.gov.tw), 1,000-row pages; key embedded in public links | Open Government Data Licence v1.0 | ~0.3–1 GB as JSON | partial (ID change 2024; 24 old IDs end 2021) | 4–5 (Taipei/New Taipei, Taichung, Kaohsiung, Tainan) | V (dataset page https://data.gov.tw/en/datasets/167835) |
| 4 | **Mexico City SIMAT (RAMA)** | yes (BAM/TEOM) | hourly | 1986–; PM2.5 2003– | ~20–25 | **yes** (19.4 N) | annual files on aire.cdmx.gob.mx (via `aire.zmvm` R pkg) | public; no key | ~30 MB/yr | partial: OAQ "Sinaica Mexico" uptime 0.29 | 1 big (CDMX) + Toluca/Guadalajara via SINAICA | S |
| 5 | **Bogotá RMCAB** | yes | hourly | 1997–present | ~19 | **deep tropical** (4.6 N) | RMCAB station-report export (scrape) or the Secretaría open data | public | < 50 MB | **OAQ ends 2022-04** | 1 (Bogotá) | S |
| 6 | **Japan NIES time-value files** | yes | hourly | FY1976–; lag ~1.5–2 yr | ~1,100 | no | bulk annual zips (環境数値データベース), application form (dbshinsei) | NIES terms | ~150–300 MB/yr | **OAQ starts 2023 → needed for 2022** | 30–40 | S |
| 7 | **AirKorea final confirmed data** | yes | hourly | 2001–; prior year released ~mid-year | ~650 | no | annual zip from airkorea.or.kr statistics | KOGL-type, free | ~200–400 MB/yr | **OAQ starts 2024 → needed for 2022–23** | 20–25 | S |
| 8 | **Hong Kong EPD (EPIC)** | yes | hourly | 1990-01 → 2026-05 | 18 stations ("Fine Suspended Particulates" = PM2.5) | **yes** (22.3 N) | EPIC form, CSV, per-request period caps (31 d / 1827 d, unclear which) | free | < 20 MB | OAQ has 14 live (mostly complete) | 1 (counts as China SAR network) | V (https://cd.epic.epd.gov.hk/EPICDI/air/station/?lang=_en) |
| 9 | **NSW (Australia)** | yes | hourly | 1994– | ~35–50 | no | public API `get_Observations` + Swagger; download facility 365×24×15 rows/request | CC BY (state data) | ~50 MB | **OAQ ends 2022-11** | 2–3 (Sydney, Newcastle, Wollongong) | V (https://data.airquality.nsw.gov.au/docs/index.html) |
| 10 | **Türkiye national network (SİM)** | yes | hourly | ~2016– (PM2.5); 189 PM2.5 stations in 2026 | 189 | no | sim.csb.gov.tr per-station Excel export (scrape) | public, terms unclear | ~100 MB | **OAQ ends 2023-10** | 5–8 (Istanbul, Ankara, Izmir, Bursa…) | S (count from the CSB bulletin) |
| 11 | **Medellín SIATA** | yes (AMVA, IDEAM-accredited) | hourly | 2016– | ~20 | **deep tropical** | request / SIATA portal; **check local `medellin_perstation_*`** | public | < 50 MB | **OAQ ends 2024-09** | 1 | S |
| 12 | **South Africa SAAQIS** | yes (mostly) | hourly | 1985– | ~100 | no (Jo'burg 26 S) | **request** per station/pollutant | government terms | ~100 MB | **OAQ ends 2024-03** | 3–4 (Jo'burg, Tshwane, Ekurhuleni, Cape Town) | S |
| 13 | **CETESB QUALAR (São Paulo)** | yes | hourly | 1996– (MP2.5 ~2011–) | ~25–30 | borderline (23.55 S, just outside) | **account required**; 1 station × 1 parameter × 1 year per query | free | < 100 MB | **OAQ ends 2023-04** | 2–3 (São Paulo, Campinas, ABC) | S |
| 14 | **Victoria EPA AirWatch** | yes | hourly | annual XLSX 1979– | ~15 | no | bulk annual XLSX on data.vic | CC BY 4.0 | ~50 MB | partial (OAQ 28 live) | 1 (Melbourne) | S |
| 15 | **Bangladesh DoE CAMS ("CAMS-BD", Mendeley)** | yes (DoE CAMS) | hourly | 2012-11 → 2025-01 | 15–16 national | borderline (Dhaka 23.8 N) | Mendeley download (third-party compilation) | likely CC BY 4.0 (unverified) | < 100 MB | AirNow has 1 BD site | 0–1 (Dhaka needs ≥ 5 inside the GHSL centre) | S |
| 16 | **Quito REMMAQ** | yes | hourly | 2004– | ~8 | **deep tropical** | request / portal | public | < 20 MB | **OAQ ends 2021-11** | 1 (marginal) | S |
| 17 | **Malaysia DOE (APIMS/CAQM)** | yes | hourly | | 68 stations | **yes** | **formal request** (btm.doe.gov.my/permohonandata) | request | small | OAQ: 2 sites via Air4Thai | 1 (Klang Valley) | S |
| 18 | **Philippines EMB-NCR** | mixed (CAMS; some optical) | hourly | | 13–16 Metro Manila | **yes** | **FOI request** | | small | no | 1 (Metro Manila) | S |
| 19 | **Israel MoEP** | yes | hourly/5-min | | ~29 PM2.5 | no | air.sviva.gov.il historical query; BGU mirror to 2024-06 on request | | small | no | 2 (Tel Aviv, Haifa) | S |
| 20 | **Kuwait eMISK** | yes | hourly | | ~15 | no | unclear (emisk.org) | | small | AirNow 1 | 1 | S |
| — | Singapore NEA | yes | hourly | 2014-04 → 2026-09 | **5 regional aggregates, not sites** | yes | CSV/API (data.gov.sg), 3.1 MB | Singapore Open Data Licence | 3 MB | AirNow 5 SG | **0: fails the site rule** (regional values, no coordinates) | V (https://data.gov.sg/datasets/d_6c0d5fc34838b12472475fdb73c0af29/view) |
| — | Indonesia KLHK ISPU / DKI SPKU | mixed; DKI's 111 new units are LCS | rolling 24 h index | | ~5 reference in Jakarta | yes | ISPU portal (index, not concentration); Satu Data Jakarta | | | no | 0–1 | S |
| — | Vietnam CEM / Hanoi | mixed (many "sensor" stations) | hourly | | Hanoi 37 in OAQ, from 2024 | yes | OAQ; cem.gov.vn unclear | | | yes | 0–1 (2024+ only, LCS mix) | L, S |
| — | AirQo (Uganda), Clarity, AirGradient | **low-cost: flag** | hourly | | many | yes | API / OAQ | | | yes | LCS arm only | S |
| — | US Embassy/Consulate (DOS AirNow) | yes (BAM) | hourly | to **2025-03** | 1–3 per city | many | OAQ StateAir/AirNow copy; DOS host gone | | in OAQ | yes | 0 (one site per city) | V (DNS), S (shutdown) |

**Already adequate in OpenAQ (no native pull needed):**
- Air4Thai (263 Thai sites, 182 live; Bangkok 60);
- Chile SINCA (98 live);
- Peru Senamhi (10 live, Lima, deep tropical);
- Queensland (35 live);
- Hong Kong (14 live).

**Not useful for this study:**
- **WAQI historical:** AQI-converted, unvalidated, attribution and notification terms [S].
- **AQ-Bench:** ozone only, 2010–14 [S].

---

## 3. Free-estimate drivers to 2027, and version breaks

| driver | status | break inside 2022–2027 | tag |
|---|---|---|---|
| **CAMS global NRT (`ECMWF/CAMS/NRT`)** | 2016-06-22 → **2026-12-20**, daily cadence; band `particulate_matter_d_less_than_25_um_surface` (kg m⁻³), 44.5 km pixel; two 5-day forecasts per day; free use with attribution. Before 2021-07-01 only AOD550 and PM2.5. | **Cy48R1, 2023-06-27:** surface PM reduced; negative bias over North America and China; more dust in coarse modes. **Cy49R1 ~2024-11 [K]** and **Cy50R1 planned "late April 2025" [S]** (new merged anthropogenic emissions CAMS-GLOB-ANT-M1, new GFAS, nitrate/ammonium equilibration). **No grid change in 2023**: the GEE pixel stays ~44.5 km. **Each cycle shifts the PM2.5 level → F0/F1 need a cycle indicator or within-cycle recalibration. Forward-in-time S1c is affected too.** | V (https://developers.google.com/earth-engine/datasets/catalog/ECMWF_CAMS_NRT), S (https://confluence.ecmwf.int/spaces/COPSRV/pages/315580957/Implementation+of+IFS+cycle+48r1+for+CAMS, https://confluence.ecmwf.int/x/pHwEJQ) |
| CAMS EAC4 reanalysis | 2003 → **Dec 2024** on the ADS (one page); a validation report covers 2003–2025 and says it will be extended "during 2026". Successor **EAC5** in production since 2025, release date unknown. | possible EAC4 → EAC5 switch in 2027. Use NRT, not EAC4, as the 2027-proof arm (already the decision). | S (https://www.ecmwf.int/node/37324, https://meetingorganizer.copernicus.org/EGU25/EGU25-12348.html) |
| ERA5 hourly (`ECMWF/ERA5/HOURLY`) | 1940 → **2026-12-11**, so about a 6-day lag on GEE; ERA5T is revised at 2–3 months. ERA5-Land hourly to 2026-12-11. | none (ERA6 not before 2027) | V (https://developers.google.com/earth-engine/datasets/catalog/ECMWF_ERA5_HOURLY) |
| GEOS-CF | v1 2018 → ~mid-Oct 2025 (ended); **v2 archive from 2025-08-04**, on GEE as `NASA/GEOS-CF/v2/...`. Also NCCS portal, OPeNDAP, S3 Zarr. | **v1 → v2 break in 2025**: different model, so it cannot span 2022–27 (sensitivity arm F1+ only, as decided) | S (https://gmao.gsfc.nasa.gov/gmao-products/geos-cf/faq_geos-cf/) |
| MAIAC MCD19A2 (Terra+Aqua) | **Terra new observations ceased 2026-12-01**; Terra MODIS TIR off 2026-01-16. **Aqua science end ~Sept 2027** (NASA LAADS). After that, MAIAC is Aqua-only and then ends. | **2026-12 (Terra) and 2027-09 (Aqua)**; F1+ only | S (https://earthdata.nasa.gov/data/alerts-outages/new-terra-observations-cease-december-1-2026, https://ladsweb.modaps.eosdis.nasa.gov/learn/modis-to-viirs-transition/) |
| VIIRS Deep Blue (SNPP/NOAA-20 `AERDB_L2`, 6 km; NOAA-21) | continuity product, the NASA-recommended replacement; L3 daily only at 1° | SNPP is ageing; NOAA-20/21 continue. **Not on GEE as L2 [K]**, so it is a download job. | S/K |
| ACAG / van Donkelaar V6.GL.02.04 | annual + monthly, 0.1° and 0.01°, **1998–2023**; CC BY 4.0; also on AWS | 2024+ not released (as of the search). Usable only as an annual static prior; the latest year lags ~2 years. | S (https://sites.wustl.edu/acag/datasets/surface-pm2-5) |
| GHAP (Wei) daily 1 km | Zenodo per-year records **2017–2022**; "continuously updated"; GEE community catalog 2017–2022 | 2023+ not found | S (https://zenodo.org/records/10800980) |
| GHSL population / SMOD | `JRC/GHSL/P2023A` epochs every 5 yr 1975–2030 (2025/2030 projected) | none; use epoch 2020 (decided) | K |

---

## 4. Recommended acquisition list

All downloads run in the night window via `night_window.sh`; the SLT 80 GB allowance is no constraint. **Scraped
portals are limited by time, not size**: cap the request rate at ≤ 1 request every 2 s, and use the User-Agent
`kandy-pm25-research/1.0 (+https://github.com/daminda1108/kandy_pm25_model)`.

| # | item | how | size 2022–25 | nights | precondition |
|---|---|---|---|---|---|
| A1 | **Brazil MonitorAr 2022–2025** (4 zips) | direct HTTPS from dados.mma.gov.br (CKAN resource URLs in `p1v2_avail/monitorar_pkg.json`) | ~90 MB zipped | < 1 h | none. Then check per-station instrument (MonitorAr metadata / state reports), whether CETESB is included, and network = agency × BR. |
| A2 | **Japan NIES hourly time-value files FY2021–FY2023** (for 2022 and early 2023) | NIES 環境数値データベース | ~0.5–1 GB | 1 | NIES usage application (user action; no account created by us) |
| A3 | **AirKorea final confirmed data 2022–2023** | airkorea.or.kr statistics → annual zips | ~0.5 GB | 1 | check the page manually first (URL changed since the 2019 citation) |
| A4 | **Taiwan MOENV `aqx_p_547`** (QA'd annual hourly), PM2.5 item only | paged API, 1,000 rows per call | ~0.3 GB | 1 | API key: the public links embed one; a personal key may be needed for volume |
| A5 | **NSW API** 2022–2025 PM2.5 | `get_Observations` (no key per the guide) | ~50 MB | < 1 | none |
| A6 | **Mexico City SIMAT** annual PM2.5 files 2022–2025 | aire.cdmx.gob.mx annual CSV (as in `aire.zmvm`) | ~120 MB | < 1 | verify the current URL |
| A7 | **Bogotá RMCAB** 2022–2025 hourly PM2.5 | RMCAB report export (scrape per station-month) | < 50 MB | 1 (rate-limited) | check robots/terms |
| A8 | **CPCB CCR** station histories, to replace OpenAQ's duplicate-ID copy, for the ~15 candidate cities | CCR advance search (scrape) | ~0.5–1 GB | 2–3 | first measure how much OAQ actually lacks after the other agent's pull (dedupe by coordinates); pull only the gaps |
| A9 | Hong Kong EPIC hourly FSP 2022–2025, all stations | EPIC form, ≤ 31-day chunks if that cap applies | < 20 MB | < 1 | only if the OAQ copy fails QC; OAQ already has 14 live sites |
| A10 | Türkiye SİM 2023-11 → 2025 | per-station Excel export | ~100 MB | 1–2 | verify the download function exists and its terms |

**Requests (user action; drafts only, never sent by us):**
- SAAQIS South Africa, 2024-04 → 2025;
- CETESB QUALAR account (or the OAQ copy to 2023-04 + MonitorAr if CETESB is in it);
- Malaysia DOE data request;
- Philippines EMB FOI;
- Medellín SIATA 2024-10 → 2025 (first check the local `medellin_perstation_*` files);
- Quito REMMAQ.

**Expected yield:**

| step | cities with ≥ 5 reference sites | new tropical cities | added networks (provider × country) |
|---|---|---|---|
| A1 + A4–A7 | 10–15 | 6–10 | 4–9 |
| + A8 (cleaner CPCB) | about 10 more Indian cities usable | | |
| A2 + A3 | restore 2022–23 for ~60 Japan/Korea cities | none | none |

Networks for A1 + A4–A7: BR as 1 to 5 networks, depending on whether MonitorAr counts as one provider or one per
state agency (**a design decision to make before the freeze**), plus TW-MOENV, MX-SIMAT, CO-RMCAB and AU-NSW.

---

## 5. Cautions for the registration

1. **CAMS NRT cycle changes.** There are 2–3 cycle changes inside 2022–2025: Cy48R1 2023-06-27 [V-snippet]; Cy49R1
   and Cy50R1 timing still to confirm [K/S]. Add the IFS cycle as a covariate in F1, or score within-cycle. State
   this before freezing.
2. **OpenAQ ID churn.** Japan, Korea, Taiwan and CPCB IDs churned. Site de-duplication must use coordinates, not
   OpenAQ location IDs; the < 100 m rule already does this.
3. **What counts as one network.** MonitorAr and SINAICA aggregate many agencies. Decide whether "provider" means
   the aggregator or the operating agency.
4. **Singapore.** It publishes only regional aggregates and cannot meet the site rule.
5. **US Embassy series.** These end in 2025-03, so they cannot serve as a 2025 truth anywhere.
