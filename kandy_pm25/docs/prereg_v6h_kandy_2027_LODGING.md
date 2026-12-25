# Pre-registration: prospective test of the frozen V6-H Kandy PM2.5 anchor (V5 + hour calibration), 2027

**Truth source at lodging.** The CEA Kandy feed, this test's truth, was silent from 2026-11-30 (checked 2026-12-15,
F.180). It resumed on 2026-12-18: a check of aq.cea.lk on 2026-12-24 (Sri Lanka time) found hourly PM2.5 from
2026-12-18 and 23–24 hours a day on 2026-12-19 → 2026-12-23. Whether the station will report through 2027 was not
confirmed with the CEA before lodging. The data-sufficiency rule (§3: ≥ 120
valid days in ≥ 8 counting months, extended month by month to 2028-06-30 at the latest) decides; a feed that stays
silent gives the declared outcome NOT SCORABLE.

**Redesign r2 (2026-12-15, after the outside review F.179).** Primary endpoint now within-month; intervals cluster-t
over months; relative non-inferiority margin; window 12 months; V6-H's own claim (nights) gets its own confirmatory
endpoint. **Model decided 2026-12-16 by the author: option (a), V6-H.** Every statistic is computed by the frozen
scorer `scripts/prospective_2027_score.py` (sha256 `e3527da27aafa082db74af28366397b629868b0db89519e2c524d624e6ed94ff`,
revision r4); its `--parity` mode produced the expected values in §5 from 2019–2023, and its `--score` mode refuses to
run until `frozen_v6h/REGISTERED.json` (holding this registration's DOI) exists. The 2027 model series and comparator
inputs are produced only by the frozen operational predictor `scripts/v6h_predict.py` (sha256
`66df8fe386b672dbeca145951f498df29549734f9beaded4b93693fd1a7f43b2`), whose sha the scorer checks.

**Status.** Lodged on OSF before 2027-01-01 00:00 Sri Lanka time (2026-12-31 18:30 UTC), when the test window
starts. The text was drafted with AI assistance (Claude, Anthropic) from the project's analysis records and was
reviewed by the author, who is responsible for it. The scripts and specifications it hashes are attached to this
registration and are in the public repository `daminda1108/kandy_pm2.5_framework`.

## 1. Question
Does a frozen hourly PM2.5 model for Kandy, built from two low-cost sensors and free global inputs, track the Kandy
regulatory station's **day-to-day variation within months** at least as well as a zero-parameter blend of free products
(CAMS EAC4 × GEOS-CF, §5), and does its hour calibration bring the **daily cycle** closer to the station's than the
uncalibrated model, on days that did not exist when the model was frozen?

## 2. What is frozen (before lodging)
- **Model: V6-H** = the V5 temporal anchor times a fixed hour-of-day factor. Manifest
  `kandy_pm25/data/processed/experiments/v5_audit_2026-12-15/frozen_v6h/MANIFEST.json`
  (revision r3, sha256 `eb00307345d3c86f0aee83ad90282d2dde6e05099371b9d2cbc5caca9f67ef33`; model frozen 2026-12-15, r3 adds
  the full-precision hour factors on 2026-12-17 without changing any output; r1 superseded before use, DEVIATIONS D3;
  reference predictions 2019–2025 stored with sha `17ba42fe…` for the bug rule). The hour factors used are the
  manifest's `hour_factors_local_full`; the 6-decimal values are descriptive. V5 reference predictions 2019–2025 (the
  D1 comparator) are stored as `reference_predictions_v5_2019_2025.parquet` (sha `d8e8de32…`). Before any 2027
  prediction, `v6h_predict.py` must reproduce both reference files to max |Δ| < 1e-9 (it does: 0.0 and 0.0). The V6-H manifest points to the V5
  manifest `frozen/MANIFEST.json` (frozen 12:33 +05:30: nine LightGBM boosters q05/q50/q95 x seeds 1-3 with sha256s, the
  level constant C8 = 0.828731, the Colombo label fit, the feature list) and records its sha256. It adds 24 hour factors
  (0.947 at 03 LT to 1.038 at 18 LT), fitted from the out-of-fold FECT predictions against the sensor labels (no CEA),
  and conformal k refitted after them (night 1.96, morning 1.65, day 1.70, evening 1.80).
