# Spec addendum A2 — simple baselines for V5 (2026-12-15)

Written before any A2 score; its sha256 is appended to `SPEC_SHA256.txt`. Parent: the V5 spec and A1. Purpose: every
headline needs a naive baseline beside it (audit root cause E). These arms are baselines; none can replace V5.

## Arms (scored on CEA 2019–2023 exactly like V5: same grids, same C8 level rule, LOYO with a 14-day buffer)
- **B0, the prior alone:** `c_prior_anchored` = ρ·GEOS-CF + b_FECT[12451] on the inference grid, levelled by C8. This
  is what the LightGBM residual model starts from; B0 measures what the learner adds.
- **B1, linear model output statistics (MOS):** ridge regression (α = 1.0, standardised inputs) of the V5 label on the
  same 35 features, with `sensor_id` one-hot. NaNs are filled with the training-fold median plus a missing indicator for
  each of the three satellite columns. Trained LOYO like V5, levelled by C8. Point prediction only.
- **B2, CAMS levelled:** CAMS raw × C8-style constant (2019–23 van Donkelaar mean ÷ CAMS mean). Level-free metrics are
  scale-invariant, so B2 = the CAMS comparator already used; it is listed for completeness.

## Endpoints
- Paired level-free daily error, V5 (A1 seed mean) minus B0 and minus B1, in each window, with month-block 95 %
  intervals.
- Daily r, within-month r, monthly r, swing, and diurnal profile r for B0 and B1.
- Reported whatever they show.
