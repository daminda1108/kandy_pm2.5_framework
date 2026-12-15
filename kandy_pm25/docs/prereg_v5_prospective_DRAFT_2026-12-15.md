# DRAFT pre-registration — prospective test of the frozen V5 Kandy PM2.5 anchor, 2027

**Status: DRAFT, not lodged.** The author reads and edits it before lodging on OSF. It must be lodged **before
2027-01-01 00:00 Sri Lanka time**, because the test window starts then. AI reference text; the author rewrites.

## 1. Question
Does a frozen hourly PM2.5 model for Kandy, built from two low-cost sensors and free global inputs, track the Kandy
regulatory station's day-to-day variation better than the strongest free product (CAMS EAC4 reanalysis) on days that
did not exist when the model was frozen?

## 2. What is frozen (before lodging)
- **[Author decision before lodging: V5 (below) or V6-H, which is V5 plus the nested hour calibration from the labels
  (F.177: night/midday 1.00 vs 1.07, no loss of day-to-day skill). Choosing V6-H is a post-hoc choice among declared
  arms and must be disclosed. If V6-H is chosen, re-freeze with `v5_freeze.py` extended by the hour factors.]**
- **Model:** V5 temporal anchor, manifest `kandy_pm25/data/processed/experiments/v5_audit_2026-12-15/frozen/MANIFEST.json`
  (frozen 2026-12-15 12:33 +05:30). Nine LightGBM boosters (q05/q50/q95 × seeds 1–3) with sha256s; the level constant
  C8 = 0.828731; the conformal k per local-hour band (night 1.93, morning 1.67, day 1.72, evening 1.80); the Colombo
  label fit; the feature list; sha256 of every script and input the prediction depends on.
- **The manifest's own sha256 goes into this registration** at lodging: `[to fill: sha256 of MANIFEST.json]`.
- **Specs:** `docs/spec_v5_corrected_rebuild_2026-12-15.md` (sha `298764b7…`) and addendum A1 (sha `de85077d…`).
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
- **Primary:** mean over valid days of the paired level-free daily error, V5 minus the CAMS × GEOS-CF blend, where error is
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
- **Expected, declared now** (from 2019–2025, already seen):
  - 2019–2021: V5 better than CAMS, −0.086 [−0.123, −0.055], three-seed mean.
  - After the October 2022 restart: tie, +0.015 [−0.020, +0.046].
  - Out-of-time 2024-10 → 2025-08: tie on 83 days, −0.018 [−0.041, +0.003]; better than GEOS-CF, −0.066 [−0.109, −0.028].
  - Against the CAMS × GEOS-CF blend: −0.056 [−0.087, −0.029] in 2019–21 and +0.019 [−0.005, +0.045] after the restart.
  - Nights too high, 1.07 against 0.77 observed (1.00 with the hour calibration, V6-H).
  - Hourly coverage 0.80 against a nominal 0.90.
  - The most likely primary outcome is therefore a **tie**. The registration exists so that whatever it shows can be
    quoted without the forking-path problem documented in `docs/skeptical_audit_2026-12-15.md`.

## 6. What will be reported
Every endpoint, whatever it shows, in the Kandy paper or an addendum to it, with this registration's DOI. No variant
model is scored on the window. Exploratory analyses are labelled as such.

## 7. Power
With 83 days in 5 months the out-of-time interval was ±0.022 wide. With 120 days in 6 months it is expected to be about
±0.017. That resolves differences of the size seen in 2019–2021 (−0.086), but not the post-restart difference (+0.015).
