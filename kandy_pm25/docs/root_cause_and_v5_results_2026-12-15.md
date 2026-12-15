# What we did wrong, what was corrected, and what the corrected model shows (2026-12-15)

Follows `docs/skeptical_audit_2026-12-15.md` (findings S1–S9). Spec of the rebuild:
`docs/spec_v5_corrected_rebuild_2026-12-15.md` (sha256 recorded before any score, 08:32 +05:30). Script
`scripts/v5_corrected_rebuild.py`; outputs `data/processed/experiments/v5_audit_2026-12-15/result.json`.
**No production file was overwritten.** One production code line changed: the QC filter in
`src/stage1_satml/features/build_dataset_v3_hourly.py` (the stored production dataset was not rebuilt).

---

## Part 1 — Root causes

Each error is traced to the mechanism that let it through. Ten errors reduce to five failures of process.

### A. Evaluation was not separated from fitting in TIME (S1, S4)
- **What happened.** The CEA "held-out" window was held out from the CEA-fitted parameters but not from the training
  labels. Akurana, which tracks CEA at daily r 0.85–0.92, was in the training set on 270 of those days. The booster
  learned those days through its day-of-year and weekday features.
- **Why it got through.** "Held out" was defined per instrument, never per time. No check asked whether any training
  input was correlated with the test record on the test days. Gotcha #68 ("a model calibrated on a record cannot be
  scored against it") was applied to FECT but not to an instrument that tracks FECT.
- **Rule from now on.** Every reported skill number is out-of-fold in time (leave-one-year-out with a buffer), for every
  correlated input.

### B. Post-processing layers were added because each fixed one in-sample number (S2, S4)
- **What happened.** Starting from the learner, five layers were added one at a time: per-year re-anchoring to van
  Donkelaar, β from CEA, seasonal sharpening to FECT, the CEA hour shape, and weekly factors. Each was justified by one
  metric on records already seen. Together they took the anchor from monthly r 0.46 at CEA (raw learner) to 0.03, and
  the seasonal swing to 3.5× against 1.84×.
- **Why it got through.** No step was scored against a "previous layer" baseline out of sample. The sharpening target
  pooled two sensors from different years, so the "observed season" was partly a sampling artefact.
- **Rule from now on.** No post-processing layer without an out-of-fold comparison against the layer below it.

### C. Silent data loss that looked like missing data (S3, S9)
- **What happened.** Two modules disagreed about one QC bit. 65 % of Akurana hours, and 97 % of 2021, were dropped,
  and the "2021 gap" was then explained as missing data. Separately, the training set used the old wrong sensor
  elevations (1,538 / 1,698 m) while inference used the corrected 460 m.
- **Why it got through.** No test compared label rows in to rows out. A data gap was explained instead of traced.
- **Rule from now on.** Row-count accounting at every filter; a gap is traced to its filter before it is explained.

### D. A written project rule was not consulted (S3, V4)
- **What happened.** `.claude/rules/stage1-data.md` already says that PurpleAir RH saturates in Kandy and that ERA5 RH
  must be used. The October V4 label still used the sensor's own RH, which reads 100 % for most of 2021–26.

### E. Unexpected results were interpreted, not tested (S6, S7)
- **What happened.** The recalibration curve was flat at every k because its inputs never entered the code. It was
  explained physically ("two parameters pinned by one or two stations"). The ten-city scorecard's temporal scores were
  read as model transfer, although the two anchors alone reproduce them. The B "checks" were not independent of B's
  construction.
- **Why it got through.** There was no naive baseline beside the result, so no number looked suspicious.
- **Rule from now on.** Every headline table carries a naive baseline (anchors alone, scaled reanalysis, climatology).
  A flat or perfect result is debugged before it is interpreted.

**Common thread.** Choices were made, and then validated, against the same records. The project registered its
cross-city tests but none of its Kandy claims. The volume of work (171 findings) grew faster than the checks that
would have caught these errors.

---

## Part 2 — Corrections in V5