- **Disclosure.** V6-H was chosen after scoring. On 2019-23 CEA data, three declared night-fix arms were compared
  (spec `docs/spec_v6_nights_2026-12-15.md`, written before scoring). The registered primary arm, V6, failed its skill
  rule. V6-H passed both rules: night/midday 1.00 vs V5 1.07 (CEA 0.77), and paired error vs V5 -0.0003
  [-0.0006, +0.0001]. That choice used CEA data, which is why this prospective test exists.
- **Hashes and line endings.** Every sha256 in this registration is of the file's raw bytes. The scripts and specs
  hashed here are in the public repository `daminda1108/kandy_pm2.5_framework` at commit `008fe62` (r4). Their line
  endings are pinned by the repository's `.gitattributes` (CRLF for `scripts/v6h_predict.py`, LF for the others), so
  any checkout reproduces the registered hashes.
- **Specs:** `docs/spec_v5_corrected_rebuild_2026-12-15.md` (sha `298764b7…`), addendum A1 (sha `de85077d…`), addendum
  A2 baselines (sha `79cb7969…`, source of the blend comparator) and the night spec (sha `3c71a09a…`).
- **Comparator model for D1:** V5 (`frozen/MANIFEST.json`), the same boosters without the hour factors.
- Nothing about the model may change after lodging. A bug that stops the model running is fixed only if the fix leaves
  every 2019–2025 prediction unchanged (max |Δ| < 1e-9); otherwise the test is reported as failed to run.

## 3. Window and truth
- **Window:** 2027-01-01 00:00 → 2027-12-31 23:00 Sri Lanka time (local time; 365 days; a full seasonal cycle, since
  six months is half of one), extended month by month to 2028-06-30 at the latest under the sufficiency rule below.
- **Truth:** CEA Kandy AAQMS hourly PM2.5, the AirShare live feed (`aq.cea.lk`), which is stamped in local time (gotcha
  #106). It is pulled inside the night window with `pull_cea_kandy_aqms.py` (sha `ceaa358d…`) at least monthly. Each
  pull re-fetches the last 35 days and every cached empty live-era day, rebuilds the CSV from the whole cache
  (2019-01-01 → the pull date), refuses if any older stored row would be lost or changed, archives the previous CSV and
  logs the new sha256 in `pull_log.jsonl`. A live-feed hour takes precedence over a manual upload of the same hour; the
  manual value is reported separately. Live rows whose identifier (a UTC Unix epoch) is not `created_at` − 5:30 within
  1 h are excluded and counted (47 such rows exist, all on 2025-09-03/04). Stamps are floored to the hour. Values ≤ 0
  are dropped, and so are runs of 6 or more identical values over consecutive valid hours, a gap of up to 2 missing
  hours not breaking the run (stuck readings). A day counts if it has ≥ 18 valid hours. Daily means of the model and of
  every comparator are taken over the same valid hours as the truth's.
- **Phase guard.** The window's PM2.5 diurnal profile (each hour over its day's mean, averaged by local hour) is
  compared with the frozen 2019–2025 reference `frozen_v6h/phase_reference_r4.json` (sha `26c60758…`) by circular
  cross-correlation. A pooled best lag of ≥ 2 h, or any calendar quarter with ≥ 300 valid hours at ≥ 3 h, stops
  scoring until the stamp convention is resolved with the CEA; a quarter at 2 h is flagged. More than 5 % of live rows
  failing the identifier check also stops scoring. On 2019–2023 every quarter has lag 0.
- **Minimum data (sufficiency).** At least 120 valid days in at least 8 counting months (a month counts with ≥ 8 valid
  days). Candidate ends: 2027-12-31, then each month end to 2028-06-30. An end is eligible once the CEA pull and the
  CAMS EAC4 inputs both cover it. The window is 2027-01-01 → the **first** eligible end at which the rule is met; only
  counts of truth decide the end, and no endpoint is computed before it is fixed. While later ends are still to come the
  status is PENDING; if no end up to 2028-06-30 meets the rule, the test is reported as **NOT SCORABLE**, with the
  counts per month and the feed's status, and no verdict. Any later descriptive analysis of the same data is labelled
  exploratory.
