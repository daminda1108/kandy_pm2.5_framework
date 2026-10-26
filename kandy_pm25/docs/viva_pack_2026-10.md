# Viva and defence pack — Thesis A (Kandy PM2.5)

Prepared 2026-10-21 against the frozen thesis (`#writing/build/a/thesis.md`). Every number below was checked
against `CONTEXT.md`, the thesis's generated text, or the data files named beside it; none of the retired numbers
of `CONTEXT.md` §8 appears except where it is explicitly marked as retired. Section and table numbers refer to
the assembled thesis.

**How to use this.** Each section follows the order of the thesis and has five parts: what it is, why this
choice, its weakest point, the questions most likely to be asked with a model answer, and where the code lives.
The model answers are written to be said in your own words. They concede limits wherever the evidence is thin;
an examiner rewards a clear concession far more than a defended overstatement. The last two sections are the
cross-cutting hostile questions and a one-page sheet of 25 numbers.

**The thesis in three sentences (have this ready for "summarise your work").** The thesis reconstructs hourly
PM2.5 over Kandy at 1 km for 2019–2023 as a uniform regional background plus a local increment that is spread
over the basin by an assumed pattern, and the basin mean is the only part constrained by data. Checked against
the one regulatory station on days not used to build it, the field has the right multi-year level, follows the
station's day-to-day sequence about as well as scaled CAMS reanalysis, and has the right daily timing; its spatial
pattern is a stated prior that nothing available could test. A cross-city study of what each extra observation is
worth found that the value of a station lies mainly in its reading reaching the estimate every day, not in its
kind, and that a handful of stations gives a city its level and its days but not a neighbourhood map.

---

## 1. The temporal anchor T(t) (thesis §2.2.2, §2.2.8)

### What it is
T(t) is the basin-mean concentration for every hour. Because the spatial pattern has unit mean, T(t) *is* the
field's city mean. It is built in a chain:

1. **Prior:** GEOS-CF hourly PM2.5 over the basin, scaled to the sensors by one ratio and a per-sensor offset.
2. **Learned correction:** LightGBM learns the residual (sensor − scaled prior) for the two FECT low-cost sensors
   (Akurana ~460 m, Hantana ~738 m; both valley/slope, not highland). Predictors are **exogenous only**: ERA5
   meteorology, CAMS raw PM2.5, MAIAC AOD, TROPOMI NO₂, calendar, solar geometry, sensor identity. **No lagged
   concentrations.** Three quantile heads (q05, q50, q95).
3. **Conformal wrap:** outer quantiles widened by conformal calibration in strata of month × six-hour block, from
   predictions with one month of one sensor withheld at a time.
4. **Satellite level:** each year shifted so its annual mean equals the van Donkelaar basin **area** mean.
5. **β to CEA (F.132):** the level multiplied by **β = 0.80 [0.70, 0.92]**, the ratio of CEA's mean to the field's
   mean at the station cell over 608 days, January 2019 → June 2021 (30-month block bootstrap).
6. **Sharpening:** hour-of-day and month factors map the damped model climatology onto the sensor climatology;
   annual mean restored. Since F.137 the hour factors are refitted to CEA (same window); month factors still FECT.
7. **Interval widening (F.137):** spread of the outer quantiles about the median × **1.55**.

### Why this choice
- **Lag-free over lagged.** A model with observed-PM lags (the old blend, R² 0.581) scores better on hours a sensor
  saw, but it cannot predict hours no sensor saw — most of the record. It is a nowcaster, and lag-1 persistence
  beats it. The lag-free model is what a reconstruction needs.
- **Residual on a physical prior.** Two sensors cannot teach a model regional episodes; GEOS-CF carries them. The
  learner only corrects the prior.
- **Area anchor, not a floor point.** An earlier version forced the basin mean to KOALA (~24.5, a valley-floor 2019
  point) and over-predicted the ridge about twofold.
- **Multiplicative β, not additive.** A fixed downward shift of the needed size pushed about 4.5 % of hours below
  zero; a factor keeps shape and positivity.

### Weakest point
Hourly skill is modest: **leave-one-month-of-one-sensor-out R² 0.327, RMSE 9.87 µg/m³, pre-conformal coverage 0.717**
(daily r 0.69, monthly r 0.89 against FECT, in-sample in the sense that FECT trained it). The anchor is calibrated
on FECT three ways and on CEA's first 30 months three ways, so neither record validates it in those windows. The
level rests on one station, and a single year's level is uncertain by roughly ±15 % (single-year factors 0.74–1.03).

### Likely questions
- **"Why should I believe an R² of 0.33 is useful?"** — Most of the anchor's value is at daily and seasonal scale,
  which is what the later checks test. Hourly, it is weak and I say so; it is the honest score of a model that
  never sees a concentration from an earlier hour. The lagged variant's 0.58 is not evidence for this model.
- **"You fitted β to the station you then validate against. Isn't that circular?"** — It would be if I scored the
  same days. β was fitted only on January 2019 → June 2021; the check is the 250 days from October 2022 to August
  2023, which were not used. On those days the level is −1 % (interval about ±20 %). The cost is that the station's
  early record is no longer a check, and I state that.
- **"One factor for five years and the whole basin?"** — It corrects the multi-year mean, not each year: per year
  the delivered field is +2, +4, −11, −22, +9 % against the station. And it is fitted at one cell and applied to the
  basin, so it assumes the modelled cell-to-basin relation is right. It is a provisional basin-level correction,
  not a measurement of the basin mean.
- **"Why not just calibrate the whole model to CEA?"** — Then nothing at Kandy would be left to check it. I used the
  minimum — a level, a daily shape and an interval width — and held the later record back.
- **"What does sharpening do, and is it legitimate?"** — Tree models regress to the mean and damp the daily and
  seasonal swings. Sharpening rescales the climatology only, preserving each year's mean. Its assumptions: hour and
  month factors are independent, and the valley and ridge sensors share one profile. It is also not idempotent,
  which is why the code refuses a second run.

