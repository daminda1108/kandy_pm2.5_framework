# 01 — Meteorology and climatology: what changes the station-count curve, and how to test it

Role: atmospheric scientist (boundary layer, synoptic and monsoon climatology, aerosol transport).
Written 2026-12-17 for the Paper 1 v2 plan. It follows `00_BRIEF.md`, `p1v2_DECISION_2026-12-17.md` and amendment 1.

**How sure each source is:** **[V]** = checked this session against the primary page. **[S]** = seen only as a search
snippet. **[M]** = from memory and not checked; it must be verified before it goes into a registration. **[P]** = a
result from this project (ledger or `CONTEXT.md`).

---

## 0. The physical frame: two numbers set the curve

The settled design scores, for each city c, θ_c(k) = log[MSE(S_k) / MSE(F*)]. The k input stations are scored
against a fixed, population-weighted truth built from held-out sites. To see how meteorology can act on that curve,
split the daily error into two parts.

- **A, the common-mode error of the free estimate.** This is the city-wide daily anomaly that F1 (CAMS NRT + ERA5 +
  static geography, leave-one-network-out) gets wrong. It covers missed accumulation, a mistimed plume and a
  chemistry bias. **Any single station removes most of A.**
- **W, within-city incoherent variance.** This is the part of the daily anomaly that differs between sites:
  σ²(1 − ρ̄), where ρ̄ is the mean inter-site correlation of daily anomalies inside the urban centre. **Averaging k
  stations removes W only as 1/k.**

Assume exchangeable sites and m truth sites, and ignore instrument noise, which the statistics expert handles. Then:

```
MSE(F1)  ≈ A + W·(1/m)·0 + b0²                     (free estimate; b0 = its level bias after LONO)
MSE(S_k) ≈ W·(1/k + 1/m) + ν                       (k stations read directly; ν = truth noise)
θ(k)     ≈ log[ (W(1/k + 1/m) + ν) / (A + b0²) ]
```

What this means for the design:

1. **The 0 → 1 drop is set by A/W.** The project's own finding fits this: "residual coherence ranks the first-station
   gain at 0.90; gain unrelated to distance" [P, F.138]. So does "the curve is representativeness × uptime" [P, F.181].
2. **The shape of saturation after k = 1 depends only on m**, if sites are exchangeable. The *size* of the remaining
   gain is set by W. Any meteorological effect on the shape beyond m therefore has to come through non-exchangeable
   sites, for example sites that are upwind or downwind, on a ridge or on the valley floor, coastal or inland, and
   whose roles change with the regime.
3. **Meteorology moves A and W in the same direction**, which is why the sign of the effect is not obvious:
   - stagnation raises both;
   - a regional plume (dust, smoke, transported haze) raises A much more than W;
   - rain lowers both;
   - terrain and sea breezes raise W.

   **My confirmatory prediction therefore has to be two-sided** (§2, H-M1). The directional prior is stated, but it is
   not used as a one-sided test.

**Proposal (mechanism, exploratory).** Fit A and W per city and stratum from the k = 1, 2, 3, 5 points, using the
same truth set, and report them. This turns "the curve varies" into "the curve varies **because** A or W varies",
which is the scientific content Paper 1 lacks now.

---

## 1. Factors, mechanisms, expected effects, data

