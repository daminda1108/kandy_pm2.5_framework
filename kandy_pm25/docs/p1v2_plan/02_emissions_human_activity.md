# 02 — Emissions, population and human activity (expert plan, Paper 1 v2)

Role: emissions and exposure scientist. Scope: the human factors that can change how much local reference stations
add over the best free estimate (k = 0), and how the station-count curve (k = 0, 1, 2, 3, 5) depends on them.
Written 2026-12-17 against `00_BRIEF.md`, `docs/p1v2_DECISION_2026-12-17.md` (incl. amendment 1) and the census files
in `scratchpad/p1_data/out/`. Scratch script: `scratchpad/p1v2_plan/emis_q.py`.

Literature tags: **[V]** checked against a source this session or in the project ledger; **[S]** seen only as a
search snippet or abstract, numbers to be confirmed from the full text before they are printed; **[E]** my expectation,
no direct literature number.

---

## 0. The one mechanism that organises this domain

The error of the free estimate at k = 0 has two parts: a **level** error (the city's long-run mean is wrong) and an
**anomaly** error (the day-to-day sequence is wrong). Human activity drives both, through different channels:

| channel | what the free estimate misses | what one station fixes | what more stations fix |
|---|---|---|---|
| inventory error (wrong local emission total) | level, and the seasonal shape of the local part | the level, mostly | little more |
| unrepresented temporal activity (holidays, festivals, fireworks, burning episodes, heating starts) | the anomaly on a few days with large errors | those days, if the event is city-wide | little more |
| within-city heterogeneity of sources (hotspots, industry, traffic corridors) | nothing at k = 0 resolves it (CAMS NRT is 0.4°, ~44 km) | **can make it worse**: a single site's level is not the population's level | the level of the population-weighted mean, ~1/√k |
| station siting relative to people | — | determines whether k = 1 lands on the truth or on a hotspot | averages out siting luck |

So my domain predicts **where the k = 1 gain is large** (inventory-poor, solid-fuel and open-burning cities, cities with
festival or fireworks episodes) and **where the curve keeps falling after k = 1** (large, polycentric cities with
heterogeneous sources). The second prediction is grounded in the current data: the median within-city coefficient of
variation of long-run site means is **0.14** (range 0.03–0.26; max/min site ratio median 1.63, range 1.10–2.23) over the
18 cities that pass the full rule cascade in the cached census (`rules_sites_ref.csv`; computed in `emis_q.py`). A
single input station therefore carries a level error of the order of ±14 % of the city mean against a population-weighted
truth, which recalibration on that same station cannot remove. That floor falls roughly as 1/√k if site deviations are
independent; it is the main reason the curve should keep falling after k = 1.

---

## 1. Factors, mechanisms, expected effects, measurement

### 1.1 Local vs regional emission share

- **Mechanism.** The station's gain over a regional model is largest where the city's own sources make a large,
  poorly-inventoried share of its PM2.5. Where PM2.5 is mostly regional secondary aerosol, CAMS at 0.4° already carries
  most of the signal and the station adds mostly a level correction.
- **Literature.** European cities: city sources contribute on average ~35 % of urban PM2.5 (708 urban areas, urban
  cores, Sci. Rep. 2024) and ~36 % for the greater city in the 2023 Urban PM2.5 Atlas edition; up to ~30 % in several
  cities in Thunis et al. 2018 **[S]**. New Delhi ~40 % local (cited in Thunis et al. 2021, ACP 21:18195) **[S]**.
  Kandy's own partition is f ≈ 0.51 (project ledger F.43/F.137) **[V]**. The share depends strongly on how the city is
  defined and on the source-apportionment method (Thunis 2021) **[S]**: so it is a covariate, never a fact about a city.
- **Expected effect.** Higher local share → larger k = 1 gain and steeper k = 1 → 5 slope **[E]**. Size: I expect the
  effect on θ (log MSE ratio) to be small relative to the income/inventory effect (§1.2) because CAMS assimilates AOD
  and corrects part of a local excess.
- **Measurement (free, global, admissible).** Local-share index
  `L = E_UC / E_ring`, where `E_UC` = EDGAR v8.1 PM2.5 total emission summed over 0.1° cells whose centres fall in the
  GHSL urban centre, and `E_ring` = the sum over a 100 km radius disk (sensitivity 200 km). EDGAR v8.1 air-pollutant
  grids: 0.1°, annual + monthly, **1970–2022** (2022 used as static for 2023–26; local copy exists for 2019/2022 in
  `data/external/edgar_v81/`) **[V]**. Sensitivity: CAMS-GLOB-ANT v6.2 (0.1°, monthly, sector-resolved; claimed
  coverage 2000–2025 incl. projected years — **verify years before use**). CEDS (0.5°, monthly, release 2024 to 2022)
  only as a coarse check. HTAP v3 (0.1°, to 2018) excluded: ends before the window.

### 1.2 Source mix and inventory skill by region

- **Mechanism.** CAMS NRT's anthropogenic emissions are built on global inventories (EDGAR/CEDS lineage). Their PM2.5
  skill is worst for residential solid fuel, open burning, informal industry (brick kilns) and road dust: exactly the
  sources that dominate low- and middle-income cities. The level bias of the free estimate should therefore scale with
  the solid-fuel and burning share and inversely with income.
- **Literature.** Reanalysis underestimates PM2.5 in highly polluted Indian regions, especially in winter, and a simple
  bias correction improves it markedly (MERRA-2, Asian J. Atmos. Environ. 2022) **[S]**; CAMS carbonaceous aerosol over
  the Indo-Gangetic Plain called highly uncertain (Environ. Sci.: Atmos. 2021) **[S]**. I found **no** peer-reviewed
  CAMS-NRT-vs-CPCB PM2.5 evaluation: a gap, and a reason to measure the k = 0 bias ourselves in discovery rather than
  assume it. Kandy: CEA/satellite level ratio steps and the +24 % level of the satellite anchor (F.130–F.132) **[V]**
  show how large a level error a free estimate can carry.
- **Expected effect.** This is the **largest human-side moderator of the k = 1 gain** **[E]**: θ more negative (bigger
  gain) in non-high-income networks (CPCB, SINAICA/SIMAT, Air4Thai, Bogotá, Brazil states, CNEMC) than in Japan, Korea,
  EEA, AirNow, UK. My prior: a difference of 0.3–0.8 in θ between income groups for **raw CAMS (F0)**, shrinking for the
  LONO-trained F1 because F1 learns a level correction from geography and income-like covariates. If F1 absorbs it
  fully, that is itself the finding (the free estimate's level is predictable), and the station's value collapses to the
  anomaly part.
- **Measurement.**
  - Sector shares from EDGAR v8.1 2022 within the UC: RCO (residential/commercial combustion), TRO (road transport),
    ENE (power), IND (industry), AWB (agricultural waste burning), plus total. Share `RCO / TOTAL` is the solid-fuel
    proxy.
  - WHO Global Health Observatory: national % population with primary reliance on polluting cooking fuels (annual, to
    2022) — national, so coarse; sensitivity only.
  - Fire: §1.6.

### 1.3 Within-city heterogeneity of sources

- **Mechanism.** If sources are uniform, one well-placed station represents the population; if there are hotspots
  (industrial zones, ports, traffic corridors, informal settlements burning waste), the single station's level depends
  on where it sits, and the curve keeps falling with k.
- **Literature.** Daily PM2.5 is usually highly correlated across urban sites, but correlation hides level
  heterogeneity: Pinto et al. 2004 (27 US urban areas) recommend coefficient of divergence (COD) alongside r **[S]**;
  a review of 40 regulatory-monitor studies classed 16 homogeneous and 24 not at COD 0.2; West-Coast US urban areas r
  0.57–0.99, COD 0.11–0.26 (PMC10181715) **[S]**; 23 Chinese cities: daily city-site PM2.5 strongly correlated with
  contrast sites > 10 km away (regional control) **[S]**. Our data: site-level CV of long-run means 0.14 median **[V]**.
- **Expected effect.** Heterogeneity barely moves the k = 1 gain (dominated by the level fix) but sets the **k = 1 → 5
  slope** and the **floor** **[E]**. Rough size: with site CV 0.14 and mean 20 µg/m³, the level part of a single-site
  error is ~2.8 µg/m³ → (2.8)² ≈ 8 (µg/m³)² of MSE, reduced to ~1.6 at k = 5. In clean networks (Japan mean 7.2, EEA
  9.9 µg/m³ in the cached data) that is a large share of the residual MSE; in Delhi-type cities (mean 42) the anomaly
  error dominates.
- **Measurement — admissible descriptors only** (must exist for a city with no monitors; gotcha #73):
  - CV of GHSL population density over the UC's 1 km cells; CV of OSM major-road length density (motorway, trunk,
    primary) over 1 km cells; CV of VIIRS monthly radiance over 500 m cells.
  - Industrial footprint: OSM `landuse=industrial` area share in the UC; count of power plants within 30 km (WRI Global
    Power Plant Database v1.3, frozen 2021; Global Energy Monitor coal/gas trackers as a sensitivity, check licence).
  - **Inadmissible for H3:** the observed CV of site means, the COD, monitor density, site-type mix. They are
    network-derived. They may be **reported** as descriptive context and used to explain the curve post hoc, never as
    C predictors for a new city.

### 1.4 Population: size, density, sprawl, polycentricity

- **Mechanism.** A station's spatial representativeness for urban-background PM2.5 is a few km; large, sprawling or
  polycentric cities have more population outside any one station's footprint → smaller relative k = 1 gain in the
  representativeness part, steeper k-curve.
- **Expected effect.** log(UC population) and polycentricity: negative association with the k = 1 → 5 gain being
  exhausted, i.e. big cities keep gaining **[E]**. Probably weak against the income effect.
- **Measurement.**
  - GHSL GHS-POP R2023A (100 m; epochs 1975–2030 in 5-year steps; Earth Engine `JRC/GHSL/P2023A/GHS_POP`) — use epoch
    **2025** (window 2023-07 → 2026-06), 2020 as sensitivity. GHS-BUILT-S R2023A (100 m) for built-up surface.
    GHS-SMOD R2023A (1 km) defines the UC (settled). GHS-UCDB R2024A for UC attributes (population, area, GDP).
  - Sprawl: built-up m² per inhabitant in the UC.
  - Polycentricity: number of local maxima of 1 km population density, smoothed at 2 km, holding ≥ 10 % of the global
    UC maximum; and the share of UC population outside a 5 km disk around the population-weighted centroid. Freeze both
    definitions before scoring.

### 1.5 Temporal activity patterns

Mechanism common to all: CAMS NRT emissions carry **fixed** monthly, weekly and diurnal profiles (CAMS-GLOB-TEMPO v2.1,
0.1°, Guevara et al. 2021, ESSD 13:367) **[V, abstract level]** and no national holidays or festivals. ERA5 knows
nothing about activity. So F1 can only learn a day-of-week signal if day-of-week is an input; it cannot know a holiday
unless a calendar is an input. A station sees all of it. Prediction: **the station's gain is concentrated on
unrepresented-activity days**, and with MSE as the loss a handful of extreme days can carry a large share of θ.

| pattern | direction on PM2.5 | literature size | in window? |
|---|---|---|---|
| weekday/weekend | weekend lower for primary PM; weak for PM2.5 | No good multi-city PM2.5 % found **[S]**; NO2 Sunday/average 0.72 → 0.88 in US cities 2005–17 (satellite) **[S]**; Kandy CEA Sunday mornings 21 % below weekday mornings, whole-day effect smaller (F.157) **[V]** | yes |
| public holidays (national) | usually lower (traffic, industry off) | site-specific; expect ≤ 10 % **[E]** | yes |
| Diwali (IN) | strong rise, night after | Ghei & Sane 2018 (PLOS ONE): ~+40 µg/m³ hourly-panel effect, 21–27 % over a 12 h window **[S]**; 24 h after Diwali 488 vs 157 µg/m³ pre-festival, Delhi CPCB 2021–25, news analysis, not peer-reviewed **[S]** | 2023-11-12, 2024-10-31/11-01, 2025-10-20/21 |
| Lunar New Year (CN, KR, TW, others) | eve/first-night fireworks spike; holiday week lower | direction well documented, sizes city- and regulation-dependent **[S]** | 2024-02-10, 2025-01-29, 2026-02-17 (eve the day before) |
| New Year's Eve fireworks (EU, UK, US, JP less) | spike 31 Dec 23:00 → 1 Jan 03:00 local; daily mean of 1 Jan raised | hourly peaks of several hundred µg/m³ at urban sites in DE/NL are reported **[S]** | 3 events |
| Guy Fawkes (UK, 5 Nov), 4 July (US), Bonfire nights | evening spike | **[S]** | 3 events each |
| Eid / Ramadan | evening activity shift; Eid holiday lower | weak **[E]** | few panel cities affected (ID, MY if obtained) |
| heating season | strong rise where heating uses solid fuel (Poland, Balkans incl. Serbia, northern China district heating 15 Nov → 15 Mar) | large, seasonal; CAMS carries a seasonal profile but its timing is fixed | yes |
| agricultural burning | regional, episodic: Punjab/Haryana Oct–Nov; northern Thailand Feb–Apr; Mexico Apr–May; Brazil Aug–Oct | Delhi: share from stubble burning on peak days often quoted 20–40 % **[S]** | yes |
| school terms | small traffic effect | no global calendar | excluded (§2.6) |
| COVID | lockdowns | none in panel countries after 2023-07 (China ended Dec 2022) | excluded (§2.6) |

Measurement:
- **Holidays:** python `holidays` (installed in the venv, **v0.107**; pin it and record the version in the frozen
  spec) for national + subdivision public holidays per ISO code. Lunar and Hindu dates (Diwali, LNY, Eid) must be
  checked against an authoritative calendar for 2023–2026 before freezing; where a festival is observed on two days
  (Diwali 2024, Eid 2025) flag both.
- **Fireworks-day table:** a hand-built, pre-committed CSV `fireworks_days.csv` (ISO, local date, event), committed
  before any scoring. NYE flags both 31 Dec and 1 Jan local dates because the spike straddles local midnight.
- **Weekend definition:** per ISO (Sat–Sun everywhere in the current panel; Fri–Sat or Fri for some Muslim-majority
  countries if added). A table, not a library default.
- **Burning days:** GFAS v1.2 daily PM2.5 fire emission (0.1°, NRT, ADS; it is also what CAMS NRT uses) summed within
  300 km of the population centroid; a **burning day** = top decile of that city's in-window distribution with
  ≥ 1 t/day (threshold frozen in discovery). FINN v2.5 (daily, point-based) and FIRMS VIIRS 375 m counts as
  sensitivities. GFED5 excluded (latency).
- **Heating:** HDD (base 15.5 °C) from ERA5 at the centroid — from the meteorology expert — crossed with the EDGAR
  RCO share.

### 1.6 Economic level and regulation

- **Mechanism.** Income proxies inventory quality, the share of unmeasured sources, the density of prior monitoring
  that went into global products (CAMS assimilates satellite AOD, not surface PM2.5, but satellite-derived and
  inventory products are tuned where monitors are dense), and the instrument/QA regime. Monitoring density itself
  rises with GDP (Martin et al. 2019, Atmos. Environ. X, "No one knows which city has the highest concentration of
  fine particulate matter") **[S]**.
- **Expected effect.** Same direction as §1.2; they are one factor seen two ways. Use income as the **primary**
  stratifier and keep the emission-share measures as explanations.
- **Measurement.** World Bank income classification FY2026 (GNI 2024, published July 2025) per ISO, collapsed to
  HIC vs non-HIC (only 2 levels are estimable); WDI GDP per capita PPP constant 2021 $ (`NY.GDP.PCAP.PP.KD`, 2023) as a
  continuous sensitivity. Subnational: GHS-UCDB R2024A GDP attribute, or Kummu et al. gridded GDP per capita
  (verify latest year). Regulation: national annual PM2.5 standard (µg/m³) from the UNEP 2021 legal assessment /
  national sources — exploratory only; it is nearly collinear with income in this panel.

### 1.7 Station siting relative to people

- **Mechanism.** (a) A traffic or industrial input station reads high against a population-weighted truth, so S1 read
  directly carries a level bias and S1c recalibrates F* towards the wrong level. (b) Truth built from traffic sites
  over-states residential exposure. (c) Regulators may site monitors away from hotspots: US evidence that new monitors
  in counties near the standard are placed in relatively clean areas (Grainger & Schreiber 2019, AEA P&P 109:277)
  **[S]**; this makes the truth biased low against true exposure for **both** arms, so it biases the level the free
  estimate is trained to and is mostly common to F and S (θ is a ratio) — but it is not neutral if it differs by
  network.
- **Expected effect.** Traffic-site input station: S1 level bias +10–30 % against urban background for PM2.5 **[E]**
  (the traffic increment is much smaller for PM2.5 than for NO2); θ for traffic input draws clearly worse than for
  background draws in clean networks, little difference in polluted ones.
- **Measurement.**
  - Declared labels where they exist: EEA station type (traffic/industrial/background) and area (urban/suburban/rural);
    AQS location setting and measurement scale; UK AURN site type. OpenAQ, CPCB, Air4Thai, SINAICA, Japan and Korea
    feeds carry none or inconsistent ones.
  - **Derived siting class for every site** (frozen rule): `traffic-like` if distance to the nearest OSM motorway,
    trunk or primary road < 50 m, or major-road length within 100 m > 200 m; `industrial-like` if OSM
    `landuse=industrial` covers > 20 % of a 500 m disk or a power plant ≥ 100 MW lies within 3 km; else `background`.
    Validate on the EEA + AQS + AURN declared labels in discovery (report κ and the confusion table); thresholds may be
    tuned **once**, in discovery, then frozen.
  - People around the network (descriptive, network-derived): share of UC population within 2 km and 5 km of any site;
    population-weighted distance to the nearest site.

---

## 2. How each factor enters the design

### 2.1 The truth (challenge to the settled definition, with reasons)

The settled truth (population-weighted Voronoi daily anomaly mean over held-out sites ≥ 2 km from the input station,
GHSL population, cap 50 %, plus the weighted long-run level) is right in principle. It needs **three additions**:

1. **Site type.** Industrial-like sites (derived or declared) are excluded from the truth and from input draws in the
   primary analysis. Traffic-like sites stay in input draws (operators do place them) but are excluded from the truth
   when the city keeps ≥ 3 background truth sites; otherwise the city keeps them and is flagged. Reason: a Voronoi cell
   assigns its site's reading to every resident in it; a traffic site misassigns a kerbside level to a residential
   population.
2. **Fixed weights.** Weights are fixed per (city, input-draw) over the whole window. A day is valid only if truth
   sites holding ≥ 80 % of the weight are valid; missing sites' anomalies are not re-weighted away (that would change
   the target's composition day to day, a listed failure). Sensitivity: complete-case days only.
3. **Coverage rule.** Report, per city, the share of UC population inside truth Voronoi cells whose site lies within
   5 km of the cell's population; flag cities below 0.5 and show θ without them as a sensitivity.

Alternatives, all pre-specified as sensitivities (S-T1 … S-T5), computed for every city:

| id | weighting | what it represents | expected Δθ vs primary |
|---|---|---|---|
| primary | GHSL POP R2023A epoch 2025, 100 m, Voronoi clipped to the UC, cap 50 % | night-time/residential exposure | — |
| S-T1 | equal weights over truth sites | the network's own mean (old-target-like, but disjoint) | small; site CV 0.14 bounds level shifts to a few % |
| S-T2 | LandScan Global 2023 (1 km, **ambient 24 h** population; release Dec 2024; licence stated CC BY 4.0 only by the GEE community catalogue — confirm at landscan.ornl.gov) | daytime-inclusive exposure, weight moves toward the CBD | small; sign: truth level rises where CBD sites are traffic-like |
| S-T3 | GHSL GHS-POP epoch 2020 | sensitivity to epoch | ~0 |
| S-T4 | background-only truth (all traffic-like removed, city dropped if < 3 sites) | residential background | reveals siting dependence |
| S-T5 | WorldPop 2025 constrained 100 m | independent population model | ~0 |

**Day vs night population.** For a **daily mean** truth the right weight is time-averaged exposure, which is closer to
the ambient (LandScan) than the residential (GHSL) distribution. I nonetheless keep GHSL as primary because (i) it is
census-based, open and versioned, (ii) LandScan's method changed in the 2023 release, and (iii) the expected difference
in θ is small relative to between-network heterogeneity. There is **no global day/night population product** (LandScan
USA day/night is US-only, 90 m); do not build a hybrid. Pre-commit rule: if primary and S-T2 or S-T4 differ in the sign
of the pooled effect, or by > 0.1 in pooled θ, both are reported as co-primary.

### 2.2 The free estimate F1: static geography from my domain

F1 must use every admissible stream it is entitled to (gotcha #82, `require_covers`), or the k = 1 gain is inflated
exactly as in the old Bud0. From my domain F1 gets, all static per city and all available for an unmonitored city:
log UC population (GHS-UCDB), built-up share, population-weighted VIIRS radiance (annual VNL v2, latest year —
verify), EDGAR v8.1 2022 totals and sector shares in the UC, local-share index L, major-road density, income group, and
GDP per capita PPP. Day-level: day of week, the public-holiday flag, the fireworks-day flag, GFAS fire emission within
300 km (it is NRT and free, so it is admissible for a 2027 user). **Without the calendar and fire inputs F1 is a
strawman on exactly the days where the station wins most.** F0 (raw CAMS) stays as is.

### 2.3 Moderators of θ (k = 1) and of the curve slope

All human-side moderators are **exploratory** except as noted. Reasons: ~16–20 networks, most HIC; a network-level
moderator with two groups of ~8–10 networks and τ ≈ 0.3 has a standard error of the group difference ≈ 0.15, so only
differences ≳ 0.4 in θ are detectable at 80 % power **[E, rough]**.

| factor | role | level | confirmatory? |
|---|---|---|---|
| income group (HIC vs non-HIC) | **stratifier of the D/Cn draw** (with region); candidate C predictor for H3 | network | the stratification is binding; the moderator test is exploratory |
| local-share index L, RCO share, fire intensity | candidate C predictors for H3; meta-regression moderators | city | exploratory in D; at most 3 C predictors are fixed after discovery, then confirmed only through H3 |
| UC population, sprawl, polycentricity, heterogeneity proxies (§1.3) | moderators of the k = 1 → 5 slope | city | exploratory |
| input-station siting class | design moderator (θ by draw class) and the operator-rule arm | draw | exploratory; operator rule is a settled arm |
| weekend / holiday / fireworks / burning / heating days | day-level strata of the loss | day | exploratory; one pre-committed robustness (below) |

My a-priori ranking for H3's C set (to be chosen in discovery, by the rules the statistician sets): (1) income group,
(2) EDGAR RCO + AWB share, (3) GFAS fire intensity within 300 km. Population and heterogeneity proxies are for the
curve slope, not for k = 1.

### 2.4 Day-level strata and the pre-committed robustness

- Report θ separately for: weekdays, weekends, public holidays, fireworks days, burning days, heating-season days.
- **Pre-committed robustness R-H:** recompute the pooled θ with fireworks days and the city's top 1 % truth days
  removed. If the headline sign flips, the paper says the station's value rests on extreme events.
- Report the share of the total MSE reduction coming from the top 5 % of days per city (tail concentration).
- Fireworks days stay in the **primary** analysis: they are real exposure days and the question is about exposure.

### 2.5 Input-station draws

- Every eligible site in turn (settled); report θ by derived siting class (background / traffic-like); industrial-like
  sites excluded from draws in the primary analysis, included in a sensitivity.
- Operator-rule arm: the **derived-background** site nearest the GHSL population-weighted centroid; where declared
  labels exist and disagree with the derived class, use the declared label and log the disagreement.

### 2.6 Excluded, with reasons

- **School terms:** no global, open, multi-year calendar; their traffic effect is partly in day-of-week.
- **Construction dust:** no global activity dataset; it enters only through site-level heterogeneity.
- **COVID:** the window starts 2023-07-01; no panel country had lockdowns after that date (China's ended Dec 2022).
  Post-COVID changes in weekly travel patterns are absorbed by the day-of-week input. Check: list each panel country's
  last national restriction date in the data appendix.
- **Mobility data:** Google COVID-19 mobility reports ended Oct 2022; no free global successor.
- **HTAP v3, REAS:** end before the window.

---

## 3. Threats and confounds, and how to block them

1. **Income ≡ region ≡ provider ≡ instrument ≡ climate.** Non-HIC networks are also tropical/subtropical, use
   different instruments (BAM vs TEOM-FDMS vs β-gauge) and different QA. Any income moderator is ecological and
   confounded. Block: network random effect; no causal wording; report the moderator with and without the tropical
   indicator, and say plainly that they cannot be separated with this panel.
2. **Leakage through descriptors (gotcha #73).** Monitor density, observed site CV, COD, site-type mix and anything
   computed from the network's own data are inadmissible as C predictors. An automated check: every C predictor must be
   computable from a file list that contains no PM2.5 measurement.
3. **Truth contaminated by siting.** Blocked by §2.1 (site type, fixed weights, coverage) and S-T4.
4. **Holiday calendar errors.** Lunar dates and observance shifts: verify against an authoritative calendar per country
   and commit `fireworks_days.csv` + the `holidays` version before scoring.
5. **Local-day boundary for night events.** NYE, Diwali and LNY spikes straddle local midnight: both local dates
   flagged; this also stress-tests the local-day code (settled rule).
6. **CAMS already knows fires.** CAMS NRT uses GFAS, so a fire covariate partly duplicates information in F0; that is
   fine for F1 (it learns the residual) but means "burning days" measure CAMS's fire **error**, not fire presence.
7. **Static inventories in a moving window.** EDGAR 2022 is used for 2023–26. Emission trends (China's continuing
   declines, India's NCAP) make the level bias drift: this is a time issue, not a geography one, and the prospective
   2027 arm will show it. Report θ by window year.
8. **MSE dominated by a few days.** Blocked by R-H and the tail-concentration report.
9. **Population product artefacts.** GHSL disaggregates census units; in informal settlements populations are
   under-counted. Sensitivity S-T5 (WorldPop) is the check.

---

## 4. Needs from the other experts, and disagreements

**Needs.**
- Geography: the UC polygons, time zones and the population-weighted centroid (one definition, shared by F0, F1,
  the operator rule and my descriptors).
- Meteorology/climatology: HDD at the centroid, stagnation/BLH and rain day flags, so heating-season and burning-day
  effects are not confused with stagnation (heating season and inversions coincide in winter).
- Statistics: the fixed-weight truth rule, how many C predictors H3 can carry with ~16–20 networks, and the power of
  the income moderator.
- Data: per provider, which siting metadata fields exist (EEA station type/area, AQS location setting, AURN type) so
  the derived classifier can be validated.

**Disagreements / changes requested to settled points.**
1. The truth needs the site-type rule, fixed weights and the coverage rule (§2.1). Without them a traffic-heavy
   network silently changes what "population-weighted" means.
2. F1's "static geography" must include the emission, activity and calendar inputs of §2.2, enforced by a coverage
   assertion; otherwise the k = 1 gain is inflated (F.84 repeated).
3. The operator-rule arm needs an objective, frozen background classifier where providers give no labels.
4. **Supply cost of point 1.** The census shows 127 cities / 16 networks at ≥ 8 sites (D 30 km) but only 7 networks
   with ≥ 3 cities; requiring ≥ 3 *background* truth sites will cut this further. Before freezing, the data expert
   should report the panel size under S-T4's rule; if it drops below ~60 cities, keep S-T4 as sensitivity only (my
   recommendation as written above).

---

## Sources consulted this session (search level unless marked)

- Thunis et al. 2021, ACP 21:18195 — https://acp.copernicus.org/articles/21/18195/2021/
- European urban cores, Sci. Rep. 2024 — https://www.nature.com/articles/s41598-024-60946-2.pdf
- JRC Urban PM2.5 Atlas — https://publications.jrc.ec.europa.eu/repository/bitstream/JRC108595/kjna28804enn.pdf ;
  2023 edition news https://joint-research-centre.ec.europa.eu/jrc-news-and-updates/new-atlas-zooms-europes-city-specific-air-pollutants-sources-and-measures-take-2023-11-22_en ;
  EGU24-2812 presentation https://presentations.copernicus.org/EGU24/EGU24-2812_presentation.pdf
- Grainger & Schreiber 2019, AEA P&P 109:277 — https://www.aeaweb.org/doi/10.1257/pandp.20191063
- Guevara et al. 2021, CAMS-TEMPO, ESSD 13:367 — https://essd.copernicus.org/articles/13/367/2021/
- Ghei & Sane 2018, PLOS ONE (Diwali) — https://pmc.ncbi.nlm.nih.gov/articles/PMC6089419
- Diwali speciation, arXiv 2011.14402 — https://arxiv.org/abs/2011.14402v2
- Post-Diwali 2025 Delhi (news) — https://www.business-standard.com/india-news/delhi-air-quality-post-diwali-2025-very-poor-pm25-five-year-high-125102100749_1.html
- MERRA-2 India evaluation, AJAE 2022 — https://link.springer.com/article/10.5572/ajae.2022.039
- CAMS/MERRA-2 carbonaceous aerosol IGP, ES:Atmos 2021 — https://pubs.rsc.org/en/content/articlehtml/2021/ea/d1ea00067e
- Intra-urban PM2.5 variability: Pinto et al. 2004 (EPA) https://assessments.epa.gov/risk/document/&deid=84284 ;
  Wilson et al. review https://www.research.ed.ac.uk/en/publications/a-review-of-intraurban-variations-in-particulate-air-pollution-im/ ;
  western US monitors https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10181715/ ; 23 Chinese cities https://pmc.ncbi.nlm.nih.gov/articles/PMC5975381
- LandScan Global 2023 — https://www.nga.mil/news/NGA_Oak_Ridge_release_LandScan_Global_2023.html ;
  GEE catalogue https://developers.google.com/earth-engine/datasets/catalog/projects_sat-io_open-datasets_ORNL_LANDSCAN_GLOBAL
- Weekly NO2 cycle weakening (search snippet) and PM2.5 weekly-cycle studies — https://pmc.ncbi.nlm.nih.gov/articles/PMC9510312
- Project ledger: F.43, F.130–F.132, F.137, F.157 (Kandy partition, CEA level, weekly cycle).
- Martin et al. 2019, Atmos. Environ. X — cited from memory **[S]**; confirm before use.
