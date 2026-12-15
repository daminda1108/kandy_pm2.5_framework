# Outside review of the whole programme, and alternative workflows (2026-12-15)

**How this was done.** An independent reviewer was asked for a hostile, code-level review. It ran without this
session's context and read the project documents, the V5/A1 code and the result files. Each new factual claim it made was then
re-computed here before being accepted; those marked ✔ below. The research question is kept intact throughout: an hourly
reconstruction of Kandy PM2.5 with honest uncertainty, and what measurements a city like Kandy should prioritise.

## 1. Verdict

**Publishable now:**
- the corrected station-count curve: one station read on the day −30 %, two −46 %, recalibration alone 11–15 %, no
  step at two;
- a Kandy case study whose *timing* is checked out of sample against one regulatory station;
- the negative results: spatial pattern unidentified; f a construction; the low-cost label distorts the season.

**Not publishable as claimed:**
- "beats CAMS" as evidence of skill;
- any statement that the Colombo correction transfers to Kandy;
- any 1 km or hotspot claim;
- any use of the 2027 prospective test inside a March 2027 paper.

## 2. Findings beyond the authors' audit

| # | finding | checked here | consequence | action |
|---|---|---|---|---|
| B1 | The scored product is an **Akurana emulator**. Every grid carries Akurana's sensor_id, lat, lon and elevation, and with two sensors these four features are aliases. Akurana is ~8 km north of the CEA site. | ✔ (code) | "V5 at CEA" tests one point against another, not the basin mean | Call the product a basin-representative series; drop lat/lon/elevation (aliases of sensor_id); state the point–area mismatch in each table |
| B2 | **The V5 label reads 1.40× CEA at Akurana** (268 shared days; old label 0.99×); Hantana 1.08× (old 0.56×). The Colombo fit has a 14 µg/m³ intercept. | ✔ 1.400 / 1.408 pre / 1.398 post | The label does not transfer in level; the large intercept compresses ratios, so part of V5's better seasonal swing may be compression, not humidity physics. C8 hides the level | Report label level vs CEA; fit the label with errors-in-variables and a constrained intercept; test transfer on other PurpleAir–reference pairs |
| B3 | **A zero-parameter blend** (geometric mean of normalised CAMS and GEOS-CF) takes ~40 % of V5's margin | ✔ V5 − blend −0.029 [−0.061, −0.002] all; −0.056 pre; **+0.019 [−0.005, +0.045] post** | "Beats CAMS" is a weak bar; after the restart V5 is no better than a trivial blend | The trivial blend is now a required baseline; add the sensorless cross-city estimate (D3) |
| B4 | RH clipped to the Colombo range; 47 % of Kandy night hours lie above it | ✔ (also found here) | Night over-read | Tested in V6 (§3) |
| B5 | **The CEA restart step appears in an independent sensor too.** Akurana/CEA is flat across the restart; CEA/CAMS, CEA/GEOS-CF and CEA/VanD all step up | ✔ old label 0.951 → 0.996, V5 label 1.408 → 1.398 (only 60 days before) | The step may be a real 2022–23 rise (economic-crisis year) or drift in the gridded products, not a CEA instrument change. A single 2019–23 level constant is then mis-specified | Akurana–CEA ratio series with intervals; examine the 2022 change explicitly; do not call CEA "unreliable" on this evidence |
| B6 | `lf_err` normalises by the window mean, so the restart step leaks into the "all" window; inter-annual level is never scored | ✔ (code) | Health framing depends on level, while the skill claims are scale-free | Level-free error within windows; level per year with intervals |
| B7 | Station-count frame needs ≥ 15 reference stations (86 dense, mostly temperate networks); the target is co-network stations (residual coherence 0.86); `raw{k}` falls back to the free estimate on missing days, so part of each extra station's gain is data completeness | ✔ (code) | "One station −30 %" is an upper bound for a lone low-cost sensor in a hill valley | Curve conditional on days when all k report; stratify by distance; low-cost degradation arm; state the estimand |
| B8 | Conformal k is fitted on two low-cost points and applied to another instrument at an unidentified level; the code could silently return k = 0.5 | ✔ guard added (`conformal_k` now asserts that 0.90 is reached) | Coverage at CEA depends on the assumed level | Report coverage vs the assumed level; shift-aware conformal |
| B9 | The 2027 registration cannot inform a March 2027 paper (CAMS lags 4–6 months); the expected tie has no margin; an OLS v1/v2 bridge shrinks variance | ✔ (design) | A tie would carry no information | Smallest effect of interest; non-inferiority; trivial-blend comparator; variance-preserving bridge; MAIAC availability check (MODIS near end of mission) |
| B10 | Forking paths continue: 3 windows × 4 sensitivities × 5 comparators, now plus A2 and V6; ρ, b_FECT and hyperparameters from earlier full-data work | ✔ | — | Name one primary; label everything else descriptive; refit ρ and b_FECT inside folds (D6) |
| B11 | The 1 km field and f add nothing measurable (uniform field ties at CEA) | already known | — | Move P, B and f to a conditional-scenario appendix; OSSE (D4) to say what would identify them |

