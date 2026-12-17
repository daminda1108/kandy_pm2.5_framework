# Paper 1 v2 — simulation review of the estimators and tests (hostile mathematical statistician, 2026-12-18)

**Object.** The frozen plan `12_INTEGRATED_PLAN_v2.md`, stress-tested by simulation before any real PM2.5 is scored.
**Status.** AI review for the author. Synthetic data only; no panel PM2.5 was read. Nothing is lodged or committed.
**Code.** `kandy_pm25/scripts/p1v2_sim/` (seeded; `.venv` Python; 4 processes). Outputs
`kandy_pm25/data/processed/p1v2_sim/` (banks, replicate files, `tab_*.csv`, `diag_*.json`, logs).

| file | role |
|---|---|
| `core_world.py` | synthetic-world generator (§2) |
| `core_city.py` | stage 1: partitions, composite, arms, θ, V_c, σ²_T, θ\*, strata, operator station, oracle |
| `core_meta.py` | stage 2: three-level REML, REML-t, CR2 + Satterthwaite, cluster wild bootstrap, Holm, H3, curve fit |
| `test_core_meta.py` | closed-form checks (CR2 → s²/n and df n−1; REML vs grid; null size) — pass |
| `build_bank.py` | banks of synthetic networks per scenario (each city scored in-window AND on a 3,000-day oracle) |
| `analyse_bank.py` | Branch-A replicates: D/Cn draw, λ and arm on D, H1–H5 on Cn, H3 PI from D |
| `diag_bank.py` | bias, V_c calibration, artefacts, curve parameters |
| `stage2_mc.py` | H3 size and the Branch-B selection check |
| `fix_bootstrap.py`, `make_bank27.py`, `summarize_reps.py` | fix checks, 2027 view, tables |

---

## 0. Verdict in twelve lines

1. **The confirmatory engine holds its size for H1, H4, H-M1 and H5** at 8–28 networks (rejection 0.00–0.05 at
   nominal 0.05), and the gate-then-Holm family keeps FWER ≤ 0.05 (0.01–0.05). "Both must reject" costs almost
   nothing: REML-t and CR2 agree in > 95 % of replicates, the CR2 df never fell below 4, so the wild bootstrap never fired.
2. **H2 is anti-conservative: 0.06–0.08 at nominal 0.05 (0.11 in the H1-null world).** Cause: each city's V_c is a
   function of its own θ̂ (Spearman ρ(error, V) ≈ +0.2 for the fusion contrast), so inverse-variance weights pick up
   the estimation error. The same mechanism makes H1 and H4 **conservative** (bias +0.01 to +0.02). Fix F3 below.
3. **The 14-day block bootstrap under-states the sampling variance of θ_c** by 15–45 % (90 % coverage 0.81–0.85) in
   the planning world, and by an order of magnitude under heavy tails. V_c = V_boot + S_part/R covers only because the
   partition term double-counts day noise. Fix F2.
4. **Heavy tails break the linear-MSE estimand, not just its variance.** With Student-t(3) log-innovations and
   under-predicted episodes, θ_c from one 34-month window differs from a 3,000-day value by 10–60× the bootstrap
   variance; a handful of episode days decide θ_c. Fix F4 (registered tail diagnostic + trimmed co-primary check).
5. **H4 power is far below the plan's table.** At a true 1→3 gain of 19 % (log 0.81): 0.25 at 8 P3 networks, 0.45 at 12,
   0.63 at 16, 0.80 at 20 (plan: 0.53/0.62/–/0.85 at 8/12/–/20). At 13 %: ≤ 0.13 everywhere. In the planning world the
   true gain is ~46 % and H4 always passes.
6. **H2's effect is tiny where it is true:** fusion beats reading by ~4 % MSE (below the 5 % SESOI); power 0.29–0.72.
   Testing it against 0 confirms a sign, not a useful size. Fix F5.
7. **H-M1 power depends on an unknown heterogeneity**; with none it is far higher than the plan says (0.80 at 12 networks
   for δ = 0.10), with the plan's assumed τ it is the plan's 0.2–0.4. In Branch B the one-year per-city variance
   doubles (median V 0.053 vs 0.025).
8. **No construction artefact creates slope.** Mean-then-log is unbiased for its estimand (bias ≤ 0.008); nested
   balanced panels, constrained partitions and the P1-vs-P3 split move θ(1) by ≤ 0.03. Truth noise **flattens** the
   raw curve (raw −1.36 vs −1.95 against the true field at k = 8), so raw H4 is conservative.
9. **The noise correction over-steepens.** θ\* overshoots the true-field curve by 0.11 at k = 3 and 0.24 at k = 8; with
   σ²_T over-estimated 1.5× by 0.40 and 0.63. Keeping θ\* descriptive (R6) is right; it must not be read as the
   "real" curve.
10. **The composite estimand cannot see a bias that all monitors share** (W0b world, §4.4): with a +28 % shared siting
    bias the composite curve falls 2.7 log units from k = 1 to 8 while the curve against the population field falls 0.3.
11. **Branch B is not outcome-blind for family 2.** Selecting a moderator on D in-window and testing it in 2027 on all
    networks (D included) inflates the type-I error 0.10 vs 0.05 (§6.1); testing only on never-seen networks gives 0.01–0.02. Fix F6: test family 2 only on never-seen networks.
12. **H3's network-bootstrap test is over size (0.034–0.065 at nominal 0.0167)** and passes only 28–55 % of the time
    when the PI is exactly calibrated. Fix F7 (null at the band edge 0.70, cluster-t) restores size, power 0.15–0.31.

