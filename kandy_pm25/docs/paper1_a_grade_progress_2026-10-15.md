# Paper 1 — progress toward an A grade (2026-10-15)

Plan: `papers/paper1_information_budget/reports/Paper 1 path to A grade.md` (WP0–WP10). This file records what was
done on 2026-10-15 and what it found. Everything here is **exploratory** (existing cities) or **design** (no fresh
city has been scored). Ledger **F.138**.

## WP1 — used-city ledger and fresh-city census (done)

`scripts/paper1_wp1_ledger.py` → `data/processed/modular/paper1_wp1/`.

- Every city ID in every modular product, in all three ID schemes (OpenAQ cluster numbers, CNEMC `cityNNN`,
  confirmation `oaq_CC_N`), the spatial-curve clusters, the stage2 panels and the named single-city analyses, is
  resolved to coordinates (0 unresolved). **285 cities analysed (A3)**, **176 retrieved but never scored (A2)**.
  Checks: all 86 curve cities, 72 confirmation, 47 discovery and 104 Kandy-rung cities are A3 with coordinates.
- **Every CNEMC city is A2**, not "never retrieved": the 2026 census computed each one's mean PM2.5. A CNEMC fresh city
  can be blind only to the endpoints, not to the data; the lodged confirmation (`ueyfr`) already disclosed this.
- **The report's top fresh tropical candidates are already used**: Mexico City and Bogotá (stage2 panels and the
  spatial curve), Kaohsiung (spatial curve), Jakarta (ladder). Chennai is fresh.
- Fresh rule: not A3 and > 50 km from every A3 city; eligibility by the estimator's own rule (k inputs need
  n − max(3, ⌊n/3⌋) ≥ k + 2). An earlier count assumed 3 held-out stations and overstated the pool; corrected.
- **Station grade decides the design.** OpenAQ location counts are mostly low-cost sensors (e.g. Los Angeles: 7
  monitors, 181 sensors within 25 km). Counting reference monitors only:

  | eligible for | fresh reference-grade cities | of which OpenAQ (countries) | CNEMC | tropical |
  |---|---|---|---|---|
  | k ≤ 2 (n ≥ 7) | **99** | 36 (13) | 63 | 5 |
  | k = 5 (n ≥ 10) | **35** | 21 (10) | 14 | 0 |
  | k = 8 (n ≥ 14) | 7 | 5 | 2 | 0 |

  So a reference-grade confirmation can test k ≤ 5, not k = 8; **a powered tropical arm is not possible from fresh
  cities** (5 at k ≤ 2). The tropics are answered by the 25 tropical cities already in the 86-city curve and, if
  the author chooses, the prospective-time arm.

## WP8a — why does a same-day station help? (done, exploratory)

`scripts/paper1_wp8a_mechanism.py` → `paper1_wp8a/`. Same 86 cities, splits and pool order as the curve.

- **Residual coherence explains the city ranking.** Prediction 100·[1 − (1 − cal1/100)·√(1 − ρ₁²)], ρ₁ = correlation
  of the input station's and the held-out mean's Bud0 residuals: Spearman with the observed first-station gain
  **0.90 [0.84, 0.93]** (cluster bootstrap, 85 cities). ρ₁ alone: 0.52 [0.25, 0.68].
- The prediction is an **oracle upper bound** (ρ measured on the scored days, optimal weights): it exceeds the realised
  gain by 12.6 points at k = 1 and 7–8 points at k ≥ 3. More stations mostly close that estimation gap.
- **One station already captures most of the common signal**: ρ₁² is 91 % of the city ceiling (all pool stations);
  ρ rises only 0.86 → 0.91 from k = 1 to 8. This is why the returns diminish.
- **The gain is city-wide, not a nearby-station effect**: no association with the distance from held-out stations to
  the input station (Spearman 0.00 [−0.24, +0.22]; median 16 km at k = 1); ρ₁ is unrelated to distance too (−0.10
  [−0.34, +0.11]). This answers the spatial-leakage objection directly.
