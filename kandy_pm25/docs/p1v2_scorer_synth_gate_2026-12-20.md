# Paper 1 v2: scorer, engine and synthetic gate (2026-12-20)

**Status.** Updated 2026-12-20 with the author's decisions and a gate rerun (§3.5, §3.6). Code for plan steps 12–15 and 18 (`12_INTEGRATED_PLAN_v2.md` §14) with Amendment 3 applied, tested on
**synthetic data only**. No panel PM2.5 was read or scored. Nothing is frozen or tagged; `p1v2-spec` still has to
move the constants listed in §4 into `p1v2_spec.yaml`, and the gate must be re-run at the realised Cn network count at
`p1v2-panel-freeze`.

## 1. Files

| file | plan § | role |
|---|---|---|
| `scripts/p1v2_arms.py` | 5.2, 5.3, 12.5 | M_k / R_k / X_k(λ), nested orderings, operator ordering, `InfoSet` and the arm-level leak checks |
| `scripts/p1v2_score.py` | 3.3, 3.5, 7, 8.1, 9 | truth composite, θ, θ_V, θ\*, contrasts (H2, H4, H5, H-M1), V_c = 30-day block bootstrap, F4 tail diagnostic |
| `scripts/p1v2_free.py` | 5.1, 5.4 | F0, F1, F1-log (Duan), F1-linear; D-only, LONO + 300 km, time-blocked; feature coverage and admissibility guards; frozen CAMS cycle table |
| `scripts/p1v2_meta.R` | 10.1 | the plan's `rma.mv` + `robust(clubSandwich = TRUE)` calls; wild bootstrap if CR2 df < 4; p = max |
| `scripts/p1v2_meta.py` | 5.1, 5.2, 9 | R driver; pooled V (F3); F\* rule (A2); λ_k (A6); arm rule; H3 PI and cluster-t (F7); gate + Holm; count rules |
| `scripts/p1v2_synth.py` | 12.4 | known-answer generator, bank (window + oracle per city), gate runner |
| `scripts/p1v2_plumb.py` | 12.4 | 10 replicates of the full chain: synthetic features → F1 LONO refit → scorer → engine |
| `scripts/tests/test_p1v2_score.py` | 12.5 | closed-form known answers; planted-leak tests at arm/scorer/free level; stage-2 rules |

Name mapping: the decision record's S1 / S1c / S1f are the plan's M_k / R_k / X_k.

## 2. Known answer and how nulls are placed

Each synthetic city is scored twice with the same structure, partitions and orderings: on its window (1,015 scored days
+ 30 burn-in, bootstrap V) and on an independent 6,000-day **oracle** series. The oracle value is the city's population
value of every quantity. Meta-level nulls are placed by location shift (the engine is location-equivariant), at the
network-weighted bank mean of the oracle of the same quantity and λ. The generator carries the gate's four
requirements: a shared network siting bias (inputs and truth, not F), input–truth error covariance through a spatial
GP longer than the city, σ²_T over-estimated 1.5× in θ\*, and the realised network count as a parameter.

A closed-form check (exchangeable Gaussian sites, no gaps) recovers θ(k) = log[(σ²/k + σ²/3)/(σ_F² + σ²/3)] within
0.03 (unit test).

## 3. Results

All numbers are from synthetic worlds. Bank: 156 networks, 523 cities (k_c = 8: 314, 5: 98, 3: 53, 1: 58), each
scored on its window and on a 6,000-day oracle (~28 min build).

### 3.1 Plumbing (full chain, 10 replicates)

12 networks (6 in D), 2 cities each, 400 days, synthetic features → time-blocked LONO + 300 km F1 refit → scorer
(B = 100) → engine. 10/10 ran end to end; a second run gave identical F1 predictions (A5 determinism). F1 beat F0 in
9 of 10 replicates (median log MSE_F0/MSE_F1 between −0.05 and 0.56), H1 p from 0.0002 to 0.012, REML df 5.

