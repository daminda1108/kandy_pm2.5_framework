# HYSPLIT check of the air-mass origin class — spec (2026-10-27)

Physics plan item 5 (`docs/physics_chemistry_plan_2026-10-26.md`). Committed **before** any HYSPLIT batch output
exists. Exploratory, not registered. One run per question; no re-runs with changed settings unless listed here as a
sensitivity.

## Why

The delivered background `B` takes its level from an air-mass class: an arrival is **marine** if its 72-h origin sector
is `SW_marine`, or `BoB_marine` in Jun–Sep (`build_additive_field_v2._is_marine`); marine arrivals get the floor 6.5,
the rest a level solved to the annual mean. The sectors come from our own isobaric integrator at 850 hPa on ERA5
0.5° (W2, `scripts/w2_trajectories.py`, `decom/w2/d1_trajectories_850.parquet`). F.93 used the same sectors for the
chemistry test. Nothing has checked that the class survives a standard 3-D model.

## Data and runs (fixed)

- HYSPLIT v5.4.2 (`D:\Programs\HYSPLIT`, `hyts_std.exe`), NCEP/NCAR reanalysis in ARL format (`RP{YYYYMM}.gbl`,
  2.5°, 2019–2023, downloaded 2026-10-27).
- Arrivals at Kandy (7.29 N, 80.63 E) at 00/06/12/18 UTC, 2019-01-01 → 2023-12-31; 72 h back; starting heights
  500, 1500, 3000 m AGL; model top 10,000 m.
- Two vertical-motion settings: **0 = model vertical velocity (3-D)** and **1 = isobaric**. The isobaric HYSPLIT run
  separates the met-data effect (NCEP 2.5° vs ERA5 0.5°) from the vertical-motion effect.
- Sector = the W2 rule (`w2_trajectories.sector`) applied to the 72-h end point, unchanged; marine flag = the
  production rule `_is_marine(sector, arrival month)`.
- **Primary comparison height: 1500 m AGL** (≈ 850 hPa over Kandy, the W2 level). 500 and 3000 m are sensitivities.

## Questions, metrics and decision rules

**Q1. Does the production marine/continental class survive?** On arrivals present in both archives: percentage
agreement and Cohen's κ of the binary marine flag (primary) and of the six sectors (secondary), HYSPLIT 3-D 1500 m vs
W2 850 hPa. 95 % interval by bootstrap over weeks (2,000 draws, seed 20261027).
- κ(marine) ≥ 0.6 → **robust**: the class B uses is not an artefact of the isobaric method.
- 0.4 ≤ κ < 0.6 → **moderate**: report; quantify B's sensitivity by rebuilding the class with HYSPLIT (Q3b only).
- κ < 0.4 → **not robust**: flag in the ledger; any change to B needs its own spec.
- Attribution (descriptive): κ(W2 vs HYSPLIT isobaric) against κ(HYSPLIT isobaric vs HYSPLIT 3-D).

**Q2. Does F.93's chemistry result (C-H1) hold with HYSPLIT sectors?** Re-run the F.93 comparison with the HYSPLIT 3-D
1500 m daily dominant sector: continental (`Penin_India`, `IGP_E_India`) vs marine (`BoB_marine`, `SW_marine`) GEOS-CF
secondary fraction, Mann–Whitney. **Holds** if continental > marine with p < 0.05; else F.93 is method-dependent.

**Q3. Does origin carry day-to-day information for B beyond GEOS-CF?** Target: CEA Kandy daily PM2.5
(`data/external/cea/kandy_aqms_daily.csv`), within-month anomaly. Fit on **2019-01 → 2021-06**, score on **2022-10 →
2023-08** (the split used since F.132/F.137; no other CEA days in 2019–2023).
- M0: anomaly ~ GEOS-CF daily anomaly (OLS).
- M1: M0 + anomaly of the day's HYSPLIT continental share (fraction of the four 1500 m arrivals from `Penin_India` or
  `IGP_E_India`) + anomaly of the day's marine share.
- Metric: held-out paired squared error M1 − M0, mean, 95 % interval by bootstrap over weeks.
- **Adopt a B term only if** the interval lies entirely below zero. Otherwise descriptive (the expected outcome, given
  F.136: GEOS-CF carried all of the regional towns' day-to-day signal).
- Q3b (only if Q1 says moderate or not robust): rebuild the class with HYSPLIT and score the B construction against the
  CEA held-out anomaly, paired with the W2 class. Descriptive.

## Outputs

`scripts/hysplit_batch.py` (runs, idempotent, one tdump per arrival time and mode) → `data/processed/hysplit/runs/`;
`scripts/hysplit_origin_check.py` → `data/processed/hysplit/origin_check.json` and `endpoints.parquet`. Ledger entry
F.156; physics plan status row.
