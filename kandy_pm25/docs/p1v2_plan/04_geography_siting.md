# 04 — Geography of cities and stations (expert 4: monitoring-network design, spatial statistics)

Date 2026-12-17. Read with `00_BRIEF.md`, `docs/p1v2_DECISION_2026-12-17.md` (incl. amendment 1),
`docs/audit_2026-12-16/p1_review_design_alternatives.md` §4.

**Evidence status of the numbers below.** Every number marked **[M]** was measured today from local data by
`scratchpad/p1v2_plan/geo_analysis.py`. Outputs are in `scratchpad/p1v2_plan/geo_out/` (full paths at the end).

The measurements use two sources:
- **(i)** the post-rules reference sites of the old 86-city census (`rules_sites_ref.csv`, 357 sites, 61 cities);
- **(ii)** the station-daily frame of the earlier full-record spatial curve
  (`modular/spatial_curve_full/frame_daily.parquet`). It holds 60 usable clusters and ~1,500 sites, one year each.
  The days are **UTC** days, and the clusters are the **old single-link** ones, clipped at ≈ 50 km.

All of these cities have already been scored, so they belong to Discovery (D) anyway. Nothing here touches a free
estimate or any model output. The analysis uses observed station data only, so it does not contaminate the D/Cn split.
Disclose it as a planning analysis.

Literature marked **[mem]** is cited from memory and must be checked before it is quoted. **[snip]** means seen only
as a search snippet today.

---

## 0. Five findings that should change the plan

1. **The truth set must be fixed across k.** Otherwise the target changes composition with k, which is one of the
   known failures.
   - As written, the truth is defined as "sites ≥ 2 km from *the* input station". At k > 1 that set shrinks and moves
     with every added station.
   - Rule: draw the truth set T first. The input pool is the sites > b km from every T site. Inputs for all k are
     nested prefixes of one ordering of that pool.
   - Feasibility is the same as the independent design to within ±1 city [M] (`B_feasibility_table.csv`). The fix
     costs nothing.

2. **Truth noise flattens the curve, not just the k = 1 ratio.**
   - The daily-anomaly MSE between a 3-site truth mean and the mean of the remaining sites is a median **0.34** of the
     one-station error (IQR 0.30–0.40). It is **0.23** with 5 truth sites and **0.18** with 8 [M]
     (`D_truth_noise_summary.csv`).
   - The station-only curve (no model) falls by **log −0.33 / −0.55 / −0.78 / −0.95** at k = 2/3/5/8 relative to k = 1
     [M]. Independent errors would give −0.69 / −1.10 / −1.61 / −2.08. About half the missing slope is the fixed noise
     floor of a 3-site truth, not real saturation.
   - An uncorrected primary is "conservative" for H1 at k = 1. For the **shape** of the curve it is **biased**: it
     manufactures diminishing returns.
   - **Disagreement with the settled point:**
     - the noise-corrected curve (split-half truth noise) should be the **co-primary** for every k > 1 statement;
     - cities used for k ≥ 5 should need **m_T ≥ 5** truth sites.

3. **Where the first station sits matters, by about 20 % in MSE.** This contradicts the carried-over claim that
   "siting is irrelevant" (F.124 X5; design review §F).
   - Against a random site, at k = 1 with a fixed 3-site truth (paired within city, 59 cities, city bootstrap) [M]
     (`D_scheme_vs_random.csv`):

     | first station | Δ log MSE vs random | 95 % CI | cities where it wins |
     |---|---|---|---|
     | site nearest the network centroid | **−0.23** | [−0.37, −0.13] | 71 % |
     | highest long-run-mean site (traffic / industrial proxy) | **+0.83** raw, **+0.40** level-calibrated | | |
     | lowest-mean site (background proxy) | **+0.35** raw (a level error), **+0.04** calibrated | | |

   - The centroid advantage shrinks with k: −0.14 at k = 2, −0.09 at k = 3, −0.05 [−0.09, +0.01] at k = 5.
   - A maximally spread second or third station is no better than a random one: −0.00 to +0.01.
   - Conclusion: the operator-rule arm (urban background, nearest the population centroid) is a real, separate quantity,
     **not** a footnote. **Siting class drives the level error far more than spacing does.**