### 3.2 Gate (1,000 replicates per size; α = 0.05; engine time 53 min)

| Cn networks | 8 | 12 | 19 | 28 |
|---|---|---|---|---|
| H1 size | 0.030 | 0.032 | 0.033 | 0.029 |
| H2 size | **0.090** | **0.066** | 0.064 | 0.057 |
| H4 size | 0.022 | 0.017 | 0.019 | 0.021 |
| H-M1 size | 0.022 | 0.037 | 0.064 | **0.103** |
| H5 size | 0.020 | 0.034 | 0.030 | 0.031 |
| family-wise error | 0.030 | 0.034 | 0.044 | 0.055 |
| H1 power (planning world) | 0.968 | 0.998 | 1.000 | 1.000 |
| H3 pass rate | 0.17 | 0.27 | 0.39 | 0.52 |
| CR2 median df (H1) | 6.9 | 10.8 | 17.7 | 26.5 |

Arm X was chosen in 100 % of replicates (λ_1 median 0.82); CR2 df fell below 4 (the wild-bootstrap trigger) in
at most 0.8 % of fits (H4 at 8 networks), where the engine returned "unavailable" because `wildmeta` is not installed here. The gate ran before the rules were moved to the approved 0.95 bound and λ ties to the largest; with arm X chosen every time, the stricter bound is unlikely to change it, but the frozen gate must be rerun on the final rules. **As run, the gate fails** on H2 (8, 12 networks) and H-M1 (28 networks).

**H-M1 is a finite-bank artefact, not an engine defect.** The null is placed at the bank oracle mean, but the bank's
own window estimates sit 0.014 ± 0.010 below it for this contrast (the other contrasts: < 0.001). Re-centring each
replicate on the bank's window mean instead (same draws, analytic shift) gives:

| Cn networks | 8 | 12 | 19 | 28 |
|---|---|---|---|---|
| H1 | 0.030 | 0.032 | 0.034 | 0.029 |
| H2 | **0.075** | **0.057** | 0.049 | 0.045 |
| H4 | 0.026 | 0.018 | 0.020 | 0.028 |
| H-M1 | 0.011 | 0.020 | 0.020 | 0.027 |
| H5 | 0.021 | 0.034 | 0.031 | 0.032 |
| family-wise error | 0.020 | 0.023 | 0.021 | 0.020 |

**H2 over-size at ≤ 12 networks is real.** Its network means are right-skewed (skew +0.47): a few networks where the
free estimate is very good pull the mean, and a t-reference with 7–11 df is too liberal for that. From 19 networks
on it is within α.

### 3.3 City-level uncertainty (V_c, 90 % intervals against the oracle)

| quantity | coverage | | quantity | coverage |
|---|---|---|---|---|
| θ M(1) | 0.845 | | H2 | 0.906 |
| θ X(1) | 0.847 | | H4 (M) | 0.847 |
| θ M(3) | 0.865 | | H4 (X) | 0.804 |
| θ M(8) | 0.869 | | H-M1 | 0.832 |
| | | | H5 | 0.782 |

Biases ≤ 0.01 on the log scale; the bootstrap variance is ~14 % too small for θ(1). Block length (all 156 networks,
window-only rescore):

| block | θ M(1) | θ R(1) | θ X(1) | θ M(3) | H2 |
|---|---|---|---|---|---|
| 30 days (frozen) | 0.843 | 0.843 | 0.845 | 0.861 | 0.906 |
| 45 days | 0.855 | 0.863 | 0.851 | 0.866 | 0.906 |
| 60 days | 0.853 | 0.861 | 0.855 | 0.852 | 0.896 |

Longer blocks help a little up to 45 days and not beyond, so the remaining ~4-point shortfall is not missed
autocorrelation; it is the usual small-sample under-statement of a bootstrap variance (about 1,000 days per city).
Because confirmatory fits use pooled V (F3) and CR2 standard errors, city V_c mainly matters for H3's prediction
interval, where the shortfall shows as the low H3 pass rate.

