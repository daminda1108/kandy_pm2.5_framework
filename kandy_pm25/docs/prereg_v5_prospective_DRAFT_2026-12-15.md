# DRAFT pre-registration — prospective test of the frozen V6-H Kandy PM2.5 anchor (V5 + hour calibration), 2027

**Risk found 2026-12-15 (F.180): the CEA Kandy feed, this test's truth, has been silent since 2026-11-30.** Before
lodging, confirm with the CEA that the station will report in 2027; the data-sufficiency rule (≥ 60 days, extendable
to 2027-12-31) then decides.

**Redesign r2 (2026-12-15, after the outside review F.179).** Primary endpoint now within-month; intervals cluster-t
over months; relative non-inferiority margin; window 12 months; V6-H's own claim (nights) gets its own confirmatory
endpoint. **Model decided 2026-12-16 by the author: option (a), V6-H.** Every statistic is computed by the frozen
scorer `scripts/prospective_2027_score.py` (sha256 `7f83d528754345ec93d4dff936d36b6bb180f069fbd32ed55e35898bf9bf52f3`); its `--parity` mode produced the expected values in §5 from
2019–2023, and its `--score` mode refuses to run until `frozen_v6h/REGISTERED.json` (holding this registration's DOI)
exists.

**Status: DRAFT, not lodged.** The author reads and edits it before lodging on OSF. It must be lodged **before
2027-01-01 00:00 Sri Lanka time**, because the test window starts then. AI reference text; the author rewrites.

## 1. Question
Does a frozen hourly PM2.5 model for Kandy, built from two low-cost sensors and free global inputs, track the Kandy
regulatory station's **day-to-day variation within months** at least as well as a zero-parameter blend of free products
(CAMS EAC4 × GEOS-CF, §5), and does its hour calibration bring the **daily cycle** closer to the station's than the
uncalibrated model, on days that did not exist when the model was frozen?

## 2. What is frozen (before lodging)
- **Model: V6-H** = the V5 temporal anchor times a fixed hour-of-day factor. Manifest
  `kandy_pm25/data/processed/experiments/v5_audit_2026-12-15/frozen_v6h/MANIFEST.json`
  (revision r2, sha256 `eb00307345d3c86f0aee83ad90282d2dde6e05099371b9d2cbc5caca9f67ef33`, frozen 2026-12-15; r1 superseded before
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
- **Comparator model for D1:** V5 (`frozen/MANIFEST.json`), the same boosters without the hour factors.
- Nothing about the model may change after lodging. A bug that stops the model running is fixed only if the fix leaves
  every 2019–2025 prediction unchanged (max |Δ| < 1e-9); otherwise the test is reported as failed to run.

## 3. Window and truth
- **Window:** 2027-01-01 00:00 → 2027-12-31 23:00 Sri Lanka time (local time; 365 days; a full seasonal cycle, since
  six months is half of one).
- **Truth:** CEA Kandy AAQMS hourly PM2.5, the AirShare live feed (`aq.cea.lk`), which is stamped in local time (gotcha
  #106). It is pulled inside the night window with `pull_cea_kandy_aqms.py` at least monthly. Values ≤ 0 are dropped,
  and so are values repeated for 6 or more consecutive hours (stuck readings). A day counts if it has ≥ 18 valid hours.
- **Minimum data:** at least 120 valid days in at least 8 calendar months (a month counts with ≥ 8 valid days). If
  fewer, the window extends month by month to 2028-06-30 at the latest; otherwise the test is reported as not scorable.
  The feed was silent from 2026-11-30 when this was drafted (F.180), so this rule may bind.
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
- **CAMS EAC4:** the 2027 rows are taken from the first ADS release that covers the window (for a 12-month window expected mid to late
  2028: twice-yearly updates, 4–6 months delay). The scoring date is the date that release appears. If EAC4 does not
  cover the window by 2028-12-31, the primary endpoint is replaced by the secondary (vs GEOS-CF), and this is reported.
- Each input file is hashed when it is pulled; the hashes are reported.

## 5. Endpoints
- **Comparators.** Raw CAMS is a weak bar (F.178): a zero-parameter blend, the geometric mean of mean-normalised CAMS
  and GEOS-CF, ties V5 after the 2022 restart. The primary comparator is therefore this blend.
- **Primary (P1): within-month error.** For each valid day, e = (a_model − a_obs)², where a = log(daily mean) minus
  the mean of log(daily mean) over that calendar month (so neither the level nor the seasonal cycle counts). The
  statistic is the mean over valid days of e(V6-H) − e(blend). **Interval:** 95 % cluster-robust t interval with months
  as clusters (G − 1 degrees of freedom); a 4,000-draw month-block bootstrap is reported beside it, not used for the
  verdict (it is anti-conservative at ≤ 12 clusters).
- **Margin (relative).** Δ = 0.10 × the blend's own mean within-month error on the window. Decision quantity: a model
  that tracks day-to-day variation more than 10 % worse than a free, zero-parameter product is not worth running for
  that purpose. **Better** if the upper bound < 0; **non-inferior** if the upper bound < Δ; **worse** if the lower
  bound > Δ; **inconclusive** otherwise.
- **Confirmatory diurnal endpoint (D1).** Per month, the mean diurnal profile (local hours, valid days
  only) is normalised to mean 1 for model and station; profile error = mean over 24 hours of (log model − log obs)².
  Statistic: mean over months of profile error(V6-H) − profile error(V5); cluster-t over months. **Supported** if the
  upper bound < 0. Night (00–04) / midday (12–15) ratio reported beside it.
- **Holm** correction over P1 and D1 (two confirmatory tests).
- **Secondary, near-real-time variant (scorable by March 2027).** The same frozen model with `cams_pm25_raw` taken from
  the CAMS global composition *forecast analysis* (published daily). Window 2027-01-01 → 2027-02-28. It is scored
  against CEA and against the blend built from the same forecast product. This is reported as a distribution-shifted
  variant, not as the primary.
- **Secondary (each reported with an interval, no correction, no verdict):**
  - the old primary (paired level-free daily error over the window) against the blend, raw CAMS, GEOS-CF;
  - the same within-month error against raw CAMS, against GEOS-CF (bridged v2) and against a CEA climatology (2026 month means, the last full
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
  - Against the CAMS × GEOS-CF blend (old level-free primary): −0.056 [−0.087, −0.029] in 2019–21 and +0.019
    [−0.005, +0.045] after the restart.
  - **Primary P1 (scorer `--parity`, registered truth rules):** 2019–21 −0.0131 [−0.029, +0.003], 27 counting
    months, margin 0.011 → *non-inferior*; after the restart +0.0058 [−0.011, +0.023], 10 months, margin 0.012 →
    *inconclusive*; 2019–23 −0.0075 [−0.020, +0.005] → *non-inferior*. Stamps are floored to the hour before the
    stuck-reading rule; no stuck runs exist in 2019–23. V5 differs from V6-H by < 0.001 on P1.
  - **D1 (V6-H − V5 profile error):** 2019–21 −0.0125 [−0.016, −0.009]; after the restart −0.0105 [−0.014, −0.007];
    *supported* in every window. Night/midday: truth 0.77 / 0.72, V6-H 0.96 / 0.99, V5 1.03 / 1.04. **This is in-sample
    for the choice of V6-H** (the arm was picked on these data), so 2027 is its first real test.
  - Hourly coverage 0.80 against a nominal 0.90.
  - The most likely primary outcome is therefore **inconclusive** (non-inferior only if V6-H is truly ≥ ~0.004 better
    than the blend within months), not better. The registration exists so that whatever it shows can be
    quoted without the forking-path problem documented in `docs/root_cause_and_v5_results_2026-12-15.md`.

## 6. What will be reported
Every endpoint, whatever it shows, in the Kandy paper or an addendum to it, with this registration's DOI. No variant
model is scored on the window. Exploratory analyses are labelled as such.

## 7. Power
After the restart, 11 months gave a cluster standard error of 0.0074 (half-width 0.016 at 10 df). Twelve months give
about 0.0071 (half-width ≈ 0.016). Against a margin of ≈ 0.012 the test can declare non-inferiority only if the true
difference is below about −0.004, and can declare "worse" only if it is above about +0.028. It resolves differences of
the 2019–21 size against raw CAMS (−0.086 level-free), not the within-month differences seen against the blend. This
is stated now so that an inconclusive result is not read as a failure of the design.

## Pre-lodging amendment r3 (2026-12-17, from `docs/audit_2026-12-16/review_v6h_2027_model.md`)

- **F1 (fatal) fixed.** The frozen manifest carried hour factors rounded to 6 decimals, so a rebuild missed the
  reference predictions by ~3e-5, against the 1e-9 bug rule. Manifest r3 (`scripts/v6h_freeze_r3.py`) adds
  full-precision factors and the sha256 of the three out-of-fold files they come from. A rebuild from the manifest now
  reproduces the reference predictions exactly (max |diff| 0.0). r2 is kept as `MANIFEST_r2.json`. New manifest sha256
  eb003073…; no model output changed.
- **F2 (fatal) fixed.** The scorer now returns `NOT SCORABLE` when the minimum-data rule fails (≥ 120 valid days in
  ≥ 8 months), instead of a verdict. New scorer sha256 7f83d528…; parity verdicts on 2019–23 are unchanged.
- **Still open before lodging** (majors M1–M8):
  - the GEOS-CF v1→v2 bridge (fit and freeze it on the overlap; verify the v2 band name);
  - rules for dead-satellite inputs;
  - α and decision-rule wording;
  - the comparator series built inside frozen code, and a tz-aware input guard;
  - the CEA pull overwrite;
  - a phase check;
  - the minimum-data reality: the feed's last 12 months give only 7 counting months.
