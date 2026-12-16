# Audit 2: "Low-cost sensors distort the daily cycle" (2026-12-16)

Hostile referee audit (AMT standard). Read-only. Recomputations used scratch scripts in
`C:\Users\levi08\AppData\Local\Temp\claude\s\247379704668\scratchpad\audit_lcs\` (`colombo_audit.py`, `colombo_wind.py`,
`kandy_audit.py`, `yr.py`; outputs `colombo_result.json`, `kandy_result.json`). No repo file other than this report was
changed.

## 1. Verdict

**Does the project have evidence for the claim? Only partly, and the wrong part.**

- **What the project has.** One PurpleAir (29677, Gregory's Road, Colombo) against one BAM, the US Embassy instrument
  published twice on OpenAQ (7802 AirNow, 8054 StateAir). The two are about **2.9 km** apart, and the BAM sits near the
  coast. The hour-of-day ratio of sensor to BAM is real and stable:
  - raw `cf_1`, night (00–04 LT) over midday (12–15 LT), ratio of daily-normalised profiles: **1.24 [1.19, 1.28]**
    (7802 rows, 667 days, month-block bootstrap);
  - **1.15 [1.08, 1.22]** on the 8054 rows (260 days);
  - stable across years (1.14 to 1.32), across both Plantower channels (A 1.20, B 1.21), across a ±30 min timestamp
    shift, and whether or not BAM values ≤ 0 are kept.
- **But it is not mainly a night over-read.** Hour by hour, the normalised sensor/BAM ratio is:
  - **1.05–1.07** at 00–03;
  - **1.22–1.24 at the 05–06 dawn maximum of RH**;
  - **0.81–0.89 at 11–14**.

  So the "night over-read" in the ledger (F.162 R3) is mostly a **midday under-read**, plus a dawn spike.
- **Kandy cannot isolate the instrument.** The FECT sensors are not collocated with CEA:
  - Akurana is 8.5 km away by its recorded coordinates (not 12 km);
  - Hantana is about 3 km away but on a ridge, and its hourly changes are uncorrelated with CEA at every lag
    (first-difference r ≤ 0.07).

  The Kandy excess (Akurana ratio 1.68 [1.51, 1.92]) mixes the sensor with the site.
- **What the evidence supports.** "In one coastal pair 2.9 km apart, the sensor/BAM ratio varies by about ±20 % over the
  day." It does not support "Plantower sensors over-read at night in the humid tropics." Nor does it support the
  implied mechanism (hygroscopic growth). The hour effect survives within ERA5-RH bins, and the sensor's own RH never
  exceeds 85 %, so humidity was not shown to be the cause.

**Is the gap real? No.** Hour-of-day bias of PurpleAir/Plantower against FEM monitors is already published:
- **Campmier et al. 2023 (AMT 16, 4357)** reports PurpleAir vs BAM bias **by hour and season** in Delhi (US Embassy
  BAM-1020), Hamirpur and Bengaluru. Overestimates are worse at night and early morning, with Bengaluru peaking at
  07–08 LT, and the authors attribute them to hygroscopic growth.
- **Barkjohn et al. 2025 (Sensors 25, 1265)** reports that RH corrections leave hour-of-day bias, with PurpleAir
  "slightly more biased in the morning and at higher RH" at seven US sites.
- A Mumbai BAM collocation (EGU26-20864) reports night over-estimation and day under-estimation.
- Taiwan network calibrations already fit separate day and night models.

The statement "no published hour-by-hour study" (fact-check row I5) is **false**. What remains open is narrower and
incremental: a **multi-site, truly collocated, reference-type-stratified** estimate of the hour effect, conditional on
concentration and on inlet RH, across climates. The design is in §6. It is a reasonable short paper, not a gap.

## 2. Defects

| # | Severity | Defect | Evidence | Remedy |
|---|---|---|---|---|
| D1 | **Critical** | **Not a collocation.** The spec says reference 7802 is at "the same coordinates" as the sensor; it is the embassy BAM re-published by AirNow with the sensor's coordinates. The true separation is about 2.9 km (6.909/79.875 vs 6.913/79.849), with the BAM about 0.5 km from the sea and the sensor inland. | F.179(c); 7802 vs 8054 r 0.954, 88 % identical values. Midday is when the sea breeze brings marine and sea-salt air to the coastal BAM. The PMS5003 under-counts particles above ~1 µm, so a midday deficit at the coastal site is expected with no sensor humidity artefact at all. | Call it a **near-site comparison**. Drop "collocated" from F.162, F.168, the V5/V6 specs and every text. A test of the claim needs pairs within about 50 m (§6). |
| D2 | High | **The OpenAQ reference series is duplicated at half-hour spacing.** Each hourly value appears at :30 (the local-hour boundary) and again at the next :00, and `reference()` keeps both. The join uses only the :00 rows, so each BAM hour is paired with a sensor hour offset by 30 min. The ledger's "different hourly processing or timestamp offset; not checked" was this. | 7802: :30 row shifted +30 min equals the :00 row in 100 % of 22,531 pairs; 8054 in 92 %. The first-difference lag scan peaks at −30 min (r 0.555 vs 0.536 at 0). The ratio moves only 1.24 → 1.26 across ±30 min. | Keep one row per hour (the :30 stamps), state the hour-beginning or hour-ending convention, and pick the alignment by the lag scan before scoring. Impact here: minor. |
| D3 | High | **The estimand is a ratio of daily-normalised profiles.** That ratio is not invariant to an additive offset. A BAM with an intercept, or a label with a near-zero intercept (production Barkjohn ≈ 0.52·cf₁ − 1.1), inflates night/midday whenever midday is cleaner. This is why the production label's R3 (+0.22) collapses to +0.03 under C1 (F.168). | Raw cf₁/BAM median ratio rises with concentration: midday 0.78 → 1.28 and night 0.85 → 1.55 across BAM terciles. The offset-robust regression of BAM on cf₁ with an intercept and hour dummies gives the BAM **1.9 µg/m³ [1.6, 2.3] lower at night than midday for the same cf₁**: about 10 % of the mean, not 22–24 %. With ERA5 RH and cf₁×RH: 1.5 [0.7, 2.2]. | Report the hour effect from a model with an intercept and a concentration term: a log-ratio regression with a spline in log R, or the regression above. Report the ratio of ratios only as a description. |
| D4 | High | **Wrong framing: it is a midday under-read plus a dawn over-read, not a night over-read.** | Normalised sensor/BAM by band: 00–04 **1.075**, 05–06 **1.226**, 12–15 **0.868**, 18–22 0.996. Hourly profile in §3. | State the shape. Any physical claim must explain the dawn peak (RH maximum, temperature minimum, possible local morning sources) and the midday deficit (sea breeze and coarse sea salt at the BAM; sensor heating) separately. |
| D5 | High | **Humidity was never characterised where it matters.** The PurpleAir BME280 reads about 20 points low (5–95 %: 48–74 %; ERA5 74–90 %). F.162 R4's ≥ 85 % and 85–95 % bins are **empty**. F.168 C1 used sensor RH; V5 uses ERA5 RH from a coastal grid cell. Neither is inlet RH at the BAM. Within ERA5-RH bins night still exceeds midday (80–85 %: 1.49 vs 0.68; 85–90 %: 1.09 vs 0.70), so the hour effect is **not explained by RH**. | `colombo_result.json` `cf1_over_ref_by_rh_band`; sensor-minus-ERA5 temperature +5 °C at all hours. | Use reference-station met (RH, T) at the reference site, or correct BME280 RH via dew point and sensor T. Report the hour effect with and without RH. Do not attribute the hour effect to hygroscopic growth without that test. |
| D6 | Medium | **Reference behaviour unaudited.** The BAM type (1020?), its heater or RH control, and whether it is FEM-configured (PM2.5 cyclone, smart heater) are not documented. Hourly BAM noise is large; values are integer; non-positive values (51 unique hours, **30 at 00–05 LT**) are dropped. Literature reports hourly BAM over-reading at high RH (fact-check I4: +37 % at 85–100 % RH, Taiwan; also the IIT Delhi arXiv 2504.06615 note on heater limits above 90 % RH). | Lag-1 hourly difference SD 6.8 µg/m³; 99.8 % integer values. Dropping versus keeping ≤ 0 changes the ratio by 0.005. | Ask the Embassy/AirNow for instrument metadata. Repeat with a T640/T640x or a filter-based reference. If the BAM over-reads in humid nights, the sensor's true night excess is larger, so the sign of this bias must be stated. |
| D7 | **Critical (Kandy)** | **FECT vs CEA is not a sensor test.** Akurana is 8.5 km away (7.366/80.618 vs 7.291/80.634) in another valley town. Hantana is about 3 km away but a 738 m ridge site. | Raw cf₁ ratio of ratios: Akurana **1.68 [1.51, 1.92]** (241 days), Hantana 1.32–1.44 (alignment dependent). Hantana/CEA hourly first-difference r ≈ 0.00–0.07 at every lag; Akurana 0.28 at lag 0. Sensor night/midday 0.89–1.12 vs CEA 0.64–0.68 on the shared days. F.163 already says S4 "mixes instrument with site". | Use Kandy only as **consistent with** the Colombo shape, never as evidence. The only Kandy test is ≥ 30 days of collocation at the CEA inlet (continuation programme D8). |
| D8 | Medium | **The CEA instrument is undocumented, and its night record has a defect cluster.** All 463 zeros are flagged `PENDING`; **285 of them fall at 00–04 LT**. Runs of ≥ 6 identical hours (105 h) are almost all zeros, mostly at night. Values are 100 % integer. | CEA night/midday: zeros kept 0.726; dropped 0.768; stuck runs ≥ 3 h also dropped 0.774. **Timestamps are not the cause:** O3 peaks at 12 LT and is lowest at 06–07 in set1/set2 after the +05:30 shift (gotcha #106 holds for 2019–23), and the Akurana lag scan peaks at zero offset. | Ask CEA for the method (BAM/FEM?), the meaning of `PENDING`, and the zero policy (already pending task 0.1). Pre-specify zero and stuck handling. Quote the CEA night/midday as **0.73–0.77**, not 0.69–0.71. |
| D9 | Medium | **Sensor QC is too weak for an hourly-bias paper.** A/B screening is a relative 50 % rule on the ATM channels with no absolute floor; EPA uses ≥ 5 µg/m³ **and** ≥ 70 %. High RH is "informational only". Akurana's RH channel reads ≥ 99 % in **58 %** of hours (a failed or wet BME280), Hantana 13 %. The Colombo A/B median ratio drifts 1.00 → 1.06 (2023) → 1.16 (2024). | `calibrate_fect.add_qc_flags`; `kandy_audit.py` output. | Adopt the EPA A/B rule. Flag saturated-RH sensors as unusable for any RH correction. Report results by year and channel (done here: stable, 1.14–1.32). |
| D10 | Medium | **n = 1 pair.** The month-block bootstrap covers time but says nothing about other sensors, sites or references. The 8054 day set gives 1.15 against 1.24 for 7802 from the same BAM. | §3. | A general claim needs many pairs and a cluster bootstrap over pairs (§6). |
| D11 | Low | **Internal inconsistencies.** The spec says "same coordinates"; F.162 says "0 or ~3 km"; F.179 says 2.9 km. The V6 spec says "all label forms read nights 6–9 % high", while F.168 C1 gives +0.03 [0.00, 0.05]. Night bands differ: 00–04 vs 12–15 (F.130/F.162); 00–04 vs 12–14 (F.150); 00–05 (V5 bands). | Ledger. | Fix one definition (bands, local time, zero rule) and restate all numbers on it. |
| D12 | Medium | **KOALA is not independent evidence.** F.150's KOALA night > midday (1.15) is another Plantower record. It has indicative CIs only, and its calibration level is disputed (Priyankara 2021: 34.48 vs 24.5). "Low-cost vs low-cost" cannot isolate the sensor. | F.150, F.179(e). | Cite it as context, not as a line of evidence. |
| D13 | High (claim) | **Novelty overclaimed.** Fact-check I5 "no published hour-split study" is false. | §4. | Reframe as a multi-site collocated test of hour-dependence conditional on RH and concentration, and cite Campmier 2023 and Barkjohn 2025 as prior work. |

## 3. Recomputed hour-of-day ratios

**Colombo.** PurpleAir 29677 raw `pm2.5_cf_1` against BAM (OpenAQ 7802 :00 rows, production QC, days with ≥ 18 matched
hours, months with ≥ 10 days; 667 days, 29 months). The statistic is R(h) = mean daily-normalised sensor at local hour h
÷ mean daily-normalised BAM at h. The 95 % intervals come from a month-block bootstrap (500).

| LT | R(h) | LT | R(h) | LT | R(h) |
|---|---|---|---|---|---|
| 00 | 1.07 [1.04, 1.10] | 08 | 0.91 [0.89, 0.93] | 16 | 0.98 [0.94, 1.02] |
| 01 | 1.07 [1.04, 1.10] | 09 | 0.93 [0.91, 0.94] | 17 | 1.03 [0.99, 1.06] |
| 02 | 1.05 [1.02, 1.08] | 10 | 0.90 [0.88, 0.93] | 18 | 1.03 [1.00, 1.05] |
| 03 | 1.07 [1.02, 1.10] | 11 | 0.85 [0.82, 0.88] | 19 | 0.97 [0.95, 1.00] |
| 04 | 1.12 [1.08, 1.15] | 12 | 0.81 [0.78, 0.84] | 20 | 0.98 [0.95, 1.01] |
| 05 | **1.22 [1.18, 1.26]** | 13 | 0.89 [0.86, 0.92] | 21 | 0.99 [0.97, 1.03] |
| 06 | **1.24 [1.18, 1.29]** | 14 | 0.84 [0.82, 0.87] | 22 | 1.00 [0.97, 1.03] |
| 07 | 1.00 [0.98, 1.02] | 15 | 0.92 [0.88, 0.96] | 23 | 1.03 [1.00, 1.06] |

**Night (00–04) / midday (12–15) ratio of ratios:**

| case | value | days |
|---|---|---|
| raw cf₁ vs 7802 | 1.24 [1.19, 1.28] | 667 |
| ATM vs 7802 | 1.21 [1.17, 1.26] | 667 |
| production label vs 7802 | 1.26 [1.19, 1.31] | 667 |
| raw cf₁ vs 8054 | 1.15 [1.08, 1.22] | 260 |
| ±30 min shift | 1.24–1.26 | — |
| BAM ≤ 0 kept (clipped) | 1.25 | — |
| midday onshore wind > 1 m/s | 1.25 [1.20, 1.29] | 585 |
| midday weak or offshore wind | 1.20 [1.16, 1.30] | 109 |
| SW monsoon | 1.24 [1.17, 1.30] | — |
| NE monsoon | 1.21 [1.18, 1.25] | — |
| inter-monsoon | 1.27 [1.20, 1.35] | — |
| 2022 / 2023 / 2024 | 1.14 / 1.24 / 1.32 | — |

**Offset-robust estimate.** Model: BAM = a + b·cf₁ (+ RH terms) + hour dummies, with a month-cluster bootstrap. The
night-minus-midday hour effect on the BAM at fixed cf₁ is **−1.94 [−2.28, −1.58] µg/m³** without RH and
**−1.51 [−2.23, −0.74]** with ERA5 RH and cf₁×RH. The mean BAM is 18.6 µg/m³.

**Kandy.** Raw cf₁ against the CEA AAQMS, 2019–23 (set1/set2, `t_local`), days with ≥ 18 shared hours; intervals from
a month-block bootstrap.

| sensor | distance / setting | days | sensor N/M | CEA N/M | ratio of ratios |
|---|---|---|---|---|---|
| Akurana 12451 | 8.5 km, valley town | 241 | 1.08 | 0.64 | **1.68 [1.51, 1.92]** |
| Hantana 33495 | ~3 km, ridge 738 m | 216–217 | 0.89–0.98 | 0.67–0.68 | 1.32–1.44 [1.15, 1.66] |

(N/M = night/midday.) The production label gives the same ratios: it is affine in cf₁, and dropping hours with a
non-positive label barely changes the selection. These Kandy ratios are site plus instrument and cannot be read as a
sensor bias.

## 4. Existing literature (hour-of-day or night/day bias of Plantower/PurpleAir against references)

The "Checked" column says how far each source was read: **yes** means the page or abstract was read this session;
"memory" means it is cited from memory and must be checked before citation.

| Study | Sensor / reference / site | What it shows on the daily cycle | Checked |
|---|---|---|---|
| Campmier et al. 2023, AMT 16, 4357 | PurpleAir PA-II vs BAM-1020 (US Embassy Delhi), BAM-1022 (Hamirpur, Bengaluru); multi-season | Uncalibrated bias **by hour and season**: over-estimates in humid post-monsoon/winter, worse at night and early morning; Bengaluru daytime bias > +25 % except monsoon, peak 07–08 LT; pre-monsoon under-read ×2–6 (coarse dust). Data on Dryad (doi 10.6078/D1RQ70). | yes (abstract and body) |
| Barkjohn et al. 2025, Sensors 25, 1265 | 6 sensor types incl. PurpleAir vs T640/T640x (TEOM at Phoenix); 7 US sites, 2019–21 | Corrected sensors keep bias that varies **by hour of day and season**; PurpleAir more biased in the morning and at higher RH; some sensors invert the evening low. Data DOI 10.23719/1531918. | yes |
| Phuleria et al., EGU26-20864 (abstract) | LCS vs BAM, Mumbai | Day (RH ≤ 70 %, T > 20 °C): under-estimate; night (RH > 70 %, T < 20 °C): over-estimate. | yes (abstract only) |
| Henderson (US EPA), AAAR 2023 slides | PurpleAir fusion | "Humidity varies with time of day and may need more complex correction". | yes (search excerpt) |
| EDF 2020, *State of Play of LCS for PM2.5 in India* | PurpleAir vs BAM, Delhi | Diurnal plots: PurpleAir ~20–25 % above BAM; hourly BAM imprecise. | yes (search excerpt) |
| Taiwan AS-LUNG / AirBox network calibration (Sensors 2020, PMC7506620) | PMS3003/5003 vs Taiwan EPA | Separate **day and night** correction models. | yes (search excerpt) |
| Barkjohn et al. 2021, AMT 14, 4617 | PurpleAir vs FRM/FEM, 16 US states | US-wide correction, fitted on **24-h** data; no hour analysis found. | yes |
| Raheja et al. 2023, EST 57, 10708 | PurpleAir, Clarity, Modulair vs Teledyne (T640), Accra | Biased high; hour-specific results not seen. | partial |
| Zheng et al. 2018, AMT 11, 4823 | PMS3003 vs BAM/TEOM, Durham and Kanpur | Error falls with concentration; no RH correction. | partial |
| Malings et al. 2020, AS&T 54, 160 | PurpleAir, MetOne NPM vs BAM, Pittsburgh | Composition-based hygroscopic correction; seasonal. | partial |
| Hagan & Kroll 2020, AMT 13, 6343 | Mie-theory model of OPCs/nephelometers | RH is the largest uncertainty for hygroscopic aerosol. | partial |
| Crilley et al. 2018, AMT 11, 709; Crilley et al. 2020, AMT 13, 1181 (Nairobi) | OPC-N2 (not Plantower) | κ-Köhler RH correction; humid-hour over-read. | memory |
| Jayaratne et al. 2018, Environ. Pollut. 240 | PMS1003, Brisbane | Over-read above ~75 % RH and in fog. | memory |
| Giordano et al. 2021, J. Aerosol Sci. 158 | Review | RH, composition and size drive LCS error. | memory |
| Kar/IIT Delhi, arXiv 2504.06615 | LCS vs BAM, New Delhi winter | Sensors read high; RH peaks ~07 LT; BAM heater limits above 90 % RH. | yes (excerpt) |

## 5. Usable datasets

| Dataset | Access | Size / resolution | Climate | Licence | Fit for a tropical night test |
|---|---|---|---|---|---|
| Campmier 2023 (Delhi embassy BAM-1020, Hamirpur, Bengaluru BAM-1022 + PurpleAir) | Dryad doi 10.6078/D1RQ70 (login to download) | 880 KB xlsx; resolution **not stated**, check | semi-arid/subtropical; Bengaluru tropical savanna | Dryad terms (normally CC0); verify | Good if hourly; true collocation |
| EPA long-term six-sensor dataset (Barkjohn 2025) | EPA ScienceHub DOI 10.23719/1531918; data.gov | hourly, 7 US sites, 2019–21 | AZ, CO, DE, GA, NC, OK, WI; humid subtropical only GA, NC | US Government (public domain) | Control climates; T640 reference |
| Barkjohn 2021 correction dataset | ScienceHub DOI 10.23719/1522388 | **24-h only** | US | public domain | **Unusable** for hourly |
| US AQS/AirNow FEM hourly + PurpleAir sensors sited at AQS stations | AQS API / AirNow; PurpleAir API (key) | hundreds of pairs, hourly | includes FL, HI, PR, Gulf coast | AQS public domain; PurpleAir data terms (research use with attribution; verify) | Best large humid sample with T640 and BAM; selection by distance ≤ 50 m |
| US State Dept embassy BAMs (AirNow DOS) + nearby PurpleAir/AirGradient | AirNow DOS hourly; OpenAQ; PurpleAir API | ~60 posts; hourly | many tropical (Colombo, Dhaka, Kampala, Accra, Lagos, Abuja, Hanoi, Jakarta, Kolkata, Chennai) | public domain + provider terms | Mostly **not collocated** (km); usable only for pairs within ~100 m; Colombo ends 2025-02 |
| OpenAQ reference + LCS pairs (AirGradient, Clarity, PurpleAir where federated) | OpenAQ API v3 / S3 archive (unsigned) | hourly; global | wide | per provider, mostly CC BY 4.0 | Screen by distance; beware the half-hour duplication (D2) |
| Taiwan EPA stations (BAM) + AirBox/LASS (PMS5003) | Taiwan open data portals | thousands of sensors, hourly, since 2016 | humid subtropical/tropical (south) | Taiwan Open Government Data Licence | **Strong humid candidate**; some AirBoxes sit at EPA stations |
| AirQo Kampala collocations (BAM-1022, 2 sites) | AirQo platform / request | hourly, multi-year | tropical highland | not confirmed open; request | Good if released |
| South Coast AQMD AQ-SPEC field evaluations | reports public; raw data on request | ~2 months per sensor, 1–5 min | semi-arid | reports public | Weak (short, dry) |
| India CPCB CAAQMS + CSTEP/other collocations | CPCB portal; CSTEP 2025 report | hourly | tropical/subtropical | unclear | Possible; documentation uneven |
| Project: CEA Kandy hourly + FECT | local (`data/external/cea/`) | 21,525 h | humid tropical valley | CEA academic-use agreement pending | **Not collocated**; consistency only |

## 6. Study design: "Hour-dependence of Plantower bias against collocated references across climates"

**Hypotheses (registered before any pair is scored).**
- **H1.** After a concentration-aware, RH-aware correction fitted without hour terms, the residual log ratio of
  Plantower-based sensor to reference has a non-zero hour-of-day component. Primary contrast:
  Δ = θ(00–05 LT) − θ(12–15 LT).
- **H2.** Δ increases with night-time inlet RH. Humid-tropical pairs (Köppen A) show a larger Δ than temperate or arid
  pairs.
- **H0 for each** is an equivalence margin of |Δ| < 0.05 (5 %).

**Estimand.** For pair p, model log(S/R) = f(log R) + g(RH) + θ_p(h) + ε, where f is a spline in reference
concentration (this removes the offset artefact, D3), g is RH from the reference site's met, and θ_p is a cyclic
hour spline. Report the population mean of θ(h) and Δ, the between-pair SD, and Δ split by climate class and by
reference type.

**Data and inclusion.**
- Pairs with the sensor within **50 m** of the reference inlet (primary); 50–500 m as a sensitivity; kilometre-scale
  pairs such as Colombo excluded.
- At least 90 days with ≥ 18 h/day.
- EPA A/B QC (|A−B| ≥ 5 µg/m³ and ≥ 70 % → drop); sensors with saturated RH dropped.

Sources: US AQS-sited PurpleAirs (humid subtropical and tropical subset), Taiwan AirBox at EPA stations, Campmier
2023, AirQo if released, EPA six-sensor (control).

**Confounder controls.**
1. **Distance.** Primary analysis on ≤ 50 m pairs. Within-network spatial variance is estimated from reference–reference
   pairs at the same distances, so the share explicable by site can be stated.
2. **RH source.** Reference-site RH and T are primary. Sensor BME280 RH is corrected through its dew point at ambient
   T and used only as a sensitivity. ERA5 is a fallback, flagged as such.
3. **Reference type.** Stratify T640/T640x (optical; known +~2 µg/m³ offset before the 2023 firmware), BAM-1020/1022
   (hourly RH and heater artefacts, negative values) and TEOM-FDMS. The main claim must hold in the **T640 stratum**,
   where the reference has no water-uptake artefact on the tape. In the BAM stratum, report negatives kept vs clipped.
4. **Time alignment.** Each pair gets a first-difference lag scan (−90 to +90 min), with the alignment rule fixed in
   advance. Duplicate stamps are removed (D2).
5. **Composition and coarse mode.** Report Δ by season and by PM2.5/PM10 ratio where PM10 is collocated. Sea-salt and
   dust hours are a named sensitivity.
6. **Sensor heating.** Sensor-minus-ambient T is a covariate.

**Statistics.**
- Mixed model with pair random effects for θ(h).
- Cluster bootstrap over **pairs** (2,000 draws), and a month-block bootstrap within pair.
- Δ significance by the interval; Holm correction across the climate × reference strata.
- Power: the Colombo-sized effect (≈ 0.1–0.2 in log, between-pair SD unknown) needs ~30 pairs for a ±0.05 interval if
  the between-pair SD is ≈ 0.12. Run a pilot on 5 pairs to estimate the SD before fixing N (pilot pairs excluded from
  confirmation).

**Registration.**
- Lodge on OSF before downloading confirmation pairs (night-window download, per project rules). The registration
  fixes:
  - pair-selection code, QC, bands, the alignment rule, model formulas and margins;
  - a frozen-code sha and a parity test against the Colombo near-site pair as a worked example (reported, not scored).
- The Kandy-specific confirmation remains the CEA-inlet collocation of 3–4 PurpleAirs for ≥ 30 humid days, with
  identical rules.

**What the project may say now.**

> "Against a BAM about 3 km away in Colombo, one PurpleAir's sensor/reference ratio varied by about ±20 % over the day
> (low at midday, high at dawn). This is consistent with published hour-of-day bias of Plantower sensors (Campmier et
> al. 2023; Barkjohn et al. 2025). At Kandy, sensor and site effects cannot be separated."