4. **Distance is a weak lever inside a city. The nugget dominates.** For daily log-PM2.5 pairs inside one cluster [M]
   (`C_binned_all.csv`, 33,000 pairs):

   | separation (km) | 0–2 | 2–5 | 5–10 | 10–20 | 20–40 | 40–80 |
   |---|---|---|---|---|---|---|
   | median r (log daily) | 0.936 | 0.936 | 0.932 | 0.921 | 0.894 | 0.862 |
   | unshared fraction γ/σ² | 0.072 | 0.073 | 0.076 | 0.087 | 0.114 | 0.151 |

   - About 70 % of the unshared variance at 40 km already exists at 0–2 km. That part is microscale, siting and
     instrument noise.
   - The level difference between sites (median |Δ log mean| 0.12, about 12 %) **does not depend on distance**.
   - Exponential variograms are poorly identified: the sill hits its bound in about half the cities, so the decorrelation
     length L is ≫ the city.
   - Effect of the input-to-nearest-truth distance at k = 1 (calibrated MSE / truth variance) [M] (`D_nn_effect.csv`):

     | input–truth distance (km) | 2–5 | 5–10 | 10–20 | 20–40 |
     |---|---|---|---|---|
     | calibrated MSE / truth variance | 0.110 | 0.117 | 0.150 | 0.183 |

   - So the 2 km block is adequate, and a 5 km block buys little protection. **Record the distance as a per-draw
     covariate** rather than enlarging the block.

5. **A reference station in a neighbouring city carries most of the day-to-day signal.**
   - City-mean daily log PM2.5 between clusters [M] (`F_city_pairs_binned.csv`, 214 pairs with ≥ 150 shared days; the
     pairs below 200 km are mostly JP and KR):

     | centroid separation (km) | < 50 | 50–100 | 100–200 | 200–400 | 400–800 | > 800 |
     |---|---|---|---|---|---|---|
     | median r | 0.96 | 0.92 | 0.84 | 0.74 | 0.50 | 0.24 |
     | unshared fraction | 0.04 | 0.09 | 0.16 | 0.28 | 0.53 | 0.78 |

   - A neighbour 50–100 km away matches an in-city station 10–20 km away on day-to-day anomalies. It does **not** match
     on level.
   - This is a strong k = 0 competitor that the plan ignores (see §2, arm N(d)).

---

## 1. Factors in this domain that can change the curve

Notation: θ_c(k) is the log of the ratio MSE(k stations) / MSE(free estimate F*).

The geography moves θ through **two separate errors**:
- **the free estimate's error at k = 0**, which is set by sub-grid terrain, coast and city size that CAMS at about
  40 km cannot see;
- **the station arm's representativeness error**, which is set by the nugget, the siting class, the city's size
  relative to L, and the distance from input to truth.

