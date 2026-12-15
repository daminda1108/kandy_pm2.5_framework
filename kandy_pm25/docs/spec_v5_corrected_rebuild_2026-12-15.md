# Spec: V5 corrected rebuild of the temporal anchor and its leak-free evaluation (2026-12-15)

Written BEFORE any V5 number is computed. Its sha256 is recorded in `data/processed/experiments/v5_audit_2026-12-15/SPEC_SHA256.txt`
at writing time; any later change goes to a DEVIATIONS section at the bottom, dated, with its reason.
Motivation: `docs/skeptical_audit_2026-12-15.md` (S1–S9). Script: `scripts/v5_corrected_rebuild.py`.
Output: `data/processed/experiments/v5_audit_2026-12-15/`. **No production file is written.**

## 1. Construction (one primary; every choice fixed here)

| # | element | V5 primary | replaces | reason |
|---|---|---|---|---|
| C1 | QC | fault mask only (`qc_flag & QC_FAULT_MASK == 0`) | `qc_flag == 0` | S3: the high-RH bit is informational; 36,568 vs 19,686 rows |
| C2 | sensor metadata | corrected lat/lon/elev in training AND inference | old 1538/1698 m in training | S9: train/inference mismatch |
| C3 | label | Colombo-BAM linear correction `ref = a + b·cf_1 + c·RH`, **RH = ERA5 2 m RH** (from t2m, d2m; Magnus, Alduchov–Eskridge), fitted ONLY on PurpleAir 29677 vs Colombo BAM (OpenAQ 7802), hours 0 < ref < 500, RH clipped to the Colombo fit range [p1, p99]; at Kandy `cf_1` recovered by inverting the production Barkjohn line, RH from the dataset's ERA5 t2m/d2m at the Kandy pixel, clipped to the same range | Barkjohn at constant RH 80 (production); F.168 C1 with the PurpleAir's own RH (V4) | F.162/F.168 distortion; project rule `stage1-data.md`: PurpleAir RH saturates in Kandy, use ERA5 RH. The Colombo fit's leave-one-month-out daily error is reported as a check, not a gate |
| C4 | learner | production features (35), `LGBM_PARAMS`, quantiles 0.05/0.5/0.95, residual target vs `c_prior_anchored`, monotone q50 | unchanged | no tuning against any Kandy record |
| C5 | seasonal post-processing | **none** | FECT month factors | S2 |
| C6 | diurnal post-processing | **none** (the booster's own hour shape) | FECT label hour factors × CEA hour factors | S2/S4: CEA becomes an independent test of timing |
| C7 | weekly factors | **none** (the booster has day-of-week features) | F.167 CEA-fitted factors | S4 |
| C8 | level | ONE multiplicative constant for 2019–2023, matching the 2019–2023 mean of van Donkelaar V6.GL.02 basin means (β = 1, satellite level) | per-year additive shift to β·VanD(y), β = 0.80 from CEA | S4/S5: VanD's year-to-year level is uncorroborated (U7 r ≈ 0); CEA's level is contested |
| C9 | interval | split-conformal: multiplicative widening k of the q05–q95 band so that 90 % of out-of-fold FECT residuals (C10 folds) fall inside, Mondrian by LOCAL hour band (00–05, 06–09, 10–16, 17–23) | UTC bands + CEA-fitted ×1.55 | S8 |

## 2. Evaluation (leak-free)

C10. **Leave-one-year-out (LOYO) with a 14-day buffer.** For each year Y in 2019–2023: train C4 on all labels (2018–2026)
outside [1 Jan Y − 14 d, 31 Dec Y + 14 d], predict the 2019–2023 inference grid for year Y. The evaluation series is the
concatenation of these out-of-fold predictions, post-processed by C8 (constant computed once from VanD, not from any
ground record). The **deployed** V5 (trained on all labels) is built too, but no score below uses it, except where
labelled "in-sample".

Ground records and metrics (daily = local-day mean, CEA days with ≥ 18 valid hours, `pm2_5 > 0`):
- **E1 (primary) CEA daily, 2019–2023, all qualifying days** (V5 uses no CEA, so all are out of sample): level-free daily
  error = mean over days of (log x/x̄ − log o/ō)², x̄ and ō the window means; paired V5 − scaled CAMS, month-block bootstrap
  (4,000, seed 20261215), separately for 2019-01 → 2021-06 and 2022-10 → 2023-12 (restart step, S5).
- E2 CEA daily: r, within-month anomaly r, monthly r, monthly max/min swing (obs swing beside).
- E3 CEA hourly diurnal: profile r over 24 local hours, night (00–04) / midday (12–15) ratio, peak hour.
- E4 interval coverage at CEA, hourly and daily, at the satellite level and at the CEA-scaled level (level sensitivity S-b).
- E5 NBRO daily (digitised) r; KOALA 2019 monthly r and diurnal r (KOALA is a low-cost record: labelled supporting).
- E6 FECT out-of-fold (LOYO) per sensor: daily r, within-month r (against the C3 label).
- **Level** (reported, not scored): V5 mean vs CEA mean in each window; the CEA-scaled β fitted on 2019-01 → 2021-06.

Comparators on the same days, all level-free: production T (deployed, in-sample for FECT), scaled CAMS EAC4, scaled
GEOS-CF, CEA calendar-month climatology from 2019-01 → 2021-06.

## 3. Declared sensitivities (the ONLY other variants scored against CEA)

- S-a: production label (Barkjohn RH 80) with C1, C2, C5–C10 → isolates the label effect.
- S-b: level scaled to CEA 2019-01 → 2021-06 (β refit) → level sensitivity only.
- S-c: per-year VanD level instead of C8.
- S-d: hour sharpening to the C3 label's hour climatology, sensor-demeaned, computed from training folds only.

No rule picks a "winner" among these: V5 primary is the corrected model whatever the scores. A failure of V5 against
scaled CAMS is reported as a result.

## 4. Not in scope here

Background B, f and the spatial pattern P (constructions, S7) are rebuilt from V5 T afterwards with the production
builders, unchanged, and reported descriptively. The prospective blind test (Jan–Feb 2027) gets its own registration.

## DEVIATIONS

(none yet)
