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
  **n ≥ 10** (k = 5). k = 8 is not tested: only 7 fresh reference-grade cities reach it.
- Expected size before attrition (2026-10-15 census, reference grade): **99 cities for k ≤ 2** (63 CNEMC,
  36 OpenAQ in 13 countries; 94 extra-tropical, 4 tropical, 1 deep tropical) and **35 for k = 5** (14 CNEMC,
  21 OpenAQ in 10 countries). All 36 / 21 OpenAQ cities are A1 (no PM2.5 ever retrieved).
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

PM2.5 from the OpenAQ S3 archive and from CNEMC over **full networks** (every reference station, no 12-location
cap), as in the full-network ingest the curve itself was computed on (`ladder_v2_fullnet.py --build full`, OSF
`mhgna`); the 12-location cap of the lodged confirmation would stop OpenAQ cities at k = 6. Hourly values in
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

| id | hypothesis | per-city statistic (paired) | supported if | discovery value (exploratory, 86 cities) |
|---|---|---|---|---|
| **H1** | the first same-day station reduces daily RMSE | day1 | Holm-adjusted lower bound > 0 | +42.1 [31.8, 54.9] |
| **H2** | a second same-day station adds more | day2 − day1 | Holm-adjusted lower bound > 0 | +4.48 [2.55, 5.91] |
| **H3** | stations three to five each remove a point of error at least six times more expensively than the first | (day5 − day2) − 0.5·day1 | Holm-adjusted upper bound < 0 | −14.9 (one-sided upper −10.5) |
| **H4** | reading two stations on the day beats using them only to recalibrate | day2 − cal2 | Holm-adjusted lower bound > 0 | +20.5 [15.3, 37.5] |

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
| **M1** | the first-station gain is governed by residual coherence: cities rank by the oracle prediction 100·[1 − (1 − cal1/100)·√(1 − ρ₁²)], ρ₁ = correlation of the input station's and the held-out mean's Bud0 residuals | Spearman (day1, prediction) across cities | cluster lower bound > 0.5 | 0.90 [0.84, 0.93] |
| **M2** | the gain is city-wide, not a nearby-station effect | Spearman (day1, log median distance from held-out stations to the input station) | cluster interval inside [−0.3, +0.3] | 0.00 [−0.24, +0.22] |

**Reported, not tested:** the full k = 1…8 curve with intervals; a saturating fit as a description only; a
random-effects meta-analysis (REML, Hartung–Knapp) of day1 and day2 − day1 with τ², I² and the **95 %
prediction interval for a new city**; the tropical stratum (expected 6 cities at k ≤ 2) as an estimate with
its detection limit; the A1-only sensitivity; the exceedance and tail losses.

## 6. Optional prospective-time arm (author's decision before lodging)

Score the 86 discovery cities and the fresh panel on PM2.5 from **after the lodging date**
(2026-11-01 → 2027-04-30), with all coefficients and weights fitted on data before lodging. Those data do
not exist at lodging, so blinding is guaranteed rather than argued. It tests the curve's stability in time,
not its transfer to new cities, and it delays that result by about six months. Same endpoints, reported
separately.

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
   Still to do: wire the fresh-panel ingest (reference-only members, full networks) and the Bud0 leave-one-
   city-out refit over the union; dry-run on discovery cities relabelled as fresh; freeze by `freeze_manifest.py`.
2. **Power.** Done (section 10).
3. **Station grade.** Done: OpenAQ candidates are counted by reference monitors only (`n_ref_grade`,
   `max_k_ref` in `fresh_city_candidates.csv`). Before lodging, confirm the monitor flags of the selected
   OpenAQ members from the archive metadata (not the PM values).
4. **Freeze the panel list** (SHA-256) and the predictor manifest.
5. **Author:** decide on section 6; review; lodge on OSF with the secondary-data template; verify that exactly
   one registration exists on the node (gotchas #89/#100).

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
diminishing returns. Tropical cities (5 eligible) cannot be powered; they are reported as an estimate.
