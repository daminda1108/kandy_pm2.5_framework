# Fact-check of every foundation, and a hostile review of every part (2026-12-15)

**How this was done.**
- The input was the inventory `docs/claims_inventory_2026-12-15.md`: about 60 assumptions, facts and claims, each with an ID.
- **Four web fact-checkers** worked from primary sources, one each on: Kandy and Sri Lanka facts, instruments, data
  products, and methods.
- **Four hostile reviewers** recomputed numbers with read-only scripts: a statistician, an atmospheric scientist, a
  Paper 1 referee, and an integrity and reproducibility auditor.
- Every load-bearing claim they made was **re-run here before acceptance** (§1). Claims marked "snippet" rest on
  abstracts or search excerpts only.

## 1. Claims re-verified here

| claim | re-run result | verdict |
|---|---|---|
| Paper 1: a station's own reading, used directly, reproduces most of the curve | median over 86 cities (one split): free-baseline error 0.94 of the city's daily spread. Using the k-station mean directly gives 22 / 44 / 63 / 65 % for k = 1/2/5/8, against the paper's 30 / 46 / 60 / 65. Days covered by one station 71 %; gain on covered days only 51 / 60 / 67 / 66 %. Correlation of station to held-out mean 0.94–0.96 | **confirmed** |
| About two thirds of V5's margin over CAMS is seasonal (between months) | all days: total −0.047 [−0.077, −0.017], within-month −0.016 [−0.031, −0.002]. Before the restart: −0.085 total, −0.025 within | **confirmed** |
| Within months, V5 never beats the zero-parameter blend | within-month V5 − blend: before the restart −0.012 [−0.028, +0.002]; after +0.006 [−0.008, +0.020]; all −0.007 [−0.018, +0.004] | **confirmed** |
| The Colombo "collocated" pair is ~3 km apart | OpenAQ 7802 and 8054 are the **same instrument**: hourly r 0.961, 89 % identical values, mean ratio 1.00. 7802 carries the PurpleAir's coordinates; 8054 is the US Embassy site, ~2.9 km west | **confirmed: the label was fitted on a non-collocated pair** |
| The background's seasonal cycle disagrees with the station's | B in Jun–Sep 3.7–4.4 vs Jan–Mar 10.7–14.0 (ratio 0.42); CEA 13.9 vs 16.9 (0.82). So E = CEA − B rises from 6.7 (DJF) to 9.6 (JJAS), with CO flat (640–704) | **confirmed** |
| The CEA night low is real, not an instrument artefact | night/midday: PM2.5 0.68, CO 0.60–0.67 in both data sets; CO is inert | **confirmed** |
| Barkjohn constants in the code are wrong | `calibrate_fect.py:107` and `v5_corrected_rebuild.py:72` use 0.0852 / 5.72; the paper gives 0.0862 / 5.75 | **confirmed** (F.147, still pending) |
| MODIS Terra has ended | NASA Earthdata: no new Terra observations from 1 Dec 2026; Aqua is drifting | **confirmed** |
| The V6-H freeze did not implement the spec | r1 normalised without the per-year rescale | **confirmed, fixed:** r2 frozen (sha `13557c2f…`), r1 superseded unused, DEVIATIONS D3 |
| The V5 manifest's dependency sha no longer matches | an assert was added after the freeze; outputs unchanged | **confirmed, recorded:** DEVIATIONS D2 |

## 2. Verdict on the foundations

### Kandy and Sri Lanka facts
| ID | verdict | correction |
|---|---|---|
| K1 | 98,828 confirmed; 389,000 commuters **mis-cited** | The 389,000 comes from a 2015 survey cited in World Bank 2019/2021 documents, not "World Bank 2020" |
| K3 "no burning season" | **contradicted** | Seneviratne 2017 calls open burning common, with biomass burning highest after the monsoon and in winter. A 2025 CEA-data abstract puts Kandy's peak in May–Nov (snippet). CEA itself peaks in **March** (25.2) with the highest fine fraction. Drop the claim; say "seasonal sources unresolved" |
| K4 ">50 % transboundary" | **not about Sri Lanka** | The World Bank figure is for Indo-Gangetic cities; no Sri Lankan share was found |
| **K5** | **partly wrong** | Traffic 7.6 % is confirmed. **14.1 % biomass appears to be a cited Jakarta figure** (Cohen 1997). Seneviratne concludes "re-suspended soil and anthropogenic", with **local biomass burning the major source**, so "regional-dominated" reverses the paper. Fix in thesis and papers |
| **K6** KOALA 24.5 | **derived, and conflicts with another paper** | 24.5 is our mean of monthly means, not a printed figure. Priyankara 2021 (same group, KOALA, 2019) reports **34.48**. Resolve with the authors; until then quote "≈ 24.5 (our mean of the published monthly values)" |
| K7 | partly | Nirmani 2025 never mentions a curfew; the curfew link is ours. Say so |
| K8 | partly | Station at Bogambara confirmed. **Instrument not documented in any public source**, and no published quality evaluation exists. A May 2019 press report says operation from June 2019, but our record starts 2019-01-03 |
| K9 | unverified | No peer-reviewed study of the 2022 crisis effect. AQLI says South Asia's 2022 declines excluded Sri Lanka |
| K10 | confirmed | 25 annual / 50 24-h (Gazette 1562/22) |
| K11 drainage traps the floor | **contradicted by the station** | Night O3 is not titrated and CO shows the same night low. Say "consistent with night-time flushing (hypothesis)" |
| **K12** | **wrong** | Not collocated (§1). The label pair is ~2.9 km apart |
| K13 | unverifiable externally | SRTM only |

