# Spec addendum A1 — V5 seed spread and out-of-time test (2026-12-15)

Parent spec: `docs/spec_v5_corrected_rebuild_2026-12-15.md` (sha256 `298764b7f11d…`). Written before any score below is
computed; its sha256 is appended to `data/processed/experiments/v5_audit_2026-12-15/SPEC_SHA256.txt`. Nothing in the V5
model is changed: label, features, learner, hyperparameters, level constant and interval rule are those of the parent spec.

## Why
1. The project rule asks for three seeds and bootstrap intervals on every reported r. The V5 run used one LightGBM seed
   and gave intervals only for the paired error.
2. Every V5 score so far is on 2019–2023, a period the project had already examined against CEA. CEA records for
   2024-01 → 2025-08 exist locally and V5 has never been fitted, tuned or scored on them. CAMS EAC4, one V5 input, ends
   2025-08-31 locally and is published twice a year with a 4–6 month delay, so a registered 2027 test can only be scored
   in late 2027. This out-of-time test is the strongest check available before then.

## A1-a Seed spread (2019–2023, leave-one-year-out as in the parent spec)
- V5 arm retrained with LightGBM `random_state` ∈ {1, 2, 3} (the parent run used the library default). Everything else
  identical. The C8 constant and the conformal k are recomputed per seed exactly as in the parent spec.
- Report for each seed and for the mean of the three hourly predictions: E1 paired V5 − CAMS (all, pre, post), r,
  within-month r, monthly r, swing, hourly/daily coverage.
- Bootstrap intervals (month blocks, 4,000 draws) for r, within-month r and monthly r of V5 (seed mean) and of CAMS, and
  for the difference in within-month r (V5 − CAMS).

## A1-b Out-of-time test, 2024-01-01 → 2025-08-31 (local time)
- **Model:** V5 trained on all V5 labels with timestamp before 2023-12-18 UTC (14-day buffer), three seeds as A1-a,
  seed-mean prediction. Labels from 2024 onward are not used.
- **Inputs:** inference grids for 2024 (stored) and 2025 (built now by `build_dataset_v3_hourly.build(inference_grid=…,
  dry_run=True)`, written to the sandbox only); hours after 2025-08-31 are dropped (no CAMS).
- **Level:** the C8 constant of the forward model computed on its own 2019–2023 predictions (van Donkelaar mean 2019–23
  ÷ model mean); no CEA information. Interval: the A1-a seed-mean conformal k (FECT out-of-fold).
- **Truth:** CEA Kandy AAQMS hourly PM2.5, `t_local`, values > 0, days with ≥ 18 hours.
- **Comparators:** CAMS raw and GEOS-CF raw (level-free metrics are scale-invariant), CEA climatology from 2019-01 →
  2021-06 (month means), and for description only the production extension-tier T where it exists.
- **Primary (decides the verdict):** paired level-free daily error V5 − CAMS over the whole window, month-block 95 %
  interval. Verdict: *better* if the interval is below 0, *worse* if above, *tie* otherwise.
- **Secondary (reported, no verdict):** r, within-month r, monthly r, swing vs observed, level ratio, diurnal profile r
  and night/midday, hourly and daily coverage; the same split 2024 / 2025-01 → 08.
- **Known in advance:** the CEA level stepped up after the October 2022 restart (station/satellite ratio ~1.36), and the
  2024 CEA mean is ~28.7, so the level ratio is expected to be well below 1. It is reported, not used for the verdict.
- Everything is reported whatever it shows. No variant (S-a…S-d) is scored on the forward window.
