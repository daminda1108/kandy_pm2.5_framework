# Paper 1 v2 — statistics design of the station-count curve (expert 03, 2026-12-17)

**Role:** prediction-model evaluation, hierarchical models, meta-analysis, pre-registered design.
**Reads:** `00_BRIEF.md`; `docs/p1v2_DECISION_2026-12-17.md` (+ amendment 1); `audit_2026-12-16/p1_review_design_alternatives.md`
§2 (R1–R10) and §4; `p1_review_forensic_two_sensors.md` §2 and §4; `p1v2_data_availability.md` §1, §4.
**Scratch (read-only computations, reproducible):** `C:\Users\levi08\AppData\Local\Temp\claude\s\247379704668\scratchpad\p1v2_plan\stats\`
— `panel_tradeoff.py` (§3), `shape.py` → `shape_percity.csv` (§4, §9), `power_curve.py` (§9).

> Status: AI planning draft for the author. Nothing here is lodged. All numbers in §3 and §9 come from metadata or from
> the **retired** old-frame per-city vectors; they size the design, they are not results and must not be quoted as
> findings.

---

## 0. The design in eight lines

1. **Estimand:** the city's expected daily-error curve `θ_c(k) = log[ MSE_c(k) / MSE_c(0) ]`, k = 0, 1, 2, 3, …, against one
   **fixed** population-weighted truth per city, with the expectation taken over random k-subsets of the input pool.
2. **Truth and pool are partitioned once per city, at the level of 2-km site clusters**, so truth never changes with k
   or with the draw, and every input site is ≥ 2 km from every truth site.
3. **Three arms under one information clock** (station data through day t; every fitted parameter from days < t or from
   other networks): station mean `M_k`, cross-network fusion `X_k`, forward recalibration `R_k` (declared subset).
4. **Draws:** 5 truth partitions × 100 nested random orderings of the pool per city (all combinations when fewer);
   average MSE over draws **before** any log, any ratio and any inference. Operator-rule siting is a paired secondary.
5. **Nested panels, one rule:** P1 (k ≤ 1, ~90 cities) ⊃ P3 (k ≤ 3, ~45–55 cities) ⊃ P8 (k ≤ 8, ~12–17 cities). Every
   contrast is paired within city and estimated only on cities that have all the k it uses.
6. **Inference:** per-k and per-step multivariate random-effects meta-analysis (city within network), Hartung–Knapp;
   a Bayesian non-linear hierarchical curve `θ(k) = θ₁ + log[φ + (1−φ)k^(−γ)]` for the asymptote and moderators.
7. **Confirmatory family (Holm, 4 tests):** H1 first station beats the free estimate; H2 fusion beats the mean at k = 1;
   H3 prediction interval for a new network calibrated; **H4 stations 2–3 add ≥ 10 % MSE reduction over one**.
   Gated second family: ≤ 2 between-city and ≤ 2 day-level moderators chosen on discovery.
8. **Power is network-limited, not city-limited:** H4 ≥ 0.8 with ≥ 12 networks unless the true 1→3 gain is < ~20 %;
   a between-network moderator needs ≥ 20 networks **and** R² ≥ 0.5 of τ²; day-level moderators are well powered.

---

## 1. Estimand

### 1.1 Notation

- City c (GHSL urban centre), network n(c), local calendar day t ∈ S_c (scored days, §1.6).
- Truth `T_c(t)` (§1.3). Free estimate `F_c(t)` = the frozen F\* (F0 raw CAMS NRT or F1 LONO MOS, chosen on D).
- Input pool `Π_c` (§1.2). A k-subset `s ⊂ Π_c`, |s| = k. Arm a produces `Ŷ_{c,a,s}(t)`.
- Daily error `e = Ŷ − T`. Loss = squared error on linear µg m⁻³ (primary; §6 for the others).

### 1.2 The k grid (pre-committed, no privileged k)

`k ∈ {0, 1, 2, 3, 4, 5, 6, 8, 10, 12}`. k = 0 is F\*. A city contributes at k only if `|Π_c| ≥ k + 1` (so that at
least two distinct k-subsets exist; at `|Π_c| = k` the "curve" would be one site set with no design variance). No k is
named in a hypothesis except through the pre-declared contrasts in §7, and those were chosen for panel coverage (§3),
not for any Kandy count. "Bud1/Bud2" never appears.

### 1.3 Truth: fixed per city, identical for all k, arms and draws

The decision record's wording "sites ≥ 2 km from the input station" makes the truth depend on which station is drawn,
so the k = 1 and k = 3 arms would be scored against **different** truths (the R2 failure in a new form). I replace it:

1. Merge sites < 100 m / duplicate feeds (decision rule, with the ≤ 1 km guard).
2. **Cluster** the merged sites by single linkage at 2 km. In the old frame, 2-km clusters / sites has median 0.91
   (p10 0.67, p90 1.00; 79 cities) — so blocking costs ~10 % of sites in the median city and a third in the worst decile.
3. **Truth partition:** a seeded draw of whole clusters into the truth set `Θ_c` until it holds
   `m_T = clip(⌊n_c/3⌋, 3, 8)` sites; the rest form the pool `Π_c`. Because whole clusters are assigned, **every
   pool site is ≥ 2 km from every truth site**. Draw R = 5 partitions per city (seeds frozen at the panel freeze); the
   truth is fixed *within* a partition across every k, arm and draw.
   - The cap of 8 keeps depth for the pool in dense networks; the floor of 3 is the decision's minimum.
   - Stratify the draw so that each partition's truth sites span the urban centre: assign clusters by a seeded draw
     **within population terciles of their Voronoi cells**, falling back to a plain draw when a tercile is empty.
4. **Construction** (decision §4.2): site anomaly = site local-day mean − its window mean; population-weighted
   (GHSL 2020 Voronoi over **truth sites only**, clipped to the urban centre, weight cap 50 %) mean of anomalies over
   truth sites present that day; plus the weighted window level. A day is a truth day if ≥ ⌈2/3 · m_T⌉ truth sites have
   ≥ 18 valid local hours. Weights renormalise over present sites; anomalies remove the composition effect (R2).
5. **Sensitivities (registered):** equal-weight truth; all-truth-sites-present days; urban-background truth only
   (EEA/AQS type); `m_T = 3` fixed for every city (removes the truth-size–network-size coupling, §5.3).

**Challenge to the settled target (recorded, not overriding):** the population-weighted truth is right for exposure,
but with `m_T = 3–8` it is itself a noisy estimate of the city's population-weighted field. That noise is not
symmetric in k (§5), so the curve's *shape* must be noise-corrected even if H1 stays uncorrected.

### 1.4 Arms and the information clock

**One clock for every arm.** On scored day t, an arm may use: (i) free streams through day t; (ii) the k input stations'
data through day t; (iii) parameters fitted either on **other networks** (LONO) or on **this city's days < t**
(expanding window). Nothing else. The k stations are the **only** local stations the arm may touch, in reading or in
fitting (R9; the "extra fitting stations not counted in k" failure).

| arm | definition at day t | info set | role |
|---|---|---|---|
| `F` (k = 0) | F\*(t) | (i), (iii-LONO) | anchor of the curve |
| `M_k` mean | mean of the k stations' local-day values present on day t; **F\*(t) if none present** | (i)–(ii) | "read the stations" |
| `X_k` LONO fusion | `w₀(k) + w₁(k)·F\*(t) + w₂(k)·M_k(t)`, weights per k learned on other networks' cities with the same k-draw machinery; on gap days the recalibration `R_k` | (i)–(iii) | best same-day use; must beat `M_k` to be kept |
| `R_k` forward recalibration | affine `a_t + b_t·F\*(t)` fitted on days < t to `M_k` (expanding window, 90-day burn-in) | (i), (ii) up to t−1, (iii-city) | "campaign" use: **declared strict subset** (no same-day reading) |
| `P` (inadmissible) | truth persistence (T(t−1)); truth monthly climatology from the prior year | — | how much an existing network already knows; reported only |

Rules:
- **Same scored days for every arm and every k** (§1.6); the 90-day burn-in is unscored for **all** arms.
- `R_k` uses less information than `M_k` and `X_k`. It is never compared with them in a confirmatory test. It enters
  only its own curve (`R_k` vs F), which answers "what does a temporary campaign of k stations buy".
- The **primary curve arm** is chosen once on D, for all k jointly: `X` if its network-weighted θ(1) beats `M`'s by the
  pre-written rule (upper 90 % network-bootstrap bound < 0), else `M`. No per-k envelope (choosing the better arm at
  each k on the scored data is a forking path).
- Fusion weights `w(k)` are fitted for **every** k on the grid on other networks; for `k` where < 5 other networks
  have cities, `w(k)` is carried from the largest k that has (declared).

### 1.5 The city-level estimand

For partition r and k-subset s, `MSE_{c,a}(k; r, s) = mean_{t∈S_c} e²`. The city estimand is the **expected** MSE of
a randomly sited k-network:

`MSE_{c,a}(k) = mean_r mean_s MSE_{c,a}(k; r, s)` and `θ_{c,a}(k) = log[ MSE_{c,a}(k) / MSE_{c,F} ]`,

with `MSE_{c,F}` computed on the same partition-specific truth and averaged the same way.

- **Mean of MSE over draws, then log** (not the decision's median over draws of per-draw log ratios): the expected
  loss of random siting is the decision-relevant risk; a median of per-draw ratios answers "the typical site", which
  `M_1` and its operator-rule twin already cover. The median-of-draws version is a registered sensitivity.
- Steps: `Δ_{c}(k₁→k₂) = θ_c(k₂) − θ_c(k₁)`, always within city, same truth, same days (gotcha #91).
- Report beside every θ the absolute RMSE (µg m⁻³) and `100·(1 − e^θ)` "% MSE reduction".

### 1.6 Scored days

`S_c` = truth days (§1.3) within 2023-07-01 → 2026-06-30, after the 90-day burn-in, on which F\* exists. **Identical
for all arms and k.** Input gaps are handled inside each arm (fallback to F\*), so uptime is part of the estimand
(realistic). Sensitivity: "complete-pool days" (every pool site present), which isolates representativeness from
uptime. Cities with < 180 scored days are excluded by rule.

---

## 2. Draws

| scheme | when | use |
|---|---|---|
| **Nested random orderings** | primary | P = 100 seeded permutations of `Π_c` per partition; the k-subset is the first k. Each prefix is a uniform random k-subset, so the average over P estimates the expected-MSE estimand, and nesting makes the steps Δ(k−1→k) paired within a draw (lower variance). |
| **All combinations** | when `C(|Π_c|, k) ≤ 100` | replaces the permutations for that (c, k); weights equal. |
| **Operator rule** | registered secondary, paired with random | order: (1) urban-background site nearest the population-weighted centroid (if type metadata absent: nearest site to the centroid among sites not flagged traffic/industrial); (2..k) greedy p-median: each next site minimises population-weighted distance to the nearest chosen site. Contrast `θ_op(k) − θ_rand(k)` within city. |

- **Monte Carlo error rule (frozen):** on D, compute the between-permutation SE of `θ_c(k)`; P is raised (100 → 400)
  until the median MC SE is < 0.1 × the between-city SD of θ(k). MC SE is reported.
- **Averaging before inference** (gotcha #97): partitions and permutations are averaged inside the city; only the
  city-level `θ_c(k)` and its day-resampling covariance (§4.1) go to stage 2. Report the spread over partitions as
  a design-variance diagnostic; a city whose partitions disagree in sign of θ(1) is listed.
- Seeds for partitions, permutations, F1 learners (median of 5 seeds, decision) and the D/Cn draw are written into the
  panel-freeze manifest.

---

## 3. Panel trade-off: k_max against panel size

### 3.1 What the census says

`panel_tradeoff.py` on the forward metadata census (`census_ref_D{30,50}.csv`, reference grade, network = provider ×
ISO). Requirement at k_max: `n_eff ≥ 3 truth + k_max + 1` merged sites. `n_eff` = census sites × uptime retention ×
2-km blocking retention. Retention priors from the old frame: completeness retention median 0.83 / mean 0.65 (≥ 50 %
uptime) and 0.94 / 0.80 (≥ 30 %); blocking 0.91 median → planning case **×0.70 uptime, ×0.85 blocking**.

Cities / networks / cities with ≤ 6 per network / tropical, by k_max (D30 clustering):

| case | k ≥ 1 | k ≥ 2 | k ≥ 3 | k ≥ 5 | k ≥ 8 | k ≥ 12 |
|---|---|---|---|---|---|---|
| census, no attrition | 278 / 44 / 124 / 28 | 207 / 34 / 94 / 20 | 163 / 33 / 83 / 19 | 112 / 28 / 65 / 15 | 60 / 20 / 37 / 4 | 29 / 10 / 22 / 2 |
| ×0.85 × 0.85 | 163 / 33 / 83 / 19 | 112 / 28 / 65 / 15 | 92 / 25 / 55 / 13 | 54 / 18 / 33 / 3 | 26 / 10 / 21 / 1 | 12 / 6 / 12 / 1 |
| **×0.70 × 0.85 (planning)** | **112 / 28 / 65 / 15** | 72 / 22 / 41 / 6 | **60 / 20 / 37 / 4** | 29 / 10 / 22 / 2 | **17 / 9 / 17 / 1** | 9 / 5 / 9 / 1 |

The census over-counts relative to the brief's expected ~80–95 usable reference cities (it ignores the window and
OpenAQ truncation), so scale the planning row by ~0.8: **P1 ≈ 90 cities / ~25 networks; P3 ≈ 45–50 cities / ~16–18
networks; P8 ≈ 12–14 cities / ~8 networks**, and the tropics vanish above k = 3 (≤ 4 cities). D50 clustering raises
every cell ~20–40 % but admits cities up to 50 km wide; the 60-km diameter cap of the decision sits between.

### 3.2 Decision: one rule, nested panels — not one panel, not separate studies

- A single panel truncated at k_max = 3 throws away the asymptote; a single panel requiring k_max = 8 throws away
  ~85 % of cities and all of the tropics.
- So: **one eligibility rule per (city, k)** (`|Π_c| ≥ k + 1`) and three named analysis panels that are nested by
  construction: **P1 ⊃ P3 ⊃ P8**. Every estimate states its panel.
  - **H1, H2, H3** on P1 (k ∈ {0, 1}).
  - **H4** and the k ≤ 3 curve on P3 (k ∈ {0, 1, 2, 3}, same cities at every k).
  - **Asymptote φ and γ** on P8: exploratory (≤ 8 networks cannot confirm anything, §9).
- **Selection check (registered):** network size predicts curve shape (dense networks are where the asymptote is
  measured). Report H1's θ(1) on P1 vs on P3 vs on P8, and include `log(sites per km²)` in every curve model; if the
  P3 and P1 estimates of θ(1) differ by more than the SESOI the paper states that the curve beyond k = 1 is conditional
  on dense networks (forensic §4.8: "decide the denominator in advance").
- **Per-network cap:** at most 6 cities per network in every primary panel (seeded choice, **preferring cities with the
  largest pool** so the cap does not starve P3/P8); the rest are a sensitivity.

---

## 4. Curve model

### 4.1 Stage 1 — city level, with uncertainty

For each city, compute `θ_c(k)` for every eligible k and arm, and a covariance matrix `V_c` across (k, arm) by a
**moving-block bootstrap over days** (block 14 days, B = 500; the same resampled days for every arm, k, partition and
draw, so cross-k and cross-arm correlation is kept). Steps Δ come with their own bootstrap variance for free.

### 4.2 Stage 2 — non-parametric, the confirmatory engine

- Per k and per pre-declared step, a **three-level random-effects meta-analysis** (city within network): REML,
  Hartung–Knapp–Sidik–Jonkman t on (networks − 1) df; network-cluster-robust SE as a check.
- **Multivariate version** for the joint vector (θ(1), θ(2), θ(3)) on P3 with `V_c` as the within-city covariance
  (metafor `rma.mv`; unstructured between-network covariance, falling back to compound symmetry if it does not
  converge — rule frozen).
- Robustness: median of network medians with a network bootstrap (wild-cluster / cluster-t if < 15 networks).
- No monotonicity or concavity is imposed; violations are reported (share of cities with Δ(k−1→k) > 0).

### 4.3 Parametric curve — the interpretable layer (secondary, Bayesian)

Physics of averaging: if site anomalies share a city-wide component and carry site-specific parts with mean pairwise
correlation ρ̄, the variance of a k-site mean is σ²[ρ̄ + (1 − ρ̄)/k]; spatial clustering of real sites makes the decay
slower than 1/k. The forensic curve already has this form (`gain ≈ 1 − c_k(1 − ρ_k²)`). The jump 0 → 1 is a change of
estimator type (model → measurement) and is **not** on the averaging curve. Hence:

```
θ_c(0) = 0
θ_c(k) = θ1_c + log[ φ_c + (1 − φ_c) · k^(−γ_c) ]      k ≥ 1
```

- `θ1_c` — value of the first station (log MSE ratio vs F\*);
- `φ_c ∈ (0, 1)` — floor share: the fraction of the one-station error that more stations cannot remove (representativeness
  shared by the whole pool relative to the population-weighted truth, residual truth noise, and the arm's level error);
- `γ_c > 0` — decay rate (1 under exchangeable sites; < 1 when added sites are redundant).
- Derived: asymptotic gain over F\* `θ_∞ = θ1 + log φ`; `k_50` = k at which half of the 1 → ∞ gain is reached.

**Competitor (chosen on D by PSIS-LOO, frozen):** exponential approach `θ1 + log[φ + (1−φ)·exp(−(k−1)/κ)]`. A third
check, the monotone spline in log k (I-spline, 3 knots), is reported if both parametric forms leave systematic
residuals (posterior predictive check on Δ(1→2), Δ(2→3)).

**Old-frame calibration (retired target, sizes only):** fitting the form to the 38 reference-grade old cities' raw
curves gives median φ 0.07 (p10 0.00, p90 0.29), γ 0.83 (0.32–1.71), fit RMS 0.07 log units; the median 1 → 3 MSE
reduction is 50 %, between-network SD of Δ(1→3) 0.16 and within-network 0.41. The old target was the held-out mean of
the same network, which *chases* the averaging, so φ was biased down and the 1→3 gain up. Expect larger φ and a
smaller 1→3 gain against the population-weighted, 2-km-blocked truth (power in §9 uses shrinkage 0.2–1.0).

**Hierarchical structure:**

```
θ̂_c(k)        ~ MVN( θ_c(k), V_c )                          (stage-1 likelihood)
θ1_c           = β0 + x_c'β + u_n + v_c
logit φ_c      = α0 + x_c'α + u'_n + v'_c
log γ_c        = g0 + u''_n                                 (no city term, no moderators: weakly identified)
(u, u', u'')_n ~ MVN(0, Σ_net);  (v, v')_c ~ MVN(0, Σ_city)
```

- Priors (frozen at registration): β0 ~ N(−0.5, 1); α0 ~ N(−1.5, 1.5); g0 ~ N(0, 0.5); slopes ~ N(0, 0.5) per SD
  of covariate; SDs half-N(0, 1); LKJ(2) on correlations. Prior predictive check on D before freezing.
- Software: **brms/Stan (R + cmdstan) must be installed** (not present: no R, no PyMC, no cmdstanpy in `.venv`);
  metafor for §4.2. HARD RULE "get the optimal tool" applies — no statsmodels approximation of the non-linear model.
- Fit on P8 ∪ P3 ∪ P1 jointly (each city contributes the k it has, using its `V_c`): P1 cities identify θ1 and its
  moderators; P3/P8 cities identify φ and γ. The selection by network size is handled by putting `log density` in x
  for both θ1 and φ (§3.2).

### 4.4 Moderators: between cities and within cities

**Between-city (x_c)** — supplied by the other experts; I fix only the statistical rules:
- Moderators of `θ1` and `logit φ`, not of γ. Centred and scaled on D; frozen.
- **Admissibility (gotcha #73, R10):** a moderator must be computable for a city with **no** local monitor and must not
  derive from the target network's own PM data. So: ERA5 climatology (BLH, wind, RH, precipitation), Köppen class,
  CAMS mean level, terrain relief (SRTM/Copernicus DEM), urban-centre area, population, built-up heterogeneity (GHSL),
  emission heterogeneity (EDGAR/CEDS grid), TROPOMI NO₂ and MAIAC AOD within-centre spread. **Not**: GHAP, van
  Donkelaar, CAMS-Europe regional analyses (they assimilate or train on the target sites); **not** F\*'s own skill on
  the scored days (mathematical coupling with the denominator of θ). F\* skill is admissible only if computed on a
  pre-period that is then excluded from scoring for every arm.
- **Nuisance covariates always in the model, never tested:** `m_T`, the truth-noise share `σ²_T / MSE_F` (§5), pool
  size, scored days, input uptime. These are design artefacts that correlate with network size and would otherwise
  masquerade as moderators.
- Network-level moderators (provider instrument class, continent) can only be identified across networks; city-level
  moderators that vary within networks (size, relief, density) are estimated **within network** (network fixed effects
  or the within/between decomposition `x_c − x̄_n`, `x̄_n`), and the within-slope is the one interpreted causally-ish.

**Day-level (within city)** — season and regime:
- Strata defined **within city** from free data only: (a) meteorological season (local monsoon phase in the tropics,
  DJF/MAM/JJA/SON elsewhere; definitions from the meteorology expert); (b) city-specific terciles of daily BLH, wind
  speed, precipitation and a stagnation index (ERA5, local day); (c) weekday vs weekend/public holiday (human activity);
  (d) fire-influenced days (FIRMS count within 300 km above the city's 90th percentile) and dust days (CAMS dust AOD).
- Estimand: `θ_{c,s}(k)` computed on the days of stratum s with the same truth and draws; the within-city contrast
  `δ_c = θ_{c,high}(k) − θ_{c,low}(k)` (paired) is meta-analysed like §4.2. **Never** compare stratum means across
  cities.
- Applied at k = 1 (does the first station's value depend on regime?) and to Δ(1→3) (does spatial heterogeneity, i.e.
  φ, depend on regime?). Expected sign to be stated by the meteorology/emissions experts before D is scored.
- A daily-loss GLMM (Gamma, log link, `e²` ~ arm × moderator + city/network random effects, AR(1) residual) is the
  exploratory alternative, reported only if it agrees in sign with the stratum contrasts.

---

## 5. Noise in the truth

### 5.1 Why it matters more for the curve than for H1

If the truth carries independent noise of variance `σ²_T`, both MSEs gain `σ²_T` and the observed ratio is
`(MSE_k + σ²_T)/(MSE_0 + σ²_T)`, biased toward 1. Example: MSE_1 = 0.5·MSE_0, `σ²_T = 0.2·MSE_0` → observed θ(1) = −0.54
vs true −0.69. At larger k, `MSE_k` shrinks toward `σ²_T`, so the curve **flattens artificially and φ is inflated**:
noise mimics a floor. The bias is therefore small and conservative for H1 but systematic for the shape.

### 5.2 Estimators (both computed, one designated)

1. **Delete-one-site jackknife of the truth** (works at `m_T = 3`): for each day, recompute the composite leaving out
   each truth site; `σ²_T` = mean over days of the jackknife variance of the composite. Treats truth sites as a sample
   from the city's population-weighted field; captures both instrument noise and spatial sampling error.
2. **Split-half** (cities with `m_T ≥ 4`): random cluster-level halves `T_a`, `T_b`; `σ²_T ≈ Var(T_a − T_b)/4`
   (Spearman–Brown for a full-size composite), averaged over 20 random splits. Used as a check on (1).
3. **Model-based (exploratory):** fit an exponential spatial covariance of site anomalies within city (pool + truth,
   anomalies only) and compute the block-kriging variance of the population-weighted mean given the truth sites.

**Correction:** `θ*_c(k) = log[ (MSE_k − σ²_T) / (MSE_0 − σ²_T) ]`, with the bootstrap of §4.1 applied to the
numerator, denominator and `σ²_T` jointly. If `MSE_k − σ²_T ≤ 0.05·MSE_0` in > 10 % of bootstrap replicates for a city
and k, that (c, k) is flagged and excluded from the corrected analysis (listed).

**Designation (frozen now):** H1–H3 use **uncorrected** θ (conservative, decision R8). H4, φ, γ, θ_∞ and k_50 use the
**corrected** θ\* as primary and uncorrected as sensitivity, because the uncorrected shape is biased in a known
direction that would bias H4 *toward* failure for reasons unrelated to stations.

### 5.3 Errors-in-variables elsewhere

- **Moderator attenuation by truth noise:** cities with few truth sites are noisier, so any covariate correlated with
  network size picks up attenuation. Hence `m_T` and `σ²_T/MSE_F` are nuisance covariates (§4.4), and the `m_T = 3`
  sensitivity removes the coupling.
- **Correlation metrics** (anomaly r): disattenuate by `√(reliability of T)` from the split-half (§6), reported beside
  the raw r.
- Covariates measured with error (0.25° ERA5 at a city scale): reported as such; no SIMEX unless D shows a reliability
  < 0.8 between two independent sources (e.g., ERA5 vs MERRA-2 BLH).

---

## 6. Metrics

| metric | definition | status |
|---|---|---|
| **MSE, linear µg m⁻³** | daily squared error vs truth | **primary** (exposure and limit values are linear in concentration) |
| MSE, log PM | `(log Ŷ − log T)²`, both floored at 1 µg m⁻³ | secondary: relative error, equalises clean and polluted days |
| **Error decomposition** | MSE = level² (window-mean error) + seasonal (variance of the 30-day centred running mean of e) + synoptic (remainder) | secondary, per arm and k; the curve of each component |
| anomaly r | correlation of 30-day-detrended Ŷ and T, raw and disattenuated | reported |
| **Exceedance skill** | Peirce skill score (hit rate − false-alarm rate) at WHO 24-h 15 and IT-4 25 µg m⁻³, and at the city's own truth 90th percentile from the burn-in period | secondary; only cities with ≥ 20 exceedance and ≥ 20 non-exceedance scored days at that threshold |
| absolute RMSE | µg m⁻³ | beside every θ |

Why the decomposition matters for the curve: `R_k` and `X_k` remove level error at k = 1, so the first station's value
is mostly **level**; stations 2..k mostly reduce **synoptic/representativeness** error. The level/anomaly split shows
which, and lets a reader see that a recalibration campaign (`R_k`) is the cheap way to buy the level part.

---

## 7. Hypotheses and multiplicity

### 7.1 Confirmatory family 1 (Holm over four tests, one-sided α = 0.05, confirmation networks Cn)

| id | statement | panel | estimate | test |
|---|---|---|---|---|
| **H1** | the first station beats the free estimate: θ̄(1) < 0 for the primary arm vs F\* | P1 | network meta-analysis (§4.2) | HKSJ t, upper 95 % < 0 |
| **H2** | the free estimate still adds once a station exists: θ̄(X₁ vs M₁) < 0 | P1 | same | as H1; moves to "reported" if D's power for it < 0.6 (declared before Cn) |
| **H3** | the 80 % prediction interval for a new network's θ(1), built on D (with the frozen moderators), covers θ_c(1) for ≥ 70 % of Cn cities | P1 | coverage | one-sided exact binomial vs 0.70 |
| **H4 (new)** | stations 2–3 add materially: θ̄\*(3) − θ̄\*(1) < log 0.9 (≥ 10 % further MSE reduction) | P3 | corrected, §5 | HKSJ t, upper 95 % < log 0.9 |

H4 is the curve's confirmatory content. It is informative because it **can fail**: if the floor φ is large (the
population-weighted truth is not reachable by averaging monitor sites), stations 2–3 add < 10 %. It uses a margin, not
zero, because averaging guarantees a step < 0 in expectation, so a test against zero would be trivial.

### 7.2 Gated family 2 — moderators (tested only if H1 is rejected; Holm within the family)

- ≤ 2 **between-city** moderators (of θ1 or φ) and ≤ 2 **day-level** moderators, chosen on D by a pre-written rule:
  largest |standardised effect| among those with a direction pre-stated by the domain experts, and a D posterior
  probability of the stated sign ≥ 0.9.
- Test: sign of the slope (between-city, network-level HKSJ or the hierarchical posterior with a frequentist check) and
  of the within-city contrast δ (day-level).
- Family-wise α = 0.05 (fixed-sequence gate after family 1, Holm inside).

### 7.3 Registered secondary (not in any family, labelled "registered secondary")

Full per-k curve on P3 and P8; φ, γ, θ_∞, k_50; operator rule vs random; `R_k` curve; borrowed-station distance arm
(decision G); exceedance and log-MSE curves; the 2027 replication of H1–H4.

### 7.4 Exploratory

Every other moderator, all interactions, the P8 asymptote, the GLMM. Screened with Benjamini–Hochberg q = 0.10 on D
and reported as discovery, with its D-only status on every table.

### 7.5 SESOI

10 % MSE (≈ 5 % RMSE) for every equivalence statement and H4's margin. For a moderator: a change of 0.1 in θ per SD
(≈ 10 % MSE) between-city, and 0.1 for a within-city stratum contrast.

---

## 8. Discovery, confirmation and the prospective arm

### 8.1 Network assignment (frozen by hash before any PM2.5 is scored)

- Unit = network (provider × ISO; Brazil = state agency × BR; EEA split by country).
- Forced to D: every network with a city in any earlier project scoring (WP1 ledger rebuilt by scanning every file
  under `data/processed/`, forensic §4.4), including all CNEMC.
- The remaining networks: **re-randomisation** (Morgan & Rubin 2012): draw 10,000 seeded assignments with ~40 % of
  networks to D; keep those within tolerance on (a) share of P1 cities, (b) share of P3 cities, (c) tropical-city share,
  (d) continent counts, (e) Köppen main-class counts, each within ±1 network or ±10 %; pick the acceptable assignment
  indexed by the frozen seed. This balances what a stratified draw cannot with ~25 networks and tiny strata.
- If the forced-D networks already exceed 40 % of P3 cities, D takes no further networks (Cn as large as possible).

### 8.2 What is frozen when (git tags; per-file sha256 in the manifest)

| tag | frozen | before |
|---|---|---|
| `p1v2-panel-freeze` | panel builder, merge/dup rules, city polygons, network table with ISO assertions, truth partitions (R = 5 seeds), permutation seeds, operator-rule orderings, D/Cn assignment | any PM2.5 summary of a Cn city |
| `p1v2-code-freeze` | F0/F1 code and seeds, arm code (M, X, R), information-clock guards, scorer, bootstrap, meta-analysis and curve-model code | the D run |
| `p1v2-registration` | choice of F\*, primary arm, curve family, priors, moderators for family 2, H2 keep/drop, P (draws), power re-run on D's realised θ, SESOI, all sensitivities | lodging (by the author) |
| `p1v2-confirm` | the hashed stdout of the single Cn run | publication |
| `p1v2-prospective` | F1 trained on data ≤ 2026-06-30; fusion weights; `R_k` parameters as of 2026-06-30 **then continued forward in time** (its own rule); the fitted curve posterior as a **prediction** of each city's 2027 θ_c(1), θ_c(3) | 2027-01-01 |

### 8.3 Prospective 2027 arm

- All networks (D and Cn), same partitions and orderings; sites that die are dropped by the frozen rule, new sites are
  ignored (listed).
- Tests: (i) H1–H4 replicated; (ii) **prediction-interval coverage of the frozen curve model for each city's 2027
  θ(1) and Δ(1→3)** — the "can it be predicted" claim, out of time. (iii) A CAMS cycle change in 2027 is recorded as a
  covariate (F1's inputs change under it; the free-estimate expert supplies the cycle dates).

---

## 9. Power (simulation; `power_curve.py` and the audit's `p1_design/power*.py`)

Inputs: the audit's per-city θ(1) vectors (38 reference-grade cities, 17 networks; between-network SD 0.55–0.64,
within 0.44–0.55) and the shape fits of §4.3. Two-stage network resampling (networks with replacement, 1–5 cities
each), one-sided 5 %, network bootstrap of the median of network medians. All old-target numbers are **pessimistic for
φ only through the shrinkage factor s**.

**H1 (from the audit, unchanged):** ≥ 0.75 at 20 networks when F\* is as strong as per-city scaled CAMS; ≥ 0.9 at 12
networks against a Bud0-strength comparator. Cn will have ~15 networks → 0.6–0.75 in the pessimistic case. The 2027
arm (all ~25 networks) is the better-powered H1.

**H4 (1 → 3 adds ≥ 10 % MSE):**

| shrink s of the old 1→3 effect | implied median 1→3 MSE reduction | M = 8 | M = 12 | M = 20 | M = 30 |
|---|---|---|---|---|---|
| 1.0 | 50 % | 0.92 | 0.98 | 1.00 | 1.00 |
| 0.5 | 30 % | 0.82 | 0.90 | 0.98 | 1.00 |
| 0.3 | 19 % | 0.66 | 0.81 | 0.89 | 0.99 |
| 0.2 | 13 % | 0.38 | 0.53 | 0.71 | 0.81 |

With P3 ≈ 16–18 networks and ~10 in Cn, H4 is powered (≥ 0.8) if the true 1→3 gain is ≥ ~20 %; it is a coin flip if the
true gain is ~13 %. **D will reveal s; re-run before lodging and do not move the margin afterwards.**

**Between-network moderator of θ1** (τ_net 0.6, within 0.5, 3 cities per network):

| share of τ² explained | M = 12 | M = 20 | M = 30 |
|---|---|---|---|
| 0.25 | 0.45 | 0.64 | 0.82 |
| 0.50 | 0.78 | 0.94 | 0.99 |

**City-level moderator varying within networks** (network FE, cluster-robust, slope per SD): β = 0.15 → 0.32/0.43/0.59;
β = 0.25 → 0.61/0.84/0.94 at 12/20/30 networks.

**Day-level moderator** (within-city stratum contrast δ, per-city SE 0.13 assumed from ~330 days per tercile with
effective n ≈ 110, between-city SD 0.15, between-network SD 0.10): δ = 0.05 → 0.28/0.41/0.54; **δ = 0.10 →
0.68/0.89/0.96**; δ = 0.20 → 1.00 at 12/20/30 networks. Sensitivity to the per-city SE (δ = 0.1, M = 20): 0.92 at SE
0.08, 0.72 at SE 0.25. *The per-city SE is an assumption; D gives it directly.*

**Reading:**
- Confirmable in Cn (~10–15 networks): H1 (pessimistic 0.6–0.75), H4 if the 1→3 gain ≥ 20 %, day-level moderators
  with δ ≥ 0.1, a between-network moderator only if it explains ≥ half of τ².
- Not confirmable anywhere: the asymptote (P8 ≈ 8 networks), any tropical moderator (≤ 4 cities above k = 3; ≤ 20 at
  k = 1 in maybe 5–7 networks). The tropics are **described, never tested** (decision amendment 1 agrees).
- The prospective 2027 arm on all networks is the best-powered confirmation for every family; consider making it
  **co-primary** for H1 and H4 (my recommendation; the author decides).

---

## 10. Process guards

1. **`InfoSet` object per arm** (extending `budgets.require/require_covers`, R9): declares station ids, station-time
   window (≤ t or < t), free streams, and parameter provenance (LONO network list or city days < t). The scorer
   asserts, for every (c, k, r, s, arm):
   - the set of local station ids read **or** used in any fit equals exactly the k-subset (no `pool[-2:]`, no
     `pool[2:6]`);
   - truth ids ∩ input ids = ∅ and min distance truth↔pool ≥ 2 km;
   - LONO: no row of network n(c) in F1's or the fusion weights' training data;
   - every city-specific fit's max training date < t;
   - the scored day set is identical across arms and k (hash of `S_c`).
2. **Planted-leak unit tests** that must fail: a truth site injected into the pool; a fitting station outside the k;
   a recalibration fitted on day t; a same-network row in F1 training; UTC days for a UTC+8 city; a truth that changes
   with k. Plus parity tests: θ of `M_k` with k = |Π_c| computed two ways.
3. **Synthetic dry run** (forensic §4.5): a generator with known θ1, φ, γ and truth noise; the whole pipeline must
   recover them (coverage of 90 % intervals 0.85–0.95 over 200 replicates) before the code freeze. No dry runs on
   relabelled real cities.
4. **Independent code review** against the registration text, arm by arm and hypothesis by hypothesis, before the code
   freeze tag; findings and fixes logged.
5. **Blinding:** the scorer refuses Cn and 2027 PM2.5 until `REGISTERED.json` holds the OSF id and the code-freeze
   sha; the assistant that writes estimator code runs no summary statistic on Cn cities; Cn is scored once with stdout
   hashed into the manifest.
6. **Spec = registration = code:** one YAML spec (k grid, panels, arms, seeds, thresholds) read by the code and quoted
   verbatim in the registration; a test asserts the code's constants equal the YAML.

---

## 11. Threats and confounds (statistical) and their blocks

| threat | consequence | block |
|---|---|---|
| truth changes with k or draw | steps not paired, R2 again | fixed cluster-level partition (§1.3) |
| truth noise | ratios → 1, φ inflated | §5 correction; nuisance covariates |
| network-size selection across k | curve beyond k = 1 describes dense networks only | nested panels, density in the model, P1-vs-P3 check, stated denominator |
| truth size coupled to network size | spurious moderators | `m_T` nuisance; `m_T = 3` sensitivity |
| forking path in arm choice | optimistic curve | one arm for all k, chosen on D |
| winner's curse in moderator selection | inflated Cn effect sizes | select on D, test on Cn; shrinkage s in power |
| moderator mathematically coupled to θ | regression to the mean | F\* skill only from an excluded pre-period |
| monitor-trained moderators | leakage of target data | admissibility rule (§4.4) |
| one dominant network (EEA, AQS, Japan) | effectively N = 3 | ≤ 6 cities per network; network = inference unit |
| differences of medians | sign flips | within-city contrasts only (gotcha #91) |
| single seed/split | one draw quoted as a result | 5 partitions × 100 orderings, 5 F1 seeds, averaged before inference (gotcha #97) |
| CAMS cycle breaks | F\* changes mid-window | window starts after Cy48R1; cycle covariate in F1 |

---

## 12. What I need from the other experts, and where I disagree

**From the free-estimate / ML expert:** F1's training label (other networks' population-weighted city truth, same
construction) and its per-k fusion-weight training; the CAMS cycle dates; whether F1+ is reported per k.

**From meteorology/climatology:** the day-level strata definitions (season per climate, stagnation index), each with a
stated expected sign on θ(1) and on Δ(1→3), **before D is scored**; one or two between-city climate moderators.

**From emissions/human activity:** a monitor-free within-city heterogeneity proxy (EDGAR/GHSL/TROPOMI) with an expected
sign on φ (more heterogeneity → larger floor? or smaller?), holiday calendars per country.

**From geography/data:** final eligibility counts per (city, k) after the downloads, so §3 is replaced by real numbers;
station-type metadata coverage for the operator rule; Voronoi populations.

**Disagreements with settled points (each needs the author's decision):**
1. **Truth relative to the input station** (decision) → **truth fixed per city, blocked relative to the whole pool**
   (§1.3). Needed for any curve; it costs ~10 % of sites.
2. **Median over draws** (decision) → **mean MSE over draws, then log**; median as sensitivity (§1.5).
3. **"k = 1 primary; 2, 3, 5 reported only"** (decision) → the author's new direction makes the curve the object; I
   add **H4** on the 1→3 step with a 10 % margin to the confirmatory family and keep larger k as registered secondary.
4. **Uncorrected primary for all** (R8) → uncorrected for H1–H3, **corrected primary for H4 and shape** (§5.2).
5. **Prospective arm as replication only** → recommend **co-primary** for H1 and H4, because Cn will hold ~10–15
   networks and the 2027 arm all ~25.
6. **Minimum city size ≥ 5 merged sites** (decision): fine for P1; P3 needs ≥ 7 effective sites and P8 ≥ 12 — stated
   as panel definitions, not as new exclusions.
