# Paper 1 v2: loaders, freshness ledger, siting rule (2026-12-23)

Closes the three code items that `p1v2-spec` was waiting for (plan 12.2). Nothing is tagged or frozen. The real panel has
not been built. A test build ran on Bogota and New South Wales only, both already scored.

## 1. Loaders (`scripts/p1v2_loaders.py`)

| feed | sites with data | clock | status |
|---|---|---|---|
| AQS (US) | 1,484 | GMT, hour beginning (AQS convention) | on; replaces the OpenAQ AirNow copy in US, PR, VI, GU |
| EEA | 1,890 | fixed UTC+1, hour ending; checked | on; replaces the OpenAQ copy |
| MonitorAr (Brazil) | 132 | local, no DST; checked for Rio only | on; only CETESB and Rio are allow-listed |
| NSW | 49 | UTC+10; hour ending from the file, standard time all year assumed | on |
| RMCAB (Bogota) | 19 | UTC-5, hour ending (from the 24:00 stamps) | on |
| SIMAT (Mexico City) | 19 | UTC-6 assumed; OpenAQ disagrees by 1 h in most quarters | **off**; only 2023-24 data, so no site can qualify |

- **The OpenAQ copy of EEA data is one hour late** from about April 2024 in DE, ES, FR and NL, by 2025 in BE, and at
  mixed dates elsewhere. The proxy panel of 2026-12-17 used that copy, so its European days are cut one hour off there.
- 181 of 2,501 EEA sampling points have no coordinates in either EEA list and are left out (mostly ES and AT).
- SIATA Medellin (one year on disk) cannot meet the 50 % valid-day rule, so no reader was written.

## 2. City unit

`build` now uses the frozen unit, GHS-UCDB R2024A + 2 km, instead of the GHS-SMOD stand-in.

Upper bound from metadata and hours on record, before quality control: **177 cities in 26 networks, 74 after the cap of 6**.
**13 of these cities have no driver downloads yet**, because the download list came from the OpenAQ census: Bogota, Sydney,
Newcastle, Prague, Brno, Frankfurt, Wiesbaden/Mainz, San Diego, Algeciras area, Haarlem area, Shizuoka, Chengdu, Zibo.
Without them the networks CO-RMCAB and EEA|CZ drop out.

## 3. Freshness ledger (`scripts/p1v2_ledger.py`)

It places every stored PM2.5 statistic on the map and matches cities within 30 km. JSON, text and pickle files are not read.
Control: of 285 cities the older ledger called analysed, 278 are found; the other 7 were downloaded but no table holds a
statistic for them. Nine IDs stay unresolved: four had no qualifying days, five are Chinese cities (CNEMC is forced to D anyway).

| networks | status |
|---|---|
| 22 | hold a scored city, forced to discovery |
| EEA Finland, Greece, Slovakia | untouched, 1 city each |
| AQS | 2 of 11 cities scored (18 %), usable under the 20 % fallback, 9 cities |

**4 networks and 12 cities are fresh. Branch A needs at least 8 networks and 25 cities, so Branch B applies: the 2027
prospective year is the confirmatory test.** The final count is made at the panel freeze; reaching 8 networks is unlikely
without new networks.

The proxy panel also stored a mean PM2.5 per site. Plan 12.1 read literally counts that as scored; plan 12.2 allows quality
control. The network result is the same either way. The builder no longer writes these means.

## 4. Siting rule D6 (`scripts/p1v2_siting.py`)

Declared class first (EEA type; AQS near-road or microscale = traffic, source-oriented objective = industrial), then the
derived class from OSM roads, OSM industrial land and power plants. On the 659 sites with both, agreement is moderate:
kappa **0.42** (AQS) and **0.44** (EEA). The derived rule misses 45 of 124 declared EEA traffic sites, and calls 58 of 243
AQS background sites industrial.

## 5. For the author before the spec tag

1. The AQS class uses near-road network, scale and objective. The plan says "location setting and scale", but location
   setting only separates urban, suburban and rural.
2. The derived rule counts combustion plants only. The plan says any plant of 100 MW or more.
3. The derived thresholds: keep them, or tune once against the declared labels (plan 10.6 allows it before the freeze).
4. The 30 km match distance of the ledger is new; the plan gives none.

## 6. The 13 added cities (2026-12-23)

They are a separate download set, `add13` (`scripts/p1v2_add_centres.py`), because a finished weather file holds every
city for one time block: a city added to the main list later would be missing from finished blocks without any error.
Outputs go to `drivers/ucdb_add13/` and `static/*/ucdb_add13/`; the panel build must read both `ucdb` and `ucdb_add13`.
The nightly `p1v2_fetch2.py all` run includes the set (item `supplement`). Main list and pending Earth Engine units are
unchanged. Keep the WorldPop country GeoTIFFs until `worldpop_clip` has
finished for both sets.

## 7. ERA5 pressure levels and GFAS: global bands instead of regional boxes (2026-12-23)

After four nights 9 of 476 ERA5 pressure-level and 5 of 136 GFAS requests had arrived. The CDS queues each request about
10 h and accepts about three per user for that dataset (about 3 per day); the ADS rejected all of the last 60 GFAS
submissions ("maximum number queued requests for this dataset ... request data sequentially"). Both items now ask for one
band, 48 S to 70 N, all longitudes: 14 ERA5 requests on a **1-degree** grid (was 0.25) and 7 GFAS requests at the native
0.1 degree, submitted three and one at a time. Files go to `raw/era5_pl_global/` and `raw/gfas_global/`; the earlier box
files stay on disk but are not used. The 1-degree grid is a choice to confirm at the spec tag.
