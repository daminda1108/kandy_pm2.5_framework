# Tropical multi-station PM2.5 networks for a tropical arm (|lat| < 23.44°), 2021-08 → 2026

Scope note. The Tropic of Cancer/Capricorn sit at about ±23.44°. Borderline cities are flagged: Ahmedabad 23.03 N and Guangzhou 23.13 N are inside; São Paulo 23.55 S, Monterrey 25.7 N, Taipei 25.0 N and Karachi 24.9 N are outside.

Method note. Station counts in the first table come from two places. One is web sources (cited inline). The other is the project's own cached OpenAQ v3 `/locations?parameters_id=2` census (20,179 PM2.5 locations, pulled 2026-09-04): `D:/ProjectCD/kandy_pm25/data/external/openaq/discovery/global_locations.csv`, produced by `kandy_pm25/scripts/global_reference_census.py`. I counted locations within 30 km of each city centre using OpenAQ's `is_monitor` flag (reference vs LCS) and its location-level first/last timestamps; the script is in the session scratchpad (`trop.py`). **Caveats:** first/last are OpenAQ metadata, not proof of a continuous record. Every LCS location showed no 2022→2024 span, which probably reflects missing or short LCS metadata rather than a true absence. Counts within 30 km include neighbouring municipalities. **Each count must be confirmed against the S3 archive before it is used.** The project's CNEMC census (`kandy_pm25/data/processed/modular/panel_census.csv`) was also checked for Chinese cities south of 23.5 N.

## What does OpenAQ already hold for tropical candidates? (project census, 30 km radius)

### Takeaway
On paper, OpenAQ already holds ≥8 reference PM2.5 locations active after 2023 in about 15 tropical cities: Bangkok, Mumbai, Pune, Hyderabad, Bengaluru, Chennai, Kolkata, Ahmedabad, Hanoi, Mexico City, Guadalajara, Medellín, Lima, Rio de Janeiro and Hong Kong. Continuity through 2021-08 → 2026 is the binding problem. The Indian, Hanoi and Rio records appear to be split across location IDs, with a probable 2022/23 → 2025 hole. Africa and island SE Asia are almost entirely low-cost sensors.

### Cited Findings (project census; counts = reference locations / LCS locations; "active" = last ≥ 2023-01; "span" = first ≤ 2022-06 and last ≥ 2024-06)
| city | lat | ref | LCS | ref active ≥2023 | ref spanning 2022-06→2024-06 | first/last pattern (ref) |
|---|---|---|---|---|---|---|
| Bangkok | 13.75 | 95 | 92 | 88 | **65** | Air4Thai; best-covered tropical city |
| Mumbai | 19.08 | 44 | 1 | 37 | 16 | 21 IDs first seen 2025; 5 end 2022 → **ID re-issue / gap** |
| Mexico City | 19.43 | 30 | 3 | 28 | 14 | 12 IDs end 2023, 16 run to 2026 |
| Ahmedabad | 23.03 | 14 | 1 | 13 | 12 | 9 IDs start 2021 |
| Medellín | 6.24 | 24 | 0 | 17 | 14 | SIATA (already used by the project) |
| Guadalajara | 20.67 | 16 | 0 | 16 | 11 | 11 start 2020 |
| Hyderabad | 17.39 | 16 | 1 | 13 | 10 | 7 IDs first seen 2022 |
| Lima | −12.05 | 19 | 2 | 15 | 10 | mostly first seen 2016 |
| Hong Kong | 22.32 | 16 | 12 | 14 | 13 | EPD |
| Kolkata | 22.57 | 18 | 1 | 14 | 9 | |
| Kaohsiung (Taiwan) | 22.63 | 16 | 0 | 13 | 8 | MOENV |
| Bengaluru | 12.97 | 16 | 6 | 12 | 7 | 5 IDs first seen 2025 |
| Chennai | 13.08 | 13 | 0 | 9 | 6 | |
| Pune | 18.52 | 19 | 0 | 15 | 4 | 11 IDs first seen 2025 |
| Shenzhen | 22.54 | 19 | 9 | 10 | 9 | (CNEMC route is better, below) |
| Hanoi | 21.03 | 38 | 2 | 35 | **1** | 31 IDs first seen 2024 → feed only since 2024 |
| Rio de Janeiro | −22.91 | 26 | 0 | 26 | **0** | 23 IDs first seen 2025 |
| São Paulo (23.55 S, just outside) | −23.55 | 19 | 4 | 17 | 0 | 15 since 2017 but 16 end 2023 |
| Bogotá | 4.71 | 20 | 2 | 1 | 1 | 17 IDs end 2022 → OpenAQ RMCAB feed stopped |
| Nairobi | −1.29 | 9 | 7 | 7 | 0 | mostly 2024–25 |
| Singapore | 1.35 | 7 | 52 | 5 | 0 | 5 IDs 2022→2025 (NEA reports by 5 regions) |
| Jakarta | −6.2 | 7 | 16 | 5 | 1 | |
| Accra | 5.60 | 10 | 77 | 1 | 1 | LCS-dominated |
| Kampala | 0.35 | 2 | 39 | 1 | 1 | AirQo LCS |
| Lagos | 6.52 | 1 | 65 | 1 | 0 | LCS |
| Manila | 14.6 | 2 | 70 | 1 | 0 | LCS |
| Kuala Lumpur | 3.14 | 1 | 11 | 1 | 0 | |
| HCMC | 10.78 | 2 | 14 | 1 | 1 | |
| Dhaka (23.81, just outside) | 23.81 | 4 | 17 | 1 | 1 | |
| Addis Ababa | 9.03 | 4 | 7 | 3 | 2 | |
| Honolulu | 21.31 | 5 | 1 | 4 | 3 | too few |
| Colombo, Kigali, Yangon, Abuja, Abidjan, Kinshasa, Dakar, Lusaka, Phnom Penh, Vientiane, Quito, Cali, San José, Guatemala, La Paz, Caracas, Surabaya, Dar es Salaam, Belo Horizonte | — | 0–2 ref | — | ≤2 | ≤2 | not viable as reference networks |