Most factors can be stratified **within a city over time**, with the network held fixed. Those are marked **W-city**.
Static descriptors that vary only between cities are marked **B-city**. A descriptor is **admissible** for predicting
a new city only if it exists with no local observations (gotcha #73). A descriptor computed from a city's own stations
is **diagnostic only**.

### 1.1 Ventilation: boundary-layer height × wind (W-city, the primary factor)

- **Mechanism.**
  - A shallow, slow boundary layer traps local emissions. That makes the local increment large and spatially uneven
    (W rises).
  - CAMS at about 40 km with a smoothed emission inventory under-resolves the accumulation and tends to miss peaks
    (A rises).
  - Deep, windy days mix the city towards the regional background, so ρ̄ approaches 1 and A is small.
- **Expected size.**
  - BLH and PM2.5 are anti-correlated, typically r ≈ −0.4 to −0.6 daily in Chinese and Indian cities. The link is
    strongest in winter and weaker in heavily polluted, aerosol–BLH feedback conditions (Su, Li & Kahn 2018 ACP;
    Miao et al. 2019) [M].
  - At Kandy, box ventilation failed at the valley floor: elasticity 0.08, and the inversion index explained only
    R² 0.019 [P, F.144]. **Ventilation is a weaker predictor in deep valleys and in the tropics**, so the size of the
    effect should itself vary between cities.
  - Prior for the within-city contrast (lowest vs highest ventilation tercile): A is **1.5–3×** higher and W **1.3–2×**
    higher. The net Δθ₁ lies between **−0.3 and +0.1** in log units, centred near **−0.1**, meaning the first station
    is worth more on stagnant days. This rests on [M] plus the coherence result [P]. It is a prior, not a derivation.
- **Covariate.** The ventilation index uses the local day L, with hourly values aggregated over the city's local
  calendar day (never UTC):
  `VI_d = mean_L(BLH_h) × mean_L(|U10_h|)` [m² s⁻¹]. Also record `VI_night_d` over 18–06 local time, because the
  daily mean is dominated by nocturnal accumulation.
- **Deseasonalising (required, to separate weather from emissions).**
  `VIa_d = log VI_d − median_{same city, same calendar month, 1991–2020} log VI`. Strata are terciles of VIa **within
  each city**, cut on the full window. Because the input is ERA5 only, the cut points are exogenous to PM.
- **Data.**
  - ERA5 hourly single levels (BLH, u10, v10, t2m, d2m, tp, msl) at 0.25°, available 1940 → present. ERA5T lags about
    5 days on the CDS.
  - The project already pulls BLH from GEE `ECMWF/ERA5/HOURLY` (`pull_openaq_drivers.py`). Use **monthly** chunks
    (gotcha #110) with bounded chunk edges (gotcha #98).
  - Coverage: complete for 2023-07 → 2026-06. The 2027 prospective year is fine from the CDS. GEE lag is [M], to be
    checked.

### 1.2 Stagnation and inversions (W-city)

- **Mechanism.** These are the same physics as §1.1, captured as a multi-day event. Pollution builds over several days,
  which a lag-free free estimate cannot represent (cf. gotcha #76).
- **Covariates.**
  - **Stagnation day** follows Wang & Angell (1999) as used by Horton et al. (2012, 2014) [M]: daily-mean 10 m wind
    < 3.2 m s⁻¹, 500 hPa wind < 13 m s⁻¹, and precipitation < 1 mm.
  - **Stagnation spell length** counts consecutive stagnation days, up to the current day.
  - **Lower-tropospheric stability** is `LTS_d = θ(850 hPa) − θ(2 m)`, taken at 06 local time.
  - **Inversion flag**: T(925) > T(2 m) at 06 local time.
- **Expected size.** Stagnation days are 10–40 % of days in mid-latitude winter and rare in monsoon seasons [M]. The
  effect follows §1.1. Spell length should mainly raise A: day 3 or later of a spell is where F1 fails worst.
- **Data.** ERA5 pressure levels at 850, 925 and 500 hPa (u, v, t). Chunk CDS requests by month
  (reference-cds-cost-limit).
- **Caveat.** At 0.25°, ERA5 cannot resolve valley inversions such as Kandy, Santiago, Medellín or Kathmandu. Use LTS
  only as a **relative, within-city** index.

### 1.3 Precipitation and washout (W-city)

- **Mechanism.** Below-cloud scavenging of accumulation-mode particles is inefficient (the "Greenfield gap") [M].
  Most of the drop in PM on rain days comes from the weather that brings the rain (fronts, monsoon flow, deep mixing).
  Rain lowers both A and W, and in the tropics it also removes the local burning signal.
- **Expected size.** At Kandy, rain days showed −21 % at the CEA station, −11 % in the field and −23 % in B [P, F.144].
  A washout term was not adopted (+0.58 [−1.63, +2.95]) [P]. For the curve, the expected effect on θ on wet days is
  **small: |Δθ₁| < 0.1**. Absolute MSE falls a lot, but the ratio barely moves.
- **Covariates.**
  - wet day P_d ≥ 1 mm; heavy day ≥ 10 mm;
  - rain in the previous 24 h;
  - a city wet-season mask: months whose 1991–2020 climatological rain is ≥ 60 mm, the Köppen tropical threshold, or
    by IMERG pentad onset.
- **Data.** GPM IMERG V07 at 0.1°, half-hourly (GEE `NASA/GPM_L3/IMERG_V07`). The `precipitation` variable is a
  **rate**; hourly mm = mean of the two half-hour rates (gotcha #63). **Do not use ERA5-Land tp** (gotchas #60/#63).
- **Product consistency.** Use Final run for the retrospective window (about 3.5 months latency) and **Late run** for
  the 2027 arm. Check Late against Final on 2025 data before lodging [M on the latencies].

### 1.4 Wind direction, regime and upwind sources (W-city; exploratory)

- **Mechanism.**
  - When upwind and downwind sites swap with wind direction, sites are no longer exchangeable. A single input station
    is then representative only in some sectors, which raises W in a direction-dependent way.
  - Wind direction also sets whether the city sits in a transported plume, for example the Indo-Gangetic outflow, the
    Asian continental outflow to Korea and Japan, or Saharan dust.
- **Covariates.**
  - 850 hPa wind sector (8 sectors);
  - a regime class from k-means on daily 850 hPa u, v and MSL pressure anomalies per region, with k fixed at 4–6
    before scoring;
  - the angle between the wind and the bearing to the nearest other urban centre with population above 1 M (from the
    GHSL urban centres).
- **Design.** Exploratory only. It has too many strata for confirmation, and regimes differ between regions.

### 1.5 Sea breeze and coast (B-city descriptor, W-city day flag; exploratory)

- **Mechanism.** In coastal cities a daily land–sea circulation recirculates pollutants and builds cross-shore
  gradients. That raises W along the cross-shore axis and makes coast-near and inland sites disagree (Miller et al.
  2003, Rev. Geophys.) [M].
- **Covariates.**
  - Static: distance from the population centroid to the coast. Classes: < 10 km coastal, 10–50 km, > 50 km.
  - Day flag for sea-breeze conditions: weak synoptic flow (850 hPa wind < 5 m s⁻¹), a land–sea 2 m temperature
    contrast at 14 local time above 3 K (ERA5 land vs nearest sea cell), and no rain.
- **Data.** Natural Earth 10 m coastline or GSHHG, plus ERA5.
- **Expected size.** W is 1.2–2× higher on sea-breeze days in coastal cities [M]. Small n per city.

### 1.6 Relief: valleys and basins (B-city, admissible)

- **Mechanism.**
  - Basins decouple from the synoptic flow at night. Cold-air pools trap emissions on the floor while ridges and slopes
    stay clean, so floor and slope sites disagree strongly (W↑, ρ̄↓).
  - CAMS at 0.4° and ERA5 at 0.25° cannot resolve this (A↑).
  - This is the regime that produced the Kandy floor/area/ridge gradient of 24.5 / ~17–20 / 10.5 [P].
- **Covariates (Copernicus GLO-30 DEM; GEE `COPERNICUS/DEM/GLO30`).**
  - `relief_c = P95 − P5` of elevation within the urban centre plus a 10 km buffer.
  - `closure_c` = the fraction of 16 radial directions from the population centroid along which terrain rises
    ≥ 200 m within 20 km.
  - `site_dz` = each site's elevation above the city's P5. This is a site property, used to explain W.
- **Expected size.**
  - Prior: cities with high closure have W at least 2× that of flat cities, and slower saturation, so the gain from
    k = 2 to 5 is a larger share.
  - Project evidence cuts the other way. Monitors are floor-sited almost everywhere, so a network often **under-samples**
    relief [P, dynamic-transport null]. The measured W in basins may therefore not be higher than in flat cities.
  - **Reported as a B-city moderator, exploratory.**

### 1.7 Regional vs local share (B-city, admissible; the strongest between-city candidate)

- **Mechanism.** Where PM2.5 is mostly regional (secondary inorganic aerosol, transported haze), sites agree with each
  other (ρ̄ high, W small) and CAMS captures much of the daily variation (A moderate). Where it is mostly local
  (traffic, residential burning), the opposite holds.
- **Admissible covariate.** Urban increment ratio `UIR_c = mean PM(urban centre) / mean PM(rural annulus 30–100 km,
  GHSL population < 50 km⁻²)`, using the 2019–2022 annual mean of the satellite-derived surface:
  - ACAG / van Donkelaar V6.GL.02 at 0.01° (the project holds V6.GL02.04), or
  - GHAP at 1 km (GEE `projects/sat-io/open-datasets/GHAP/…`, band `b1` already in µg m⁻³, gotcha #50).

  Use one as primary and the other as a sensitivity.
- **Expected size.** UIR is typically 1.05–1.3 in South and East Asia and 1.2–1.6 in Western Europe and North America
  [M]. The prior is that a high UIR goes with a larger 0 → 1 gain **and** slower saturation.
- **Diagnostic (not admissible).** The city's own e-folding length of anomaly correlation, L_c, from fitting
  ρ(r) = ρ₀ exp(−r/L) to site pairs. It is **discovery networks only**, and it is a mediator, not a predictor.
- **Literature.**
  - Daily PM2.5 stays highly correlated to at least 10 km (coefficient of divergence < 0.2) in three western US states
    [S, PMC10181715].
  - Inter-city correlation decays roughly logarithmically over 50–500 km in China [S, arXiv 1809.09998].
  - Daily levels at urban and upwind contrast sites are strongly correlated in 23 Chinese cities [S].
  - Inter-site correlation is > 0.9 within about 100 km in the eastern US and lower in the West (Pinto et al. 2004)
    [M].
  - **Implication:** within a ≤ 60 km urban centre, ρ̄ is likely 0.8–0.95 in synoptically driven mid-latitude cities
    and lower in complex terrain and the deep tropics. So W/σ² is roughly 0.05–0.2, and the curve should saturate by
    k ≈ 2–3 in most mid-latitude networks.

### 1.8 Dust, smoke and haze episodes (W-city, with an exogenous flag)

- **Mechanism.** Episodes are regional, so ρ̄ is high and W is low relative to the level. CAMS errors during episodes
  are large:
  - fire emissions (GFAS) come with uncertain injection height and timing;
  - dust is emitted in bursts and its size distribution is uncertain.

  So A is large, the first station is worth a great deal, and saturation is immediate. The exception is near-field
  smoke plumes, which are narrow and raise W.
- **Exogenous flags. Use MERRA-2, not CAMS, so the flag is independent of the F1 input.**
  - **dust day:** MERRA-2 `DUEXTTAU/TOTEXTTAU ≥ 0.5` and `TOTEXTTAU ≥ 0.3` at the city cell, as a local-day mean;
  - **smoke day:** `(OCEXTTAU + BCEXTTAU)/TOTEXTTAU ≥ 0.5` and `TOTEXTTAU ≥ 0.3`;
  - optional confirmation: VIIRS active-fire count (FIRMS, 375 m) within 300 km in the upwind half-plane on day d or
    d−1.

  The thresholds are [M], typical of the literature. Freeze them in the spec.
- **Data.**
  - MERRA-2 M2T1NXAER, hourly at 0.5° × 0.625°, latency about 2–3 weeks. Access needs an Earthdata login (user action)
    or GEE, if a MERRA-2 aerosol collection is hosted there [M — check].
  - CAMS species AOD (duaod550, omaod550, bcaod550) as a sensitivity flag only.
- **Episode supply in the window.**
  - The 2023–24 El Niño (ONI peaked near +2.0 in NDJ 2023/24) [M].
  - The record Canadian fire season of 2023, whose smoke reached the US and Europe; the June 2023 peak falls before
    the window, but August–September 2023 is inside it [M].
  - The 2024 Amazon and Pantanal drought fires [M].
  - Recurring Asian dust in spring (Korea, Japan, northern China).
  - Post-monsoon stubble-burning haze in north India (October–November).
- **Expected size.** On flagged days, Δθ₁ ≈ −0.3 to −0.7 (log units) relative to unflagged days in the same city [M,
  prior]. Many cities will have fewer than 20 flagged days, so the analysis is **exploratory** unless the eligibility
  count is met.
- **Never define episodes from the observed PM** (for example "days above the city's P95"). That conditions on the
  outcome and builds in regression to the mean. Outcome-quantile strata may be shown for description, labelled as such.

### 1.9 Humidity (W-city; mostly a measurement and CAMS-chemistry factor)

- **Mechanism.**
  1. **CAMS.** Aerosol water uptake links AOD to dry PM through the model's hygroscopic growth. Assimilated AOD on humid
     days is partitioned wrongly, so CAMS surface PM errors depend on RH. Cy49R1 also changed the nitrate and ammonium
     partitioning (EQSAM4Clim) [V].
  2. **Reference instruments.** BAM with an unheated or poorly controlled inlet over-reads at high RH, while TEOM
     loses semi-volatile mass at 50 °C [M]. Humid tropical cities could show inflated W that is instrumental, not
     atmospheric. This is the instrumentation expert's domain.
- **Covariate.** Daily mean RH from ERA5 t2m and d2m (Magnus formula); RH tercile within city; a flag for RH ≥ 90 %.
- **Design.** A sensitivity analysis that drops RH ≥ 90 % days. If θ₁ or W moves by more than 0.05, the humid-city
  heterogeneity is reported as at least partly instrumental.

### 1.10 Temperature-driven activity (W-city; handed to the human-activities expert)

- **Mechanism.** Heating demand drives residential burning, and cooling demand drives power generation.
- **Covariate.** Heating degree days `HDD_d = max(0, 18 °C − T2m_d)` and cooling degree days
  `CDD_d = max(0, T2m_d − 24 °C)`, both from ERA5. I supply these; the human-activities expert owns how they are
  interpreted.

### 1.11 Climate zone (B-city; exploratory)

- **Classification.** Köppen–Geiger from Beck et al. 2023 (Sci. Data), 1 km, 1991–2020 [M on volume and page; the
  dataset is real and current]. Collapse to main groups A, B, C, D and E, plus the monsoon subtypes Am, Aw, Cwa and
  Cwb.
- **What the panel looks like.** Using the census in the scratchpad (`stations_all.csv`, cities with ≥ 8 reference
  sites, mean site latitude), the 62 currently downloaded cities are:

  | latitude band | cities | median PM2.5 (µg/m³) |
  |---|---|---|
  | \|lat\| < 15° | 3 | 24.2 |
  | 15–23.5° | 10 | 28.1 |
  | 23.5–35° | 12 | 23.1 |
  | 35–50° | 27 | 9.7 |
  | > 50° | 10 | 8.8 |

  **Climate zone is almost collinear with pollution level and with network (CN, IN, JP, EU).** No climate-zone
  contrast can be separated from network or level. This agrees with the settled "tropics reported, not tested" and
  with the earlier null: tropical − other −0.22 [−0.45, +0.02], latitude slope undetectable [P, F.124/F.117].
- **Design.** Report curves by main group descriptively. No test.

### 1.12 Season and monsoon phase (W-city)

- **Mechanism.** Season changes regime (monsoon washout, winter inversions, pre-monsoon dust) and emissions together.
- **Covariates.**
  - Mid-latitudes: DJF / MAM / JJA / SON.
  - Monsoon cities: phase from the IMERG wet-season mask (§1.3); the Indian summer monsoon from IMD onset and
    withdrawal dates, or from IMERG pentads [M].
- **Design.** Season is confounded with emissions (heating, burning), so it is **not** a meteorological test by itself.
  Report θ₁ by season descriptively. The meteorological contrasts (§1.1–1.3) are run **within** season through the
  month-deseasonalised anomaly.

### 1.13 Interannual and ENSO context

- **Mechanism.** The window, 2023-07 → 2026-06, is not climatologically neutral. It spans a strong El Niño (2023–24),
  then neutral or weak La Niña conditions [M]. ENSO shifts fire and dust years across the tropics.
- **Design.** Test curve stability across the three water years (July–June) as a robustness check. Record the NOAA CPC
  ONI per month as context. The 2027 prospective year will sit in a different ENSO state; this is a real external-
  validity threat to H3, so state it in the registration.

---

## 2. How each factor enters the design

| factor | route | unit of contrast | status | role |
|---|---|---|---|---|
| Ventilation VIa (deseasonalised) | within-city terciles, low vs high | city → network meta-analysis | **confirmatory (H-M1, two-sided)** | moderator of θ₁; A/W decomposition |
| Stagnation spell (day ≥ 3) | within-city stratum | city | exploratory | moderator of A |
| Wet day / heavy rain | within-city stratum | city | exploratory | moderator |
| Dust / smoke (MERRA-2 flag) | within-city stratum (≥ 20 flagged days) | city | exploratory (pre-specified) | moderator of A |
| Wind sector / regime | within-city | city | exploratory | non-exchangeability, W |
| Sea-breeze day | within coastal cities | city | exploratory | W |
| RH ≥ 90 % | drop-days sensitivity | city | sensitivity | instrument and CAMS check |
| HDD / CDD | covariate supplied to human-activities model | city | exploratory | emissions confound control |
| Relief (closure, relief) | between-city meta-regression | network | exploratory | moderator of W |
| UIR (urban increment ratio) | between-city meta-regression | network | **candidate secondary confirmatory** if the statistician's power check passes; else exploratory | predicts θ₁ for a new city (feeds H3) |
| L_c (decorrelation length) | mediator | city | diagnostic, discovery only | mechanism |
| Köppen main group, latitude band | descriptive | — | descriptive | — |
| CAMS cycle era | covariate in F1 + robustness split | day | **design requirement** | see §3 T3 |
| Water year / ENSO | robustness split | city | robustness | stability |

### The confirmatory meteorological hypothesis (proposed as H4; adding it to the Holm family is the statistician's call)

**H-M1.** Within each city, the first-station log MSE ratio θ₁ differs between the lowest and highest tercile of the
month-deseasonalised ventilation anomaly VIa.

- **Effect.** δ_c = θ₁(low) − θ₁(high), computed with the same truth set, the same input-draw protocol and the same F1.
- **Pooling.** Pool δ_c by REML, with city nested in network and the Hartung–Knapp correction, matching the settled
  statistics.
- **Test.** Two-sided, α under Holm with H1–H3.
- **Directional prior.** δ < 0: the station is worth more on stagnant days. Smallest effect of interest |δ| = 0.10.
- **Power, rough.** About 1,000 days per city gives about 330 per tercile. Suppose the between-network SD of δ is 0.15
  and there are about 12 confirmation networks. The SE is then about 0.15/√12 ≈ 0.043, which gives about 0.75 power at
  |δ| = 0.10 and about 0.99 at 0.15. **The statistician must redo this with the real network count.**
- **Why this test.** It holds the network, the instruments, the siting and the truth set fixed. Only the weather
  varies. Inside the study it is the cleanest causal contrast available, and it does not depend on the thin tropical
  supply.

### Required rules for every stratified analysis (to stop the known failures recurring)

1. Strata are defined **only** from exogenous data (ERA5, IMERG, MERRA-2, DEM, satellite annual means). They are never
   defined from the PM being scored, nor from the input stations.
2. The truth set and its weights are identical across strata and across k within a city. **A stratum is a subset of
   days, never a different target.**
3. Noise correction of the MSE ratio is done **per stratum**, because truth noise grows with concentration and is
   higher on episode days (for example split-half variance of the truth sites per stratum).
4. Within-city confidence intervals use a **week-block** bootstrap of days, because stagnation and episode days come
   in runs. Inference across cities is at network level, as settled.
5. Each city needs at least 60 valid days per tercile stratum and at least 20 per flag stratum. Otherwise the city
   drops out of that stratum's analysis, and the drop is counted and reported.
6. All meteorological aggregation uses the city's **local calendar day**, the same day definition as the PM.

---

## 3. Threats and confounds from my domain, and how to block them

| # | threat | block |
|---|---|---|
| T1 | **Weather–emission confounding** (cold, stagnant days are also heating days; post-monsoon stagnation is also stubble-burning season) | deseasonalise VI within city × month; add HDD/CDD and the human-activities calendar flags as covariates in a sensitivity model; report δ with and without them |
| T2 | **Outcome-defined strata** (episode = high observed PM) | forbidden (§2 rule 1); exogenous MERRA-2 flags only |
| T3 | **CAMS version breaks inside the window.** Avoiding Cy48R1 (2023-06-27) does **not** give a homogeneous window: **Cy49R1 went live 2024-11-12** [V] (EQSAM4Clim partitioning, nitrate and ammonium reduced, revised PM2.5 formula, Gong sea salt, CAMS-GLOB-ANT 6.1). **Cy50R1 went live 2026-05-12** [V] (GFAS with VIIRS FRP, merged regional anthropogenic emissions) | (a) give F1 an era covariate (pre / post Cy49R1). (b) **End the primary window on 2026-05-11.** Seven weeks of Cy50R1 cannot teach F1 the new offset, and they would inflate the station gain in exactly those weeks. Keep 05-12 → 06-30 as a labelled out-of-era check. (c) Robustness: θ₁ pre vs post Cy49R1, paired within city. (d) The 2027 arm runs entirely on Cy50R1 or later, so H3 must allow for a version shift. Check the CAMS release schedule for a 2027 cycle before lodging, and register what happens if one lands mid-2027 |
| T4 | **ERA5 cannot resolve terrain and coast** (0.25°) | use VI, LTS and RH only as within-city relative indices; do not interpret absolute BLH between cities; relief enters through the DEM |
| T5 | **Moderators are also F1 inputs** (ERA5) | intended: F1 already conditions on them, so δ measures what stations add **beyond** the met-aware free estimate. Freeze F1's feature list so moderators are not added or removed after strata are seen |
| T6 | **Humidity artefacts in reference instruments** (tropics) | RH ≥ 90 % drop-days sensitivity; instrument method per site from the instrumentation expert |
| T7 | **UTC vs local day** | local day for met, as for PM; assert time zone per city; check one known diurnal (O3 or solar radiation) per network (gotcha #106) |
| T8 | **Temporal autocorrelation** | week-block bootstrap within city; network-level inference across cities |
| T9 | **Shared synoptic episodes across networks** (Japan, Korea and China share dust and haze days; EU national networks share blocking episodes) | episode analyses report a region-clustered SE alongside network-level SE; the discovery/confirmation split stratified by region so one region's episode year is not all in one arm |
| T10 | **A non-representative climate year** (El Niño 2023–24, big fire years) | robustness by water year; ENSO context stated; 2027 arm framed as out-of-climate-state |
| T11 | **Few sites per city** (median complete sites about 11.5 in the current survivors) **limits m**, which by §0 sets the saturation shape | report m with every curve; compare curves across cities only at matched m, or through the A/W decomposition, which corrects for m |
| T12 | **IMERG run mismatch** between the retrospective (Final) and prospective (Late) periods | calibrate Late against Final over 2025 before lodging; use the same product family for strata in both arms, or register the switch |

---

## 4. What I need from the other experts, and where I disagree with the settled points

### I need

- **Geography / GIS:**
  - urban-centre polygons and population centroids;
  - Voronoi population weights;
  - site elevations from GLO-30 and coastal distance;
  - the rural-annulus mask for UIR, and a confirmation that their relief metrics match my definitions (§1.6).
- **Human activities:**
  - a calendar flag set (heating season, Diwali, Lunar New Year, Ramadan, crop-burning windows, school holidays);
  - agreement that HDD/CDD come from ERA5 so that we do not compute them twice;
  - their view on whether T1 needs emission covariates in the primary model or only in a sensitivity model.
- **Instrumentation / data:**
  - the measurement method per site (BAM, TEOM-FDMS, gravimetric, β-attenuation with heated inlet);
  - their humidity-artefact sizes for the T6 sensitivity.
- **Statistics:**
  - whether H-M1 enters the Holm family and how many confirmation networks support it;
  - per-stratum noise correction;
  - the A/W decomposition fit, a two-parameter nonlinear model per city and stratum with REML pooling of log A and
    log W.

### Where I disagree with, or would tighten, the settled points

1. **Window end.** Amendment 1 avoids Cy48R1 but leaves both Cy49R1 (2024-11-12) and Cy50R1 (2026-05-12) inside the
   window. Both dates are now verified, so "once their dates are verified" is satisfied. I recommend:
   - end the primary scoring on **2026-05-11**;
   - add an era covariate to F1 for Cy49R1.
2. **Truth-site exclusion distance (≥ 2 km).** Sites 2–5 km apart usually correlate at ≥ 0.9 on daily anomalies [S].
   For daily means they are near-duplicates. Keep 2 km as primary, but add a **5 km** sensitivity. If θ₁ moves by more
   than 0.05, the 2 km rule is reported as optimistic.
3. **Population-weighted truth with a 50 % cap.** In basins and coastal cities the population sits on the floor or by
   the coast, so a single heavily weighted floor site can dominate the truth. That changes W and the apparent saturation.
   Report an equal-weight truth as a sensitivity, using the same sites.
4. **k grid (1 primary; 2, 3, 5 reported).** I accept it. But the meteorological questions about **saturation**
   (relief, sea breeze, decorrelation) are about k ≥ 2. Under the settled grid they are exploratory by construction.
   Say so in the registration.
5. **Tropics reported, not tested.** I agree. Note that the within-city ventilation test (H-M1) includes tropical
   cities without needing a tropical arm. Tropical wet-versus-dry-season contrasts can be shown inside it as an
   exploratory subgroup.

---

## 5. Data summary (all free; all downloads go through the night window, `night_window.sh` 00:05–06:45)

| dataset | variables | resolution | 2023-07 → 2027 | access |
|---|---|---|---|---|
| ERA5 single levels | BLH, u10, v10, t2m, d2m, tp, msl | 0.25°, hourly | yes; ERA5T about 5 days | CDS; GEE `ECMWF/ERA5/HOURLY` (lag [M]) |
| ERA5 pressure levels | u, v, t at 500/850/925 hPa | 0.25°, hourly | yes | CDS, monthly chunks |
| GPM IMERG V07 | precipitation (rate) | 0.1°, 30 min | Final about 3.5 months; Late about 14 h [M] | GEE `NASA/GPM_L3/IMERG_V07` |
| MERRA-2 M2T1NXAER | TOTEXTTAU, DUEXTTAU, OCEXTTAU, BCEXTTAU, surface mass by species | 0.5° × 0.625°, hourly | yes; about 3 weeks | GES DISC (Earthdata login: user action) or GEE [M] |
| CAMS NRT (already an F1 input) | aod550, duaod550, omaod550, bcaod550, pm2p5 | about 0.4°, 1–3 h | yes; cycle breaks 2024-11-12, 2026-05-12 [V] | ADS |
| FIRMS VIIRS active fire | fire count, FRP | 375 m | yes, NRT | FIRMS archive |
| Copernicus GLO-30 DEM | elevation | 30 m | static | GEE `COPERNICUS/DEM/GLO30` |
| Köppen–Geiger (Beck et al. 2023) | climate class 1991–2020 | 1 km | static | GloH2O / figshare [M] |
| ACAG V6.GL.02 / GHAP | annual PM2.5 for UIR | 0.01° / 1 km | 2019–2022 annual suffices | held locally / GEE |
| Natural Earth or GSHHG | coastline | 1:10 M | static | direct |
| NOAA CPC ONI | ENSO index | monthly | yes | direct (metadata-sized) |

---

## Sources checked this session

- [CAMS Model CY49R1 successfully upgraded on 12 November 2024 (ECMWF forum)](https://forum.ecmwf.int/t/cams-model-cy49r1-successfully-upgraded-on-12-november-2024/7622)
- [CAMS Cy49R1 description of upgrade (ECMWF Confluence)](https://confluence.ecmwf.int/x/uu0zGg)
- [IFS documentation Cy49R1 Part VIII, atmospheric composition](https://www.ecmwf.int/sites/default/files/elibrary/112024/81630-ifs-documentation-cy49r1-part-viii-atmospheric-composition.pdf)
- [CAMS implementation of cycle 50r1 (ECMWF forum)](https://forum.ecmwf.int/t/copernicus-atmosphere-monitoring-service-cams-implementation-of-cycle-50r1/14851)
- [CAMS global system gets upgrade (Copernicus news)](https://atmosphere.copernicus.eu/cams-global-system-gets-upgrade)
- [CAMS Cy50R1 upgrade evaluation report](https://atmosphere.copernicus.eu/sites/default/files/publications/CAMS2_82_bis_2024SC1_D82_bis.3.1.1-2025_Cy50R1_upgrade_evaluation_0.pdf)
- [Spatial variation of PM2.5, 261 regulatory vs 14,000 low-cost monitors (PMC10181715)](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10181715/) [S]
- [Spatial statistics of atmospheric particulate matter in China (arXiv 1809.09998)](https://arxiv.org/pdf/1809.09998) [S]

These [M] items must be verified before lodging: Horton et al. 2012/2014 and the Wang & Angell 1999 stagnation
thresholds; Su, Li & Kahn 2018 and Miao et al. 2019 for BLH–PM; Pinto et al. 2004 inter-site correlation; the Beck et
al. 2023 citation details; Miller et al. 2003 on sea breezes; the IMERG Late and Final latencies; whether MERRA-2
aerosol data are hosted on GEE; the ONI peak value; UIR ranges by region; the MERRA-2 dust and smoke threshold values.