| # | fix | detail |
|---|---|---|
| C1 | QC | fault mask only: **36,568 training hours instead of 19,686** (Akurana 2021: 1,864 vs 48; 2022: 7,918 vs 1,818). All old rows reproduced exactly. |
| C2 | metadata | corrected coordinates and elevations in training and inference |
| C3 | label | Colombo-BAM correction with **ERA5 RH**, fitted only at Colombo: `ref = 14.07 + 0.542·cf_1 − 0.0986·RH` (17,618 h). Colombo leave-one-month-out: level-free error **0.013 vs 0.092** (production label); seasonal swing ratio **1.05 vs 2.30**; night–midday excess **+0.06 vs +0.22**; level **0.99 vs 0.60** |
| C5–C7 | post-processing | no FECT seasonal sharpening, no CEA hour shape, no weekly factors |
| C8 | level | one satellite-level constant for 2019–23 (no per-year re-anchoring, no CEA β) |
| C9 | interval | split-conformal on out-of-fold FECT residuals, local-hour bands (k 1.7–2.0) |
| C10 | evaluation | leave-one-year-out, 14-day buffer. **V5 uses no CEA, so every CEA day (858) is out of sample.** |

## Part 3 — Results (CEA daily, out of sample; days with ≥ 18 h)

| model | r | within-month r | monthly r | seasonal swing (obs 1.92) | level-free error |
|---|---|---|---|---|---|
| **V5 (corrected, out-of-fold)** | **0.65** | **0.63** | **0.77** | 2.30 | **0.154** |
| S-a: V5 with the production label | 0.65 | 0.61 | 0.77 | 3.31 | 0.246 |
| production T (contains leakage) | 0.60 | 0.73* | 0.57 | 3.88 | 0.230 |
| scaled CAMS | 0.52 | 0.53 | 0.46 | 2.15 | 0.200 |
| scaled GEOS-CF | 0.47 | 0.44 | 0.69 | 2.10 | 0.215 |
| CEA climatology (2019–21H1) | 0.34 | 0 | 0.63 | 2.22 | 0.214 |
| V5 deployed, in-sample (for contrast) | 0.77 | 0.75 | 0.85 | 2.18 | 0.114 |

\* production's within-month r is inflated by the leakage in S1. Its out-of-fold equivalent is unknown but is bounded
by the auditor's refits (0.42–0.45).

**Paired level-free error, V5 minus scaled CAMS** (month-block 95 % intervals):

| window | days / months | V5 − CAMS |
|---|---|---|
| 2019-01 → 2021-06 | 608 / 30 | **−0.085 [−0.121, −0.052]** — V5 better |
| 2022-10 → 2023-12 (after the CEA restart) | 250 / 11 | +0.017 [−0.019, +0.050] — tie |
| all | 858 / 41 | **−0.046 [−0.080, −0.015]** — V5 better |

V5 vs production over all days: −0.076 [−0.124, −0.032], V5 better.

The production label alone (S-a) does **not** beat CAMS (all days: +0.046 [−0.010, +0.111]). The corrected label is
what turns a tie into a win, and it is the part fitted entirely outside Kandy.

**Other records**
- **Diurnal at CEA (hourly).**
  - The peak is at 07 local time in both model and observation.
  - The night/midday ratio is 1.07 in the model against 0.77 observed: **the nights are still too high**.
  - The profile r is 0.63; the production field's 0.998 is in-sample, because its hour shape was fitted to CEA.
  - Sharpening the hours to the corrected label (S-d) gives profile r 0.75 and night/midday 1.01.
- **Interval at CEA.**
  - Hourly coverage is **0.81** (nominal 0.90) and daily coverage 0.96.
  - The hourly band, calibrated on FECT, is too narrow for a different instrument at a different point.
- **Level.**
  - At the satellite level, V5 runs **+23 % above CEA before the 2021 shutdown and −3 % after the restart**, so the
    CEA restart step is plain to see.
  - Scaled to CEA 2019–21H1 (S-b, β 0.815), the 2019–23 mean is 15.5 µg/m³ against 19.1 at the satellite level.
  - The level is therefore a bracket, about 15.5–19.1 µg/m³.
- **Per-year van Donkelaar re-anchoring (S-c)** lowers the monthly r after the restart (0.40 vs 0.61). This supports
  the single constant.