### Code
`kandy_pm25/src/stage1_satml/models/train_lgbm_v3.py` (lag-free heads), `.../models/conformal_v3.py`,
`.../models/predict_T_anchor_v3.py` (chain + re-anchor), `.../features/vandonkelaar.py` (`LEVEL_ANCHOR="cea_split"`,
reads `data/processed/stage1_v3/cea_level_beta.json`), `kandy_pm25/scripts/kandy_cea_level_calibration.py` (β fit),
`kandy_pm25/scripts/sharpen_T_diurnal.py` (`DIURNAL_TARGET="cea_split"`), `scripts/kandy_diurnal_cea_scenario.py`
(hour factors), `scripts/kandy_interval_widen_fit.py` → `data/processed/decomp/interval_widening.json` (k = 1.55).

---

## 2. The background B(t), the coherence cap and the local fraction f (§2.2.3, §2.2.7, §3.2.4)

### What it is
B(t) is the part arriving from outside the basin, uniform over the 15 km domain, daily resolution.
1. **Annual level:** a fraction of the same (β-scaled) satellite area level, starting from a literature value
   (~three quarters regional).
2. **Daily series by air-mass origin:** 850 hPa back-trajectories classify six-hourly arrivals as marine (fixed
   floor 6.5 µg/m³) or continental; continental level solved so the annual mean is kept; day-to-day shape from the
   GEOS-CF basin daily mean within each class.
3. **Coherence cap:** each day, B ≤ (1 − F_min) × that day's minimum hourly T, with **F_min = 0.02**.

The local fraction is **f = 1 − ⟨B⟩/⟨T⟩** per year (ratio of annual means), averaged over 2019–2023:
**0.505** (years 0.490–0.525). Mean background **7.57** µg/m³ (6.48 in 2021 to 8.49 in 2023).

### Why this choice
Local sources emit at every hour, so at an emitting location the local increment should not be negative. Before
the cap, B exceeded T in **28.9–40.6 %** of hours (mean 34.2 %), each rendering flat with zero local share at the
traffic core. A background above the total is far more readily explained by an over-estimated background than by
a real state of the atmosphere. The cap replaced a literature-taken f near a quarter, which measured something else.

### Weakest point
f is **a property of the decomposition, not an identified quantity**: 0.447–0.518 across day-boundary and
floor-statistic choices, **0.565** with a 48-hour window, **0.540** under the hourly-RH label (F.143). It depends on
T's daily amplitude, because the cap binds at the daily minimum — so refitting the nights to CEA (F.137) moved it
from 0.479 to 0.505. The production day is a UTC day (05:30–05:29 local), splitting the Kandy night. The background
series has only one direct check and that is after the delivered years (2024–25): r 0.49, within-month 0.54 against
regional towns versus 0.79 for the Kandy station itself, all of it from GEOS-CF; the air-mass class adds nothing to
the daily sequence.

### Measured at the station (F.134, §3.2.4)
Two routes, specified in writing before scoring: urban excess over the **cleanest** regional IQAir town **0.36
[0.25, 0.46]** (a lower bound; over the median town 0.20); combustion-tracer (CO) intercept **0.53 [0.48, 0.59]**
(biases both ways; not an upper bound). Model at the station cell on the same basis 0.53–0.56; held-out tracer
0.51 vs model 0.53. Context, not bounds: 2020 curfew drop 0.40 (weather-adjusted); Katugastota PMF ~0.3 local
primary (a floor).

### Likely questions
- **"Is f = 0.505 the share of pollution Kandy could remove by acting locally?"** — No. It is the increment's share
  under this decomposition. The increment includes locally formed secondary aerosol of any origin and excludes
  aerosol formed regionally. It is not a source apportionment and not a confidence interval.
- **"Your cap is a theorem?"** — No, and the thesis says so. It is a non-negativity constraint justified as a
  modelling choice; transport, mixing and a constructed background sit between continuous emission and T − B.
- **"How do you know 0.505 is right?"** — I do not. It is consistent with the measured 0.36–0.53 at the station,
  at the upper end, and the urban-increment route suggests it may be somewhat high. An exact value needs a rural
  upwind reference monitor, which no network provides.
- **"Why should the background be uniform over 15 km?"** — It is mostly a definition: anything that varies across
  the domain is assigned to the increment. The supporting evidence is that the background is nearly inert to the
  daily boundary-layer cycle (dilution exponent 0.054 vs 1 for local accumulation), and a model-based chemistry
  check finds continental air more aged. A denser network would test it first.
- **"Why did f change three times during the project?"** — 0.244 came from literature before the cap; 0.48 from the
  cap with the sensor-shaped nights; 0.505 after the nights were refitted to the station. Each change followed a
  documented cause, and the current value is quoted with its sensitivity.

### Code
`kandy_pm25/scripts/build_additive_field_v2.py` (`build_B_v2`, `F_MIN = 0.02`, the coherence cap block, `widen`,
`assemble_v2`), `scripts/kandy_background_cap.py` (mass-conserving cap), `scripts/kandy_f_sensitivity.py`
(→ `data/processed/decomp/f_sensitivity.csv`), `data/processed/decomp/kandy_partition_v2.csv` (per-year B, f),
`scripts/tests/test_local_fraction_consistency.py`, `scripts/background_regional_check.py`,
`scripts/local_fraction_e1.py` (urban excess) and `local_fraction_e2.py` (tracer intercept).

---

## 3. The local pattern P (§2.2.4, §2.2.5, §3.3.4)

### What it is
P = S_emit × M, renormalised to unit spatial mean every hour. Neither factor is fitted to Kandy concentrations.
- **S_emit:** the 2019–2023 mean 1 km van Donkelaar surface over the domain, normalised to mean 1 (about ±10 %).
- **M = 1 + κ · w(BLH) · c(x, y):** c = standardised index of how far each cell lies below the surrounding terrain;
  w = trapping weight, 1 when the boundary layer is far below the ridges, 0 above the effective ridge height
  (300 m). **κ = 0.15**, a physical prior.
