# Spec — what the station-count curve measures: representativeness, uptime, and model value (2026-12-15)

Written before any number below is computed; sha256 recorded in the commit that adds it. Exploratory (not
registered), addressing F.179 §3.1. Script: `scripts/ladder_v2_p1_decomp.py`. Frame, cities, splits and Bud0 cache are
exactly those of `ladder_v2_review_k_fix.py --frame full` (86 cities, 21 splits, `review_bud0_full_loco_b5.parquet`),
and its `preds()` is imported unchanged.

## Question
The corrected curve gives one same-day station −29.5 %, two −45.5 % (F.174, arm `raw_k`). How much of that is
(a) the k stations' own daily mean being close to the held-out network mean (representativeness), (b) how often the k
stations report (uptime), and (c) anything the model adds beyond reading the k-station mean directly?

## Quantities, per city and split (k = 1, 2, 3, 5, 8)
Let o = held-out network daily mean, b = Bud0, x_k = the k stations' daily mean (NaN when none report), covered days
C_k = {x_k finite}, coverage c_k = |C_k| / n.
1. **Null N_k** (no fitting, no shrinkage): x_k on C_k, b elsewhere. Gain = 100·(RMSE(b) − RMSE(N_k)) / RMSE(b).
2. **Registered arms** `raw_k` and `day_k`, shrunk exactly as in `review_k_fix` (cross-fitted city-median weight).
3. **Uptime split (MSE, additive):** ΔSSE = SSE(b) − SSE(arm) = ΔSSE on C_k + ΔSSE on the rest. Report the share
   of ΔSSE coming from covered days, and the covered-day gain 100·(1 − MSE_C(arm)/MSE_C(b)).
4. **Representativeness:** r(x_k, o) on C_k, and the ratio RMSE_C(x_k, o) / SD_C(o).
5. **Model value over the null:** paired gain(day_k) − gain(N_k) and gain(raw_k) − gain(N_k).

Per city: the median over splits (gotcha #97); then median over cities with 95 % intervals from 4,000
network-cluster bootstrap draws (`ladder_v2.boot_cluster`, cluster = `meta.cluster`), as in the ladder.

## Breakdowns (descriptive)
- By network family: CNEMC (cluster label contains "cnemc"), reference-only OpenAQ (`frac_reference` ≥ 0.99), mixed.
- By band (`meta.band`).

## De-duplication sensitivity
Within each city, flag station pairs whose daily series overlap ≥ 60 days with r ≥ 0.99 and ≥ 80 % identical
values (to 0.1 µg/m³) — the 7802/8054 pattern. Drop the later-listed station of each flagged pair from the frame and
rerun items 1, 2 and 5 for k = 1, 2. Report the number of flagged pairs and cities, and the change in medians.

## Readings fixed now
- If the median model value over the null (item 5, day_k) has an interval containing 0 at k = 1 and k = 2, write:
  "the curve is the representativeness of k stations; the model adds no resolvable value at these sample sizes".
- If its lower bound is > 0, write: "the model adds X points beyond reading the stations directly".
- Coverage: if the covered-day share of ΔSSE is < 0.8 at k = 1, uptime is called a material part of the k = 1 gain.
- No number from this analysis replaces a registered endpoint; Paper 1 reports it as a decomposition of the
  confirmed curve.
