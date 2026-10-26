# Spec — year-varying seasonal shape, scored year by year at CEA (written before scoring)

2026-10-26. Exploratory, not registered. Committed before `scripts/year_varying_season_2026_10_26.py` runs.
Follows F.152–F.154: the delivered field's monthly shape is set to one FECT climatology in every year
(`sharpen_T_diurnal.py`: km = obs_m / mm per year), so its seasonal swing is a fixed 3.3–3.4×, while CEA's varies
(3.1× in 2019 → 1.8–2.0× from 2022). Question: does a seasonal shape taken from **time-varying drivers** fit the station
better, year by year?

**Honesty constraint.** Every CEA year has already been looked at (F.152–F.154), and 2019 → mid-2021 fitted β and the
daily cycle (not the seasonal shape). Therefore **every arm has zero parameters fitted to CEA**; that is the safeguard.
A positive result is a candidate for a registered confirmation on the full CEA record under the R&D agreement, not a
production change.

## Data
CEA daily at the station cell (≥ 18 hourly values, `t_local`). Delivered field daily mean at the CEA cell
(`additive_v3`, 2019–2023; `additive_v3_drv`, 2024–2025), background B daily (`B_background_hourly_{y}_v2[_drv]`).
Drivers: CAMS daily (`data/raw/cams/cams_pm25_daily_{y}.csv`, to 2025-08-31); GEOS-CF hourly → local daily
(`data/raw/geos_cf/kandy_geos_cf_{y}.csv`, `PM25_RH35_GCC`, UTC stamps), 2019–2025.

## Arms (each keeps the field's annual mean and its within-month daily anomalies; only the seasonal shape changes)
For calendar year y and month m, with means over the days of y on which the driver exists:
- **V0** delivered field.
- **V1 CAMS shape:** V1 = field × [R(y,m) / F(y,m)], R = CAMS month mean ÷ CAMS year mean, F = the same for the field.
- **V2 GEOS-CF shape:** as V1 with GEOS-CF.
- **V3 background-only season** (A2 of F.153): E = field − B; E' = E × clip(Ē_year / Ē_month, 0.25, 4); V3 = B + E'.
All three are computed from the drivers and the field alone.

## Scoring periods (CEA coverage), each normalised by its own mean over matched days
P1 2019 · P2 2020 · P3 2021-01 → 2021-06 · P4 2022-10 → 2023-08 · P5 2024 · P6 2025-01 → 2025-08.
A day enters only if CEA and all four arms exist.

**Primary metric.** Level-free daily squared error (prediction ÷ period mean − observation ÷ period mean)²; paired
advantage V0 − Vk (> 0 = arm better). Per period, and pooled over all periods; 95 % interval by resampling calendar
months (blocks), 4,000 draws, seed 20261026.
**Secondary.** Monthly max/min per period, each arm against CEA; daily r.

**Decision (written now).** An arm is **supported** if its pooled interval excludes zero **and** its point advantage is
≥ 0 in at least 5 of the 6 periods. Among supported arms, the zero-fit physical arm V3 is preferred if its pooled
advantage is within 20 % of the best; otherwise the best. Supported ⇒ candidate for a registered confirmation and a
rebuild (season taken from drivers instead of the FECT climatology); not supported ⇒ F.152–F.154 stand as a located,
unresolved defect.
