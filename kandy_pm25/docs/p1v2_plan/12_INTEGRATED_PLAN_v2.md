# Paper 1 v2 — integrated plan, version 2 (chair, 2026-12-17)

**Supersedes** `10_INTEGRATED_PLAN.md` (kept unchanged as v1) after the hostile review `11_HOSTILE_REVIEW.md`.
**Status.** AI planning draft for the author. Nothing is lodged. No PM2.5 result of the new panel exists. Numbers tagged
**[plan]** come from the retired old frame and only size the design; **[recheck]** marks assumptions re-measured in
discovery; **[verify]** marks a fact to confirm against its primary source before `p1v2-spec`.

**Binding rulings from the lead** (applied throughout):
1. R2: F1 and every learned weight train on discovery networks only; the loader refuses confirmation PM2.5 until
   `REGISTERED.json` exists.
2. R1: pre-committed branch rule. If the confirmation set has < 8 networks or < 25 cities, 2027 becomes the
   confirmatory test and the held-out networks a secondary check. The 2027 arm has a fixed start date.
3. R3: leave-one-out by city footprint as well as by network.
4. R4: H1 is a gate; Holm over the rest.
5. R6: confirmatory tests use raw values; noise-corrected values are descriptive.
6. R9/R10: exact `metafor` calls; correct Holm levels; recomputed power; H-M1 demoted if power < 0.5.
7. R12: explicit novelty statement.
8. Also: CAMS Cy49R1 = 2024-11-12 and Cy50R1 = 2026-05-12 (verified). The author's direction (start from zero sensors,
   account for every significant factor) is binding. Downloads run only 00:05–06:45. CmdStan + cmdstanpy install tonight.

