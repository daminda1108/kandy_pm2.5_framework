# Status and availability claims to verify (2026-12-15)

These are claims about **what exists, what still works and what is accessible**, gathered from CONTEXT.md, CLAUDE.md,
PROJECT.md and the project memory. They are not scientific claims, but they shape every plan. Each needs a current
(December 2026) check.

## A. Sri Lankan monitoring and data holders

| ID | claim as recorded | where |
|---|---|---|
| S1 | CEA Kandy AAQMS (Bogambara) is operating; public data at `aq.cea.lk`; record 2019 → 2026; gap 2021-07 → 2022-10 "no funds to operate"; no PM2.5 2023-08 → 2024-09; live feed since 2025-09; API needs a CEA-API-KEY by registration | CONTEXT §11, ledger F.130/F.131 |
| S2 | CEA has only two automatic stations (Battaramulla, Kandy); WHO-donated low-cost units were on test in 2023 | fact-check 2026-12-15 |
| S3 | NBRO live API `aq.nbro.gov.lk/api/sensors`: 19 stations, **no Kandy station**; NBRO domain moved to `nbri.gov.lk` | memory, CONTEXT §11 |
| S4 | NBRO operated a Kandy PM2.5 site in 2021–22 (Nirmani 2025) | ledger F.65/F.128 |
| S5 | Torrington Park (Colombo) BAM-1020 is **defunct** | CONTEXT §11, PROJECT.md |
| S6 | The US Embassy Colombo BAM (AirNow/StateAir) is still operating and on OpenAQ (7802/8054) | label source |
| S7 | A University of Peradeniya island-wide microsensor network **does not exist** (author checked 2026-10-26) | CONTEXT §11 |
| S8 | No public sensor for Kandy on OpenAQ, PurpleAir, Sensor.Community or **WAQI** (7-venue audit 2026-06-12) | memory |
| S9 | The FECT PurpleAir sensors (Akurana 12451, Hantana 33495) are still reporting | data |
| S10 | KOALA units (QUT/NIFS/UoP): 8 in Kandy in 2019, 3 sited in 2020; current status unknown | memory |
| S11 | IQAir lists Sri Lankan town stations (used for the 2024–26 timing fix, F.165) | ledger |
| S12 | Department of Meteorology hourly data (Katugastota) obtainable; cost and route unknown | plans |
| S13 | Sri Lanka's ambient PM2.5 standard is the 2008 gazette (25 annual / 50 24-h); no later revision | K10 |

## B. Data services, products and our own public records

| ID | claim as recorded | where |
|---|---|---|
| S14 | TomTom has **zero traffic-flow coverage** for Sri Lanka | CLAUDE.md |
| S15 | ERA6 unusable until 2027 | CLAUDE.md |
| S16 | GEOS-CF on Earth Engine lags ~2–3 months; v2 on Earth Engine from 2025-08-04 | gotcha #30 |
| S17 | CAMS EAC4 covers 2003–2025, updated twice a year with a 4–6 month delay | data scan |
| S18 | van Donkelaar V6.GL.03 (1998–2024) is current; V6.GL.02.04 retired | data scan |
| S19 | GHAP daily 1 km available to which year | U7 |
| S20 | INSAT-3D AOD (MOSDAC) only in six operational slots (11:30–14:00 local); INSAT-3DS status | memory |
| S21 | MODIS Aqua end of science operations (~autumn 2027); VIIRS successor AOD at 1 km? | fact-check |
| S22 | EGU26-9786 (1 km daily PM2.5 for Sri Lanka): released dataset? | Paper 1 to-do |
| S23 | Our OSF registrations exist and are public: ueyfr, b379r, jea58, mhgna, 2jyfg, z89kt, 6udm3, ad3py, g6hqb, 4qs9c | ledger |
| S24 | Our Zenodo DOI for release v1.1.0 not yet indexed | CLAUDE.md deferred table |
| S25 | Webapps live: daminda1108.github.io/kandy-pm25-explorer and /medellin-pm25 | CLAUDE.md |
| S26 | OpenAQ S3 archive public, unsigned; v3 `/locations` radius capped at 25 km | gotchas #35/#36 |
