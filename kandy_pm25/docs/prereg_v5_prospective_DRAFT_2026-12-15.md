# DRAFT pre-registration — prospective test of the frozen V6-H Kandy PM2.5 anchor (V5 + hour calibration), 2027

**Risk found 2026-12-15 (F.180): the CEA Kandy feed, this test's truth, has been silent since 2026-11-30.** Before
lodging, confirm with the CEA that the station will report in 2027; the data-sufficiency rule (≥ 60 days, extendable
to 2027-12-31) then decides.

**Status: DRAFT, not lodged.** The author reads and edits it before lodging on OSF. It must be lodged **before
2027-01-01 00:00 Sri Lanka time**, because the test window starts then. AI reference text; the author rewrites.

## 1. Question
Does a frozen hourly PM2.5 model for Kandy, built from two low-cost sensors and free global inputs, track the Kandy
regulatory station's day-to-day variation better than free products (primary comparator: a zero-parameter CAMS EAC4 × GEOS-CF
blend, §5) on days that did not exist when the model was frozen?

## 2. What is frozen (before lodging)
- **Model: V6-H** = the V5 temporal anchor times a fixed hour-of-day factor. Manifest
  `kandy_pm25/data/processed/experiments/v5_audit_2026-12-15/frozen_v6h/MANIFEST.json`
  (revision r2, sha256 `13557c2f809ad72ccee08d5c897b32d44139c5c09a99790f44fc09ed018181a7`, frozen 2026-12-15; r1 superseded before
  use, DEVIATIONS D3; reference predictions 2019–2025 stored with sha `17ba42fe…` for the bug rule). It points to the V5
  manifest `frozen/MANIFEST.json` (frozen 12:33 +05:30: nine LightGBM boosters q05/q50/q95 x seeds 1-3 with sha256s, the
  level constant C8 = 0.828731, the Colombo label fit, the feature list) and records its sha256. It adds 24 hour factors
  (0.947 at 03 LT to 1.038 at 18 LT), fitted from the out-of-fold FECT predictions against the sensor labels (no CEA),
  and conformal k refitted after them (night 1.96, morning 1.65, day 1.70, evening 1.80).
- **Disclosure.** V6-H was chosen after scoring. On 2019-23 CEA data, three declared night-fix arms were compared
  (spec `docs/spec_v6_nights_2026-12-15.md`, written before scoring). The registered primary arm, V6, failed its skill
  rule. V6-H passed both rules: night/midday 1.00 vs V5 1.07 (CEA 0.77), and paired error vs V5 -0.0003
  [-0.0006, +0.0001]. That choice used CEA data, which is why this prospective test exists.
- **Specs:** `docs/spec_v5_corrected_rebuild_2026-12-15.md` (sha `298764b7…`), addendum A1 (sha `de85077d…`), addendum
  A2 baselines (sha `79cb7969…`, source of the blend comparator) and the night spec (sha `3c71a09a…`).
- Nothing about the model may change after lodging. A bug that stops the model running is fixed only if the fix leaves
  every 2019–2025 prediction unchanged (max |Δ| < 1e-9); otherwise the test is reported as failed to run.

## 3. Window and truth
- **Window:** 2027-01-01 00:00 → 2027-06-30 23:00 Sri Lanka time (local time; 181 days).
- **Truth:** CEA Kandy AAQMS hourly PM2.5, the AirShare live feed (`aq.cea.lk`), which is stamped in local time (gotcha
  #106). It is pulled inside the night window with `pull_cea_kandy_aqms.py` at least monthly. Values ≤ 0 are dropped,
  and so are values repeated for 6 or more consecutive hours (stuck readings). A day counts if it has ≥ 18 valid hours.
- **Minimum data:** at least 60 valid days in at least 4 calendar months. If fewer, the window extends month by month,
  to 2027-12-31 at the latest. If the minimum is still not reached, the test is reported as not scorable.
- **Known caveat, declared now:** the station's absolute level is unverified (post-2022 step ×1.36 against satellite;
  an examiner judged the record unreliable). The primary endpoint is therefore **level-free**, and timing is the only
  property of the station relied on. CEA's academic-use conditions apply (agreement pending).

## 4. Inputs for 2027 (rules fixed now)
- MAIAC: MODIS Terra/Aqua are near end of mission. If MAIAC is unavailable for 2027 its features enter as missing
  (NaN; the learner was trained with ~85 % missing); this is checked and reported before scoring.
