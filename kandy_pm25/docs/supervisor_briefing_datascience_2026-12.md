# Briefing for the data science supervisor — Kandy PM2.5, December 2026

AI reference draft for the author's own preparation. Every number here comes from a result file named in
`docs/root_cause_and_v5_results_2026-12-15.md` (ledger F.172–F.175).

## 1. The work in one paragraph
An hourly PM2.5 estimate for Kandy, 2019–2023. A LightGBM quantile model learns the residual between two low-cost
PurpleAir sensors and a scaled atmospheric-chemistry forecast (GEOS-CF), from reanalysis weather, CAMS reanalysis,
satellite aerosol and NO2 retrievals and calendar terms. The sensors' readings are first corrected with a humidity-aware
regression fitted on a collocated reference monitor in Colombo. The model is checked against the Kandy regulatory
station (CEA), which it never sees. Separately, a 86-city analysis measures what each extra monitoring station is worth
to a daily city estimate.

## 2. What was wrong, and how it was found
After the defence, every step was re-audited with the aim of breaking it. Nine defects came from five process failures:

| process failure | defect | effect |
|---|---|---|
| held-out defined by instrument, not by time | the CEA "held-out" days were training days for a sensor that tracks CEA at r ≈ 0.9 | the headline validation was in-sample |
| post-processing layers added one at a time, each fixing one in-sample number | seasonal sharpening, CEA hour factors, weekly factors, a CEA-fitted level factor | monthly r fell from 0.46 to 0.03; the seasonal swing doubled |
| silent data loss not traced | a quality flag for high humidity was treated as a fault | 65 % of one sensor's hours dropped |
| a written rule not consulted | the label used the sensor's own humidity, which saturates | the label distorts the season ×2.3 |
| surprising results explained, not debugged | a calibration arm fitted on the same stations for every k; old elevations in two input grids | a flat curve read as a finding; one model input wrong in two years |

## 3. Corrected model (V5) and how it was evaluated
- **Changes:** fixed QC (36,568 training hours instead of 19,686); the label correction fitted on the Colombo reference
  with ERA5 humidity; all FECT- and CEA-fitted post-processing removed; one satellite level constant.
- **Protocol:**
  - a written specification, its sha256 recorded before any score;
  - leave-one-year-out with a 14-day buffer;
  - three seeds; month-block bootstrap;
  - level-free paired daily error against baselines;
  - every arm reported.

**Against CEA, 2019–2023, no CEA data used (858 days):**

| | daily r | within-month r | monthly r | seasonal swing (obs 1.92) |
|---|---|---|---|---|
| V5 (3-seed mean) | **0.66** [0.58, 0.73] | **0.63** [0.54, 0.70] | 0.78 | 2.27 |
| CAMS reanalysis | 0.52 [0.41, 0.61] | 0.53 [0.44, 0.61] | 0.46 | 2.15 |
| previous production model | 0.60 | (leaked) | 0.57 | 3.88 |

- **Paired level-free error, V5 minus CAMS:**
  - all days: −0.048 [−0.081, −0.018];
  - 2019 → mid-2021: −0.086;
  - after the station's 2022 restart: +0.015 [−0.020, +0.046], a tie.
- **Baselines (F.176, F.178):** V5 beats its own prior (−0.235), a linear MOS on the same inputs (−0.054 [−0.074, −0.035])
and a zero-parameter CAMS × GEOS-CF blend overall (−0.029 [−0.061, −0.002]); after the restart it only ties the blend
(+0.019 [−0.005, +0.045]).

**Nights (F.177):** a nested hour calibration from the sensor labels (no CEA) takes night/midday from 1.07 to 1.00
(CEA 0.77) and the daily-cycle profile r from 0.63 to 0.74 at no cost. The rest of the gap matches what the Kandy sensors
themselves show against the city-centre site.

**Out-of-time** (trained on data before 2023-12-18, scored 2024-10 → 2025-08):
  - against CAMS: −0.018 [−0.041, +0.003], a tie, only 83 days;
  - against GEOS-CF: better.

**Station-count curve, corrected** (one to eight stations read on the day, no other stations used):
- error falls by −30 %, −46 %, −52 %, −57 %, −60 %, −63 %, −63 %, −65 %;
- used only to recalibrate the free estimate: 11 → 15 %;
- no step at two stations. The design's "two stations" tier was Kandy's sensor count, fixed in code before any result,
  and is now disclosed.