### Instruments and calibration
| ID | verdict | correction |
|---|---|---|
| I1 | ~40 % over-read confirmed; **code constants wrong** | Use 0.0862 / 5.75 and the sensor's own RH |
| I2 κ 0.1–0.9 | partly | Measured κ for low-cost sensors is 0.10–0.33 (Delhi 0.16); 0.1–0.6 is fairer. **κ = 0.016 is a sensor-response parameter, not hygroscopicity**: drop "κ-Köhler", call it an empirical RH term |
| I3 transfer | level does **not** transfer (literature agrees; Dhaka: US corrections inadequate) | Report shape transfer only |
| I4 BAM | partly | Hourly BAM bias grows with RH (+37 % at 85–100 % RH, Taiwan, snippet). The label inherits the BAM's humid-hour bias |
| I5 night over-read "known" | **unverifiable as stated** | No published hour-split study; cite our Colombo hour-by-hour comparison as the evidence |
| I6 CEA instrument | unverified | Ask the CEA (analyser, inlet heater/dryer) |
| Intercept ~14 µg/m³ | **atypical** (published 2–7) | Partly explained by the 3 km separation and ERA5 RH replacing sensor RH; report the offset at typical RH |

### Data products
| ID | verdict | correction |
|---|---|---|
| D1 van Donkelaar | no South Asia bias statistics found; training-data use of Sri Lankan monitors unknown | Present the +23…+34 % as a single-site finding; check the WHO/OpenAQ station lists |
| D2 CAMS | partly | Largest reanalysis AOD bias of any region is over Asia; use as shape |
| D3 GEOS-CF | confirmed | v1 production ended around 1 Jan 2026, v2 from 2025-08-04; GMAO says not interchangeable. **v1 overestimates aerosol by 20–50 %** (Keller 2021) |
| **D4 MAIAC** | **confirmed and now urgent** | Terra ended 1 Dec 2026; Aqua ends ~autumn 2027. The 2027 test must declare a missing-MAIAC rule (it does) and check Aqua-only behaviour |
| D5 ERA5 RH/BLH | **assumption, not supported** | Analogue studies: RH 5–30 % high and BLH biased in mountains; our F.144 agrees |
| **D7 GHAP** | **not independent** | GHAP shares MAIAC, GEOS-CF, ERA5 and OpenAQ with our inputs. Every "GHAP corroborates" (U7, seasonal r 0.86–0.91, "two area products agree") becomes "agreement among products that share inputs" |
| D8 EDGAR | plausibly a lower bound | Waste and residential burning are under-represented; the 7× gap is partly the inventory's |
| D9 OpenAQ classes | partly | There is only an `isMonitor` flag; audit by hand |

### Methods
| ID | verdict | correction |
|---|---|---|
| M1 Lenschow | partly | Our B is modelled, not monitored. Urban-minus-rural increments **underestimate** the city share (JRC 2018). Call it "Lenschow-type"; never "city contribution" |
| M3 conformal | not supported across instruments | Cite weighted/adaptive conformal; the ×1.55 widening is an ad-hoc shift fix |
| M4/M6 | acceptable | Justify the 14-day buffer with the residual ACF. Use cluster-t or a wild bootstrap at ≤ 11 clusters (§3.2) |
| M5 metric | non-standard | Add MFB/MFE, NMB/NME and r beside it |
| M7 | the framing is novel, the phenomenon is not | Closest work: Berrocal fusion (monitors add most far from others), Bajgain 2026 (network-mean estimand), kriging-variance network design |
| M8 | novel in form, but circular as a mechanism test (§3.1) | — |
| M9 | consistent with the literature | "Information-limited" is defensible, not a discovery |
| M11 | confirmed | Apte 1.5×; Adikaram ~3× three-wheelers, 2× non-AC bus, 0.5× AC car ("3.4×" not confirmed) |
| M12 | correct | Label 75/50 as **24-h** IT-1/IT-2; the annual ITs are 35/25 |
| M15 GraPhy | overstated | At the lowest tested density **Gaussian processes** won, not IDW; Kandy's density is 3× below anything tested |

