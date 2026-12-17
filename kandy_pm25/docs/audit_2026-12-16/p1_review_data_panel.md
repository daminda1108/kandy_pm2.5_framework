# Paper 1, data and panel review (hostile data-quality referee, 2026-12-17)

**Scope.** This review covers the data behind "what a monitoring station is worth": the 86-city full-network frame
(`ladder_v2_confirm.union` on `fullnet/mirror_full`, scored in F.174/F.181) and the frozen fresh panel for the
station-count confirmation (`paper1_curve/fresh_panel_*.csv`). It does not review the estimator; that is in
`audit_1_station_worth.md`. Everything here was computed read-only from local files, with no downloads.

**Scripts and outputs (not in the repo).** All in
`C:\Users\levi08\AppData\Local\Temp\claude\s\247379704668\scratchpad\p1_data\`:
- `inv_openaq.py`: an inventory of the 1,941 OpenAQ stations, with raw-unit QC from `openaq_archive/units`, hourly
  QC from `fullnet/full`, and every within-city pair;
- `inv_cnemc.py`: the same for the 252 CNEMC stations;
- `panel86_rules.py`, `sens.py`, `var_cal.py`: the rule cascade and its sensitivities;
- `census_feasibility.py`: metadata-only supply checks against the global OpenAQ census.

Tables are in `out/`, chiefly `stations_all.csv`, `pairs_oaq.csv`, `city_unit.csv`, `rules_sensitivity.csv` and
`census_feasibility.csv`.

## 0. Verdict

The data defects in audit 1 (D4–D6, D8) are **confirmed, and two of them are larger than stated**:
- The "city" is a by-product of single-link chaining.
- Network-level effective N is about 8.5, not 86.

Two of the audit's proposed remedies are **wrong as written**:
- The correlation-based de-duplication rule would merge hundreds of genuinely distinct reference sites.
- The "flat line" diagnostic is meaningless for networks that report integers.

Some of the suspected defects turned out **not** to be defects:
- The Medellín timezone anomaly.
- Colombo-style 30-minute double reporting.
- Unit errors.

**Feasibility.** With the rules below, the **local data supports a reference-only panel of 33 cities in 13 networks,
which is 6.3 effective networks after a per-network cap.** That is too few for a cross-network claim. The global census
says that one night-window download would raise this to roughly 80 cities in about 19 networks, and to 10–13
effective networks.

## 1. What the "city" unit really is

**How stations were grouped:**
- **Discovery.** `panel_expansion_census.cluster()` runs DBSCAN with `eps = 25 km` and `min_samples = 1` per country.
  That is single linkage, so chains of stations 25 km apart merge without limit. The census step did compute a
  "medoid + 25 km trim" (`panel_expansion_census.py:296`). But the full-network arm (`openaq_archive.a_cities`)
  takes **every** member of the untrimmed DBSCAN cluster (`cl[cl.cluster == c]`), up to 40 ranked by record
  *span*. The trim never reached the scored frame.
- **Confirmation.** `confirmation_panel.py` uses single linkage at 25 km, with the same chaining.
- **CNEMC.** CNEMC cities are the prefecture-level `area` field. Chongqing (`city314`) is 48 stations across
  **412 km**, and Tianjin is 136 km. "City" here means an administrative unit, not an urban area.

**Measured on the 86 cities** (2,193 stations; `out/city_unit.csv`):

| quantity | median | p90 | max | count |
|---|---|---|---|---|
| network diameter (max pairwise, km) | 61 | 141 | 500 (`oaq_JP_0`) | 57 cities > 50 km; 19 > 100 km |
| median pairwise distance (km) | 17 | 45 | 188 (`oaq_KR_1`) | |
| share of a city's stations inside the GHSL urban-centre proxy* | 0.65 | 0.97 | | 24 cities < 0.5; `oaq_JP_3` 0.00, `oaq_KR_1` 0.03, `2328` (US) 0.03 |

\* There is no local polygon. The proxy is the convex hull of the city's 40 GHSL-SMOD class-30 sample points
(`geo_grid/*_pts.csv`), buffered by 2 km. Its urban-centre level is 30 for 83 of 86 cities; for 3 it is 23 or 21, so
those have no urban centre.

**Further findings:**
- **Cross-border groups: none.** Clustering is within country, and 0 of 86 cities span two ISO codes.
- **Mixed networks: common.** 54 of 86 cities combine at least two provider networks, for example EEA with
  AirGradient, or AirNow with Clarity.
- **Static geography is computed for a different object.** It comes from one urban-centre patch (`--geo grid`),
  while the target is the mean over a 60–500 km cluster. In the five largest clusters (JP_0, JP_3, KR_1, the US
  `2328`, TW_8), at most 3 of 40 stations lie inside the patch whose geography describes the city.
- **Diameter barely matters for the result.** Its association with the one-station gain is weak (Spearman `null1`
  vs diameter +0.22; vs urban-centre share −0.18). It is a validity defect more than a bias in the headline. The
  estimand, though, is not a city's.

**The country labels are still broken, including in the frozen fresh panel.** Discovery uses names and confirmation
uses ISO codes, giving 51 labels for 45 countries, as audit D4 found. `paper1_curve/fresh_panel_ref.csv` repeats it:
"United States" (14 cities) vs "US" (2), and "Japan" (2) vs "JP" (1). Any cluster bootstrap on that panel splits
the US and Japan.

## 2. Instrument classes

- **How a class is assigned.** It comes only from OpenAQ's `is_monitor`.
  - Against the census, `is_monitor` matches the provider in every one of the 1,941 OpenAQ stations (0 mismatches).
  - Every `is_monitor = False` station is a known low-cost provider: AirGradient 434, Clarity 208, AirQo 27,
    Data354 21, senstate 21, IQAir 20, Hawanama 19, Miri Africa 8, Aurassure 1.
  - **PurpleAir and Sensor.Community do not appear.** They are not federated in the OpenAQ v3 census used here.
  - **CNEMC is all reference by construction.**
  - **The `provider` column is NaN in every `fullnet/full` parquet.** I recovered it from `locations_flat.csv`
    (provider found for 1,939 of 1,941 stations).
- **Counts in the 86-city frame.** There are 1,433 reference and **760 low-cost** stations.
  - The 48 "mixed" cities include **25 with a low-cost majority**.
  - Deep-tropical cities: 8 of 12 are dominated by low-cost providers (AirGradient 4, Clarity 2, AirQo 1,
    Data354 1).
  - So the "deep-tropical" family estimate is mostly a statement about uncalibrated AirGradient/Clarity networks.
- **Calibration: none.** `ladder_v2_fullnet.hourly` applies no correction. AirGradient and Clarity values enter raw.
- **Can the low-cost sensors be calibrated locally?** Only 31 of the 760 sit within 1 km of a reference station in
  the same city, and only 3 within 100 m. In just 12 cities does a low-cost/reference pair within 1 km correlate at
  r ≥ 0.8 on ≥ 60 days. Per-sensor collocation calibration is not possible for most of the panel.

## 3. Duplicates

Within-city pairs: 31,075 (`out/pairs_oaq.csv`, `out/pairs_cnemc.csv`). The daily r uses days with ≥ 18 h.

| rule | pairs | cities | ref–ref | LCS–LCS | ref–LCS |
|---|---|---|---|---|---|
| < 100 m apart | 101 | 26 | 23 | 73 | 5 |
| …of which identical coordinates | 56 | | | | |
| …of which daily r ≥ 0.9 | 57 | | | | |
| < 1 km apart | 480 | 63 | 105 | 337 | 38 |
| daily r ≥ 0.99, n ≥ 60 | 321 | 41 | 91 | 230 | 0 |
| r ≥ 0.98, \|bias\| < 5 %, n ≥ 60 (audit D5 secondary rule) | 487 | 49 | **238** | 248 | 1 |

**Reading:**
- **Collocation is real, mostly low-cost.** Typically several AirGradient units sit at one address (`oaq_AM_14` has
  13 such pairs).
- **Pairs at r ≥ 0.99 are mostly distinct sites, not duplicate feeds.** Their median separation is **2.2 km**
  (p10 0.25 km, p90 7.6 km).
  - Regionally coherent PM2.5 makes r ≥ 0.98 normal between reference sites kilometres apart (CNEMC median r 0.97).
  - **The audit's secondary rule (r ≥ 0.98, |bias| < 5 %) without a distance guard would merge 238 reference
    pairs**, which removes real spatial sampling.
  - Applying it to the 86 cities cut the merged site count enough to drop 9 more cities, CNEMC above all. I
    replaced it with a 1 km guard (YAML below).
- **Colombo-type 30-minute double reporting: not present.** Per-(sensor, hour) duplicates occur only at 347 stations
  whose providers genuinely report sub-hourly:
  - CPCB: 15-minute stamps, about 81 rows a day;
  - Clarity: minute-scale stamps;
  - senstate: 1-minute;
  - Hanoi and OEFA: 5-minute.

  `hourly()` averages them within the floored hour, so hour counts are not inflated. AirNow (3) and StateAir stamp
  once an hour at :30, with no duplicates.
- **CNEMC.**
  - **34.6–35.4 % duplicate station-hours in every city.** All are exact duplicates (same value).
  - The frozen `stations_cnemc` counts rows, not hours, so a duplicated hour counts twice towards the 18-hour rule.
    The effect is small: 0.9–3.0 % of the station-days that pass the frozen rule fail after de-duplication.
  - One CNEMC pair lies < 100 m apart.

## 4. Quality control

**Units.** All 1,941 OpenAQ stations report µg/m³ (raw `units` column). No ppb or mg/m³ series was found. 30 station means lie outside [⅓, 3] × their city median; 24 of them are
low-cost, 15 AirGradient. None shows a ×1000 or ppb-type factor; they look like siting or sensor faults. **Unit
errors: not found.**

**Zeros, negatives and sentinels.** In raw archive values, share of hourly records per station:

| flag | median | p90 | stations > 1 % | stations > 10 % |
|---|---|---|---|---|
| ≤ 0 | 0.19 % | 8.3 % | 626 | 152 |
| = 0 | 0.03 % | 4.2 % | 468 | 98 |
| < 0 | 0 | 1.2 % | 208 (ref 17.6 % of ref stations) | 44 |
| ≥ 1000 | 0 | 0 | 66 | 15 |

- **Dropping all values ≤ 0 (the frozen `(0, 1000)` filter) is a biased filter** at clean reference sites.
  - It removes more than 5 % of hours at 313 stations: EEA 114, AirGradient 82, AirNow 45.
  - Near-zero and slightly negative values from BAM/FEM instruments are legitimate below detection.
  - Dropping them raises the daily mean on clean days and costs completeness.
- **Values ≥ 1000 are mostly sentinels.**
  - Korean stations carry `9999` in 9–16 % of rows. These are removed, so completeness falls.
  - Medellín uses `−9999`.
  - At Clarity Almaty (`1504`), 74 % of one sensor's rows are ≥ 1000, and values of 500–999 pass the filter (p99 884).
- **Spikes** (> 5 × the 25-hour running median and more than 50 above it) affect > 1 % of hours at 40 stations,
  mostly low-cost.

**Flat lines.**
- The 8-hour identical-run statistic flagged 102 stations above 10 % of hours, but **this is resolution, not
  failure**. UK AURN/EEA-UK, Korea and Chile SINCA report integers (integer share 1.00 in the units checked). At
  2–10 µg/m³, eight identical integers in a row is ordinary.
- Runs of 72 h or more are the useful flag: 31 OpenAQ stations, including Chile SINCA 388 with 111 h, and CNEMC up to
  169 h. The median CNEMC station's longest run is 27.5 h.
- A flat-line rule must depend on resolution (YAML).

**Timestamps.**
- **The Medellín offset anomaly is not an error.** The archive stamps all Medellín records from 2018-11 to 2023-03
  with `−01:00`, instead of Bogotá's `−05:00`, at 19 stations. Checked by diurnal phase: the wall-clock peak is
  13:00 in the −01:00 period and 09:00 in the −05:00 period, so the UTC instants are correct. The UTC conversion in
  `hourly()` is right; only a wall-clock reader would be wrong.
- **About 6 low-cost stations** (AirGradient Dakar/Dublin/Netherlands, Clarity US) carry mixed offsets that disagree
  with the IANA zone. They are unverified and should be excluded or phase-checked.
- **CNEMC: the stored clock is China Standard Time, labelled UTC.** Confirmed independently: ozone peaks at stored
  hour 15–16 in all 12 cities, where a true UTC clock would show about 07. The frozen full-frame runs therefore use
  the local day for CNEMC against UTC-day drivers, an 8-hour misalignment.
- **The day boundary is the UTC day everywhere.**
  - 47 of 86 cities are ≥ 5 h from UTC and 24 are ≥ 8 h, so for those cities the "daily mean" is not the local
    (regulatory) day.
  - This is internally consistent with the UTC-day drivers, but not with how agencies report daily means.
  - A rebuilt panel should use local-day means, with drivers aggregated on the same local day.

**The 18-hour completeness rule.**
- **20.5 % of station-days that have any data fail ≥ 18 h** (reference 18.4 %, low-cost 25.2 %); ≥ 12 h halves the
  loss (10.4 %).
- The median reference station has data on 84 % of window days but complete days on only **59 %**. For low-cost
  stations the figures are 49 % and 36 %.
- Much of the "uptime" moderator in F.181 is therefore the completeness rule acting on sentinel- and zero-thinned
  hours, not instrument downtime.

## 5. CNEMC cleaning (12 frame cities)

| | value |
|---|---|
| duplicate station-hours | 34.6–35.4 % per city, all exact duplicates |
| clock | CST stored as UTC (ozone peak at stored hour 15–16) |
| values ≤ 0 or ≥ 1000 | 0 (pre-filtered upstream) |
| station-days passing the frozen ≥ 18 h but failing after clean | 0.9–3.0 % |
| uptime18 (clean) | 0.64 (`city251` Shijiazhuang) to 0.97 (`city123` Guangzhou) |
| diameter | 55–136 km; Chongqing 412 km |
| record | 2021-12-31 → 2026-05-22 for all 12 |

- `ladder_v2_review._install_clean_cnemc` implements the right fix (Asia/Shanghai → UTC, de-duplicate), but only
  behind `--clean`. The `review_kfix`/`p1decomp` runs did not use it, as audit D5 found.
- **Naming (gotcha #47).** The 12 frame cities are province-level municipalities and provincial capitals, so the
  Jincheng/Datong mislabel does not occur here. The rule is still unsafe:
  - `paper1_curve_panel.py` selects CNEMC members by `area == city name`;
  - prefecture `area` values include autonomous prefectures (`凉山彝族自治州`) and whole municipalities;
  - 7 of the 63 fresh CNEMC cities exceed 60 km in diameter, with a maximum of 142 km.

  **Select CNEMC members by station coordinates inside the urban-centre polygon, never by `area`.**
- **Supply.** The local national archive (`cnemc_panel/raw`, 53 monthly files 2022-01 → 2026-05) together with the
  station catalogue (1,995 stations, 351 areas) gives **64 prefectures with ≥ 8 merged core sites inside 50 km**
  (36 with ≥ 10). CNEMC alone could fill any cap. **No download is needed for China.**

## 6. Panel composition and effective sample size

- **Countries.** 45 ISO countries; 30 of them contribute one city. China 12, India 5, Japan/Thailand/Pakistan/US 4
  each.
- **Kish effective number of clusters**, with each city weighted once:

  | clustering | effective clusters |
  |---|---|
  | country | **22.8** |
  | dominant network | **8.5** |

  Dominant-network counts: EEA/EU-national 19, AirGradient 15, CNEMC 12, AirNow 7, Clarity 5, CPCB 5, Japan MoE 4,
  Australian states 3.
- **Climate bands.** Temperate 45, subtropical 16, tropical 13, deep tropical 12.
- **Families × band.** CNEMC is all extra-tropical except 2 tropical cities. Deep-tropical cities are 9 mixed and
  3 reference.
- **The frozen fresh panel (`paper1_curve`, ref grade):**
  - 93 cities, of which **63 (68 %) are CNEMC**;
  - 12 clusters;
  - only 3 cities are tropical or deep-tropical;
  - country labels mixed (§1);
  - no de-duplication;
  - no urban-centre membership;
  - OpenAQ members within 25 km of a candidate centre, so the OpenAQ diameter is ≤ 50 km by construction, which is
    fine;
  - members ranked by record span (`A_MAX` 40).

  As registered it would be a CNEMC study with a US appendix.

## 7. Coverage by network

Each station's share of the city window with a complete (≥ 18 h) day (`out/stations_all.csv`):

| network | stations | cities | uptime18 median | p25 | uptime12 median |
|---|---|---|---|---|---|
| AirGradient (LCS) | 434 | 50 | 0.40 | 0.25 | 0.44 |
| EEA / EU national | 413 | 24 | 0.56 | 0.33 | 0.63 |
| CNEMC | 252 | 12 | 0.97 | 0.83 | 0.99 |
| Clarity (LCS) | 208 | 16 | 0.33 | 0.24 | 0.50 |
| AirNow | 129 | 19 | 0.88 | 0.70 | 0.95 |
| Japan MoE | 129 | 4 | 0.94 | 0.88 | 0.97 |
| CPCB | 111 | 5 | 0.49 | 0.45 | 0.53 |
| Air4Thai | 47 | 4 | 0.66 | 0.57 | 0.75 |
| Australian states | 44 | 3 | 0.48 | 0.41 | 0.55 |
| Sinaica Mexico | 41 | 2 | 0.29 | 0.11 | 0.30 |
| Korea MoE | 40 | 1 | 0.92 | 0.89 | 0.97 |
| Rio City Hall | 33 | 1 | 0.27 | 0.20 | 0.29 |
| Hanoi | 36 | 1 | 0.12 | 0.01 | 0.13 |

**Low coverage is partly real and partly an artefact.**
- Window effects: the window is the whole city frame span (2–4 years), so a station commissioned late reads as low
  uptime.
- Sentinel thinning: Korea, Medellín.
- Zero thinning: EEA, AirNow.
- The 18-hour rule.
- Clarity is the clearest artefact case: 0.33 at ≥ 18 h becomes 0.50 at ≥ 12 h.

CNEMC's 0.97 against "mixed" 0.4–0.6 is the coverage contrast behind the family contrast (audit D8).

## 8. Rebuilt-panel rules, and their feasibility on the local data

**The cascade.** Rules are applied in order to the 86 cities' own stations (`sens.py`), counting cities that keep at
least 8 sites, with completeness ≥ 18 h on ≥ 30 % of window days:

| step | stations kept | cities with ≥ 8 |
|---|---|---|
| all stations | 2,193 | 86 |
| R1 reference only | 1,433 | 62 |
| R2 inside GHSL urban centre (proxy) | 740 | 42 |
| R3 merge < 100 m; same feed (r ≥ 0.98, \|bias\| < 5 %, ≥ 60 d, < 1 km) | 728 | 42 |
| R4 QC (runs ≥ 72 h, spikes > 1 %, level outside [⅓, 3] × city median) | 701 | 41 |
| R5 completeness (≥ 30 % of window days at ≥ 18 h) | 570 | 33 |
| R6 diameter ≤ 50 km | 569 | **33** |
| R7 cap 10 per network | | **32 cities, 13 networks, Kish 6.3** |

**Survivors (reference variant):**
- CNEMC 11;
- CPCB 5;
- EEA 4 (Austria, Germany ×2, Norway);
- Australian states 3;
- Japan MoE 2;
- one each from Air4Thai, Rio, Sinaica Mexico, Medellín, Hong Kong EPD, AirNow (Canada), UK, Serbia.

That is 15 ISO countries. By band: temperate 14, subtropical 9, tropical 8, deep tropical 2.

**Sensitivity of the cascade** (`out/rules_sensitivity.csv`):

| variant | completeness | min uptime | cities | networks |
|---|---|---|---|---|
| reference | ≥ 18 h | 0.5 | 27 | 11 |
| reference | ≥ 12 h | 0.5 | 30 | 11 |
| reference | ≥ 18 h | 0.3 | **33** | 13 |
| reference | ≥ 12 h | 0.2 | 38 | 15 |
| reference, diameter ≤ 30 km | ≥ 18 h | 0.3 | 31 | 13 |
| reference + **checkable** LCS* | ≥ 18 h | 0.3 | 36 | 13 |
| reference + all LCS (uncalibrated) | ≥ 18 h | 0.3 | 51 | 18 |

\* Low-cost sensors are admitted only in the 12 cities with a low-cost/reference collocation pair (< 1 km, r ≥ 0.8,
≥ 60 d).

**What the local data can and cannot carry.** It supports a reference-only primary of about 33 cities. But two
families supply half of them (CNEMC 11, CPCB 5), and the effective number of networks is only 6–8. That is too thin
for any network-level moderator claim. The calibrated low-cost variant adds almost nothing locally (+3 cities),
because collocations are rare.

**Supply after a download** (metadata only: `out/census_feasibility.csv`; OpenAQ census excluding China; reference
sites active ≥ 365 d in 2023–2025; complete-linkage cities with diameter ≤ 50 km; ≥ 8 sites after the < 100 m merge):

| variant | cities | networks | cap 10 | Kish networks (cap 10) | countries | tropical / deep |
|---|---|---|---|---|---|---|
| reference | 154 | 18 | 72 | 9.6 | 26 | 16 / 7 |
| reference, cap 5 | | | 48 | 12.5 | 23 | 14 / 5 |
| reference + LCS | 211 | 23 | 96 | 12.4 | 32 | 17 / 6 |

Add CNEMC from the local archive (cap 10) and the reference-only primary reaches **about 80 cities in 19 networks**,
before QC/completeness losses. In the local cascade, about 0.79 of cities passing R2/R3 survived R5, and
urban-centre membership kept about 0.68. Supply is dominated by Japan MoE, EEA, Korea MoE and AirNow. **The tropics
stay thin, with ≤ 16 tropical and ≤ 7 deep-tropical reference cities worldwide.** A tropical moderator claim cannot
be powered on reference data at any download size.

## 9. Rules (machine-readable)

```yaml
panel_rules_version: p1-rebuild-draft-2026-12-17
city_unit:
  definition: GHSL urban centre (GHS-SMOD R2023A class 30, epoch 2020, 1 km), 8-connected patch containing or
              nearest (<= 30 km) to the candidate centre
  polygon_source: GEE JRC/GHSL/P2023A/GHS_SMOD_V2-0 reduceToVectors (store polygon; do not use 40-point proxy)
  station_inside_buffer_km: 1.0
  fallback_if_no_class30: exclude_city          # do not fall back to class 23/21
  max_diameter_km: 50                            # after merging; report diameter as covariate
  cnemc_membership: by_coordinates_in_polygon    # never by `area`
  clustering_forbidden: [single_linkage, dbscan_min_samples_1]
instrument:
  primary: reference_only
  reference_if: is_monitor == true AND provider not in lcs_providers
  lcs_providers: [AirGradient, Clarity, PurpleAir, Sensor.Community, AirQo, Data354, senstate, IQAir, Hawanama,
                  Miri Africa, Aurassure, HabitatMap, CMU, Love My Air Denver, Smart Sense, airqoon, Aernode,
                  Breathe2Change, richmond beaco2n]
  embassy_monitors: separate_network_label      # StateAir/AirNow-DOS, not merged with US AirNow
  lcs_variant:
    admit_city_lcs_only_if: collocated_pair_exists
    collocation_max_km: 1.0
    collocation_min_days: 60
    collocation_min_r: 0.8
    correction: network-level RH-dependent (Barkjohn 2021 form for Plantower PMS5003-family; refit per city on the
                collocated pair, LONO across cities)
    post_correction_bias_max_pct: 20
    lcs_never_in_truth_set: true
harmonisation:
  country_code: ISO-3166-1 alpha-2               # assert one code per city; refuse names
  network_label_map:
    "EEA*|GIOS|Netherlands|Norway|Stockholm|ARPA*|Arpae*|Slovenian Environment Agency": EEA/EU-national
    "DEFRA|London Air Quality Network|london stationary": UK
    "Australia - *": AU-states
    "CPCB|caaqm": IN-CPCB
    "ChinaAQIData|CNEMC": CNEMC
  assert_unique_cluster_per_iso: true
deduplication:
  merge_if_distance_m_lt: 100                    # one site; average instruments, prefer reference
  same_feed_if: {r_daily_ge: 0.98, abs_mean_bias_pct_lt: 5, min_shared_days: 60, distance_km_lt: 1.0}
  identical_feed_if: {share_equal_within_0p1_ge: 0.95, min_shared_days: 30}   # any distance
  keep: reference_then_longest_complete_record
  correlation_without_distance_guard: forbidden  # merges distinct sites (238 ref pairs here)
  cnemc_station_hour_duplicates: drop_exact
timestamps:
  parse: ISO-8601 with offset -> UTC instant     # verified correct even where offsets look odd (Medellin)
  offset_check: diurnal phase (O3 peak 13-16 local, or PM morning peak) per network; exclude unresolved
  cnemc_clock: Asia/Shanghai -> UTC
  daily_mean_day: local_calendar_day             # drivers aggregated on the same local day
  floor_subhourly_to: hour_beginning; declare hour-ending providers
qc_hourly:
  drop_sentinels: [-9999, -999, 9999, 999.9]
  lower_bound: -5.0                              # keep small negatives/zeros of reference monitors
  lower_bound_lcs: 0.0
  upper_bound: 1000
  spike: {factor_over_25h_median: 5, abs_excess: 50, action: drop_hour}
  flat_run_drop_hours:
    integer_resolution_series: 24
    decimal_resolution_series: 8
  station_exclude_if:
    hours_in_runs_ge_72h_share_gt: 0.01
    spike_share_gt: 0.01
    mean_ratio_to_city_median_outside: [0.333, 3.0]
    offset_unresolved: true
completeness:
  station_day_min_hours: 18                      # primary
  station_day_min_hours_sensitivity: [12, 21]
  station_min_complete_day_share_of_window: 0.30
  window: fixed common window, e.g. 2023-01-01 .. 2025-12-31
  report_any_data_vs_complete_share: true
eligibility:
  min_merged_reference_sites: 8                  # k = 1..3 predictors + >= 3 truth sites + 2 fitting
  min_scored_days: 200
  truth_sites_min: 3
  spatial_block_min_km: 2.0                      # optional arm: k sites >= 2 km from every truth site
caps_and_weighting:
  max_cities_per_network: 10                     # sensitivity 5
  selection_within_network: random_seed_fixed   # not by record span or size
  primary_weighting: network_once
  min_networks_for_cluster_bootstrap: 15         # else wild/cluster-t
  report_kish_effective_networks: true
moderators_declared: [network_diameter_km, coverage_c_k, rho_C, instrument_class, abs_lat_band]
tropical_claims:
  min_reference_cities: 10                       # not met by any feasible reference panel: claim descriptive only
```

## 10. Data that would materially help (night window only)

All of these are reference networks; rough sizes are given. **Before scheduling, verify each size on the provider's
page; none was checked online today.**

| # | what | from | why | size (estimate) | night windows |
|---|---|---|---|---|---|
| 1 | GHSL urban-centre polygons for about 250 candidate centres | GEE `JRC/GHSL/P2023A/GHS_SMOD_V2-0`, `reduceToVectors`, exported as one GeoJSON (no raster download) | replaces the 40-point proxy | < 20 MB | GEE compute, any time |
| 2 | OpenAQ archive units for reference sites in the census pool, 2023–2025 | `s3://openaq-data-archive` via `openaq_archive.py` with a new plan (unsigned) | 2,511 sites; 1,784 already have some cached years; ~2.2–4 k new location-years | ~1–3 GB transfer (about 230 daily objects per unit; objects hold all parameters) | 1 (about 2,600 units/h at the cache's past rate) |
| 3 | EEA verified (E1a) + up-to-date (E2a) hourly PM2.5, selected countries | EEA Air Quality Download Service (parquet per station/pollutant) | authoritative EEA validity flags and the averaging-time field (flags daily samplers); a cleaner source than the OpenAQ EEA mirror | ~0.2–0.5 GB for about 1,000 stations × 3 years | 1 |
| 4 | EPA AQS hourly FRM/FEM PM2.5 (88101) and non-FRM (88502), 2023–2025 | EPA pre-generated files (`hourly_88101_YYYY.zip`) | method codes (BAM vs optical FEM) and qualifiers; separates FEM types | ~60–120 MB/year zipped per parameter, ≤ 0.7 GB total | 1 |
| 5 | CPCB CAAQMS via OpenAQ (already the provider) | item 2 covers it | India is the largest tropical/subtropical reference supply | included in 2 | — |
| 6 | AirKorea, Japan Soramame | already in OpenAQ (`Korea Air Ministry of Environment`, `Ministry of the Environment…`) | covered by 2 | included | — |
| 7 | CNEMC | **local** (`cnemc_panel/raw`, 2022-01 → 2026-05) | none needed | 0 | — |
| 8 | Collocated LCS–reference pairs for the low-cost arm | EPA AirNow–PurpleAir collocation sets (Barkjohn 2021 data); OpenAQ pairs found by item 2 | only if the LCS arm is pursued; locally just 12 cities qualify | < 0.5 GB | 1 |

**Total: about 2–4.5 GB over 2 nights,** well inside the 80 GB SLT allowance. Item 1 is Earth Engine compute, not a
download. Use `night_window.sh` for items 2–4 and 8.

## 11. Corrections to audit 1 and the briefing

1. **D5's secondary de-duplication rule needs a distance guard.** As written (r ≥ 0.98, |bias| < 5 %) it flags
   **238 distinct reference-site pairs**.
2. **D5's "299 pairs at r ≥ 0.99" are mostly separate sites** (median 2.2 km apart), not duplicate feeds.
3. **D6's "regions" are worse than stated.** Up to 500 km (`oaq_JP_0`) and 412 km (CNEMC Chongqing). The cause is
   single linkage, plus a trim that never reached the scored members.
4. **D4: the label split persists in the frozen fresh panel** (US/United States, JP/Japan).
5. **The Medellín −01:00 stamps (2018-11 → 2023-03) are not a time error.** The UTC instants are correct.
6. **"Uptime" is substantially a completeness and filter artefact.** Of station-days with data, 20.5 % fail ≥ 18 h.
   The `(0, 1000)` filter removes > 5 % of hours at 313 stations, and the Korean 9999 sentinels thin hours further.
