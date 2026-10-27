# Pre-registration — confirmation of the same-day station-count curve on fresh cities

**Status: DRAFT, not lodged.** Written 2026-10-15 for Paper 1 (WP3 of
`papers/paper1_information_budget/reports/Paper 1 path to A grade.md`). Lodging is the author's action, after
the open items in section 9 are closed. Nothing below has been scored on any fresh city.

## 1. Why this registration exists

The headline of Paper 1 is the station-count curve **read on the day**: on 86 existing cities, k = 1, 2, 5, 8
stations reduce daily city-mean RMSE by **+42.1 [31.8, 54.9] / +53.3 / +58.4 / +60.9 %**, while the same
stations used only to recalibrate the free estimate give about **+11 %** at every k
(`ladder_v2_review_k.py`, F.124). That curve is **post hoc**: it was computed after an external review showed
the registered ladder compared unlike rungs. The registered evidence (OSF `ueyfr`) covers the recalibration
construction only. This registration fixes the curve's estimator, endpoints and decision rules before any
PM2.5 of the fresh cities is scored, and tests them once.

An exploratory mechanism analysis on the same 86 cities (WP8a, 2026-10-15) is registered here as two
directional predictions (M1, M2), so that it too is confirmed or refuted on fresh data.

## 2. Fresh panel (rule fixed here; list frozen by hash before lodging)

- Ledger: `data/processed/modular/paper1_wp1/used_city_ledger.csv` (`scripts/paper1_wp1_ledger.py`). Every city
  the project has analysed (A3: ladder discovery, confirmation, full networks, learners, rich baseline, Kandy
  rung, spatial learning curve, the older stage2 and named single-city panels) or retrieved without scoring
  (A2) is listed with coordinates.
- Candidates: `paper1_wp1/fresh_city_candidates.csv`, built from **metadata only** (station lists, counts,
  dates). A candidate is fresh if it is not A3 and lies **more than 50 km from every A3 city** (airshed rule);
  fresh candidates closer than 50 km to each other are merged to the larger network.
- **Reference grade (primary).** Only regulatory monitors count as stations: every CNEMC station, and OpenAQ
  locations flagged as monitors (`is_monitor`), active on or after 2024-09-01. Low-cost sensors are excluded
  from the primary panel because the cost-per-point claims (H3) are made for reference stations, and because
  around the fresh OpenAQ candidates low-cost units outnumber monitors (median 7 monitors vs 10 sensors within
  25 km of the k-eligible US candidates). A mixed-grade analysis is reported as a sensitivity.
- **Per-hypothesis eligibility** follows from the estimator (section 4): a city with n stations holds out
  max(3, ⌊n/3⌋) and keeps two pool stations as the fitting target, so k input stations need
  n − max(3, ⌊n/3⌋) ≥ k + 2. H1, H2, H4 and M1–M2 use cities with **n ≥ 7** (k ≤ 2); H3 uses cities with
  **n ≥ 10** (k = 5). k = 8 is not tested: only 5 cities of the frozen panel reach it (7 in the census).
- **Members (frozen 2026-10-15, `scripts/paper1_curve_panel.py`, metadata only):** OpenAQ locations within 25 km of
  the candidate centre active ≥ 365 days in 2024-09-01 → 2026-08-31 (monitors only for the primary panel; all
  locations for the mixed panel), **at most 40 per city ranked by record span** (the full-network rule the 86-city
  curve was computed on, `openaq_archive.A_MAX`); CNEMC stations of the city. A station within 25 km of two
  candidates goes to the nearer. Files and SHA-256 in `data/processed/modular/paper1_curve/panel_freeze.json`:
  `fresh_panel_ref.csv` `b45800e0…6748e`, `fresh_members_ref.csv` `0e123d11…63129`,
  `fresh_panel_mixed.csv` `e3f51b6c…9b1ac`, `fresh_members_mixed.csv` `af3b36b2…11028b`.