**Minor issues** (all accepted):
- the daily mean uses all model hours but only valid CEA hours;
- hh:30 model stamps are floored onto hourly CEA stamps;
- one rule is needed for one-day months;
- the bootstrap keeps window means fixed;
- the climatology baseline is scored in-sample;
- S-d leaks;
- the NBRO decline is unexamined;
- check the separation of the Colombo pair;
- lead Paper 1's abstract with the clean curve;
- give the WHO multiple per end of the level bracket.

## 3. Nights (V6, spec `docs/spec_v6_nights_2026-12-15.md`, written before scoring)

**Diagnosis, without CEA:**
- The learner damps its own labels' daily cycle (night/midday out-of-fold: Akurana label 0.92 vs model 1.00).
- The linear label over-reads at high RH (Colombo: ×1.06 at RH 90–94, ×1.12 above 94).
- At Colombo every label form still reads nights 6–9 % high against the BAM. That part is not humidity; candidates are
  sensor heating or the BAM's own diurnal artefacts.

| arm | night/midday (CEA 0.77) | profile r | paired error vs V5 | gap smaller | skill kept (upper < +0.01) |
|---|---|---|---|---|---|
| V5 | 1.07 | 0.63 | — | — | — |
| **V6-H** hour calibration from labels, nested | **1.00** | **0.74** | −0.0003 [−0.0006, +0.0001] | yes | **yes** |
| V6-L κ-Köhler label (chosen on Colombo) | 0.98 | 0.75 | +0.007 [+0.001, +0.014] | yes | no |
| V6 both | 0.90 | 0.83 | +0.007 [+0.000, +0.013] | yes | no |

- **Reading.** The registered primary arm V6 fails the skill rule. **V6-H passes both rules.**
- **The κ-Köhler label** fixes the high-RH bias at Colombo but fits κ = 0.016. That is outside the physical 0.1–0.9
  range (as F.153 found), so the form is acting as a curve-fit rather than as hygroscopic physics.
- **What remains.** The rest of the gap (1.00 vs 0.77) matches the Kandy labels themselves against the city-centre
  station. It is most likely a real difference between sites and cannot be fitted without using CEA.
- **Decision for the author:** freeze V6-H instead of V5 for the prospective test (a post-hoc choice among declared arms;
  disclose it), or keep V5.

## 4. Alternative workflows (each keeps the question)

