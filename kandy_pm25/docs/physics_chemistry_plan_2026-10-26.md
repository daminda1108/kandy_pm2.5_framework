# Physics and chemistry plan for the Kandy model — 2026-10-26

From the forensic audit (ledger F.152) and the ENS4222 notes (`references/library/ENS4222Notes.pdf`, Parts 5, 6, 8).
**Rule for every item:** physics enters only where data can falsify it. Each item gets a short spec committed **before**
scoring, a test on data it was not fitted on, and a decision rule written in advance. Model changes from adopted items are
batched into **one rebuild from the chain head** (gotcha #109), then propagated to the four targets (gotcha #55). Thesis A
is frozen, so an adopted change enters only as an error correction in `CHANGELOG_thesis.md`, and only if you agree.

## Data inventory (checked 2026-10-26)

| data | what is there | gap |
|---|---|---|
| CEA Kandy AAQMS, public endpoint | hourly PM2.5, PM10, O3, CO, NO2, SO2; 30,934 h, 2019-01 → 2026-10 (2021-07 → 2022-09 missing) | **no meteorology** (only under the R&D agreement); PM2.5 instrument unknown |
| CEA days not yet used | **none in 2019–2023**: 2019-01 → 2021-06 is input, 2022-10 → 2023-08 is held out | 2024–26: ~6,700 h, usable as level-free monthly ratios |
| NBRO Kandy (Nirmani 2025, digitised) | 578 daily values, 2021–22 | digitising error ~±4 % in the annual mean |
| KOALA (Senarathna 2024) | 2019 hourly and monthly regression tables (NIFS) | hourly data never obtained; multi-site archive requested (draft B) |
| FECT raw (PurpleAir) | cf_1, A/B channels, **sensor RH and temperature**, 2018 → | sensor RH is read inside the casing, biased low |
| ERA5 / ERA5-Land drivers | BLH, u10, v10, t2m, d2m, t925, tp in `inference_grid_{2019..2024}` | t925 at 31 km does not resolve the valley inversion |
| GEOS-CF on Earth Engine | hourly surface **sulfate, nitrate, OC, SOA, BC, dust, sea salt** (`PM25{su,ni,oc,soa,bc,du,ss}_RH35_GCC`) | not pulled yet (local CSV has the total only); GEE `kandypinn` is quota-restricted until **1 Nov** |
| EDGAR v8.1 | PM2.5 by sector, 2019/2022 (`data/external/edgar_v81/`) | 7× below the box-implied local excess (F.146) |
| Composition | Seneviratne/Katugastota PMF (F.66: traffic 7.6 %, biomass 14.1 %) | no Kandy speciation series |
| ARL NCEP/NCAR reanalysis (HYSPLIT met) | `scripts/download_arl_reanalysis.py`; 1 partial file | 2019–2023 = 60 files ≈ **7.4 GB** → a free-data day |
| HYSPLIT, aerosol thermodynamics | not installed | HYSPLIT from NOAA ARL (free); thermodynamics package to verify before use |

## Status (2026-10-26, F.153)

| item | result |
|---|---|
| 1 seasonal amplitude | CEA 2024–26 confirms (A2 +0.036 [+0.018, +0.063]); NBRO 2021–22 does not (its own swing 4.5×) → **not adopted**; open: which record's swing is right (2022 fuel crisis in NBRO's years) |
| 3 stability-conditioned hours | no gain (S0 − S1 −0.0011 [−0.0034, +0.0013]); night/midday non-monotonic in ERA5 inversion class |
| 2 humidity growth | κ fitted 0.02, below the 0.1–0.9 range for atmospheric PM → mechanism not supported |
| 4, 5 | waiting: GEE reset 1 Nov; ARL download 27 Oct + HYSPLIT install |

**Item 1 update (F.154):** on the same days CEA and NBRO agree on the seasonal contrast (not the instrument); NBRO's large
2021 swing is the Aug–Sep 2021 curfew. CEA's swing varies by year (3.1 in 2019 → 1.8–2.0 from 2022) while the field's is
fixed at 3.3–3.4×. **Done (F.155):** season carried by the background (zero-fit) beats the fixed shape in 6/6 periods and beats scaled CAMS on
held-out days. **Registration drafted:** `docs/prereg_background_season_DRAFT_2026-10-26.md` (not lodged). **Next:** confirm on unseen CEA data; then one
rebuild from the chain head with the FECT seasonal sharpening removed.

## The plan, in order

### 1. Seasonal cycle in the background, not the whole level (Part 8.4 mass balance) — **do first**
- **Physics.** In the additive form PM = B + E, a steady local increment E damps the core's relative seasonal swing:
  A_core ≈ (1 − f)·A_B + f·A_E. The anchor is sharpened to the FECT sensors' seasonal cycle (Mar 1.68 / Aug 0.55), which
  sit outside the core, so the field swings 3.4–3.8× where CEA swings 1.8–2.2× (F.152).
- **Variants (registered together):** (a) one amplitude exponent a on the field's seasonal climatology (F.152: a = 0.375);
  (b) **physical form:** sharpen B seasonally (regional shape) and leave E's season to ventilation and emission timing.
- **Data:** all on hand (T, B v2, field, CEA daily, NBRO digitised, CEA 2024–26).
- **Test (untouched for this question):** NBRO 2021–22 daily (level-free: each series divided by its annual mean) and CEA
  2024–26 monthly ratios. Primary metric: paired squared error of the month-normalised series; secondary: monthly
  max/min ratio against the record's.