### 3.4 Known answer (bank, network-weighted)

| quantity | oracle | window estimate |
|---|---|---|
| P8 curve θ_1 / φ / γ / θ_∞ | −0.776 / 0.136 / 0.942 / −2.77 | −0.772 / 0.136 / 0.936 / −2.77 |
| θ_1 arm M | −0.728 | −0.727 |
| H2 | −0.047 | −0.047 |
| H4 (M) | −0.808 | −0.808 |
| H5 | −0.383 | −0.383 |
| H-M1 δ | −0.007 | −0.019 |

The scorer recovers every population value except H-M1, whose 0.012 gap is the bank offset above.

### 3.5 Decisions taken (author, 2026-12-20: "proceed with the best options")

1. **H2 is confirmatory only with ≥ 19 Cn networks**; below that it is reported descriptively
   (`COUNT_RULE_H2_CN_NETS`, `p1v2_meta.membership`). Why, in physical terms: how much a free estimate gains over
   one monitor depends on whether a network's PM2.5 is regionally or locally driven. Where haze is regional and
   CAMS follows it, the free estimate is very good; where local traffic, cooking and terrain dominate, it is not. So
   the network gains are right-skewed, and a mean over a handful of networks is too often carried by a few
   regionally dominated ones. The r22 panel expects 19 networks, so the rule costs nothing there. A skew-robust test
   (wild cluster bootstrap) was the alternative; it adds a second engine for one hypothesis.
2. **The gate places nulls at the bank's own window mean** (`Bank.pop(centre="window")`) and checks the scorer's
   bias against the oracle separately (`Bank.bias_check`: |bias| ≤ 2 network SE or < 0.01).
3. **Bootstrap blocks stay at 30 days** (F2 as frozen). City coverage 0.84–0.86 against 0.90 is disclosed; 45 days
   gains one point, and confirmatory tests use pooled V and CR2, not V_c. The shortfall falls on H3's interval,
   which is the reason H3 has its own count rule and band.
4. **`wildmeta`:** to be installed on the D: machine before the real run; CR2 df < 4 occurred in ≤ 0.8 % of fits.

### 3.6 Gate rerun on the final rules (1,000 replicates per size; engine 52 min)

Rules as in §3.5 and §4 (F\* and arm bound at 0.95, λ ties to largest, H2 count rule, self-centred nulls).

| Cn networks | 8 | 12 | 19 | 28 |
|---|---|---|---|---|
| H1 size | 0.029 | 0.032 | 0.034 | 0.029 |
| H2 size (descriptive below 19) | (0.075) | (0.057) | 0.049 | 0.045 |
| H4 size | 0.026 | 0.018 | 0.020 | 0.028 |
| H-M1 size | 0.012 | 0.021 | 0.021 | 0.027 |
| H5 size | 0.021 | 0.034 | 0.031 | 0.032 |
| family-wise error | 0.008 | 0.009 | 0.021 | 0.019 |
| H1 power (planning world) | 0.967 | 0.998 | 1.000 | 1.000 |
| H3 pass rate | 0.17 | 0.27 | 0.39 | 0.52 |
| arm X chosen | 0.955 | 0.949 | 1.000 | 1.000 |

Bias check (network-weighted window − oracle, 156 networks): θ M(1) +0.002 ± 0.006, θ X(1) +0.001 ± 0.006,
H2 −0.001 ± 0.001, H4 +0.002 ± 0.004, H-M1 −0.012 ± 0.011, H5 +0.000 ± 0.009; all pass.

**Verdict:** type-I error and family-wise error ≤ 0.05 at every size, strictly; scorer unbiased; H1 power ≥ 0.97.
City coverage stays below the 0.85 floor (0.845 for θ M(1)), accepted and disclosed per decision 3. The gate must be
rerun at the realised Cn network count at `p1v2-panel-freeze`. Run-1 outputs are kept as `run1_gate_base_*`.

## 4. Open spec choices made in code (to freeze at `p1v2-spec`)

