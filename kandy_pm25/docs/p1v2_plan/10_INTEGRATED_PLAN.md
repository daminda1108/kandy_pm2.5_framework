# Paper 1 v2 — integrated, decision-complete plan (chair's synthesis, 2026-12-17)

**Status.** AI planning draft for the author. Nothing is lodged; no PM2.5 result of the new panel exists. Every number
below that is not a rule is either a **planning number** from the retired old frame (marked **[plan]**) or a
**design assumption** to be re-measured in discovery (marked **[recheck]**). None may be quoted as a finding.

**Inputs.** `00_BRIEF.md`; `01_meteorology_climatology.md`; `02_emissions_human_activity.md`;
`03_statistics_design.md`; `04_geography_siting.md`; `05_measurement_data_free_estimate.md`;
`docs/p1v2_DECISION_2026-12-17.md` with amendment 1. Lead's rulings: CAMS **Cy49R1 = 2024-11-12** and **Cy50R1 =
2026-05-12** (verified twice); the author's direction (start from zero sensors, add stations, account for every
significant factor) is binding. The author has authorised acquiring any data, software or tools; downloads run only in
the night window (00:05–06:45). CmdStan + cmdstanpy are scheduled to install tonight.

**Checks the chair ran** (scratch: `C:\Users\levi08\AppData\Local\Temp\claude\s\247379704668\scratchpad\p1v2_plan\integrated\`):
`stats/panel_tradeoff.py` re-run (reproduces expert 03's §3 table exactly); `power_hm1.py` (new: H-M1 two-sided power at
the Holm steps; H4 at α = 0.01); code read of `geo_analysis.py`, `k0_diag.py`, `emis_q.py`, `power_curve.py`; the
existing `scripts/p1v2_panel.py`. Corrections to expert claims are collected in §17.

---

## 0. The plan in fifteen lines

1. **Question.** For a city's population-weighted daily PM2.5, how does the error fall from **k = 0** (the best free
   estimate, built with nothing from the city's network) through k = 1, 2, 3, 5 reference stations; how does that curve
   vary between networks, between days and with siting; and can it be predicted for a new city?
2. **Truth is drawn first and never moves.** Per city, 5 seeded truth partitions; within a partition the truth set,
   its GHSL weights and its valid days are identical for every k, arm and draw. Inputs come only from the pool of
   sites > 2 km from every truth site.
3. **k grid {0, 1, 2, 3, 5}** primary; **k = 8** exploratory subpanel; k = 4, 6, 10, 12 not computed.
4. **Nested panels** P1 ⊇ P3 ⊇ P5 ⊇ P8; every curve is shown on a balanced panel (same cities at every k).
5. **k = 0 = F\*** chosen on discovery among F1 (LONO LightGBM, frozen features incl. calendar, GFAS, EDGAR), its
   ridge fallback, and F0 (raw CAMS, population-weighted over the urban centre). ACAG, GHAP, MAIAC, VIIRS AOD and
   GEOS-CF are sensitivity arms only.
6. **Station arms under one information clock:** M_k (read the k stations), R_k (F\* recalibrated on days < t;
   strict-subset "campaign" arm), X_k (LONO-weighted blend of M_k and R_k). Operator siting and a neighbouring-city arm
   are pre-specified beside random siting.
7. **Window:** scoring 2023-07-31 → **2026-05-11** (one CAMS covariate for Cy49R1); 2026-05-12 → 06-30 (Cy50R1) is a
   labelled out-of-era check.
8. **Draws:** 5 partitions × 100 nested orderings; **mean MSE over draws, then log**.
9. **Family 1 (Holm, 5 tests, on confirmation networks):** H1 first station beats F\*; H2 fusion beats reading;
   H3 new-network prediction interval calibrated; H4 stations 2–3 add ≥ 10 % MSE reduction; H-M1 the first station's
   value differs between stagnant and ventilated days (within city, two-sided).
10. **Family 2 (gated on H1):** operator vs random siting at k = 1; ≤ 2 between-city moderators; ≤ 1 more day-level
    moderator. Everything else exploratory.
11. **Noise:** H1–H3 raw (conservative); H4, H-M1 and every shape parameter noise-corrected, raw as sensitivity.
12. **Models:** per-k three-level random-effects meta-analysis (R `metafor`, REML, t on networks − 1 df, CR2
    cluster-robust check); hierarchical saturating curve in raw Stan via **cmdstanpy + CmdStan**.
13. **Split:** network-level discovery D (~40 %) / confirmation Cn by seeded re-randomisation balanced on region,
    climate, income and panel shares; every previously scored network forced to D.
14. **Freeze gates** with git tags; an independent code review and a synthetic recovery test before the code freeze;
    the scorer refuses Cn until `REGISTERED.json` exists.
15. **2027** is a pre-registered prospective replication (default; co-primary is an author decision, §16).

---

## 1. Disagreements resolved (the decision register)

| # | issue | positions | **decision** | reason |
|---|---|---|---|---|
| D1 | truth relative to input | decision: ≥ 2 km from *the* input; 03/04/05: fixed across k | **truth drawn first per partition; pool = sites > 2 km from every truth site; fixed for all k, arms, draws** | otherwise the target changes with k (a listed failure); costs ≈ nothing (04: ±1 city) |
| D2 | how to block | 03: whole 2-km clusters; 04: discard sites within 2 km of truth | **04's rule** (sequential truth draw with truth sites ≥ 2 km apart; non-truth sites within 2 km of a truth site are unused in that partition) | single-link 2-km clusters can chain through dense networks; 04's rule cannot |
| D3 | truth size | 03: clip(⌊n/3⌋,3,8); 04: 3, and 5 for k ≥ 5 | **m_T = 3 for cities whose deepest k is ≤ 3; m_T = 5 for cities entering k = 5 or 8**; sensitivities: m_T = 3 for all, and 03's rule | lead asked for minimums by k; m_T = 5 cuts truth noise 0.34 → 0.23 of one-station error [plan, 04] where the curve is flattest |
| D4 | truth-day validity | 02: ≥ 80 % weight; 05: ≥ 70 % weight & ≥ 3 sites; 03: ≥ ⌈2/3 m_T⌉ sites | **≥ 80 % of the fixed weight present** (with the 50 % cap this implies ≥ 2 sites); sensitivities 70 % and complete-case | lead's rule; anomaly form handles the rest |
| D5 | weights | decision: GHSL Voronoi, epoch 2020; 02/04: epoch 2025 | **GHS-POP R2023A epoch 2025, 100 m; Voronoi over truth sites clipped to the UC; cap 50 % (iterative); fixed over the window**; epoch 2020, equal weights, LandScan 2023, WorldPop as sensitivities | window midpoint is 2025 |
| D6 | background-only truth | 04: primary where metadata; 05: exclude known traffic/industrial; 02: exclude industrial, traffic if ≥ 3 background remain | **industrial (declared or derived) excluded from truth and from input draws; traffic (declared, else derived) excluded from truth, kept in input draws. This "background truth" is primary IF, at panel freeze, it keeps ≥ 80 % of P1 cities and ≥ 90 % of networks; else primary = all-type truth minus industrial, and background truth becomes the sensitivity** | the rule is decided on metadata counts only, before any scoring; it keeps "population-weighted" from meaning "kerbside" without letting siting metadata silently reshape the panel |
| D7 | k grid | 03: {0,1,2,3,4,5,6,8,10,12}; 04: {0,1,2,3,5}+8; 05: {0,1,2,3,5,8} | **{0,1,2,3,5}; k = 8 exploratory subpanel; drop 4, 6, 10, 12** | 12 has ≤ 2 tropical cities and ≤ 6 networks [plan]; fewer grid points = fewer forking paths; 5 points identify the curve |
| D8 | completeness | old: all-days; 04: per-site | **per-site eligibility: ≥ 50 % valid local days in the primary window** (sensitivity 30 %, 70 %); uptime stays inside the estimand via gap rules | all-days completeness drove ~75 % of attrition (04) and selects networks by outage history |
| D9 | draws | decision: median over draws; 03: mean MSE then log; 04: median | **mean MSE over (partition × ordering), then log**; median-of-draws as sensitivity | the estimand is the expected loss of random siting; a median of per-draw ratios answers "the typical site", which the operator arm covers |
| D10 | operator arm | 04: co-primary; 03: paired secondary | **pre-specified estimand reported beside random on every curve; its k = 1 contrast is tested in gated family 2** | its planning effect (−0.23) was measured with a site-drawn truth and a site centroid, which favours the central site geometrically (§17); it earns a confirmatory test, not co-primary status |
| D11 | window end | 01: end 2026-05-11; 05: keep June + covariate | **end primary scoring 2026-05-11**; score 05-12 → 06-30 as a labelled out-of-era check | 7 weeks of a new cycle, all in May–June, confound the cycle with season; the cycle covariate cannot be learned |
| D12 | ACAG / GHAP | 05: ACAG sensitivity; 01: ACAG/GHAP for UIR | **both excluded from primary F1 and from confirmatory moderators**; F1-ACAG is a sensitivity arm; UIR is exploratory and labelled "monitor-informed"; EDGAR local share is the admissible stand-in | both are calibrated against ground monitors that include target networks (gotcha #73); GHAP daily also ends 2022 |
| D13 | burn-in | 03: 90 d; 05: 30 d | **30 days** (city's first truth day + 29) unscored for all arms; R_k shrinks toward F\* (n₀ = 14) | the shrinkage makes a long burn-in unnecessary; window is short |
| D14 | noise correction | 03: corrected for shape only; 04/05: co-primary/primary | **H1–H3 raw; H4, H-M1, φ, γ, θ_∞, k₅₀ corrected; the other version always shown** | raw is conservative for H1–H3 but manufactures diminishing returns for shape (04) and spurious stratum contrasts for H-M1 |
| D15 | 2027 arm | 03: co-primary; decision: replication | **registered prospective replication (default)**; co-primary is author decision A1 | co-primary would hold the paper until 2028-Q2 |
| D16 | H-M1 | 01: into Holm; 03: gated family | **in family 1**, two-sided, with the D-power demotion rule (§9.4) | lead's ruling; power is honest only if the demotion rule is pre-committed |
| D17 | HDD base | 01: 18 °C; 02: 15.5 °C | **Eurostat definition**: HDD = 18 − T̄ if T̄ ≤ 15 °C, else 0; CDD = T̄ − 21 if T̄ ≥ 24 °C, else 0 [verify against Eurostat before freeze] | a published standard ends the argument |
| D18 | burning-day flag | 01: MERRA-2 smoke ratio; 02: GFAS top decile | **strata from MERRA-2** (independent of CAMS); **GFAS is an F1 input** | a stratum should not be built from the free estimate's own input |
| D19 | city polygon | decision: SMOD class 30 epoch 2020 (+1 km in code); 04: UCDB R2024A + 2 km | **GHS-UCDB R2024A (2025 delineation) + 2 km buffer**; diameter cap 60 km | attributes ship with the polygons; buffer keeps fringe monitors |
| D20 | QC lower bound | code: ≤ 0 → NaN; 05: keep ≥ −5 | **keep hourly ≥ −5; drop day if daily mean < −1** | zeroing negatives biases clean sites high |
| D21 | Cn freshness | decision: non-fresh to D | **network-level freshness**, with a pre-committed fallback (§12.1) | the old work touched most OpenAQ networks; the fallback keeps Cn non-empty without a post-hoc choice |
| D22 | H3 test | decision: coverage ≥ 70 % of Cn cities, binomial | **network-weighted coverage of the 80 % PI; success = point ≥ 0.70 AND the Holm-level lower network-bootstrap bound > 0.60** | cities cluster in networks; a city-level binomial ignores that and is nearly powerless at n ≈ 30 |
| D23 | software | 03: R + brms; coordinator: cmdstanpy | **cmdstanpy + CmdStan for the curve (raw `.stan`); R + `metafor` + `clubSandwich` for the confirmatory meta-analysis** | see §11.3: no validated Python implementation of three-level REML with t-tests on network df and CR2; writing one would be the "degraded stand-in" the hard rule forbids. brms is not needed |

---

## 2. Units, sites and QC

### 2.1 City, network, site

- **City** = GHS-UCDB R2024A urban centre (2025 delineation); sites inside the polygon or within 2 km of its edge;
  maximum site-to-site diameter 60 km; ≥ 5 merged sites; ≥ 180 scored days.
- **Network** = provider family × ISO-3166 alpha-2 (asserted by `network_label`); EEA split by country; Brazil =
  operating state agency × BR; one network = one inference cluster.
- **Reference grade** by provider allow-list (existing `provider_family`). Low-cost sensors excluded everywhere.
- **Merge:** < 100 m or identical coordinates → one site; duplicate feed = r ≥ 0.98 AND |bias| < 5 % AND ≥ 60 shared
  days AND ≤ 1 km (complete linkage; existing code).
- **One feed per network** (05 §4 `source_precedence`): US from **AQS hourly 88101 with the 2024 T640 alignment**
  (never AirNow/OpenAQ copies); EU from EEA E1a then E2a; BR MonitorAr dropping `IV`/`IN`; JP/KR/IN/TH/TW/HK/CL/PE
  from the OpenAQ archive as ingested; CN from the local CNEMC archive (CST-as-UTC converted, exact duplicates dropped).
- **Version flag** per station-hour: `validated | provisional | unknown`.

### 2.2 QC (changes required to `scripts/p1v2_panel.py`)

| rule | current code | **change** |
|---|---|---|
| hourly lower bound | ≤ 0 → NaN | keep ≥ −5 µg m⁻³; daily mean < −1 → drop day |
| sentinels | −9999, 9999 | add −999, 999.9; drop any value ≥ 500 repeated in > 0.5 % of a station's hours; drop hours > max(500, 20 × station median) unless ≥ 2 other city sites exceed 5 × their medians that hour |
| zero-clipping | — | flag station if share(=0) > 1 % and share(<0) = 0 in a negatives-reporting network; `clipped` recorded (exploratory moderator) |
| site-day | ≥ 18 valid local hours | ≥ 75 % of the hours of the local day (18/24, 17/23, 19/25 on DST days) |
| site eligibility | ≥ 180 complete days | ≥ 50 % valid days in 2023-07-01 → 2026-05-11 |
| coherence screen | — | drop a site whose median daily log-correlation with the other sites of its city is < 0.5 (04 T5; sensitivity 0.3); frozen code, run blind inside the panel build, outputs only the dropped-site list |
| city unit | SMOD epoch 2020 + 1 km | UCDB R2024A + 2 km |
| `scored_days` (R8) | relative to an input site | relative to the fixed truth of §3 (day valid if ≥ 80 % truth weight present) |
| network cap | 6, size-blind hash | keep 6 per network in primary panels, size-blind seeded hash (as coded); uncapped = sensitivity |
| ozone phase, flat runs, level band [1/3, 3] | as coded | keep |

Local calendar days (IANA zone per city) for PM and for every driver: each driver is aggregated over **exactly the UTC
hours that make up the city's local day**.

---

## 3. The truth

**Per city c, for each of R = 5 seeded partitions r (seeds in the panel-freeze manifest):**

1. Eligible truth sites: background-truth rule D6 (declared class where it exists; else the derived class of §10.6).
2. **Draw T_r** sequentially, m_T sites (D3), stratified by population tercile of the sites' Voronoi cells (all
   eligible sites, GHS-POP 2025): one draw per tercile in turn, falling back to a plain draw when a tercile is empty;
   each new truth site must be ≥ 2 km from the truth sites already drawn.
3. **Pool Π_r** = sites (any eligible class except industrial) > 2 km from every site of T_r. Non-truth sites within
   2 km of a truth site are unused in that partition (counted and reported).
4. **Weights** w_s: GHS-POP R2023A epoch 2025 (100 m), Voronoi cells of the truth sites only, clipped to the UC polygon,
   iterative cap at 50 % with proportional redistribution. Fixed for the whole window.
5. **Composite** (05 §3.3, without leave-one-year-out, because the truth is not fitted to anything):

   `T_r(d) = Σ_s w_s·m_s(mon(d)) + Σ_{s present} w_s·a_s(d) / Σ_{s present} w_s`, with `a_s(d) = y_s(d) − m_s(mon(d))`,

   m_s(mon) = the site's mean over valid days of that calendar month in the primary window (fallback: window mean if
   < 10 valid days). On days with all truth sites present this is exactly Σ w_s y_s(d).
6. **Valid truth day:** present sites hold ≥ 80 % of the weight.
7. **Coverage diagnostic** (02): share of UC population within 5 km of a truth site; cities < 0.5 flagged and dropped
   in a sensitivity.

**Feasibility and panel membership.** For a city, try in order (k_city, m_T) = (8, 5), (5, 5), (3, 3), (1, 3). A city
gets the first k_city for which rejection sampling (≤ 200 attempts) yields 5 partitions with |Π_r| ≥ k_city + 1. One
set of partitions per city serves every k ≤ k_city. So **P1 ⊇ P3 ⊇ P5 ⊇ P8** by construction, and the truth never
depends on k.

**Truth noise σ²_T** (per partition, then averaged like the MSEs): delete-one-site **jackknife** variance of the
composite, averaged over valid days (works at m_T = 3; primary). Split-half (weight-balanced halves, 50 seeded splits)
as a check where m_T ≥ 4. Both include genuine spatial sampling error, which is intended: the composite estimates the
population-weighted field.

---

## 4. The k grid, panels and coverage

| panel | k used | city requirement | m_T | role | planning size **[plan]** |
|---|---|---|---|---|---|
| P1 | 0, 1 | 5 partitions with pool ≥ 2 | 3 (5 if in P5) | H1, H2, H3, H-M1, operator contrast | 03: ≈ 90 cities / ~25 networks; 05: ≈ 50 cities at k ≤ 2 |
| P3 | 0–3 | pool ≥ 4 | 3 or 5 | H4; primary curve (balanced) | 03: 45–50 / 16–18 networks; 04 (old census, all-days rule): 22 |
| P5 | 0–3, 5 | m_T = 5, pool ≥ 6 | 5 | registered secondary curve to k = 5 (balanced) | 03 ×0.8: ~25; 05: ~40 |
| P8 | 0–3, 5, 8 | m_T = 5, pool ≥ 9 | 5 | **exploratory** asymptote; the k ≤ 5 curve is re-drawn on P8 itself | 12–30 cities, ≤ 10 networks, ≤ 2 tropical |

The three expert estimates differ because they apply different rules; all are replaced by the real counts at the panel
freeze. **Pre-committed contingencies (decided on metadata only, at the panel freeze):**
- if P3 has < 10 networks, H4 moves to registered secondary;
- if P5 has < 8 networks, the k = 5 curve is exploratory;
- if P8 has < 5 networks or < 10 cities, k = 8 is dropped and reported as infeasible.

**Selection check (registered):** θ(1) estimated on P1, P3 and P5; if P3's differs from P1's by > 0.105 (the SESOI),
the paper states that the curve beyond k = 1 describes dense networks. `log(sites per km²)` enters every curve model as
a nuisance covariate.

---

## 5. The arms

**One information clock for every arm.** On scored day t an arm may use: free streams through day t; the k input
stations' data through day t; parameters fitted on **other networks** (LONO) or on **this city's days < t**. The k input
stations are the only local stations it may read or fit on. Enforced by an `InfoSet` object (§14.3).

### 5.1 The free estimate (k = 0)

- **F0** — raw CAMS NRT PM2.5, **population-weighted mean over the UC** (GHS-POP 2025 weights on the CAMS cells),
  local-day mean. Centroid point = sensitivity. For each UTC hour use the most recent run initialised at or before that
  hour (leads 0–11 of the 00/12 UTC runs) [verify the GEE asset's runs and step].
- **F1 (primary candidate)** — LightGBM, hyperparameters fixed a priori (500 trees, learning rate 0.03, num_leaves 15,
  min_data_in_leaf 200, feature_fraction 0.8, bagging 0.8, `n_jobs` pinned), monotone +1 on CAMS PM2.5 day mean, L2 loss
  on the linear scale, **5 seeds, predictions averaged**. Trained leave-one-network-out on every other network's cities
  with ≥ 3 merged sites (label = the same composite built over all their sites; ≤ 10 cities per network; city weight 1).
- **F1-linear** — ridge on the same features (pre-declared fallback).
- **F\*** = the one of {F1, F1-linear, F0} with the lowest network-weighted LONO MSE on D; within 2 % → F1. Frozen at
  registration. F0 is reported on every curve regardless.
- **Sensitivity arms (never F\*):** **F1-ACAG** (+ ACAG V6.GL.02.04 2019–2023 mean, population-weighted over the UC:
  "how much of a station's value a satellite–ground product already holds"); **F1+** (+ MAIAC AOD with gap indicator,
  + GEOS-CF v1/v2 with version flag; Terra ended 2026-12, so never for 2027); **F1-region** (leave-one-UN-M49-subregion-out).

**F1 feature list (frozen; all exist for a city with no monitor and for 2027).**

| group | features (local day unless noted) | source |
|---|---|---|
| CAMS | PM2.5 mean, max hour, 3-day trailing mean, ratio to 30-day trailing mean; PM10; AOD550 total, dust, organic matter, BC, sulphate | `ECMWF/CAMS/NRT` (~0.4°), population-weighted over UC |
| CAMS cycle | `cams_cycle` ∈ {48R1 (< 2024-11-12), 49R1 (≥ 2024-11-12)}; 50R1 present only in the out-of-era check and 2027 | ECMWF change log |
| ERA5 | BLH mean and min (00–06 local); T2m; RH from T2m, d2m (Magnus); 10 m speed, u, v; total precipitation (ERA5 hourly, already per-hour); SSRD; MSLP; 24 h ΔT2m | `ECMWF/ERA5/HOURLY`, 0.25°, population-weighted |
| fire | GFAS v1.2 PM2.5 fire emission summed within 100 km and 300 km of the population centroid, day t and t−1 | ADS `cams-global-fire-emissions-gfas`, 0.1° daily |
| calendar | day-of-year sin/cos; day of week (per-ISO weekend table); national + subdivision public holiday (`holidays` 0.107, pinned); fireworks/festival flag (`fireworks_days.csv`, both local dates for NYE, Diwali, LNY eve) | free |
| emissions (static) | EDGAR v8.1 2022 PM2.5 total emission density in UC (t km⁻²); sector shares RCO, TRO, ENE, IND, AWB; local-share L = E_UC / E_100 km disk | EDGAR v8.1, 0.1° |
| population / form (static) | log UC population, UC area, built-up share, built-up m² per inhabitant, polycentricity count, population within 25 km, population-weighted VIIRS VNL radiance (2023), OSM major-road length density | GHS-UCDB R2024A, GHS-POP/BUILT-S R2023A, VNL v2, Geofabrik |
| geography (static) | relief P95−P5 (UC + 10 km), closure index, distance from population centroid to coast, \|latitude\|, Köppen main class | Copernicus GLO-30, Natural Earth 10 m, Beck et al. 2023 |
| economy (static) | World Bank income group FY2026 (HIC/non-HIC); GDP per capita PPP 2023 | World Bank |

**Coverage assertion** (gotcha #82, `require_covers` pattern): `p1v2_free.py` asserts that F1's matrix contains every
column of the frozen list; an omission is allowed only through `allow={col: reason}` at the call site and is printed in
the run manifest. It also asserts (a) every column carries a provenance tag and none derives from a PM2.5 measurement,
(b) no column from the inadmissible list (ACAG, GHAP, van Donkelaar, CAMS regional analyses/ensemble, any site
attribute), (c) no training row from the target network, (d) the CAMS cycle feature is present.

### 5.2 Station arms (k ≥ 1)

| arm | definition on day t | info | role |
|---|---|---|---|
| **M_k** read | equal-weight mean of the input stations valid on day t; if none, R_k(t) | stations ≤ t | candidate primary |
| **R_k** forward recalibration | `log ŷ = log max(F*,1) + β̂_t`, `β̂_t = n/(n+14) · median_{d∈[t−90,t−1], valid}(log M_k(d) − log max(F*(d),1))`, n = valid days in that window | stations < t | strict subset; own curve; never tested against M/X |
| **X_k** fusion | `λ_k·M_k(t) + (1−λ_k)·R_k(t)`; λ_k ∈ [0,1], one scalar per k, fitted LONO to minimise network-weighted MSE on other networks; gap days R_k | stations ≤ t, LONO | candidate primary; H2 |

- **Primary curve arm** = X if, on D, its network-weighted θ(1) beats M's with the upper 90 % network-bootstrap bound
  < 0; else M. One arm for all k.
- **Exploratory station arms:** X_k with feature-dependent weights (05: trailing r, distance to centroid, site class,
  applicability); **S-krig** (residual block kriging to the population-weighted UC, covariance range/nugget fitted LONO)
  for k ≥ 2; **campaign arm** (R calibration fitted on the input station's first 90 valid days, then frozen; scored
  after); M_k with Voronoi weights.
- **Inadmissible reference** (reported only): truth persistence T(t−1).

### 5.3 Siting schemes (orderings of the pool)

| scheme | definition | status |
|---|---|---|
| **random** | uniform seeded permutation of Π_r; k-subset = first k | primary estimand |
| **operator** | first: background-class site (declared, else derived) nearest the GHS-POP population-weighted centroid (largest population peak if polycentric); then greedy p-median (each next site minimises population-weighted distance to the nearest chosen site) | pre-specified estimand, shown beside random; k = 1 contrast in family 2 |
| spread | farthest-point from the operator's first site | exploratory |
| worst class | traffic-like/declared traffic first | sensitivity bound |

### 5.4 Neighbouring-city arm N(d) (exploratory)

The nearest reference station outside the UC and outside the target network-city, read directly (and a forward-
recalibrated variant), scored against the same truth; θ by d bins < 50, 50–100, 100–200, 200–400 km; same-network and
different-network neighbours reported separately. Never part of F\*.

---

## 6. Window, CAMS cycles, days

- **Data window** 2023-07-01 → 2026-06-30 (amendment 1). **Primary scored window** 2023-07-31 → **2026-05-11**
  (30-day burn-in, unscored for every arm; Cy50R1 excluded).
- **Out-of-era check:** 2026-05-12 → 2026-06-30 scored with the frozen pipeline, F1 cycle feature set to 49R1;
  reported, never tested.
- **Robustness:** θ(1) pre vs post 2024-11-12, paired within city; θ by water year (Jul–Jun).
- **Scored days S_c** = valid truth days in the primary scored window on which F\* exists; identical for every arm and
  k (asserted by hash). Uptime sensitivity: days with every input present.
- **2027 cycles:** before lodging, record the CAMS release schedule; if a new cycle lands in the prospective year, the
  frozen F1 keeps the last known cycle value and θ is reported split by cycle.

---

## 7. City estimand, draws and noise

- **Draws:** R = 5 partitions × P = 100 nested random orderings per partition (all combinations when C(|Π|,k) ≤ 100);
  operator ordering is deterministic per partition. Monte Carlo rule: on D raise P to 400 if the median MC SE of θ_c(k)
  exceeds 0.1 × the between-city SD of θ(k).
- **Efficient form.** Because means over draws and days commute, compute for every (c, arm, k) the **draw-averaged
  daily squared error** ē²(t) = mean_{r,s} e²_{r,s}(t), and likewise for F\* and σ²_T(t). Everything downstream
  (bootstrap, strata) works on these daily series.
- **City estimand:** `θ_c(k) = log[ mean_t ē²_k(t) / mean_t ē²_F(t) ]`; corrected
  `θ*_c(k) = log[ (MSE_k − σ̄²_T) / (MSE_F − σ̄²_T) ]`; a (c, k) with MSE_k − σ̄²_T ≤ 0.05·MSE_F in > 10 % of bootstrap
  replicates is excluded from corrected analyses and listed.
- **Steps** Δ_c(k₁→k₂) = θ_c(k₂) − θ_c(k₁), always within city, same truth and days.
- **Uncertainty:** moving-block bootstrap over days (14-day blocks, B = 500), the same resampled days for every arm,
  k and σ²_T, giving the covariance V_c across (k, arm).
- **Known residual bias:** if input and truth deviations are positively correlated (nearby sites), subtracting σ²_T
  over-corrects. Checks: the 5 km block sensitivity and the per-draw input–truth distance covariate.

## 8. Metrics

Primary: MSE on linear µg m⁻³. Always reported beside θ: absolute RMSE and `100(1 − e^θ)` % MSE reduction.
Secondary: **θ_V = log(V_k/V_F)** with MSE = bias² + V (the scale-free day-to-day value; a moderator effect that
appears only in bias² is labelled "possibly instrumental"); log-scale MSE (floor 1 µg m⁻³); error split into level,
seasonal (30-day running mean) and synoptic parts; anomaly r (raw and disattenuated); Peirce skill at 15 and 25 µg m⁻³
and at the city's burn-in P90 (≥ 20 events and non-events required).

---

## 9. Hypotheses and multiplicity

### 9.1 Family 1 — confirmatory, Holm over 5, on Cn (2023-07-31 → 2026-05-11)

| id | statement | panel | outcome | test (network = unit) | sided |
|---|---|---|---|---|---|
| **H1** | the first station beats the free estimate: θ̄(1) < 0, primary arm vs F\* | P1 | raw θ | three-level RE, REML, t on (networks − 1) df | one |
| **H2** | fusion beats reading at k = 1: θ̄(X₁ vs M₁) < 0 | P1 | raw | same | one |
| **H3** | the D-built 80 % prediction interval for a new network's θ(1) is calibrated on Cn | P1 | raw | network-weighted coverage; success = point ≥ 0.70 AND Holm-level lower network-bootstrap bound > 0.60 | one |
| **H4** | stations 2–3 add materially: θ̄\*(3) − θ̄\*(1) < log 0.9 | P3 (balanced) | corrected | as H1, against the margin | one |
| **H-M1** | the first station's value differs between the lowest and highest within-city tercile of ventilation anomaly VIa: δ̄ = θ̄\*_low(1) − θ̄\*_high(1) ≠ 0 (prior: δ < 0) | P1 | corrected per stratum | as H1 on δ_c | two |

If the primary arm is M, H2 is still tested (X vs M); if D shows H2's power < 0.6 it moves to secondary (03).

### 9.2 Family 2 — gated (tested only if H1 is rejected; fixed sequence after family 1, Holm inside, α = 0.05)

- **H5** operator vs random siting at k = 1: θ̄_op(1) − θ̄_rand(1) ≠ 0 (prior < 0), P1, raw.
- **≤ 2 between-city moderators** of θ1 (or φ), chosen on D from the pre-listed candidates of §10 with stated
  directions; selection rule (03): largest |standardised effect| among those whose D posterior probability of the
  stated sign ≥ 0.9. Tested within-network (Mundlak split) where the covariate varies within networks; network-level
  otherwise.
- **≤ 1 further day-level moderator** from the exploratory day-level list, same selection rule.

### 9.3 Registered secondary and exploratory

Registered secondary: full curves on P3/P5 (and P8, exploratory); φ, γ, θ_∞, k₅₀; R_k curve; operator curve to k = 5;
θ_V and the error decomposition for every test; exceedance and log-MSE curves; out-of-era check; the 2027 replication.
Exploratory: everything else (screened with Benjamini–Hochberg q = 0.10 on D, labelled D-only).

### 9.4 SESOI and power-demotion rule

- SESOI: 10 % MSE (log 0.9 = −0.105) for H4's margin and every equivalence statement; |δ| = 0.10 for H-M1; 0.1 per SD
  for a moderator.
- **Demotion rule (pre-committed now):** before lodging, power is re-simulated with D's realised variance components
  and the realised number of Cn networks. A family-1 hypothesis with power < 0.5 at α = 0.025 (the middle Holm step)
  for its SESOI is moved to registered secondary **in the registration text**, before Cn is scored. Margins never
  move.

---

## 10. The factor matrix

Legend. **Adm** = admissible for predicting a new city (exists with no monitor; gotcha #73). Role: **F1** feature,
**Strat** stratifier of the D/Cn draw, **C-W** confirmatory within-city, **G2** gated family-2 candidate, **E-W/E-B**
exploratory within/between city, **Sens** sensitivity, **Nuis** nuisance covariate always in models, **Diag**
diagnostic/mediator only, **Desc** descriptive, **X** excluded. Within-city day-level factors are only ever analysed as
within-city contrasts (same truth, same draws), never as between-city differences.

### 10.1 Meteorology (within-city, day level)

| factor | dataset (res., years) | covariate formula | Adm | role | expected sign |
|---|---|---|---|---|---|
| ventilation | ERA5 hourly BLH, u10, v10 (0.25°, 1940–) | VI_d = mean_L(BLH)·mean_L(\|U10\|); VIa = log VI_d − city×calendar-month median of log VI over the data window; terciles within city on the primary window; cut points frozen for 2027 | yes | **C-W (H-M1)**; F1 already has BLH, wind | θ1 more negative on stagnant days |
| night ventilation | ERA5 | VI over 18–06 local | yes | E-W | as above |
| stagnation | ERA5 single + pressure levels (CDS, 6-hourly, 500 hPa) | stagnant day = 10 m wind < 3.2 m s⁻¹ AND 500 hPa wind < 13 m s⁻¹ AND precip < 1 mm [verify Wang & Angell/Horton]; spell length; day ≥ 3 of a spell | yes | E-W (G2 candidate) | larger θ1 gain on spell day ≥ 3 |
| stability / inversion | ERA5 pressure levels | LTS = θ850 − θ2m at 06 local; T925 > T2m at 06 local | yes | E-W (relative index only) | as ventilation |
| precipitation | GPM IMERG V07 Final (0.1°, 30 min); Late for 2027 | wet ≥ 1 mm, heavy ≥ 10 mm, rain in previous 24 h (hourly mm = mean of the two rates) | yes | E-W | \|Δθ1\| < 0.1 |
| dust / smoke days | MERRA-2 M2T1NXAER (0.5°×0.625°, hourly) | dust: DUEXTTAU/TOTEXTTAU ≥ 0.5 & TOTEXTTAU ≥ 0.3; smoke: (OC+BC)/TOT ≥ 0.5 & TOT ≥ 0.3 (local-day means) [verify thresholds] | yes | E-W (≥ 20 flagged days) | gain larger, saturation immediate |
| wind sector / regime | ERA5 850 hPa | 8 sectors; regional k-means (k fixed 4–6) on u850, v850, MSLP anomalies | yes | E-W | non-exchangeable sites |
| sea-breeze day | ERA5 | coastal city; 850 hPa wind < 5 m s⁻¹; land–sea ΔT2m at 14 local > 3 K; dry | yes | E-W (coastal cities) | W larger |
| humidity | ERA5 | RH Magnus; drop RH ≥ 90 % days | yes | Sens (instrument/CAMS check) | if θ1 moves > 0.05 → "partly instrumental" |
| heating / cooling | ERA5 T2m | Eurostat HDD/CDD (D17) | yes | E-W; human-activity confound control in H-M1 sensitivity | — |
| season / monsoon | calendar; IMERG wet-season mask (months with climatological rain ≥ 60 mm) | DJF/MAM/JJA/SON or wet/dry | yes | Desc (confounded with emissions) | — |
| ENSO / water year | NOAA CPC ONI | Jul–Jun water year | yes | Sens (stability) | — |
| CAMS cycle | ECMWF log | 48R1/49R1 | yes | F1 feature; pre/post robustness | — |

**H-M1 sensitivity (T1 confound):** δ recomputed with HDD/CDD, holiday and burning-day flags partialled out (strata
re-cut on the residual of log VI after regressing on them within city). Rules for every stratified analysis (01): strata
from exogenous data only; truth identical across strata; noise corrected per stratum; ≥ 60 days per tercile and ≥ 20
per flag stratum, else the city drops from that stratum (counted).

### 10.2 Climate (between city)

| factor | dataset | formula | Adm | role |
|---|---|---|---|---|
| Köppen main group (A–E) + Am/Aw/Cwa/Cwb | Beck et al. 2023, 1 km, 1991–2020 | class at the population centroid | yes | **Strat** (tropical share, main class); Desc |
| latitude band | UC centroid | \|lat\| < 23.44° etc. | yes | Strat; Desc ("tropics reported, not tested") |

### 10.3 Emissions and human activity

| factor | dataset (res., years) | formula | Adm | role | expected sign |
|---|---|---|---|---|---|
| local share | EDGAR v8.1 PM2.5 (0.1°, 2022) | L = E_UC / E_100 km disk (200 km sens.) | yes | F1; **G2 candidate** | higher L → larger θ1 gain, steeper 1→5 |
| solid fuel / burning share | EDGAR sectors | (RCO + AWB) / total in UC | yes | F1; G2 candidate | larger gain |
| fire intensity | GFAS v1.2 (0.1°, daily) | mean daily PM2.5 fire emission within 300 km | yes | F1; G2 candidate; burning-season Desc | larger gain |
| inventory alt. | CAMS-GLOB-ANT v6.2 [verify years]; CEDS | as L | yes | Sens | — |
| income | WB FY2026 groups; WDI GDP pc PPP 2023 | HIC vs non-HIC; log GDP | yes (network level) | **Strat**; F1; G2 candidate (ecological, confounded) | larger gain non-HIC |
| polluting cooking fuel | WHO GHO (national) | % population | yes | Sens | — |
| weekday/weekend, holidays | `holidays` 0.107; per-ISO weekend table | flags | yes | F1; E-W strata | — |
| fireworks / festivals | hand-built `fireworks_days.csv` (NYE both dates, Diwali, LNY eve, Guy Fawkes, 4 July), verified against official calendars | flag | yes | F1; E-W; **robustness R-H** (drop fireworks days + city's top 1 % truth days; report tail concentration: share of MSE reduction from top 5 % days) | gain concentrated on these days |
| heating season | ERA5 HDD × EDGAR RCO share | interaction | yes | E-W | — |
| burning days | MERRA-2 smoke flag (strata, D18) | as 10.1 | yes | E-W | — |
| school terms, construction, mobility, COVID | — | no global open data / outside window | — | **X** (reasons in 02 §2.6) | — |

### 10.4 Population and urban form (between city)

| factor | dataset | formula | Adm | role |
|---|---|---|---|---|
| UC population, area | GHS-UCDB R2024A | log | yes | F1; G2 candidate on φ |
| sprawl | GHS-BUILT-S + POP R2023A | built m² per inhabitant | yes | F1; E-B |
| polycentricity | GHS-POP 2025, 1 km smoothed 2 km | number of density peaks ≥ 10 % of the UC maximum, separated > 5 km; share of population > 5 km from the weighted centroid | yes | F1; E-B; sensitivity S-G2 excludes polycentric UCs |
| heterogeneity proxies | GHS-POP, OSM, VNL | CV over 1 km cells of population density, major-road density, VNL radiance | yes | E-B (φ) |
| night lights | VIIRS VNL v2 2023 | population-weighted radiance | yes | F1 |

### 10.5 Geography

| factor | dataset | formula | Adm | role | expected sign |
|---|---|---|---|---|---|
| relief / enclosure | Copernicus GLO-30 | P95−P5 elevation in UC+10 km; closure = share of 16 radials rising ≥ 200 m within 20 km | yes | F1; G2 candidate (θ1, via F error) | larger gain |
| coast | Natural Earth 10 m (GSHHG sens.) | distance population centroid → coast; coastal < 20 km | yes | F1; G2 candidate | larger F level error |
| UC size / diameter | UCDB | area, max diameter | yes | F1; G2 candidate (φ) | larger φ, more gain after k = 1 |
| region | UN M49 subregion, continent | — | yes | **Strat**; F1-region sensitivity | — |
| applicability | F1 feature space | Meyer & Pebesma dissimilarity index of the target network to the training set | yes | G2 candidate; H3 predictor candidate | θ1 more negative when dissimilar |

### 10.6 Siting (draw and site level)

| factor | data | formula | Adm | role |
|---|---|---|---|---|
| siting class | declared: EEA type/area, AQS location setting & scale, JP 一般局/自排局, KR roadside, MOENV type; derived for all: traffic-like if a motorway/trunk/primary road < 50 m or > 200 m major road within 100 m; industrial-like if `landuse=industrial` > 20 % of a 500 m disk or a ≥ 100 MW plant within 3 km (WRI GPPD v1.3) | thresholds tuned once against declared labels **before the panel freeze** (metadata only), κ reported | yes (site metadata) | truth rule D6; operator arm; E (θ by draw class) |
| input–truth distance | coordinates | min distance input→truth per draw | yes | E (dose–response); Diag |
| input–centroid distance | GHS-POP centroid | km | yes | operator arm; E |
| site elevation | GLO-30 | site_dz = elevation − city P5 | yes | E (W) |
| redundancy | coordinates | NN distance; n_eff of inputs | partly | Diag |
| 5 km block | — | pool > 5 km | — | Sens |

### 10.7 Measurement

| factor | data | role |
|---|---|---|
| instrument method | AQS method codes; EEA `SamplingProcess`; Defra lists; national docs | E (input method class; truth method entropy); within-US method contrast; FRM-only truth on FRM days (US, E) |
| T640 alignment | AQS | primary = aligned; drop-T640 Sens |
| data version | per-hour flag | Sens S-val (validated only; report Δθ; > 0.05 → stated in abstract) |
| zero-clipping | QC flag | E |
| input uptime | valid-day share | E; complete-input-day Sens |
| truth noise σ²_T/MSE_F, m_T, pool size, scored days | — | **Nuis** (always in moderator models, never tested) |
| network | provider × ISO | cluster (absorbs instrument scale b_net; stated) |

### 10.8 Diagnostics only (inadmissible as predictors; need the city's own monitors)

Decorrelation length L_c, observed site CV and COD, unshared fraction γ/σ² at 10 km, the A/W decomposition of 01 §0
(fit per city and stratum from k = 1, 2, 3, 5), the block-kriging expected curve (04 §2.5), urban increment ratio from
ACAG/GHAP. Reported to explain *why* curves differ; never in F1, H3 or family 2.

---

## 11. Models and software

### 11.1 Per-k network meta-analysis (confirmatory engine)

For each k and each pre-declared contrast: `rma.mv(yi = θ̂_c, V = V_c, random = ~ 1 | network/city, method = "REML",
test = "t", dfs = "contain")` in R `metafor`, with `robust(fit, cluster = network, clubSandwich = TRUE)` (CR2) as the
check. Joint vector (θ(1), θ(2), θ(3)) on P3: `random = ~ k | network`, `struct = "UN"`, fallback `"CS"` if not
converged (rule frozen). Robustness: median of network medians with a network bootstrap (cluster-t if < 15 networks).
No monotonicity imposed; the share of cities with Δ(k−1→k) > 0 is reported. Between-city moderators: Mundlak split
(network mean + within-network deviation).

### 11.2 Hierarchical saturating curve (secondary, Bayesian)

```
θ_c(0) = 0;   θ_c(k) = θ1_c + log[ φ_c + (1 − φ_c)·k^(−γ_c) ],  k ∈ {1, 2, 3, 5, 8}
θ̂_c ~ MVN(θ_c, V_c)
θ1_c = β0 + x_c'β + u_n + v_c;   logit φ_c = α0 + x_c'α + u'_n + v'_c;   log γ_c = g0 + u''_n
priors: β0 ~ N(−0.5, 1); α0 ~ N(−1.5, 1.5); g0 ~ N(0, 0.5); slopes ~ N(0, 0.5)/SD; SDs half-N(0, 1); LKJ(2)
```

Competitor: exponential approach `θ1 + log[φ + (1−φ)exp(−(k−1)/κ)]`, chosen on D by PSIS-LOO (`arviz`); I-spline in
log k if both leave systematic residuals. Fit jointly on P1 ∪ P3 ∪ P5 ∪ P8 (each city contributes its k); corrected θ\*.
Prior predictive check on D; simulation-based calibration (SBC, 200 replicates) before the code freeze. Derived:
θ_∞ = θ1 + log φ, k₅₀.

### 11.3 Software (install, pin, record versions in the spec)

| tool | use | where |
|---|---|---|
| **cmdstanpy + CmdStan** (latest release at install) with a supported C++ toolchain (RTools 4.x make + g++, or `cmdstanpy.install_cxx_toolchain`) | §11.2 curve, SBC | project venv; install CmdStan on **D:** (C: nearly full) |
| `arviz` | PSIS-LOO, diagnostics | venv |
| **R (4.5.x) + `metafor` + `clubSandwich`** (binary CRAN packages; no Rtools needed for them) | §11.1 confirmatory engine | D:\Programs\R; called by `Rscript` from the pipeline |
| LightGBM (installed), scikit-learn ridge | F1, F1-linear | venv |
| `holidays` 0.107 (installed) | calendar | venv, pinned |
| geopandas, rasterio, shapely, `earthengine-api` (installed) | polygons, weights, drivers | venv |
| `timezonefinder` (in use) | local days | venv |

**Why R despite the cmdstanpy default:** the confirmatory tests need three-level REML with t-tests on network df and
CR2 small-sample cluster-robust SEs. `metafor`/`clubSandwich` are the validated implementations; Python has none
(statsmodels MixedLM cannot take known sampling covariances). Coding one would be the degraded substitute the hard
rule forbids. brms is **not** needed. Parity check: the intercept-only per-k model is also fitted in Stan with flat-ish
priors; the posterior mean must agree with REML within 0.02.

### 11.4 Compute

All stages fit locally (4 cores, 7.7 GB) because MSEs are draw-averaged per day before bootstrapping: F1 LONO ≈ 30
networks × 5 seeds on ~10⁵ city-days; draws stream city by city (one parquet per city, never the whole panel in memory).
**Kaggle (CPU)**: the synthetic recovery test (200 full-pipeline replicates) and SBC. Kaggle rules: pin every package
(#93g), canary fit, count finite outputs, `n_jobs = 1` inside workers (#95), flatten datasets (#93b), verify artefacts
not exit codes.

---

## 12. Discovery, confirmation, prospective

### 12.1 Network assignment (frozen by hash at the panel freeze; metadata only)

1. **Freshness ledger:** scan every file under `data/processed/` and `modular/` (WP1 ledger method) plus the
   2026-12-17 planning scripts (`geo_analysis.py`, `k0_diag.py`, `emis_q.py`, `shape.py`) for city/site IDs.
2. **Forced to D:** every network with any city in that ledger (all CNEMC, the old 86 frame, the 72 confirmation cities,
   the Paper-1 panel).
3. **Fallback (pre-committed):** if the fresh networks give Cn < 8 networks or < 25 P1 cities, networks whose
   previously scored cities are ≤ 20 % of their P1 cities may enter the randomisation; their previously scored cities
   are removed from Cn scoring (listed).
4. **Re-randomisation** of the remaining networks (Morgan & Rubin 2012): 10,000 seeded draws with ~40 % of all networks
   in D; accept draws balanced within ±1 network or ±10 % on region (continent), Köppen main class, tropical-city share,
   income group (HIC/non-HIC), share of P1 and of P3 cities; pick the accepted draw indexed by the frozen seed. If
   forced-D networks already hold ≥ 40 % of P3 cities, D takes no more.

### 12.2 What is frozen when

| tag | frozen | before |
|---|---|---|
| `p1v2-spec` | this plan + `p1v2_spec.yaml` (every constant), `fireworks_days.csv`, class thresholds | panel build |
| `p1v2-panel-freeze` | panel code and outputs, polygons, weights, truth partitions, orderings, seeds, freshness ledger, D/Cn assignment, panel counts and §4 contingencies applied, D6 decision | any PM2.5 summary of any panel city beyond QC |
| `p1v2-code-freeze` | F0/F1 code and seeds, arms, `InfoSet` guards, scorer, bootstrap, `metafor` script, Stan models; **review gate closed; synthetic recovery passed** | the D run |
| `p1v2-discovery` | D results; F\*, primary arm, curve family, family-2 selections, H3 predictors (≤ 2 of the G2 list + intercept), power re-run, demotions, MC P | registration draft |
| `p1v2-registration` | lodged text (author), `REGISTERED.json` (OSF id + code-freeze sha) | Cn scoring |
| `p1v2-confirm` | hashed stdout of the single Cn run | publication |
| `p1v2-prospective-freeze` | F1 trained on data ≤ 2026-06-30; λ_k; curve posterior as predictions of each city's θ(1), Δ(1→3) | the prospective year starts |

**Code-review gate:** an independent reviewer (fresh agent session with no access to this conversation, plus the
labmate where possible) checks the code against the registration text arm by arm and hypothesis by hypothesis; findings
and fixes go to `docs/p1v2_code_review_<date>.md`; no open finding at `p1v2-code-freeze`. **Synthetic gate:** a
generator with known θ1, φ, γ, truth noise and day-level δ; 90 % intervals must cover in 0.85–0.95 of 200 replicates.

### 12.3 Prospective arm

All networks, same partitions and orderings; dead sites dropped by rule, new sites ignored. Default start: the day after
`p1v2-prospective-freeze` is pushed to the remote; 365 days. Scored on provisional feeds 3 months after the end, then
re-scored on validated EEA/AQS when released; both reported. Tests: H1–H4, H-M1 replicated; coverage of the frozen
curve model's prediction intervals for each city's θ(1) and Δ(1→3).

---

## 13. Power

From expert 03's simulations (`stats/power_curve.py`) and the chair's re-run (`integrated/power_hm1.py`); two-stage
network resampling, 3 cities per network unless stated. **All variance inputs are [recheck].**

| hypothesis | effect | α | M = 10 | M = 12 | M = 15 | M = 20 | M = 30 |
|---|---|---|---|---|---|---|---|
| H1 (audit sims) | F\* as strong as scaled CAMS | 0.05 one-sided | — | 0.6–0.75 (Cn ~15) | — | ≥ 0.75 | — |
| H4, 1→3 gain ≥ 10 % | s = 0.5 (≈ 30 % gain) | 0.05 / 0.01 | 0.89 / 0.72 | 0.90 / 0.71 | — | 0.98 | 1.00 |
| H4 | s = 0.3 (≈ 19 %) | 0.05 / 0.01 | 0.76 / 0.51 | 0.82 / 0.60 | — | 0.89 | 0.99 |
| H4 | s = 0.2 (≈ 13 %) | 0.05 | — | 0.53 | — | 0.71 | 0.81 |
| H-M1, two-sided | \|δ\| = 0.10 | 0.05 / 0.025 / 0.01 | 0.47 / 0.32 / 0.20 | 0.55 / 0.41 / 0.27 | 0.65 / 0.53 / 0.38 | 0.80 / 0.70 / 0.54 | — |
| H-M1, two-sided | \|δ\| = 0.15 | 0.05 / 0.025 / 0.01 | 0.80 / 0.67 / 0.49 | 0.86 / 0.78 / 0.62 | 0.95 / 0.89 / 0.78 | 0.99 / 0.97 / 0.92 | — |
| between-network moderator of θ1 | R² of τ² = 0.25 / 0.50 | 0.05 | — | 0.45 / 0.78 | — | 0.64 / 0.94 | 0.82 / 0.99 |
| within-network city moderator | β = 0.15 / 0.25 per SD | 0.05 | — | 0.32 / 0.61 | — | 0.43 / 0.84 | 0.59 / 0.94 |
| day-level moderator, one-sided | δ = 0.10 | 0.05 | — | 0.68 | — | 0.89 | 0.96 |

**Reading.** With Cn ≈ 10–15 networks: H1 moderate; H4 well powered if the true 1→3 gain is ≥ ~20 %, weak at ~13 %;
H-M1 is under-powered at |δ| = 0.10 (0.2–0.65 depending on the Holm step) and adequate at 0.15; between-network
moderators only if they explain ≥ half of τ²; tropical moderators and the asymptote are not confirmable anywhere.
H3 power is not yet simulated: simulate on D. The 2027 arm on all networks is the best-powered test of every family.

**Assumptions to re-check on D before lodging:** between-network SD of θ(1) (0.55–0.64) and within (0.44–0.55); the
shrink factor s of the 1→3 gain against the population-weighted blocked truth; per-city SE of a tercile contrast
(0.13) and its between-city/network SDs (0.15/0.10); cities per network after the cap; realised Cn network count; truth
noise share; F\*'s strength relative to scaled CAMS. Then apply the demotion rule (§9.4).

---

## 14. The pipeline

### 14.1 Data to acquire (night window 00:05–06:45; Earth Engine wherever the dataset is hosted)

Sizes are approximate download volumes; GEE reductions return per-city tables only.

| # | item | route | size | needed for |
|---|---|---|---|---|
| 1 | OpenAQ archive, reference sites 2023-07 → 2026-06 | `p1v2_fetch.py openaq` | 1–3 GB | panel |
| 2 | EEA E1a + E2a PM2.5 hourly | `p1v2_fetch.py eea` | ~2.4 GB | panel |
| 3 | EPA AQS hourly 88101 2023–2026 (T640-aligned) | `p1v2_fetch.py aqs` | ~0.25 GB | panel |
| 4 | MonitorAr, NSW, SIMAT, RMCAB, Taiwan MOENV | `p1v2_fetch.py` | ~0.3 GB total | panel |
| 5 | **GHS-UCDB R2024A** (GPKG) | JRC GHSL download | ~0.3 GB [verify] | city unit, attributes |
| 6 | GHS-POP R2023A epoch 2025 & 2020, GHS-BUILT-S | GEE `JRC/GHSL/P2023A/*` reductions + 100 m clips per UC for Voronoi weights | ~0.5 GB of clips | weights, statics |
| 7 | **Station class metadata**: EEA station metadata; AQS `sites`/`monitors`; soramame station list; AirKorea station list; MOENV station list | provider downloads | ~50 MB | D6, operator arm |
| 8 | CAMS NRT (PM2.5, PM10, AOD total/dust/OM/BC/SU), population-weighted per UC, hourly | GEE `ECMWF/CAMS/NRT`, monthly chunks, bounded edges (#98, #110) | ~0.1 GB tables | F0, F1 |
| 9 | ERA5 hourly single levels (BLH, t2m, d2m, u10, v10, tp, ssrd, msl), population-weighted per UC | GEE `ECMWF/ERA5/HOURLY`, monthly chunks | ~0.1 GB | F1, H-M1 |
| 10 | **GFAS v1.2** daily PM2.5 fire emission, regional boxes around the cities | ADS `cams-global-fire-emissions-gfas` | ~1–3 GB | F1 |
| 11 | **EDGAR v8.1 PM2.5 sector grids 2022** (0.1°, annual; RCO, TRO, ENE, IND, AWB + total) | EDGAR site (totals already local) | ~0.3 GB | F1, moderators |
| 12 | **Copernicus GLO-30 DEM** | GEE `COPERNICUS/DEM/GLO30` reductions | KB | relief, site_dz |
| 13 | VIIRS VNL v2 2023 annual | GEE (VNL annual collection) [verify asset] | KB | F1 |
| 14 | GPM IMERG V07 Final (Late for 2027) | GEE `NASA/GPM_L3/IMERG_V07` | ~20 MB | strata |
| 15 | **MERRA-2 M2T1NXAER** (TOTEXTTAU, DUEXTTAU, OCEXTTAU, BCEXTTAU) | GEE if hosted [verify]; else GES DISC subset (Earthdata login: user action) | ~0.05 GB (GEE) / 1–2 GB (subset) | dust/smoke strata |
| 16 | ERA5 pressure levels 500/850/925 hPa u, v, t, 6-hourly, regional boxes | CDS, monthly requests | 2–4 GB | stagnation, LTS, regimes (exploratory) |
| 17 | Köppen–Geiger (Beck et al. 2023) 1 km | GloH2O / figshare | ~0.1 GB | Strat |
| 18 | OSM Geofabrik extracts for panel countries not yet local | Geofabrik | 3–8 GB | road density, derived class |
| 19 | WRI Global Power Plant Database v1.3 | WRI | ~10 MB | industrial class |
| 20 | World Bank income groups FY2026 + WDI GDP pc PPP | WB | < 1 MB | F1, Strat |
| 21 | Holiday/festival calendars: `holidays` 0.107 (installed); official Diwali/LNY/Eid dates 2023–2027 | hand-built CSV | KB | F1, strata |
| 22 | NOAA CPC ONI; WHO GHO cooking fuel | direct | KB | Sens |
| 23 | Sensitivity populations: LandScan Global 2023; WorldPop 2025 constrained | GEE community catalogue (LandScan) [verify licence]; WorldPop per country | ~0.1 GB / 2–5 GB | truth weight Sens |
| 24 | MAIAC AOD, GEOS-CF v1/v2 (F1+ only) | GEE | ~0.1 GB | Sens |
| 25 | ACAG V6.GL.02.04 2019–2023 | local | — | F1-ACAG |
| 26 | FIRMS VIIRS active fire (optional confirmation of smoke days) | FIRMS archive | ~1–2 GB | exploratory |

Software (not night-bound): CmdStan + cmdstanpy (tonight, D:), `arviz`, R 4.5.x (~90 MB) + `metafor`,
`clubSandwich` (~30 MB with dependencies), installed on D:.

### 14.2 Ordered steps and scripts

| step | script (new unless stated) | in → out | where |
|---|---|---|---|
| 1 | `p1v2_spec.yaml` + `p1v2_spec.py` (loader; test that code constants equal the YAML) | — | local |
| 2 | `p1v2_fetch.py` (exists; add ucdb, station metadata, gfas, edgar, koppen, gppd) | night downloads → `data/processed/p1v2/raw/` | local, night |
| 3 | `p1v2_drivers_gee.py` | UC polygons → per-UC population-weighted local-day CAMS, ERA5, IMERG, MERRA-2 tables | GEE, night |
| 4 | `p1v2_static.py` | UCDB, GHS, EDGAR, DEM, VNL, OSM, Köppen, WB → `cities_static.parquet` (provenance-tagged) | local |
| 5 | `p1v2_siting.py` | station metadata + OSM + GPPD → `site_class.csv`, κ table; thresholds tuned once | local |
| 6 | `p1v2_calendar.py` + `fireworks_days.csv` | ISO list → `calendar.parquet` | local |
| 7 | `p1v2_panel.py` (exists; apply §2.2 changes) | raw → sites, cities, networks, daily/<city>.parquet, cascade | local |
| 8 | `p1v2_truth.py` | panel + weights → partitions, truth series, σ²_T(t), panel membership P1–P8 | local |
| 9 | `p1v2_assign.py` | ledger + metadata → D/Cn assignment, manifest; **tag `p1v2-panel-freeze`** | local |
| 10 | `p1v2_free.py` | drivers + statics + training labels → F0, F1 (LONO, 5 seeds), F1-linear, F1-ACAG, F1+, F1-region | local |
| 11 | `p1v2_arms.py` (`InfoSet`) | F\*, inputs, orderings → M, R, X, operator, N(d), campaign, S-krig daily predictions | local |
| 12 | `p1v2_score.py` | arms + truth → ē²(t) series, θ, θ\*, θ_V, strata δ, V_c; refuses Cn without `REGISTERED.json` | local |
| 13 | `p1v2_meta.R` | city θ, V_c → per-k and contrast estimates (metafor, CR2) | local |
| 14 | `p1v2_curve.stan` + `p1v2_curve.py` | θ\*, V_c, x_c → posterior, LOO, predictions | local; SBC on Kaggle |
| 15 | `p1v2_synth.py` | generator → recovery report; **gate** | Kaggle CPU |
| 16 | tests: `test_p1v2_panel.py` (exists), `test_p1v2_truth.py`, `test_p1v2_infoset.py` (planted leaks), `test_p1v2_spec.py` | — | local |
| 17 | code review → **tag `p1v2-code-freeze`** → D run → `p1v2_power.py` → **tag `p1v2-discovery`** → registration draft → author lodges → Cn run → 2027 | — | local |

### 14.3 Guards the code must enforce

`InfoSet` per (city, k, partition, draw, arm) asserts: local station ids read or fitted = exactly the k-subset;
truth ∩ inputs = ∅ and min distance > 2 km; no target-network row in F1 or λ_k training; every city-specific fit's last
training date < t; scored-day hash identical across arms and k; truth series hash identical across k. **Planted-leak
tests that must fail:** a truth site in the pool; a fitting station outside the k; recalibration including day t; a
same-network row in F1 training; UTC days for a UTC+8 city; a truth that changes with k; a PM-derived column in F1.

---

## 15. Known failures of the old work → blocks

| failure | block |
|---|---|
| arms with different information/timing | one clock; R_k declared strict subset, never tested against M/X |
| extra stations fitted but not counted | `InfoSet` id assertion |
| recalibration on scored days | R_k uses days < t; planted-leak test |
| target composition changes by day | fixed weights, anomaly form, ≥ 80 % weight rule |
| target changes with k | truth drawn first; hash check |
| 500 km single-link cities | UCDB polygons, 60 km cap |
| ISO/name mix | `network_label` assertion (tested) |
| "fresh" cities already scored | freshness ledger, forced D, fallback rule |
| UTC days | local days for PM and drivers; ozone-phase check |
| MSE ratios biased to 1 by truth noise | σ²_T correction (D14) |
| single split/seed | 5 partitions × 100 orderings; 5 F1 seeds; averaged before inference |
| difference of medians | within-city contrasts; network meta-analysis |
| spec/registration/code disagree | one YAML read by code, quoted verbatim; constants test; independent review |

---

## 16. Decisions left to the author (each with the recommended default)

| # | decision | default |
|---|---|---|
| A1 | 2027: co-primary or replication | **replication**; co-primary would delay the confirmatory claim to 2028-Q2 (α split 0.025/0.025 if chosen) |
| A2 | prospective start | **day after `p1v2-prospective-freeze` is pushed**, 365 days (2027-01-01 cannot be met: the data are not yet downloaded) |
| A3 | background-truth thresholds (D6) | **≥ 80 % of P1 cities and ≥ 90 % of networks** retained → primary |
| A4 | H-M1 in family 1 despite power 0.2–0.65 at \|δ\| = 0.10 | **keep, with the §9.4 demotion rule** |
| A5 | operator siting | **gated family 2 (H5), shown beside random everywhere** |
| A6 | Cn freshness fallback | **≤ 20 % previously scored P1 cities**, those cities dropped from Cn |
| A7 | primary window end | **2026-05-11**; June weeks as out-of-era check |
| A8 | install R for `metafor` | **yes**, on D: |
| A9 | CNEMC redistribution | **station IDs, code and per-city θ only** (no open licence) |

---

## 17. Expert claims checked by the chair

1. **01's H-M1 power (≈ 0.75 at 12 networks, |δ| = 0.10)** is the one-sided figure. For the two-sided test 01 itself
   proposes, the chair's simulation gives 0.55 at α = 0.05 and 0.27 at α = 0.01 (12 networks). Hence D16/A4.
2. **04's siting effect (−0.23 [−0.37, −0.13])** was computed with the truth drawn as 3 random *sites* and the
   "centroid" as the centroid of *sites*; the central site is geometrically nearest a random site-drawn truth, and the
   `mse_cal` column uses an oracle level shift. The contrast is real in that frame but its size on a population-weighted
   truth is unknown. Hence D10.
3. **04's truth-noise ratio (0.34 of one-station error at m_T = 3)** is the MSE between a 3-site mean and the mean of
   all other sites (demeaned), an upper-bound proxy. It is consistent with 05's split-half 0.02 of var(truth) once
   denominators are matched (one-station calibrated MSE ≈ 0.12 var → ≈ 0.04 var at m_T = 3 vs 0.02 with all sites).
4. **04's neighbour-city coherence** rests on 6, 14 and 18 city pairs below 50, 50–100 and 100–200 km, mostly JP/KR:
   enough to motivate the exploratory N(d) arm, not to size it.
5. **03's panel table** reproduces exactly; **03's H4 power** used a network bootstrap of medians, not the REML t-test of
   the plan; at α = 0.01 it falls to 0.60–0.72 (s = 0.3–0.5, 12 networks). Re-simulate with the real engine on D.
6. **Supply estimates disagree** (03 ≈ 45–50 cities at k = 3; 04 22; 05 ≈ 40 at k = 5) because each used different
   completeness, block and cap rules; none is used for a decision except through the §4 contingencies on real counts.
7. **The existing `p1v2_panel.py`** implements the decision's earlier rules (SMOD 2020 + 1 km, ≤ 0 → NaN, 180 site-days,
   scored days relative to an input site); §2.2 lists the changes.
8. **CAMS cycles:** amendment 1's statement that the window avoids the cycle breaks holds only for Cy48R1 (01 and 05
   agree; lead verified Cy49R1 2024-11-12, Cy50R1 2026-05-12).
9. **Literature tagged [M]/[S]/[mem] by the experts** (stagnation thresholds, MERRA-2 flag thresholds, UIR ranges, BLH–PM
   correlations, Pinto 2004, Eurostat HDD, GEE hosting of MERRA-2 and VNL) must be verified before the registration;
   none of it sets a rule that cannot be changed before `p1v2-spec`.