- Station grade (WP8b): first-station gain vs reference fraction, Spearman 0.25 [−0.04, +0.48] — undetectable.
- By band (k = 1): temperate +36.0 (n 45), subtropical +56.8 (16), tropical +55.9 (13), deep tropical +41.7 (12). The
  second station adds less in the tropics (+1.6 to +2.1) than in temperate cities (+5.9). Descriptive.

## WP5 — cost per point removed (done, exploratory)

`scripts/paper1_wp5_cost_per_gain.py` → `paper1_wp5/`. Paired marginal gains (median [cluster 95 %]): station 1
**+42.1 [31.8, 54.9]**, 2 **+4.5 [2.5, 5.9]**, 3 +2.6, 4 +1.6, 5 +1.0, 6 +0.9, 7 +0.5, 8 +0.5; stations 3–8 together
+7.7 [5.3, 9.4].

- **Price-free:** per point removed, the 2nd station costs **9×** the first, the 3rd 16×, the 5th 41×, stations 3–8
  33× on average. Using two stations only to recalibrate costs **4.9×** as much per point as reading them on the day.
- **Priced (illustrative, USD per point per year, central reference station USD 80k/yr):** 1st station ~1,900; 2nd
  ~17,900; 3rd–8th ~62,000 each; two stations for recalibration only ~14,500 vs ~3,000 read on the day. Low-cost rows
  assume a calibrated node delivers the same gain, which this panel does not test. All costs are estimates from
  secondary sources (`cost_per_gain.md`).

## WP7 (part) — what a new city should expect (done, exploratory)

Spread of per-city effects across the 86 curve cities (10th / 50th / 90th percentile; share of cities with no gain):

| | all 86 | tropical 25 | deep tropical 12 |
|---|---|---|---|
| first same-day station | 7.6 / **42.1** / 71.0 (2 %) | 3.8 / **46.9** / 74.0 (4 %) | 8.2 / **41.7** / 76.7 (0 %) |
| second station's increment | 0.4 / **4.5** / 10.9 (7 %) | −0.5 / **2.1** / 8.0 (13 %) | −0.7 / **1.6** / 9.4 (17 %) |
| same-day − recalibration, k = 2 (paired) | 5.4 / **20.5** / 61.3 (2 %) | 1.9 / **13.5** / 53.4 (8 %) | 4.1 / **12.2** / 25.0 (0 %) |

