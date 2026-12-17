# 05 — Measurement, QA/QC, the free estimate (k = 0) and fusion (2026-12-17)

**Role.** Measurement and data scientist: PM2.5 instruments (FRM/FEM, BAM, TEOM/TEOM-FDMS, optical FEM), QA/QC, data
fusion, reanalysis/MOS.
**Inputs.** `00_BRIEF.md`; `docs/p1v2_DECISION_2026-12-17.md` and its amendment 1;
`docs/audit_2026-12-16/p1_review_data_panel.md`; `docs/audit_2026-12-16/p1v2_data_availability.md`.

**Evidence tags.**
- **[V]** verified on a primary page or by local computation today;
- **[S]** seen only as a search snippet or secondary page; check the primary source before the freeze;
- **[K]** prior knowledge, not re-checked today;
- **[L]** computed locally today (scratchpad `p1v2_plan/`).

**New local computation (exploratory; the old 86-city frame, all of which goes to discovery D anyway).** Script
`scratchpad/p1v2_plan/k0_diag.py`, output `k0_diag_percity.csv`. For each of 69 old-frame cities that have the
cached CAMS NRT stream:
- truth = equal-weight mean of the city's reference sites (≥ 4 sites a day, ≥ 18 h, UTC day);
- raw CAMS NRT daily mean at the cached point.

The design differs from the new one (UTC days, equal weights, no 2 km block, old city clusters). Treat the numbers
as orders of magnitude, never as results.

| quantity (69 cities) [L] | p10 | median | p90 |
|---|---|---|---|
| raw CAMS daily r | 0.38 | **0.66** | 0.80 |
| raw CAMS within-month r (log anomalies) | 0.38 | 0.63 | 0.76 |
| CAMS / observed level (median ratio) | | 1.04 (CPCB 0.78, Japan 1.27, AU 1.32, Taiwan 2.16, Rio 2.17) | |
| MSE skill vs climatology, raw CAMS | −1.80 | **0.13** (31 of 69 negative) | 0.49 |
| same, after an in-sample single scale factor | −0.38 | 0.31 | 0.53 |
| truth sampling noise, σ²_T / var(truth) (split-half) | 0.01 | **0.02** (CPCB 0.12, Mexico 0.32, Lima 0.32) | 0.13 |
| one site read directly: MSE vs mean of the others / var(truth) | 0.09 | **0.23** | 0.95 |

**What the table says.**
- The free estimate is limited mostly by its **level**, not its timing. The day-to-day r of raw CAMS is already
  ~0.66; the MSE skill is poor because the bias varies by a factor of 0.5–2.2 between networks.
- A **learned, LONO level correction is the most valuable part of F1.** It is also the part most at risk of
  failing for a network unlike the training set (§5.4).
- Truth noise is small in the median city but **not negligible in a tail of ~10 cities**. That tail is where the
  MSE ratio is pulled toward 1 (§3).

---

## 1. Factors in the measurement domain that can change the curve

Each entry gives the mechanism, the expected direction and size, how to measure it, and how it enters the design
(**C** = confirmatory moderator or stratifier, **E** = exploratory, **S** = sensitivity, **X** = excluded,
**R** = handled by a rule).

### 1.1 Instrument method of the reference sites

| method | known bias | typical networks | source |
|---|---|---|---|
| **BAM (β-attenuation), heated inlet** (Met One BAM-1020 and others) | hourly noise is large at low concentration. With an unheated or poorly controlled inlet, aerosol water is weighed at high RH and the reading is high; the smart heater holds filter RH ≤ 45 %, which drives off some semi-volatile mass. Negative hourly values are normal near zero. | CPCB, Korea, much of AirNow/AQS, CNEMC (part), Latin American networks | [S] Sarajevo collocation (BAM noisier than T640 below 40 µg/m³, AMT 2025); smart-heater RH 45 % (MCERTS certificate) |
| **TEOM at 50 °C** (no FDMS) | loses semi-volatile mass: ammonium nitrate and SVOC. Laboratory loss of **32–46 % of organic PM** at 50 °C; the field loss is largest in cold, nitrate-rich winters. Reads **low**. | legacy sites; some Asian and Latin American networks | [S] J. Environ. Monit. 2011 (RSC c0em00451k); Grover et al. (Fresno) |
| **TEOM-FDMS** | recovers volatile mass; other samplers read 12–17 % below it in one study | UK (legacy), CNEMC (part), EU | [S] Atmos. Environ. 2013 snippet |
| **Optical FEM: Teledyne T640/T640X** | reads **high** against collocated FRM, more so below 20 °C. In 2024 EPA applied a temperature-dependent "network data alignment" **retroactively in AQS** (factor 0.813 up to 10 µg/m³, then a −1.86 offset below 20 °C; a −0.93 offset at ≥ 20 °C). State agencies say in 2026 that it still runs high, and some are invalidating T640 data. | US (many sites since ~2020) | [S] EPA T640 data-update documents 2024-05; AAPCA letter 2026-03; GA EPD slides |
| **Optical FEM: Palas Fidas 200** | EN 16450 equivalent after site-specific correction. 24 h values ±5 µg/m³ (95 %) vs gravimetric after correction; drying by a heated sampling line (IADS, 35–50 °C) | Germany, Switzerland, UK (the most common PM2.5 analyser at UK background sites) | [S] Empa NABEL deck 2016; Defra equivalence reports 2023/2024 |
| **Japan automated monitors** (β-ray, light-scattering + β hybrids) | equivalence was established on **24 h filter mass, not hourly**; hourly values have no equivalence status. Negative hourly values are kept, not zeroed (good: avoids a positive bias in daily means). | Japan MoE | [S] env.go.jp 900403710, 13924 |
| **CNEMC** | mix of β with dynamic heating, light scattering and TEOM-FDMS, under HJ 653-2021 (in force 2022-06-01) and QA by HJ 817-2018 | China | [S] mee.gov.cn; CNEMC calibration draft; Beijing 12-site study |
| **FRM filter, 24 h** | the gravimetric reference, but 1-in-3 or 1-in-6 day sampling | AQS 88101 daily records; EU gravimetric sites | [K] |