- **KOALA 2019 (supporting).** Monthly r **0.87** (production 0.54); diurnal r 0.76 (production 0.80).
- **NBRO 2021–22 (digitised).** Daily r **0.30**, against production 0.39 and CAMS 0.38. **V5 is worse here.** The
  NBRO record covers the 2021 curfew and is digitised from a figure. This is reported, not explained away.
- **FECT, out-of-fold.** Akurana daily r 0.70 (within-month 0.63, 753 days); Hantana 0.81 (0.56, 389 days).

## Part 4 — What this does and does not establish

- **V5 is not a blind test.** Its choices were written down before scoring, but the audit that motivated them had
  already looked at CEA. In particular, "no seasonal sharpening" was motivated by the auditor's CEA monthly r. The
  strongest independent elements are these:
  - the label correction, fitted only on the Colombo reference;
  - leave-one-year-out training;
  - the absence of any CEA-fitted parameter.
- **The CEA timing results are now out of sample with respect to every fitted parameter.** The level stays a bracket,
  because the only reference has an unexplained step.
- **The win over CAMS comes from 2019–21.** After the restart it is a tie.
- **The remaining defects:**
  - nights too high;
  - hourly interval too narrow at the reference;
  - worse than production at NBRO;
  - the level bracket.
- **The blind confirmation is prospective.** The fix:
  - freeze V5, or S-d chosen now;
  - register its January–February 2027 predictions at OSF before 1 January;
  - score them against the CEA live PM2.5 feed and, if obtained, the NBRO raw records.

## Part 5 — Cross-city station-count curve (fix of the calibration arm)

`scripts/ladder_v2_review_k_fix.py` → `data/processed/modular/ladder_v2/review_kfix_full_*`. Results: see the section
appended below when the run finishes.

### Results (run 2026-12-15, 86 cities, 21 splits; parity: the original `cal`/`day` arms reproduce `review_k_full_percity.csv` exactly, max |diff| 0.0)

| k | old cal{k} (flat by construction) | **rcal{k} recalibration done right** | old day{k} (k same-day + 2 training stations) | **raw{k}: k same-day stations only** |
|---|---|---|---|---|
| 1 | +10.7 | **+11.3** [+5.2, +25.6] | +42.1 | **+29.5** [+18.4, +45.4] |
| 2 | +11.0 | +11.1 | +53.3 | **+45.5** [+32.9, +59.6] |
| 3 | +11.5 | +13.9 | +55.8 | +52.1 |
| 5 | +11.5 | +13.2 | +58.4 | +59.8 |
| 8 | +11.5 | **+14.7** [+7.1, +30.3] | +60.9 | **+64.8** [+54.1, +73.2] |

Paired marginal gain per added station, raw arm (median of within-city differences, cluster bootstrap):
1st **+29.5** [+18.8, +37.7] · 2nd **+9.2** [+8.0, +12.5] · 3rd +3.9 · 4th +2.7 · 5th +2.1 · 6th +1.3 · 7th +1.2 · 8th +1.5.
The second beats the first in 18 of 86 cities.

**What changes.**
- **Recalibration-only.** Done correctly it rises slowly, 11 → 15 %. The old "≈ 11 %, flat" was right in size but
  flat for the wrong reason.
- **The old "one station = −42 %" counted three stations.** It was one read on the day plus two training stations.
  Measured cleanly, one station gives **−30 %** and two give **−46 %**.
- **The curve is smooth and concave, with no feature at two.** The second station is worth about a third of the first,
  more than the old +4.5 suggested.
- **Paper 1 and the thesis.**
  - "First station −42 %" becomes −30 %.
  - The x-axis must say whether training stations are included.
  - The headline "same-day reading ≫ recalibration" holds at every k: +29.5 vs +11.3 at k = 1, and +64.8 vs +14.7 at
    k = 8.

## Part 6 — Seeds, intervals, out-of-time test and freeze (spec addendum A1, written before scoring)

Spec `docs/spec_v5_addendum_seeds_forward_2026-12-15.md` (sha `de85077d…`); script `scripts/v5_seeds_forward.py`;
outputs `data/processed/experiments/v5_audit_2026-12-15/a1/result_a1.json`; deviations in `DEVIATIONS.md`.