**Companion files:** `13_downloads.csv` (machine-readable download list). Chair's scratch:
`C:\Users\levi08\AppData\Local\Temp\claude\s\247379704668\scratchpad\p1v2_plan\integrated\` (`power_hm1.py`,
`power_v2.py`).

---

## 0. The plan in sixteen lines

1. **Question.** For a city's population-weighted daily PM2.5, how much does the error fall from **k = 0** (the best
   free estimate, built with nothing from the city's network or its surroundings) through k = 1, 2, 3, 5 reference
   stations? How does that vary between networks, days and siting rules, and can the k = 0 → 1 value be predicted for
   a city with no monitor?
2. **Estimand, named honestly:** error against the population-weighted composite of the network's **own held-out
   reference sites** (§3.6).
3. **Truth is drawn first and never moves.** Five seeded partitions per city; m_T = 3 truth sites in every pooled
   analysis; the input pool is every site > 2 km from all truth sites.
4. **k grid {0, 1, 2, 3, 5}**; k = 8 is an exploratory subpanel.
5. **k = 0 = F\***: F1, a LightGBM trained on **discovery networks only**, leave-one-network-out **plus a 300 km city
   exclusion zone**, with a frozen feature list; or its ridge fallback, or raw CAMS. Chosen on D. ACAG, GHAP, MAIAC and
   GEOS-CF are sensitivities only.
6. **Station arms under one clock:** M_k (read the stations), R_k (F\* recalibrated on days < t), X_k (λ-blend of
   M and R, λ fitted on D only).
7. **Window:** scoring 2023-07-31 → 2026-05-11; Cy50R1 weeks are an out-of-era check.
8. **Draws:** 5 partitions (→ 10 by rule) × 100 nested orderings; mean MSE over draws, then log; partition variance
   enters V_c.
9. **Sealed confirmation data:** only the frozen panel builder reads confirmation PM2.5 before registration; everything
   else goes through a guarded loader.
10. **Branch rule (metadata only, at panel freeze):** Branch A (in-window Cn confirmatory) if Cn ≥ 8 networks and
    ≥ 25 P1 cities and balance passes; otherwise **Branch B**: the 2027 prospective year is confirmatory on all
    networks. The review's ledger check makes Branch B the likely outcome.
11. **2027 arm:** fixed dates **2027-04-01 → 2028-03-31**.
12. **Confirmatory structure:** gate H1 (α = 0.05); then Holm over H2, H3, H4 (+ H-M1 only if its power rule passes).
    Raw values only.
13. **Test engine:** `metafor::rma.mv` REML with `test = "t"`, `dfs = "contain"`, and CR2/Satterthwaite via
    `robust(..., clubSandwich = TRUE)`; **both must reject** (p = max of the two); wild cluster bootstrap if CR2
    df < 4.
14. **Curve model:** hierarchical saturating curve in raw Stan via cmdstanpy; headline asymptote from the balanced P8
    fit (exploratory).
15. **Novelty:** k = 0 anchored on the best admissible free estimate under one information clock; between-network
    spread and its predictability for unmonitored cities, tested out of network and out of time; a reference-grade,
    population-weighted, blocked truth on many networks (§2).
16. **Freeze gates** with git tags, an independent code review and a synthetic gate that checks type-I error under
    shared siting bias.

---

## 1. Response to the hostile review (23 defects)

| # | defect | response | what changed (section) |
|---|---|---|---|
| R1 fatal | network-level freshness leaves almost no Cn | **Adopted** (lead ruling 2) | freshness ledger over every stored output and the 2026-12-17 scratch; any computed PM summary counts as scored; metadata census at panel freeze; Branch A/B rule; fixed 2027 dates; Cn-supply downloads added (§11) |
| R2 fatal | Cn PM2.5 enters discovery via F1/λ training | **Adopted** (ruling 1) | F1, F1-linear, λ_k, H3 predictor and arm choice trained on D only; registered object = the D-trained models (option a); sealed directory + guarded loader + test (§5, §12) |
| R3 | same-city leakage via a second provider; regional same-date leakage | **Adopted** (ruling 3) with one adaptation | one network per urban centre; training excludes the target network **and every training city within 300 km of any target-network city** (100/600 km sensitivities); per-target refits pre-computed from metadata at discovery; time-blocked optimism check on D instead of the June weeks (those are a different CAMS cycle) (§5.1) |
| R4 | H1 foregone; wastes a Holm slot | **Adopted**, margin **adapted** | H1 is a gate at α = 0.05 against 0. The informative margin log 0.5 is a registered secondary estimate, not the gate: a gate that may fail would block every later test for a result whose sign is certain (§9) |
| R5 | truth = same network's sites; shared bias | **Adopted** | estimand renamed; θ_V co-reported for H1/H2 and run for every between-network moderator; cross-method truth sensitivities (US FRM vs FEM; EEA method classes); θ_∞ stated as a lower bound against the true field (§3.6, §8) |
| R6 | noise correction manufactures slope; exclusion selects on outcome | **Adopted** (ruling 5) | all confirmatory tests raw; corrected values descriptive; exclusion now depends only on σ²_T/MSE_F, identical for every k; covariance term bounded by distance covariate and 5 km block; synthetic gate includes shared bias and an over-estimated σ²_T (§7, §12.4) |
| R7 | coherence screen prunes heterogeneity | **Adopted** | screen for malfunction only: (r with other sites < 0.3 AND r with CAMS < 0.2), or flat runs or steps, or level outside [1/5, 5] × city median; "no screen" is the primary sensitivity; drops listed by network (§2.2) |
| R8 | m_T varies with network depth | **Adopted** | m_T = 3 in every analysis; m_T = 5 only as a separate partition set for a P5/P8 sensitivity (§3) |
| R9 | engine mislabelled; τ² boundary; CR2 df; disagreement; partition variance | **Adopted** (ruling 6) | exact calls in §10.1; "Hartung–Knapp" removed (`rma.mv` has no HKSJ adjustment; `test = "t"` gives model-based t [verify at install]); CR2/Satterthwaite primary-with; both must reject; wild cluster bootstrap if df < 4; partition variance added to V_c; partition MC rule (§7, §10) |
| R10 | Holm steps mis-stated | **Adopted** | gate then Holm: with 3 tests the levels are 0.0167, 0.025, 0.05; with 4 they are 0.0125, 0.0167, 0.025, 0.05. Power recomputed at the first level each test faces. **H-M1 is demoted to registered secondary in Branch A** (power 0.16–0.41 at α = 0.0125, 8–15 networks). In Branch B it enters the family only if its D-calibrated power ≥ 0.5 at 0.0125 (§9, §13) |
| R11 | H3 weak and asymmetric | **Adapted** | p-value = one-sided network-bootstrap test of H0: coverage ≤ 0.65; success also needs point coverage in [0.70, 0.92] (catches over-wide intervals); Winkler score against a naive PI is registered secondary; Cn regional composition reported; H3 confirmatory only if scored on ≥ 10 networks the PI never saw. Not adopted: a two-sided equivalence test on [0.70, 0.90], which has near-zero power at 10 networks (§9) |
| R12 | no novelty statement | **Adopted** (ruling 7) | §2; the k ≥ 2 curve is presented as the Bajgain-type curve relative to F\* |
| R13 | F1 label ≠ scoring truth | **Adopted** | F1 label built with the scoring truth's rules (background class, GHS-POP Voronoi, 50 % cap, ≥ 80 % weight); parity test (§5.1) |
| R14 | operator arm and truth share GHS-POP | **Adopted** | H5 must also reject with equal-weight truth and with the m_T = 5 partition set where available; truth-blocked operator choices counted (§9.2) |
| R15 | joint curve unbalanced | **Adopted** | φ, θ_∞ headlined from the balanced P8 fit (exploratory); joint fit labelled "conditional on dense networks"; selection check uses a CI on the P1–P3 difference (§4, §10.2) |
| R16 | leakage provenance | **Adopted** | provenance line per source in the spec (§5.3) |
| R17 | missing factors | **Adopted** | secondary-aerosol share (G2 candidate); CAMS observability (exploratory); metadata-driven site-break splitting; EEA regional clustering sensitivity (§2.2, §8) |
| R18 | smoother truth on gap days | **Adopted** | complete-truth-day θ is a listed robustness check for H1 (§9.3) |
| R19 | network cap vs 03 | **Adopted** (keep size-blind cap) | contingency counts computed after the cap (§4) |
| R20 | downloads and synthetic compute | **Adopted** | priorities 1–3 in `13_downloads.csv`; exploratory items after panel freeze; EECU budgeting; synthetic gate at arm/scorer/meta level with a fixed synthetic F, plus a 10-replicate LONO plumbing check (§11, §12.4) |
| R21 | sliding prospective start | **Adopted** (ruling 2) | fixed 2027-04-01 → 2028-03-31; one pre-committed slip rule (§6) |
| R22 | D6 must be coded first | **Adopted** | D6 rule is frozen code under `p1v2-spec` (§3.1) |
| R23 | small corrections | **Adopted** | H2 margin defined (0, SESOI 5 % reported); arm-selection bound uses the cluster-t if D < 15 networks; HDD/CDD and stagnation thresholds tagged [verify] |

---

## 2. What is new (novelty statement; quoted verbatim in `p1v2_spec.yaml`)

**Prior work this study builds on and must be distinguished from:**
- **Bajgain et al. 2026** (*ACS ES&T Air*, doi 10.1021/acsestair.6c00035): the error of a subsample of a monitoring
  network against the network's own mean. It addresses the k ≥ 1 segment of our curve.
- **US EPA network assessment guidance and the NetAssess tools** (removal bias, area served) [verify current version and
  citation]: which existing monitors are redundant within a network.
- **Malings et al. 2020** [verify which 2020 paper is meant and what it estimates before citing; re-read it per R12].
- **Model–monitor fusion:** the space–time downscaler of Berrocal, Gelfand & Holland (2010, *JABES*), EPA's fused
  air-quality surfaces, and satellite–ground products calibrated to monitors (van Donkelaar/ACAG) [verify citations].
  These estimate a field **given** monitors.

**What this study adds:**
1. **The k = 0 → 1 step, measured against the best admissible free estimate.** The value of the first monitor is
   measured against a free estimate that uses every input available for an unmonitored city: CAMS, ERA5, fire,
   inventories, calendar and geography. It is trained out of network and out of footprint, and every arm runs under one
   information clock. Prior network-thinning work starts from a network that already exists. Fusion work assumes the
   monitors exist.
2. **How much that value varies between networks, and whether it can be predicted** for a city with no monitor. This
   is tested on networks that the prediction never saw (H3), and in time on a year that had not happened when the
   models were frozen.
3. **A reference-grade, population-weighted truth**, blocked at 2 km and fixed across k, scored on local days across
   many networks and continents, with the free-estimate and station arms on one scale.
4. **Where the stations come from:** an operator siting rule against random siting, relative to F\*, and the
   dependence of the curve on ventilation, episodes and human activity (registered secondary and exploratory).

**What it does not claim:**
- The k ≥ 2 shape is the Bajgain-type curve, re-expressed relative to F\* on reference networks. It is presented that
  way.
- The error is measured against the network's own composite, not against an independent exposure field (§3.6).

---

## 3. The truth

### 3.1 Eligibility and the background rule (frozen code at `p1v2-spec`)

- **Site class.** Use the declared class where it exists: EEA type/area, AQS location setting, JP 一般局/自排局, KR
  roadside, MOENV type. Otherwise use the derived class (§8.6).
- **Industrial sites** (declared or derived) are excluded from the truth and from the input draws.
- **Traffic sites** (declared, else derived) are excluded from the truth but kept in the input draws.
- **Background truth** is primary **if**, after the network cap, it keeps ≥ 80 % of P1 cities and ≥ 90 % of
  networks. Otherwise the primary is all-type truth minus industrial, and background truth becomes the sensitivity.
  The decision is computed mechanically from metadata counts by the panel code.

### 3.2 Partitions

For each city, draw **R = 5** seeded partitions (the seeds sit in the panel-freeze manifest). Raise R to 10 if, on D,
the median partition Monte Carlo SE of θ_c(1) exceeds 0.1 × the between-city SD.

Each partition:
- draws **m_T = 3** truth sites, one per population tercile of the sites' GHS-POP Voronoi cells, in turn, with a plain
  draw where a tercile is empty;
- keeps every new truth site ≥ 2 km from those already drawn;
- sets the **pool Π_r** = every non-industrial site > 2 km from all truth sites. Sites within 2 km of a truth site are
  unused in that partition (counted).

A **second partition set with m_T = 5** exists only for the P5/P8 sensitivity and for H5's co-requirement.

**Panel membership.** Try k_city = 8, 5, 3, 1 in that order, all with m_T = 3. Take the first k_city for which
≤ 200 rejection-sampling attempts give 5 partitions with |Π_r| ≥ k_city + 1. One partition set serves every k, so
**P1 ⊇ P3 ⊇ P5 ⊇ P8** and the truth never depends on k.

### 3.3 Weights and composite

- **Weights:** GHS-POP R2023A, epoch 2025, 100 m. Voronoi cells of the truth sites, clipped to the UC polygon. An
  iterative 50 % cap. Fixed for the whole window.
- **Composite:**
  `T_r(d) = Σ_s w_s·m_s(mon(d)) + Σ_{present} w_s·a_s(d) / Σ_{present} w_s`, where
  `a_s(d) = y_s(d) − m_s(mon(d))` and m_s is the site's calendar-month mean in the primary window (window mean if fewer
  than 10 valid days).
- **Valid truth day:** the present sites hold ≥ 80 % of the weight.
- **Site breaks** (method change, relocation > 100 m, T640 alignment date, taken from metadata) split a site into
  periods, each with its own m_s.
- **Sensitivities:** equal weights; GHS-POP epoch 2020; LandScan 2023; WorldPop 2025; 70 % rule; complete-truth days.

### 3.4 Coverage diagnostic

Report the share of UC population within 5 km of a truth site. Cities below 0.5 are flagged and dropped in a
sensitivity.

### 3.5 Truth noise (descriptive only)

σ²_T is the delete-one-site jackknife variance of the composite. The split-half estimate is not available at
m_T = 3; it is used with the m_T = 5 set.

### 3.6 What the truth means (R5)

The target is **the population-weighted composite of the network's own held-out reference sites**. It shares the
network's instruments, calibration and siting philosophy with the input stations. So:
- θ contains an "agreement with your own network's scale" component that F\* cannot have;
- θ_∞ is a **lower bound** on the error against the true population-weighted field;
- the shared-bias floor is not identified without an independent truth.

This wording goes into the spec, the abstract and the limitations.

---

## 4. Panels and the k grid

| panel | k | requirement (m_T = 3) | use |
|---|---|---|---|
| P1 | 0, 1 | pool ≥ 2 | H1, H2, H3, H5, H-M1 |
| P3 | 0–3 | pool ≥ 4 | **H4**; primary balanced curve |
| P5 | 0–3, 5 | pool ≥ 6 | registered secondary balanced curve |
| P8 | 0–3, 5, 8 | pool ≥ 9 | exploratory; asymptote headline from the balanced P8 fit |

**Contingencies.** All counts are taken after the size-blind cap of 6 cities per network, on metadata, at panel freeze:
- **P3:** fewer than 10 confirmatory networks → H4 moves to registered secondary.
- **P5:** fewer than 8 networks → the k = 5 curve is exploratory.
- **P8:** fewer than 5 networks or fewer than 10 cities → k = 8 is dropped.

**Selection check.** Compute θ(1) on P3 − P1 with a 95 % network-bootstrap CI (cluster-t below 15 networks), using
P3's cities and the complementary cities. If the CI excludes 0, state that the curve beyond k = 1 describes dense
networks.

---

## 5. The arms

### 5.1 Free estimate (k = 0)

- **F0.** Raw CAMS NRT PM2.5, population-weighted over the UC. For each hour use the most recent run (leads 0–11 of
  the 00 and 12 UTC runs) [verify the GEE run and step structure]. The centroid version is a sensitivity.
- **F1.** LightGBM:
  - hyperparameters fixed a priori: 500 trees, learning rate 0.03, 15 leaves, min_data_in_leaf 200, feature and bagging
    fractions 0.8;
  - monotone +1 on CAMS PM2.5; L2 loss on the linear scale; 5 seeds averaged; `n_jobs` pinned.
- **Training (R2, R3).**
  - **D networks only.** For a target city in network n, train on D cities that are in another network **and** lie
    more than 300 km from every city of n.
  - **Label (R13):** each training city's composite built with the scoring-truth rules (background class, GHS-POP
    Voronoi, 50 % cap, ≥ 80 % weight) over all its truth-eligible sites. Cities need ≥ 3 such sites; at most 10 cities
    per network; city weight 1.
  - The distinct training sets are determined by network × exclusion zone. **All of them, for D and Cn targets alike,
    are fitted and hashed at `p1v2-discovery`.** This needs only Cn city coordinates, never Cn PM2.5.
- **F1-linear.** Ridge on the same features; the pre-declared fallback.
- **F\*.** The one of {F1, F1-linear, F0} with the lowest network-weighted within-D LONO MSE. Within 2 % of the best,
  F1 is kept. F0 appears on every curve.
- **Sensitivities:**
  - **F1-ACAG:** adds the ACAG V6.GL.02.04 2019–2023 mean. It answers how much of a station's value a satellite–ground
    product already holds.
  - **F1+:** adds MAIAC and GEOS-CF v1/v2; never used for 2027.
  - **F1-region:** leave out the whole UN M49 subregion.
  - Exclusion radii of 100 and 600 km.
- **Optimism check (R3, adapted).** On D, F1 trained on 2023-07 → 2025-06 and scored on 2025-07 → 2026-05, against F1
  under standard LONO on the same days. The gap is the same-date regional benefit, reported and carried into the 2027
  interpretation.

**Frozen F1 feature list.** Every feature exists for an unmonitored city and for 2027.

| group | features |
|---|---|
| CAMS (population-weighted UC, local day) | PM2.5 mean, max hour, 3-day trailing mean, ratio to the 30-day trailing mean; PM10; AOD550 total, dust, OM, BC, sulphate (+ nitrate/ammonium if bands exist [verify]) |
| CAMS cycle | 48R1 / 49R1 |
| ERA5 (population-weighted) | BLH mean and min 00–06 local; T2m; RH (Magnus); 10 m speed, u, v; precipitation; SSRD; MSLP; 24 h ΔT2m |
| fire | GFAS v1.2 PM2.5 fire emission within 100 and 300 km, days t and t−1 |
| calendar | day-of-year sin/cos; day of week (per-ISO weekend); public holiday (`holidays` 0.107, pinned); fireworks/festival flag (`fireworks_days.csv`) |
| emissions (static) | EDGAR v8.1 2022 PM2.5 density in UC; sector shares RCO, TRO, ENE, IND, AWB; local share L = E_UC/E_100 km |
| form (static) | log UC population, area, built-up share, built m² per inhabitant, polycentricity, population within 25 km, population-weighted VNL 2023, major-road density |
| geography (static) | relief P95−P5 (UC + 10 km), closure, distance to coast, \|lat\|, Köppen main class |
| economy (static) | WB income group FY2026; GDP pc PPP 2023 |

**Coverage assertion.** `require_covers` pattern: every listed column must be present; an omission needs an
`allow={col: reason}` entry, which is printed in the manifest. The assertion also checks:
- provenance tags exist and no column is PM-derived;
- no column comes from the inadmissible list (ACAG, GHAP, van Donkelaar, CAMS regional analyses or ensemble, any site
  attribute);
- no training row is from the target network or within 300 km of it;
- no training row is from a Cn network.

### 5.2 Station arms

| arm | day t | info |
|---|---|---|
| **M_k** | equal-weight mean of the valid input stations; R_k(t) if none are valid | stations ≤ t |
| **R_k** | `log ŷ = log max(F*,1) + β̂_t`, where `β̂_t = n/(n+14)·median_{[t−90,t−1]}(log M_k − log max(F*,1))` | stations < t; strict subset, own curve only |
| **X_k** | `λ_k·M_k + (1−λ_k)·R_k`; λ_k ∈ [0,1], one per k, fitted on **D only** (LONO within D, with the 300 km zone); R_k on gap days | stations ≤ t |

- **Primary curve arm.** X if its D θ(1) beats M's with the upper 90 % network-bound below 0 (cluster-t if D has fewer
  than 15 networks); otherwise M.
- **Exploratory arms:** feature-dependent weights; residual block kriging; a campaign arm (calibration on the first
  90 valid days, then frozen); a Voronoi-weighted M_k.
- **Reported, inadmissible:** truth persistence.

### 5.3 Siting and neighbours

- **Random ordering:** the primary estimand.
- **Operator ordering:** a background site nearest the GHS-POP population-weighted centroid (the largest peak if
  polycentric), then greedy p-median.
- **Spread** (exploratory) and **worst class** (sensitivity).
- **N(d):** the nearest out-of-UC station from a different network-city, read and recalibrated; θ by distance bin
  (< 50, 50–100, 100–200, 200–400 km); exploratory.

### 5.4 Provenance lines (R16; in the spec)

| source | provenance [verify against cycle notes] |
|---|---|
| CAMS NRT | assimilates satellite AOD and trace gases, not surface PM; confirm for Cy49R1/50R1 |
| GFAS | fire radiative power × emission factors |
| EDGAR | activity × emission factors |
| ERA5 | no aerosol observations used as PM |
| Calendar | no PM |

`fireworks_days.csv` is frozen at `p1v2-spec`, before any panel PM2.5 is loaded.

---

## 6. Window and dates

- **Data window:** 2023-07-01 → 2026-06-30.
- **Primary scored window:** 2023-07-31 → **2026-05-11**. The 30-day burn-in is unscored for all arms. CAMS cycle 48R1
  runs to 2024-11-11 and 49R1 from 2024-11-12.
- **Out-of-era check:** 2026-05-12 → 06-30 (Cy50R1); scored, never tested.
- **Robustness:** θ(1) before and after 2024-11-12, paired within city; θ by water year.
- **Prospective year: 2027-04-01 → 2028-03-31**, fixed now.
  - **Slip rule (the only one allowed):** if `p1v2-prospective-freeze` has not been pushed by 2027-03-31, the year runs
    2027-07-01 → 2028-06-30.
  - **Scoring:** on provisional feeds after 2028-06-30, then re-scored on validated EEA/AQS when released. Both are
    reported, and the provisional scoring is the confirmatory one.
  - **CAMS cycle:** if a new cycle starts inside the year, the frozen F1 keeps 49R1 as its cycle value and θ is
    reported split by cycle.

---

## 7. City estimand, uncertainty, noise

- **Draws.** Per partition, 100 nested random orderings (all combinations when C(|Π|,k) ≤ 100); raised to 400 by the MC
  rule.
- **Daily errors.** For each (city, arm, k), compute the draw-averaged daily squared error ē²(t) over partitions and
  orderings.
- **θ_c(k)** = log[mean_t ē²_k / mean_t ē²_F], **raw**. This is the value every confirmatory test uses.
- **V_c** = moving-block day bootstrap (14-day blocks, B = 500; the same days for every arm and k) **plus S_part/R**,
  where S_part is the covariance of the partition-level θ vectors (R9).
- **Descriptive corrected θ\*.** Defined as log[(MSE_k − σ̄²_T)/(MSE_F − σ̄²_T)]:
  - shown beside raw for the curve shape, φ, γ, θ_∞ and k₅₀;
  - a city enters the corrected summaries only if σ̄²_T/MSE_F ≤ 0.5, which is independent of k (R6);
  - stated bias: covariance of input and truth errors makes θ\* too steep; bounded by the 5 km block sensitivity and
    the input–truth distance covariate.

---

## 8. Metrics and factors

### 8.1 Metrics

- **Primary:** MSE on the linear scale. Always reported with RMSE and % MSE reduction.
- **Co-reported for H1/H2 and run for every between-network moderator (R5):** θ_V = log(V_k/V_F), where
  MSE = bias² + V.
- **Secondary:**
  - log-MSE;
  - level/seasonal/synoptic split;
  - anomaly r;
  - Peirce skill at 15 and 25 µg m⁻³ and at the burn-in P90.

### 8.2 Factor matrix

**Admissible** means the factor exists for a city with no monitor. Within-city factors are only ever used as
within-city contrasts.

| domain | factor | dataset (res.) | formula | role |
|---|---|---|---|---|
| met (within) | ventilation | ERA5 hourly BLH, u10, v10 (0.25°) | VI_d = mean_L(BLH)·mean_L(\|U10\|); VIa = log VI − city × month median; within-city terciles, cuts frozen for 2027 | **H-M1** (secondary in Branch A; conditional in Branch B) |
| met | stagnation, LTS, inversion | ERA5 single + pressure levels | 10 m wind < 3.2, 500 hPa < 13 m s⁻¹, precip < 1 mm [verify]; spell ≥ 3; LTS = θ850 − θ2m at 06 local | exploratory within |
| met | rain | IMERG V07 Final/Late (0.1°) | ≥ 1 mm, ≥ 10 mm, previous 24 h | exploratory within |
| met | dust/smoke days | MERRA-2 M2T1NXAER | DU/TOT ≥ 0.5 & TOT ≥ 0.3; (OC+BC)/TOT ≥ 0.5 & TOT ≥ 0.3 [verify] | exploratory within (≥ 20 days) |
| met | wind regime, sea breeze | ERA5 850 hPa, 2 m | sectors; regional k-means; coastal flag | exploratory within |
| met | humidity | ERA5 | drop RH ≥ 90 % days | sensitivity |
| met | HDD/CDD | ERA5 T2m | Eurostat definitions [verify] | H-M1 confound control; exploratory |
| met | CAMS cycle | ECMWF | 48R1/49R1 | F1 feature; robustness |
| met | ENSO, water year | ONI | — | robustness |
| climate | Köppen main class, latitude band | Beck 2023, 1 km | at the centroid | **stratifier**; descriptive (tropics not tested) |
| emissions | local share L | EDGAR v8.1 2022 | E_UC/E_100 km | F1; **G2 candidate** |
| emissions | solid fuel / burning share | EDGAR sectors | (RCO+AWB)/total | F1; G2 candidate |
| emissions | fire intensity | GFAS | mean daily within 300 km | F1; G2 candidate |
| emissions | **secondary-aerosol share** (R17) | CAMS NRT | (SU + NI + AM AOD)/TOT AOD, window mean (SU/TOT if NI/AM absent) | **G2 candidate** (expected: more secondary → higher coherence → larger φ, smaller 1→3 gain) |
| emissions | CAMS-GLOB-ANT, CEDS, WHO cooking fuel | — | — | sensitivity |
| human | weekday, holiday, fireworks/festival | `holidays`, CSV | flags | F1; exploratory within; **robustness R-H** (drop fireworks + top 1 % days; tail-concentration report) |
| human | heating season, burning days | HDD × RCO; MERRA-2 smoke | — | exploratory within |
| human | school terms, construction, mobility, COVID | — | — | excluded (no global data; outside window) |
| economy | income group, GDP pc | World Bank | HIC vs non-HIC | **stratifier**; F1; G2 candidate (confounded; no causal wording) |
| form | UC size, sprawl, polycentricity, heterogeneity CVs, VNL | UCDB, GHS, VNL, OSM | as v1 §10.4 | F1; G2 candidates on φ; exploratory |
| geography | relief, closure, coast, UC diameter | GLO-30, Natural Earth | as v1 §10.5 | F1; G2 candidates |
| geography | region (M49) | — | — | **stratifier**; F1-region sensitivity |
| geography | **CAMS observability** (R17) | MODIS/VIIRS cloud fraction or MAIAC retrieval share over the UC [verify asset] | annual valid-retrieval fraction | exploratory between |
| geography | applicability (DI of target to D training) | F1 feature space | Meyer & Pebesma | G2 candidate; H3 predictor candidate |
| siting | site class (declared/derived) | metadata; OSM; WRI GPPD | traffic-like: motorway/trunk/primary < 50 m, or > 200 m major road within 100 m; industrial-like: industrial landuse > 20 % of a 500 m disk, or ≥ 100 MW plant within 3 km; tuned once against declared labels before the panel freeze | truth rule; operator arm; exploratory |
| siting | input–truth distance; input–centroid distance; site_dz; redundancy | coordinates, GLO-30 | per draw | exploratory; 5 km-block sensitivity |
| measurement | method class, T640 alignment, data version, zero-clipping, uptime | AQS/EEA metadata, QC flags | — | exploratory; within-US method contrast; drop-T640 and validated-only sensitivities |
| measurement | **cross-method truth** (R5) | AQS FRM/FEM codes; EEA method | FRM-only truth vs FEM inputs and the reverse | registered sensitivity |
| design | σ²_T/MSE_F, pool size, scored days | — | — | **nuisance** in every moderator model |
| inference | **EEA regional clustering** (R17) | M49 subregions | inference unit = subregion for EEA | sensitivity (H-M1 and moderators) |

**Diagnostics only (inadmissible as predictors):**
- decorrelation length;
- observed site CV and COD;
- unshared fraction;
- the A/W decomposition;
- the block-kriging expected curve;
- an ACAG/GHAP urban increment ratio.

**H-M1 confound sensitivity.** Re-cut the strata on the residual of log VI after partialling out HDD/CDD, the holiday
flag and the burning-day flag within each city.

**Stratified-analysis rules:**
- exogenous strata only;
- the same truth in every stratum;
- ≥ 60 days per tercile and ≥ 20 per flag stratum, else the city drops out of that analysis (counted).

---

## 9. Hypotheses and multiplicity

### 9.1 Confirmatory structure

| branch | where confirmatory tests run |
|---|---|
| **A** (Cn ≥ 8 networks and ≥ 25 P1 cities, balance passed) | Cn networks, in-window (2023-07-31 → 2026-05-11). 2027 is a registered replication. |
| **B** (otherwise) | the 2027 prospective year (§6) on **all** networks. The in-window Cn is a registered secondary check. H3 is scored only on networks the PI never saw (Cn networks in 2027). |

**Step 1 — gate.** **H1:** the first station beats the free estimate, θ̄(1) < 0 for the primary arm vs F\*, on P1,
raw, one-sided α = 0.05. If H1 fails, nothing else is tested.

**Step 2 — Holm** over the remaining family at α = 0.05. Each test supplies one p-value: one-sided for directional
hypotheses, two-sided for H-M1. Holm uses the p-values whatever their sidedness, and this is stated.

| id | statement | panel | test |
|---|---|---|---|
| **H2** | fusion beats reading at k = 1: θ̄(X₁ vs M₁) < 0 (SESOI 5 %, log 0.95, reported) | P1 | engine §10.1, one-sided |
| **H3** | the D-built 80 % PI for a new network's θ(1) is calibrated | P1 | p = one-sided network-bootstrap test of H0: coverage ≤ 0.65; **success also needs** point coverage in [0.70, 0.92]; confirmatory only if scored on ≥ 10 never-seen networks, else registered secondary |
| **H4** | stations 2–3 add materially: θ̄(3) − θ̄(1) < log 0.9, **raw** | P3 balanced | engine §10.1 on yi − log 0.9, one-sided |
| **H-M1** | the first station's value differs between the lowest and highest VIa terciles, θ̄_low(1) − θ̄_high(1) ≠ 0, raw | P1 | two-sided; **in the family only under the power rule below** |

**Holm levels** (after the gate): with {H2, H3, H4} they are 0.0167, 0.025 and 0.05. With H-M1 added they are 0.0125,
0.0167, 0.025 and 0.05. A hypothesis demoted by §4 or by the power rule leaves the family **before** confirmation is
scored, and the levels shrink accordingly.

**Engine p-value for H1, H2, H4 and H-M1:** the maximum of the REML-t and the CR2 p-values, so both must reject (§10.1).

**H-M1 power rule** (pre-committed). H-M1 stays in the family only if its power at α = 0.0125, recomputed with D's
realised variance components and the branch's realised network count, is ≥ 0.5 at |δ| = 0.10. On planning values this
fails for every Branch A size (0.16–0.41 at 8–15 networks) and passes in Branch B from about 20 networks (0.58 at 20,
0.82 at 30). In Branch B the per-city SE is larger, because one year gives about 120 days per tercile, so the rule uses
the realised SE. **Default consequence: H-M1 is registered secondary in Branch A.**

### 9.2 Gated family 2 (only if H1 is rejected; Holm within the family, α = 0.05)

- **H5: operator vs random siting at k = 1**, two-sided. It must also reject with equal-weight truth and with the
  m_T = 5 partition set where available (R14). Truth-blocked first choices are counted.
- **≤ 2 between-city moderators** from the G2 candidates of §8.2. Selection rule: the largest |standardised effect| on
  D among those with the stated sign at posterior probability ≥ 0.9. Analysis: Mundlak split. Also reported on θ_V.
- **≤ 1 further day-level moderator** (or H-M1 if it was demoted from family 1). Same rule.

### 9.3 Registered secondary and robustness

**Registered secondary:**
- H1 against the informative margin log 0.5;
- θ_V for H1 and H2;
- curves on P3 and P5, and P8 (exploratory);
- φ, γ, θ_∞ and k₅₀, both raw and θ\*;
- the R_k curve and the operator curve;
- Winkler score of H3's PI against a naive PI;
- the cross-method truth;
- in Branch A, the 2027 replication; in Branch B, the in-window Cn check;
- the out-of-era weeks.

**Listed robustness checks for H1:**
- complete-truth days;
- 70 % weight rule;
- equal weights;
- no malfunction screen;
- validated data only;
- drop-T640;
- 5 km block;
- 100 and 600 km exclusion;
- complete-input days;
- R-H;
- EEA regional clustering.

**Exploratory:** everything else, with Benjamini–Hochberg at q = 0.10 on D, labelled D-only.

---

## 10. Models and software

### 10.1 Confirmatory engine (R; exact calls, frozen in `p1v2_meta.R`)

```r
library(metafor); library(clubSandwich); library(wildmeta)
# d: one row per city (yi = theta_c or a within-city contrast, minus any margin); V: block matrix of V_c
fit <- rma.mv(yi, V, random = ~ 1 | network/city, data = d,
              method = "REML", test = "t", dfs = "contain", sparse = TRUE)