**What this changes in the curve.** Let a network's sites carry a common multiplicative bias b_net against "true
mass" and a site-specific bias b_s.
- **The common part (b_net) favours the station arm.** The truth is measured on the same scale as the input
  station, so S cancels b_net. F, trained on other networks, does not. A network whose instruments read 20 %
  differently from the training mix therefore shows a larger gain from one station. That gain is real in
  operational terms (the station matches the local regulatory scale), but it is a **measurement-scale effect, not
  geography**. Expected size: b_net of 0.8–1.25 between methods (T640 vs FRM ~0.81–0.9 below 20 °C; TEOM-50 °C vs
  FDMS ~0.8–0.9 in nitrate-rich winters) adds (0.1–0.25)²·mean² to MSE_F. At a mean of 15 µg/m³ that is 2–14
  (µg/m³)², comparable to the day-to-day error variance of a good F (my scaled-CAMS residual is about 0.7·var).
- **The site-specific part (b_s, within-network method mix) favours the free estimate.** It adds to MSE_S and not
  to the network-level part of MSE_F. A T640 input site among BAM truth sites in the US is the worked example.

**Design.**
- **C (stratifier, R):** network = provider × country is the cluster. Most of b_net is therefore absorbed into the
  network random effect, and the **between-network variance τ² is partly instrument variance**. State this in the
  paper.
- **E (moderator):** the method class of the input site and the method-mix entropy of the truth set, wherever the
  metadata exist (AQS parameter/method codes; EEA `SamplingProcess`/measurement-equipment fields; the Defra
  equivalence lists; national documents for Japan, Korea and China where they can be found). The method is unknown
  for most OpenAQ and CNEMC sites, so this **cannot be confirmatory**.
- **S (required):** (i) US scored from **AQS with the 2024 T640 alignment** (primary). (ii) US with T640 sites
  dropped. (iii) All networks scored on the **error decomposition**: MSE = bias² + variance of the error, with θ
  reported for each (§3.4). The variance part is the scale-free "day-to-day value" of a station, which instrument
  level differences cannot inflate.
- **R:** the input station and the truth sites must come from **the same feed and version**. Never mix AQS-adjusted
  and AirNow-unadjusted copies of one network.

### 1.2 Data version: provisional vs validated

**Mechanism.** Near-real-time (NRT) feeds are later corrected: zero-drift adjustment, invalidated calibration hours,
flow faults. Those corrections remove spikes and offset periods, which are exactly the large errors that dominate an
MSE.

**Which window data are validated:**
- **EEA.** E1a (verified) is reported annually, roughly by September of the following year. 2023 and 2024 should be
  verified; 2025 should become verified by ~late 2026; 2026-H1 is **E2a (unverified)** [K; check the download
  service's `validity`/`verification` fields].
- **AQS.** Data are certified by ~May of the following year, and 2026-H1 will be uncertified [K].
- **OpenAQ archive.** Stored as ingested from NRT feeds. I am not aware that later provider validation is
  back-propagated [K, verify]. So the OpenAQ copies of Japan, Korea, CPCB, Air4Thai and others are **provisional for
  the whole window**.
- **MonitorAr.** Each row carries `st_situacao_item` (VA/IV/IM/IN) [V, scout].

**Recommendation (rule R + S):**
1. **Primary:** use the best version available at the frozen download date, and flag each station-hour as
   `validated | provisional | unknown`. Drop rows explicitly flagged invalid (EEA validity ≤ 0; MonitorAr IV/IN;
   AQS null-data codes).
2. **Do not exclude provisional data outright.** That would remove all of 2026, every OpenAQ-only network and the
   whole 2027 prospective arm, which is necessarily provisional.
3. **Sensitivity S-val:** restrict to station-days flagged validated (EEA E1a, AQS certified, MonitorAr VA). Score the
   networks where both versions exist (EEA, US, BR) on both, and report Δθ. If |Δθ| > 0.05 on the log-MSE-ratio
   scale, say so in the abstract.
4. **Prospective 2027:** pre-declare that it is scored on the provisional feed in **Q1 2028**, and **re-scored** on
   validated EEA/AQS data when released (~Q3 2028), with both reported. The freeze must name the date and source of
   each pull.

### 1.3 Reporting resolution, sentinels, floors and clipping

These are the data-panel rules (`p1_review_data_panel.md` §4, §9), which I endorse with three changes.

- **Integer reporting** (UK, Korea, Chile, much of Japan in OpenAQ [L, data panel]). Quantisation error has a
  variance of 1/12 per hour, about 0.0035 (µg/m³)² for a 24 h mean: **negligible for the MSE**. It matters only for
  the flat-line detector, which is resolution-dependent (R).
- **Zero-clipping by a provider** (negatives written as 0). This is a **positive bias in the daily mean at clean
  sites**, and it differs by network.
  - Detect it as share(=0) > 1 % **and** share(<0) = 0 at a reference station whose network otherwise reports
    negatives.
  - Keep the data, flag the station, and include `clipped_network` as an E moderator. Japan keeps negatives
    [S, env.go.jp].
- **Lower bound.** Keep reference values down to **−5 µg/m³** (hourly). Compute the daily mean with negatives
  included. A daily mean < −1 µg/m³ is a fault: drop the day.
- **Sentinels.** Drop −9999, −999, 9999 and 999.9, and also any value repeated in > 0.5 % of a station's hours that
  is ≥ 500 (catches network-specific sentinels).
- **Change to the panel YAML:** **the upper bound of 1000 is too loose for hourly BAM in clean networks and too
  tight for nothing**. Keep 1000 globally, but add a station-relative rule: drop hours > max(500, 20 × station
  median) unless ≥ 2 other city sites exceed 5 × their medians in the same hour (that is a real episode: fire, dust,
  festival).

### 1.4 Completeness, outages and gap structure

**Mechanism.** S1 needs the input station on the scored day. When it is down, the arm falls back to F*, so **station
uptime directly caps the value of a station**. This is a real-world property, not noise, and must not be designed
away.

The old "uptime" moderator was mostly an artefact of the completeness rule and the zero/sentinel filters
[L, data panel §7]. The new filters (−5 lower bound; sentinels removed) change it.

**Design:**
- **R:** station-day valid at ≥ 18 h. Sensitivity at 12 h and 21 h, and **20 h for DST-change days** (23 h days).
- **C:** the S1 arms are scored on **all scored days**, with the gap-fill rule of §6.1 applied on the input station's
  missing days. This is the operationally honest estimand.
- **S:** scored only on days when the input station is valid (the "conditional on working" value), so that readers
  can separate the instrument's value from its uptime.
- **E (moderator):** the input station's valid-day share (computed in the window; for the prospective arm, from
  pre-2027 data only).