- **Frozen size before attrition, reference grade: 93 cities for k ≤ 2** (63 CNEMC, 30 OpenAQ; 12 clusters;
  90 extra-tropical, 2 tropical, 1 deep tropical) **and 30 for k = 5**; 5 reach k = 8. All 30 OpenAQ cities are A1
  (no PM2.5 ever retrieved). Mixed grade: 111 cities (17 clusters), 50 at k = 5, 24 at k = 8.
- No per-country cap: the cluster bootstrap already counts each country, and the CNEMC network, as one
  cluster, so a large network cannot dominate the interval.
- Exclusions, applied by the discovery rules and reported, never replaced: fewer stations with data after QC
  than the hypothesis needs; fewer than 120 scored days; missing a predictor stream.

**Disclosure of prior access.** OpenAQ fresh cities (A1): no PM2.5 has been downloaded. CNEMC fresh cities
(A2): hourly data for 2022-01 → 2026-05 are on disk from the 2026 199-city archive census, which recorded each
city's mean and 90th-percentile PM2.5 and station count (`panel_census.csv`). No station split, rung or curve
analysis has been run on any of them. The census summaries carry no information about any endpoint below,
all of which are within-city comparisons between station counts. The WP1 scripts read only the census's
metadata columns. Primary analysis on all fresh cities; **sensitivity on A1 only** is reported beside it.

## 3. Data (identical definitions to the lodged confirmation, OSF `ueyfr`, section 3)

PM2.5 from the OpenAQ S3 archive and from CNEMC over **full networks** (up to 40 frozen members, no 12-location
cap), as in the full-network ingest the curve itself was computed on (`ladder_v2_fullnet.py --build full`, OSF
`mhgna`); the 12-location cap of the lodged confirmation would stop OpenAQ cities at k = 6. Code:
`scripts/paper1_curve_ingest.py` (`--plan` → `--fetch` through `openaq_archive.fetch`, unchanged and resumable,
run in the free-data night window → `--build` through `ladder_v2_fullnet.hourly`, unchanged). All three refuse
until `paper1_curve/REGISTERED.json` exists. The build reproduces stored full-network station files exactly
(dry-run on three discovery cities, 2026-10-15). Hourly values in
(0, 1000) µg m⁻³; a station-day is valid with ≥ 18 of 24 hours; daily rung values are equal-weight means over
valid stations. Drivers, MAIAC AOD and urban-centre static geography by the same functions as the
confirmation. Predictor files frozen by a data manifest before scoring.

## 4. Estimator (frozen before lodging; code change required, see section 9)

`ladder_v2_review_k.py` logic, generalised so that each city contributes every k it can support instead of
being dropped when it cannot reach k = 8:

- Station shuffle by seed; held-out set = first max(3, ⌊n/3⌋) stations; pool = the rest; fitting target = the
  last two pool stations; k input stations = the first k of the pool.
- `cal_k`: target ~ a + b·Bud0 (calibration only). `day_k`: target ~ a + b·Bud0 + c·mean_k(t) (same-day mean
  of the k stations; affine fallback on days they are missing).
- Each shrunk toward Bud0 with a weight **cross-fitted from the other cities**; scored on the held-out mean.
- Bud0 = the sensorless rung (histogram gradient boosting, MAIAC, drivers v2, urban-centre geography),
  leave-one-city-out over the union of all cities, median of 5 learner seeds.
- Per-city effect = median over **21 station splits**; loss = daily RMSE; gain = 100·(RMSE_Bud0 − RMSE_arm) /
  RMSE_Bud0.
- Intervals and one-sided tests: two-level cluster bootstrap (clusters = country for OpenAQ; the CNEMC
  network as one cluster), 4,000 draws; one-sided p = share of bootstrap medians on the wrong side of 0.

## 5. Endpoints and decision rules (reconstruction arm, RMSE; one-sided, Holm over H1–H4 at α = 0.05)