- ERA5 / ERA5-Land hourly, TROPOMI NO2, MAIAC AOD: same products and builders as training
  (`build_dataset_v3_hourly.build(inference_grid=…)`); NaN handling as in training.
- **GEOS-CF:** v1 ended in 2025–26, and 2027 exists only in **v2** (from 2025-08-04). Bridge rule: a variance-preserving quantile
  mapping (v2 quantiles → v1 quantiles, 1 % steps, linear between them) fitted on the Kandy pixel over the overlap 2025-08-04 → the last v1 hour, applied to v2 before it
  enters `c_prior_anchored` and the GEOS-CF features. The map is fitted on 2025 only and recorded before any 2027 CEA
  value is pulled. If the overlap is shorter than 60 days, the map is a ratio of means instead. The effect of the bridge on 2025-08 →
  2025-12 predictions (bridged v2 vs v1) is reported.
- **CAMS EAC4:** the 2027 rows are taken from the first ADS release that covers the window (expected late 2027 to early
  2028: twice-yearly updates, 4–6 months delay). The scoring date is the date that release appears. If EAC4 does not
  cover the window by 2028-06-30, the primary endpoint is replaced by the secondary (vs GEOS-CF), and this is reported.
- Each input file is hashed when it is pulled; the hashes are reported.

## 5. Endpoints
- **Comparators.** Raw CAMS is a weak bar (F.178): a zero-parameter blend, the geometric mean of mean-normalised CAMS
  and GEOS-CF, ties V5 after the 2022 restart. The primary comparator is therefore this blend.
- **Smallest effect of interest:** 0.02 in paired level-free error (about the 2019–2025 post-restart interval width).
- **Primary:** mean over valid days of the paired level-free daily error, V6-H minus the CAMS × GEOS-CF blend, where error is
  (log x/x̄ − log o/ō)² and x̄, ō are window means. 95 % interval from 4,000 month-block bootstrap draws.
  **Better** if the upper bound is below 0; **non-inferior** if the upper bound is below +0.02; **worse** if the lower
  bound is above 0; **inconclusive** otherwise.
- **Secondary, near-real-time variant (scorable by March 2027).** The same frozen model with `cams_pm25_raw` taken from
  the CAMS global composition *forecast analysis* (published daily). Window 2027-01-01 → 2027-02-28. It is scored
  against CEA and against the blend built from the same forecast product. This is reported as a distribution-shifted
  variant, not as the primary.
- **Secondary (each reported with an interval, no correction, no verdict):**
  - the same paired error against raw CAMS, against GEOS-CF (bridged v2) and against a CEA climatology (2026 month means, the last full
    year available when the window starts);
  - daily r, within-month r, monthly r;
  - seasonal swing against the observed swing;
  - level ratio, descriptive only;
  - diurnal profile r and the night (00–04) to midday (12–15) ratio;
  - hourly and daily coverage of the 90 % interval.
- **Expected, declared now** (from 2019–2025, already seen). The figures are V5's; V6-H's day-to-day errors differ from
  V5's by at most 0.0003:
  - 2019–2021: V5 better than CAMS, −0.086 [−0.123, −0.055], three-seed mean.
  - After the October 2022 restart: tie, +0.015 [−0.020, +0.046].
  - Out-of-time 2024-10 → 2025-08: tie on 83 days, −0.018 [−0.041, +0.003]; better than GEOS-CF, −0.066 [−0.109, −0.028].
  - Against the CAMS × GEOS-CF blend: −0.056 [−0.087, −0.029] in 2019–21 and +0.019 [−0.005, +0.045] after the restart.
  - Nights: V6-H 1.00 against 0.77 observed (V5 1.07).
  - Hourly coverage 0.80 against a nominal 0.90.
  - The most likely primary outcome is therefore **non-inferior** or **inconclusive**, not better. The registration exists so that whatever it shows can be
    quoted without the forking-path problem documented in `docs/root_cause_and_v5_results_2026-12-15.md`.

## 6. What will be reported
Every endpoint, whatever it shows, in the Kandy paper or an addendum to it, with this registration's DOI. No variant
model is scored on the window. Exploratory analyses are labelled as such.

## 7. Power
With 83 days in 5 months the out-of-time interval was ±0.022 wide. With 120 days in 6 months it is expected to be about
±0.017. That resolves differences of the size seen in 2019–2021 (−0.086), but not the post-restart difference (+0.015).