| # | Factor | Mechanism | Expected direction and size | Free global measure (2023–27) |
|---|---|---|---|---|
| G1 | **Urban-centre area and diameter** | More area means more unshared variance between one point and the area mean. CAMS still resolves the mean. | Larger UC: S1 error ↑, F error ≈; θ(1) less negative; returns from k > 1 larger. The within-city slope here is γ/σ² +0.04 from 5 km to 40 km [M], so a modest effect. | GHS-UCDB **R2024A** polygons (11,422 UCs, fixed 2025 delineation [snip]); area, max diameter (also a cap). |
| G2 | **Compactness / polycentricity** | Merged conurbations (Ruhr, Randstad, Keihanshin) give a population-weighted truth with several cores. One central station represents only one of them. | Polycentric: S1 error ↑, and the centroid rule fails. Size unknown; the measured r at 20–40 km of 0.89 bounds it. | Polsby–Popper or normalised moment of inertia of the UC polygon. Polycentricity = number of GHS-POP R2023A (100 m, epoch 2025) density peaks > 5,000 inh/km² separated by > 5 km. GHS-FUA R2019A (2015) to flag UCs within one functional urban area. |
| G3 | **Terrain relief / enclosure** | Basins trap emissions at night (Kandy). CAMS at 0.4° averages the valley with the ridge. | Mainly F error ↑, so θ more negative (a station is worth more). The S1 nugget ↑ if sites span heights. Within the 60 old clusters, relief does **not** predict the nugget or L (Spearman ρ −0.16 and −0.27, p 0.27 and 0.06, n = 50 [M]). The effect on F is untested here. | Copernicus GLO-30 DEM (`COPERNICUS/DEM/GLO30`): P95 − P5 elevation in UC + 5 km; elevation spread of the sites; topographic position index (TPI) at the input. Relief and enclosure already exist for the old clusters (`frame_terrain.csv`). |
| G4 | **Coastal vs inland** | Sea breeze, marine dilution and a coastal grid cell in CAMS (land/sea mixing) give a level bias in F. | F level error ↑ within about 20 km of the coast. No association with the nugget [M] (ρ −0.07). | Natural Earth 10 m coastline (already local in the cartopy cache) or GSHHG full-resolution: distance from the UC population centroid; coastal = < 20 km. |
| G5 | **Climate band / Köppen** | Tropical convective rain and weak synoptic forcing make the field more local and less coherent. | Unshared fraction at 20–40 km: tropical **0.25**, deep-tropical 0.09, subtropical 0.11, temperate 0.12 [M] (`C_binned_band.csv`). The tropical value comes from 5 CPCB cities plus HK, TW, BR and MX, so it is **aliased with the network**. | Beck et al. Köppen–Geiger 1 km, 1991–2020 [mem; verify the version]. The project's own band by latitude. |
| G6 | **Latitude / continent** | Proxies for the emission mix and for CAMS skill (better data assimilation over Europe and East Asia). | F error is likely higher in the tropics and the Global South. Already a stratum. | UC centroid; ISO-3166 continent. |
| G7 | **Siting class of the input** | Traffic and industrial sites carry a persistent level offset and local day-to-day noise. | Huge: +0.83 raw / +0.40 calibrated log MSE for the highest-mean site [M]. | EEA station type (traffic / industrial / background) × area (urban / suburban / rural); AQS location setting + measurement scale + monitor objective; Japan 一般局 vs 自排局 (general vs roadside); Korea 도시대기 vs 도로변 (urban air vs roadside); Taiwan MOENV station type. CPCB, SINCA and Brazil carry no class, so use the OSM road proxy (major road ≤ 50 m / ≤ 100 m, from the Geofabrik extracts already local; `paper1_osm_local.py` features). |
| G8 | **Siting class of the truth** | Truth sites that over-sample traffic sites, or the dense core, define a "city" that differs from residential exposure (gotcha #99: monitor sites about 50 % denser than the UC). | Changes both MSEs. The direction depends on whether the input shares the class (R7). | As G7, plus GHS-POP Voronoi weights. |
| G9 | **Input–truth nearest-neighbour distance** | A closer truth means a smaller representativeness error. | +65 % calibrated MSE from 2–5 km to 20–40 km [M]. | Computed per draw. |
| G10 | **Input position relative to the population centroid** | The central site is on average nearest every truth site, and nearest the population. | −0.23 log MSE at k = 1 [M]; the effect fades by k = 5. | GHS-POP population-weighted centroid of the UC. |
| G11 | **Station density / configuration** | Clustered networks (20–24 % of sites have a neighbour < 2 km [M]) give redundant inputs; k counts stations, not information. | Clustered: the gain per added station falls. | NN-distance distribution; the effective number of independent sites n_eff = k / (1 + (k−1)ρ̄) of the inputs' local deviations. |
| G12 | **Neighbour city at distance d** | Synoptic coherence; see finding 5. | Unshared fraction 0.09 at 50–100 km, 0.28 at 200–400 km [M]. | The nearest reference site outside the UC and outside the network-under-test's own UC; distance d. |
| G13 | **Data quality masquerading as geography** | Defective sites look like a large nugget. | Cluster 124 (an IN city) has r = 0.08 between its own sites; clusters 23, 95, 171 have r_anom 0.37–0.42 [M]. | A pre-committed pairwise-coherence screen (§3, T5). |

The literature agrees in direction:
- US intra-urban daily PM2.5 correlations are mostly > 0.8, with level differences (coefficient of divergence, COD)
  larger than the timing differences (Pinto, Lefohn & Shadwick 2004, JAWMA; Wilson et al. 2005, Atmos. Environ.)
  [mem].
- In time-series epidemiology, spatial error from one monitor mainly attenuates estimates through the nugget and
  distance (Goldman et al. 2010/2012) [mem].
- Representativeness work (FAIRMODE; Kracht et al. 2017; Righini et al. 2014) defines the representative area of
  urban-background sites at the km² scale [mem].

**Regulatory frame**, used to fix the operator arm and the siting-class vocabulary:
- **US.** 40 CFR 58 Appendix D defines the spatial scales: micro < 100 m, middle 100–500 m, neighbourhood 0.5–4 km,
  urban 4–50 km. Table D-5 sets the minimum number of PM2.5 sites by MSA population and design value (≥ 85 % of the
  NAAQS raises the minimum) [snip; the counts are to be read from eCFR before quoting].
- **EU.** 2008/50/EC Annex III (and the recast (EU) 2024/2881) says urban-background points are representative of
  "several km²", and traffic points of ≥ 100 m of street [mem].
- **What this means for the study.** An operator's first site is a neighbourhood- or urban-scale background site. Our
  operator arm should copy that definition, not "the site nearest the centroid" of whatever class.

---

## 2. How each factor enters the design

### 2.1 Unit, city and truth: geometry rules (confirmatory, frozen)

**R-G1. City polygon.**
- Use **GHS-UCDB R2024A, fixed 2025 delineation**.
- **Change from "SMOD class 30, epoch 2020".** Epoch 2025 matches the 2023-07 → 2026-06 window. The UCDB also ships
  area, population and climate attributes, so the polygons are not hand-derived.
- Sites must lie **inside the polygon or within 2 km of its edge**. The buffer covers monitors on the urban fringe and
  geocoding error. Without a buffer, the clip removed about 15–20 % of sites in the old census (`city_unit.csv`,
  frac_in_uc median ≈ 0.8).
- Keep the diameter cap at **60 km**. Flag UCs with polycentricity ≥ 2 for the sensitivity analysis S-G2.

**R-G2. Truth fixed before inputs (nested design).** For each draw:
1. draw T (m_T = 3 primary; m_T = 5 for the k ≥ 5 subpanel);
2. pool P = {s ∉ T : d(s, T) > b};
3. order P by the scheme (random, operator, spread);
4. inputs for k = 1…k_max are prefixes of that ordering.

The truth composition is identical for every k within a draw. Within a draw, the day set is fixed as the days on which
all of T is present (or the population-weighted anomaly with ≥ m_T − 1 present; the panel/statistics expert decides).

**R-G3. Block.**
- b = **2 km** (primary), 5 km (sensitivity), with < 100 m merge and the 1 km duplicate guard as already settled.
- The input–truth NN distance is **logged per draw** and enters the meta-regression as a within-city covariate, which
  gives a dose–response check.
- Do not use 10 km: it halves the panel at k = 3 (22 → 5 cities post-rules at f50 [M]) and buys almost no protection
  (finding 4).

**R-G4. Draw count.** All of P in turn for k = 1 (≤ 21). For k ≥ 2 nested orderings, ≥ 50 random T × ordering draws.
θ_c(k) is the median over draws (gotcha #97). Report the spread across draws.

### 2.2 The k grid: what the data can support

| source | k = 1 | 2 | 3 | 5 | 8 | 12 |
|---|---|---|---|---|---|---|
| post-rules old census (357 sites; UC, QC, completeness) | 35 | 29 | 22 | 18 | 10 | 2 |
| pre-rules wide clusters (upper bound of the supply) | 67 | 65 | 63 | 61 | 59 | 40 |

Cities feasible in ≥ 50 % of draws, nested design, m_T = 3, b = 2 km [M].

- With m_T = 5: **23 / 19 / 17 / 10 / 2 / 2** post-rules.
- The global census (`census_feasibility.csv`, reference sites, D = 30 km, before the UC clip) gives 207 / 127 / 92 / 35
  cities with ≥ 6 / 8 / 10 / 15 sites.
- Post-rules attrition is about 75 % of sites. Most of it is the **all-days completeness rule** (n_qc → n_complete;
  e.g. Rio 24 → 0, Delhi 30 → 18), **not** the UC clip.

**Recommendation.**
- **Primary grid k ∈ {0, 1, 2, 3, 5}.**
- **k = 8: an exploratory "deep-network subpanel"** (cities with ≥ 13 eligible in-UC sites after merge; expect about
  15–30 after the downloads, dominated by JP, KR, EEA and AQS).
- **Drop k = 12.** Only 2 post-rules cities support it.
- Use per-site coverage rules (≥ 18 h per day, ≥ 50 % of window days) rather than all-days completeness. Otherwise the
  k ≥ 5 subpanel is mostly an artefact of which networks have the fewest outages.
- **Report the curve on a fixed panel:** the same cities at every k, so that cities entering and leaving with k cannot
  fake a slope. Show the unbalanced curve beside it as a secondary.

### 2.3 Siting draws (two primary schemes and one secondary)

| scheme | definition | status |
|---|---|---|
| **Random** | uniform order of P | primary (the average value of "a station at an existing site") |
| **Operator** | background class (G7) only, ordered by distance to the GHS-POP population-weighted centroid; where no class exists, the OSM proxy "no major road within 100 m" | **co-primary**: it is the policy quantity and differs by about −0.23 log MSE [M] |
| Spread | farthest-point from the operator site (equivalent to a k-means/space-filling design for small k) | secondary; measured ≈ random at k = 2–5 [M], so only a check |
| Worst-case class | traffic/industrial first | sensitivity, to bound the siting effect |

The **truth** should be restricted to background-class or population-oriented sites where metadata exist. That is the
registered sensitivity already settled. I would make it **primary for networks with class metadata** (EEA, AQS, JP,
KR, TW), because traffic truth sites shift both the level and the target's meaning.

### 2.4 Neighbour-city arm N(d) (exploratory, new)

- **Estimator:** the nearest reference station outside the UC, from a **different network-city**, at distance d, read
  directly on the day. A level-calibrated variant uses forward-in-time calibration only, as S1c.
- Report θ against d in bins (< 50, 50–100, 100–200, 200–400 km). This gives the curve its missing axis: "zero
  stations here, one station d km away".
- It does **not** enter k = 0 (F*), because F* must use no information from the city's network.
- It answers the user's "starting from zero" question better than CAMS alone, and the anomaly coherence above says it
  will be competitive at d ≤ 100 km.

### 2.5 Geography in the curve model

Write the city curve as θ_c(k) = α_c + β_c·g(k), with g(k) = log k for k ≥ 1 and a separate k = 0 → 1 step (the jump
from none to any).

- **Confirmatory.** H1–H3 as settled. Geography enters H3 only through the **network stratification** of the D/Cn draw
  (continent × climate band; add a coastal/inland balance check, not a stratum).
- **Exploratory moderators (D only; at most two carried to Cn as an H4 with Holm).**
  - The candidates are station-free covariates only, because a descriptor must exist for a city with no monitors
    (gotcha #73): log UC area, relief (G3), coastal (G4), tropical (G5) and polycentricity (G2).
  - Fit them on α_c (the first-station value) and on β_c (the slope).
  - Use a within/between (Mundlak) split: the network mean of each moderator plus the deviation within the network.
    Geography is aliased with network (country = network), so only the **within-network** slope (JP, KR, EEA, AQS,
    CPCB have size and relief contrasts) is interpretable as geography.
  - My prior ranking: **relief and coastal on α_c** (through F error); **UC area and tropical band on β_c** (through
    representativeness).
- **Mechanistic mediators (descriptive only, never predictors):** the city's unshared fraction γ/σ² at 10 km, n_eff,
  and the input–truth NN distance. They explain *why* a curve is shaped as it is. They need the city's own stations,
  so they cannot be used to predict a new city.
- **The block-kriging check.** For each D city, fit the anomaly variogram (nugget + exponential, L bounded ≤ 200 km)
  and compute the block-kriging variance of the UC population-weighted mean from k sites. Its log ratio across k is
  the **geometric expectation** of the station-only curve. Report observed against expected. A city far from it
  signals siting class or data quality, not geometry.

---

## 3. Threats and confounds, and how to block them

| # | Threat | Block |
|---|---|---|
| T1 | **The truth changes with k** (input-dependent block). | R-G2 nested design; a unit test asserting that T is identical across k within a draw. |
| T2 | **Noise in the truth flattens the curve** (finding 2). | m_T ≥ 5 for k ≥ 5; split-half noise-corrected curve as co-primary for shape; report the noise floor per city. |
| T3 | **Cities entering and leaving with k** fake a slope. | A balanced (fixed) panel for the curve; the unbalanced curve only as a secondary. |
| T4 | **Geography aliased with network** (CPCB = tropical = noisy). | Mundlak within/between; network as the unit; no causal language for the between-network slopes. |
| T5 | **Defective sites read as geography** (G13). | Frozen pre-screen, blind to F/S results: drop a site whose median daily-log correlation with the other sites of its UC is < 0.5 over the window (applied before any scoring and reported). Sensitivity at 0.3. |
| T6 | **Collocated or duplicate feeds** (20–24 % of sites have a neighbour < 2 km [M]). | The settled 100 m merge + 1 km duplicate guard + 2 km block. The NN-distance covariate catches residual leakage (dose–response). |
| T7 | **A UC polygon that merges two cities**, so the "centroid" lies between them. | Diameter cap 60 km; polycentricity flag; sensitivity S-G2 excluding polycentric UCs; the operator centroid taken as the **largest population peak** when polycentric. |
| T8 | **Monitors over-sample the dense core** (#99), so the population-weighted Voronoi truth is dominated by peripheral cells with one distant site. | 50 % weight cap (settled); also clip each Voronoi cell at 5 km from its site and renormalise; equal-weight truth as the settled sensitivity. |
| T9 | **Edge sites** (fringe monitors inside the 2 km buffer) used as the truth for a core input. | Report the input–truth distance; sensitivity "polygon interior only". |
| T10 | **Neighbour-city arm leaks the network** (same provider, shared calibration). | N(d) is exploratory and kept outside F*. Report same-network and different-network neighbours separately. |
| T11 | **The class metadata itself is unreliable** (EEA classes are self-declared; AQS scale codes are sparse). | The OSM road-proxy class computed for **all** sites; report agreement (κ) with the declared class where both exist. |
| T12 | **Planning analyses on D data shape the rules.** | This document is the only PM-data-informed geometry look. It used already-scored cities only. Freeze R-G1…R-G4 and the T5 screen before the new panel is built. |

---

## 4. Needs from the other experts, and disagreements

**Needs**
- **Panel/statistics:**
  - Adopt R-G2 (nested fixed truth) and the balanced-panel curve.
  - Decide the day-presence rule for T.
  - Implement split-half truth noise per city at the planned m_T.
  - Power for an H4 moderator with about 8 D networks: probably detectable only if the effect is ≥ 0.2 log units.
- **Data:**
  - Pull the station-class metadata with the night downloads (EEA station metadata CSV; AQS `sites` and `monitors`
    tables; soramame station list with the 一般局/自排局 flag; AirKorea station type; MOENV station type).
  - Attach the UCDB R2024A polygons and GHS-POP R2023A 100 m.
  - Report per-site coverage, so the completeness rule can be per-site.
- **Meteorology/climate:** whether relief and coastal effects act through F error (CAMS) and not through the station
  arm. If so, G3/G4 belong in the k = 0 model as well as in the moderator set.
- **Human activity:** a traffic-intensity proxy per site (the OSM road-class buffers already in `paper1_osm_local.py`)
  to define the operator background class where no class exists.

**Disagreements with the settled points**
1. **The truth definition ("≥ 2 km from the input station")** must be restated as "truth drawn first, inputs from the
   pool > 2 km from all truth", or every k > 1 result has a moving target.
2. **Uncorrected primary.** It is conservative for H1 at k = 1, but it biases the curve's shape. Make the
   noise-corrected curve co-primary for k > 1.
3. **The operator arm as a secondary.** It differs from random by −0.23 [−0.37, −0.13] log MSE at k = 1. It should be
   co-primary, or the headline is "the value of a randomly sited existing monitor", which no agency would build.
4. **"Siting is irrelevant / drop network design" (design review §F).**
   - True only for *spatial pattern* (spread vs random) beyond the first station.
   - False for the first station's position and class.
   - The paper should say this and not cite F.124 X5 for it.
5. **Use SMOD epoch 2025 / UCDB R2024A, not epoch 2020,** plus a 2 km edge buffer.
6. **Drop k = 12. Make k = 8 an exploratory subpanel.**

---

## Files (scratch, not in the repo)

- Script: `C:\Users\levi08\AppData\Local\Temp\claude\s\247379704668\scratchpad\p1v2_plan\geo_analysis.py`
- Outputs: `C:\Users\levi08\AppData\Local\Temp\claude\s\247379704668\scratchpad\p1v2_plan\geo_out\`

| output | contents |
|---|---|
| `A_spacing*.{csv,json}` | sites per city, NN and pair distances |
| `B_feasibility_{city,table}.csv` | k × block × m_T, nested and independent designs |
| `C_pairs.csv`, `C_binned_{all,band}.csv`, `C_fit_city.csv`, `C_assoc.json` | correlation–distance, variogram fits, covariate associations |
| `D_draws.csv`, `D_city_curves.csv`, `D_curve_summary.csv`, `D_scheme_vs_random.csv`, `D_truth_noise*.csv`, `D_nn_effect.csv` | station-only curve, siting schemes, truth noise |
| `F_city_pairs*.csv` | neighbour-city coherence |

**Caveats on these measurements:**
- UTC days.
- Old single-link clusters, with a 30 km medoid radius standing in for the UC.
- A centroid of sites standing in for the population centroid.
- Long-run mean standing in for siting class.
- One year per cluster.
- Equal-weight truth.

All six are to be redone on the frozen v2 panel in Discovery.