## 4. Questions to expect, and honest answers
1. **Is V5 blind?**
   - No. The audit looked at CEA before V5's specification was written, so V5 is spec-first but not blind.
   - That is why the model is frozen (boosters and constants hashed) and a prospective test on January–June 2027 is
     drafted for registration before 1 January.
2. **Why is the out-of-time result a tie?**
   - It has only 83 days. The station was silent from 2023-08 to 2024-09.
   - Correlations favour V5 (0.82 vs 0.66), but the paired error interval includes 0.
   - The prospective window will have about 120 days.
3. **How many comparisons were made against CEA?**
   - About 40 arms before the audit, which is why none of those numbers is quoted any more.
   - Since the audit: one primary model and four declared sensitivities, all reported.
4. **Seeds and variance:**
   - three seeds; per-seed E1 between −0.047 and −0.049;
   - daily r between 0.655 and 0.659.
5. **Calibration of the intervals:**
   - Split-conformal per local-hour band, from FECT out-of-fold residuals.
   - At CEA it covers 0.80 hourly and 0.95 daily against a nominal 0.90. The CEA station is a different instrument and
     place (covariate shift; a 2026 preprint on African PM2.5 maps reports a similar drop, arXiv 2604.22787, not yet read in full).
6. **Is CEA trustworthy?**
   - Its timing is (peaks at 07 and 18 match; it agrees with a corrected sensor at r 0.85–0.92).
   - Its level is not: it stepped up ×1.16–1.36 at the 2022 restart, and PM10 sticks at 985.
   - So only level-free metrics are used for the verdict.
7. **Why not a deeper model?**
   - The binding constraint is two labelled sensors, not model capacity.
   - Lagged and richer learners were tried earlier (a TFT and a three-learner blend) and did not beat LightGBM out of
     sample.
   - A heavier model can be run on Kaggle, but it would add another forking path before the prospective test.
8. **Is the label correction right?**
   - It fixes shape, not level.
   - The corrected Akurana label reads 1.40× CEA, because the Colombo fit has a 14 µg/m³ intercept that does not
     transfer. Part of the seasonal improvement may be ratio compression.
   - The fix is an errors-in-variables fit tested on several collocated pairs (alternative D7).
9. **Is CEA's 2022 step an instrument fault?**
   - Not shown. The independent Akurana sensor steps with CEA (Akurana/CEA flat, 0.95 → 1.00), while all the gridded
     products do not.
   - It may be a real 2022–23 rise.
10. **Does the 1 km map mean anything?**
   - The within-city pattern is not identifiable from two sensors (six independent tests).
   - The map is a stated prior, and the independent information is basin-scale and hourly.

## 5. Open, and stated as open
- Nights: 1.00 with the hour calibration, against 0.77 at CEA (a site difference, probably).
- The label's level does not transfer (1.40× CEA at Akurana).
- After the restart V5 is no better than a trivial blend of free products.
- The scored series is an Akurana emulator: two sensors cannot give the model any spatial information.
- V5 is worse than the old model against the NBRO record digitised from a figure (r 0.30 vs 0.39).
- The level is only a bracket: 15.5–19.1 µg/m³ for the 2019–23 basin mean.
- The background, local fraction and spatial pattern are not yet rebuilt on V5.
- The public webapp and the release repository still show the pre-audit model.
- The thesis errata are listed in `docs/thesis_errata_2026-12-15.md`.

## 6. Plan to March 2027
0. Read `docs/outside_review_and_alternatives_2026-12-15.md` (an independent hostile review, with eight alternative
   workflows that keep the question).
1. Lodge the revised prospective registration (author reads first; choose V5 or V6-H) → before 2027-01-01.
2. Write the Kandy paper around V5, the audit and the station-count result. Cite and position Bajgain et al. 2026
   (*ACS ES&T Air*), the closest competitor on how many sensors a city needs.
3. Data, in the night window:
   - CAMS EAC4 Sep–Dec 2025 and GEOS-CF v2, to extend the out-of-time test;
   - NBRO raw hourly records, by request.
4. Before any production change: fix the nights; rebuild the background on V5; propagate to the webapp and the release.
