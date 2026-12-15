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

## Results (checked 2026-12-15; two web checkers, key items re-checked here)

| ID | verdict | current status |
|---|---|---|
| **S1** | **caveat** | The CEA Kandy feed is **silent since 2026-11-30 08:00 local** (re-checked: WAQI's last-update stamp gives 2026-11-30). November also had an 11-day gap (8–18 Nov). The 2021–22 gap is documented only in CEA's email. **This is a risk for the 2027 prospective test, whose truth is this feed.** |
| S2 | outdated | CEA now also runs a low-cost "AirShare" network of 10 sites, none in Kandy: Chilaw, Akkaraipattu, Nilaveli, Ratnapura, Anuradhapura, Mannar, Kilinochchi, Ella, Mullaitivu, Jaffna; installed Nov 2024 → Jan 2026. Kandy and Battaramulla are the two regulatory sites. |
| **S3** | **partly wrong** | The API still works at `aq.nbro.gov.lk`: **16 stations, not 19** (re-checked). None in Kandy; Nuwara Eliya and Dambulla are the nearest. The API has not moved to `nbri.gov.lk`. |
| S4 | **new lead** | WAQI lists an NBRO Kandy unit "nea8000041" near the Temple of the Tooth (7.2939, 80.6414), last update 2026-12-09. It is not in the NBRO API. **This may be the Nirmani 2025 site and a second Kandy record: ask NBRO.** |
| S5 | unconfirmed | Torrington Park appears in no current listing; probably defunct. |
| **S6** | **wrong** | The US State Department stopped publishing embassy data in **March 2025**. The Colombo station's last public value was 2025-02-26. The V5 label's reference has no public data after Feb 2025, so a refit cannot extend it. |
| S7 | not checked externally | The author's 2026-10-26 check stands. |
| **S8** | **outdated** | WAQI lists two Kandy entries (the CEA station and NBRO nea8000041); neither was live on 2026-12-15. |
| S9 | not verified | The PurpleAir API needs the key; check the map in a browser. |
| S10 | not checked | The KOALA status needs the authors. |
| S11 | true | IQAir: 45 stations from 7 contributors; CEA 11, none in Kandy. |
| S12 | unknown | The Department of Meteorology sells data on request (no price list). Its synoptic data may be 3-hourly, not hourly. |
| S13 | appears true | The 2008 gazette is still cited; no revision found. |
| S14 | holds | Neither TomTom nor HERE has traffic flow for Sri Lanka. |
| S15 | holds, later | ERA6: first decades towards the end of 2027, four decades by early 2028. |
| **S16** | **outdated** | GEOS-CF v1 on Earth Engine ends 2026-01-02. v2 runs 2025-08-04 → present, about 2 days behind, not 2–3 months (gotcha #30 latency is v1-era). |
| S17 | holds | CAMS EAC4 now runs through Dec 2025 (posted 2026-06-24). |
| S18 | holds | V6.GL.03 is the latest van Donkelaar version. |
| S19 | holds | GHAP daily 1 km: 2017–2022 on the GEE catalog. A Zenodo V2 record (2026-08-17) has annual 2000–2022 only. |
| S20 | **new** | INSAT-3DS has an operational AOD product (`3SIMG_L2G_AOD`, 0.1°). The "six slots" claim is unsourced. |
| **S21** | **outdated** | Terra ended 2026-12-01. Aqua is expected to shut down late 2026 / early 2027, not autumn 2027. VIIRS MAIAC (VNP19A2 / VJ119A2, 750 m) exists. Suomi-NPP delivery ended 2026-11-01; NOAA-20/21 continue. |
| S22 | not released | EGU26-9786 has an abstract only. |
| **S23** | **one finding** | 9 OSF registrations are public. **`g6hqb` returns 401 (re-checked): not publicly readable.** Check its privacy or embargo setting. |
| **S24** | **closed** | Zenodo DOI exists: v1.1.0 `10.5281/zenodo.21901178`, concept `10.5281/zenodo.21901177` (re-checked). Add the badge and the `doi:` field. |
| S25 | holds | Both webapps return HTTP 200. |
| S26 | holds | OpenAQ S3 is public and unsigned; the v3 radius is still capped at 25 km. |