- **Expected coverage, declared now.** On the stored record 2024-10 → 2026-10 (25 months), 14 months counted (56 %),
  with about 21 valid days per counting month; the most recent 12 months gave 150 days in **7** counting months, which
  fails the rule. If 2027 behaves like 2024-10 → 2026-10 (months independent, p ≈ 0.56–0.58), the rule is met by
  2027-12-31 with probability ≈ 0.33–0.38 and by 2028-06-30 with ≈ 0.89–0.92. The feed was silent
  from 2026-11-30 and resumed on 2026-12-18 (see the opening note); if it falls silent again and too few days are
  recorded, the outcome is NOT SCORABLE. The most likely path is therefore the extension,
  not a 12-month window. The minimum is set by the cluster-t design (≥ 7 df) and was not changed after these counts.
- **Known caveat, declared now:** the station's absolute level is unverified (post-2022 step ×1.36 against satellite;
  an examiner judged the record unreliable). The primary endpoint is therefore **level-free**, and timing is the only
  property of the station relied on. CEA's academic-use conditions apply (agreement pending).
- **Reliability note (added 2026-12-25; it changes no rule).** A search on that date found no published test showing that
  this station's PM2.5 is wrong, and none confirming its level. Three other instruments in Kandy, none known to be a
  reference monitor, read higher than the station in earlier years; one of them reads about the same under a different
  sensor correction. CEA's annual reports for 2021 and 2022 attribute the closure from mid-2021 to October 2022 to a lack
  of funds for parts and maintenance. The author has seen no calibration records. A constant factor in the station's
  readings cancels in P1 (log values relative to their month) and in D1 (profiles divided by their mean). A constant
  offset, a drift within a month, or a fault that varies with the hour or the weather does not cancel and could change
  either verdict. The level ratio and the interval coverage (secondary) depend directly on the station's level.

## 4. Inputs for 2027 (rules fixed now)
- **Builder.** Every 2027 input comes from the training builder (`build_dataset_v3_hourly.build(inference_grid=…)`)
  run through `v6h_predict.build_operational_grid`, which changes only the GEOS-CF loader (below). The prediction grid
  covers whole UTC years from 2026-01-01 00:00 UTC, so that local 2027-01-01 00:00–05:30 is rescaled with a whole year.
- **Satellite streams (MAIAC: `aod_maiac`, `hours_since_aod_overpass`; TROPOMI: `tropomi_no2_mol_m2`,
  `hours_since_no2_overpass`, `no2_blh_ratio`).** A stream that still reports is used as in training (a staleness counter
  beyond its training maximum, 9,812 h / 383 h, acts as the maximum in a tree). A stream whose Earth Engine collection
  (`MODIS/061/MCD19A2_GRANULES`, `COPERNICUS/S5P/OFFL/L3_NO2`) has ended is set to NaN in value, counter and ratio from
  the day after its last image (date reported). LightGBM sends the NaN counter to 0 (counters had no missing values in
  training) and the NaN value along the learned missing branch. This rule was chosen on 2023-01 → 2025-08, without CEA
  data, as the one that moves the model's within-month daily anomalies least (RMS 0.053 MAIAC / 0.064 TROPOMI / 0.086
  both, against 0.088 / 0.149 / 0.145 for capping the counter at its training maximum). CAMS EAC4 is itself built with
  MODIS AOD assimilation; any change there reaches the model only through `cams_pm25_raw`.
- ERA5 / ERA5-Land hourly: same products and builders as training.
- **GEOS-CF:** v1 (`NASA/GEOS-CF/v1/rpl/tavg1hr`, band `PM25_RH35_GCC`) ends 2026-01-02 11:00 UTC; 2027 exists only in
  **v2** (`NASA/GEOS-CF/v2/ana/tavg1hr`, band `PM25_RH35`, verified on the Earth Engine catalogue 2026-12-17; `v2/fcst`
  has one image per forecast cycle, `v2/rpl` does not exist). On the Kandy cell over the overlap (3,624 h, 2025-08-04
  09:00 → 2026-01-02 11:00 UTC) v2 is 8 % lower and its daily cycle is much flatter (night/midday 2.2 vs 3.5; hourly
  r 0.75). **Bridge (frozen, `frozen_v6h/geoscf_bridge_r4.json`, sha `8a4dcd3d…`):** three candidates declared before
  fitting (global quantile map; log-linear with 24 local-hour intercepts and one slope; quantile map then hour ratio),
  chosen by 2-fold cross-validation over alternating ISO weeks on hourly log RMSE against v1. Chosen: log-linear,
  log v1 = a_h + 0.730 log v2 (CV log RMSE 0.369 vs raw v2 0.427; profile error 0.0010 vs 0.050). The formula
  extrapolates beyond the overlap's range (the March peak lies outside it). v1 is used up to its last hour and bridged
  v2 after it; c_prior and the three derivative features are computed from the spliced series exactly as in training.
  The blend comparator uses the same bridged series. Effect: see the r4 amendment (sensitivity A–C).