- **Removed:** the dispersion step (traffic emission surface from road-network centrality × COPERT emission factor,
  carried through WindNinja winds). It stays as a scenario only.

### Why this choice
The construction scored in ten analogue cities is the undispersed one. Dispersion is physically motivated but on
identical held-out stations in ten cities it **lowered** rank from **0.371 to 0.274**, improved on the raw surface in
only 3 of 10 cities, and widened a contrast that was already too wide (station ratio 1.27 vs surfaces 3.98 / 5.77).
The surface's job is only shape: the level is carried by T(t), so an error in P is an error in *where*, never *how much*.

### Weakest point
**The pattern is assumed and untested at Kandy.** In ten cities it ranks withheld monitors at a median **0.392**, no
better than a free built-up land-cover layer (0.393). At the CEA station it lifts the cell **3.8 %** above the basin
mean and adds nothing detectable (paired −2.3 [−6.4, +1.1], F.140). κ cannot be identified because confinement and
the emission surface both peak on the same valley floor. At the one NBRO site the dispersed field matched annual
means better — noted, not used to choose.

### Likely questions
- **"So your 1 km map is decoration?"** — The map is a stated prior, and every figure caption says so. What the
  data constrain is the basin mean and its timing. The pattern is useful to show the construction and is bounded in
  its harm by the unit-mean condition; it is not a validated ranking of neighbourhoods.
- **"Why remove a physically better step?"** — Because it did worse on every cross-city comparison, on two
  independently selected sets of cities. Physical sophistication and predictive skill did not improve together, and
  a prior that can be refuted and then removed is not an arbitrary prior.
- **"Why κ = 0.15?"** — It is a prior. The controlled experiment (section 8) shows the station cannot constrain it;
  it sets the map's night contrast and nothing that was measured.
- **"Traffic is only 7.6 % of PM2.5 mass at Katugastota. Why a traffic surface?"** — The delivered pattern is no
  longer the traffic surface. And what is measured is that traffic sets the local increment's sub-daily timing,
  not its mass; the old "~90 % vehicular" provenance is refuted and I do not use it.

### Code
`kandy_pm25/src/stage1_satml/decomp/build_s_emit.py`, `.../decomp/build_m_confinement.py`,
`kandy_pm25/scripts/build_additive_field_v2.py` (`PATTERN="undispersed"`), `.../decomp/terrain_transport.py` and
`.../decomp/build_traffic_emission.py` (the retired dispersion scenario), `scripts/r2b_dispersion_benchmark.py`
(0.371 / 0.274 / 0.393), `scripts/kandy_cea_uniform_field.py` (pattern at the station).

---

## 4. The increment split, the ε floor and the T-lock (§2.2.1, §2.2.6)

### What it is
$$\mathrm{PM}(x,y,t) = B + \max(T-B,0)\,P + \min(T-B,0) + \varepsilon(t)\,(P-1), \quad \varepsilon(t)=\max(0,\varepsilon_0-\max(T-B,0))$$

- **Split:** only the accumulation above background is spread by P; ventilation below background is uniform.
- **ε floor:** a bounded, mean-zero term that restores a little structure on well-ventilated hours, which would
  otherwise be perfectly flat. ε₀ uses a relative form (0.398 × the city's mean accumulation amplitude, transferred
  from Medellín); the shipped value is in `data/processed/decomp/additive_v3_eps.json`.
- **T-lock:** because P has unit mean and ε(P − 1) has zero mean, the spatial mean of the field equals T(t) exactly.

### Why this choice
Without the split, when T < B the increment is negative and a core-high pattern multiplied by a negative number makes
the city centre **cleaner** than the countryside. Against the unconstrained background that happened in **34.2 %** of
hours and **33.3 %** of midday hours — the hours a user looks at — while every mean statistic stayed perfect. The split
takes the midday inversion to 0.0 %. Additive over multiplicative: a multiplicative T·S·M wrongly modulates the
transboundary background by the local pattern.

### Why the core cannot invert
max(T − B, 0) ≥ 0 and ε ≥ 0, and both multiply the core-high pattern; the ventilation term min(T − B, 0) is uniform.
So no term can make the core lower than the edge. Setting ε₀ = 0 recovers the split form exactly (verified, not
asserted).

### Weakest point
The T-lock makes the field's mean equal T(t) — it says nothing about whether the division into B and increment is
right: any other admissible B′ gives a pattern P′ = (C − B′)/(T − B′) that reproduces the same field. ε₀ is not a
transferable constant (fitted values differ ~18–41× across three cities). An earlier build broke the T-lock by about
half a per cent (dispersion factor normalised on its own); it is now enforced by a test.

### Likely questions
- **"What does the T-lock buy you?"** — It stops the assumed pattern changing the level, which is what observations
  constrain; it lets the anchor and the pattern be evaluated separately; and it bounds the harm of a wrong pattern to
  misplacement.
- **"Does it identify the background?"** — No. That is the most important thing it does not do; the background is
  bounded by the cap and by how it is built.
- **"Isn't ε just a fudge?"** — It repairs one diagnosed defect (flat ventilated hours, contradicted by a dense
  network) and is constrained so it cannot change the mean or re-invert the core. Its size is transferred, not
  fitted at Kandy, and is disclosed as such.

### Code
`kandy_pm25/scripts/build_additive_field_v2.py` (split), `kandy_pm25/scripts/build_additive_field_v3.py`
(`build_v3_from_v2`, ε floor; algebra in its docstring), `data/processed/decomp/additive_v3_eps.json`,
`scripts/tests/test_conservation.py` (T-lock).

---

## 5. The observation model and area versus point (§2.3.2, §3.3.5, App. C.2)