The amendment text is §9. Sections 2–8 give the evidence.

---

## 1. What was replicated, and the approximations

| plan element | simulated as | approximation |
|---|---|---|
| truth (§3.2–3.3) | m_T = 3, one site per population tercile of all sites' Voronoi cells, 2 km between truth sites, pool = non-industrial sites > 2 km from all truth; membership 8 → 5 → 3 → 1 with ≤ 200 attempts for 5 partitions; Voronoi weights on a population grid clipped to the UC disc, iterative 50 % cap; composite Σw·m_s(month) + Σ_present w·a / Σ_present w, ≥ 10 valid days per month else window mean, valid if ≥ 80 % weight present | partitions may repeat; traffic sites excluded from truth, kept in pools; no industrial sites generated |
| k grid, draws (§7) | k ∈ {1, 2, 3, 5, 8}; nested orderings; all combinations when C(\|Π\|, k) ≤ cap | **cap 40 orderings** (plan 100 → 400) to fit 4 cores; k = 1 is always all sites |
| arms (§5.2) | M_k (valid stations; R_k on gap days), R_k exactly as written (90-day trailing median of log ratio, n/(n+14) shrinkage, F floored at 1), X_k for λ ∈ {0, 0.1, …, 1}; λ chosen on D by network-weighted MSE ratio; primary arm X if the D upper 90 % cluster-t bound of θ(X₁ vs M₁) < 0 | one λ for k = 1 and k = 3 (plan: one per k) |
| F\* (§5.1) | a synthetic F with controlled level bias (network + city), seasonal bias, AR(1) error, and an episode-miss fraction | LightGBM training, LONO and the 300 km zone are **not** simulated (plan's own synthetic gate also fixes F) |
| θ_c, V_c (§7) | log(mean MSE_k / mean MSE_F), mean over draws then over partitions; V_c = 14-day moving-block bootstrap (B = 300, same days for all arms and k) + S_part/R | B = 300 (plan 500) |
| σ²_T, θ\* (§3.5, §7) | delete-one jackknife of the composite; θ\* with the ≤ 0.5 share rule | — |
| H-M1 strata (§8.2) | VIa = ventilation − city×month-of-year median; within-city terciles on scored days | ventilation is a generator variable, not ERA5 |
| H5 (§9.2) | operator first station = non-traffic pool site nearest the population centroid, vs random, at k = 1 | single centroid (no polycentric peak rule) |
| engine (§10.1) | numpy REML (city within network), t on (networks − 1) df; CR2 per clubSandwich `CR2(inverse_var = TRUE)` with Satterthwaite df; cluster wild bootstrap (Rademacher, R = 999, variance components held fixed) if df < 4; p = max | `dfs = "contain"` taken as networks − p **[verify against metafor]**; the CWB never fired so its simplification is untested; V diagonal (one row per city) |
| curve (§10.2) | pooled WLS fit of θ1 + log[φ + (1−φ)k^−γ] to per-k REML means on balanced P8 | not the hierarchical Stan model |
| H3 (§9.1) | 80 % t-PI from D (μ̂ ± t₀.₉,M_D−1·√(SE² + τ²_n + τ²_c + V_c)), network-weighted coverage on Cn, one-sided network-bootstrap p of H0: coverage ≤ 0.65, plus band [0.70, 0.92] | percentile bootstrap (the plan does not name the variant; the shifted one is also reported) |

**Truth for size and bias.** Every bank city is scored twice with the same partitions and orderings: on its 1,015-day
window (plus 30-day burn-in) and on an independent 3,000-day series (the **oracle**). Size is measured at the
least-favourable point by shifting all y_i so that the bank's network-weighted oracle mean sits exactly on the null;
REML, CR2 and the CWB are location-equivariant, so this is the test's behaviour in a world with exactly these variance
structures. Power uses the world's own effect or places the oracle mean on a planning alternative. Monte Carlo SE of a
rejection rate near 0.05 with 250–400 replicates is 0.011–0.014.

---

## 2. The synthetic world and its calibration to the planning values

Daily, per city: log C(t) = μ_c + seasonal + AR(1) synoptic (φ 0.75) + episodes − 0.15·ventilation;
site s: y_s = exp(log C − g·r_s² + b_s + GP_s(t) + nugget_s(t))·(1 + 3 % noise) + instrument noise (0.7 µg m⁻³ × network
factor); outages (5 %/day × network factor + 3 outages/yr of mean 15 days); traffic sites (15 %, +0.25 log, ×1.5
nugget). The **true population-weighted field** is the population-weighted mean of the same field on ~80 grid cells
(no micro offsets). F tracks log of that field with level bias β_n + β_c, a seasonal bias and AR(1) error.

| quantity | planning value (source) | base world |
|---|---|---|
| one site vs mean of the others / var | 0.23 median (05 §1.3) | 0.26 |
| r of F with the field (log) | F1 0.75–0.85 (05 §5.4) | 0.82 |
| θ(1), first station vs F\* | ≈ −0.5 to −0.8 (03 §4.3 prior, hostile H3 sim) | median −0.64 (p10 −1.74, p90 +0.22); oracle mean −0.74 |
| between / within-network SD of θ(1) | 0.55–0.64 / 0.44–0.55 (03 §9) | τ_net 0.57, τ_city 0.50 |
| σ²_T / var(truth) | 0.02 median, tail to 0.3 (05) | 0.05 median; σ²_T/MSE_F 0.08 (p90 0.22) |
| unshared fraction, level offsets | 0.07–0.15; median \|Δ log mean\| 0.12 (04) | nugget SD 0.09 × lognormal, GP SD 0.10 (L 25–60 km), b_s SD 0.126 |
| operator vs random first station | −0.23 (04, 59 cities) | −0.35 |
| 1→3 step, station mean vs 3-site truth | −0.55 (04, old frame) | −0.77 (M), −0.62 (X) |
| valid truth days | — | ~66 % of window days (80 % weight rule with 3 sites) |

Banks (cities per network 1–6, so P3 holds most networks; H4 results are indexed by **P3 networks**):

| bank | change | networks / cities | P1 / P3 / P5 / P8 cities |
|---|---|---|---|
| base | planning values | 294 / 1,001 | 1,001 / 866 / 764 / 594 |
| null1 | F errors × 0.66 → θ(1) ≈ 0 (H1 null) | 147 / 465 | 465 / 409 / 346 / 255 |
| heavy | t(3) innovations, 2× episodes (1.5× size), F misses 50 % of each episode, site heterogeneity +50 % on episode days | 195 / 633 | 633 / 547 / 484 / 379 |
| branchB | base + a 2027 year (365 scored days, 120-day R_k warm-up, F level year shift SD 0.10 net + 0.05 city) | 194 / 614 | — |
| w0 | no idiosyncratic site variation, 3× radial gradient | 79 / 276 | — |
| w0b | no idiosyncratic variation, **every monitor +0.25 log** vs the population field | 40 / 136 |

---

## 3. Stage 1: bias of θ_c, and calibration of V_c

### 3.1 Bias (θ̂ − oracle, mean over cities) and V_c calibration, base world

`var_ratio` = var(θ̂ − oracle) / [mean V_boot × (1 + 1015/3000)]; 1 = calibrated. `cover90` = share with
|θ̂ − oracle| ≤ 1.645·√(V_boot × 1.34). `vp/vb` = median S_part/R over V_boot.

| quantity | n | bias | SE | median √V_boot | var_ratio | cover90 | vp/vb |
|---|---|---|---|---|---|---|---|
| θ_M(1) | 1001 | +0.006 | 0.005 | 0.090 | 1.42 | 0.83 | 0.54 |
| θ_M(3) | 866 | +0.007 | 0.006 | 0.106 | 1.27 | 0.84 | 1.11 |
| θ_M(8) | 594 | +0.006 | 0.006 | 0.109 | 1.14 | 0.85 | 2.91 |
| θ_R(1) | 1001 | +0.004 | 0.004 | 0.068 | 1.38 | 0.80 | 0.47 |
| θ_X(1), λ 0.5 | 1001 | +0.005 | 0.004 | 0.074 | 1.43 | 0.81 | 0.65 |
| X₁ vs M₁ (H2) | 1001 | −0.000 | 0.002 | 0.045 | 1.18 | 0.87 | 0.18 |
| Δ(1→3), M (H4) | 866 | +0.004 | 0.003 | 0.041 | 1.46 | 0.81 | 2.50 |
| Δ(1→3), X | 866 | +0.003 | 0.002 | 0.023 | 2.01 | 0.73 | 2.95 |
| H-M1 contrast, M | 1001 | −0.002 | 0.008 | 0.161 | 1.29 | 0.84 | 0.07 |
| H5 contrast, M | 1001 | −0.006 | 0.006 | 0.082 | 2.04 | 0.76 | 1.69 |

H1-null world (null1): θ_M(1) bias −0.001, var_ratio 1.20; θ_M(8) var_ratio 1.43. W0 world: θ_M(1) var_ratio 2.07,
H5 contrast 2.46.

**Reading.**
- **No bias.** Mean-then-log over 1,015 days is unbiased for its own estimand to < 0.01, far below the between-city SD.
- **V_boot is too small by 15–100 %.** The truth's monthly means, the F seasonal bias and multi-week outages give
  dependence beyond 14 days. The partition term S_part/R is of the same size or larger (vp/vb 0.5–3), and it **also
  contains day noise** (each partition's θ has its own day error), so V_c = V_boot + S_part/R double-counts — which is
  why the total happens to cover. That is luck, not design: for H2 (vp/vb 0.18) and H-M1 (0.07) the partition term is
  small and the under-coverage shows.

### 3.2 Block length (fix F2, re-simulated)

Same 30 base networks (107 cities), same seeds, re-scored with three block lengths; `var_ratio` = var(θ̂ − oracle) /
[V × 1.34]; `14+part` = the plan's V_c (14-day V_boot + S_part/R).

| quantity | block 14 | block 30 | block 60 | plan V_c (14 + part) |
|---|---|---|---|---|
| θ_M(1) | 1.19 / 0.85 | **1.01 / 0.86** | 0.87 / 0.90 | 0.55 / 0.91 |
| θ_M(3) | 1.10 / 0.89 | **0.97 / 0.89** | 0.86 / 0.90 | 0.42 / 0.95 |
| θ_X(1), λ 0.8 | 1.18 / 0.84 | **0.99 / 0.88** | 0.84 / 0.88 | 0.53 / 0.91 |
| X₁ vs M₁ (H2) | 1.04 / 0.82 | **0.95 / 0.87** | 0.89 / 0.86 | 0.82 / 0.92 |
| Δ(1→3), M (H4) | 1.15 / 0.85 | **1.08 / 0.84** | 1.03 / 0.84 | 0.42 / 0.99 |
| Δ(1→3), X | 1.39 / 0.79 | 1.28 / 0.83 | 1.20 / 0.84 | 0.39 / 0.99 |
| H-M1 contrast | 1.05 / 0.90 | 1.03 / 0.91 | 1.09 / 0.88 | 0.97 / 0.94 |
| H5 contrast | 2.68 / 0.72 | 2.28 / 0.77 | 2.23 / 0.77 | 0.81 / 0.91 |

(cells: var_ratio / cover90; 1.00 / 0.90 is calibrated.)

- **A 30-day block calibrates the day bootstrap** for every quantity except Δ(1→3) of arm X (still 1.28) and the H5
  contrast. 60 days over-shoots for the levels.
- **The plan's V_c is conservative by about 2× for θ(k ≥ 3) and Δ(1→3)** (var_ratio 0.4): S_part/R is mostly day noise
  counted a second time. That makes H3's PI wider than it should be and the REML-t conservative where V is a
  large part of the total variance (Δ(1→3), whose between-network SD is small).
- The H5 contrast's residual excess is the operator rule itself (one site, many orderings for the random arm; the
  oracle ordering set differs). It is not a bootstrap problem; H5 is exploratory.

### 3.3 Heavy tails (bank heavy)

| quantity | bias vs 3,000-day value | its SE | var_ratio | cover90 |
|---|---|---|---|---|
| θ_M(1) | −0.15 | 0.11 | 24.9 | 0.55 |
| θ_M(3) | −0.05 | 0.15 | 9.8 | 0.50 |
| θ_M(8) | +0.16 | 0.54 | 61.6 | 0.50 |
| X₁ vs M₁ | −0.07 | 0.03 | 7.8 | 0.51 |
| Δ(1→3), M | +0.08 | 0.09 | 5.5 | 0.52 |
| H-M1 contrast | +0.03 | 0.10 | 14.9 | 0.58 |
| H5 contrast | +0.49 | 0.31 | 75.3 | 0.50 |

With log-t(3) innovations the linear-scale PM has no finite variance, so this is an extreme stress, but real daily
PM2.5 has episode days at 5–10× the median (fire smoke, dust, festivals). The lesson holds at any realistic tail:
**θ_c on the linear MSE scale is decided by the few largest error days, and a block bootstrap that resamples 14-day
blocks of a 34-month window cannot see how rare those days are.** Even the 3,000-day "oracle" is unstable (bias SEs
0.1–0.5), so a size check in this world must centre on the bank mean of the estimates (§5.4).
Mean-then-log and median-over-draws differ by 0.9 log units at k = 1 here (0.30 in base): the plan's median-of-draws
sensitivity answers a different question and must never be differenced against the primary.

---

## 4. Construction artefacts (check d)

### 4.1 Does a slope appear that is not there? Oracle curves on P8 cities, Δθ(k) − Δθ(1)

| k | raw composite (plan's estimand) | against the TRUE population field | θ\* (jackknife σ²_T) | θ\* with σ²_T × 1.5 |
|---|---|---|---|---|
| base 2 | −0.51 | −0.62 | −0.67 | −0.79 |
| base 3 | −0.81 | −1.03 | −1.15 | −1.44 |
| base 5 | −1.14 | −1.53 | −1.76 | −2.10 |
| base 8 | −1.36 | −1.95 | −2.20 | −2.58 |
| heavy 3 | −1.06 | −1.29 | −1.44 | −1.72 |
| heavy 8 | −1.97 | −2.59 | −2.89 | −3.30 |
| w0 3 | −1.33 | −1.68 | −1.86 | −2.14 |
| w0 8 | −1.85 | −2.70 | −2.91 | −2.91 |

- **Raw is flatter than the truth:** the 3-site truth's own error is a floor that does not average away. Raw H4 is
  therefore conservative (it under-states the 1→3 gain by ~0.2 log units here), never anti-conservative.
- **θ\* is steeper than the truth** by 0.1–0.25 (and 0.3–0.6 if σ²_T is over-estimated 1.5×). Two causes: the
  jackknife of a 3-site weighted composite over-states its variance relative to the population field, and input–truth
  error covariance is subtracted as if it were noise. **The noise correction manufactures slope.** R6 (descriptive
  only) is confirmed; the paper must say that θ\* is an upper bound on steepness, raw a lower bound.

### 4.2 Nested panels, constrained partitions, selection check (oracle, base)

| check | value |
|---|---|
| balanced P3 θ(1, 2, 3) vs unbalanced (each k on its own cities) | −0.745/−1.252/−1.556 vs −0.737/−1.252/−1.556 |
| θ(1) of P3 cities − of non-P3 cities | −0.745 − (−0.711) = −0.03 |
| partitions constrained to \|Π\| ≥ k_city + 1 vs only ≥ 2, same city (k_city 3 / 5 / 8) | +0.005 / +0.015 / +0.009 |

No shape is induced by the panel construction **in this generator**, which has no link between network density and
θ. The design's protection is structural (balanced panels for H4, the P1-vs-P3 CI): it holds. The membership rule's
partition constraint is immaterial.

### 4.3 Mean over draws, then log

Unbiased (§3.1). It is a different estimand from the median of per-draw ratios (difference −0.30 at k = 1 in base,
−0.17 at k = 8; −0.9 under heavy tails): the expected risk of random siting is dominated by the worst sites.

### 4.4 A bias all monitors share (W0b)

World W0b: no idiosyncratic site variation, and **every monitor reads 0.25 log units (+28 %) above the
population-weighted field** (siting bias towards the polluted core, shared by all monitors). 40 networks, 136 cities;
P8 oracle curves, Δθ(k) − Δθ(1):

| k | raw composite | against the TRUE population field | θ\* | θ\* with σ²_T × 1.5 |
|---|---|---|---|---|
| 2 | −1.33 | −0.24 | −1.52 | −1.65 |
| 3 | −2.07 | −0.30 | −2.57 | −3.08 |
| 5 | −2.55 | −0.32 | −3.60 | −5.64 |
| 8 | −2.73 | −0.33 | −4.28 | −5.42 |

Against the field people breathe, stations beyond the first add almost nothing (the shared +0.25 never averages away);
against the monitor-built composite the curve is **eight times steeper**, and θ\* steeper still. The plan's estimand is
"agreement with a 3-site composite of the same network", and it is blind to any bias the network shares. In this
synthetic world F tracks the field, so θ(1) is also very negative (−2.0, F looks worse than it is); a real F\* trained
on monitors would inherit the bias and hide the H1 part, but **the slope artefact does not depend on F**: it is the
difference between k = 1 and k = 8 under the same F. Every steepness statement must therefore read "agreement with
the network's own composite", and the abstract must say so (F8).

### 4.5 Curve parameters (pooled WLS on balanced P8, base; truth = fit to oracle per-k means)

Truth: θ1 −0.744, φ 0.127, γ 0.926, θ_∞ −2.81.

| P8 networks | θ1 median [p10, p90] | φ | γ | θ_∞ |
|---|---|---|---|---|
| 5 | −0.74 [−1.16, −0.33] | 0.119 [0.069, 0.155] | 0.93 [0.75, 1.08] | −2.94 [−3.42, −2.52] |
| 8 | −0.75 [−1.08, −0.48] | 0.117 [0.074, 0.155] | 0.90 [0.76, 1.05] | −2.91 [−3.33, −2.53] |
| 12 | −0.73 [−0.98, −0.52] | 0.120 [0.087, 0.145] | 0.91 [0.82, 1.03] | −2.88 [−3.18, −2.62] |

φ and γ are recovered without boundary problems (γ never at a bound; φ < 0.01 in ≤ 0.5 %). θ_∞ = θ1 + log φ carries a
small downward bias (−0.07 to −0.13, Jensen on log φ) and is the least precise headline; heavy tails widen θ_∞'s
interval to [−3.7, −2.6] at 8 networks. The hierarchical Stan fit was not replicated.

---

## 5. Stage 2: size, FWER and power (Branch A, base world)

Replicate: M_C confirmation networks and M_D = max(8, ⅔ M_C) disjoint discovery networks drawn from the bank. 300
replicates per cell (400 for the F3 rerun). One-sided tests at 0.05 except H-M1 and H5 (two-sided).

### 5.1 Size at the null (oracle shift), plan engine p = max(REML-t, CR2)

| M_C | H1 | H2 | H4 (at log 0.9) | H-M1 | H5 | median CR2 df (H1) | CWB used |
|---|---|---|---|---|---|---|---|
| 8 | 0.017 | **0.080** | 0.030 | 0.013 | 0.030 | 6.8 | 0 % |
| 12 | 0.020 | **0.067** | 0.020 | 0.007 | 0.050 | 10.8 | 0 % |
| 16 | 0.033 | **0.080** | 0.017 | 0.017 | 0.030 | 14.7 | 0 % |
| 20 | 0.017 | **0.080** | 0.020 | 0.027 | 0.050 | 18.6 | 0 % |
| 28 | 0.027 | **0.070** | 0.023 | 0.010 | 0.050 | 26.3 | 0 % |

H1-null world (null1, H1 null physically, not by shift): H1 0.012 / 0.020 / 0.028 at 8 / 12 / 20; **H2 0.100 / 0.052 /
0.112**; H4 0.016 / 0.008 / 0.000; H-M1 0.024 / 0.044 / 0.036; H5 0.036 / 0.028 / 0.008.

REML-t alone and CR2 alone give the same rates within 0.01 for H1, H2 and H4. For H-M1, CR2 alone reaches 0.06–0.08
in null1 and the max rule pulls it back to ≤ 0.044. The model-based REML-t is not anti-conservative here because τ² is
well away from zero; the "both must reject" rule mainly guards H-M1.

**Why H2 over-rejects and H1/H4 under-reject.** With log-ratio outcomes the bootstrap V_c is itself a function of the
city's θ̂: Spearman ρ(θ̂ − oracle, V_c) = +0.21 for X₁ vs M₁ and −0.16 for θ_M(1). Inverse-variance weights then
favour cities whose error has one sign: the 1/V-weighted mean error is −0.003 for H2 (towards rejection) and +0.02
for θ(1) (away from it). The mean null estimate is −0.002 to −0.005 for H2 (SD 0.014–0.028) — enough to inflate a
one-sided 5 % test to 7–8 %, and to 10–11 % where the H2 effect is spread tighter (null1).

### 5.2 Fix F3 re-simulated: replace each city's V_c by the test's mean V_c (weights then depend only on network size)

| M_C | H1 | H2 | H4 | H-M1 | H5 |
|---|---|---|---|---|---|
| 8 | 0.015 | 0.068 | 0.030 | 0.000 | 0.025 |
| 12 | 0.020 | 0.060 | 0.020 | 0.005 | 0.038 |
| 16 | 0.030 | 0.063 | 0.018 | 0.020 | 0.030 |
| 20 | 0.013 | 0.058 | 0.015 | 0.015 | 0.053 |
| 28 | 0.023 | 0.033 | 0.028 | 0.025 | 0.045 |

F3 removes about two-thirds of the excess (mean 0.076 → 0.056); the rest is within MC error at ≥ 12 networks
(SE 0.011). It does not hurt H1/H4/H-M1/H5. A complete fix for H2 is F5 (§9), which changes the hypothesis so that
a few thousandths of bias cannot decide it.

### 5.3 FWER of the gated family (H1 at its world value; H2, H4 [+ H-M1] exactly null; H3 given p = 1)

| M_C | gate passes | FWER {H2, H4} | FWER {H2, H4, H-M1} |
|---|---|---|---|
| 8 | 0.95 | 0.033 | 0.027 |
| 12 | 1.00 | 0.023 | 0.010 |
| 16 | 1.00 | 0.050 | 0.040 |
| 20 | 1.00 | 0.033 | 0.023 |
| 28 | 1.00 | 0.037 | 0.040 |

Holm keeps the FWER at or below 0.05 despite H2's inflation, because H4 and H-M1 are conservative. With F3 the margin
widens. In the H1-null world the gate passes in 21–58 % of replicates (H1's size there is 0.01–0.03), and FWER is
0.000–0.020.

### 5.4 Heavy tails (size centred on the bank mean of the estimates)

The 3,000-day oracle is itself unstable here (§3.3), so the null is placed on the network-weighted bank mean of the
**estimates** (the population value of what the engine estimates; `P1V2_SELF=1`). 200 replicates per cell.

| test | plan engine (city V_c) 8 / 12 / 20 | F3 (pooled V) 8 / 12 / 20 |
|---|---|---|
| H1 | 0.065 / 0.070 / **0.140** | 0.030 / 0.040 / 0.050 |
| H2 | **0.140 / 0.160 / 0.180** | **0.110 / 0.125 / 0.110** |
| H4 | 0.000 / 0.005 / 0.010 | 0.000 / 0.000 / 0.010 |
| H-M1 | 0.020 / 0.030 / 0.060 | 0.005 / 0.015 / 0.040 |
| H5 | **0.290 / 0.460 / 0.705** | 0.080 / 0.115 / 0.115 |

Under heavy tails the city whose window caught a big episode has both an extreme θ̂ and an extreme V_c, so
inverse-variance weighting estimates a different quantity from the network-weighted mean the hypotheses are about,
and the bias grows with the number of networks (H5 reaches 0.70 at 20 networks). **F3 removes most of it**: H1 returns
to nominal, H5 to ~0.1, H-M1 stays below 0.05. H2 stays at 0.11–0.13: the fusion contrast is strongly skewed under
episodes and a t reference with ≤ 20 networks cannot absorb it. With F5 (H2 against the SESOI) and F4 (tail
diagnostic) this is reported, not confirmed.

### 5.5 Power

**H1** (world θ(1) −0.74): 0.97 at 8 networks, 1.00 from 12. In the near-null world the gate still passes 21–58 %.

**H2** (world effect −0.04, at α 0.0167): 0.29 / 0.41 / 0.61 / 0.56 / 0.72 at 8 / 12 / 16 / 20 / 28 networks. The arm
rule picks X in 62–87 % of replicates (λ̂ = 0.8).

**H4** at the first Holm level 0.0167, oracle mean placed on a planning gain (P3 networks ≈ M_C):

| true 1→3 MSE reduction | 8 | 12 | 16 | 20 | 28 | plan §13 (8 / 12 / 20 / 30) |
|---|---|---|---|---|---|---|
| 13 % (log 0.87) | 0.03 | 0.02 | 0.08 | 0.05 | 0.13 | 0.27 / 0.32 / 0.51 / 0.65 |
| 19 % (log 0.81) | 0.25 | 0.45 | 0.63 | 0.80 | 0.92 | 0.53 / 0.62 / 0.85 / 0.95 |
| 30 % (log 0.70) | 0.95 | 1.00 | 1.00 | 1.00 | 1.00 | 0.65 / 0.84 / 0.94 / 0.99 |
| world (~46 %) | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | — |

The plan's table came from the median-of-network-medians bootstrap on the old frame; with the registered engine,
p = max of two tests and the realistic between-network SD of Δ(1→3) (0.15–0.20), **H4 needs ≥ 20 P3 networks at a
19 % gain**, and is untestable at 13 %. The plan's sentence "adequate if the gain is ≥ ~19 % and the set has ≥ 12
networks" is wrong.

**H-M1** (two-sided, α 0.0125), base world has **no** heterogeneity of δ between cities:

| \|δ\| | 8 | 12 | 16 | 20 | 28 |
|---|---|---|---|---|---|
| 0.10 | 0.36 | 0.80 | 0.95 | 0.99 | 1.00 |
| 0.15 | 0.79 | 1.00 | 1.00 | 1.00 | 1.00 |

The plan's 0.16–0.41 assumed between-city SD 0.15 and between-network SD 0.10 for δ. The truth lies between; the
power rule (recompute on D) is the right instrument, and it is outcome-blind (it reads variances, not δ).

**Branch B (2027 year, 365 days).** The 2027 year (365 scored days; F with a level shift between years) scored with the same engine; 250 replicates;
oracle mean placed on the planning alternative, other tests at their own null.

| test | effect | 8 | 12 | 20 | 28 | Branch A (in-window) 8 / 12 / 20 / 28 |
|---|---|---|---|---|---|---|
| H1 | world (−0.74) | 0.94 | 1.00 | 1.00 | 1.00 | 0.97 / 1 / 1 / 1 |
| H2 (α 0.0167) | world (≈ −0.04) | 0.35 | 0.50 | 0.60 | 0.71 | 0.29 / 0.41 / 0.56 / 0.72 |
| H4 (α 0.0167) | 19 % | 0.22 | 0.40 | 0.74 | 0.90 | 0.25 / 0.45 / 0.80 / 0.92 |
| H-M1 (α 0.0125) | δ 0.10 | 0.17 | 0.42 | 0.85 | 0.96 | 0.36 / 0.80 / 0.99 / 1.00 |
| H-M1 (α 0.0125) | δ 0.15 | 0.46 | 0.85 | 0.99 | 1.00 | 0.79 / 1 / 1 / 1 |
| H3 coverage (mean) | — | 0.78 | 0.78 | 0.77 | 0.74 | 0.81–0.83 |

The one-year per-city variance roughly doubles (median V_boot 0.018 vs 0.008 for θ(1); 0.053 vs 0.025 for the
H-M1 contrast). Network-level tests (H1, H2, H4) barely notice, because between-network heterogeneity dominates their
SE; **H-M1, a within-city contrast, loses about half its power at small M**. H3 coverage drifts below 0.80 because the
2027 F level shift is not in the D-estimated τ² (a real feature of a prospective year).

**H3.** In the base world the D-built 80 % PI covers 0.81–0.83 of Cn cities (well calibrated). Passing H3 ("p < 0.0167
and coverage in [0.70, 0.92]") happens in 0.22 / 0.29 / 0.40 / 0.48 / 0.58 of replicates at 8 / 12 / 16 / 20 / 28
networks (percentile p; shifted p 0.30–0.63). Size at a true coverage of 0.65: see the table below.

Stage-2 Monte Carlo (`stage2_mc.py h3`, `h3fix`): D and Cn drawn from the base-bank REML components
(τ_net 0.567, τ_city 0.50, empirical V_c), Cn heterogeneity inflated ×1.0–2.0 so the frozen D-built PI has a
known conditional coverage on the Cn population; 500–600 replicates per cell. Rejection at the boundary (conditional
coverage exactly 0.65) is read from a logistic fit of rejection on conditional coverage over 0.5–0.8; nominal
α = 0.0167.

| Cn networks | size at 0.65: plan (percentile network bootstrap) | shifted bootstrap | cluster-t, H0 ≤ 0.65 | **cluster-t, H0 ≤ 0.70 (F7)** | pass H3 at coverage ≈ 0.80: plan | F7 |
|---|---|---|---|---|---|---|
| 10 | 0.050–0.065 | 0.080 | 0.041–0.048 | **0.013** | 0.28–0.29 | 0.15 |
| 12 | 0.043–0.057 | 0.078 | 0.033–0.046 | **0.011** | 0.30–0.31 | 0.20 |
| 16 | 0.037–0.042 | 0.058 | 0.034–0.038 | **0.012** | 0.38–0.42 | 0.26 |
| 20 | 0.034–0.039 | 0.049 | 0.033–0.034 | **0.008** | 0.53–0.55 | 0.31 |

(two values where the main and the fix runs both estimate it.)

**The registered H3 test is 2–4× over size** (0.034–0.065 against 0.0167), and the shifted variant is worse. A
network bootstrap of a network-weighted proportion over 10–20 clusters, each with 1–6 cities, is liberal; the
cluster-t is barely better. Placing the null at the band's lower edge (H0: coverage ≤ 0.70, one-sided cluster-t on
network coverage, df = networks − 1) brings the size at 0.65 under 0.0167 at every M, at the cost of power (0.15–0.31
at a true 0.80). **H3 is under-powered either way**: even the over-sized registered test passes only 28–55 % of the
time when the PI is exactly calibrated. It should be confirmatory only with ≥ 20 Cn networks.

---

## 6. Decision rules (check f)

| rule | inputs it reads | outcome-blind? | simulated consequence |
|---|---|---|---|
| Branch A/B (§12.1) | metadata counts at panel freeze | yes | none |
| background-truth switch (§3.1) | metadata counts | yes | none |
| §4 demotions (P3 < 10 networks etc.) | metadata counts | yes | none; but see H4 power |
| R raised 5 → 10 (§3.2) | partition MC SE on D | yes for Cn; changes V only | none |
| primary arm X vs M (§5.2) | D's θ(X₁ vs M₁) | yes in Branch A (Cn unseen) | X chosen 62–87 %; no size effect |
| λ_k on D | D MSE | yes in Branch A | λ̂ 0.8 in 63 %, 0.7 in 32 % |
| H-M1 power rule (§9.1) | D variance components | yes (variances, not δ) | correct instrument |
| family-2 selection (§9.2) | D effect sizes | **Branch A yes; Branch B NO** (§7.2) | type-I inflated |
| H3 in Branch B | Cn networks in 2027 only | yes | — |

### 6.1 Branch B selection: moderator picked on D in-window, tested in 2027

The same cities appear in both periods; the correlation of θ̂_c(1) in-window and in 2027 is **0.885** (persistent
city effects). Six null city-level moderators; the one with the largest D effect at the stated sign and one-sided
p ≤ 0.10 (≈ posterior ≥ 0.9) is tested in 2027 (one-sided, engine p < 0.05).

749 replicates (51 of 800 failed in the eigen-solver and are dropped); D = 60 % of networks.

| networks | a moderator is selected on D | false confirmation, 2027 test on ALL networks | on never-seen networks only (F6) | false confirmation given selection: all / never-seen |
|---|---|---|---|---|
| 20 | 0.45 | **0.103** | 0.011 | 0.23 / 0.02 |
| 30 | 0.39 | **0.103** | 0.016 | 0.26 / 0.04 |

Every moderator is pure noise. Re-using D's cities in 2027 lets the chance correlation that chose the moderator be
re-observed in the same, persistent city effects (r 0.87 between years), so a family-2 "confirmation" in Branch B is
false **one time in ten** overall and **one time in four** when something was selected — against 0.05. Restricting the
2027 test to networks D never saw restores the size (0.01–0.02 overall, 0.02–0.04 conditional). Branch A is
unaffected (D and Cn are disjoint and Cn is unseen).

---

## 8. Summary of failures

| # | failure | severity | fix |
|---|---|---|---|
| S1 | H2 size 0.06–0.11 | **major** (confirmatory test over size) | F3 + F5 |
| S2 | V_boot short by 15–100 %; partition term double-counts | major (H3's PI and every interval) | F2 |
| S3 | heavy tails: θ_c decided by a few days; V useless | major for interpretation | F4 |
| S4 | H4 power overstated in §13 | major for the power claim | F1 (re-state power; do not move the margin) |
| S5 | θ\* over-steepens | moderate (descriptive only) | wording (F8) |
| S6 | composite blind to shared monitor bias | moderate | wording (F8) |
| S7 | Branch B family-2 selection on re-used networks | **major** in Branch B | F6 |
| S8 | H3 test over size 2–4×, low power | major | F7 |

---

## 9. Proposed amendment (dated; not applied — the plan is frozen and the author decides)

> **Amendment 1 to `12_INTEGRATED_PLAN_v2.md` — proposed 2026-12-18, before `p1v2-code-freeze`, before any panel
> PM2.5 is scored. Source: simulation review `20_review_math_stats_simulation.md`.**
>
> **F1 (§13, power).** Replace the H4 rows with the registered-engine power of §5.5 (19 % gain: 0.25 / 0.45 / 0.63 /
> 0.80 / 0.92 at 8 / 12 / 16 / 20 / 28 P3 networks). Add to §4: H4 is confirmatory only if the confirmation set holds
> ≥ 20 P3 networks; otherwise it is registered secondary (a metadata rule, decided at panel freeze). Margins unchanged.
>
> **F2 (§7, V_c).** Day bootstrap with **block length 30 days** (F2 evidence §3.2), B = 500, and V_c = V_boot only;
> report S_part separately as the partition design spread. The partition Monte Carlo SE enters V_c only through the
> R rule, as (S_part − day-noise share)/R, estimated on D, or not at all if that is ≤ 0. The synthetic gate (§12.4)
> must show 90 % coverage of θ_c(1) between 0.85 and 0.95 with this V_c.
>
> **F3 (§10.1, weights).** In every confirmatory `rma.mv` call, V_c is replaced by its **pooled** value: the mean V_c
> of the cities entering that test (equivalently `V = rep(mean(vi), k)`), so the weights depend on network and city
> counts only. City-specific V_c remains in descriptive fits and in H3's PI. Rationale: V_c of a log-ratio is a
> function of θ̂_c and inverse-variance weights are then biased (§5.1).
>
> **F4 (§9.3, tails).** Add a registered tail diagnostic per city: the share of MSE_F and MSE_k contributed by the top
> 1 % of days, and θ_c on the same days with those days removed (the R-H check extended to all networks). If the
> pooled H1 or H4 conclusion differs between the two, the paper states that the result rests on the episode days.
> The confirmatory test is unchanged (raw), so α is unchanged.
>
> **F5 (§9.1, H2).** H2 becomes "fusion beats reading by more than the SESOI": θ̄(X₁ vs M₁) < log 0.95, tested with
> the engine on y_i − log 0.95. In the planning world the effect is ~−0.04 (log 0.96), so this H2 will usually fail;
> that is the honest reading of a 4 % gain. If the author prefers to keep the sign test, F3 is mandatory and H2 is
> reported with its simulated size (0.06 at 8–20 networks).
>
> **F6 (§9.2, Branch B).** In Branch B, family-2 moderators selected on D are tested **only on networks not in D**
> (the Cn networks in 2027), and family 2 is dropped if those are < 10 networks. Day-level moderators chosen on D
> follow the same rule. In Branch A nothing changes.
>
> **F7 (§9.1, H3).** Name the test: H3's test is a one-sided cluster-t on per-network coverage with H0: coverage ≤ **0.70** (the band's lower edge)
> and df = networks − 1; the band [0.70, 0.92] is kept as a second condition. This holds size at 0.65 (≤ 0.013 by
> simulation) where the unnamed network bootstrap does not (0.034–0.065). H3 is confirmatory only with ≥ 20 Cn
> networks; otherwise registered secondary (metadata rule).
>
> **F8 (§3.6, §7 wording).** θ\* is reported as an upper bound on the curve's steepness and raw θ as a lower bound
> (§4.1). The abstract states that a bias shared by all monitors of a network is invisible to the estimand (§4.4).
>
> **F9 (§10.1, df).** Record the exact `dfs = "contain"` df that metafor prints for the intercept-only three-level
> model at install, and compare with networks − 1 used here; if they differ, re-run this simulation's size table with
> metafor's df.

---

## 10. Limits of this review

- F is a synthetic process, not the LONO-trained LightGBM; training leakage and the 300 km zone are untested here.
- 40 orderings (not 100), B = 300 (not 500), λ shared by k = 1 and 3, Stan curve not replicated, CWB simplified and
  never triggered.
- The generator has no link between network density and θ, so §4.2 cannot show a selection artefact it does not
  contain. The plan's P1-vs-P3 check remains necessary on real data.
- The cause of the H3 over-size is not isolated (few-cluster skew of bounded proportions is the likely one); F7 is
  checked by simulation, not derived.
- Heavy-tail world has infinite moments on the linear scale; it is a stress test, not a planning value.
- All size estimates carry MC SE ≈ 0.011–0.014.