- **CAMS EAC4:** the 2027 rows are taken from the first ADS release that covers the window (for a 12-month window expected mid to late
  2028: twice-yearly updates, 4–6 months delay). The scoring date is the date that release appears. If EAC4 does not
  cover the window by 2028-12-31, the primary endpoint is replaced by the secondary (vs GEOS-CF), and this is reported.
  That EAC4 will keep being extended through 2028 has not been verified (review m7); the fallback above covers it.
  Without CAMS the model's level rises 18–25 % (sensitivity C), so the near-real-time variant is a distribution shift.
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
  bound > Δ; **inconclusive** otherwise. (Interval form, descriptive since r4: the Holm-adjusted p values below govern.)
- **Confirmatory diurnal endpoint (D1).** Per month, the mean diurnal profile (local hours, valid days
  only) is normalised to mean 1 for model and station; profile error = mean over 24 hours of (log model − log obs)².
  Statistic: mean over months of profile error(V6-H) − profile error(V5); cluster-t over months. **Supported** if the
  upper bound < 0 (descriptive since r4; the Holm-adjusted p governs). Night (00–04) / midday (12–15) ratio reported beside it.
- **Decision rule (r4).** Family-wise α = 0.05, one-sided. The confirmatory family is {P1 non-inferiority (H0: mean ≥ Δ),
  D1 (H0: mean ≥ 0)}, judged by Holm-adjusted one-sided cluster-t p values; **the p values govern and the intervals
  are descriptive**. P1 superiority (H0: mean ≥ 0) is tested only after non-inferiority, in fixed sequence, at the Holm
  multiplier P1 received (adjusted p = max(adjusted p_NI, m × p_sup)). Verdicts: *better* if that adjusted p < 0.05;
  *non-inferior* if the adjusted p_NI < 0.05; *worse* (descriptive) if m × p(H0: mean ≤ Δ) < 0.05; otherwise
  *inconclusive*. D1 *supported* if its adjusted p < 0.05. A NOT SCORABLE or PHASE CHECK FAILED status overrides every
  verdict. On 2019–2023 the p-value and interval verdicts agree in every window.
- **Margin estimated on the same data (review m5), kept and justified.** Δ is 10 % of the blend's mean error on the
  window; its sampling error (≈ 10 % of Δ, about ±0.001) is small next to the P1 interval half-width (≈ 0.016) and is
  not propagated. The 2019–2023 values (0.0106–0.0122) are quoted so that a 2027 Δ far outside them is visible.
- **D1's prior, stated (review m1).** In 2019–2023 V6-H's profile error is below V5's in 37 of 37 months (in-sample:
  the hour factors were chosen on these data). D1 is supported whenever the station's nights stay below V5's; it is a
  weak test of the hour calibration, and is reported as such.