A hypothesis is supported when its **Holm-adjusted one-sided p ≤ 0.05**, where p is the share of the 4,000 cluster-bootstrap medians on the wrong side of zero (§4). The 95 % intervals reported beside each result are the unadjusted cluster percentiles, given for description.

| id | hypothesis | per-city statistic (paired) | supported if | discovery value (exploratory, 86 cities) |
|---|---|---|---|---|
| **H1** | the first same-day station reduces daily RMSE | day1 | Holm-adjusted one-sided p ≤ 0.05, direction > 0 | +42.1 [31.8, 54.9] |
| **H2** | a second same-day station adds more | day2 − day1 | Holm-adjusted one-sided p ≤ 0.05, direction > 0 | +4.48 [2.55, 5.91] |
| **H3** | stations three to five each remove a point of error at least six times more expensively than the first | (day5 − day2) − 0.5·day1 | Holm-adjusted one-sided p ≤ 0.05, direction < 0 | −14.9 [−21.9, −8.1] |
| **H4** | reading two stations on the day beats using them only to recalibrate | day2 − cal2 | Holm-adjusted one-sided p ≤ 0.05, direction > 0 | +20.5 [15.1, 34.6] |

**Margin r = 0.5, a cost statement chosen by power, declared here.** Three further stations that together add
less than half the first station's gain cost, each, more than (5 − 2)/0.5 = **6 times** as much per point removed
as the first. The margin was chosen before any fresh data as the strongest cost claim with ≥ 80 % power under
25 % winner's-curse shrinkage (`paper1_wp2_power.py`): r = 0.2 / 0.25 / 0.3 (15× / 12× / 10×) had power 0.44 /
0.59 / 0.63 at no shrinkage; k = 4 with r = 0.3 (6.7×) had 0.74. On discovery the realised ratio is about 24×
(`paper1_wp5`), so H3 tests a deliberately conservative bound; the realised ratio is reported beside it. The discovery values above are paired within city
(median of per-city differences), never differences of medians.

**Mechanism (directional, reported against their own rules, not in the Holm family):**

| id | prediction | statistic | supported if | discovery value |
|---|---|---|---|---|
| **M1** | the first-station gain is governed by residual coherence: cities rank by the oracle prediction 100·[1 − (1 − cal1/100)·√(1 − ρ₁²)], ρ₁ = correlation of the input station's and the held-out mean's Bud0 residuals | Spearman (day1, prediction) across cities | cluster lower bound > 0.5 | 0.90 [0.83, 0.93] |
| **M2** | the gain is city-wide, not a nearby-station effect | Spearman (day1, log median distance from held-out stations to the input station) | cluster interval inside [−0.3, +0.3] | 0.00 [−0.24, +0.22] |

**Reported, not tested:** the full k = 1…8 curve with intervals; a saturating fit as a description only; a
random-effects meta-analysis (REML, Hartung–Knapp) of day1 and day2 − day1 with τ², I² and the **95 %
prediction interval for a new city**; the tropical stratum (3 frozen cities at k ≤ 2) as an estimate with
its detection limit; the A1-only sensitivity; the exceedance and tail losses.

**Secondary test (registered, outside the Holm family): mixed-grade networks.** The same estimator on the
same fresh cities with every OpenAQ location counted (low-cost sensors included): **H3-mixed**,
(day5 − day2) − 0.3·day1 < 0 per city (stations 3–5 each ≥ 10× the first's cost per point), judged on the mixed panel by the rule of section 5 applied to that panel alone (Holm over its own H1–H4, one-sided p ≤ 0.05); it is outside the primary Holm family. Power 0.96 at no shrinkage, 0.86 at 25 % (`paper1_wp2_power.py`, mixed pool, ~102
cities in 28 clusters). H1–H4 and the k = 1…8 curve are also reported on this panel. A primary/secondary
disagreement is reported as a property of station grade.