### What it is
$$y_k(t) = H_k[C](t) + b_k + e_k,\qquad e_k\sim\mathcal N(0,\ s_{\text{meas},k}^2 + s_{\text{rep},k}^2)$$
H_k maps the field to what instrument k sees (a monitor is near-delta in space; a satellite already areal). b_k is
**systematic** (siting + calibration); s_rep is **random**, from sub-grid variability.

### Why it matters
It is what separates a centring error from a width error. At the FECT sensors the delivered interval covers 88.6 %
but misses lean one way (7.6 % below, 3.8 % above, median offset 3.06); removing each sensor's offset gives 92.5 %.
At CEA, the interval as first delivered missed on both sides — too narrow. Without b_k those two would be confused.

### Weakest point
At Kandy b_k and s_rep are **not estimated** (no co-located reference). The implemented s_rep comes from the field's own
local variability, which is circular; instruments sharing a model cell put the real within-cell dispersion about
**10×** the estimator (panel, 0.141 vs 0.0137 coefficient of variation; an approximate diagnostic, not a correction).

### Likely questions
- **"A city-centre station is a point; your model is a 1 km² mean. How can you compare?"** — Carefully, and with the
  offset carried explicitly. The level comparison at CEA is a point against the cell containing it, and at a
  city-centre station the cell is among the highest in the basin, so a point reading below its cell is hard to explain
  by support alone. The point–cell difference is also why the widened interval is sized for a point and conservative
  for a cell mean.
- **"Why did KOALA's 24.5 not anchor the level?"** — It is a valley-floor point in 2019. Two area products sat
  25–30 % below it and the ridge sensor read about 10.5; forcing the area mean to a floor point doubles the ridge.
- **"Is the 300 m garden transect (110 → 4 µg/m³) evidence your model fails?"** — It shows variation inside one cell
  can be large. The pair sits in a single 998 m cell, was measured on different days, and is PM10, so it illustrates
  sub-grid variation; it does not isolate location, and it does not validate any modelled PM2.5 contrast.

### Code
`kandy_pm25/src/modular/observation.py`, `scripts/kandy_interval_coverage.py`, `scripts/kandy_cea_interval_check.py`.

---

## 6. The validation design: three lines and which records are independent (§2.3, Table 2.2)

### What it is
1. **Kandy records:** do independent measurements at Kandy agree with the level and timing?
2. **Ten-city transfer scorecard:** the complete model built in ten monitored valley/basin cities with only two
   anchor stations, scored against withheld stations (seasonal, diurnal, level, rank — never averaged).
3. **The deployed anchor on the ladder:** placed against the generic sensorless learner in 104 cities on identical
   days and withheld stations.

**Independence (Table 2.2):** FECT sensors — in-sample, not a check. CEA Jan 2019 → Jun 2021 (608 days) — fitted, not a
check. **CEA Oct 2022 → Aug 2023 (250 days) — the only record that is both at Kandy and independent.** CEA 2024–26
(203 days) — independent; the extension fails it. NBRO 2021–22 (digitised) and published low-cost records —
independent, each with its own instrument issues. The cross-city panels are independent of Kandy but do not test it.
KOALA/Senarathna/MAIAC are consistency anchors, never validation.

### Why this choice
Kandy has no spatially resolved reference, so no single line suffices. The ten cities test whether the construction
works where truth exists; the ladder tests how good the anchor is relative to what is achievable at Kandy's budget;
only the Kandy records test Kandy.

### Weakest point
The independent Kandy check is **one station, 11 months**, method and siting undocumented, and its data are
provisional until the CEA academic-use agreement is signed. The ten-city panel is all valley/basin, none coastal, and
its level is set by two anchor stations, so it does not test the satellite level. The seasonal agreement there
(0.943–0.996) is inherited from the anchors: anchors' own climatology 0.986 vs model 0.984, model better in only 4/10.

### Likely questions
- **"Which result would you call validation, in the strict sense?"** — Only the 250 held-out CEA days, and only for the
  basin-level timing and multi-year level at one site. Everything else is a check of the construction elsewhere or a
  consistency anchor.
- **"Your ten-city seasonal r is 0.99. Impressive?"** — Not on its own: the two anchor stations' climatology already
  gets 0.986. The construction carries their seasonal cycle across the city without degrading it and beats the free
  prior (0.915) in 9/10 cities; it adds nothing beyond the anchors.
- **"Why are the two NBRO years 26–30 % above your field?"** — NBRO and CEA disagree with each other by more than
  either disagrees with the model. NBRO's instrument is undocumented; I re-anchored to the regulatory instrument and
  report the NBRO difference.

### Code
`kandy_pm25/scripts/kandy_cea_reference_check.py`, `scripts/kandy_nbro_daily_check.py`,
`scripts/kandy_loso_test.py`, `scripts/score_additive_v3.py` and `kandy_pm25/results/figures/multicity/validation_scorecard.csv`
(ten cities), `scripts/ladder_v2_kandy_model.py` (deployed rung).

---

## 7. The CEA checks (§3.2.3, Tables 3.4, 3.5)

CEA Kandy AAQMS (Bogambara, 7.2906 N, 80.6337 E), public `aq.cea.lk` endpoint, 858 days / 21,525 h in 2019–2023.
Batch-uploaded records are **UTC**, the live feed (from 2025-09) local; established from ozone's afternoon peak.

### 7a. Level (F.131, F.132)
- **Where the excess entered.** On 126 shared days: CEA 17.1, corrected Akurana 16.2 (**−5 %, r 0.89**), T after satellite
  re-anchoring 20.0 (+17 %), field at the cell 20.8 (+22 %). The satellite level at the city cell exceeds CEA by
  23–34 %. So the excess is in the satellite level, not the sensors or the pattern — and the sensor calibration is
  corroborated by a regulatory instrument.