**D1, found first.** The stored 2019 and 2024 inference grids still carried Akurana's old 1,538 m elevation. All
grids were rebuilt (only `elevation_m` differs) and V5 was retrained. Effect: third decimal only (E1 −0.0460 → −0.0461).
The production anchor for 2020–23 was predicted at 460 m by a model trained at 1,538 m (S9).

**Three seeds, 2019–2023, CEA (seed mean; per-seed spread in brackets after the point value):**

| | V5 | scaled CAMS |
|---|---|---|
| daily r | 0.658 [0.579, 0.727] (seeds 0.655–0.659) | 0.518 [0.407, 0.606] |
| within-month r | 0.625 [0.543, 0.701] (0.622–0.626) | 0.530 [0.444, 0.607] |
| monthly r | 0.689 [0.414, 0.850] | 0.382 [0.087, 0.625] |

- **Paired level-free error, V5 minus CAMS:**
  - all days: −0.048 [−0.081, −0.018]; each seed's interval excludes 0;
  - 2019 → mid-2021: −0.086 [−0.123, −0.055];
  - after the restart: +0.015 [−0.020, +0.046].
- **Within-month r, V5 minus CAMS:** +0.03 to +0.17 (95 %).
- **Hourly coverage:** 0.80, daily 0.95.
- **Night/midday:** 1.07 against 0.77 observed.
- Monthly r is 0.778 in `metrics()`, which keeps months with ≥ 5 valid days, and 0.689 in the bootstrap, which keeps
  every month, including months with one to four days. Quote 0.78 as the point value and the bootstrap interval as
  conservative.

**Out-of-time test (trained before 2023-12-18; scored 2024-01 → 2025-08):**
- **Data:** CEA has only **83 valid days in 5 months** there (2024-10 → 12, 2025-01, 2025-08). The station is silent
  2023-08 → 2024-09.
- **Primary, V5 minus CAMS:** −0.018 [−0.041, +0.003] → **tie**.
- **V5 minus GEOS-CF:** −0.066 [−0.109, −0.028] → better.
- **Correlations:** daily r 0.82 vs CAMS 0.66; within-month r 0.77 vs 0.49; swing 2.13 vs observed 2.10.
- **Coverage:** hourly 0.88, daily 0.99.
- **Nights too high again:** 1.12 vs 0.75.
- **Level ratio 0.81:** the post-restart station reads higher; declared in advance.
- **Underpowered.** In 2025-01/08 alone (25 days) CAMS is slightly ahead.

**Frozen for the prospective test:** `frozen/MANIFEST.json` (2026-12-15 12:33 +05:30):
- nine boosters trained on all 36,005 V5 label hours, with sha256s;
- C8 = 0.828731; conformal k night 1.93, morning 1.67, day 1.72, evening 1.80;
- the booster files reproduce the in-memory models exactly.

Draft registration: `docs/prereg_v5_prospective_DRAFT_2026-12-15.md`. Window 2027-01 → 06. GEOS-CF v2 is bridged to v1
on the 2025 overlap. Scoring waits for the CAMS EAC4 release, expected late 2027. **Not lodged; the author reads first.**

## Part 7 — Baselines (A2), nights (V6) and the outside review (F.176–F.178)

**Baselines.** V5 beats:
- its own prior: −0.235 [−0.302, −0.172];
- a ridge MOS on the same labels and features: −0.054 [−0.074, −0.035];
- a zero-parameter CAMS × GEOS-CF blend: −0.029 [−0.061, −0.002] overall, −0.056 before the restart.

V5 ties the blend after the restart: +0.019 [−0.005, +0.045].

**Nights.** The nested hour calibration from the labels (V6-H) gives night/midday 1.00 (was 1.07; CEA 0.77) and profile
r 0.74 (was 0.63), with no change in day-to-day error. Adding the κ-Köhler label reaches 0.90 but costs +0.007 in error,
so the registered V6 fails its skill rule.

**Label level.** The V5 label reads 1.40× CEA at Akurana. The Colombo correction fixes shape, not level, and C8 hides
this. It must be reported.

**Restart.** Akurana/CEA is flat across the 2022 restart, so do not attribute the step to the CEA instrument.

**Full review and alternative workflows:** `docs/outside_review_and_alternatives_2026-12-15.md`.