For Kandy, the honest statement is a range, not a number: the first station read daily should remove somewhere between
about a tenth and two thirds of the free estimate's daily error, most likely about two fifths; a second adds a few
points at most. The mechanism (WP8a) suggests the range could be narrowed before buying a network: the residual
correlation between two stations' records, measurable from a short pilot, predicts where in the range a city falls
(untested as a forecast; an idea for the paper's discussion).

## WP2 — power (done for the primary design)

`scripts/paper1_wp2_power.py` → `paper1_wp2/` (grid; `_k4`, `_k5r05` variants). Effects resampled from the 86
discovery cities with winner's-curse shrinkage; fresh pool and clusters from WP1 (reference grade, 70 % survival).

- **H1, H2, H4: power ≥ 0.99 in every scenario**, including effects halved and never-retrieved cities only.
- **H3 is fragile.** Stations 3–5 vs r × first-station gain: r = 0.2 / 0.25 / 0.3 (15× / 12× / 10× cost per point)
  → power 0.44 / 0.59 / 0.63; k = 4, r = 0.3 → 0.74; **k = 5, r = 0.5 (6×) → 0.89, and 0.83 at 25 % shrinkage.**
  Registered at r = 0.5, declared as the strongest cost claim with ≥ 80 % power. The realised ratio on discovery is
  ~24×, so the test is conservative. If fresh effects are half the discovery size, H3 will probably fail.
- Expected precision of the first-station gain on the fresh panel: ±13 points (95 %).
- Sensitivities (main grid, r = 0.3 shown): **mixed grade** (~102 cities, 28 clusters, low-cost sensors included)
  H1/H2/H4 1.00, H3 0.96 / 0.86 / 0.44 at s = 1 / 0.75 / 0.5, first-station ±10 points; the reference-grade design's
  binding constraint is cluster count. **Fresh tropical** (~4 cities): H1 0.94 but ±23 points, H3 untestable; an
  estimate only, as registered.

## WP3 — registration (drafted, not lodged)

`docs/prereg_station_count_curve_confirmation_DRAFT.md`: reference-grade fresh panel, full networks; H1 day1 > 0,
H2 day2 − day1 > 0, H3 (day5 − day2) − 0.5·day1 < 0 (stations 3–5 each ≥ 6× the first's cost per point), H4
day2 − cal2 > 0, Holm over H1–H4; mechanism M1 (Spearman > 0.5) and M2 (distance effect within ±0.3); optional
prospective-time arm.

**Estimator ready and parity-gated:** `scripts/ladder_v2_curve_confirm.py --parity` reproduces all 86 cities of
`review_k_full_percity.csv`, max |diff| **7.1e-15**, 0 NaN mismatches.

## Decisions and freeze (same day, author delegated the decisions)

- **Prospective-time arm included** as a secondary (score 2026-11 → 2027-04 with everything fitted before lodging);
  the paper does not wait for it. **Panel = reference grade (primary, H3 at 6×)** with a registered **mixed-grade
  secondary** (H3 at 10×, power 0.96 / 0.86).
- **Panel frozen from metadata** (`scripts/paper1_curve_panel.py` → `paper1_curve/panel_freeze.json`): reference grade
  **93 cities at k ≤ 2** (63 CNEMC, 30 OpenAQ, 12 clusters), 30 at k = 5, 3 tropical; mixed 111 / 50.
- **Power on the frozen panel:** H1, H2, H4 1.00; H3 0.86 (s = 1), 0.76 (s = 0.75), stated, not re-tuned.
- **Small-network dry-run passes** (n = 8 → arms k ≤ 3; n = 10 → k ≤ 5; first-station 45.0 / 43.7 vs 42.1 full).
- Remaining before lodging: fresh predictors + PM ingest code (PM fetched only after lodging), Bud0 refit, code freeze,
  author review and lodging.

## Pre-lodging build (same evening)

- **Ingest** `scripts/paper1_curve_ingest.py`: `--plan` (OpenAQ units 2024–26 → `openaq_archive/plan_c.csv`),
  `--fetch` (unchanged `openaq_archive.fetch`, resumable, night-guarded), `--build` (unchanged
  `ladder_v2_fullnet.hourly`), `curve_frame()` (confirmation frame builder, 7-station minimum). **All refuse without
  `paper1_curve/REGISTERED.json`.** Dry-run: three discovery cities rebuilt row-for-row identical to their stored
  full-network files (232,679 / 179,222 / 33,605 rows).
- **Members re-frozen** with the curve's own full-network rule (≤ 40 OpenAQ locations per city by record span); city
  counts unchanged, mixed members 1,464 → 1,314.
- **Scoring** `ladder_v2_curve_confirm.py --score ref|mixed`: Bud0 refit leave-one-city-out over discovery +
  confirmation + fresh (5 seeds), curve on fresh cities, `endpoints()` (H1–H4 Holm, M1, M2, strata). `--dry-run-score`
  on the 86 discovery cities reproduces H1 42.1, H2 4.48, H3 −14.9, H4 20.5, M1 0.90, M2 0.00.
- **Predictors** `scripts/paper1_curve_predictors.py` → `paper1_curve/predictors/`: same functions as the
  confirmation, except drivers are requested in monthly chunks because Earth Engine now refuses the quarterly ERA5
  request ("User memory limit exceeded", also inland). Monthly re-pulls of two confirmation cities match their stored
  quarterly files to 1.1e-13. Runs under `night_window.sh` from 2026-10-16 00:05 (OSM roads are slow: ~2–3 nights for
  111 cities); a waiter freezes the predictor files (`docs/paper1_curve_data_freeze_manifest.json`) when it logs DONE.

## What this changes for the paper

1. The headline can be confirmed on ~99 fresh reference-grade cities for k ≤ 2 and ~35 for k ≤ 5.
2. Two new defensible results: the **mechanism** (residual coherence, city-wide) and the **price-free cost ratios**.
   Both answer reviewer objections the plan anticipated (leakage, "what does this mean for a budget").
3. The tropics cannot be confirmed from fresh data. Say so; use the existing 25 tropical cities descriptively and the
   prospective-time arm if the author accepts the six-month delay.