- **Correction.** β = 0.80; held out: **−1 %** (interval about ±21 %) vs **+24 %** at the satellite level; the change in
  daily error is −21 % (−33 to +7) — its interval includes no improvement.
- **Weak point:** per-year errors of opposite sign (2022 −22 %, 2023 +9 %); the extension 2024–26 reads **−40 %** —
  not supported, report 2019–2023 only.

### 7b. Daily cycle (F.130, F.137)
Timing and morning peak matched from the start (peak 07 LT, evening peak, midday dip). **Nights did not:** the station's
deep night is the daily minimum (held-out 0.69 of midday), the sensor-shaped anchor ran 1.17. The hour factors were
refitted to CEA's 2019 → mid-2021 cycle under a rule written before scoring (hourly error must fall, night/midday error
halve, daily r not fall > 0.02). All held: diurnal-shape r 0.712 → 0.980; delivered night/midday **0.77**.

### 7c. Baselines (F.139, Table 3.5) — the most important honesty point
On the 250 held-out days, each baseline given the same calibration data, decision rule written beforehand:

| estimate | daily r | within-month r | RMSE | field's squared-error advantage |
|---|---|---|---|---|
| delivered field | **0.54** | **0.75** | 8.62 | — |
| station month climatology | 0.11 | 0.00 | 9.98 | +25.4 [−6.1, +73.6] |
| GEOS-CF scaled | 0.44 | 0.35 | 8.87 | +4.4 [−18.9, +35.9] |
| CAMS scaled | **0.57** | 0.53 | **7.61** | **−16.3 [−34.4, +1.9]** |

**Say:** the field follows the station about as well as scaled CAMS, better within the month; by squared error it beats
neither, so by the pre-written rule it shows **no day-to-day skill beyond season**. The field keeps the full day-to-day
amplitude (SD ratio 1.01) while the baselines are damped, and at similar correlation a damped series has smaller squared
error. CAMS is also one of the anchor's predictors, so they are not independent.

### 7d. Interval (F.136, F.137, F.140) — see section 11.

### Likely questions
- **"Why didn't your model beat a reanalysis you could download?"** — On these 250 days it did not, by the measure I
  named in advance. Its value is not day-to-day skill over CAMS at Kandy; it is a basin-scale reconstruction with the
  right level, timing and an interval, built by a procedure tested in other cities. I report the null.
- **"Then why not ship scaled CAMS?"** — Scaled CAMS has no hourly shape fitted to Kandy, no interval checked at the
  station, and no transfer test elsewhere; and the within-month agreement is better for the field (0.75 vs 0.53). But
  it is a fair competitor and the thesis says so.
- **"Is 250 days enough?"** — It is enough to locate gross errors (the +24 % level, the 1.17 nights) and not enough to
  pin a single year's level. Intervals are from a week-block bootstrap, and I quote them.
- **"How do you know the timestamps are right?"** — From the gases: ozone peaks at 12 local only after the +5:30 shift of
  the batch records; the live feed's CO cycle matches the batches only without the shift.

### Code
`kandy_pm25/scripts/pull_cea_kandy_aqms.py` (`t_local`), `scripts/kandy_cea_reference_check.py`,
`scripts/kandy_cea_attribution.py` (F.131), `scripts/kandy_cea_level_calibration.py`, `scripts/kandy_diurnal_cea_scenario.py`,
`scripts/kandy_cea_baseline_tournament.py` (F.139), `scripts/kandy_cea_uniform_field.py`.

---

## 8. The controlled experiments F.142 and F.143 (§3.2.3, §3.2.8, Table 3.8)

### What they are
Each rebuilds the chain with one input changed and everything else fixed; each control reproduces the delivered product
exactly (parity 6.7e-6 and 0.0); each was specified (spec `246a89a`) before scoring.
- **F.142 κ:** κ ∈ {0, 0.15, 0.45}. CEA held-out daily r 0.54 at all three; paired daily error vs the prior +0.9
  (−0.2, 2.2) at κ = 0 and −1.4 (−3.9, 1.0) at 0.45. The map moves: night P90/P10 **1.05 → 1.09 → 1.25**, annual
  1.06 → 1.07 → 1.15; exposure uplift 5.2–6.5 %.
- **F.143 hourly-RH label:** the FECT record re-corrected with hourly ERA5 RH in the Barkjohn equation, anchor rebuilt
  from training. Label nights 1.16 → 0.95 of midday. At CEA: daily r 0.54 → 0.51, RMSE 8.58 → 9.19, paired squared error
  **+10.8 [+6.8, +15.1]** worse. Rule: replace only if daily error falls with an interval excluding zero → **constant RH
  kept**. f would be **0.540**.

### Why
κ and the humidity correction were the two choices external reviewers flagged as unexamined. A controlled rebuild from
the chain head is the only way to measure them without the non-idempotent shortcuts that once produced a stale field.

### Weakest point
κ is **untestable with one station**: the night contrast of the map is a property of the prior. F.143 shows which
correction the station favours *within this construction*, not which is physically right — the station is not
co-located with the sensors, and the CEA-fitted hour factors were held at delivered values (favouring the constant-RH
column on the two hourly rows).

### Likely questions
- **"The hourly-RH correction is physically better. Why keep the worse one?"** — Physically motivated is not the same as
  better here: rebuilt, it tracks the reference worse, with an interval that excludes zero, and that was the rule. The
  collocation in the future-work programme is designed to settle it.
- **"If κ moves nothing measurable, why keep it?"** — It expresses a physical expectation about night-time valley
  accumulation. I keep it as a declared prior and state that the map's night contrast inherits it.

### Code
`kandy_pm25/scripts/exp_kappa_controlled.py`, `kandy_pm25/scripts/exp_rh_label_controlled.py` (sandbox
`data/processed/experiments/rh_kappa_2026-10-20/`).

---

## 9. The information ladder, registration and the F.124 correction (§3.4, App. A)