- **Exploratory, near-real-time variant (not confirmatory).** The same frozen model with `cams_pm25_raw` taken from
  the CAMS global composition *forecast analysis* (published daily). Window 2027-01-01 → 2027-02-28. Neither the frozen
  predictor nor the frozen scorer builds this input, so the code that does will be written after lodging. It is
  therefore labelled **exploratory**: it carries no verdict, is not part of the confirmatory family, and is reported as
  a distribution-shifted variant, with the code that produced it.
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
  - **Primary P1 (scorer r4 `--parity`, registered truth rules, matched hours):** 2019–21 −0.0109 [−0.026, +0.004],
    27 counting months, margin 0.0106, Holm-adjusted p_NI 0.004 → *non-inferior*; after the restart +0.0055
    [−0.011, +0.022], 10 months, margin 0.0122, p_NI 0.19 → *inconclusive*; 2019–23 −0.0061 [−0.018, +0.006], 37
    months, p_NI 0.003 → *non-inferior*. (Before r4, with 24-hour model and blend daily means: −0.0131 / +0.0058 /
    −0.0076; the shift is the matched-hours rule, the verdicts are unchanged.) Stamps are floored to the hour before
    the stuck-reading rule; 6 stuck hours exist in 2019–23 under either stuck rule. V5 differs from V6-H by < 0.001 on P1.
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
Under the 2027 input rules the P1 interval is 1.1–2× as wide (sensitivity B and C of the r4 amendment: bridged
v2 has hourly r 0.75 with v1, so the model's within-month anomalies move by an RMS of ≈ 0.21), which lowers this power
further; with the probable extension (§3) the number of counting months, not the window length, sets the power.

## Pre-lodging amendment r3 (2026-12-17, from `docs/audit_2026-12-16/review_v6h_2027_model.md`)

- **F1 (fatal) fixed.** The frozen manifest carried hour factors rounded to 6 decimals, so a rebuild missed the
  reference predictions by ~3e-5, against the 1e-9 bug rule. Manifest r3 (`scripts/v6h_freeze_r3.py`) adds
  full-precision factors and the sha256 of the three out-of-fold files they come from. A rebuild from the manifest now
  reproduces the reference predictions exactly (max |diff| 0.0). r2 is kept as `MANIFEST_r2.json`. New manifest sha256
  eb003073…; no model output changed.
- **F2 (fatal) fixed.** The scorer now returns `NOT SCORABLE` when the minimum-data rule fails (≥ 120 valid days in
  ≥ 8 months), instead of a verdict. New scorer sha256 7f83d528…; parity verdicts on 2019–23 are unchanged.
- **Still open before lodging** (majors M1–M8; all closed by r4 below):
  - the GEOS-CF v1→v2 bridge (fit and freeze it on the overlap; verify the v2 band name);
  - rules for dead-satellite inputs;
  - α and decision-rule wording;
  - the comparator series built inside frozen code, and a tz-aware input guard;
  - the CEA pull overwrite;
  - a phase check;
  - the minimum-data reality: the feed's last 12 months give only 7 counting months.

## Pre-lodging amendment r4 (2026-12-17, closes M1–M8 and the minors of the review)

Nothing about the model changed: boosters, C8, hour factors, conformal k and the reference predictions are untouched
(the operational predictor reproduces both reference files with max |Δ| 0.0). Change log:
`docs/audit_2026-12-16/v6h_prelodging_fixes_r4.md`.

| defect | change |
|---|---|
| **M1** minimum data | §3 rewritten: candidate ends 2027-12-31 then monthly to 2028-06-30; first eligible end that meets ≥ 120 days / ≥ 8 months; PENDING / NOT SCORABLE outcomes and their reporting; expected coverage declared (7 counting months in the last 12; P ≈ 0.35 by 2027-12-31, ≈ 0.9 by 2028-06-30 if the 2024-10 → 2026-10 pattern holds). Header's "≥ 60 days" contradiction removed. Minimum unchanged. Implemented in `choose_end`. |
| **M2** GEOS-CF bridge | v2 collection and band verified on Earth Engine (`NASA/GEOS-CF/v2/ana/tavg1hr`, `PM25_RH35`). Kandy-cell v1 and v2 pulled over the overlap (`scripts/v6h_geoscf_bridge_pull.py`, 3,624 h). Bridge chosen by a declared CV rule and frozen (`frozen_v6h/geoscf_bridge_r4.json`, sha `8a4dcd3d175b17c4ab8d85209bc584e73fab1bca6647bb5f34f95039bf9f0f09`; script `scripts/v6h_geoscf_bridge.py`, sha `2e35e30a…`). Implemented in the operational builder (`v6h_predict.build_operational_grid`). |
| **M3** ended satellites | declared rule per stream and feature (§4); applied by `v6h_predict.apply_satellite_rules`; all five satellite features covered (test). |
| **M4** combined inputs | replayed (`scripts/v6h_r4_sensitivity.py` → `r4_sensitivity.json`); results below. |
| **M5** α and decision rule | §5: family-wise one-sided α 0.05, Holm-adjusted p values govern, superiority in fixed sequence after non-inferiority; intervals descriptive. |
| **M6** comparators in frozen code | `scripts/v6h_predict.py` (sha `66df8fe386b672dbeca145951f498df29549734f9beaded4b93693fd1a7f43b2`) builds V6-H, V5 and the comparator inputs; V5 reference predictions stored (sha `d8e8de3229fd65a2eff65b77e6f490415e354a6e52667d1869e9f056e2f2fc0c`); the scorer checks the predictor's sha, its reference check and its output hashes, and builds the blend itself. Time stamps: tz-aware are converted, tz-naive are refused unless declared UTC. Whole UTC years enforced (m4). |
| **M7** truth pull | `pull_cea_kandy_aqms.py` (sha `ceaa358d31996a9e7693ccce0471a4d8bf66aa6df9f6be0447b8f41a91ec257b`): rebuild from the whole cache, 35-day re-fetch, silent live days re-fetched, append-only guard, archive + pull log, live-over-manual precedence. Rebuilding from the existing cache reproduces the stored CSV row for row. |
| **M8** time convention | phase guard against the frozen 2019–2025 PM2.5 profile (`frozen_v6h/phase_reference_r4.json`, sha `26c60758b42503c8cadfd433971eadeb1476757709ed20183c908c208f584fea`) and an identifier-epoch check per live row (47 rows of 2025-09-03/04 fail it and are excluded; none in 2019–23). |
| m1 | D1's 37/37 in-sample prior stated (§5). |
| m2 | stuck rule bridges gaps ≤ 2 h; retention assert. Same 6 stuck hours in 2019–23. |
| m3 | daily means on matched hours (model, V5, CAMS, GEOS-CF). Moves P1 parity by ≤ 0.0022; verdicts unchanged. |
| m4 | whole UTC years from 2026-01-01 required by the predictor. |
| m5 | margin kept as estimated; justified in §5. |
| m6 | D1 docstring corrected (counting months have ≥ 8 days); the 15 non-positive reference hours drop out of their month's profile (documented). |
| m7 | EAC4 continuation not verified; stated in §4 with the existing fallback. |

**Parity, scorer r4 (2019–2023; registered truth rules).** Every verdict reproduces:

| window | P1 [95 % CI] | Holm p_NI | P1 verdict | D1 [95 % CI] | D1 verdict |
|---|---|---|---|---|---|
| 2019-01 → 2021-06 | −0.0109 [−0.026, +0.004] (was −0.0131) | 0.004 | non-inferior | −0.0125 [−0.016, −0.009] | supported |
| 2022-10 → 2023-12 | +0.0055 [−0.011, +0.022] (was +0.0058) | 0.19 | inconclusive | −0.0105 [−0.014, −0.007] | supported |
| 2019 → 2023 | −0.0061 [−0.018, +0.006] (was −0.0076) | 0.003 | non-inferior | −0.0120 [−0.015, −0.010] | supported |

The P1 shifts come from the matched-hours rule (m3) alone; D1 is unchanged to four decimals.

**Sensitivity under the 2027 input rules (descriptive, `r4_sensitivity.json`).**
- *A. Real v2, 2025-08 → 2025-12* (32 CEA days, 3 months; no EAC4 yet, so no P1): with **raw** v2, V5's
  night/midday falls 0.95 → 0.74 and D1 shrinks −0.0056 → −0.0009; with the **bridged** v2 it is 0.94 and −0.0054,
  i.e. the v1 result.
- *B. Emulated v2, 2024-10 → 2025-08* (83 days, 5 months; v1 passed back through the inverted bridge plus AR(1) noise
  with the bridge residual's sd 0.37 and lag-1 correlation): raw pseudo-v2 makes D1's interval cross zero in 3/3 seeds;
  bridged pseudo-v2 keeps it below zero in 3/3 (−0.0056 to −0.0078). **The D1 flip is removed.** Residual risk: a
  level shift that v2 shows only outside the overlap is not removed (×0.75 bridged: D1 −0.0035 [−0.0070, 0.0000]).
- *C. Combined 2027-like inputs* (bridged pseudo-v2 + MAIAC and TROPOMI ended + EAC4 present): D1 supported in 3/3
  seeds (−0.0081 to −0.0099); P1 −0.020, −0.007, +0.014 with intervals 1.1–1.7× the base width (base
  [−0.043, +0.011]; e.g. [−0.051, +0.012]), and about 2× with the emulated v2 alone (B); model level +1 to +8 %; V6-H night/midday 1.11–1.15 (base 1.01, CEA 0.75). Without CAMS the
  level rises 18–25 %.

**New sha256s.** Scorer r4 `e3527da27aafa082db74af28366397b629868b0db89519e2c524d624e6ed94ff` (r3 was `7f83d528…`).
Manifest unchanged (r3 `eb003073…`). Predictor, bridge, phase reference, V5 reference and pull script as in the table.
Tests: `scripts/tests/test_prospective_2027.py` (26 pass, 1 slow test skipped by default; `V6H_SLOW=1` runs the
reference reproduction).

**At the first 2027 pull (author):** check that the phase guard passes and that no stored row was revised.