| # | workflow | why it is better | cost (one student, free data, Kaggle) | result that would change the conclusions | recommendation |
|---|---|---|---|---|---|
| D1 | **Hierarchical Bayesian measurement-error model.** Latent log PM(t); each instrument (CEA with a change-point, Akurana, Hantana, NBRO, KOALA, CAMS, GEOS-CF, VanD) has its own bias, scale, RH response and noise; Colombo gives the prior on the low-cost RH response | Estimates whether CEA or the air stepped (B5) instead of asserting it; the level becomes a posterior; label error propagates into intervals | 2–3 weeks, NumPyro on daily data, CPU | CEA noise larger than FECT's (the examiner was right), or the step sits in the latent series | **Adopt** as the paper's level analysis if time allows; it is the largest credibility gain |
| D2 | **State-space / Kalman fusion** of priors with same-day FECT and CEA; validate leave-one-instrument-out by time block | The cross-city result says same-day reading is what matters; the best estimate of Kandy's past should use it | ~1 week | Skill on CEA-missing days improves when FECT is fused on the day: Kandy's own "value of a daily-read sensor" | Second priority; it links the two halves of the paper |
| D3 | **Sensorless Kandy estimate** from the cross-city Bud0 learner (no Kandy labels), scored at CEA beside V5 and the blend | Directly answers "what were Kandy's two sensors worth?" | days; the pipeline exists | V5 ≈ sensorless: the training-only sensors bought nothing, which supports "read sensors daily" | **Do first** |
| D4 | **Observing-system simulation (OSSE):** synthetic Kandy fields over a range of f and contrast, sampled at candidate sites with low-cost noise, run through the pipeline | Turns "not identifiable" into a measured detection limit; gives the minimum network that would identify the pattern | ~2 weeks; Kaggle for ensembles | ≥ 5 well-placed sensors cannot recover P → retire the 1 km claim; 3 can → the campaign has a quantitative design | After submission (Paper 2 / campaign) |
| D5 | **Formal value-of-information analysis:** a decision loss (days above the national standard, error in the annual mean against WHO targets), expected loss reduction per stream and station, costed in rupees | Makes "measurement priorities" a ranked, costed recommendation | ~1 week after D1 | "Collocate with CEA for 30 days" beats "add a third sensor" | Short version in the paper if D1 is done |
| D6 | **Time-blocked nested CV for every tuned element** (hyperparameters, ρ, b_FECT, label, conformal k) | Removes the remaining leaks (B10) | hours on Kaggle CPU | The pre-restart margin shrinks to zero | Do before submission (Kaggle) |
| D7 | **Calibration-transfer experiment:** fit the RH correction on several tropical PurpleAir–reference pairs (OpenAQ), test leave-one-site-out | Addresses B2/B4 directly | ~1 week; data via the night window | Level transfer error > 20 %: the label can fix shape only, not level | Do; scope the OpenAQ pairs first |
| D8 | **Prospective field campaign:** 3–4 PurpleAirs collocated with CEA ≥ 30 days in humid months, then a floor-to-ridge transect plus one upwind site, analysis registered | The only route to identifying P and f; audits CEA | ~USD 1,000–1,500 plus duty | — | Design goes in the paper; execution with a chemistry collaborator |

## 5. Revised path to March 2027

**Claim:**
- Cross-city: a station's value lies in its same-day reading (corrected curve, with the B7 caveats).
- Kandy: timing tracks the regulatory station out of sample, at r ≈ 0.66 and within-month r ≈ 0.63. This is reported
  against **four** baselines whatever they show: the prior alone, linear MOS, the trivial blend, and the sensorless
  estimate (D3).
- The low-cost label distorts season and nights, and its correction does not transfer in level.
- The level is a bracket, and the 2022 step is unresolved between instrument and atmosphere.
- The map is not identifiable from existing data.
- A costed measurement priority.

**Do not claim:**
- "beats CAMS" as skill;
- a validated 1 km field;
- f as a measured share;
- exposure uplift;
- that the Colombo correction transfers;
- that CEA is reliable or unreliable without D1-type evidence;
- any result from the 2027 test.

**Order of work:**
1. D3 + blend baselines.
2. Label level and RH support.
3. Akurana–CEA ratio across the restart.
4. Coverage-conditioned station curve.
5. Revised registration (margin, blend comparator, bridge, MAIAC) lodged before 1 January.
6. D6 on Kaggle.
7. D1.
8. D7.
