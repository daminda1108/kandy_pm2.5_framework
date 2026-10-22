# Spec — physics-motivated experiments (Plan 1B), written before scoring

2026-10-22. Exploratory, not registered. Committed before `scripts/exp_physics_2026_10_22.py` is run.
Follows the theory tests (spec `f149ea3`, results `data/processed/decomp/theory_tests_2026_10_22.json`).
Calibration window = CEA 2019-01-01 → 2021-06-30 (as β, the daily cycle and the interval). Held-out = CEA days after
2021-06-30 (2022-10 → 2023-11). Daily CEA series and pairing exactly as `kandy_cea_baseline_tournament.py`
(`CAL_END`, `stats`, `anomaly_r`, `block_boot_mean`, seed 20261020).

## Decisions taken before scoring (with reasons)
- **Plan item 2 (valley stability index in the confinement term) is NOT run as a model change.** The confinement
  term shapes the spatial pattern only; F.140 (pattern lifts the station cell 3.8 %, adds nothing) and F.142
  (κ 0–0.45 moves no CEA metric) show the one station cannot score it. It is replaced by diagnostic **S** below and
  recorded as a continuation-programme hypothesis for a multi-site network.
- **Plan item 4 (odd oxygen as a third route to f) is NOT run.** Ox = O3 + NO2 conserves odd oxygen through NO
  titration but carries no PM mass; there is no defensible estimator mapping Ox to a PM2.5 local fraction (the NO2
  tracer route already exists in F.134). Theory test 3 (Ox tracks B more than E) stays as a qualitative background
  check.
- Plan item 3 (humidity-dependent β) is held, as approved.

## W — rain washout on the local increment
Theory test 4: wet days (IMERG ≥ 10 mm) lower CEA by 21 % but the field by 11 %; the background already carries
washout. Arm: at the station cell, daily `cell_W = B + (cell − B) · exp(−Λ · R)`, R = IMERG daily rain (local day,
mm), Λ ≥ 0. This is the increment scaled by a washout factor; it preserves the sign of the increment and so equals the
rebuilt v2 field at that cell; the ε-floor term (mean-zero, ≤ ε0 = 2.907 on ventilated hours) is neglected and its
size reported. Basin-level equivalent: `T_W = B + (T − B)·exp(−ΛR)` (T-lock kept by construction).
- Λ fitted by least squares on calibration-window days (grid 0 … 0.2 mm⁻¹, step 0.001).
- **Adopt** if Λ > 0 AND the held-out paired squared-error advantage over the delivered field (control) has a 95 %
  interval excluding zero. Otherwise report and keep production unchanged.
- Also reported: held-out r, within-month anomaly r, bias %, and the held-out wet − dry anomaly effect for the arm.

## S — which stability measure explains the station's excess (diagnostic, no model change)
Within-hour × month fixed-effects elasticity of log E (E = CEA − B > 1) on: (i) log(1/VI), VI = BLH·max(|u10|, 0.5)
(theory test 1); (ii) the 925 hPa inversion index Δθ = t925 − t2m + 0.0098 · Δz, Δz = 260 m (925 hPa ≈ 760 m asl,
station ≈ 500 m asl); (iii) both. Report slopes, day-block bootstrap intervals (7-day blocks, 2,000 draws, seed
20261022) and within-group R². Reading: if Δθ has a positive, interval-excluding-zero slope and higher R² than
log(1/VI), it is the better stability measure for a future confinement term.

## G — gazette completeness rule for daily CEA means
Recompute the held-out daily metrics of the delivered field (r, within-month r, bias %, RMSE) with CEA daily means
built from the hourly record under the gazette rule (≥ 18 hourly values per local day; Gazette 1562/22, 2008),
against the CEA-served daily file used so far. Reading: any change in r > 0.02 or bias > 2 points is reported as a
sensitivity of the headline numbers.

Every outcome is reported.
