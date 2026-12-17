# 21 — Hostile ML/MOS review of the free estimate F1 (k = 0) and the fusion arms (2026-12-18)

**Scope.** The design of F1 in `12_INTEGRATED_PLAN_v2.md` §5.1 (read with `05_measurement_data_free_estimate.md` §5–6 and
`11_HOSTILE_REVIEW.md` R2, R3, R13, R16), the station arms R_k / X_k and the λ_k learner (§5.2).

**Evidence base and its status.** Every number below that comes from data is from the **old, spent frames** only: the
2026-09 ladder union (47 old-discovery + 72 `ueyfr`-confirmation cities, 49 country networks, 69,622 city-days,
2021-08 → 2026-08) with the stored drivers (`drivers_v2`, `rich_streams` CAMS / FIRMS / terrain) they used.
**All such numbers are EXPLORATORY. They size and stress the design; they must never be quoted as Paper 1 v2
findings.** Nothing in `data/processed/p1v2/` was read. The prototype differs from the frozen F1 in ways listed in §6,
so its absolute skill is not F1's skill.

**Code.** `kandy_pm25/scripts/p1v2_f1_proto/` — `load_old_frames.py` (frame), `f1_proto.py` (F1 and 12 alternative
arms, LONO + footprint, 3 seeds), `f1_timeblock.py` (same-date exclusion), `cycle_break.py` (CAMS cycle steps),
`fusion_proto.py` (M_1, R_1, X_1, λ), `summarise.py`. Outputs:
`kandy_pm25/data/processed/modular/p1v2_f1_proto_exploratory/`. Seeds 20261217 + s. No commits made.

---

## 0. Verdict

No fatal defect. The F1 design is admissible as written: no input carries the target network's PM2.5, and
the 300 km footprint does what R3 asked. **Six major findings** change what F1 measures or how it fails.
1. **In-window F1 is better informed than the 2027 F1.** It can see other cities' labels on the same dates. Removing
   them costs about 3 % MSE (exploratory).
2. **The CAMS level moves at each cycle change, and 2027 will run on a cycle F1 never trained on.**
3. **A missing driver at prediction time breaks F1 silently.**
4. **A log target beats the frozen linear target even on linear MSE**, by about 17 % (exploratory, interval
   excludes 0).
5. **The F\* choice is a coin flip** on a noisy point comparison.
6. **λ_k has no stated objective**, and on old data X_1 ≈ M_1.

Each finding has a fix, and the fixes are collected in a dated amendment proposal (§7). None of the fixes touches
Cn data or needs a new download.

**Answer to "is F1 the best admissible free estimate?"** Not quite. In this prototype the LightGBM spec beats every
simpler alternative: per-region linear MOS, global MOS, regional quantile mapping and ridge. The log-target version
of the same LightGBM beats it. Monotonicity and the CAMS lag features are close to neutral. The static (city-constant)
features help, with an interval that covers 0.

---

## 1. Findings