## 3. The problems that matter, ranked

### 3.1 Paper 1: the headline curve is mostly network representativeness plus coverage (severity 1)
- The same-day curve is close to what averaging k highly correlated stations must give (correlation 0.94). Once a
  station reports, the free baseline adds almost nothing.
- The concave shape is largely uptime: one station reports on 71 % of days.
- The baseline is weak: error 0.94 of the city's daily spread.
- The draft registration tests `day_k`, not the `raw_k` the abstract quotes. Its hypotheses H1, H2 and H4 cannot fail,
  and its mechanism test M1 is circular.
- The target is co-network stations, so the study measures network self-consistency, not accuracy.
- Possible duplicate stations in OpenAQ are not removed, and CNEMC cleaning on the full frame is unconfirmed.
- **What survives:**
  - free global estimates of city daily PM2.5 are weak;
  - same-day readings carry the information, as representativeness and coverage imply;
  - recalibration recovers 11–15 %;
  - the registered ordering was a construction artefact (a lesson about registration);
  - no band, siting or spatial effect is detectable.
- **Rebuild:** use the representativeness null as the reference curve; covered-day and coverage results separately;
  stronger free baselines (CAMS/GEOS-CF forecasts); results by network and instrument class; de-duplication; a
  registration of `raw_k` against the null, with hypotheses that can fail.

### 3.2 Kandy validation: the edge over free products is seasonal, and the night choice was made on CEA (severity 1)
- Two thirds of the margin over CAMS is between months. That is the part chosen after the audit had seen CEA monthly r.
- Within months, V5 ties the blend in every window.
- **V6-H:** its "skill kept" rule cannot fail. Deliberately wrong factors (the inverse, or random) also pass. So CEA's
  diurnal profile alone chose V6-H.
- V6-H nights stay 0.16–0.30 above CEA. Its profile is 0.96 like the low-cost label's own (biased) cycle.
- **The month-block percentile bootstrap is anti-conservative at 5–11 clusters.** With cluster-t, "V5 beats the
  blend overall" becomes a tie, and the out-of-time interval widens by ~50 %.
- The 83-day out-of-time test has a minimum detectable effect of 0.044 (power ≈ 0.24 against 0.015).
- The 0.02 non-inferiority margin was set from the observed difference. The prospective test as drafted is most likely
  **inconclusive**.
- **What survives:**
  - out of sample, the model tracks the regulatory station's day-to-day variation (within-month r ≈ 0.63);
  - it is slightly better than raw CAMS within months before the restart (−0.025 [−0.044, −0.006]);
  - it is indistinguishable from a zero-parameter blend on day-to-day error;
  - the morning-peak timing is right;
  - nights are too high, and the hourly interval under-covers (0.80 [0.78, 0.82]).

### 3.3 The label (severity 1)
- It was fitted on a pair ~3 km apart, with an atypical intercept and ERA5 RH in place of the sensor's own.
- It inherits the BAM's humid-hour bias, and its "κ" is not hygroscopic.
- Its level reads 1.40× CEA at Akurana.
- **Fix (alternative D7):** refit on genuinely collocated PurpleAir–BAM pairs. Dhammapala 2022 compared corrections at
  the same Colombo BAM, and Hossain 2024 has Dhaka wet and dry seasons. Use the sensor's own RH, errors-in-variables
  regression and a leave-one-site-out test.

### 3.4 Background and f (severity 2)
- B's seasonal cycle (JJAS/DJF 0.42) is incompatible with the station (0.82) and flat CO. The implied local increment
  is largest in the wettest, windiest season.
- f is set by the cap and T's daily minimum, so every change to the night shape moves it.
- Report f by season or drop it. Constrain B's seasonal amplitude with the CO-intercept series before quoting any share.