- OpenAQ mirrors Air4Thai stations as "reference-grade stationary monitors", e.g. Bang Phlat District Office, reporting since 29/04/2021, and Benjakitti Park, since 25/10/2022 — [OpenAQ Explorer](https://explore.openaq.org/locations/225642), [OpenAQ Explorer](https://explore.openaq.org/locations/368400)

### Inferences
- **Tropical China is the cheapest win, and it may already be in the project's CNEMC pull.** The CNEMC census lists 2022-01 → 2026-05 hourly records for Guangzhou (21 stations, 23.15 N), Shenzhen (16), Nanning (11), Dongguan (9, 23.02 N), Huizhou (8), Foshan (8), Haikou (7), Shantou (7, 23.28 N), Zhanjiang (6), Zhuhai (6), Jiangmen (6), Yulin (6), Zhaoqing (6), Guigang (6), Zhongshan (5), Beihai (5), Wuzhou (5) and Maoming (5). Source: `kandy_pm25/data/processed/modular/panel_census.csv`, project data, not web-verified. Six of these clear ≥8 stations: Guangzhou, Shenzhen, Nanning, Dongguan, Huizhou and Foshan. Check whether the ladder frame dropped them; the caller should confirm this before any new acquisition. The caveat is that they are subtropical-monsoon and Pearl River Delta-clustered, not deep tropics.
- The Indian location-ID pattern (old IDs ending 2022, new IDs starting 2025) suggests OpenAQ's CPCB ingestion was interrupted or re-keyed. I found no public statement confirming it (see India gaps). If true, OpenAQ alone gives India coverage for roughly 2021-08 → 2022 plus 2025 → 2026, and the middle must come from CPCB directly.
- Bogotá on OpenAQ ends in 2022. The native RMCAB route is needed (Latin America section).

### Gaps
- Per-station hourly completeness by year was not computed. The next step is listing S3 keys (`openaq-data-archive/records/csv.gz/locationid=…/year=…`) for these IDs, which gives a direct count of station-days per year.
- I found no OpenAQ changelog or issue documenting a CPCB ingestion gap. The search returned only unrelated CPCB outages (Haryana tender lapse, Delhi 2025 Sameer outages) — [Tribune](https://www.tribuneindia.com/news/cpcb/haryana-cities-continue-to-be-missing-from-cpcb-bulletins), [The Week](https://www.theweek.in/wire-updates/national/2025/11/10/des60-dl-pollution-data-missing.html)

## India: CPCB CAAQMS tropical cities, station counts, and bulk access

### Takeaway
India is the largest tropical reservoir of reference (FEM-type, BAM/beta-gauge CAAQMS) PM2.5 data. Mumbai (about 20+ active stations by 2023), Hyderabad, Bengaluru, Kolkata, Ahmedabad, Pune and Chennai can each plausibly reach ≥8. However, there is **no official bulk archive for 2021–2026**: the CPCB CCR portal is query-limited and scraping is the practical route. Known quality issues are uptime and data gaps.

### Cited Findings
- National CAAQMS totals: 545 stations after four were added in June 2024 (one in Pune), 547 stations in 281 cities by July 2024, and 551 by September 2024 — [CREA Jul 2024](https://energyandcleanair.org/india-monthly-ambient-air-quality-snapshot-july-2024/), [CREA Sep 2024](https://energyandcleanair.org/india-monthly-ambient-air-quality-snapshot-september-2024/)
- Mumbai: NCAP Tracker data for February 2023 report that "all 20 active monitoring stations in Mumbai reported data", with average uptime 80.5%. These are a mix of networks (MPCB/CPCB CAAQMS plus IITM SAFAR) — [Deccan Herald](https://www.deccanherald.com/india/mumbai-s-air-pollution-level-exceeds-safe-limit-in-february-2023-report-1204861.html)
- The CPCB March 2019 CAAQMS list showed Hyderabad with 6 TSPCB stations (Bollaram, Central University, ICRISAT Patancheru, IDA Pashamylaram, Sanathnagar, Zoo Park) and one MPCB station at Karve Road, Pune — [CPCB station list 2019](https://cpcb.gov.in/upload/national-air-quality-index/Station_List_Of_CAAQMS.pdf)
- Bengaluru: 7 KSPCB CAAQMS in April 2022 (Hebbal, Jayanagar, KAVIKA, NIMHANS, Silk Board, Nisarga Bhavan, City Railway Station). A later undated article says 14 — [OpenCity KSPCB report](https://data.opencity.in/dataset/f57c9a6e-9bd1-43c1-a2ec-e33f9ea354d4/resource/71a0c0b4-0030-48e6-9fb5-5326040c27cf/download/9c80e26b-34b3-4386-897c-b48da4f2ec7a.pdf), [Citizen Matters](https://citizenmatters.in/from-garbage-burning-to-traffic-why-bengaluru-needs-hyperlocal-air-monitoring/)
- A 2017 Lok Sabha reply gives Bengaluru 5, Chennai 4, Hyderabad 6, Kolkata 2, Mumbai 1 and Pune 1. NCAP sanctions then added Hyderabad 5, Bangalore 4, Pune 2 and Navi Mumbai 3 (the table is messy) — [eparlib AU4361](https://eparlib.nic.in/bitstream/123456789/954629/1/AU4361.pdf), [eparlib AU3485](https://eparlib.nic.in/bitstream/123456789/1057481/1/AU3485.pdf)
- Access: the open continuous data "can be directly downloaded from the CPCB CCR website". A Princeton DataSpace compilation covers **2015–2019 only**, hourly, all stations, CC BY 4.0 — [Princeton Data Commons](https://datacommons.princeton.edu/discovery/catalog/doi-10-34770-60j3-yp02)
- The portal's advanced search limits the request window. In 2020 it was about one week of 15-min data per station and pollutant per query — [Urban Emissions](https://urbanemissions.info/?p=2408)
- Scraper: thejeshgn/cpcbccr (GPL-3, 2020) queues requests in SQLite and pulls at one request per 5 s. It targets the old app.cpcbccr.com endpoint, which has since moved to airquality.cpcb.gov.in, so it probably needs adapting — [thejeshgn blog](https://thejeshgn.com/2020/02/14/scraping-national-air-quality-data/)
- OpenCity hosts CPCB 15-min station CSVs for 2024–25, Delhi only in the results seen — [OpenCity](https://data.opencity.in/dataset/delhi-hourly-air-quality-reports/resource/4cc723ba-bbd1-459f-b4b6-658107defa65)
- Kaggle "Air Quality Data in India (2015–2020)" (rohanrao) has hourly and daily station data. It ends in 2020 and carries no licence on the mirrors — [Baselight mirror](https://baselight.app/u/kaggle/dataset/rohanrao_air_quality_data_in_india)

### Inferences
- Viable tropical Indian cities (ref ≥8 active in the OpenAQ census, and consistent with official sources): Mumbai (37 active), Pune (15), Hyderabad (13), Ahmedabad (13), Kolkata (14), Bengaluru (12), Chennai (9). Smaller tropical cities (Nagpur, Visakhapatnam, Kochi, Thiruvananthapuram, Bhubaneswar, Surat) have ≤4 and are not viable.
- Recommended route: OpenAQ S3 for whatever exists, then fill 2022–2025 by scripting the CCR portal per station in short windows. The project's `night_window.sh` rule applies to large retrievals. Ahmedabad and Hyderabad have the most continuous OpenAQ IDs and are the lowest-effort Indian additions.
- The CPCB data licence is not explicit. It is published under the Government of India open-data context; cite CPCB.

### Gaps
- Exact 2021–2026 station counts per city with PM2.5 were not confirmed from CPCB (the CCR dashboard is JavaScript-rendered and was not fetched).
- Current CCR download limits and the API form (2026) are unverified.
- Licence or terms for CCR data were not found.

## Southeast Asia: Thailand, Vietnam, Indonesia, Malaysia, Philippines, Singapore

### Takeaway
Bangkok (Air4Thai via OpenAQ, about 65 reference stations spanning 2022–2024) is the only SE Asian city ready to use now. Hanoi has dense reference coverage but only from 2024 on OpenAQ. Jakarta's reference network was about 5 municipal stations in 2023 and grew from 2024. Manila, Kuala Lumpur and Singapore are effectively LCS-only, or regional-index only, in open data.

### Cited Findings
- Air4Thai stations appear in OpenAQ as reference monitors, some since 2021, others since 2022-10, with charts in UTC+7 — [OpenAQ](https://explore.openaq.org/locations/225642)
- Thailand's data.go.th hosts monthly PM2.5 CSVs (Air4Thai source) under the "Open Data Common" licence. The resolution (daily or hourly) is unconfirmed — [data.go.th](https://dev.data.go.th/en/dataset/pm-2-5-2567)
- Hanoi had 35 automatic stations after 24 Korean-donated (THT) stations were handed over around May 2020. Public data are at moitruongthudo.vn — [VNA](https://vietnam.vnanet.vn/english/tin-van/twenty-four-automatic-air-monitoring-stations-handed-over-to-hanoi-232185.html), [Hanoi Times](https://hanoitimes.vn/hanoi-modernizes-automatic-air-monitoring-system.579387.html)
- Jakarta: a Kaggle mirror of the Satu Data Jakarta daily ISPU covers 5 SPKU stations, 2010–Feb 2025, except 2022. There were 12 reference-grade SPKU in early 2024 with 9 more planned, and 111 SPKU (reference plus LCS) by October 2025. The live portal is udara.jakarta.go.id — [Baselight/Kaggle](https://baselight.app/u/kaggle/dataset/senadu34_air_quality_index_in_jakarta_2010_2021), [Tempo](https://en.tempo.co/read/1823021/jakarta-to-add-9-air-quality-monitoring-stationsindeks), [Berita Jakarta](https://www.beritajakarta.id/en/read/60571/jakarta-owns-the-most-extensive-integrated-air-quality-monitoring-system-in-indonesia)

### Inferences
- Bangkok and Chiang Mai are presumably already in the project's OpenAQ panel. The note that Bangkok "is one of very few" fits. Other Thai cities on Air4Thai may add tropical units, but only Bangkok reaches ≥8 within 30 km.
- Hanoi could join for 2024–2026 only. The 2021–2023 portion would need moitruongthudo.vn history, which is unverified.
- Jakarta is ≥8 reference only from 2024, and its daily ISPU file is an index rather than a concentration (ISPU must be inverted, or the concentration columns checked).

### Gaps
- Malaysia DOE APIMS, Philippines DENR-EMB and Singapore NEA: no station-level bulk history was verified. In the census, KL has 1 reference location, Manila 2, and Singapore 7 (NEA publishes by 5 regions). I treat them as not viable, unverified beyond the census.
- HCMC: 2 reference, 14 LCS in the census. I found no official network source.

## Sub-Saharan Africa: AirQo, Nairobi, Lagos, Accra, Addis

### Takeaway
No Sub-Saharan city has ≥8 reference PM2.5 stations in open data. The only route to ≥8 is calibrated low-cost networks: AirQo in Kampala (about 39 LCS locations on OpenAQ, 50+ devices since 2021), Accra (77 LCS) and Lagos (65 LCS). Each has only 1–2 reference monitors, mostly US-embassy BAMs, to calibrate against.

### Cited Findings
- AirQo had "over 50 low cost air quality monitoring devices in Kampala and a further 50 across Uganda" (2021) — [Zindi](https://zindi.africa/hackathons/airqo-air-sensor-calibration-challenge)
- AirQo now operates hyperlocal networks across 14 cities — [Clean Air Fund](https://www.cleanairfund.org/news-item/ai-powered-tools-air-quality-monitoring-africa/)
- AirQo's API offers "over 10 million records of raw and calibrated" data, including some reference monitors — [AirQo API](https://airqo.mak.ac.ug/products/api)
- The current API needs a `token`. Hourly calibrated measurements are on the "Free+" tier; raw minute and daily data are "Standard+". The licence is not stated — [AirQo platform docs](https://platform.airqo.net/docs/api/intro)
- AirQo reports that limited access to reference monitors in other cities "still a major challenge" for calibration — [HEI presentation](https://www.healtheffects.org/sites/default/files/5._deo_okure_airqo.pdf)

### Inferences
- Kampala is the strongest African candidate (dense LCS with in-house ML calibration, about 2020 onward). It must enter as an LCS arm with σ_obs about 0.3 × obs (gotcha #38), and its calibration reference is thin. It is usable only if the study accepts LCS cities, and should be reported separately from reference cities.
- Accra (Clean Air One Atmosphere/PurpleAir and other LCS) and Lagos (LCS) are similar or weaker. Nairobi (9 reference-flagged, mostly 2024–25) needs checking: the "reference" flag there may be mis-tagged LCS.

### Gaps
- Current per-city AirQo device counts, licence terms, and how far back the calibrated history goes were not verified.
- Addis, Nairobi and Lagos government networks: no source found for multi-station reference networks.

## Latin America: SIMAT, Guadalajara, RMCAB, SIATA, SENAMHI, CETESB, Rio

### Takeaway
Latin America offers the best tropical reference networks after India. Mexico City (RAMA, about 29–34 automatic stations; hourly data downloadable by year from SIMAT), Guadalajara (16 on OpenAQ), Medellín (SIATA, already used) and Lima (SENAMHI REMCA, 15 active on OpenAQ) are strong. Bogotá needs the native RMCAB portal because OpenAQ ends in 2022. Rio is on OpenAQ only from 2025. São Paulo is just outside the tropic.

### Cited Findings
- SIMAT: hourly station-level data for each pollutant, PM2.5 included, are downloadable by year from aire.cdmx.gob.mx. RAMA has 34 automatic stations (GHDx), 29 in CDMX proper (El Universal), and SIMAT has 40+ sites metro-wide — [GHDx](https://ghdx.healthdata.org/node/131506), [El Universal](https://www.eluniversal.com.mx/metropoli/calidad-del-aire-en-14-alcaldias-de-cdmx-es-mala-autoridades-piden-evitar-hacer-actividades-fisicas-al-aire-libre/)
- RMCAB (Bogotá, SDA since 1997) measures PM2.5 and PM10. Data can be downloaded from the SDA open-data page; an Alcaldía analysis used 12 fixed stations. Ten-minute averages are stored — [Bogotá.gov.co](https://bogota.gov.co/mi-ciudad/ambiente/como-se-comporta-la-calidad-del-aire-en-bogota), [Frontiers 2020](https://frontiersin.org/journals/environmental-science/articles/10.3389/fenvs.2020.00065/text)
- Lima: SENAMHI runs REMCA. MINAM/SINIA bulletins report daily PM2.5 by station; no public hourly bulk download was found — [SINIA bulletin](https://sinia.minam.gob.pe/documentos/boletin-vigilancia-calidad-aire-area-metropolitana-lima-callao)
- CETESB QUALAR is a public tool to "consultar, analisar e baixar" data, with hourly MP2.5 per station — [UNICAMP abstract](https://prp.unicamp.br/inscricao-congresso/resumos/2025P24122A40468O440.pdf)

### Inferences
- Mexico City and Guadalajara are the easiest Latin American additions: OpenAQ shows 14 and 11 reference IDs spanning 2022–2024, and SIMAT's annual files cover the gaps. Monterrey (25.7 N) is outside the tropic.
- Lima: OpenAQ's 10 spanning IDs may be enough without a SENAMHI request. Lima's coastal desert climate is tropical in latitude but not in humidity — note this if the arm is meant to be "humid tropics".
- Bogotá (4.7 N, 2,600 m) is tropical but high-altitude and already in the project (N=10 panel). Extending it to 2026 needs the RMCAB portal.
- São Paulo is 0.1° outside the tropic. Include it only if the definition is relaxed.

### Gaps
- The current RMCAB download URL and the SIMAT file format for 2024–2026 were not verified.
- SENAMHI hourly access route: unverified, probably by request.
- Rio (MonitorAr, data.rio) pre-2025 history was not checked.
- Guadalajara's native network (SIMAJ) access was not checked.

## Other tropical reference networks (census-derived, not web-verified)

### Takeaway
Hong Kong EPD (about 14–18 stations, hourly PM2.5 since 2012) and Taiwan MOENV Kaohsiung (16 reference, 22.6 N) are high-quality reference networks inside the tropic, though subtropical in climate.

### Cited Findings
- EPD began hourly PM2.5 reporting in March 2012 from 11 general and 3 roadside stations. In 2012 it did not archive past concentrations on its website; data.gov.hk holds past AQHI only — [HK GovNews 2012](https://www.info.gov.hk/gia/general/201203/08/P201203080162_print.htm), [data.gov.hk](https://data.gov.hk/en-data/dataset/hk-epd-airteam-past-record-of-air-quality-health-index-en/resource/3ff4b282-2365-4d32-8857-0885e93475aa)

### Inferences
- OpenAQ's 13 spanning Hong Kong IDs are probably the easiest route. EPD's own pollutant archive is unverified.

### Gaps
- The Taiwan MOENV historical download route was not verified.

## Feasibility summary (for the report writer)

| tier | city (lat) | network | ref stations (evidence) | period gap risk | route | feasibility |
|---|---|---|---|---|---|---|
| A | Bangkok (13.8) | Air4Thai/PCD | 65 spanning (census) | low | OpenAQ S3 | **High** (check already in panel) |
| A | Guangzhou (23.1), Shenzhen (22.5), Nanning (22.8), Dongguan (23.0), Huizhou (22.9), Foshan (23.0) | CNEMC | 21/16/11/9/8/8 (project census) | low, 2022-01 → 2026-05 | existing CNEMC pull | **High** (check why not in frame) |
| A | Mexico City (19.4) | SIMAT RAMA | 28 active, 14 spanning; 29–34 official | low | OpenAQ + SIMAT annual files | **High** |
| A | Guadalajara (20.7) | Jalisco SIMAJ | 16 active, 11 spanning | low | OpenAQ | High |
| A | Medellín (6.2) | SIATA | 17 active, 14 spanning | low | already held | High (existing) |
| A | Lima (−12.1) | SENAMHI REMCA | 15 active, 10 spanning | medium | OpenAQ (+SENAMHI request) | High–Medium |
| A | Hong Kong (22.3), Kaohsiung (22.6) | EPD, MOENV | 14/13 active | low | OpenAQ | High (subtropical) |
| B | Ahmedabad (23.0), Hyderabad (17.4) | CPCB CAAQMS | 12 and 10 spanning | medium | OpenAQ + CCR scrape | Medium–High |
| B | Mumbai (19.1), Kolkata (22.6), Bengaluru (13.0), Chennai (13.1), Pune (18.5) | CPCB/MPCB/IITM | 37/14/12/9/15 active, 4–16 spanning | **high** (ID re-issue ≈2022→2025) | CCR portal scrape | Medium (labour-intensive) |
| C | Hanoi (21.0) | Hanoi DoNRE | 35 active, 2024+ only | high pre-2024 | OpenAQ 2024+; moitruongthudo.vn | Medium (short record) |
| C | Rio de Janeiro (−22.9) | MonitorAr | 26, 2025+ only on OpenAQ | high | data.rio (unverified) | Low–Medium |
| C | Bogotá (4.7) | RMCAB | ~12–20; OpenAQ ends 2022 | high on OpenAQ | SDA portal | Medium |
| C | Jakarta (−6.2) | DLH SPKU | 5 (2023) → 12 (2024) | high | Satu Data / portal | Low–Medium |
| D (LCS) | Kampala (0.3), Accra (5.6), Lagos (6.5), Manila (14.6), Singapore (1.4), Kuala Lumpur (3.1) | AirQo / PurpleAir / Clarity | 1–2 ref; 39/77/65/70/52/11 LCS | — | AirQo API (token) / OpenAQ | Low as reference; usable only as a separately reported, calibrated LCS arm |