### 1.5 Time zones and daily aggregation

- **R:** local civil calendar day (IANA zone per city, `zoneinfo`). Hour-beginning stamps are converted to UTC
  instants, then to local time. **Drivers are aggregated over exactly the same UTC hours as the truth day**
  (ERA5 hourly; CAMS hourly or 3-hourly steps, whichever the GEE asset provides [K, verify the step]).
- **Hour-beginning vs hour-ending** labels:
  - AirNow/AQS are hour-beginning [K];
  - Japan and Korea label hour-ending (the 1-o'clock value = 00–01) [K];
  - EEA gives explicit start and end [K];
  - CNEMC is stored as CST labelled UTC [V, data panel], and its convention is to be phase-checked.

  A 1 h mislabel shifts a daily mean by 1/24 of a diurnal swing: **< 1 % of the daily mean. Declare it, and do not
  spend effort beyond the ozone or PM morning-peak phase check (gotcha #106).**
- **DST** (EU, US, AU, BR-no, MX-no, CL): the local day has 23 or 25 hours. Use the min-hours rule as a fraction
  (≥ 75 % of the hours in that local day).

### 1.6 Noise in the truth and in the input

See §3. Noise in the truth biases the MSE ratio toward 1 (toward "a station is worth nothing"). Input noise is a real
part of the station's error and must **not** be corrected.

### 1.7 Representativeness of the input site (site type)

**Mechanism.** A roadside or industrial input site differs in level and day-to-day pattern from a
population-weighted city mean, so it adds bias² and variance to MSE_S. Expected size:
- roadside increments of a few µg/m³ in Europe and the US (5–20 % of the mean) [K];
- larger in South Asian traffic hotspots [K].

**Measured from:**
- EEA station type (traffic / industrial / background) and area type;
- AQS land-use and location-setting fields;
- Japan 一般局 vs 自排局 (general vs roadside);
- Korea urban vs roadside station classes;
- CNEMC national-control sites (all urban assessment);
- OpenAQ: none, so the type is unknown.

**Design:**
- **C:** the input-station draw is *every eligible site* (already settled) **plus** the operator-rule arm
  (urban-background site nearest the population centroid).
- **E:** site type of the input as a moderator where known.
- **R:** truth sets **exclude** sites typed traffic or industrial where the type is known (the population-weighted
  mean should describe residential exposure). Unknown-type sites stay in, with type = unknown recorded.
- **S:** truth includes all types.

### 1.8 Low-cost sensors

**X** from both input and truth in the primary, as settled. If the LCS arm is ever run, it is a separate study with
its own calibration (Barkjohn 2021 form), and LCS never enter the truth (data panel YAML).

### 1.9 CAMS model cycles inside the window

**Corrections to amendment 1** [S, ECMWF Confluence and forum, today]:
- **Cy49R1** went operational on **2024-11-12**, inside the window. Its composition changes include a newer
  anthropogenic emission inventory.
- **Cy50R1** went operational on **2026-05-12** (06 UTC run), not "April 2025". It is inside the window for its last
  7 weeks.
- Moving the window avoided Cy48R1 only.

**Design:**
- **R:** `cams_cycle ∈ {48R1, 49R1, 50R1}` is an F1 feature (categorical), and F0 is reported per cycle.
- **S:** F1 trained and scored within 48R1 and within 49R1 separately; drop the 7 weeks of 50R1.
- **For 2027:** if a new cycle is implemented, the frozen F1 sets the feature to the last known cycle. Report the
  2027 θ split by cycle.
- **Verify before the freeze:** the GEE `ECMWF/CAMS/NRT` asset continues into 2027 under 50R1 with unchanged band
  names, and an ADS fallback route is ready.

### 1.10 Point vs grid sampling

**Mechanism.** CAMS is ~0.4° (the GEE pixel ~44.5 km [V, scout]) and ERA5 is 0.25°. A population centroid that sits
in a cell dominated by sea or by an upwind rural area samples the wrong air. A city of 50 km diameter can straddle 2–4
CAMS cells. The truth is a population-weighted mean over the GHSL urban centre.

**Design.** Sample every gridded driver as the **population-weighted mean over the urban-centre polygon** (GHSL
POP 2020 at 100 m or 1 km as the weight, cells weighted by intersecting population).
- **F0 (raw CAMS)** = that weighted mean. The centroid point is sensitivity only.
- **Never** sample at truth or input-site locations. A city without monitors has no sites (gotcha #99).
- Record `frac_ocean_in_cams_cells` and `n_cams_cells` as E moderators.

---

## 2. Instrument mix as a fake geographic effect

A network's instrument mix is **confounded with region**:
- optical FEMs in the US and Germany;
- BAMs in South Asia, Korea and Latin America;
- mixed methods in China;
- Japan's daily-equivalent hourly data.

Climate also modulates the method biases: T640 below 20 °C; TEOM nitrate loss in cold winters; BAM humidity in
humid tropics. A "tropics differ" or "Asia differs" moderator could therefore be an instrument effect.

**Blocks:**
1. Network is the cluster, so geography moderators are tested **between networks**, and their confounding with
   method is stated.
2. The **error-variance decomposition (§3.4) is the primary moderator outcome for geography.** Method level biases
   act mainly on the bias² term, so a geographic effect that appears only in bias² is reported as "possibly
   instrumental".
3. Where a network has two methods (US: T640 vs BAM vs FRM-collocated; UK: Fidas vs FDMS), use a
   **within-network contrast** to estimate the method effect directly (E). AQS method codes make the US the natural
   test bed.
4. **FRM anchor (E):** for US cities with a 24 h FRM site in the truth area, re-score θ against an FRM-only daily
   truth on FRM sampling days. That tests whether the continuous-monitor truth changes the answer.

---

## 3. Measurement noise in the truth, and the MSE ratio

### 3.1 The bias

Let the truth be Y_T = Y + e_T, where e_T is sampling and instrument noise of variance σ²_T, independent of the
arms' errors. For any arm A:

  MSE_obs(A) = MSE(A) + σ²_T  ⇒  MSE_obs(F)/MSE_obs(S) is pulled toward 1.

My diagnostic gives a median σ²_T/var(Y) of 0.02. The tail matters:
- CPCB 0.12, Mexico 0.32, Lima 0.32 [L].
- One-site MSE is ~0.2·var(Y), so in the median city σ²_T is ~10 % of MSE_S. In the tail it is comparable to
  MSE_S. **Where stations are worth most relative to noise, the bias is smallest; noisy truth hides the value of a
  station.**

### 3.2 Correction (R; primary for θ, with the raw value reported)

Estimate σ²_T per city by **split-half of the truth set**:
- split the truth sites into two weight-balanced halves 50 times (seeded);
- σ̂²_T = mean over draws of var(Ȳ_A − Ȳ_B)/4, generalised for unequal weights as
  var(Ȳ_A − Ȳ_B)·(Σw²_full)/(Σw²_A + Σw²_B).

Then

  θ*_c = log( (MSE_obs(F) − σ̂²_T) / (MSE_obs(S) − σ̂²_T) ).

**Guards:**
- if either corrected MSE is < 0.25·MSE_obs, cap the subtraction at 0.75·MSE_obs and flag the city;
- report θ raw and θ* side by side;
- in the meta-analysis, propagate the σ̂²_T uncertainty by including the split-half draws in the city bootstrap.

**Caveat.** Split-half includes real spatial heterogeneity between halves, not only instrument noise, so it
**over-states** σ²_T relative to "noise in the city mean". That is the right quantity: the population-weighted mean of
a finite site set is itself an estimate of the population-weighted city field. It is conservative in the right
direction only if the halves are spatially mixed. Draw halves stratified by Voronoi weight, not by geography.

### 3.3 Fixed composition: do not let the truth change day to day (an old failure)

A day-varying subset of truth sites changes what is being predicted. The fix is the anomaly form already in the
decision, made exact:

  Y_T(d) = L_T + Σ_s w_s·a_s(d) / Σ_{s present} w_s,  where a_s(d) = y_s(d) − m_s(month(d)),

- m_s(month) is the site's own monthly mean over the window, computed **leave-one-year-out**;
- L_T = Σ w_s·m̄_s is the fixed weighted level.

**A day counts only if ≥ 70 % of the total truth weight is present and ≥ 3 truth sites report.**

The **same truth series is used for every k and every arm in a city**. With k inputs drawn from the eligible pool,
the truth set must be **the same across k**. Rule: choose the truth set once per city (all sites ≥ 2 km from every
member of the largest input pool used at k_max). The input pool for every k is drawn from the remaining sites.
Otherwise the target shrinks as k grows (cf. the brief's "target whose composition changed").

### 3.4 Decompose the MSE (C for reporting, the primary outcome for geographic moderators)

  MSE = (mean error)² + var(error) = bias² + V.

Report θ_V = log(V_F/V_S) alongside θ. θ_V is invariant to a network-wide constant offset, so it is the
scale-free day-to-day value of a station.

### 3.5 Input-station noise

This is part of S's error and is **not corrected**. It is the BAM hourly noise averaged down to daily level (small:
hourly σ of 2–5 µg/m³ / √24 ≈ 0.4–1 µg/m³ [K]). Report the station's collocated precision only where the network
publishes it (AQS collocated pairs; Defra).

---

## 4. QC rules (additions and changes to the data-panel YAML)

```yaml
qc_version: p1v2-measurement-2026-12-17   # merges with p1-rebuild-draft-2026-12-17 (data panel)
source_precedence:            # one feed per network; never mix versions within a network
  US: AQS_hourly_88101_with_T640_alignment     # not AirNow/OpenAQ (unadjusted T640)
  EU: EEA_download_service_E1a_then_E2a        # flag E2a rows provisional
  BR: MonitorAr_drop_st_situacao_IV_IN         # flag IM as provisional
  JP|KR|IN|TH|TW|HK|CL|PE: OpenAQ_archive_as_ingested  # all provisional
  CN: CNEMC_local_archive                      # CST->UTC, drop exact dups
version_flag: [validated, provisional, unknown]   # per station-hour; S-val restricts to validated
hourly:
  lower_bound_reference: -5.0
  sentinels: [-9999, -999, 9999, 999.9]
  repeated_high_value: {value_ge: 500, share_gt: 0.005, action: drop_value}
  station_relative_high: {gt: "max(500, 20*station_median)", unless_ge2_city_sites_gt_5x_median: true}
  flat_run_drop_hours: {integer_series: 24, decimal_series: 8}
  zero_clip_flag: {share_eq0_gt: 0.01, share_lt0_eq: 0.0, action: flag_station}
daily:
  day: local_civil_iana
  min_hour_fraction: 0.75          # 18/24; 17/23 and 19/25 on DST days
  sensitivity_min_hours: [12, 20, 21]
  drop_if_daily_mean_lt: -1.0
truth:
  composition: fixed_per_city_across_k_and_arms
  form: level_plus_weighted_anomaly         # Section 3.3
  min_weight_present: 0.70
  min_sites_present: 3
  site_type_exclude_if_known: [traffic, industrial]
  noise_estimate: split_half_weight_balanced_50_draws_seed_20261217
input_station:
  same_feed_as_truth: required
  gap_rule: see_fusion_S1_gapfill            # Section 6.1
drivers:
  sampling: population_weighted_over_GHSL_urban_centre   # centroid only as sensitivity
  aggregation: same_UTC_hours_as_local_truth_day
  cams_cycle_feature: [48R1, 49R1(2024-11-12), 50R1(2026-05-12)]
```

---

## 5. The free estimate (k = 0)

### 5.1 Arms

- **F0:** raw CAMS NRT PM2.5, population-weighted over the urban centre, local-day mean. No fitting.
- **F1 (primary F\*) — LONO gradient boosting.** One learner, **LightGBM**, with hyperparameters **fixed a priori**:
  - 500 trees, learning rate 0.03, num_leaves 15, min_data_in_leaf 200, feature_fraction 0.8, bagging 0.8;
  - monotone +1 on CAMS PM2.5;
  - L2 loss on the **linear** scale, because θ is scored on linear MSE. Log-target + Duan smearing is a sensitivity;
  - 3 seeds, averaged.
- **F1+ (sensitivity only):** F1 + MAIAC AOD (Terra+Aqua, QA-filtered, the population-weighted urban-centre mean, a
  gap indicator) + GEOS-CF v1/v2 PM2.5 with a version flag. **Not for 2027**: Terra ended its observations on
  2026-12-01, and Aqua's science end is ~2027-09 [S]. VIIRS Deep Blue is the only continuity AOD, and it is not on
  GEE at L2 [K]. Leave it out unless someone builds it.

### 5.2 F1 feature set (frozen before any scoring; all exist for a city with no monitor, and all for 2027)

| group | features | source, resolution | notes |
|---|---|---|---|
| CAMS | PM2.5 (local-day mean, max hour, 3-day trailing mean, ratio to 30-day trailing mean); PM10; total AOD550; dust, organic matter, BC and sulphate AOD | `ECMWF/CAMS/NRT`, 0.4°, from the day's **00 UTC** run so the input is real-time admissible | verify band names [K] |
| CAMS metadata | `cams_cycle` | ECMWF change log | §1.9 |
| ERA5 | BLH (mean, min 00–06 local), T2m, dew point → RH, 10 m wind speed and u/v, total precipitation (hourly, already per-hour in ERA5, not ERA5-Land, gotcha #60), surface solar radiation, MSLP, 24 h ΔT2m | `ECMWF/ERA5/HOURLY`, 0.25°, ~6 day lag [V, scout] | same local-day hours |
| calendar | day-of-year sin/cos, day of week, national public holiday (python `holidays`), days to/from Lunar New Year / Diwali (where applicable) | free | human-activity expert to finalise |
| static (time-invariant) | GHSL population in the urban centre and within 25 km; built-up share; urban-centre area; elevation and 10/30 km relief (Copernicus DEM 30 m); distance to coast; VIIRS VNL v2 annual radiance (2023); OSM road length density; Köppen class; abs. latitude | GHSL P2023A, Copernicus DEM, EOG VNL, OSM (local Geofabrik) | computed on the polygon, never on sites |
| static prior | **ACAG V6.GL.02.04 2019–2023 mean** at the urban centre (population-weighted) | 0.01°, CC BY 4.0 [S] | a **climatology**, so the 2023 end is no temporal mismatch: it is fixed, not "current" |
| excluded | GHAP daily (ends 2022) [S]; ACAG year-matched values (not available for 2024+); any truth-site attribute; any statistic from the target network | | admissibility rule (gotcha #73) |

**GHAP and ACAG.** Using them as *year-matched* covariates fails for 2024–2027. As a fixed 2019–2023 climatology,
ACAG is admissible and probably the single most useful level predictor. That is exactly F's main weakness (the level
ratio 0.5–2.2 [L]).
- **Leakage check (R):** ACAG is calibrated to ground monitors, including the target network's (GBD/WHO database).
  So it carries **indirect target-network information**.
- **Decision:** ACAG is in **F1-ACAG as a sensitivity**, not in primary F1. Report how much of the S1 gain it
  removes. That number is "how much of a station's value a global satellite-ground product already captures" and is
  substantively interesting.
- (I disagree with putting it in the primary: the k = 0 arm must contain no information from the target network,
  and ACAG does contain some.)

### 5.3 LONO and guarding the confirmation set

1. **Training target:** each training city's population-weighted daily mean over **all** its reference sites (no
   disjointness needed in training). Cities are weighted once per city, capped at 10 cities per network.
2. **Discovery D:** nested LONO within D is allowed only to *check* the frozen hyperparameters (no search). If F1 is
   worse than F0 on D (median θ(F0→F1) < 0), the fallback is **F1-linear**, a pre-declared ridge on the same
   features. **No other change.**
3. **Confirmation Cn (primary):** the frozen *procedure* is refit, leaving out the target network, on all other
   networks (D and the other Cn). Cn labels serve as training data for other networks, never for any choice.
   **Sensitivity:** a model trained once on D only, frozen at lodging, applied to all Cn.
4. **Leave-one-region-out (E):** leave out the whole continent or world region (UN M49 subregion). This is the honest
   "no monitoring nearby" case (Africa, South Asia ex-India). Report θ by subregion.
5. **Hash and freeze:** the feature list, hyperparameters, seeds and code hash go in `REGISTERED.json`. The scorer
   refuses to run on Cn if any hash differs.
6. **Applicability (E moderator):** the dissimilarity index of each target network to the training set (Meyer &
   Pebesma 2021 area-of-applicability, computed on the F1 feature space) [K]. **I expect θ to rise with
   dissimilarity**, which is the right answer to "can it be predicted for a new city".

### 5.4 Realistic k = 0 skill by region

| region | evidence | expected k = 0 (F1, LONO) daily | main failure |
|---|---|---|---|
| Europe (EEA) | raw CAMS r 0.65, within-month 0.67, level 1.09, scaled skill 0.34 [L]; CAMS regional ensemble PM r ~0.65–0.8 (PM10 0.65–0.82) [S] | r 0.75–0.85, skill 0.5–0.65 | winter nitrate/inversion episodes; Fidas/FDMS scale |
| US | r 0.63, level 1.26, skill 0.37 [L]; raw CAMS mean r 0.24–0.42 for **hourly** US forecasts 2017–18 [S, Remote Sens. 2020] | r 0.65–0.8, skill 0.4–0.6 | fire smoke (2023 Canada), western terrain, T640 level |
| Japan / Korea | r 0.73 / 0.80; CAMS high by 1.24–1.27 [L] | r 0.8–0.85, skill 0.5–0.65 once the level is learned | transboundary episodes timed well; level only |
| China (CNEMC) | not in my cached CAMS set; old project work found CNEMC predictable [K]; CAMS biased low over China after Cy48R1 [S, scout] | r 0.8–0.9, skill 0.6–0.75 | level shift with cycle; dust |
| India (CPCB) | r 0.71, within-month 0.53, level 0.78, raw skill −0.07 [L]; truth noise high (0.12) | r 0.7–0.8, skill 0.3–0.5; the level must be learned from other Indian networks, but under LONO **CPCB is India's only network** → expect the worst level error | winter IGP level (CAMS low), Diwali/stubble timing |
| SE Asia (Thailand, HK, Vietnam) | Air4Thai r 0.78, skill 0.53; HK 0.73 / 0.52; Hanoi level 1.52 [L] | r 0.7–0.8, skill 0.4–0.55 | dry-season biomass burning; Hanoi level |
| Latin America | Mexico r 0.32, Lima −0.08, Medellín 0.48, Rio level 2.17, Chile level 0.29 [L]; Puebla: persistence beats CAMS [S] | r 0.3–0.6, skill ≈ 0–0.3 | complex terrain + local sources; CAMS level wildly off |
| Australia | r 0.44, level 1.32, raw skill −2.8 [L] | r 0.4–0.6, skill ≈ 0–0.3 | very low concentrations (4–6 µg/m³) where sea salt and noise dominate |
| Africa / under-monitored tropics | location-grouped CV R² **0.13** vs > 0.9 random split across 404 African sites [S, arXiv 2026 preprint] | skill ≈ 0–0.2 | no training analogue; dust and fire |

**Consequences for the curve:**
- θ(k = 1) will be **largest where F is weakest**: Latin America, Australia and India, the networks least like the
  training mix.
- Since F's weakness is mostly level, **θ_V (§3.4) will be much smaller than θ** in exactly those regions.
- Predicting θ for a new city (H3) therefore reduces mainly to predicting F's level error, which the applicability
  index and a "CAMS level plausibility" feature (CAMS vs ACAG climatology ratio) should partly capture.
- Global satellite-ML products claim station-CV R² of 0.87, but grid- and state-based CV gives 0.79 and 0.76
  (Wei et al. 2023, Nat. Commun.) [S]. **No such product exists for 2024–27**, and their CV is not LONO. Do not quote
  them as k = 0 benchmarks.

---

## 6. Fusing k stations with the free estimate

All arms use only the k input stations, F\*, and information **strictly before the scored day** for any fitted
quantity. Every arm counts every station it touches in k (an old failure).

### 6.1 S1 — read directly, with a gap rule

- **Valid input day:** the station's local-day mean, averaged over the k stations if k > 1 (with Voronoi weights
  inside the urban centre, so the multi-station read approximates the truth's weighting).
- **Gap day** (no valid input station):
  - **S1-gap-cal (primary):** F\* × r̂, where r̂ = the median ratio station/F\* over the trailing 30 valid days
    (≥ 7 days required, else r̂ = 1).
  - **S1-gap-F (sensitivity):** plain F\*.
  - Report the gap share per city.

### 6.2 S1c — F\* recalibrated forward in time

  log ŷ(d) = log F\*(d) + β̂_d,   β̂_d = (n/(n+n₀)) · median_{d' ∈ [d−90, d−1], valid} (log y_in(d') − log F\*(d')),  n₀ = 14.

Also an additive variant on anomalies. This keeps F's day-to-day timing and the station's level, and it is the arm
expected to win when the input site is unrepresentative (a roadside site) but well correlated. Burn-in: the first 30
days of each city are excluded from scoring **for all arms equally**.

### 6.3 S1f — cross-network optimal weighting (settled), specified

ŷ = w·S1 + (1 − w)·S1c, where w comes from LONO across networks as a function of pre-declared features:
- trailing-90-day r(station, F\*);
- the input site's distance to the population centroid;
- site type;
- the F applicability index.

Fit as one logistic-weight GBM or a 3-parameter model. It is frozen like F1.

### 6.4 S-krig — residual block kriging (k ≥ 2)

**The k ≥ 2 arm that respects space.** Residuals r_s(d) = y_s(d) − F\*(d) at the k input sites are block-kriged to the
**population-weighted urban centre** (the same weights as the truth's Voronoi field), with:
- an exponential residual covariance whose range and sill-to-nugget ratio are **estimated LONO from other networks'
  site-pair residual correlations** (k is too small to fit a variogram locally);
- the sill scaled per city by the trailing-90-day residual variance at the inputs.

At k = 1 it reduces to S1c with a distance-dependent shrinkage, which is a useful consistency check. Literature
basis: CTM-residual kriging and the EPA downscaler (fused surfaces) [K]. Fused surfaces beat either input where
monitors exist; their gain falls off over ~20–50 km residual correlation ranges [K, verify the range in the
residual-correlation analysis on D].

### 6.5 What I expect

- S1c ≥ S1 in level-biased networks.
- S1 ≥ S1c where F's timing is poor (Lima, Mexico).
- S-krig adds little over the mean of the k sites at k ≤ 3 unless the sites are clustered (most networks place
  sites in the core).
- **The curve's shape beyond k = 1 is driven more by site-type and placement diversity than by count.** This is a
  matter for the stats and geography experts.

---

## 7. k_max against panel size (from the census, before QC)

From `census_ref_D50.csv` (OpenAQ census, excluding CNEMC). A city needs **n_merged ≥ k + 3**, and at least 5 sites.
Cap of 10 cities per network [L]:

| k grid point | cities (uncapped) | cities after cap | networks | Kish eff. networks | tropical |
|---|---|---|---|---|---|
| 0–2 | 339 | 94 | 19 | 12.4 | 28 |
| 3 | 258 | 83 | 18 | 11.0 | 21 |
| 5 | 154 | 72 | 18 | 9.6 | 16 |
| 8 | 97 | 55 | 16 | 8.0 | 12 |
| 12 | 53 | 40 | 12 | 5.1 | 4 |

**Apply the survival observed locally (~0.79 through QC/completeness × ~0.68 urban-centre membership ≈ 0.54) to
these counts.** That gives roughly 50 cities at k ≤ 2, 40 at k = 5, 30 at k = 8, 20 at k = 12, and the 2 km block
costs more on top. CNEMC adds up to 10 cities at any k (64 prefectures have ≥ 8 merged sites, local archive).

**Recommendation:**
- pre-commit **k ∈ {0, 1, 2, 3, 5, 8}**;
- report k = 8 only on the subset that supports it, **with the k ≤ 5 curve re-drawn on that same subset**, so the
  shape is never confounded with panel composition;
- k = 12 is not supportable across ≥ 10 networks.

---

## 8. Data sharing and redistribution

| data | licence / terms | redistribute raw? | plan |
|---|---|---|---|
| CAMS NRT, ERA5 | Copernicus licence: free use and redistribution with attribution [K] | yes (derived city-day drivers) | publish the city-day driver table |
| GHSL (POP, SMOD) | CC BY 4.0 [K] | yes | publish polygons |
| ACAG V6.GL.02.04 | CC BY 4.0 [S] | yes | |
| Copernicus DEM, VIIRS VNL (EOG) | open with attribution (CC BY 4.0 for VNL) [K] | derived statistics yes | |
| OSM | ODbL [K] | derived densities as a "produced work" with attribution | |
| EEA download service | EEA reuse policy, attribution, CC BY 4.0 [K] | yes | |
| EPA AQS | US public domain [K] | yes | |
| Brazil MonitorAr | CC BY [V, scout] | yes | |
| NSW | CC BY 4.0 [S/V scout] | yes | |
| Taiwan MOENV | Open Government Data Licence v1.0 (CC BY 4.0-compatible) [S] | yes | |
| OpenAQ archive (JP, KR, IN, TH, HK, CL, PE…) | OpenAQ platform CC BY 4.0, but **each provider's own terms govern** [K] | provider by provider: Japan (Government of Japan Standard Terms, CC BY-compatible [K]); Korea (KOGL type 1 [K]); India CPCB (no explicit licence; GODL-India covers data.gov.in only [K]) | redistribute only where the provider licence is open; else publish station IDs + retrieval script |
| CNEMC | **no open licence**; the local copy is a third-party mirror [K] | **no** | publish station IDs, the cleaning code and per-city θ and summaries only |
| Mexico SIMAT, Bogotá RMCAB | public; terms unclear [S] | check | IDs + script by default |
| CEA Sri Lanka | academic-use agreement; outputs to CEA | **no**; Kandy is not in this panel anyway | — |

**Reproducibility package (R):**
- frozen station lists with coordinates, network labels and version flags;
- the retrieval scripts with pull dates;
- the QC code and the YAML;
- SHA-256 of every raw file as pulled;
- the city-day truth and driver tables for every open-licence network;
- per-city θ, θ\*, θ_V for all networks.

Restricted networks are reproducible by re-pulling from the provider.

---

## 9. Threats from this domain, and blocks

| threat | block |
|---|---|
| T640 bias makes US F errors look large (scale effect) | AQS-aligned primary; drop-T640 sensitivity; θ_V |
| provisional spikes inflate MSE in 2026 and 2027 | version flag; S-val; the 2027 re-score |
| truth noise biases θ toward 0 | split-half σ²_T correction; raw and corrected both reported |
| truth composition changes with day or k | level + anomaly form; fixed truth set across k; ≥ 70 % weight |
| method mix confounded with geography | network cluster; θ_V for geographic moderators; within-US method contrast |
| roadside input or truth sites | type-aware truth; operator-rule arm; type moderator |
| CAMS cycle changes | cycle feature; within-cycle sensitivity |
| centroid sampling misses the city's air | population-weighted polygon sampling |
| ACAG carries target-network ground data | excluded from primary F1; F1-ACAG sensitivity |
| hyperparameter tuning on confirmation | fixed a priori; hashed; one pre-declared fallback |
| CNEMC CST-as-UTC; hour-ending labels | per-network phase check before freeze |
| zero-clipping networks (positive bias at clean sites) | flag + moderator; −5 lower bound elsewhere |
| burn-in asymmetry between forward-in-time arms | the first 30 days excluded for all arms |
| Japan hourly data have no hourly equivalence | daily means only (equivalence is on 24 h) — fine for a daily estimand; state it |

---

## 10. What I need from the other experts, and where I disagree with settled points

**I need:**
- **Statistics:** adopt θ\* (noise-corrected) as the primary or co-primary, and θ_V for geographic moderators.
  Propagate σ̂²_T through the network bootstrap. Confirm that the k grid {0, 1, 2, 3, 5, 8} and the
  "same subset redraw" rule fit the power analysis.
- **Geography / urban form:** the GHSL polygons, the Voronoi weights and the population raster used for the driver
  sampling, so that F and the truth share one weighting.
- **Meteorology / climatology:** confirm the ERA5 feature set; supply a stagnation and ventilation index and a dust /
  fire flag (CAMS dust AOD; FIRMS counts within 100 km). Say whether FIRMS (NRT, free, through 2027) should enter F1.
  I lean **yes** (it exists in 2027).
- **Human activity:** the holiday and festival calendars per country, and confirmation that the VIIRS / OSM statics
  are the right activity proxies.

**Disagreements with the settled points:**
1. **The CAMS cycle statement in amendment 1 is wrong in detail.** Cy49R1 (2024-11-12) and Cy50R1 (2026-05-12) both
   fall inside the window. The window move avoided only Cy48R1. A cycle covariate and a within-cycle sensitivity are
   required, not optional.
2. **"Reference-grade by provider allow-list" is necessary but not sufficient.** Within the reference grade, T640,
   TEOM-50 °C and Japan's hourly values have known, sizeable biases. US data must come from AQS (aligned), not the
   AirNow/OpenAQ copies.
3. **F0 at the population centroid** should be the population-weighted polygon mean. The centroid is sensitivity
   only.
4. **The truth definition** needs the fixed-composition anomaly form (§3.3) and a truth set fixed across k. Without
   them, "population-weighted mean over held-out sites" re-introduces the day-to-day composition failure.
5. **The MSE ratio must be noise-corrected.** It is the brief's own listed failure, and the decision table does not
   yet say how.
6. **ACAG** (if anyone proposes it for primary F1) contains target-network ground data. Keep it as a sensitivity.
7. **Provisional data:** keep and flag, do not exclude. Exclusion would empty 2026 and the prospective arm.

---

## Sources (searched today; snippets unless marked)

- EPA T640 data update (2024): https://www.epa.gov/system/files/documents/2024-05/2_supplemental-info_t640-data-update_final-05-13-2024.pdf ; comment summary https://www.epa.gov/system/files/documents/2024-05/3_comment-summary_t640-data-update_final_05-13-2024.pdf ; AAPCA 2026 letter https://www.epa.gov/system/files/documents/2026-03/aapca-correspondence-for-rfc-26002_final_03-12-2026.pdf ; GA EPD slides https://eec.ky.gov/Environmental-Protection/Air/Proposed%20Regulation%20Changes/Boylan_FEM_Adjustments-in-Georgia_AAPCA_05-23-2024.pdf
- CAMS cycle 50r1 confirmation: https://forum.ecmwf.int/t/confirmation-ifs-cycle-50r1-and-aifs-v2-joint-implementation-on-12-may-2026/14937 ; 50R1 for CAMS https://confluence.ecmwf.int/spaces/CKB/pages/621050847/Implementation+of+IFS+cycle+50R1+for+CAMS ; 49R1 https://confluence.ecmwf.int/x/pHwEJQ
- CAMS scoring / evaluation: https://atmosphere.copernicus.eu/sites/default/files/publications/CAMS2_82_2023SC2_D82.5.3.1-2024_Scoring.pdf ; RF correction of CAMS PM2.5, China and US: https://www.mdpi.com/2072-4292/12/22/3813 ; ESoWC bias correction: https://github.com/esowc/aq-biascorrection ; MOS on CAMS regional: https://acp.copernicus.org/articles/23/5317/2023/acp-23-5317-2023.pdf ; Puebla: https://www.scielo.org.mx/pdf/atm/v39/0187-6236-atm-39-53408.pdf
- TEOM volatile loss: https://pubs.rsc.org/en/content/articlelanding/2011/em/c0em00451k ; Defra volatility report https://uk-air.defra.gov.uk/assets/documents/reports/cat05/0607051327_PM_Volatility_Report.pdf
- BAM noise and heater: https://eprints.whiterose.ac.uk/id/eprint/223404/1/amt-18-817-2025.pdf ; https://www.contractsfinder.service.gov.uk/Notice/Attachment/0609003b-15b5-40c0-a9bc-ea87c7a65ccb
- Fidas: https://www.empa.ch/documents/56101/246436/Fidas_200_NABEL.pdf/93790947-135a-4575-a718-370316f506c5 ; https://uk-air.defra.gov.uk/assets/documents/reports/cat05/2509300425_2024_Ongoing_Particulate_Matter_Equivalence_Report.pdf
- China standards: https://www.mee.gov.cn/ywgz/fgbz/bz/bzwb/jcffbz/202201/t20220129_968586.shtml ; https://www.cnemc.cn/zlgl/zlkzzdsys/202308/W020230814380509128729.pdf ; https://stacks.cdc.gov/view/cdc/49634/cdc_49634_DS1.pdf
- Japan: https://www.env.go.jp/content/900403710.pdf ; https://www.env.go.jp/press/files/jp/13924.pdf
- Spatial CV of global products: https://www.nature.com/articles/s41467-023-43862-3.pdf ; Africa preprint https://arxiv.org/html/2604.22787
