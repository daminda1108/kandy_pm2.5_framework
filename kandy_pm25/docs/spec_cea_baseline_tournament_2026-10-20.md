# Spec — baseline tournament at the CEA station (improvement plan item C1), written before scoring

2026-10-20. Exploratory, not registered on OSF. Committed before the script is run.

**Question.** On days the level calibration never saw, does the delivered field track daily PM2.5 at the CEA Kandy
station better than baselines that need no model?

**Data.** CEA AAQMS daily PM2.5 (`data/external/cea/kandy_aqms_daily.csv`, as read by `kandy_cea_reference_check.py`).
Calibration window 2019-01-01 → 2021-06-30 (the window β, the daily cycle and the interval width were fitted on).
Held-out = every CEA day after 2021-06-30 with all arms present (expected n ≈ 250, 2022-10 → 2023).

**Arms.** Every arm may use the calibration-window CEA days for its level, and nothing after it (like for like, #104).
- `field` — delivered additive_v3 field at the station cell, daily mean (already β-calibrated on the window).
- `clim_month` — calendar-month mean of CEA over the calibration window.
- `geoscf_ratio` — GEOS-CF daily mean (local day) × (mean CEA / mean GEOS-CF) over the window.
- `geoscf_lin` — a + b·GEOS-CF, OLS on the window.
- `cams_ratio`, `cams_lin` — the same with CAMS EAC4 daily.

**Metrics, per arm, never averaged across metrics (#74).** r; RMSE; bias %; within-month anomaly r.
**Effect.** For each baseline: paired daily squared-error difference (baseline − field), mean, with a 95 % interval from
a moving-block bootstrap (7-day blocks, 5,000 draws, seed 20261020). Positive = field better.

**Decision rule.**
- The field **adds day-to-day skill** if its paired squared-error advantage excludes zero against `clim_month` AND
  against the best of the four reanalysis arms (best = lowest held-out RMSE).
- If it beats climatology but not the best reanalysis arm: the thesis says the field is *"comparable to a scaled
  reanalysis at the station on held-out days"*.
- If it does not beat climatology: the thesis says the field adds *no day-to-day skill beyond season* there.
Whatever the outcome, it is reported.

**Caveats fixed in advance.** One station; one held-out period with a 16-month gap before it; reanalysis arms are
point series at Kandy, not 1 km fields; the field was trained on two low-cost sensors that do not enter any baseline.