## 6. Prospective-time arm (included; secondary, reported separately)

Included by the author's decision (2026-10-15). Score the 86 discovery cities and the fresh panel on PM2.5 from
**after the lodging date**: six months from the first day of the month after lodging (with lodging after the predictor freeze, expected 2026-12-01 → 2027-05-31; the dates are fixed in `REGISTERED.json` at lodging). Every coefficient and weight (Bud0, the per-city cal_k /
day_k fits, the cross-fitted shrinkage weights) is fitted on data up to the lodging date and frozen; only the
scoring days lie after it. Those data do not exist at lodging, so blinding is guaranteed rather than argued.
It tests the curve's stability in time, not its transfer to new cities. The prospective scoring code is written after lodging and frozen before the first scoring date; it may fit only on data dated before the lodging date, so blinding does not depend on when it is written.

- Endpoints: H1–H4 with the same rules, Holm within the arm. Cities need ≥ 60 scored days in the window
  (half the main rule, because the window is six months).
- Timing: first scoring one month after the window ends (archive latency). The fresh-city confirmation (section 5) does not
  wait for it; the paper may be submitted on section 5 and report this arm in revision.
- A failure here with section 5 supported is reported as instability in time; it does not withdraw section 5.

## 7. What would change the conclusions (written before the data)

- H1 fails → the first same-day station's value does not generalise beyond the cities it was found on; the
  paper's headline is withdrawn.
- H2 fails → the second station's increment is not confirmed; the recommendation becomes "one station".
- H3 fails → diminishing returns at the stated cost ratio are not confirmed; the paper reports the curve
  without the cost-ratio claim.
- H4 fails → same-day use is not confirmed as better than recalibration-only use.
- M1 fails → the residual-coherence account remains exploratory. M2 outside its bounds → part of the gain is
  local, and the "city-wide" wording is withdrawn.

## 8. Deviations

Any deviation is logged with its date and reason before scoring, in `DEVIATIONS.md` beside the frozen code,
and reported beside the registered result.

## 9. Open before lodging

1. **Code.** Done: `scripts/ladder_v2_curve_confirm.py` generalises `preds` to per-k eligibility and adds the
   M1/M2 diagnostics; its parity gate reproduces all 86 discovery cities of `review_k_full_percity.csv` to
   max |diff| 7.1e-15 with no NaN mismatch (2026-10-15). `--score` already refuses without `REGISTERED.json`.
   **Small-network dry-run done** (`scripts/paper1_curve_dryrun_small.py`, discovery cities thinned to n stations):
   n = 8 returns exactly arms k = 1–3, n = 10 exactly k = 1–5; first-station median 45.0 / 43.7 vs 42.1 on full
   networks (city ranking ρ 0.85 / 0.88); second-station increment 4.5 / 4.3 vs 4.5; day2 − cal2 21.3 / 18.4 vs 20.5.
   **Ingest, scoring and endpoints done (2026-10-15):** `paper1_curve_ingest.py` (plan / fetch / build / frame;
   build reproduces stored full-network files exactly) and `ladder_v2_curve_confirm.py --score ref|mixed` (Bud0
   refit leave-one-city-out over discovery + confirmation + fresh, 5 learner seeds; `endpoints()` = section 5).
   `--dry-run-score` on the 86 discovery cities reproduces H1 42.1, H2 4.48, H3 −14.9, H4 20.5, M1 0.90, M2 0.00.
   Every path that touches fresh PM2.5 refuses without `REGISTERED.json`. Code frozen in
   `docs/paper1_curve_code_freeze_manifest.json`.
   **Predictors:** `paper1_curve_predictors.py` (same functions as the confirmation; drivers in monthly chunks,
   which reproduce the stored quarterly driver files to 1.1e-13) ran in the free-data night window from
   2026-10-16: **5 of 111 cities done** (about 60 min per city, mostly OpenStreetMap tiles); paused 2026-10-21 because
   the free night quota is unavailable until next month, then resumed (about 15 nights).
   **2026-10-27, road source changed (code unchanged):** the OpenStreetMap road predictors of the cities not yet
   done are read from Geofabrik extracts (OSM data of 2026-10-25) by `paper1_osm_local.py` instead of Overpass,
   whose slot waits cost 43–193 min per city. It reuses the frozen tile layout, road classes and feature code. On the
   19 cities already built from Overpass it reproduces the features to 7e-15 in 15; in 4 a few values differ (0.5–4.8 %
   of values; median relative difference 0; largest 8.1 in one distance feature), as expected from OSM edits between
   the Overpass pulls and the extract date (`osm_local/parity/parity_summary.csv`). 92 cities use the extracts, 19
   keep their Overpass files. Which cities came from which source (extract,
   md5, OSM date) is recorded in `paper1_curve/osm_local/provenance.csv`. The predictor files are frozen in
   `docs/paper1_curve_data_freeze_manifest.json` when complete. Lodging waits for that freeze.
