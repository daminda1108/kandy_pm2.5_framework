# Paper 1 redo: hostile methods review of the plans and the alternatives (2026-12-17)

Reviewer stance: an environmental statistician working on network design, value of information (VOI) and data fusion,
asked to judge the **plans** before any redo is run. I read the following:
- the briefing (§1 and the decisions);
- `audit_1_station_worth.md`;
- the draft registration (`prereg_station_count_curve_confirmation_DRAFT.md`);
- the decomposition spec;
- the paper draft's abstract, introduction, methods 2.1–2.3, results 3.2 and discussion 4.1, 4.2 and 4.4;
- ledger entries F.115–F.124, F.138, F.174, F.181, F.184 and F.185;
- the code: `ladder_v2.py`, `ladder_v2_review_k_fix.py`, `budgets.py`, and the meta code path in `ladder_v2_confirm.py`.

Every number in §4.7 was computed read-only from the audit's per-city vectors. The scripts are in
`C:\Users\levi08\AppData\Local\Temp\claude\s\247379704668\scratchpad\p1_design\` (`power.py`, `power2.py`). Nothing in
the repository was changed except this file.

## 0. Verdict in five lines

1. **Do not rescue the old design.** Its estimand is the k-station mean against the mean of other stations in the
   same archive cluster. That is network self-consistency, and it is already published: by Bajgain et al. 2026 for
   low-cost networks, and in the EPA removal-bias and correlation assessments for regulatory networks. Its headline
   number is mostly a measure of how weak the comparator is.
2. **One question is genuinely open and decision-relevant.** For a city with no monitor, what does a first reference
   monitor add over the best free estimate the city can already get? How much does that vary between networks, and can
   the variation be predicted before the monitor is bought? No paper I found answers this across many networks with a
   leave-one-network-out design.
3. **Heterogeneity sets the limit, not the sample size.** Against a strong free comparator the first station's effect
   is highly heterogeneous between networks: the SD of the log MSE ratio is about 0.55 between networks and 0.52 within
   them. A registered "average gain above a smallest effect of interest" has power of about 0.1 against a strong
   comparator, with any realistic number of networks. The confirmatory target must therefore be **superiority (> 0)
   plus a calibrated prediction interval for a new network**, not a precise average.
4. **The 2019–2026 OpenAQ/CNEMC panel is largely spent.** The fresh pool is mostly CNEMC, which is one network. The
   cleanest confirmation is therefore **whole held-out networks plus a prospective 2027 window**, on a panel and
   comparators frozen before either is touched.
5. **Reuse the data plumbing, not the estimator, the shrinkage, the target, the clusters or the numbers** (§5).

## 1. What is already known (literature map)

Legend: **[full]** = I read the abstract and the main methods/results; **[abs]** = I read the abstract or a listing
page only; **[snip]** = search-engine snippet or secondary report only. Anything marked [abs] or [snip] must be read
in full before it is cited for a specific number.

| strand | key works | what is established | what it does **not** settle |
|---|---|---|---|
| How many sensors recover the network mean | **Bajgain et al. 2026**, *ACS ES&T Air* 3(10):2513, doi 10.1021/acsestair.6c00035 **[abs]**, Duke listing. Dhaka (35 LCS), Lucknow (71), Chicago Open Air (277). 10,000 random subsets per n; n = 1 enumerated; metrics MdAPE and 95th-percentile APE, period and daily. | ~10 well-maintained, spread-out sensors give MdAPE < 10 % for period and typical daily means (n = 10: period 1.9–5.6 %, daily 2.6–5.8 %). One sensor: period MdAPE 5.2–17.8 %, P95 APE 18.5–59.9 %. Tails, hotspots, exceedance and exposure "need different designs". | Truth is the deployed network itself, and it is low-cost. Three cities. No free-product comparator, no reference truth, no cross-network generalisation, no population weighting. **This pre-empts our old estimand exactly; it does not pre-empt a comparison against free products.** |
| Regulatory redundancy assessment | 40 CFR 58.10(d) five-year assessments; EPA NetAssess tool (area served, population served, **removal bias**, inter-site correlation, exceedance probability) **[snip]**, via state reports (Philadelphia 2025, Sacramento 2025, LADCO 2015). Martuzevicius et al. 2005, Cincinnati, 13 → 8 sites at 9 % precision loss (cited in audit 1). | The value of a site *within* an existing network is routinely measured by removal bias and correlation. Only a minority of PM2.5 sites qualify for removal (10 of 124 in LADCO 2015 [snip]). | It answers "which site can we drop?", not "what does the first site add to a city with none?". Always single-network and US-centred. |
| Model-based design (kriging variance, entropy) | Guttorp, Le, Sampson & Zidek 1993; Zidek, Sun & Le 2000; Le & Zidek 2006; Ainslie et al. 2009 (entropy redesign of a single-pollutant network) **[snip]**. Wang, Le & Zidek 2020 on near-optimality of max-entropy designs **[snip]**. Choi 2026 (VOI-based LCS placement in Texas; placement strategies differ by ~1.5–2 %) is cited in the draft; I have not verified it. Verghese & Nema 2022 review of 77 studies is also cited in the draft. | Where to add or remove a site, given a stationary spatial model. VOI and entropy criteria are standard. Placement strategies often differ little. | These rely on the model's own predictive variance, not on held-out truth. Single region. No comparison with free global products. **Network-design optimisation is crowded; a new optimiser would not be novel.** |
| Data fusion and downscalers | Berrocal, Gelfand & Holland 2010 (JABES; AOAS bivariate) and the 2012 *Biometrics* extension. The extension reports that the **predictive gain of fusion is greater at hold-out sites far from monitors** **[snip]**. Bi et al. 2020 ES&T: PurpleAir added to a 1 km random-forest model in California; spatial-CV R² 0.81, temporal CV not improved **[abs]**. | Fusion of a CTM or satellite with monitors beats either alone. The added value of monitors decays with distance. LCS can add spatial, though not temporal, skill once calibrated. | Fusion skill as a function of monitor count, **in cities that start with zero monitors**, across many networks and scored on independent held-out sites: I did not find this. |
| Satellite products and monitor density | Martin et al. 2019, *Atmos. Env. X* **[abs]**: only 24 of 234 countries have more than 3 monitors per million people; 141 have none; mean population distance to the nearest monitor 220 km; satellite and CTM biases above 50 µg/m³ at individual sites. Hammer et al. 2023 **[snip]**: uncertainty is largest where monitors are sparse. Location-grouped CV in Africa: R² 0.13 against > 0.9 for random splits (arXiv 2604.22787) **[snip]**. | Global products are least reliable where monitors are absent, and random-split CV overstates their skill badly. | The daily city-mean skill of the free products, under leave-one-network-out, against the alternative of installing one monitor. |
| One or a few LCS fused with satellite AOD | **Malings et al. 2020**, AMT 13:3873 **[full]**: MAIAC AOD to PM2.5 conversion with LCS in Pittsburgh, Rwanda, Malawi and Kinshasa. Satellite plus a sparse LCS network gave about 40 % better accuracy than LCS alone (CvMAE 0.5 → 0.3, Rwanda). A conversion factor from one Kigali site transferred poorly across Africa. In dense Pittsburgh, nearest-monitor interpolation beat the satellite. Westervelt et al. (West Africa satellite-ML) **[snip]**. | A few local sensors plus satellite beat either alone in a data-poor city. **A single site's calibration does not transfer.** | Only a handful of cities. Not scored against independent reference truth across networks. |
| CTM and reanalysis skill without local stations; MOS | CAMS forecasts have large, spatially varying biases (China/US, Remote Sensing 2020) **[snip]**. Persistence beat CAMS in Mexico City **[snip]**. Keller et al. 2021 ACP: per-site XGBoost bias correction of GEOS-CF at ~5,756 OpenAQ/EEA sites **[snip]**. CAMS deep-learning MOS on OpenAQ improved 78 % of 102 PM2.5 stations **[snip]**. | Raw CTM daily PM2.5 is weakly skilful and biased. **Per-site MOS works where a site exists.** Persistence is a hard baseline. | Whether a MOS trained on other networks transfers to a city with no monitor (I found no leave-one-city-out or leave-one-network-out CAMS MOS test). The size of the gap to one local monitor. |
| Population-weighted representativeness | Hohenberger et al. 2021, PLoS ONE (Hong Kong PHNI: PM2.5 0.82) **[snip]**. Their follow-up: adding up to 400 simulated LCS improves PM2.5 representativeness by ≤ 16 %, **quality matters more than number** **[snip]**. Wang, Marshall & Apte 2024, ES&T Letters: the US network misses hotspots holding ~2.8 M people **[snip]**. | Exposure-weighted representativeness metrics exist. They are model-based and single-city. | Measured, multi-network, against free products. |
| Equity-targeted placement | Kelp et al. 2022 ERL (mrDMD, contiguous US) and Kelp et al. 2023 GeoHealth (four segregated US cities, cost-constrained mrDMD) **[abs/snip]**. | Data-driven siting algorithms for extremes and equity. | Not about the value of the first site. |
| OpenAQ global analyses | Martin 2019 (above). OpenAQ "state of play" reports. | The monitoring gap is quantified. | Value per added monitor. |

**What is genuinely open (my reading):**
1. **The first-monitor VOI across many networks against the best free estimate**, with the free estimate built
   without any data from the target city or its network, scored on independent reference sites. Nobody reports
   this.
2. **Whether that value can be predicted before installation** (from climate, city size and emission density, the
   free product's expected skill, and the uptime that can be committed), with a calibrated prediction interval for a
   new network.
3. **The borrowed-station problem**: how fast a monitor in a *neighbouring* city loses value with distance, and the
   distance at which free products beat it. Most of the world's population is ~220 km from a monitor.

The draft introduction's gap statement ("nobody has measured the marginal value of observation-stream types across a
global panel of cities…") is too broad as written. It must cite Bajgain 2026, the EPA assessments, Berrocal-type
fusion and Malings 2020, and be narrowed to (1)–(3).

## 2. Defects of the old design that bear on any redo (beyond audit 1)

Audit 1 lists D1–D10. I confirm them and add the following defects, found in the code. Each would have survived a
"clean re-run".

- **R1. The recalibration arms are in-sample in time.**
  - What happens: `rcal{k}` fits `_affine(x, bud0)` on **all** days the k stations report, including the scored days.
    `ladder_v2.rungs` does the same for Bud1/Bud2 unless `calib_before` is set.
  - Why it is wrong: a deployed city estimate can only use past station data.
  - Consequence: the calibration arm (and the old registered H1, +8.5 %) is optimistic. The redo must fit forward in
    time (expanding window, or train year / score year).
- **R2. The target changes composition day to day.**
  - What happens: `obs` is the mean of whichever held-out stations are valid that day. With 3–16 held stations and
    coverage 0.5–0.99, the target's site mix varies.
  - Consequence: this adds between-site level differences as artificial "day-to-day" variance. Persistence and a lone
    station are scored against a moving average of different sites.
  - Redo: a site-offset-adjusted truth, i.e. a mixed model or a mean of site anomalies plus a fixed site-mean
    composition, or days with all truth sites present. Report both.
- **R3. Shrinkage toward Bud0 with a weight taken as the median over all other cities.**
  - What happens: the weight pools CNEMC (r 0.97, coverage 0.99) with mixed LCS networks (coverage 0.59).
  - Consequence: the weight is a compromise that is wrong for both. F.181 shows the fitted model adds only +0.5 point
    over the raw reading, so the shrinkage machinery contributes complexity without value.
  - Redo: drop it from the primary arm. A fusion arm may learn its weights **across networks** (leave-one-network-out)
    and must beat the raw reading to be kept.
- **R4. Bud0 is leave-one-city-out.**
  - What happens: same-network neighbours on the same days stay in training (F.124 L3).
  - Redo: the free comparator must be **leave-one-network-out**. Where networks are national, that means
    leave-one-country-out.
- **R5. Calendar days are UTC for every city.**
  - Consequence: for UTC+8 (CNEMC) or UTC−5 networks the "day" straddles two local days. This degrades the
    comparator for the networks far from UTC. CNEMC also carried CST stored as UTC, and the full-frame runs used the
    uncleaned data.
  - Redo: use local calendar days throughout, with drivers aggregated to the same local days.
- **R6. The k stations are a random draw.**
  - An agency's first monitor is not random. It is usually an urban-background site near the centre (EEA and AQS
    carry station-type metadata).
  - The random draw answers "a station at a random existing site", which inherits the network's traffic and compliance
    siting.
  - Redo: report both, and make the **operator-rule station** (urban-background type, closest to the population
    centroid) the policy-relevant secondary.
- **R7. Truth and input share the same network's siting and instrument class.**
  - Consequence: a lone station's representativeness is flattered by sharing the truth's siting and calibration
    pedigree, and the free product is not.
  - Redo: spatial blocking (truth sites ≥ d km from the input) and truth restricted to urban-background /
    population-oriented sites where metadata allow. Disclose the bias that remains.
- **R8. Sampling noise in the truth enters both MSEs.**
  - With 3–5 truth sites, the truth carries its own sampling error. That error adds the same constant to both MSEs, so
    any **ratio** of MSEs is biased toward 1: gains are attenuated, by different amounts in different cities.
  - Redo: estimate truth noise by split-half of the truth sites and report a noise-corrected ratio as a sensitivity.
    The primary stays uncorrected, which is conservative.
- **R9. The admissibility checker was built for a Kandy-shaped budget.**
  - `budgets.py` is a sound idea: `require()` and `require_covers()` check both directions.
  - But its stream vocabulary is built around `SENSOR_PAIR = "<= 2 local low-cost sensors (the Kandy budget)"` and a
    nested ladder that the new question does not need.
  - Redo: keep the mechanism; define new streams (FREE_CTM, FREE_SAT, FREE_MET, FREE_GEO, LOCAL_REF_1, NEIGHBOUR_REF_d).
- **R10. Monitor-trained products are hard to keep admissible.**
  - GHAP, van Donkelaar, CAMS-Europe regional analyses (which assimilate surface stations) and any product trained on
    OpenAQ/EEA/AQS sites already contain the target network.
  - CAMS global and GEOS-CF assimilate AOD and meteorology, not surface PM2.5. Check the current CAMS cycle before
    relying on this.
  - Redo: the free comparator may use CAMS global (NRT forecast and EAC4), GEOS-CF, MAIAC AOD, ERA5 and static
    geography only. Monitor-trained surfaces appear only in a labelled sensitivity.

## 3. Candidate study designs

The audit 1 numbers below are for the 86-city frame. "Reference-grade" means the 26 reference-only OpenAQ cities plus
the 12 CNEMC cities (17 networks after ISO harmonisation). Effects are given as % reduction in daily MSE, network-weighted
median (median of network medians), because that is the unit a decision-maker faces. The city-weighted medians are
inflated by CNEMC.

### A. The old estimand, redone cleanly

**Question.** k stations' mean vs a sensorless estimate of the held-out network mean.

- **Novelty:** low. Bajgain 2026 covers the subsample-vs-network part, and EPA removal bias covers redundancy. The only
  addition is "across 40+ networks with a sensorless comparator", and that is a footnote to D.
- **Decision informed:** how many stations a network needs, which is a network-design question for cities that
  already have networks.
- **Feasibility:** high. Everything is on disk.
- **Threats:**
  - the target is circular (stations define the city);
  - effect sizes are dictated by comparator weakness;
  - siting is shared between input and target.
- **Expected effect:**
  - vs Bud0: ~62 % MSE network-weighted;
  - vs per-city scaled CAMS: ~16 %;
  - vs persistence: ~9 %.
  - The k = 1 → 2 marginal +9 points RMSE (F.174), with steep diminishing returns, as in Bajgain.
- **Verdict:** **do not make this the paper.** Keep the curve as a descriptive supplementary figure, explicitly
  positioned under Bajgain.

### B. The first reference station vs the best free estimate, for population-weighted daily exposure

**Question.** In a city with no monitor, by how much does one reference monitor (read daily, alone or fused with the
free estimate) reduce the error of the city's daily population-weighted PM2.5, relative to the best free estimate built
without any data from that city or its network?

- **Novelty:** high, as far as I could find. Malings 2020 did this for a few African cities with LCS and no
  independent truth. The CAMS-MOS literature corrects at sites that already exist.
- **Decision informed:**
  - "Is a monitor worth buying, or is CAMS plus satellite good enough for daily advisories?";
  - "Should a city with one station still use the free product?";
  - the quantity at stake for every monitor-less city: 141 countries (Martin 2019).
- **Feasibility:** medium-high.
  - Reference networks with at least 8 sites inside GHSL urban centres: AQS/AirNow, EEA, CNEMC, AirKorea, Japan, Taiwan
    EPA, India CPCB, and some Latin-American networks (SINCA, SIATA, Bogotá, CDMX).
  - Free inputs are global (CAMS NRT and EAC4, GEOS-CF, MAIAC, ERA5, GHSL).
  - Population weights from GHSL population and Voronoi cells of truth sites inside the urban centre.
  - Compute is local except the LONO MOS refits.
- **Threats:**
  - R7 (truth and input share siting);
  - R8 (truth noise);
  - the truth sits only where dense networks exist (rich, temperate, CNEMC-heavy), so transport to monitor deserts is
    an extrapolation;
  - CAMS NRT has version changes over time (cycle upgrades), which need to be declared;
  - an LCS-only city cannot be scored at all.
- **Expected effect:**
  - vs an admissible free comparator of Bud0 strength: network-weighted ~60 % MSE, per-city p10/p50/p90 8/65/86 %;
  - vs a comparator as strong as per-city scaled CAMS (an upper bound on any admissible MOS): network-weighted ~16 %,
    p10/p50/p90 −16/43/85 %;
  - the station loses in ~18 % of reference-grade cities.
  - The truth lies in between and depends on how well a LONO MOS transfers. **That transfer is itself one of the
    unknowns this study measures.**

### C. What predicts the first station's value (a predictive model for data-poor cities)

**Question.** Can a city with no monitor predict, before buying, what a station will be worth? Candidate predictors:
- climate band and humidity;
- city size and urban-centre diameter;
- emission density (EDGAR) and the regional-background share (CAMS);
- the free comparator's *expected* skill there (predicted from other networks);
- the uptime the city can commit.

- **Novelty:** high. **Feasibility:** medium. **Power:** low.
  - The main moderator observed so far is coverage (Spearman 0.76). Coverage is an operational choice, so it is a
    lever, not a confounder.
  - The others are confounded with network and region. Climate and instrument class are aliased (F.52/F.107).
  - With ~15–30 networks, a 4-predictor model is barely identifiable.
- **Threats:**
  - ecological confounding;
  - descriptors leaking from the target's own outcome (gotcha #73), e.g. using the realised ρ as a predictor;
  - few tropical networks.
- **Verdict:** **include as the heterogeneity half of B**, with two or three predictors registered in advance and a
  confirmatory test of **prediction-interval calibration on held-out networks** (§4.6). Do not present it as a
  standalone paper.

### D. Data-fusion value at held-out sites (spatial map skill)

**Question.** Free satellite/CTM fusion with and without 1–2 local stations, scored at held-out sites (site-level
daily values, not the city mean).

- **Novelty:** low to moderate. It is the Berrocal/Bi/Malings line.
- **Decision informed:** whether a station improves a map, which is a different decision from the city-mean advisory.
- **Feasibility:** high.
- **Threats:**
  - the project's six spatial nulls (F.61, F.111, F.119/F.123): within-city rank skill ≈ 0.1. The likely answer is
    that one or two stations improve the site-level **level and timing** (the city-mean component) and add nothing to
    the **spatial contrast**;
  - D would mostly re-measure B at site level.
- **Verdict:** report as a **secondary decomposition of B**: site-level MSE split into a city-common part and a
  within-city contrast part. Not a separate primary.

### E. Reference monitor vs low-cost sensor as the first instrument

- **Novelty:** moderate. Hohenberger (simulated) and Bi (spatial CV) touch it; nobody has measured it against
  independent reference truth across networks.
- **Decision informed:** directly relevant, because many cities can afford only an LCS.
- **Feasibility:** **low with the current data.**
  - It needs LCS **collocated** with or near reference truth sites, in many networks. The candidates are
    PurpleAir-at-AQS (US), AirBox at EPA (Taiwan) and some EEA cities.
  - The old panel's "mixed" cities are uncalibrated, and their coverage is confounded (D8).
- **Threats:**
  - calibration choice (EPA US-wide vs local) is a forking path;
  - humidity regime;
  - the tropical gap is the same one that killed contribution 2.
- **Verdict:** **secondary arm** only, restricted to networks where LCS sit inside the same urban centre as ≥ 3
  reference truth sites. Use the EPA US-wide correction, fixed in advance, with no local fitting (a monitor-less city
  cannot fit locally).

### F. Network-design optimisation (where to put the first N stations)

- **Novelty:** low. The field is crowded (Zidek, Kelp, Choi, a 77-study review), and placement strategies differ by
  1–2 % (Choi 2026; F.119/F.124 X5: siting irrelevant).
- **Feasibility:** high, but the project's own data show siting does not matter for the city mean.
- **Verdict:** **drop.**

### G. The borrowed station: the value of the nearest monitor at distance d

**Question.** For a city with no monitor, a monitor in a neighbouring city d km away is often the only local
measurement. How does its daily skill for the target city's population-weighted mean decay with d? At what d does the
free estimate become better?

- **Novelty:** high for the crossing-distance comparison against free products. The decay of inter-site correlation
  with distance is known; the comparison is not.
- **Decision informed:** whether a monitor-less city should use a neighbour's monitor, the free product or a blend,
  and whether a regional monitor can serve several towns (Kandy's own case: the CEA station serves the district).
- **Feasibility:** high in dense regional networks (CNEMC, EEA, AQS, AirKorea, Japan, CPCB).
- **Threats:**
  - the regimes are those of dense regions (e.g. homogeneous North China haze), not monitor deserts;
  - the distance is confounded with terrain, coast and regime.
- **Expected effect:** the project's own background-donor result: an independent network recovered 83 % of a
  same-network series at ~60 km and 45 % at ~150 km (F.115/F.116). A crossing distance of order 100–200 km is
  plausible.
- **Verdict:** **registered secondary of B.** It is cheap, novel and Kandy-relevant.

### H. Operational nowcast value (prospective)

**Question.** The same question as B, but with all fitting frozen and scoring on future days (real-time CAMS NRT plus
yesterday's reading or today's partial reading).

- **Novelty:** moderate. **Decision informed:** advisories. **Feasibility:** high (wait for data).
- **Verdict:** **this is the confirmation route for B** (§4.5), not a separate study.

## 4. Recommendation: one primary question and design

### 4.1 Question and estimand

**Primary question (B, with C as its heterogeneity component):** *For a city without monitoring, what is the daily
error reduction from adding one reference monitor, relative to the best free estimate built without any information
from that city's network, for the city's population-weighted daily PM2.5, and how much does it vary between
networks?*

**Estimand.** For city c, comparator F (free) and arm A (with one station s), the effect is

    θ_c = log[ MSE_c(A) / MSE_c(F) ]

- MSE is over scored local days, and against the truth T_c(t) defined in §4.2.
- θ_c is averaged over input-station draws (§4.4).
- Population quantities:
  - θ̄, the network-weighted median of city θ_c (each network weighted once);
  - τ², the between-network variance;
  - the 80 % prediction interval for a new network.
- Report 100·(1 − e^θ) as "% MSE reduction" and the absolute RMSE beside it.

**Arms.** All are admissible: no truth data enter any arm.

| arm | uses | role |
|---|---|---|
| F0 | raw CAMS global (NRT forecast analysis day 0) at the urban-centre population centroid | free, zero-fit |
| F1 | **LONO free MOS**: gradient boosting on CAMS NRT, CAMS EAC4, GEOS-CF, MAIAC AOD, ERA5 (BLH, wind, T, RH, precipitation) and urban-centre geography, trained on all **other networks**; median of 5 seeds | **primary comparator if chosen on discovery** (§4.5) |
| S1 | the station's daily mean on covered days; F1 on gap days | "just read it" |
| S1c | F1 recalibrated to the station (affine, **fitted forward in time only**) | the calibration-campaign use |
| S1f | fusion: S1c on gap days; on covered days a + b·F1 + c·station, with weights learned **across other networks** (LONO) | the best use of one station; must beat S1 to be kept |
| P (reported, inadmissible) | yesterday's truth (persistence); monthly truth climatology from a past year | how much an *existing* network already knows |

The primary contrast is **H1: S\* vs F\***, where S\* is the better of S1 and S1f and F\* the better of F0 and F1. Both
choices are made **on discovery networks only** and frozen (§4.5).

### 4.2 Target ("truth")

- **Primary:**
  1. Merge collocated sites (rule in §4.3).
  2. Take the de-duplicated reference sites inside the GHSL urban-centre polygon, **excluding** the input station and
     every site within 2 km of it (spatial block).
  3. Compute daily **site anomalies**: the site's local-day mean minus its own long-run mean.
  4. Average the anomalies with **population weights** (GHSL population summed over each truth site's Voronoi cell,
     clipped to the urban centre; no site above 50 % weight).
  5. Add back the population-weighted long-run level.
- This removes R2 and gives an exposure-relevant target. Population weighting is also what separates the study from
  Bajgain's network mean.
- **Registered sensitivities:**
  - equal-weight truth;
  - days with all truth sites present;
  - urban-background truth sites only (EEA/AQS type metadata);
  - noise-corrected ratio (split-half truth noise, R8).
- **Minimum:** ≥ 3 truth sites after blocking. A city needs ≥ 5 merged reference sites (one input, ≥ 3 truth after the
  2 km block, one spare). This deliberately admits smaller networks than the old ≥ 15.
- **Scored days:** local calendar days with ≥ 18 valid hours per site (sensitivity: ≥ 12 h, and ≥ 75 %). Coverage of the
  input station is reported per city.

### 4.3 Panel rules (fixed before any PM2.5 is pulled for new networks)

- **Reference grade only.** Accept networks by provider allow-list, not by OpenAQ's `is_monitor` flag alone: AQS/AirNow,
  EEA, CNEMC (cleaned, Asia/Shanghai, duplicates dropped), AirKorea, Japan (soramame), Taiwan EPA, CPCB/CAAQMS, SINCA,
  SIATA, RMCAB, SIMAT, plus Air4Thai / Thai PCD and others where they are confirmed regulatory.
- **City = GHSL urban centre** (UCDB/SMOD class 30, epoch 2020). Sites outside the polygon are excluded. The polygon
  diameter is a covariate; cap at 60 km.
- **De-duplication:**
  - sites < 100 m apart or with identical coordinates → one site (prefer the FEM/FRM instrument, else the longer
    record);
  - daily r ≥ 0.98, |mean bias| < 5 % and ≥ 60 shared days → a duplicate feed. Report counts per city.
- **Network = provider × country.** ISO-3166 codes asserted, so that no label mixes country names and codes. Every
  network is one cluster.
- **Cap:** at most 6 cities per network in the primary estimate. Excess cities are drawn by a seeded rule and the rest
  kept for sensitivity, so that CNEMC, AQS and EEA cannot dominate.
- **Window:** a common 2022-01-01 → 2026-06-30 for discovery/confirmation. 2027-01-01 → 2027-12-31 for the prospective
  arm.
- **Exclusions,** applied by rule and listed:
  - < 180 scored days;
  - input coverage < 0.3 (reported, not hidden);
  - a missing free stream.

### 4.4 Split and cross-validation

- **Network assignment.** Before any new scoring, assign networks to discovery (D) and confirmation (Cn) with a seeded
  draw stratified by continent and climate band. Roughly 40 % go to D. Previously used networks may sit in D. Cn should
  contain as many networks never analysed by the project as possible (WP1 ledger), plus all newly added providers.
- **Free comparators** F1 and S1f's cross-network weights: **leave-one-network-out** over D ∪ Cn (each network's own
  cities never in training). Under this, a network-specific bias in a provider's instruments cannot leak.
- **Input-station draws per city:** every eligible site in turn as the input (≤ 21 draws if more). θ_c is the median
  over draws. **Operator-rule arm:** the urban-background site nearest the population centroid.
- **Time:** every station-dependent fit (S1c, S1f's a, b) uses only data before the scored day (expanding window, first
  90 days burn-in, not scored).

### 4.5 Registration and the discovery/confirmation split

1. **Now (no new data):**
   - freeze the panel builder, the de-dup rules, the network list and the D/Cn assignment (by hash);
   - write the comparator code;
   - run it on **D only**.
2. **On D (exploratory):**
   - choose F\* (F0 vs F1) and S\* (S1 vs S1f) by pre-written rules: the better network-weighted median, ties to the
     simpler arm;
   - fix the two or three predictors for C, the SESOI and the prediction-interval method;
   - D results are published as discovery, never as confirmation.
3. **Lodge** with the D results attached. The confirmation scorer refuses Cn and 2027 PM2.5 until `REGISTERED.json`
   exists (the existing guard pattern).
4. **Confirm** on Cn networks once.
5. **Prospective arm:** all fits frozen at lodging. Score Jan–Dec 2027 on **all** networks (D and Cn). Blinding is
   guaranteed by time, which covers the weakness that few truly fresh networks exist.

### 4.6 Statistics

- **Unit of inference:** the network, with cities nested. Primary estimator: a random-effects meta-analysis of city
  θ_c (city → network), REML with Hartung–Knapp intervals. Robustness: median of network medians with a network
  bootstrap (cluster-t / wild bootstrap if fewer than 15 networks).
- **Confirmatory hypotheses** (one-sided, Holm over H1–H3 at α = 0.05):
  - **H1 (superiority):** θ̄(S\* vs F\*) < 0.
  - **H2 (the free product adds value once a station exists):** θ̄(S1f vs S1) < 0. It is expected to be small (F.181:
    +0.5 point), so if not powered on D it moves to the reported, non-tested list. Declare this before Cn.
  - **H3 (prediction-interval calibration):** the 80 % prediction interval for a new network, built on D (with the C
    predictors if they are fixed), contains θ_c for ≥ 70 % of Cn cities. A one-sided binomial test against 0.8 with
    tolerance; the exact rule is fixed on D. **This is the test that makes the paper useful to a city without data.**
- **Secondary (registered, outside Holm):**
  - G: crossing distance d\* at which the borrowed-station arm ties F\* (piecewise-linear fit of θ on log d, network
    bootstrap);
  - E: LCS-as-first-instrument vs reference-as-first (only where eligible);
  - the D-decomposition (city-common vs contrast);
  - the operator-rule arm;
  - the 2027 prospective replication of H1–H3.
- **Reported, not tested:**
  - k = 2, 3, 5 with marginals (the Bajgain-type curve);
  - the inadmissible observation-based baselines (persistence, climatology), so a reader sees how much an existing
    network already knows;
  - absolute RMSE;
  - exceedance (WHO 24 h 15 and IT-4 25) balanced accuracy;
  - all completeness-rule sensitivities.
- **SESOI:** 10 % MSE reduction (≈ 5 % RMSE). It is used for **interpretation and equivalence statements**, not as the
  H1 margin (§4.7 explains why).
- **Multiplicity:** Holm within H1–H3. Secondaries are labelled "registered secondary" and never pooled into a headline.

### 4.7 Power (read-only, from the audit per-city vectors; `p1_design/power*.py`)

Effects are resampled by network (two-stage: networks with replacement, then 1–7 cities each), on the log MSE scale.
The shrinkage s multiplies θ (winner's curse). Supported means the upper 95 % network-bootstrap bound is below the
threshold.

**Observed heterogeneity** (reference grade, 38 cities, 17 networks): between-network SD of θ ≈ 0.55–0.64, within-network
SD ≈ 0.44–0.55. Per-city MSE reduction from one station:

| comparator | p10 / p50 / p90 per-city MSE reduction | network-weighted median |
|---|---|---|
| Bud0 | +8 / +65 / +86 % | 61.9 % |
| per-city scaled CAMS (stronger than anything admissible) | −16 / +43 / +85 % | 15.8 % |
| persistence of the network mean (inadmissible) | — | 9.3 %; the station loses in 24 % of cities |

**Power, reference grade:**

| comparator proxy | margin | M = 6 | M = 8 | M = 12 | M = 20 | M = 30 |
|---|---|---|---|---|---|---|
| Bud0-strength | 0 (H1) | — | — | — | — | — |
| Bud0-strength | 10 % MSE | 0.75 | 0.78 | 0.91 (0.81 at s = 0.5) | — | — |
| scaled-CAMS-strength | 0 | — | — | 0.57 | 0.75 | 0.83 |
| scaled-CAMS-strength | 10 % MSE | ≤ 0.13 | ≤ 0.13 | ≤ 0.13 | ≤ 0.13 | ≤ 0.13 |
| climatology-strength | 10 % MSE | — | — | 0.49 | 0.66 | 0.84 |
| all 86 cities, scaled-CAMS-strength | 0 | — | — | 0.94 | 0.99 | — |

**Reading:**
- An H1 margin of 10 % MSE is unpowerable if the admissible MOS turns out nearly as good as per-city scaled CAMS. The
  heterogeneity, not N, is binding.
- H1 at margin 0 needs **≥ 20 reference networks** to reach ~0.75 in the pessimistic case.
- Against a Bud0-strength comparator, ≥ 8 networks suffice.
- So the number of confirmation networks matters more than the number of cities. **Recruiting networks**
  (CPCB, AirKorea, Japan, Taiwan, SINCA, RMCAB, SIMAT, Thai PCD, South Africa SAAQIS, Australia's state networks,
  Canada NAPS, Turkey) is the critical-path task.
- H3 (prediction-interval calibration) is a coverage test, and with ~40–60 Cn cities it can detect a gross
  mis-calibration (coverage ≤ 0.6) but not a fine one.
- **Be explicit in the registration that power depends on the comparator, which D will reveal.** Re-run the power
  analysis on D's realised θ_c before lodging, and do not loosen the margins afterwards.

### 4.8 What it would mean

- **H1 supported:** a monitor-less city gains a stated amount (with a prediction interval) from one reference monitor
  over the best free estimate. That is a quantitative VOI statement no paper currently makes.
- **H1 fails:** the free estimate (transfer-trained MOS) is as good as one monitor for the daily city mean. That would
  be **a major and publishable result** for the 141 monitor-less countries.
- **H3 fails:** the value cannot be predicted for a new city, so a city must measure to find out. That is also useful.
- Every branch yields a paper, which is the property a design for a sceptical author should have.

## 5. What must not be reused from the old pipeline

| item | why not |
|---|---|
| **All old numbers** (+8.5 %, +29.5 / 42.1 / 45.5 / 58.8 %, "CNEMC 58 %", rcal 11–15 %, F.181 decomposition, M1 0.90 / M2 0.00) as evidence for the new estimand | different target, comparator, panel and clusters. They may appear only as "earlier exploratory work". F.181's covered-day share is an identity (D3). |
| **The held-out network mean as truth** (`fr.obs`) | circular (stations define the city), with day-varying composition (R2), siting shared with the inputs (R7), and no population weighting. |
| **Bud0 as the comparator** (`bagged_bud0`, `fit_loco`, the MAIAC + drivers + geography frame) | LOCO, not LONO (R4); no CTM/CAMS stream in the registered form; on UTC days (R5); worse than the oracle mean in 38/86 cities. It may sit in D as one candidate F, nothing more. |
| **The cross-fitted city-median shrinkage weight** (`sh.optimal_weight` median over other cities, `sh.combine`) | pools incompatible networks (R3) and adds nothing over the raw reading (F.181). |
| **`cal_k` / `rcal_k` / Bud1 / Bud2 affine fits on all days** | in-sample in time (R1). |
| **`meta.cluster`** from `ladder_v2_confirm.py:129` / `city_meta` | mixes country names and ISO codes (51 labels for 45 countries); CNEMC as a "family". Rebuild as provider × ISO network IDs, asserted. |
| **`dup_pairs` de-dup** (r ≥ 0.99 and 80 % identical) | found 0 pairs where 96 collocated and 299 near-identical pairs exist (D5). |
| **The "city" = archive cluster** (25 km of a centre, up to 188 km diameter) | regional means (D6). Use the urban-centre polygon. |
| **The frozen fresh panel** (`fresh_panel_ref.csv`, `panel_freeze.json`) and the **DRAFT registration** | built for the old estimand (n ≥ 7 for k ≤ 2, 40 nearest by record span, country clusters). Its H3 cost margin (r = 0.5, "6×") answers a question the new design does not ask. **Do not lodge it.** Withdraw it in writing, so that the record shows it was superseded before any scoring. |
| **The "mixed-grade" panel and uncalibrated LCS** | D8. LCS enter only as arm E, with a fixed EPA US-wide correction. |
| **UTC calendar days** | R5. |
| **`budgets.py` stream vocabulary** (SENSOR_PAIR = Kandy budget, nested Bud0–Bud4) | the mechanism (`require`, `require_covers`) is reusable; the taxonomy is not (R9). |

**What may be reused (with parity tests):**
- OpenAQ S3 fetch (`openaq_archive.fetch`), the night-window scheduler, `complete_station_days` (after a local-day
  change), the CNEMC `--clean` path, ERA5 / MAIAC pulls (`pull_city_monthly`, `_bounded_quarters`), the GHSL
  urban-centre machinery (`build_static_geo_grid.py`), and the OSM extract builder;
- the REGISTERED.json refusal pattern, freeze manifests with sha256, and the `DropLog`;
- the habit of per-unit pairing and split averaging (gotchas #91, #97).

## 6. Questions the author must settle before building

1. **Is the deliverable a policy VOI number (B) or a methods paper about declared budgets?** The draft is still the
   latter. The literature now makes B the only defensible headline. The budget/admissibility idea belongs in the
   methods section, not the title.
2. **Network recruitment.** Which providers can be acquired legally and freely within the night-window rule? The
   design's power depends on ~20 reference networks, not on more CNEMC cities.
3. **CAMS NRT archive.** The real-time forecast history (2022 →) must be obtained with its cycle-change dates. Is ADS
   access sufficient? EAC4 lags by months, so it cannot serve the 2027 prospective arm.
4. **Population weights.** Confirm GHSL POP 2020 (or 2025 epoch) is acceptable, and that the Voronoi-within-urban-centre
   rule is used rather than kriging (simpler, fewer forking paths).
5. **Kandy linkage.** B is defined for cities with ≥ 5 reference sites. Kandy enters only through G (a district
   station serving nearby towns) and through H3's prediction interval applied to Kandy's predictors. It must be stated
   that Kandy is a target of the prediction, not a member of the panel.

## Sources

- Bajgain et al. 2026, ACS ES&T Air 3(10):2513–2525, doi 10.1021/acsestair.6c00035 — https://scholars.duke.edu/publication/1920275 [abs]
- 40 CFR 58 network assessments / NetAssess, via state reports — https://www.airquality.org/ProgramCoordination/Documents/Public%20Notice_2025%205YNA_05282025.pdf ; https://19january2021snapshot.epa.gov/sites/static/files/2020-01/documents/r52015assess.pdf [snip]
- Berrocal, Gelfand & Holland (downscaler; Biometrics 2012 extension) — https://pmc.ncbi.nlm.nih.gov/articles/PMC2990198 ; https://arxiv.org/pdf/1004.1147 [snip]
- Guttorp/Le/Sampson/Zidek entropy redesign; Ainslie et al. 2009 — https://www.stat.ubc.ca/node/8576 ; https://ideas.repec.org/a/bla/jorssc/v49y2000i1p63-79.html [snip]
- Malings et al. 2020, AMT 13:3873 — https://amt.copernicus.org/articles/13/3873/2020/ [full]
- Martin et al. 2019, Atmos. Env. X, "No one knows which city has the highest concentration of fine particulate matter" — https://ore.exeter.ac.uk/repository/handle/10871/38962 [abs]
- Hammer et al. 2023 — https://ntrs.nasa.gov/api/citations/20230008455/downloads/hammer_2023%201.pdf [snip]
- Africa grouped-CV preprint — https://arxiv.org/pdf/2604.22787 [snip]
- Bi et al. 2020, ES&T 54:2152 — https://pubmed.ncbi.nlm.nih.gov/31927908/ [abs]
- Keller et al. 2021, ACP 21:3555 — https://acp.copernicus.org/articles/21/3555/2021/ [snip]
- CAMS forecast bias correction (Remote Sensing 2020) — https://www.mdpi.com/2072-4292/12/22/3813 ; EGU22-1255 — https://meetingorganizer.copernicus.org/EGU22/EGU22-1255.html [snip]
- Hohenberger et al. 2021, PLoS ONE — https://pmc.ncbi.nlm.nih.gov/articles/PMC8162681 [snip]
- Kelp et al. 2023 GeoHealth — https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10499371/ ; Kelp et al. 2022 ERL — https://arxiv.org/abs/2201.01041v2 [abs/snip]
- Wang, Marshall & Apte 2024 ES&T Letters (US network coverage under the new standard) — via https://arxiv.org/pdf/2201.01041 search context [snip; verify]
- EGU26-9786 (checked: a Sri Lanka health-risk abstract, NOT a station-value competitor) — https://meetingorganizer.copernicus.org/EGU26/EGU26-9786.html [abs]