p_reml <- pt(fit$zval, df = fit$ddf, lower.tail = TRUE)          # one-sided "< 0"; two-sided = 2*min(p, 1-p)
rob  <- robust(fit, cluster = network, clubSandwich = TRUE)      # CR2 vcov, Satterthwaite df
p_cr2 <- pt(rob$zval, df = rob$ddf, lower.tail = TRUE)
if (rob$ddf < 4) {                                               # Tipton (2015): CR2 unreliable below 4 df
  cwb <- Wald_test_cwb(full_model = fit, constraints = constrain_zero(1),
                       R = 4999, seed = 20261217)                # cluster wild bootstrap (wildmeta)
  p_cr2 <- ifelse(coef(fit) < 0, cwb$p_val / 2, 1 - cwb$p_val / 2)
}
p <- max(p_reml, p_cr2)                                          # both must reject
```

- `rma.mv` has no Hartung–Knapp–Sidik–Jonkman option. `test = "t"` gives t-tests with model-based SEs and
  `dfs = "contain"` df [verify against the installed metafor version and record it].
- `wildmeta` argument names and weight options are to be verified at install. Webb weights are used if available,
  Rademacher otherwise. The choice is fixed in the spec.
- **Multivariate model on P3:** θ(1, 2, 3) with `random = ~ k | network`, `struct = "UN"`, falling back to `"CS"` if it
  does not converge.
- **Moderators:** `mods = ~ x_between + x_within` (Mundlak), with nuisance terms always included.
- **Boundary τ² = 0** is reported. The CR2 requirement protects against the anti-conservative model-based t.

### 10.2 Curve model (Stan via cmdstanpy; registered secondary / exploratory)

```
θ_c(k) = θ1_c + log[φ_c + (1−φ_c)·k^(−γ_c)],   k ∈ {1, 2, 3, 5, 8};   θ̂_c ~ MVN(θ_c, V_c)
θ1_c = β0 + x'β + u_n + v_c;   logit φ_c = α0 + x'α + u'_n + v'_c;   log γ_c = g0 + u''_n
priors: β0 ~ N(−0.5,1); α0 ~ N(−1.5,1.5); g0 ~ N(0,0.5); slopes ~ N(0,0.5)/SD; SDs half-N(0,1); LKJ(2)
```

- **Competitor:** exponential approach, chosen on D by PSIS-LOO (`arviz`).
- **Checks:** prior predictive and SBC (200 replicates).
- **Headline φ and θ_∞:** from the balanced P8 fit. The joint P1 ∪ P3 ∪ P5 ∪ P8 fit is labelled "conditional on dense
  networks".
- **Parity:** an intercept-only per-k Stan fit must match REML within 0.02.

### 10.3 Software (install on D:, versions recorded in the spec)

| tool | use |
|---|---|
| CmdStan + cmdstanpy (installing tonight) + C++ toolchain (RTools 4.x or `install_cxx_toolchain`) | curve model, SBC |
| `arviz` | LOO |
| **R 4.5.x + `metafor`, `clubSandwich`, `wildmeta`** (binary CRAN packages) | confirmatory engine. **R is required:** Python has no validated three-level REML with known sampling covariance plus CR2/Satterthwaite and a cluster wild bootstrap; a home-made version would be the substitute the hard rule forbids. brms is not needed. |
| LightGBM, scikit-learn, `holidays` 0.107, geopandas, rasterio, `earthengine-api`, `timezonefinder` (installed) | F1, panel, drivers |

---

## 11. Data

### 11.1 Download list

The full list, with sizes, is in **`13_downloads.csv`**:
- **Priority 1** (panel-critical, before panel freeze): about 6–9 GB.
- **Priority 2** (F1 and strata, before code freeze): about 9 GB, of which OSM extracts are ~5 GB.
- **Priority 3** (exploratory and sensitivity, after panel freeze): about 8 GB.

All sizes are estimates. At the free night allowance this is roughly 2 nights for priority 1 and 4–6 nights in total.

**Cn supply (R1).** Priority 1 includes the no-account sources that may add fresh networks:
- Türkiye SİM (scrape; terms to check);
- Victoria EPA AirWatch;
- Hong Kong EPIC.

The request-only sources need the author's outreach: SAAQIS, CETESB (account), Malaysia DOE, Philippines EMB, SIATA,
Quito.

Freshness is decided by the ledger, not by the source's newness.

### 11.2 Panel QC (changes to the existing `scripts/p1v2_panel.py`)

| item | change |
|---|---|
| hourly bound | keep values ≥ −5; drop the day if the daily mean < −1 |
| sentinels | −9999, −999, 9999, 999.9; values ≥ 500 repeated in > 0.5 % of hours; the station-relative high rule (v1 §2.2) |
| zero-clip flag | added |
| day rule | ≥ 75 % of the local day's hours |
| site eligibility | ≥ 50 % valid days in the primary window |
| **malfunction screen (R7)** | replaces the coherence screen and the [1/3, 3] band: drop only if (r_others < 0.3 AND r_CAMS < 0.2), or flat runs/steps, or level outside [1/5, 5] × city median |
| site-break split | from metadata |
| city unit | UCDB R2024A + 2 km buffer; diameter ≤ 60 km; one network per UC (majority provider; other providers' sites merged as duplicates or dropped, listed) |
| `scored_days` | relative to the fixed truth |
| cap | 6 per network, size-blind |
| **sealing (R2)** | daily data of Cn networks written to `panel/sealed/` and readable only through `p1v2_io.load_pm()`, which refuses without `REGISTERED.json`; panel outputs for Cn are counts only |

---

## 12. Discovery, confirmation, gates

### 12.1 Freshness ledger and assignment (metadata and file scans only; at panel freeze)

1. **`p1v2_ledger.py`** scans every stored output under `kandy_pm25/data/processed/` (including `cnemc_panel`,
   `modular/*`, `fullnet`, `spatial_curve*`, `ladder_v2`, `paper1_curve`, `validation_ladder.csv`,
   `panel_census.csv`), `results/`, and the 2026-12-17 scratch (`p1_data/out`, `p1v2_plan/*`).
   - A city or site counts as **scored** if any file holds a PM2.5-derived statistic for it: mean, percentile, r,
     MSE, θ, skill, or a census summary such as `spatial_signal`.
   - Raw downloaded unit files do not count.
   - Output: `freshness_ledger.csv` with the evidence file per ID.
2. **Forced to D:** every network with a scored city.
3. **Fallback:** networks whose scored cities are ≤ 20 % of their P1 cities may be randomised; those cities are
   dropped from Cn scoring.
4. **Re-randomisation** of the eligible networks: 10,000 seeded draws, ~40 % of networks to D, balance (±1 network or
   ±10 %) on region, Köppen main class, tropical share, income group, and P1/P3 shares.
   - If no draw passes balance, keep the best-balanced draw and record "balance failed".
   - If forced-D networks already hold ≥ 40 % of P3 cities, D takes no more.
5. **Branch rule:** count the realised Cn after the cap → Branch A or B (§9.1). Print the Cn's networks, cities, region
   and tropical shares into the manifest.

**Expected outcome.** The review counted only 16 untouched networks with 19 cities [plan], so **Branch B is likely**.
In that case the confirmatory result arrives after 2028-06-30.

### 12.2 Gates and tags

| tag | frozen | before |
|---|---|---|
| `p1v2-spec` | this plan; `p1v2_spec.yaml` (constants, novelty text, provenance lines); `fireworks_days.csv`; class thresholds; D6 code; ledger code | panel build |
| `p1v2-panel-freeze` | panel outputs (Cn sealed); polygons; weights; partitions (both m_T sets); orderings; seeds; freshness ledger; assignment; branch; §4 contingencies | discovery code |
| `p1v2-code-freeze` | all code; **review gate closed; synthetic gate passed** | D run |
| `p1v2-discovery` | D results; F\*; primary arm; **all D-trained F1/F1-linear/λ_k models for every target zone, hashed**; H3 PI model (intercept or ≤ 2 G2 moderators); family-2 selections; power re-run; demotions; MC sizes | registration draft |
| `p1v2-registration` | lodged text (author); `REGISTERED.json` (OSF id + code-freeze and discovery hashes) | any Cn PM2.5 load |
| `p1v2-prospective-freeze` | = the registration objects, pushed to the remote | 2027-04-01 (slip rule §6) |
| `p1v2-confirm` | hashed stdout of the single confirmatory run | publication |

### 12.3 Code-review gate

- **Who:** an independent reviewer (a fresh agent session without this conversation, plus the labmate where possible).
- **What:** check the code against the registration, arm by arm and hypothesis by hypothesis.
- **Record:** `docs/p1v2_code_review_<date>.md`.
- **Condition:** no open findings at `p1v2-code-freeze`.

### 12.4 Synthetic gate (R6, R9, R20)

**Generator** (arm/scorer/meta level, fixed synthetic F):
- known θ1, φ, γ and δ;
- a **shared network siting bias** common to inputs and truth;
- input–truth error covariance that grows with k;
- σ²_T over-estimated by 1.5×;
- at the realised Cn network count.

**Pass criteria:**
- 90 % interval coverage of 0.85–0.95;
- **type-I error of H1, H2, H4 and H5 ≤ α** under their nulls (H4 null at exactly log 0.9);
- Holm/gate FWER ≤ 0.05 over 1,000 replicates.

**Plumbing check:** 10 replicates of the full LONO refit.

The gate runs locally; Kaggle CPU is used only if the replicate count needs it, under gotchas #93 and #95.

### 12.5 Guards (`InfoSet` and the loader)

**`InfoSet` assertions:**
- local station ids = exactly the k-subset;
- truth ∩ inputs = ∅, and input–truth distance > 2 km;
- no target-network row, no row within 300 km, and no Cn row in F1 or λ training;
- fits use days < t;
- the scored-day hash and the truth hash are identical across k.

**`p1v2_io.load_pm()`** refuses sealed Cn files without `REGISTERED.json`, and refuses any prospective-year PM2.5
before 2028-06-30.

**Planted-leak tests that must fail:**
- a truth site placed in the pool;
- a fitting station outside the k;
- a recalibration that uses day t;
- a same-network row, or a row within 300 km, in training;
- **a same-UC row from a different provider**;
- **a Cn row in training**;
- UTC days;
- a truth that changes with k;
- a PM-derived feature;
- **a sealed-file read before registration**.

---

## 13. Power (recomputed at the levels each test faces)

**Sources:**
- `integrated/power_v2.py` (chair);
- `hostile/h3_hm1.py` (reviewer);
- `stats/power_curve.py` (03).

**Design:** network resampling, 3 cities per network. All variance inputs are **[recheck]**.

| test | effect | level first faced | M = 8 | 10 | 12 | 15 | 20 | 30 |
|---|---|---|---|---|---|---|---|---|
| H1 gate | F\* ≈ scaled CAMS; old frame: one raw site beats scaled CAMS in 90 % of cities | 0.05 | high | high | 0.6–0.75 (audit, Bud0-like) | — | ≥ 0.75 | — |
| H4 (raw old-frame curves) | s = 0.5 | 0.0167 | 0.65 | 0.76 | 0.84 | — | 0.94 | 0.99 |
| H4 | s = 0.3 | 0.0167 | 0.53 | 0.56 | 0.62 | — | 0.85 | 0.95 |
| H4 | s = 0.2 | 0.0167 | 0.27 | 0.29 | 0.32 | — | 0.51 | 0.65 |
| H3 (reviewer; well-calibrated PI, D = 10) | — | 0.0125 / 0.05 | 0.54 / 0.66 | — | 0.62 / 0.74 | — | — | — |
| H-M1, two-sided | \|δ\| = 0.10 | 0.0125 | 0.16 | 0.22 | 0.29 | 0.41 | 0.58 | 0.82 |
| H-M1 | \|δ\| = 0.15 | 0.0125 | 0.37 | 0.54 | 0.67 | 0.80 | 0.94 | 0.99 |
| H2 | unknown until D | 0.0167 | simulate on D | | | | | |
| H5, moderators | as v1 §13 | family 2 | | | | | | |

**Reading:**
- **H-M1 is demoted** wherever the confirmatory set has fewer than about 20 networks (§9.1).
- **H4** is adequate if the true 1→3 gain is ≥ ~19 % and the set has ≥ 12 networks; it is weak at ~13 %.
- **H3** is marginal at ≤ 12 networks.
- **Branch B** (all networks, possibly 25–40) is the better-powered design for every test, apart from the one-year
  per-city SE for H-M1.

**Recheck on D before lodging:**
- the between- and within-network SDs of θ(1);
- the shrink factor s;
- the per-city stratum SE (1 year in Branch B);
- cities per network after the cap;
- the realised confirmatory network count;
- H2's effect and spread;
- H3 coverage at the realised D and Cn sizes.

Then apply §4 and the power rule. Margins never move.

---

## 14. Pipeline and scripts

| # | script | in → out | where |
|---|---|---|---|
| 1 | `p1v2_spec.yaml` + `p1v2_spec.py` | constants, novelty text, provenance → loader; test that the code matches the YAML | local |
| 2 | `p1v2_ledger.py` (new) | stored outputs + scratch → `freshness_ledger.csv` | local |
| 3 | `p1v2_fetch.py` (exists; add ucdb, metadata, gfas, edgar_sectors, koppen, gppd, turkiye, victoria, hk_epic) | → `data/processed/p1v2/raw/` | night |
| 4 | `p1v2_drivers_gee.py` | UC polygons → population-weighted local-day CAMS, ERA5, IMERG, MERRA-2 (monthly chunks, bounded edges; EECU budget logged) | GEE, night |
| 5 | `p1v2_static.py` | static inputs → `cities_static.parquet` with provenance tags | local |
| 6 | `p1v2_siting.py` | metadata + OSM + GPPD → `site_class.csv`, κ table | local |
| 7 | `p1v2_calendar.py` + `fireworks_days.csv` | → `calendar.parquet` | local |
| 8 | `p1v2_panel.py` (exists; §11.2 changes) | raw → panel; Cn sealed | local |
| 9 | `p1v2_truth.py` | partitions (m_T = 3 and 5), membership; composites for D only before registration | local |
| 10 | `p1v2_assign.py` | ledger + metadata → assignment, branch, manifest → **tag panel-freeze** | local |
| 11 | `p1v2_io.py` (new) | guarded loader | local |
| 12 | `p1v2_free.py` | F0; F1/F1-linear per network × 300 km zone (D-trained); sensitivities; optimism check | local |
| 13 | `p1v2_arms.py` (`InfoSet`) | M, R, X, operator, N(d), exploratory arms | local |
| 14 | `p1v2_score.py` | ē²(t), θ, θ_V, θ\*, strata δ, V_c (+ partition term) | local |
| 15 | `p1v2_meta.R` | §10.1 engine | local (Rscript) |
| 16 | `p1v2_curve.stan` + `p1v2_curve.py` | §10.2 | local; SBC local or Kaggle CPU |
| 17 | `p1v2_power.py` | D-calibrated power, demotions | local |
| 18 | `p1v2_synth.py` | §12.4 gate | local (Kaggle optional) |
| 19 | tests | `test_p1v2_panel.py` (exists), `test_p1v2_truth.py`, `test_p1v2_infoset.py`, `test_p1v2_io.py`, `test_p1v2_spec.py`, `test_p1v2_label_parity.py` | local |

**Order:**
1. spec → ledger → night downloads (priority 1, then 2);
2. panel → truth → assign (**panel-freeze**);
3. code, then tests, synthetic gate and review (**code-freeze**);
4. D run → power (**discovery**);
5. registration (author) → prospective freeze;
6. Branch A: Cn confirm now and replicate in 2027. Branch B: secondary Cn check now, confirm after 2028-06-30.

---

## 15. Decisions left to the author (genuine judgement calls; defaults recommended)

| # | decision | default |
|---|---|---|
| A1 | Exclusion radius for F1 training | **300 km**, with 100 and 600 km as sensitivities. 04's coherence bins: r 0.74 at 200–400 km and 0.50 at 400–800 km, so 600 km would be safer but would strip much of Europe and East Asia from training. |
| A2 | Publication route if Branch B fires | **A 2027 preprint** of the discovery results, the in-window secondary check and the lodged registration. The confirmatory paper follows after 2028-06-30. A Registered Report submission is the alternative. |
| A3 | Pursuing request-only networks to enlarge Cn (SAAQIS, CETESB, Malaysia, Philippines, SIATA, Quito) | **DECIDED by the author 2026-12-17: No (skip).** |
| A4 | Background-truth thresholds | **≥ 80 % of P1 cities and ≥ 90 % of networks.** |
| A5 | Operator siting as a gated family-2 test, not co-primary | **Gated family 2**, with the equal-weight and m_T = 5 co-requirements. |
| A6 | Redistributing CNEMC data | **Station IDs, code and per-city θ only.** |
| A7 | SESOIs | **H4 10 % (log 0.9); H2 5 %; H-M1 0.10.** H-M1 may be raised to 0.15 only on external grounds stated before discovery. |

---

## 16. Carried over from v1 unchanged

These items in `10_INTEGRATED_PLAN.md` still apply unless a section above changes them:
- **Units:** GHS-UCDB R2024A; 60 km cap; ≥ 5 merged sites; ≥ 180 scored days.
- **Feeds:** one feed per network (AQS T640-aligned; EEA E1a then E2a; MonitorAr; OpenAQ; CNEMC converted); the
  version flag.
- **Days:** local days for PM and drivers.
- **Burn-in:** 30 days.
- **Draw averaging:** draws averaged before logs.
- **Metrics:** v1 §8.
- **Exceedance skill rules.**
- **Known-failure table:** v1 §15, now extended by R2/R3 guards.

---

## 17. Freeze record (2026-12-17)

- **A1, A2 and A4–A7:** the author accepted the recommended defaults.
- **A3:** the author decided "No" (request-only networks are skipped).
- This plan is now frozen. Any later change goes in a dated amendment below this line, made before the step it affects
  and never after the results it would influence.