1. **mon(d) in the composite** = year-month (the simulation review's reading). Month-of-year pooled over the window is
   the alternative.
2. **F4 trimmed θ:** the top 1 % of scored days by the partition-mean truth composite are removed. Shares are each
   series' own top 1 %.
3. **log M_k** floored at 1 µg m⁻³ like F\*.
4. **H4 on arm X** uses λ_1 at k = 1 and λ_3 at k = 3 (one λ per k, A6); the joint bootstrap variance of every
   (λ_1, λ_3) pair is stored.
5. **F1-linear's role:** fallback only, used if F1 or F1-log cannot be fitted (approved, spec draft in PR #1).
6. **F\* rule and arm rule bounds** = upper end of the two-sided 90 % interval (quantile 0.95; network bootstrap
   B = 10,000, seed 20261218 for F\*; cluster-t below 15 D networks for the arm rule). λ ties go to the largest λ.
   Code now matches the spec draft; once PR #1 merges, `p1v2_meta.py` should read these from `p1v2_spec.yaml`.
   Still to align: the monotone feature names (`cams_pm25`, `cams_pm25_3d` here; `cams_pm25_mean`,
   `cams_pm25_3d_mean` in the spec), which only matters once the real feature builder exists.
7. **Wild bootstrap:** if CR2 df < 4 and `wildmeta` is missing, the engine returns p = NA ("unavailable"), never a
   substitute test. `wildmeta` was not installable in the cloud session (CRAN host blocked); install it from CRAN
   on the D: machine.
8. **Pass rule for "type-I ≤ α"** at 1,000 replicates: reported strictly and within 2 Monte Carlo SE; the author
   decides which is the gate.

## 5. Not covered here

- `p1v2_truth.py` (partitions on real geometry; the synthetic gate uses a §3.2 stand-in in `p1v2_synth.py`),
  `p1v2_io.py` (sealed loader; the planted-leak tests "sealed-file read" and "UTC days" belong there), site-break
  splitting, exploratory arms (kriging, campaign, Voronoi M_k), N(d), the Stan curve model and `p1v2_power.py`.
- The gate's F is a fixed synthetic process; the LONO refit is exercised by the plumbing check only.

## 6. Addendum 2026-12-21: R engine installed on the D: machine; gate rerun at 19 networks with wildmeta

**Installed** (CRAN, night window 2026-12-21): R 4.5.1 (2025-06-13 ucrt), metafor 5.2.1, clubSandwich 0.7.1,
wildmeta 0.3.2 (+ robumeta 2.1). Recorded in `p1v2_spec.yaml` `engine:` (F9). wildmeta offers Webb weights
(`auxiliary_dist = "Webb six"`, which its documentation recommends below 10 clusters), so `wildmeta_weights` = "Webb six".
Before this change `p1v2_meta.R` did not pass `auxiliary_dist` and would have used wildmeta's default (Rademacher); it
now passes "Webb six" and writes `cwb_weights` on every row. A new test checks that the engine's hard-coded R, seed,
df threshold and weights match `engine:`, and that the versions it reports match the recorded ones.

**Finding: wildmeta cannot test an intercept-only model.** `Wald_test_cwb` builds its null model by dropping the
constrained columns from X. Every p1v2 job is intercept-only (y − margin against 0), so the null model has no columns
and wildmeta 0.3.2 stops (`Xmat %*% Cnull_reduced: requires numeric/complex matrix/vector arguments`) with either
weight setting, on dense and sparse fits; the same call works once a moderator is present. With wildmeta installed, a
job with CR2 df < 4 would therefore have stopped the whole R process. The engine now catches the error and marks the
job `cwb = "error"`, p = NA (no substitute test), the same conservative outcome as "unavailable" in §4.7. The gate
tallies it as `cwb_error`. **The wild-bootstrap fallback of plan §10.1 is not available as written;** an
intercept-only CWB (null imposed by setting the mean to 0, Webb six weights, CR2 Wald statistic) would have to be
written and checked against wildmeta on a model with a moderator. Author decision.

**Gate at 19 Cn networks** (`p1v2_synth.py gate --reps 1000 --sizes 19 --procs 4`, bank `base` rebuilt locally:
156 networks, 523 cities; engine 1,149 s):

| at 19 networks | 2026-12-21 (wildmeta installed) | §3.6 |
|---|---|---|
| H1 size | 0.034 | 0.034 |
| H2 size | 0.049 | 0.049 |
| H4 size | 0.020 | 0.020 |
| H-M1 size | 0.021 | 0.021 |
| H5 size | 0.031 | 0.031 |
| family-wise error | 0.021 | 0.021 |
| H1 power (planning world) | 1.000 | 1.000 |
| H3 pass rate | 0.385 | 0.39 |
| arm X chosen | 1.000 | 1.000 |

The wild bootstrap fired in **0** of 5,000 confirmatory fits (cwb yes 0, unavailable 0, error 0): the smallest CR2 df
was 12.2 (median 14.7–17.7), so at 19 networks the df < 4 branch is never reached and the results are identical to
§3.6. Bias check passes (θ M(1) +0.002 ± 0.006, 156 networks). City coverage of θ M(1) 0.845, still below the 0.85
floor (accepted and disclosed, decision 3). **Verdict: pass** (size and family-wise error ≤ 0.05 strictly and within
Monte Carlo error; scorer unbiased). The intercept-only limitation matters only for runs with very few networks (§3.6
found the fallback in ≤ 0.8 % of fits, mostly at 8).

### 6.1 Own intercept-only wild bootstrap (author decision 2026-12-21: "Write our own")

`scripts/p1v2_cwb.R` implements wildmeta 0.3.2's `Wald_test_cwb` with its defaults (Joshi, Pustejovsky & Beretvas
2022, Res. Synth. Methods 13:457-477): residuals and fitted values from the null model, residuals not rescaled
(adjust CR0), one auxiliary weight per network (`wild_wts` copied verbatim; "Webb six"), all R draws generated first
under `set.seed(seed)`, each draw refitted with the full model's own call, statistic = CR0 Naive-F Wald test,
p = mean(F* > F_obs) over finite refits. For a p1v2 job the null (mean of y = 0) has no columns, so the fitted values
are 0 and the residuals are y; this is the case wildmeta cannot build. `p1v2_meta.R` calls it when CR2 df < 4
(R 4999, seed 20261217, Webb six), refits with the same optimizer the original fit needed, records
`cwb_failed_refits`, and halves the two-sided p by the sign of the estimate (exact: y* = w y with weights symmetric
about 0). The "error" outcome now means only that the bootstrap itself failed. The engine no longer needs wildmeta
(only metafor and clubSandwich), so the "unavailable" outcome of §4.7 no longer occurs; wildmeta is kept only as the
reference implementation for the check below.

**Check against wildmeta** (`scripts/p1v2_cwb_check.R`, R = 499): on network/city models with a moderator, where
wildmeta works, 4 simulated data sets (3, 4, 6 and 8 networks, 3 cities each; slope 0 or 0.3) x the slope and the
intercept constraint x Webb six and Rademacher = **16 of 16 cases give identical p, and the 499 bootstrap F values
agree exactly (max |F*_wildmeta - F*_ours| = 0)**. Exact agreement is expected: same seed, same draws, and the null
fits span the same column space.

**Tests** (R on PATH): `test_p1v2_spec.py` + `test_p1v2_score.py` 38 passed. Two of them are slow and run only with
`P1V2_SLOW=1`: the df < 4 engine job at the full R = 4999 (3 networks x 3 cities; `cwb = "yes"`, finite p,
p = max(p_reml, p_cwb), failed refits < 1 %, versions as recorded; 23 min) and the wildmeta check at R = 49 (7 min).
About 0.3 s per refit here, so a df < 4 job costs about 25 min; at 19 networks none occurs (above), so the gate result
stands unchanged.
