# Kandy PM2.5 Research Guide — content organisation

Established 2026-10-26 after an audit of all 17 existing Parts (167 sections). This file is the
authority for what the guide contains, in what order, and in what state each Part is. Update it
whenever a Part is written, rewritten or moved.

## 1. Principles

1. **From the world to the method to the result.** Standard textbooks of environmental and
   atmospheric science teach the system before the instruments, the instruments before the
   statistics, and the statistics before the model built from them. The guide follows the same
   arc, so that no Part leans on an idea that has not yet been taught.
2. **Increasing complexity inside every block.** Conceptual frame → physical processes →
   chemical processes → particle processes; descriptive statistics → time → space → learning →
   uncertainty.
3. **One home per topic.** Each idea is taught once, in full, in the Part that owns it. Other
   Parts point to it in one line (consolidation map, §5).
4. **The project is the running example, never the scaffolding.** Each Part teaches the general
   subject from fundamentals, with full derivations, and then works it with Kandy's own numbers
   (claims register). Project findings are reported where the subject needs them.
5. **Every Part meets the same standard** (§4).

## 2. Structure: six blocks, twenty Parts

| # | Part | Block | Owns | Source file | State |
|---|---|---|---|---|---|
| 1 | The question and the data | A Foundations | the question, PM2.5 as a quantity, the records and their roles, time conventions, admissible inputs | `p01_question_data.tex` | **upgraded to standard** (2026-10-26) |
| 2 | Environmental systems science | A Foundations | stocks and flows, conservation, residence time, response to forcing, coupled boxes, feedbacks, scale separation | `p02_systems.tex` | **written to standard** |
| 3 | Geography and geospatial foundations | A Foundations | coordinates and projections, rasters and vectors, terrain metrics, the domain and grid, exposure geography | `p03_geography.tex` | **upgraded to standard** (2026-10-26) |
| 4 | The physical atmosphere | B Atmosphere | radiation and the surface energy balance, gas laws and hydrostatics, moisture and Clausius–Clapeyron, stability and inversions, forces and winds, the monsoons, the boundary layer, clouds and rain, Kandy's climate | `p04_atmosphere.tex` | **written to standard** (2026-10-26) |
| 5 | Transport and dispersion | B Atmosphere | advection and turbulent diffusion, the Gaussian plume, mixing and ventilation, valley and terrain flows, diagnostic wind models, trajectories | `p05_transport.tex` | **written to standard** (2026-10-26) |
| 6 | Atmospheric chemistry | B Atmosphere | units, kinetics, photolysis, NO–NO2–O3 and odd oxygen, OH, ozone regimes, sulphate/nitrate/ammonium, SOA, combustion tracers | `p06_chemistry.tex` | **written to standard** |
| 7 | Aerosol physics | B Atmosphere | size distributions and modes, mass/number/surface, hygroscopic growth (κ-Köhler), settling and deposition, wet removal, optics (Mie, extinction, AOD, mass extinction efficiency) | `p07_aerosols.tex` | **written to standard** (2026-10-26) |
| 8 | Measuring PM2.5 | C Observation | reference methods, optical sensors, calibration, QC, measurement error, representativeness, the Kandy instruments | `p08_measurement.tex` | **upgraded to standard** (2026-10-26) |
| 9 | Remote sensing and reanalysis | C Observation | radiative transfer basics, AOD retrieval, column to surface, reanalysis and data assimilation, trace gases, viewing geometry, Earth Engine | `p09_remote_sensing.tex` | **upgraded to standard** (2026-10-26) |
| 10 | Statistics for environmental records | D Learning from data | description, error metrics, correlation, regression, sampling distributions, bootstrap, pairing, tests and multiplicity, power, pre-specification | `p10_statistics.tex` | **upgraded to standard** (2026-10-26) |
| 11 | Time series | D Learning from data | climatologies and anomalies, decomposition, autocorrelation and effective sample size, AR models, spectra, trends, persistence and forecasting baselines | `p11_time_series.tex` | **written to standard** (2026-10-26) |
| 12 | Spatial statistics and geospatial modelling | D Learning from data | spatial autocorrelation, variograms, IDW/kriging/GWR, land-use regression, scoring maps, change of support | `p12_spatial.tex` | **upgraded to standard** (2026-10-26) |
| 13 | Machine learning | D Learning from data | supervised learning, trees, ensembles and boosting, quantile learning, the anchor, validation designs, leakage | `p13_machine_learning.tex` | **upgraded to standard** (2026-10-26) |
| 14 | Uncertainty | D Learning from data | interval types, pinball loss, coverage, conformal calibration, conditional coverage, interval scores | `p14_uncertainty.tex` | **upgraded to standard** (2026-10-26) |
| 15 | The model | E Model and evidence | the equation, anchor, background, pattern, extension years, rebuild chain and invariants | `p15_model.tex` | **upgraded to standard** (2026-10-26) |
| 16 | Validation design | E Model and evidence | levels of evidence, the station, the ten cities, the information ladder, protecting analyses | `p16_validation.tex` | **upgraded to standard** (2026-10-26) |
| 17 | Physics against the data | E Model and evidence | the seven ENS4222 tests at the CEA station and what each found | `p17_physics_tests.tex` | **reduced to the tests** (2026-10-26) |
| 18 | Data engineering and reproducibility | F Practice | the chain, schemas, claims register, figure currency, safe writes, tests, verifying artefacts | `p18_engineering.tex` | **upgraded to standard** (2026-10-26) |
| 19 | Health, standards and communication | F Practice | guidelines, AQI, exposure, burden, communicating uncertainty | `p19_health.tex` | **upgraded to standard** (2026-10-26) |
| 20 | Toolkit | F Practice | formula sheet, numbers to quote and not quote, where everything lives, glossary, viva bank, practice paper | `p20_toolkit.tex` | **updated** (2026-10-27): formula sheet by block, new glossary and viva items, blank page fixed |