### What it is
A sequence of **nested information budgets** scored in many cities against withheld stations: sensorless rung (`Bud0`:
reanalysis, 60 static geographic predictors computed at random urban-centre points, raw MAIAC; fitted leave-one-city-out;
68 predictors) → first two stations → stations **three to six** → background series (the daily **10th percentile of the
same network's other stations**, not rural). Budgets are asserted in code both ways (`require` / `require_covers`).
Loss: out-of-sample daily RMSE of the city mean (a predictive-value surrogate, not decision-theoretic VoI), plus
exceedance balanced error at 15 µg/m³. Per-city medians over 21 splits × 5 seeds, paired within city, two-level
cluster bootstrap (network-within-country, then city).

**Registered confirmation (OSF `ueyfr`, 72 fresh cities, frozen code):** first two **+8.53 % [3.07, 25.1]**; stations 3–6
+0.22 points (inside the equivalence bound); background **+41.1 %**; H4/H5 "background ahead of first two" +24.6 / +59.3
points — **as constructed only**.

**F.124 (external code review, post hoc):** the rungs were not like for like. The first stations entered only as an
intercept-and-slope recalibration and never reached the day's prediction; the background was read on the day. Used
the same way (100 cities, registered split, parity 2.8e-14): first two read on the day **+58.8 % [44.9, 69.0]**,
background +57.7 %, **background − first two −0.22 [−0.60, +0.04]**. Station-count sweep (86 full-network cities): one /
two / five stations read daily **−42 / −53 / −58 %** daily error; as recalibration only ≈ **−11 %** flat at every count.

### Why this design
Nesting means withholding a stream reproduces the lower tier exactly, so a difference is about what the model may see,
not a change of model. Coverage checks exist because an earlier sensorless tier used only one of its three admitted
streams, inflating every gain above it. Split-averaging exists because a single split once produced a headline that
excluded zero in only 3 of 20 re-splits.

### Weakest point
The registered ordering was a construction artefact, and the corrected design is **post hoc** (not registered; the
archives no longer hold enough fresh dense networks to register it). Panels are mostly temperate and reference-grade;
only four confirmation cities are tropical; the latitude moderator was undetectable. No cost enters the ladder.

### Likely questions
- **"Your registration was wrong. Why should I trust the rest?"** — The registration was run exactly as written; its
  flaw was that two arms differed in how they used data as well as in what they saw. I learned that registration
  fixes how a test is run, not whether its arms differ only in the factor under test. I quote H1–H5 as constructed and
  carry forward only the re-analysis result, labelled post hoc.
- **"So what is the actual finding?"** — For a daily city-mean estimate, a station's value lies in its reading reaching
  the estimate each day (about +58 %) rather than in a one-off calibration (about +9–14 %), and the kind of station —
  local or background — makes no resolvable difference when used the same way.
- **"Why is stations three to six ≈ 0? Doesn't that say more stations are useless?"** — It is close to guaranteed by
  design: two stations already pin a two-parameter recalibration over hundreds of days. Read daily, the second
  station adds +4.5 points over the first, and the curve flattens after a handful.
- **"What is this 'value of information' formally?"** — Not the decision-theoretic quantity; it is the reduction in
  out-of-sample daily RMSE at a fixed position in a fixed ordering, for a stated use. I use the shorter phrase
  informally and define it.
- **"How does the Kandy anchor do on the ladder?"** — With its two stations' record covering the scored period it cuts
  daily error 32.7 % [25.9, 41.9] vs the sensorless learner (r 0.864); where they did not observe the period, 4.8 %
  [−2.8, 25.8] — no better than recalibration. Most of Kandy's record is the second case.

### Code
`kandy_pm25/src/modular/budgets.py`, `tiers.py`, `shrinkage.py`, `schemas.py`; `kandy_pm25/scripts/ladder_v2.py`,
`ladder_v2_confirm.py` (registered), `ladder_v2_review.py` (F.124 like-for-like), `ladder_v2_review_k.py`
(station count), `ladder_v2_fullnet.py`, `ladder_v2_kandy_model.py`; tests `scripts/tests/test_budget_covers.py`,
`test_ladder_v2_parity.py`. Register: `kandy_pm25/docs/programme_test_register.md` (regenerate; never type counts).

---

## 10. The spatial learning curve and the spatial ceiling (§3.3, App. B)

### What it is
- **Ceiling without stations:** six negative searches for learnable within-city structure; the registered sixth
  (OSF `2jyfg`): learned pattern 0.286 vs the strongest free predictor (built-up fraction within 2.4 km) 0.309 across
  46 cities — **a learned pattern beats it by no more than 0.13** in rank correlation. Pooled spatial ρ ≈ 0.2–0.28
  across lines; a full LUR set moved it +0.273 → +0.275.
- **Resolution refuted (registered):** solver at 94 m vs 238 m moves the paired ratio 1.17 → 1.14 and rank 0.385 → 0.383.
- **Support:** within-cell spread **1.27** exceeds between-cell spread **1.05**; skill peaks at a 2.4 km buffer.
- **Spatial learning curve (OSF `rqn4y` + amendments; full records `fu59b`):** with 3–8 stations, neither kriging,
  LUR, IDW, neural processes nor a tabular foundation model ranked held-out sites usefully in the typical city. After
  a Holm correction only **3 of 23** cities cross the raster (registered first-pass rule said 15/23 — retired). Siting
  by design vs random 0.0 [−0.049, +0.046]; tropical − other −0.22 [−0.45, +0.02]; detection limits **0.35 / 0.51**.
  A satellite PM2.5 surface ranks sites at 0.125.

### Why this design
Each test states what it could detect; earlier nulls could only have found residual correlations of 0.65–0.96, so they
were uninformative about moderate effects. Pairing within city, and the post hoc noise analysis, prevent a first-pass
crossing rule on 10-site correlations from being read as a result.

### Weakest point
Large detection limits: only large effects are excluded. The benchmark is the strongest predictor *assembled*, not a
mathematical bound. Only one deep-tropical dense network (Bangkok). "Established within its detection limit" is the
strongest honest wording.

### Likely questions
- **"Isn't this just 'we didn't have enough data'?"** — Partly, and the detection limits say how much. But the support
  result is structural: most variation is inside a 1 km cell, so no kilometre-scale product could rank it, however built.
- **"Would ten sensors in Kandy give you a map?"** — On this evidence, a handful gives the city's level and days, not its
  neighbourhoods. A network can still test the map: predictions frozen in advance, tests chosen for their power — that is
  the continuation programme.
- **"Can a user ask anything spatial of your product?"** — The range a cell spans, yes; a ranking of neighbourhoods
  against what a monitor would read, no.

### Code
`kandy_pm25/scripts/spatial_curve_*.py` (registered pipeline), `spatial_curve_fullrecord.py`,
`spatial_curve_reanalysis.py` (Holm, detection limits), `spatial_curve_satellite_benchmark.py`; learned-pattern null
`kandy_pm25/src/stage1_satml/decomp/build_s_learned.py`.

---

## 11. Uncertainty and coverage (§3.2.7, §2.3.2)

### What it is
Hourly 90 % nominal interval: conformal quantiles of T (month × 6-h strata), widened ×1.55, plus the spread of the
pattern; the background enters as a fixed band. Fitted on CEA 2019 → mid-2021 (calibration coverage 0.902) and checked
on later hours.

| check | coverage |
|---|---|
| CEA held-out hourly, as first delivered | **68.7 %** (13.6 % below, 17.7 % above → too narrow, needed ×1.86) |
| after diurnal refit only | 71.4 % |
| **delivered, held-out hourly** | **87.1 %** (4.5 % below, 8.4 % above); daily means 95.2 % (overstated: averages hourly quantiles) |
| held-out hours with CEA > 35 µg/m³ (628 h) | **77.1 %**, every miss above |
| south-west monsoon (JJA) | **71.1 %** |
| FECT sensors (in-sample) | 88.6 %; one-sided misses; 92.5 % after removing each sensor's offset |
| ladder, deployed chain, daily | 0.696 reconstruction, 0.797 prospective |
| extension 2024–26 | 66.8 % (a width factor cannot fix a level error) |

Mean hourly width at the station grows 26.3 → 38.6 µg/m³.

### Why
Conformal coverage holds under exchangeability, which hourly monsoon air quality does not satisfy, so the nominal level
is a target and the measured coverage the evidence. The FECT one-sided pattern looked like "centring, not width"; the
reference station showed width was the problem.

### Weakest point
Near-nominal on ordinary hours, **too narrow on episodes and in JJA** — the hours that matter for exposure. The interval
omits κ, f, the emission proxy and the sensor calibration slope, so it is a lower bound on a cell's uncertainty; the
factor rests on one city-centre station and is sized for a point.

### Likely questions
- **"Is your interval calibrated?"** — Close to nominal pooled on held-out hours (87.1 %), not on the conditions that
  matter most (77 % above 35 µg/m³, 71 % in JJA). The by-condition splits condition on the observation, so they locate
  failure rather than measure coverage.
- **"Why one factor and not state-dependent widening?"** — The rule was the smallest factor that reaches 90 % on the
  calibration hours; a regime-dependent width would need more held-out data than 11 months to check.

### Code
`kandy_pm25/src/stage1_satml/models/conformal_v3.py`, `scripts/kandy_interval_widen_fit.py`,
`scripts/kandy_cea_interval_check.py`, `scripts/kandy_cea_interval_by_level.py` (F.140),
`scripts/kandy_interval_coverage.py`.

---

## 12. Cross-cutting hostile questions

**"How much of this did you do, and how much did an AI do?"**
State the facts plainly and match the AI-use statement agreed with your supervisor (draft in
`kandy_pm25/docs/governance_drafts_2026-10-20.md`). Model answer: *Much of the code and analysis was written with an AI
assistant, which I directed and checked. The research questions, the choice of data and of what to test, and the
decisions on what to keep and what to retract were mine, and I can explain and defend each method. Because AI-assisted
work can produce plausible but wrong numbers, every number in the thesis is generated from code and checked by a build
gate, the key tests were specified before scoring, and the record of what was refuted is kept alongside what held.*
Then be ready to derive, unaided, the decomposition, the cap, the T-lock, the β fit and the like-for-like correction.
Do not claim to have written code you could not explain.

**"Why not a PINN, a graph network or a deep model?"**
Physics-informed networks were tried as a cross-continental experiment and cut in May 2026; graph methods lose to
inverse-distance weighting below about 0.16 sensors per square mile, and Kandy has about 0.023. The deep arms of the
spatial learning curve (two neural processes, a tabular foundation model) stayed close to a free land-cover raster at
every density. The binding constraint is the information content of the data, not model capacity; a more flexible model
with two sensors has more ways to overfit. The thesis does not claim a better construction is impossible — the learned
pattern is bounded at +0.13 on that frame.

**"Why should anyone trust a level set by one regulatory station of undocumented method?"**
Do not over-defend. It is the only reference-grade instrument at Kandy; a low-cost sensor corrected with a published
equation agrees with it within 5 % (r 0.89) on 126 shared days, which is independent corroboration; and the held-out
check on later years points the right way. Against that: NBRO reads 26–30 % above the field, the station's method and
siting are undocumented, the held-out window is 11 months, single years are ±~15 %, and CEA results are provisional
until the agreement is signed. A documented co-located reference would settle it.

**"Is the 1 km map meaningful?"**
As a basin-scale reconstruction with a stated prior pattern, yes; as a neighbourhood ranking, no. The data constrain the
basin mean and its timing. Most within-city variation lies inside a cell (1.27 vs 1.05), the pattern ranks monitors no
better than built-up land cover (0.392 vs 0.393), and at the one station it adds nothing (−2.3 [−6.4, +1.1]). The
1 km grid is the reporting resolution, not a claim of 1 km skill.

**"Your field didn't beat scaled CAMS. What is new here?"**
Separate the kinds of novelty (§A.2.1). The idea of withholding observations to value them is old. The implementation —
nested tiers that reproduce the lower tier exactly, admissibility checked in both directions — is new. One finding is
new: for a daily city mean, a station's value is in its daily reading, not its kind or a calibration. One lesson is new
as a methodological point: a registered comparison can be run exactly as written and still compare unlike things. For
Kandy, the contribution is the first reconstruction checked against the regulatory record with a held-out window, and
an evidence-graded statement of which of its parts are supported.

**"What would you do with more data?"**
The future-work programme treats the delivered field as a locked hypothesis: (1) the full CEA record under the agreement,
with a full held-out year; (2) 3–5 low-cost sensors collocated with CEA for at least 30 days over two monsoons, which
also settles the humidity correction; (3) a distributed network designed to falsify the map, with stated power; (4) one
rural/upwind background site, which is the only way to measure f. (A Peradeniya islandwide network mentioned by CEA was checked in 2026-10 and does not exist.)

**"Why only 2019–2023, when the software runs to 2026?"**
The extension tier has no satellite surface; against the station it reads −40 % and its day-to-day skill is no better
than climatology. It is not supported and not part of the evidence.

**"Isn't 'Kandy has no burning season' and a December 2022 'regional episode' just an assertion?"**
The episode's uniformity is what an elevated background produces by construction, so it is consistent with regional
transport but not independent evidence of it. It is described as model-inferred.

**"What is the single biggest weakness of the thesis?"**
A good answer: the spatial pattern is assumed and untestable with current data, and the level rests on one station.
Everything the thesis claims is scaled to that — basin-mean level and timing, not a neighbourhood map.

**Numbers never to say** (retired, `CONTEXT.md` §8): T(t) R² 0.581; f 0.244 / 0.48x; basin means 17–21; "background
outranks the first two stations"; "15/23 cities cross"; "the field adds day-to-day skill"; interval "covers 90 %";
"Kandy ~90 % vehicular"; any burden number; spatial CV R² 0.911; 2024–26 as a result; "stations three to eight".

---

## 13. Cheat sheet — 25 numbers

| # | number | meaning |
|---|---|---|
| 1 | **β = 0.80 [0.70, 0.92]** | factor on the satellite level, fitted on CEA 608 days, Jan 2019 → Jun 2021 |
| 2 | **+24 %** | satellite-level field above CEA on held-out days (and over all days, 21.1 vs 17.0) |
| 3 | **−1 % (≈ ±21 %), 250 days** | delivered level vs CEA, held out Oct 2022 → Aug 2023 |
| 4 | **−5 %, r 0.89 (126 days)** | corrected FECT Akurana vs CEA: the sensors were right, the satellite level was high |
| 5 | **0.74–1.03** | single-year β: any one year's level is uncertain by ~±15 % |
| 6 | **13.6–16.8 µg/m³** | basin annual means 2019–2023; ≥2.7× WHO AQG 5 (≥2.4× across β's interval) |
| 7 | **f = 0.505** | local fraction (decomposition property); 0.447–0.518 by cap choice; 0.565 at 48 h |
| 8 | **0.36 / 0.53** | f measured at the station: lower bound (cleanest town) / CO-tracer intercept |
| 9 | **0.540** | f under the hourly-RH label (F.143) |
| 10 | **7.57 µg/m³** | mean background 2019–2023 (6.48–8.49) |
| 11 | **r 0.54, within-month 0.75** | field vs CEA, held-out days |
| 12 | **CAMS 0.57; −16.3 [−34.4, +1.9]** | scaled CAMS r, and the field's squared-error advantage over it → no skill beyond season |
| 13 | **0.69 / 0.77 / 1.17** | night/midday: station / delivered field / before the refit (held-out hours) |
| 14 | **×1.55 → 87.1 %** | interval widening; held-out hourly coverage (68.7 % before) |
| 15 | **77 % (> 35 µg/m³), 71 % (JJA)** | where the interval still fails |
| 16 | **R² 0.327, RMSE 9.87** | lag-free T(t), hourly, one month of one sensor withheld |
| 17 | **+58.8 % [44.9, 69.0]** | two stations read on the day (like for like, 100 cities) |
| 18 | **−0.22 [−0.60, +0.04]** | background − first two, both read on the day: kind does not matter |
| 19 | **≈ 11 %; 8.53 % registered** | the same stations used only as a recalibration |
| 20 | **−42 / −53 / −58 %** | daily error with 1 / 2 / 5 stations read daily (86 cities) |
| 21 | **3 / 23; limits 0.35 / 0.51** | cities where kriging beats the free raster after Holm; detectable rank differences |
| 22 | **0.392 vs 0.393; 0.371 → 0.274** | pattern rank in ten cities vs built-up layer; dispersion lowering rank |
| 23 | **1.27 vs 1.05** | within-cell vs between-cell spread: variation is sub-grid |
| 24 | **3.8 %; −2.3 [−6.4, +1.1]** | pattern's lift at the station cell, and its (null) paired effect |
| 25 | **−40 %** | extension 2024–26 vs CEA: not supported; report 2019–2023 only |

Also worth knowing without memorising: 34.2 % of hours had B > T before the cap; κ = 0.15 tested 0–0.45 (night contrast
1.05–1.25, CEA flat); hourly-RH paired +10.8 [+6.8, +15.1] worse; exposure uplift +6 % (17.7 vs 16.8 in 2023);
learned-pattern bound +0.13 (OSF 2jyfg); confirmation on 72 fresh cities (OSF ueyfr); deployed anchor on the ladder
32.7 % reconstruction / 4.8 % prospective.
