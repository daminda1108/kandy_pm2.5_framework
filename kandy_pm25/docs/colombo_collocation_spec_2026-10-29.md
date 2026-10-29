# Spec: the low-cost-sensor correction against a collocated reference monitor in Colombo (2026-10-29)

Committed **before** any scoring. Exploratory (not an OSF registration). Script `scripts/colombo_collocation_check.py`.

## Question
The production training label for T(t) is the Barkjohn correction of PurpleAir `cf_1` with a constant RH of 80 %
(`calibrate_fect.py`: `pm25_observed_barkjohn_clim_rh = 0.524·cf_1 − 0.0852·80 + 5.72`). It has been checked against
CEA only through the Akurana sensor (F.131: −5 %, daily r 0.89), 126 days, and is not collocated. Three things are
open:

1. Is the corrected **level** right in Sri Lankan humidity?
2. Does the label distort the **seasonal swing**? The held-out error is the seasonal amplitude, which was sharpened to
   FECT (F.152–F.155).
3. Does it distort the **night/midday** ratio? Low-cost records show night > midday while CEA shows night < midday,
   with a humidity over-read as the untested candidate (F.150, F.161).

## Data
- **Low-cost:** PurpleAir 29677 "Gregorys_Road", 6.909 N 79.875 E. Raw `data/external/purpleair/raw/29677_*.csv`;
  hourly `cf_1`, A/B channels, sensor RH.
- **Reference A:** OpenAQ location 7802 "Colombo", AirNow, Government Monitor, 6.909445 N 79.875341 E (same
  coordinates).
- **Reference B:** OpenAQ location 8054, US Diplomatic Post Colombo (StateAir), 6.913253 N 79.848684 E, ~3 km west.
- Pulled by `scripts/pull_openaq_colombo_reference.py` → `data/external/openaq/colombo_reference_hourly.csv`.

## Matching and QC
- Hours are aligned in UTC. Local time is UTC+05:30.
- Low-cost hours pass the production QC fault mask (`add_qc_flags`, imported from `calibrate_fect.py`).
- Reference hours: 0 < pm25 < 500, and `coverage_pct` ≥ 75 where reported.
- A day counts if both records have ≥ 18 matched hours. A month counts if it has ≥ 10 such days.

## Step 0: is reference A an independent instrument? (gate)
If reference A agrees with the **raw** PurpleAir `pm2.5_atm` or `cf_1`, or with the Barkjohn output (either RH
variant), at hourly **r > 0.995 with median |difference| < 0.5 µg/m³** on matched hours, then A is a republication of
the same sensor. It is dropped, B is used as the reference, and the 3 km separation is stated beside every result. A
is also dropped if it has fewer than 60 qualifying days. If both are dropped, the check stops here with no result.

## Rules (on the chosen reference; label = production `barkjohn_clim_rh`)
Uncertainty: block bootstrap over **calendar months** (1,000 replicates, seed 0); 95 % percentile intervals.

- **R1 level.** Ratio = mean(label daily means) / mean(reference daily means) over qualifying days.
  - **Confirmed** if the interval lies within [0.90, 1.10].
  - **Biased** if it excludes 1 and lies outside that band.
  - **Inconclusive** otherwise.
- **R2 seasonal swing.** Swing = max/min of the qualifying monthly means pooled by calendar month across years
  (months with < 10 days excluded). Swing ratio = swing(label) / swing(reference). The interval comes from the same
  bootstrap.
  - **Inflates** if the interval lies above 1.10.
  - **Damps** if it lies below 0.90.
  - **No distortion** if it lies within [0.90, 1.10].
  - **Inconclusive** otherwise.
- **R3 night/midday.** Per qualifying day, night = mean of local hours 00–04 and midday = mean of local hours 12–15
  (the F.130 bands). D = median over days of [night/midday (label) − night/midday (reference)].
  - **Night over-read confirmed** if the interval lies above 0.
  - **Under-read** if it lies below 0.
  - **No difference** otherwise.
- **R4 (descriptive, no verdict).** Report the hourly log ratio (label / reference) binned by sensor RH (< 70, 70–85,
  85–95, ≥ 95 %). Report the same three rules for the hourly-RH Barkjohn variant and for the paper's coefficients
  (0.524, −0.0862, 5.75; F.147).

## What follows from each outcome (written in advance)
- **R1 confirmed:** no change. The level is set by β against CEA in any case; R1 only tests whether the label is sound.
- **R1 biased:** no production change, for the same reason (β absorbs it). Record it in the ledger.
- **R2 inflates:** the low-cost label is a candidate cause of the over-large seasonal swing. This strengthens F.155
  (stop sharpening the season to FECT) without changing its registered design.
- **R3 night over-read confirmed:** the low-cost night excess (F.150/F.161) is an instrument effect. The CEA-refitted
  daily cycle (F.137) stands; record it.

## Limits stated now
- One sensor in one coastal city, not the Kandy sensors.
- The sea-breeze climate differs from Kandy's valley.
- The PurpleAir hardware unit may differ from the FECT units.
- The result informs the Kandy label; it does not test it.