Ratings: **fatal** (the confirmatory claim would be wrong or uninterpretable as planned), **major** (a material bias,
a missing rule, or an inference that would not survive review), **minor** (fix before code freeze; no effect on
the claim's direction).

| # | rating | finding | fix (→ §7) |
|---|---|---|---|
| **M1** | **major** | **Same-date regional information.** Under LONO + 300 km, F1 still trains on other networks' labels for the scored dates, and synoptic and smoke episodes are coherent over more than 300 km. Refitting F1 without any training row within the scored calendar quarter ± 14 d raised MSE by **+3.4 % network-mean [+0.7, +6.0] (90 % network bootstrap)**. By region: Europe +5 %, SE Asia +6 %, S Asia +4 % (exploratory, 1 seed). So the in-window θ(1) understates a station's value relative to 2027, where same-date labels do not exist. Branch B scores H3's PI, built in-window, on 2027, so the PI is shifted by construction. The plan's optimism check (train on 2023-07 → 2025-06, score later) confounds this with less training data and a different CAMS cycle mix. | A1: train F1 time-blocked (quarter ± 14 d) as the primary; keep standard LONO as a sensitivity; drop the confounded optimism check; build H3's PI on time-blocked θ |
| **M2** | **major** | **CAMS cycle steps, and 2027 runs on an untrained cycle.** ECMWF: 49R1 left assimilation unchanged but **revised the PM2.5 diagnostic formulae**; 50R1 brought new anthropogenic emissions (CAMS-GLOB-ANT) and GFAS with VIIRS FRP. MODIS-Terra AOD, one of the assimilated inputs, ended in December 2026 (05 §5.1). Exploratory step in median log(obs/CAMS) across the switch, net of a placebo one year away: **49R1 −0.41 [−0.51, −0.28]** (23 CNEMC cities, the only ones spanning it), **50R1 −0.03 [−0.17, −0.00]** (77 cities; Africa −0.36, Oceania −0.27 on few cities). The plan's rule, a "frozen F1 keeps 49R1 as cycle value", feeds 2027 50R1+ CAMS into a model that learnt the 49R1 level. In Branch B, the likely branch, the confirmatory F\* then carries an unlearnable level shift that a station removes, which inflates θ(1) for a reason unrelated to the network. | A4: cycle handling rule, PM-free harmonisation sensitivity, θ_V co-reported for 2027, split by cycle |
| **M3** | **major** | **A missing driver at prediction time fails silently.** With BLH set to NaN at prediction only (none missing in training), LightGBM sent every row down its default branch: per-city log-MSE ratio **+1.10 median (q90 +2.0)**, level ratio 1.77, and no error raised. The coverage assertion checks training columns, not prediction rows. ERA5/CAMS NRT outages, a renamed GEE band in 2027 or a failed join produce exactly this. | A3: prediction-time assertion; refuse rather than impute |
| **M4** | **major** | **Target scale.** The frozen spec chose L2 on the linear scale "because θ is scored on linear MSE". On old frames the log target with Duan smearing beats it **on linear MSE**: per-network mean Δ log-MSE **−0.187 [−0.304, −0.082]**; city median log-MSE ratio vs CAMS −0.24 vs −0.19; level median 1.00 vs 1.05. Heavy-tailed cities (IGP, CN winter) dominate the linear-scale gradient. The frozen F1 is therefore not the best admissible LightGBM. | A2: add F1-log to the F\* candidate set (pre-specified), or make it primary |
| **M5** | **major** | **The F\* choice is noisy and global.** F1 vs F0: network-mean Δ log-MSE **−0.059 [−0.240, +0.137]**. F1 beats raw CAMS in 68 % of cities but loses in N America (+0.08) and Latin America (+0.04 median). The rule (lowest network-weighted D LONO MSE, F1 kept within 2 %) is a point comparison whose sign is not identified at this size. Every θ's denominator rests on it. | A2: decision rule with a network bootstrap and a declared default; region-level F\* not adopted (selection on many small cells) |
| **M6** | **major** | **λ_k has no stated objective, and X ≈ M.** The plan says "fitted on D only" but not for what loss. On old data (3 partitions, 317 city-partitions), λ fitted LONO by network is **0.60–0.70** (in-sample 0.66; in-sample minus LONO θ: median 0.000). The single scalar does not overfit. Per-city oracle λ is **0.79 [IQR 0.65, 0.90]**, ranging from 0.55 (S Asia) to 0.90 (E Asia). θ(X_1 vs M_1) median **−0.007 [IQR −0.148, +0.244]**, so H2's SESOI (log 0.95) is unlikely to be met on the median, and a pooled pass would be carried by a few networks (S Asia: θ_X −0.29 vs θ_M −0.10). | A6: objective = network-weighted mean of θ_c(X_k vs M_k) on D; report the oracle-λ spread; H2 power re-run with this heterogeneity |
| m1 | minor | **Network key.** The stored frames spell one country two ways (ISO2 vs name: AU/Australia, FR/France, IN/India, JP/Japan, PK/Pakistan, TH/Thailand, GB/United Kingdom, US/United States). Read naively, LONO leaves the "other half" of 8 countries in training, a planted R3 leak. | A7: one canonical network table; assert every key maps |
| m2 | minor | **Trailing features on the PM-valid row set.** Computing the CAMS 3-day mean on rows that survive the PM join instead of the calendar changes **4.0 %** of rows. This is CAMS-only, so not target leakage, but it makes features depend on label availability, and that differs between D, Cn and 2027. | A7: all driver-derived temporal features computed on the full driver calendar before any PM join; test |
| m3 | minor | **Seeds.** Per-city seed SD of the log-MSE ratio: median 0.044, max **0.30**. Five seeds (plan) are acceptable; ten cost ~9 s/fit at n_jobs = 1. | A5 |
| m4 | minor | **`n_jobs` and determinism.** On this Windows box, LightGBM at n_jobs = 4 was **6× slower** than n_jobs = 1 (57 s vs 9 s per fit) and collapsed under two parallel processes (100 s/fit); multi-thread histogram sums are not bit-reproducible. "n_jobs pinned" should say what to. | A5: n_jobs = 1, `deterministic=True`, `force_col_wise=True` |
| m5 | minor | **Monotone constraint is partial.** +1 on CAMS alone leaves `cams_3d`, the 30-day ratio and lag unconstrained, so the response to a CAMS level shift is not monotone overall. Empirically neutral: no-monotone Δ +0.023 [−0.003, +0.049]. | A2: constrain CAMS PM2.5 and its 3-day mean; leave ratio features free |
| m6 | minor | **F1 intervals.** The plan uses none. If any are introduced, raw quantile LightGBM under LONO covers **0.72** at nominal 0.90 (Africa 0.47, Oceania 0.50, Europe 0.82). | do not add F1 intervals; if needed, split-conformal by network on D |
| m7 | minor | **Applicability index as H3 predictor.** The Meyer–Pebesma-style DI of a city to its training set did not track F1's relative skill (Spearman −0.08) or its level error (0.10). | keep DI exploratory, not a G2/H3 candidate without D evidence |
| m8 | minor | **R_k level and outage.** The log-median recalibration ends ~2 % low (level R 0.98 vs M 1.02). After a 120-day input outage, R decays to raw F\* as the 90-day window empties (last-30-day MSE 161.7 vs F\* 161.2). Holding the last β does not help (159.3), so the plan's rule is fine; the decay should be documented. | document; report level of R; no change |
| m9 | minor | **Site-derived static columns exist in the old frames** (`geo_n_stations`), the gotcha #73 class. F1's frozen list has none, but the old builders carried one. | A3: provenance tag check already planned; add a name blacklist test (`n_station`, `site`, `monitor`) |


---

## 2. Leakage audit (task a)

| check | design status | exploratory evidence (old frames) | verdict |
|---|---|---|---|
| Same city, second provider | one network per UC + 300 km zone (R3) | old frame: 0 cross-network city pairs < 25 km, 1 < 100 km, 21 < 300 km, 119 < 600 km | closed by design; add the canonical network key (m1) |
| Same network kept (LOCO) vs LONO | LONO | LOCO (half the target network left in training) beats LONO by **−0.025 [−0.049, −0.001]**; N America −0.02 vs +0.08, S Asia −0.50 vs −0.36, Oceania −0.33 vs −0.22 | the size of the leak LONO closes; closed |
| Footprint radius | 300 km (100/600 sensitivities) | R0 vs R300: −0.002 [−0.022, +0.016]; R600 vs R300: **+0.055 [+0.026, +0.087]** (lost training data, mainly Europe) | 300 km is right; 600 km costs skill, not leakage |
| Same-date regional information | not closed; "optimism check" only | time-block exclusion **+0.034 [+0.007, +0.060]** | **M1**: close by design |
| Rolling features | CAMS-only, trailing | no PM enters; row-set version differs on 4.0 % of rows | m2 |
| Target encoding of location | static features constant per city | dropping all static features: **+0.106 [−0.068, +0.268]** (worse, interval covers 0); no sign of harmful memorisation | admissible: static features exist for an unmonitored city; keep, with the m9 name test |
| CAMS assimilation | provenance line asked [verify] | ECMWF: global system constrains aerosol with satellite AOD only (MODIS Terra/Aqua, VIIRS SNPP/NOAA-20, PMAp); 49R1 assimilation "no updates"; 50R1 changes are emissions and chemistry; ceilometer (E-Profile) assimilation is an experiment, not operational. No surface PM2.5/PM10 found in any cycle 48R1–50R1. The regional ensemble (which does assimilate surface PM) is already excluded. | admissible; cite the cycle pages in the spec. Level steps are M2, not leakage |
| GFAS | FRP × emission factors | no monitor input; **the operational GFAS gained VIIRS FRP with 50R1** — check whether the archived GFAS v1.2 series used as a feature changed definition inside the window [verify] | admissible; add GFAS version to the cycle record |
| EDGAR v8.1 | activity × EF | no monitor input | admissible |
| ACAG V6.GL.02.04 | sensitivity only | geophysical estimate **calibrated to ground monitors by GWR** (WHO database lineage) → carries target-network information | agree with the plan: never in primary F1 |
| GHS-POP, VNL, OSM, DEM, Köppen, WB income | static | no PM | admissible |
| Calendar / fireworks list | frozen at spec | no PM if frozen before panel PM is loaded | admissible |


---

## 3. Strength: is F1 the best admissible free estimate? (task b)

**Arms compared** (all trained LONO + 300 km, cap 10 cities per network, city weight 1; scored per city against
raw CAMS on identical days). lmr = log(MSE_arm / MSE_CAMS), < 0 is better. "net-mean Δ vs F1" = mean over networks
of (lmr_arm − lmr_F1), 90 % network-bootstrap interval. **Exploratory, old frames.**

| arm | city median lmr | network-weighted lmr | beats CAMS (share of cities) | level (median) | median \|log level\| | r | within-month anomaly r | net-mean Δ vs F1 |
|---|---|---|---|---|---|---|---|---|
| F0 raw CAMS | 0 | 0 | — | 0.97 | 0.289 | 0.643 | 0.566 | +0.059 [−0.137, +0.240] |
| **F1 (frozen spec)** | **−0.189** | −0.059 | 0.68 | 1.05 | 0.256 | 0.687 | 0.592 | — |
| **F1-log (Duan)** | **−0.240** | **−0.246** | 0.73 | 1.00 | 0.240 | 0.691 | 0.579 | **−0.187 [−0.304, −0.082]** |
| F1 no monotone | −0.161 | −0.036 | 0.67 | 1.04 | 0.266 | 0.677 | 0.582 | +0.023 [−0.003, +0.049] |
| F1 no CAMS lags/ratios | −0.150 | −0.030 | 0.69 | 1.06 | 0.246 | 0.676 | 0.566 | +0.028 [−0.001, +0.057] |
| F1 no static features | +0.056 | +0.048 | 0.45 | 1.21 | 0.299 | 0.656 | 0.543 | +0.106 [−0.068, +0.268] |
| F1-linear (ridge) | +0.001 | +0.094 | 0.50 | 1.06 | 0.260 | 0.622 | 0.557 | +0.152 [−0.007, +0.304] |
| MOS global (a + b·CAMS) | +0.132 | +0.124 | 0.36 | 1.31 | 0.395 | 0.643 | 0.566 | +0.182 [−0.028, +0.376] |
| MOS per region | −0.007 | +0.086 | 0.52 | 1.01 | 0.254 | 0.643 | 0.566 | +0.145 [−0.059, +0.336] |
| Quantile mapping per region | +0.038 | +0.291 | 0.45 | 0.95 | 0.218 | 0.637 | 0.554 | **+0.349 [+0.105, +0.597]** |

**By region (F1, city medians; exploratory):**

| region | cities | F1 lmr | F1-linear | MOS-reg | QM-reg | F1 level | CAMS level | F1 anomaly r | CAMS anomaly r |
|---|---|---|---|---|---|---|---|---|---|
| Africa | 9 | −0.12 | +0.61 | +0.02 | +0.75 | 1.27 | 0.89 | 0.45 | 0.46 |
| E Asia | 32 | −0.19 | −0.19 | −0.09 | −0.40 | 1.12 | 1.26 | 0.61 | 0.61 |
| Europe | 34 | −0.16 | +0.21 | +0.02 | +0.28 | 1.05 | 0.98 | 0.62 | 0.57 |
| Latin America | 7 | +0.04 | −0.07 | −0.36 | +0.10 | 1.09 | 0.69 | 0.37 | 0.40 |
| N America | 9 | +0.08 | +0.62 | −0.14 | −0.00 | 1.32 | 1.22 | 0.56 | 0.63 |
| Oceania | 5 | −0.22 | +0.47 | +0.92 | +0.09 | 1.46 | 1.30 | 0.40 | 0.36 |
| SE Asia | 9 | −0.60 | −0.18 | −0.01 | −0.07 | 0.98 | 0.75 | 0.73 | 0.58 |
| S Asia | 12 | −0.36 | −0.23 | −0.14 | −0.13 | 0.80 | 0.69 | 0.54 | 0.49 |
| W/C Asia | 2 | −0.56 | −0.52 | −0.13 | −0.01 | 0.57 | 0.34 | 0.47 | 0.18 |

**Reading.**
- F1's gain over CAMS is mostly a level correction. It adds little day-to-day skill: within-month r 0.59 vs 0.57.
- Where CAMS timing is good but the level is wrong (SE/S Asia), F1 gains most.
- In N and Latin America, F1 does not beat raw CAMS on the median. The level ratio there is 1.32 for N America,
  where F1 learns the level from other regions. Per-region MOS wins in exactly these two regions and loses
  elsewhere, which is not a pattern one can select on before seeing Cn.
- Quantile mapping is clearly worst.
- Not tested here (no species bands on disk): CAMS PM10 and AOD species. Their admissibility is clear. Their value
  is an empirical question for D and belongs in the A2 candidate set only if pre-declared.

**Pre-specified improvement (A2).** Add F1-log to the F\* candidates. The choice rule becomes: F1-log if its D
network-bootstrap upper 90 % bound of Δ vs F1 is < 0; otherwise F1; then F0 replaces it only if F0 beats it with the
upper bound < 0. This is the plan's tie rule, made into an interval rule. Also: a city-relative training weight
(each training city's rows weighted 1/(n_c·Var y_c), matching the per-city log-ratio scoring) is a plausible
improvement **not tested here**; list it as exploratory only.


---

## 4. Robustness (task c) and calibration (task d)

- **CAMS cycles (M2).** F1 lmr by era (city medians, exploratory): 48R1 −0.29 (26 cities), 49R1 −0.19 (117),
  50R1 −0.31 (103). In-window F1 survived the 49R1 step because it had the cycle flag and both cycles in training.
  2027 will not have that.
- **Missing drivers (M3).** BLH absent at prediction time: log-MSE ratio +1.10 median, level 1.77, no error.
- **Distribution shift.** Africa and Oceania show the poorest anomaly r and the worst interval coverage. The DI of a
  city to its training set did not predict F1's relative skill (ρ −0.08). Shift is real, but this index does not
  see it.
- **Extrapolation.** Negligible in the old frame: at most 1.2 % of a city's days had PM2.5 above the training
  maximum, and 0.2 % had CAMS above it. Trees flatten above the training range, and the monotone constraint does not
  change that. In the new panel, with CPCB as India's only network under LONO, the Indian winter tail will be
  learnt only from CN/PK-like training cities. Report the share of target days above the training maximum per
  network as a diagnostic.
- **Seeds (m3).** Per-city seed SD of lmr: median 0.044, max 0.30.
- **Calibration (task d).** The plan uses no F1 intervals, and none should be added. Raw LONO quantile LightGBM
  covers 0.72 at nominal 0.90. By region: Africa 0.47, Oceania 0.50, LatAm 0.62, S Asia 0.70, E Asia 0.72,
  N America 0.74, SE Asia 0.74, Europe 0.82.


---

## 5. Fusion weight λ_k and forward-only recalibration (task e)

Exploratory, old frames.
- Setup: 3 partitions per city. Truth = equal-weight mean of 3 random stations, valid on days when at least 2
  report. Input = one other station. Burn-in 30 d for all arms. 317 city-partitions.
- Caveat: here the truth shares the network and instrument with the input, so θ_M is extreme (see R5).

| quantity | median [IQR] |
|---|---|
| θ(M_1 vs F1) | −1.11 [−1.78, −0.48] |
| θ(R_1 vs F1) | −0.21 [−0.61, +0.02] |
| θ(X_1 vs F1), λ LONO | −1.12 [−1.55, −0.50] |
| θ(X_1 vs M_1) | **−0.007 [−0.148, +0.244]** |
| λ LONO by network (range) | 0.60–0.70; in-sample 0.66 |
| in-sample minus LONO θ_X | 0.000 [−0.022, 0.000] |
| per-city oracle λ | 0.79 [0.65, 0.90]; S Asia 0.55, E Asia 0.90 |
| R with F0 vs R with F1 (log MSE ratio) | +0.111 [−0.064, +0.311]: F1's information survives recalibration |
| level of R / M / F1 vs truth | 0.98 / 1.02 / 1.08 |
| input gap share | 0.12 [0.04, 0.28] |
| 120-day outage, MSE: R first 30 d / R last 30 d / R holding last β / F1 / M without outage | 73.6 / 161.7 / 159.3 / 161.2 / 41.4 |

**Findings.**
1. **Overfitting.** None detectable for one scalar λ per k. LONO and in-sample λ differ by at most 0.06, and θ by
   nothing at the median.
2. **Information timing.** R_k uses days < t only: the rolling median and count are shifted by one day (by
   construction; the production code should carry a test that day t never enters β_t). λ is fitted on D with D-only F1, so it is consistent for Branch A's Cn.
   - For 2027, λ was fitted against an F1 with same-date information (M1), which is about 3 % better than the 2027
     F1. λ is therefore slightly low for 2027. A1 removes the mismatch.
3. **Objective (M6).** The objective is unspecified. The H2 contrast is heterogeneous, and its median is about
   zero.
4. **Gap days.** X = R on gap days, as specified. After about 90 days without input, R is raw F\*. That is honest
   (no stale level is carried) and is no worse than holding β. Report the gap share and the outage-length
   distribution per city.
5. **Level.** R ends about 2 % low because a median in log space is not a mean (m8). It is small, but it enters
   θ_R directly. Report it.


---

## 6. Prototype limits (why the numbers are not F1's numbers)

- **Frame:** the old union, labelled with an equal-weight mean of all complete stations (not the R13
  background/Voronoi truth); day = UTC day; a crude QC stand-in (city-days ≤ 0 or > 500 µg/m³ dropped).
- **Networks:** country (CNEMC = one network). The stored frames spell countries two ways (ISO2 in old discovery,
  names in the confirmation panel: `AU`/`Australia`, `FR`/`France`, `IN`/`India`, `JP`/`Japan`, `US`/`United
  States` …). Read naively that is 8 countries split into 2 "networks" each, a planted same-country leak. The loader
  normalises to ISO2 before any training.
- **Features:** CAMS PM2.5 at the centroid pixel from the 00 UTC run (no PM10, no AOD species, no max hour; the
  "max hour" slot holds lag-1 CAMS); ERA5 T2m, u, v, speed, BLH, precipitation, 24 h ΔT2m (no RH, SSRD, MSLP); FIRMS
  counts within 100/300 km, days t and t−1 (not GFAS); calendar with `holidays` 0.107; static: GHSL population,
  built-up, VIIRS NTL, major-road density, elevation, relief, enclosure, water share, |lat| (no EDGAR, Köppen, income,
  UCDB form, coast distance).
- **Seeds:** F1 = mean of 3 seeds; the variants use 1 seed (machine load), so paired variant−F1 contrasts carry a
  small seed term (quantified in §4).
- **Compute:** run locally (n_jobs = 1, 3 shards). Two private Kaggle kernels (`p1v2-f1-proto`, `p1v2-f1-timeblock`)
  and datasets (`p1v2-f1-proto-data`, `p1v2-f1-proto-tb`) holding the old frame were created as a fallback and are not
  used; the author may delete them.
- **Scale:** 49 networks, 32 of them single-city; the new panel will have fewer, larger networks.

---

## 7. Amendment proposal (dated 2026-12-18, for the author; nothing changes until he accepts it)

**Amendment proposal A-F1, dated 2026-12-18 (proposed; nothing changes until the author accepts it).** It changes the
frozen F1 spec (§5.1), the λ rule (§5.2) and the H3 input (§9). Its evidence is exploratory and comes from spent,
old frames; each item is re-checked on D before `p1v2-discovery` by the stated rule, not by inspection.

| id | change | rule / test | finding |
|---|---|---|---|
| A1 | **Time-blocked training.** For each target network, F1 (and F1-linear) are fitted per calendar quarter of scored days, excluding every training row dated within that quarter ± 14 d. Standard LONO becomes a sensitivity; the in-window "optimism check" is replaced by the reported difference (time-blocked − standard). H3's PI and the λ_k fit use time-blocked F\*. | same exclusion applied to all arms' F\*; cost ≈ 12 fits per network per seed (~2 min at n_jobs = 1) | M1, M6 |
| A2 | **F\* candidate set {F1-log (Duan smearing per training set), F1, F1-linear, F0}.** Rule on D: start from F1; switch to F1-log if the 90 % network-bootstrap upper bound of Δ(F1-log − F1) < 0; then F0 replaces the choice only if F0 beats it with the upper bound < 0. Monotone +1 on CAMS PM2.5 **and** its 3-day mean. | rule hashed at `p1v2-spec`; applied once on D | M4, M5, m5 |
| A3 | **Prediction-time coverage assertion.** Refuse to predict if any feature is NaN on a target row where that feature had no NaN in training, or if a CAMS band name or cycle is not in the frozen table. Name blacklist test for site-derived columns. | unit tests with a planted NaN and a planted `n_stations` column | M3, m9 |
| A4 | **CAMS cycle rule.** (i) Record every cycle and GFAS version change with its date in the spec. (ii) 2027: the frozen F1 is applied as registered, and θ is reported split by cycle. **θ_V (the variance part, invariant to a constant level shift) is co-reported for H1 in 2027**; it is not a substitute test. (iii) A PM-free harmonisation sensitivity: rescale 2027 CAMS PM2.5 by the subregion median ratio of new-cycle to 49R1 CAMS over land cells for matching calendar months, using CAMS only. (iv) Use any public parallel-run overlap ECMWF releases [verify] in place of (iii). | (iii) is computed before any 2027 PM is loaded | M2 |
| A5 | **Determinism.** LightGBM `n_jobs=1`, `deterministic=True`, `force_col_wise=True`, version pinned; 5 seeds (10 if the D budget allows); per-city seed SD reported. | hash includes these | m3, m4 |
| A6 | **λ_k objective.** λ_k ∈ {0, 0.02, …, 1} minimises the network-weighted mean of θ_c(X_k vs M_k) on D (LONO + 300 km, time-blocked F\*). Report the per-network LONO λ range and the per-city oracle spread. H2's power is re-run with the observed spread of θ(X_1 vs M_1). | rule hashed | M6 |
| A7 | **Hygiene.** One canonical network table (provider × ISO2), asserted on load. All driver-derived temporal features computed on the full driver calendar before any PM join, with a test that the features are invariant to deleting label rows. | tests | m1, m2 |

**Not proposed.**
- Per-region F\* or per-region MOS: they win in two regions and lose in the others, and choosing per region on D
  would be selection on small cells.
- F1 intervals.
- DI as a confirmatory moderator.
- ACAG in the primary F1. The plan is right on this.


---

## Sources

- ECMWF, *CAMS Model CY49R1 successfully upgraded on 12 November 2024* (forum) and the Confluence *Description of
  upgrade* page: assimilation section "no updates"; revision of the PM2.5 diagnostic formulae; aerosol constrained by
  AOD (MODIS Terra/Aqua, VIIRS SNPP/NOAA-20, PMAp). https://forum.ecmwf.int/t/cams-model-cy49r1-successfully-upgraded-on-12-november-2024/7622 ·
  https://confluence.ecmwf.int/x/uu0zGg
- ECMWF, *Implementation of IFS cycle 50R1 for CAMS* and CAMS news *CAMS global system gets upgrade* (May 2026): new
  anthropogenic emissions (CAMS-GLOB-ANT), updated prescribed emissions, GFAS with VIIRS FRP; heterogeneous chemistry
  revised. https://confluence.ecmwf.int/spaces/CKB/pages/621050847/Implementation+of+IFS+cycle+50R1+for+CAMS ·
  https://atmosphere.copernicus.eu/cams-global-system-gets-upgrade ·
  https://forum.ecmwf.int/t/copernicus-atmosphere-monitoring-service-cams-implementation-of-cycle-50r1/14851
- KNMI/CAMS2_82, *Cy50R1 upgrade evaluation* (verification note, 2026-03-31) — read for aerosol scores before the spec
  [verify]. https://atmosphere.copernicus.eu/sites/default/files/publications/CAMS2_82_bis_2024SC1_D82_bis.3.1.1-2025_Cy50R1_upgrade_evaluation_0.pdf
- ACAG / WashU, *Surface PM2.5* dataset page (V6.GL.02.04, 1998–2023; geophysical estimate calibrated to ground
  monitors by GWR) and van Donkelaar et al. 2016 *EST*. https://sites.wustl.edu/acag/datasets/surface-pm2-5 ·
  https://pubmed.ncbi.nlm.nih.gov/26953851/
- E-Profile ceilometer assimilation in CY49R1 (experimental, not operational): GMD 19, 11515 (2026).
  https://gmd.copernicus.org/articles/19/11515/2026/
