# Spec — physics-plan tests 1–3 (seasonal amplitude, stability-conditioned daily cycle, humidity growth), written before scoring

2026-10-26. Exploratory, not registered on OSF. Committed before `scripts/physics_plan_tests_2026_10_26.py` runs. Plan:
`docs/physics_chemistry_plan_2026-10-26.md`. Context: F.152 (seasonal amplitude defect, post hoc), F.143/F.144/F.150.
Seed 20261026 everywhere; bootstrap 4,000 draws. No production change follows from any result here without a separate
decision and one rebuild from the chain head (gotcha #109).

Common data. CEA hourly `data/external/cea/kandy_aqms_hourly.csv`, column `t_local`, PM2.5 `pm2_5`; a CEA day counts if it
has ≥ 18 hourly values. Delivered field: `kandy_decomp_predictions_{y}_additive_v3.parquet` (2019–2023) and
`..._{y}_additive_v3_drv.parquet` (2024–2026), `pm25_q50`, UTC stamps converted to Asia/Colombo; background
`B_background_hourly_{y}_v2.parquet` / `..._v2_drv.parquet`. Cells: CEA 7.2906 N 80.6337 E; NBRO 7.293864 N 80.64136 E
(nearest grid cell). ERA5 drivers from `stage1_v3/inference_grid_{y}_s12451.parquet`.

## Test 1 — seasonal amplitude (confirmation of F.152 on data not used for it)

**Test sets (neither was used to find or fit F.152):** (N) NBRO Kandy daily 2021–2022, digitised from Nirmani 2025
(`data/external/nbro/nirmani2025_kandy_daily_digitised.csv`), at the NBRO cell; (C) CEA days 2024-01-01 → 2026-10-10 at
the CEA cell against the driver-tier field. Levels are not tested (the extension tier is −40 %, F.132): every series,
observed and predicted, is divided by its own mean over the matched days of the same calendar year.

**Arms.** A0 delivered field (daily mean of hourly `pm25_q50`). A1 amplitude damping, frozen from F.152: the field's
calendar-month climatology s_m (monthly mean ÷ annual mean of the field at the CEA cell, CEA input period 2019-01 →
2021-06) and exponent a = 0.375; prediction = A0 × s_m^(a−1). A2 physical, zero fitted parameters: E = field − B (daily
means at the cell); the local increment's calendar-month climatology for that record-year is removed,
E' = E × clip(Ē_year / Ē_month, 0.25, 4); prediction = B + E'. (A2 puts the seasonal cycle in the background only.)

**Primary metric.** Mean over matched days of (pred_norm − obs_norm)² ; paired difference A0 − arm (> 0 = arm better);
95 % interval by resampling calendar months (blocks). Separately for N and C.
**Secondary.** Max/min ratio of the monthly means of the normalised series (arm vs observed).
**Decision.** Adopt A2 if it beats A0 on both N and C with intervals excluding zero. Else adopt A1 if it does. Else keep
production, and F.152 stays a located but unconfirmed defect. Power caveat: N has 24 months, C fewer; a null is weak.

## Test 2 — stability-conditioned daily cycle (plan item 3)

**Data.** CEA hourly, input period 2019-01-01 → 2021-06-30 (fit), held out 2022-10-08 → 2023-08-03 (score). Stability:
Δθ = t925_K − t2m + 0.0098 × 260 (as F.144), per hour; a day's class is its mean Δθ over 00–05 LT, terciles fixed on the
input period. Wind: daily mean 10 m speed, split at the input-period median.
**Target.** Within-day relative shape r_h = PM_h / mean(PM over the day) on CEA days with ≥ 18 h.
**Arms.** S0 24 hour factors (mean r_h by hour, input period) — the F.137 form. S1 factors by hour × stability class (72).
S2 by hour × stability class × wind class (144). Cells with < 20 days fall back to S0.
**Metric.** Held-out mean squared error of r_h, paired by day (S0 − arm), 7-day block bootstrap. Secondary: the same on
days with daily mean > 35 µg/m³ (episodes); night (00–04) / midday (12–14) ratio by class, observed (descriptive physics:
does a stronger ERA5 inversion make the floor's night dirtier or cleaner?).
**Decision.** S1 is supported if its interval excludes zero and its episode-day point estimate is ≥ 0; S2 only if it
beats S1 the same way.

## Test 3 — humidity growth in the low-cost record (plan item 2)

**Data.** FECT Akurana (12451) hourly `pm2.5_cf_1` and sensor humidity, `data/external/purpleair/processed/
fect_kandy_calibrated_hourly.parquet` (qc_flag 0); ambient RH from ERA5-Land t2m/d2m at the s12451 grid point (Magnus,
as F.144); CEA hourly. Days where both FECT and CEA have ≥ 18 h. Fit on 2019-01 → 2021-06, score 2022-10-08 → 2023-08-03.
**Arms.** F0 the production label (`pm25_observed_barkjohn_clim_rh`, constant RH). F1 κ-Köhler on cf_1:
PM_dry = cf_1 / (1 + κ · RH/(100 − RH)), RH capped at 98 %, ambient ERA5 RH; κ fitted on the input period by minimising
the squared error between FECT r_h and CEA r_h (grid 0–1.0 step 0.01). F2 as F1 with the sensor's own humidity.
**Metric.** Held-out mean squared error of r_h against CEA's r_h, paired by day (F0 − F1, F0 − F2), 7-day blocks.
Secondary: FECT night/midday ratio per arm vs CEA's.
**Reading.** The humidity mechanism is supported if F1 (or F2) beats F0 with the interval excluding zero **and** the
fitted κ lies inside the published range for ambient/urban aerosol (checked against Petters & Kreidenweis 2007 before
the reading is written). The sites are 8 km apart, so shape differences have other causes too; a null does not refute
growth. Adoption into the T labels is a separate decision (it needs a rebuild; F.143 shows label changes can hurt).