- **Decision rule:** adopt (b) if it beats the delivered field on both sets with intervals excluding zero; (a) only if (b)
  fails and (a) passes; otherwise keep production and report F.152 as a located defect.
- **Effort:** spec + test 1 day; rebuild + propagation 1 day.

### 2. Humidity growth in the low-cost records (Parts 5.5, 6.2)
- **Physics.** Particles take up water at high RH; low-cost optical sensors measure the wet particle. κ-Köhler:
  PM_dry = PM_wet / (1 + κ·(ρ_w/ρ_p)·RH/(100 − RH)). Nights are humid, so a growth artefact would push low-cost nights up,
  which is what FECT and KOALA show (night above midday) and CEA does not (F.150).
- **Data:** FECT raw cf_1 + sensor RH/T (on hand), ERA5-Land RH (on hand), CEA hourly as the reference. **Ask CEA** (already
  in the letter): PM2.5 method and inlet heating. κ prior for urban aerosol from the literature (to verify against the source
  before use, gotcha #113).
- **Test:** fit κ on CEA input period by matching the hour-of-day shape of corrected FECT to CEA; score the held-out
  night/midday ratio and hourly coverage. F.143 (Barkjohn with hourly RH) made things worse, so the decision rule must
  beat the current constant-RH label at CEA.
- **Decision rule:** adopt only if the held-out hourly error at CEA improves with the interval excluding zero.
- **Effort:** 1–2 days. Changes the training labels → full rebuild.

### 3. Valley stability and drainage (Parts 6.4, 6.8)
- **Physics.** At night cold air drains down the slopes. The notes predict the floor fills like a tank; CEA shows nights
  *cleaner* than midday, and ERA5's mixing height has almost no hold on the excess (elasticity 0.08, F.144). The inversion
  index Δθ = t925 − t2m + Γ·Δz does better (R² 0.019 vs 0.007).
- **Change.** Let the hour-of-day factor depend on stability: replace the fixed CEA hour factors (F.137) by factors
  conditioned on Δθ class (Pasquill-style, Part 6.5) and wind; a three-class version keeps the parameter count small.
- **Data:** ERA5 t925/t2m/u10 (on hand for 2019–2024); CEA hourly. **CEA wind speed and direction at the station** (under
  the agreement) would test drainage directly; WindNinja drainage fields exist for the spatial side.
- **Test:** held-out CEA hours 2022-10 → 2023-08: hourly error and coverage, especially above 35 µg/m³ (0.77 now) and in JJA
  (0.71).
- **Decision rule:** adopt if hourly paired error improves (interval excludes zero) and episode coverage does not fall.
- **Effort:** 2–3 days.

### 4. Background composition: secondary vs primary aerosol (Parts 5.4–5.5)
- **Physics.** Sulfate is always in the particle; ammonium nitrate shifts to the particle in cool, humid air (night,
  NE monsoon); SOA forms by oxidation. Splitting B into secondary and primary parts says what "background" is, and whether
  the local increment is local primary or local secondary formation (f ≠ source apportionment).
- **Data:** GEOS-CF species via Earth Engine (small point series; run after the 1 Nov quota reset); CEA SO2/NO2 as local
  precursor checks; PMF composition (F.66) as the only measured composition.
- **Uses and tests:** (a) nitrate diurnal/seasonal phase in GEOS-CF vs the CEA night excess; (b) secondary share of B vs
  the PMF secondary share; (c) whether a humid-season nitrate term explains residual B error (paired test, held out).
- **Decision rule:** interpretation first (thesis discussion, f); a model term only if (c) passes.
- **Effort:** 2 days after the pull. Thermodynamic modelling (ISORROPIA-type) needs NH3 and is **not** planned unless a
  verified package and NH3 field exist.

### 5. Air-mass history: back-trajectories (Parts 1.6, 6.8; ENSO P6 also uses it)
- **Physics.** The regional background is advected (F.15); trajectories show where the air came from (Indo-Gangetic
  plain in the NE monsoon, the ocean in the SW monsoon).
- **Data:** ARL reanalysis 2019–2023 (≈ 7.4 GB → a free-data day); HYSPLIT install (NOAA ARL, free).
- **Use:** daily 72-h back-trajectories from Kandy; cluster by origin; test whether origin explains B's day-to-day error
  beyond GEOS-CF (F.136 found GEOS-CF carries all of it so far). Also the transboundary share for the thesis.
- **Decision rule:** a B term only if the held-out paired error improves; otherwise descriptive.
- **Effort:** 1 day setup + 2 days analysis.

### 6. Emission closure (Part 8.4) — parked
The box-implied local excess is 7× EDGAR (F.146), unresolved between ventilation over a sheltered basin, secondary mass
and inventory gaps. Items 3 and 4 shrink the first two; a bottom-up inventory (vehicle counts, fuel and firewood use)
needs agency data and is not planned now.

### Closed (with reasons)
Washout term on the increment (F.145, no held-out gain) · Gaussian plume (diffuse sources, Part 7 fits stacks) · full
chemical transport model (weeks of compute, nothing to validate the map against) · detailed SOA mechanism (no VOC data).

## Schedule

| when | item | needs |
|---|---|---|
| this week | 1 spec + test | nothing new |
| this week | 3 spec (data on hand) | — |
| after 1 Nov | 4 pull (GEE quota) | Earth Engine |
| next free-data window | 5 download (7.4 GB) | user's go-ahead for the download |
| after the CEA agreement | 2 (instrument), 3 (station wind) | CEA reply |
| after 1–3 are decided | one rebuild from the chain head → release, webapp, reports | — |
