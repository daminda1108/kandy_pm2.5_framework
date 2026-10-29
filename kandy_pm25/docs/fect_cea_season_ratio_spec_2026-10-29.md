# Spec: does the production low-cost label distort the season in Kandy too? (FECT vs CEA, 2026-10-29)

Written and committed **before any ratio was computed**. Only day counts per month were looked at (below).

## Question
F.162 found that the production low-cost label (`pm25_observed_barkjohn_clim_rh`, the `pm25_observed` column of
`stage1_v3/dataset_v3_hourly.parquet`) read 0.70–0.76 of a reference BAM in Colombo in November–March but 0.29–0.32 in
June–September. Does the label/reference ratio also fall in the SW-monsoon months at Kandy, where the FECT units are
compared with the CEA AAQMS?

## Status
**Supporting evidence only.** Every CEA day used here has been seen before (F.130–F.155). The result cannot confirm
F.155 and changes nothing in the F.155 pre-registration or in production.

## Data
- CEA: `data/external/cea/kandy_aqms_hourly.csv`, `pm2_5`, local time `t_local` (gotcha #106).
- FECT: `dataset_v3_hourly.parquet`, `pm25_observed`, sensors 12451 (Akurana, valley, ~460 m, ~9 km N of the station)
  and 33495 (Hantana, ridge slope, ~738 m, ~3 km S); UTC → Asia/Colombo.
- Qualifying day: ≥ 18 hourly values in both records (local calendar day). Day ratio = mean label / mean CEA.
- Day counts seen before writing (2019–23): Akurana 126 (Jun–Sep 34, Nov–Mar 63); Hantana 214 (Jun–Sep 75, Nov–Mar
  29); Hantana 2024–26: 5 (May only, excluded: no season contrast possible).

## Measures (each sensor separately)
- **S1 (primary): season contrast of the ratio.** D = mean log(day ratio) in Jun–Sep minus mean in Nov–Mar;
  report exp(D). Colombo (F.162) gives exp(D) ≈ 0.42.
- **S2:** monthly profile of the ratio (months with ≥ 5 days), and its correlation with the Colombo monthly ratio
  profile (`experiments/colombo_collocation_2026-10-29/result.json`), descriptive.
- **S3:** swing ratio as in F.162: (max/min of the label's calendar-month means) / (same for CEA), months with ≥ 8
  matched days. Reported only if ≥ 4 such months.
- **S4 (descriptive):** night (00–04 local) minus midday (12–15 local) median log ratio on matched hours (FECT hour
  start floored to the hour; ±30 min stamp ambiguity noted).
- Intervals: 1,000 bootstrap resamples of calendar-month blocks (year-month), seed 0; 90 % percentile interval.

## Reading rules (fixed now)
For each sensor with ≥ 20 days in each season:
- **Transfers:** exp(D) upper bound < 0.90.
- **Does not transfer:** exp(D) lower bound > 0.90.
- **Inconclusive:** otherwise.
Akurana is primary (valley site, the record F.131 used); Hantana is secondary. If they disagree, report both and call
the Kandy result inconclusive.

## Known confound (stated now)
The FECT sites are not at the CEA station. A seasonal change in the ratio is consistent with an instrument artefact
**or** with a real seasonal change in the site-to-station difference (e.g. monsoon mixing evening out valley and
ridge). This check cannot separate them; only the Colombo collocation (F.162) isolates the instrument. A ratio that
does **not** fall would, however, argue against the artefact at Kandy.

## Files
Script `scripts/fect_cea_season_ratio.py` → `data/processed/experiments/fect_cea_season_ratio_2026-10-29/result.json`.