2. **Power.** Done (section 10).
3. **Station grade.** Done: OpenAQ candidates are counted by reference monitors only (`n_ref_grade`,
   `max_k_ref` in `fresh_city_candidates.csv`). Before lodging, confirm the monitor flags of the selected
   OpenAQ members from the archive metadata (not the PM values): each member's provider must be a reference network
   (e.g. AirNow, Air4Thai, EEA), never PurpleAir or AirGradient. Metadata only.
4. **Panel list frozen** (section 2; `panel_freeze.json`, re-frozen 2026-10-15 with the 40-location rule).
   Predictor manifest frozen after the night pulls finish (item 1).
5. **Author:** review; lodge on OSF with the secondary-data template; verify that exactly one registration
   exists on the node (gotchas #89/#100). Decided 2026-10-15: the prospective-time arm is included (section 6);
   the panel is reference grade with a mixed-grade secondary (section 5).

## 10. Power (simulated before any fresh data; `scripts/paper1_wp2_power.py`)

Effects resampled from the 86 discovery cities' per-city vectors; fresh pool and cluster structure from the WP1 census
(reference grade); 70 % of eligible cities assumed to survive the sufficiency rules (about 69 cities in 12 clusters for
k ≤ 2, 24 for k = 5); winner's-curse shrinkage s on the gains; one-sided, Holm over H1–H4, two-stage cluster bootstrap;
200 simulated panels per cell.

| scenario | H1 | H2 | H3 (k = 5, r = 0.5) | H4 | first-station 95 % half-width |
|---|---|---|---|---|---|
| reference grade, s = 1 | 1.00 | 1.00 | **0.89** | 1.00 | ±13.3 points |
| reference grade, s = 0.75 | 1.00 | 1.00 | **0.83** | 1.00 | ±10.3 |
| reference grade, s = 0.5 | 1.00 | 1.00 | low (not simulated at r = 0.5; 0.23 at r = 0.3) | 1.00 | ±6.6 |
| never-retrieved (A1) cities only, s = 1 | 1.00 | 0.99 | (0.52 at r = 0.3) | 1.00 | ±16.6 |

H1, H2 and H4 are robust to every scenario. H3 is the only test at risk: if fresh-city effects are half the
discovery size it is likely to fail, and a failure is then reported as not confirmed, not as evidence against
diminishing returns. Tropical cities (3 in the frozen panel) cannot be powered; they are reported as an estimate.

**Re-run on the frozen panel** (`--pool-file fresh_panel_ref.csv`; 93 / 30 cities before attrition, about 65 / 21
after, 10 clusters): H1, H2, H4 **1.00**; H3 **0.86** at s = 1 and **0.76** at s = 0.75. H3 therefore sits just
below the 80 % target under shrinkage. This is stated rather than re-tuned: the margin is not loosened and the
panel rule is not relaxed after seeing the power.