Block order rationale: **A** gives the question, the frame (systems) and the place (geography)
— terrain is needed before the atmosphere that flows over it. **B** builds the atmosphere from
physics to chemistry to particles, each using the last: transport needs stability, chemistry needs
mixing and sunlight, aerosol physics needs the chemistry that makes the mass. **C** explains how
the particles are seen, from the ground first and from space second. **D** teaches the analysis
tools from the simplest (describing a sample) to the most composite (calibrated intervals around a
learned model). **E** assembles the model from all of the above and shows the evidence. **F** is
how the work is done, used and recalled.

## 3. Writing order

1. Part 4, The physical atmosphere (rewrite; user-requested physics with meteorology)
2. Part 5, Transport and dispersion (new)
3. Part 7, Aerosol physics (new)
4. Part 11, Time series (new)
5. Part 17 reduced to the tests; its theory sections removed after 4–7 own them
6. Revisions to standard, in book order: 1, 3, 8, 9, 10, 12, 13, 14, 15, 16, 18, 19
7. Part 20, Toolkit (formulas, numbers, glossary and viva bank regenerated from all Parts)

One Part at a time; each goes to the user for review before the next starts.

## 4. The standard every Part meets

- Opening paragraph (what the Part is for), then the **six-sentences** box.
- Sections in increasing complexity; **every result derived**, not quoted.
- **General theory first, then Kandy**: worked calculations use claims-register values, never typed numbers.
- **Figures**: data-drawn where the data exist, computed from verified physics where they do not,
  conceptual colour diagrams for mechanisms, and credited web images (Commons / NASA, licence in the
  caption and in `figures/web/credits.json`) where a real picture teaches more.
- Boxes with fixed meanings: worked (green), pitfall (red), viva (amber), aside (grey), key idea (teal).
- Every constant and literature value **verified against its source** and cited; anything
  unverifiable is stated as an assumption or removed.
- Ends with **Check yourself**; pre-standard Parts keep their practice problems and solutions.
- Layout: each section on a new page, no paragraph or box split across pages.

## 5. Consolidation map (one home per topic)

| Topic | Home | Currently also in | Action at the next rewrite |
|---|---|---|---|
| Units, ppb ↔ µg m⁻³ | 6 Chemistry | 1, 17 | 1 and 17 keep one line + pointer |
| Box budget, residence time | 2 Systems | 17 | 17 points to 2 |
| Lifetimes, two time scales | 2 Systems | 17 | 17 keeps only Test 7 |
| Primary / secondary, sources | 6 Chemistry | 17 | 17 keeps the Fréchet-bound pitfall only |
| Odd oxygen | 6 Chemistry | 17 | 17 keeps Test 3 only |
| Hygroscopic growth, κ | 7 Aerosols | 8, 17 | 8 keeps the sensor consequence; 17 keeps the test |
| Boundary layer, stability, inversions | 4 Atmosphere | 17 | 17 keeps Test 1 + experiment S |
| Valley winds, ventilation | 5 Transport | 4 (old), 17 | taught in 5; 4 introduces the forces only |
| Plume equation | 5 Transport | 17 | 17 points to 5 |
| Rain and wet removal | 7 Aerosols (removal); 4 (rain itself) | 17 | 17 keeps Test 4 |
| Spectrum, autocorrelation, AR(1) | 11 Time series | 2, 10 | 2 keeps the physical interpretation; 10 keeps sampling consequences |
| Change of support | 12 Spatial | 14 | 14 points to 12 |
| Standards and guidelines | 19 Health | 17 | 17 points to 19 |

## 6. Conventions

- File names `pNN_name.tex` follow the Part number; labels (`part:met`, `part:chem`, …) are
  stable and do not change when Parts move.
- Planned Parts appear in the build as a one-page outline (`\plannedpart`), so the PDF always shows
  the whole organisation.
- Figure scripts keep their historical names (`fig06_1`, `figsys1`, `figchm1`); captions carry the meaning.
