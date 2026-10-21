# Spec — physical-theory tests of the Kandy model (ENS4222 enrichment), written before scoring

2026-10-22. Exploratory, not registered. Committed before `scripts/theory_tests_2026_10_22.py` is run.
Theory source: ENS4222 study notes (Parts 1, 3–9); textbook sources Seinfeld & Pandis (2016), Jacob (1999).

**Data (all local).** CEA Kandy AAQMS hourly, `t_local`, sets set1 (2019-01 → 2021-06) and set2 (2022-10 → 2023-11)
only (the 2019–2023 years the field covers; the live feed's gas cycles are weak, gotcha #106). Delivered background
`B_background_hourly_{y}_v2.parquet` (daily-flat), field `kandy_decomp_predictions_{y}_additive_v3.parquet` at the
station cell, anchor `T_kandy_hourly_{y}.parquet`. Drivers (ERA5 BLH, u10, v10, RH from t2m/d2m, MAIAC AOD) from
`inference_grid_{y}_s12451.parquet`. Rain: GPM IMERG `data/external/tier_c/gpm_imerg/gpm_imerg_{y}.csv` (30-min rates,
hourly mm = mean of the two rates, gotcha #63). EDGAR v8.1 PM2.5 (2019, 2022; TOTALS, TRO, RCO) for test 2.
Station 7.2906 N, 80.6337 E. Local excess at the station `E = PM_CEA − B`.

Caveat fixed in advance for all tests: B's level uses β fitted on CEA set1, so E is not independent of CEA in level;
every test below is about **shape, ratio or elasticity**, which β does not touch. ERA5 is a ~31 km product; its
nocturnal BLH does not resolve the valley's surface inversion.

## Test 1 — ventilation vs emission timing (the night tension)
Box theory (C_excess = Q/(u·H·W)) predicts the excess scales as 1/VI, VI = BLH·max(|u10|, 0.5).
- (a) **Pure-ventilation prediction:** night/midday ratio of E if Q were constant = mean(1/VI) over 00–04 LT ÷ over
  12–15 LT. Compare with observed E ratio over the same hours (set1+set2).
- (b) **Implied emission ratio** e_night/e_midday = (E ratio) × (VI_night/VI_midday); compare with the shipped e(t)
  profile (`emission_profile.e_at`).
- (c) **Within-hour elasticity:** pooled OLS of log E on log(1/VI) with hour-of-day × month fixed effects (removes
  emission timing), hours with E > 1 µg/m³. Box prediction a = 1. Interval: moving-block bootstrap by day
  (7-day blocks, 2,000 draws, seed 20261022). Separately for day (08–17) and night (20–05).
- **Reading:** a > 0 excluding 0 = ventilation acts on the excess; a ≪ 1 at night = ERA5 night BLH does not describe
  the layer the station sits in. The night minimum is "explained by emission timing" if (b) lies within a factor 2
  of the shipped e(t) ratio.

## Test 2 — box-model emission closure
Q_implied (g/s) = mean over daytime hours 10–16 LT of E·VI·W, W = 15 km (the domain), using the field's basin
excess `T − B` (basin mean, not the station). Compare with EDGAR PM2.5 TOTALS summed over the 15 × 15 km domain
(area-weighted 0.1° cells), 2019 and 2022. Also EDGAR TRO+RCO share.
- **Reading, fixed now:** ratio Q_implied/EDGAR within [1/3, 3] = consistent; > 3 = the excess holds more mass
  than primary emissions explain (secondary formation, an inventory gap, or recirculation the box omits); < 1/3 =
  inconsistent in the other direction. Secondary mass makes ratio > 1 expected.

## Test 3 — odd oxygen at the station
Ox = O3 + NO2 in the reported unit (unknown; O3 and NO2 molar masses differ by 4 %, so a mass sum is conserved to
± 4 % either way). Diurnal means by hour (set1, set2 separately).
- (a) **Titration signature:** O3 minimum coincides with the PM/NO2 rush peaks (07, 18–20 LT) while Ox varies less
  than O3 (CV of the diurnal Ox profile < CV of O3).
- (b) **Ox as a regional indicator:** daily Pearson r of Ox with B and with E (pairs of days with ≥ 18 h, the gazette
  completeness rule). Prediction: r(Ox, B) > r(Ox, E). Difference interval by day-block bootstrap.

## Test 4 — wet removal
Daily (local) CEA PM2.5 and field at the station cell; IMERG daily rain over the Kandy box. Anomaly = value ÷ its
centred 31-day rolling median. Rain classes: dry < 0.5 mm, wet ≥ 10 mm. Effect = median anomaly wet − dry, for CEA,
field and B; interval by bootstrap over days, stratified by month.
- **Reading:** if CEA's wet-day reduction is larger than the field's and the paired difference (CEA − field
  anomaly on wet days) excludes 0, the model misses wet removal → precipitation is a candidate driver (contradicts
  F.112's null for the ladder, which is a different estimator).

## Test 5 — AOD → PM physics at the station
On MAIAC overpass days with CEA daily data: η = PM_CEA / AOD. Theory (AOD ≈ α·f(RH)·PM·H) predicts
log η = c − log H − γ·log(1/(1 − RH)), with H = daytime-mean BLH and RH = daytime mean.
OLS of log η on log BLH and log(1/(1−RH)), bootstrap by day.
- **Reading:** slope on log BLH near −1 = column-to-surface scaling behaves as the box predicts; a near-zero slope =
  the satellite level carries no usable BLH information at Kandy. Context for β = 0.80 (no claim that it explains β).

## Test 6 — unit audit and standards
- (a) E2 tracer route (F.134): show analytically and numerically that f_E2 is invariant to rescaling the tracer
  (×1.15, the µg/m³ ↔ ppb factor for CO).
- (b) Sri Lankan standard (Gazette 1562/22, 2008: PM2.5 annual 25, 24-h 50 µg/m³; 24-h mean needs ≥ 18 hourly
  values) and WHO 2021 (5, 15): exceedance days and annual means at CEA (set1, set2) and the field at the cell.

## Test 7 — two time scales
Lag at which the autocorrelation of hourly E falls below 1/e, against the same for daily B (in days). Prediction
from lifetimes: E decorrelates within hours (flushing time L/u = 15 km / u), B over days (PM2.5 lifetime days–week).
Report the median flushing time L/u by day and night.

Every outcome is reported, including those that contradict the model.