### 3.5 The 2022 restart: two readings, unresolved (severity 2)
- **Earlier review (F.178c):** Akurana/CEA is flat, so the step may be a real rise. Only 60 pre-restart days.
- **Physics review:**
  - NO2 ×1.5–2.1, O3 halves while Ox is conserved, the SO2 channel is dead in 2023;
  - daytime PM up, night PM down.
  - This is the signature of fresh NO near the inlet, i.e. a station change.
- **Do not argue either way in print.** Ask the CEA for the restart log, which the governance letter already asks for.

### 3.6 Public text and governance (severity 2)
- **Stale claims:** the release README and webapp still state retired held-out results (−1 % level, 87 % coverage,
  "validated: 10 cities", "about as well as reanalysis"). Neither carries a correction notice.
- **`CONTEXT.md`:** §2, the "Say" line, §4 and §8 still instruct quoting retired numbers.
- **Data:**
  - the webapp redistributes hourly FECT/PurpleAir values (licence unconfirmed);
  - the live job is built to publish CEA network values once a key is set;
  - CEA-derived products are public before the agreement.
- **Privacy:** a personal Gmail address sits in three public User-Agent strings.

## 4. What the programme can honestly claim now

1. **Kandy.** From two low-cost sensors and free global data, an hourly series whose **timing** is checked out of
   sample against the regulatory station (daily r 0.66, within-month 0.63, morning peak right). It is no better than a
   zero-parameter blend of free products on day-to-day error. Its level is a bracket, its nights are too high, and its
   map is not identifiable.
2. **Cross-city.** Free global estimates of a city's daily PM2.5 are weak. A station's value is its same-day reading,
   as network representativeness and uptime predict. Using stations only to recalibrate recovers little. A registered
   ordering can still be a construction artefact.
3. **Measured limits:**
   - level transfer of sensor corrections;
   - spatial identifiability;
   - background attribution;
   - conformal coverage across instruments.
4. **Measurement priorities that follow:** collocate low-cost sensors with the CEA station (and document its
   instrument); read any sensor daily into the estimate; add one upwind background site.

## 5. Actions, in order

| # | action | who | cost |
|---|---|---|---|
| 1 | Fix the public text: correction notices on release + webapp; rewrite CONTEXT §2/§8 to the errata values; remove the Gmail from User-Agents | model, push needs author's OK | hours |
| 2 | Pause the webapp live job's CEA publishing; confirm FECT/PurpleAir licence for `fect_*.json` | author decision | minutes |
| 3 | Correct the literature claims in thesis errata and paper drafts: K5 (Seneviratne), K3, K4, K1, K6 (24.5 vs 34.48), K12, D7 (GHAP), M1, M12, M15 | model drafts, author rewrites | a day |
| 4 | **Prospective registration redesign** before 1 Jan (see the decision below) | author decides, model drafts | a day |
| 5 | Paper 1: representativeness null, covered-day/coverage split, stronger baselines, de-duplication, by-network results; redesign the curve registration | model (Kaggle for reruns) | 1–2 weeks |
| 6 | Label refit on collocated pairs with sensor RH (D7) | model | ~1 week |
| 7 | Barkjohn constants 0.0862 / 5.75 at the next rebuild | model | minutes + rebuild |
| 8 | Ask the CEA: analyser and inlet, restart log, siting changes; ask the KOALA authors about 24.5 vs 34.48 | author sends | — |
| 9 | B and f: seasonal f, CO-constrained background amplitude | model | days |

**Decision for the author on the registration.**
- **(a) Keep V6-H.** Its confirmatory endpoints become the diurnal ones (night/midday, profile r). The registration
  states that the day-to-day primary cannot distinguish it from V5.
- **(b) Revert to V5.** V6-H becomes a declared exploratory arm.

Either way, the reviewers recommend:
- within-month error as the primary endpoint;
- cluster-t intervals;
- a relative margin argued from a decision quantity;
- a 12-month window (2027-01 → 2027-12) rather than 6, because six months is half a seasonal cycle.

Sources for the web-verified items are given in the reviewers' reports. Key ones:
- Seneviratne et al. 2017, AAQR 17:476
- Priyankara et al. 2021, IJERPH 18:9617
- Dhammapala et al. 2022, AAQR 22:210266
- Barkjohn et al. 2021, AMT 14:4617
- Crilley et al. 2020, AMT 13:1181
- Wei et al. 2023, Nat Commun 14:8349
- Keller et al. 2021, JAMES, doi 10.1029/2020MS002413
- Thunis et al. 2018, JRC106942
- NASA Earthdata Terra notice: https://earthdata.nasa.gov/data/alerts-outages/new-terra-observations-cease-december-1-2026
- GraPhy: arXiv 2506.06917
