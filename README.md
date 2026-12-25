# Kandy PM2.5 — Satellite-ML and Cross-City Spatial Estimation

Undergraduate thesis project — Daminda Alahakoon, Department of Environmental and Industrial Sciences, University of Peradeniya.

**Last updated: 2026-12-25** (corrections only; most of the text below dates from October 2026). Canonical state is [`CLAUDE.md`](CLAUDE.md); this README mirrors it. Build detail is in [`PROJECT_ARCHITECTURE.md`](PROJECT_ARCHITECTURE.md).

**Reproducing the thesis:** see [`THESIS_REPRODUCTION.md`](THESIS_REPRODUCTION.md) (environment, command sequence, data manifest) and [`VERIFICATION_thesis_a.md`](VERIFICATION_thesis_a.md) (every cited number, its source and whether it rests on public inputs). The version built for review is tag `thesis-a-2026-10-11-r16` (the PDF, the verification report and the reproduction guide come from the working tree that tag commits; the report's sha256 checksums tie them together; earlier rounds `thesis-a-2026-10-10` to `-r15`; changes made during writing are in [`CHANGELOG_thesis.md`](CHANGELOG_thesis.md)). The research that follows is set out in the thesis's future-work chapter and in [`kandy_pm25/docs/continuation_research_proposal_2026-10.md`](kandy_pm25/docs/continuation_research_proposal_2026-10.md). The reconstruction's spatial pattern is not validated at neighbourhood scale, its absolute level is a provisional correction anchored to one regulatory station, and its local fraction is a property of the decomposition, not a source apportionment.

> **Correction notice (2026-12-15).** A post-defence audit found that the CEA "held-out" days used below were also
> training days for one of the two low-cost sensors. The held-out figures quoted in this README for the delivered
> field are therefore not out-of-sample: within-month r 0.75, the level bias −1 %, night/midday 0.77 and coverage 87.1 %.
> A corrected anchor, fitted without any CEA data, scores daily r 0.66 and within-month r 0.63 against CEA
> (2019–2023). Scaled CAMS scores 0.52 and 0.53. The corrected anchor beats CAMS by level-free daily error over
> 2019–2023 and ties it after the station's 2022 restart. The station-count result "one station −42 %" counted three
> stations; one station alone gives −30 % and two give −46 %. Details:
> [`kandy_pm25/docs/root_cause_and_v5_results_2026-12-15.md`](kandy_pm25/docs/root_cause_and_v5_results_2026-12-15.md).
> **Later the same day (F.176–F.179):** after the restart, and within months in every period, the corrected anchor is
> no better than a zero-parameter CAMS × GEOS-CF blend. Its Colombo label reads 1.40× CEA in level; the Colombo
> sensor–BAM pair it was fitted on is ~3 km apart, not collocated. The station-count curve is largely what network
> representativeness and station uptime imply. GHAP shares inputs with this model, so it is not independent
> corroboration. Review: [`kandy_pm25/docs/fact_check_and_hostile_review_2026-12-15.md`](kandy_pm25/docs/fact_check_and_hostile_review_2026-12-15.md).
> The rest of this README predates the audit: numbers below for the level (−1 %, 13.6–16.8), coverage (87.1 %), the
> ten-city scorecard as validation, f = 0.505 and GHAP corroboration are superseded by the notice above.

> **Second correction (2026-12-25).** An audit of the whole project, including the early deep learning work, found that:
> - **The PINN transfer result was not a validation.** The R² of 0.932 (Medellín) was scored on the training stations. The
>   R² of 0.765 (Chiang Mai) was scored on 3 stations whose daily mean was in the training loss. Both were the best of 49
>   evaluations. The earlier statement that the result was positive is withdrawn.
> - **The Stage B neural process did worse than a plain average of the stations it was given.** Correlation was 0.55 against
>   0.85 over ten cities. Its Kandy maps were also computed with placeholder values passed in as if they were observations.
> - **The corrected Kandy anchor was reproduced with separate code** (daily r 0.66, within-month 0.63). It beats a free blend
>   of CAMS and GEOS-CF before mid-2021 and does not after October 2022. On days when the Akurana low-cost sensor works,
>   reading it directly agrees better with the station (r 0.84) than any model tested.
> - **The value of one station depends on the reference.** The 30 % gain above is relative to an estimate built from free data.
>   Against the previous day's network mean it is about 10 % [4, 14] over 67 cities.
>
> The information-budget study described below is being redesigned with new data and a new question; treat its results as a
> record of the first version. Evidence: ledger entries F.189–F.193 in
> [`F_epistemic_ledger.md`](kandy_pm25/docs/model_reference/F_epistemic_ledger.md).

---

## Overview

Kandy, Sri Lanka has one regulatory PM2.5 monitor (the Central Environmental Authority's city-centre station, whose record is served on its public AirShare platform) and two low-cost sensors. This repository develops a framework for spatiotemporally resolved PM2.5 estimation over Kandy at the intrinsic resolution of the available driving data — 1 km, hourly — with a nominal 90 % interval that is **not** calibrated (it under-covers: about 72 % at the Kandy sensors, 0.70 across the ladder's cities).

Stage A produces a temporal anchor for Kandy from satellite reanalysis and machine learning, calibrated against the only published Kandy in-situ campaign (Senarathna et al. 2024). The **deployable spatial product** is a physically-structured *additive background-plus-increment decomposition* that places the Stage A temporal anchor into a 1 km hourly field using a satellite level surface and terrain confinement (a WindNinja dispersion step was removed on 2026-10-11 because it lowered agreement with held-out stations), separating a regional and transboundary background from the locally-generated, locally-actionable increment. An earlier exploratory route — a Convolutional Neural Process trained zero-shot across three source cities (Stage B) — is retained as the cross-city experiment that motivated the decomposition.

The **local fraction `f`** is the local increment's share of the modelled total under the decomposition. It is set by a non-negativity constraint rather than a literature prior: because local sources emit continuously, a background at or above the hourly total is treated as an over-estimated background, and each day's background is capped just below that day's minimum total. It is defined as f = 1 − mean(B)/mean(T) per year, averaged over 2019–2023. Under the baseline specification this gives **`f = 0.505`**; it ranges **0.447–0.518** across the choices of day boundary and daily-floor statistic and reaches **0.565** with a 48-hour background window (2026-10-12: it was 0.479 before the daily cycle was refitted to the CEA station, because lower nights lower the capped background). **Measured at the CEA Kandy station** by two routes specified before scoring, an urban-increment lower bound gives 0.36 and a combustion-tracer estimate, with biases in both directions and not an upper bound, gives 0.53 (0.505 on the station's held-out record alone); the model's 0.53 at that cell is consistent with the tracer estimate (ledger F.134, F.137). These describe the decomposition's sensitivity to its specification; they are **not** a confidence interval and **not** a source apportionment, and `f` is not the share of PM2.5 emitted inside Kandy. The earlier source-apportionment prior of ~0.25 is retired. The field is *T-locked*, so the level, exposure and health burden are arithmetically unchanged by `f`; what changes is the attribution.

**Level (2026-10-11).** Against the regulatory station (858 days, 2019–2023) the field follows the day-to-day sequence (daily r 0.60, 0.72 within the month), but its satellite-derived level read about **24 % high**, while the corrected low-cost sensor agreed with the station. The level is therefore re-anchored to the station with one factor (0.80) fitted on 2019 to mid-2021; on held-out 2022–2023 days the bias is −1 % (an 11-month check). Basin annual means are 13.6–16.8 µg/m³. **Daily cycle and interval (2026-10-12, F.137):** the field's nights were too high (night/midday 1.17 against the station's 0.69), inherited from the low-cost sensors' record; the hour-of-day shape was refitted to the station on the same 2019 to mid-2021 hours, adopted under a rule fixed before scoring, and on held-out hours the night/midday ratio is now 0.77. The 2024–2026 extension still reads 40 % low against the station. **Against simpler estimates (2026-10-20, F.139):** on the 250 held-out days the field tracks the station about as well as CAMS reanalysis scaled to the same calibration window (daily r 0.54 against 0.57) and better within the month (0.75 against 0.53), but by squared daily error it beats neither scaled CAMS nor the station's own calendar-month climatology, because it keeps the full day-to-day amplitude while they are damped. No day-to-day skill beyond the season is claimed at Kandy.

What the framework does *not* do, in its current form: it does not replace physical monitoring; it does not provide point-level accuracy at sub-1 km; and it does not chemically apportion sources. Outputs are hourly PM2.5 fields on a 1 km grid — the independent information is basin-scale, and the pattern within the domain is an assumed prior — with a nominal (under-covering) interval and a population-weighted exposure layer — no attributable-burden estimate is made — plus a separately-labelled forecast tier shipped as a **demonstration**. Strict spatial validation requires field deployment at Kandy. ⚠ A 47-city test (2026-08) has since **measured** the ceiling on within-city spatial skill at rank correlation ≈ 0.2–0.28, unmoved by a full land-use-regression predictor set including road density — and found that a local station network does **not** predict its own held-out stations. Fine-scale spatial structure is therefore reported as imposed physics with a measured skill ceiling, not as a validated product.

## Research result: what an air-quality observation is worth to a city without monitors

The repository holds two connected pieces of work. The first, whose question and design are
being revised for **Paper 1** (see the second correction above), is a registered measurement of how much each kind of information improves
a daily estimate of a city's PM2.5. The second is the Kandy production model described further below, which is
the application that motivated it.

**Design.** Each city's estimate starts from free global data only (reanalysis weather, a map of the city's
surface and satellite aerosol), built by boosted trees with the city left out. Observations are then added one
"rung" at a time under a declared, code-checked information budget: the first two local stations, stations
three to six, and a background series from the remaining stations. Held-out stations, never used by any rung,
score every rung. Every comparison is paired within city, averaged over 21 random station splits and 5 learner
seeds, and summarised with a two-level cluster bootstrap over cities. The estimator was developed on 47
discovery cities, frozen by hash, and tested **once** on 76 fresh cities registered on the Open Science
Framework before their data were retrieved (72 scored).

**Confirmed result** (OSF [`ueyfr`](https://osf.io/ueyfr/); median, two-level cluster 95 % interval):

| Registered endpoint | Result | Verdict |
|---|---|---|
| H1 first two local stations, used to recalibrate the free estimate (% reduction in daily RMSE) | **+8.5** [3.1, 25.1] | supported |
| H2 stations three to six | **+0.22** [0.12, 0.50] | supported (inside the registered ±1 bound) |
| H3 background series, read on the day | **+41.1** [26.8, 62.8] | supported |
| H4 background minus first two, ordinary days | **+24.6** [4.1, 47.8] | ordering found, **as constructed** (see below) |
| H5 the same on WHO-guideline exceedance days | **+59.3** [33.9, 67.7] | supported |
| M1 dependence on latitude | +0.53 [−1.79, +1.49] per degree | undetectable (few dense tropical networks) |

**Robustness, each registered and scored once.** The verdicts held under a richer sensorless baseline adding
chemical-transport PM2.5, fires, NO₂, rainfall and terrain (OSF [`b379r`](https://osf.io/b379r/); the bottom rung
improved 13 %); under three other learners, including TabPFN and a 14-day recurrent network, none of which beat
gradient boosting (OSF [`jea58`](https://osf.io/jea58/)); and with each city's full station network rather than
12 stations (OSF [`mhgna`](https://osf.io/mhgna/); background minus first two +32.0 [11.6, 50.5]).

**What the ordering means — a post-hoc correction (2026-10-06).** An external-style review of the code found that
the registered rungs use their stations differently: the local stations only recalibrate the free estimate, while
the background is read on the day being predicted. Re-scored with every stream used the same way
(`kandy_pm25/scripts/ladder_v2_review.py`, reproducing the registered results to 3e-14), two stations read on the
day cut daily error by about **58 %** whichever stations they are, and background minus first two is **−0.22
[−0.60, +0.04]** (100 cities). On full networks a background summarising about ten stations adds a further 2.5 points [1.1, 3.7]: a small
effect of how many stations are read, not of which kind. The registered verdicts stand as registered, but the
ordering is a property of how the rungs were built: what a monitor-less city gains is the daily reading, not a particular kind of station.

**Within-city maps.** A separate registered spatial learning curve (OSF [`rqn4y`](https://osf.io/rqn4y/) and
amendments; extended on full station records as OSF [`fu59b`](https://osf.io/fu59b/)) asks how well a city can
rank its own neighbourhoods as stations are added. On full records (23 cities in 9 countries, including Bangkok)
the registered rule counted 15 cities where interpolation overtakes a free built-up land-cover layer; a post-hoc
re-analysis finds the between-city differences mostly within sampling noise, with **3 of 23** crossing after a Holm
correction. At three to eight stations neither interpolation nor a free surface (built-up land cover, or the GHAP
satellite PM2.5 product) ranks neighbourhoods usefully (rank correlation about 0.1); siting by design gains nothing;
tropical cities cannot be distinguished from temperate ones (−0.22 [−0.45, +0.02] on the z scale). No public
covariate, learned pattern or foundation-model embedding beat a single built-up covariate by more than its test
could detect.

**Discipline.** Every test above was registered before its data were scored, its code frozen by hash, and run
behind a gate that had to reproduce the previous registered result exactly. Across the project's register, 105
registered predictions have been scored: 66 held and 23 were refuted, and the refutations are reported. Two
striking exploratory results did not survive split-averaging and pairing, and one registered ordering did not
survive a like-for-like comparison; both are reported as findings in their own right. Records: `kandy_pm25/docs/*_results_2026-*.md`; registrations `kandy_pm25/docs/prereg_*.md`;
evidence ledger `kandy_pm25/docs/model_reference/F_epistemic_ledger.md` (F.117–F.124; the review and its log: `kandy_pm25/docs/review_remediation_plan_2026-10-06.md`).

---

## Pipeline

```
   Satellite reanalysis + ML        Van Donkelaar 1 km        ERA5 winds / BLH, SRTM
   (GEOS-CF, CAMS, ERA5, MAIAC)      annual PM2.5 surface      terrain, OSM road network
              │                             │                          │
              v                             v                          v
   ┌──────────────────────┐     ┌──────────────────────┐   ┌───────────────────────────┐
   │ Stage A anchor  T(t) │     │ B(t)  regional /     │   │ P_local(x,y,t)  unit-mean │
   │ lag-free GBM +       │     │ transboundary        │   │ S_emit · M  (unit mean    │
   │ conformal UQ +       │     │ background (rural    │   │ per hour; dispersion step │
   │ diurnal sharpening   │     │ floor × seasonal)    │   │ removed 2026-10-11)       │
   └──────────┬───────────┘     └──────────┬───────────┘   └─────────────┬─────────────┘
              └─────────────────┬──────────┴─────────────────────────────┘
                                v
              ┌──────────────────────────────────────────────────────┐
              │  Additive decomposition  (PRODUCTION spatial product) │
              │  PM = B + max(T−B,0)·P + min(T−B,0) + ε(t)(P−1)       │
              │  → Kandy 1 km hourly PM2.5 field + nominal 90% PI     │
              │    →  population-weighted exposure (no burden estimate)│
              └──────────────────────────────────────────────────────┘

   Exploratory predecessor (Stage B): a cross-city ConvCNP residual learner trained on
   N = 3 source cities and applied zero-shot at Kandy. It scored below the mean of its
   own input stations; retained as the experiment that motivated the decomposition.
```

Native resolution is 1 km hourly. The 0.25° driving reanalyses (GEOS-CF, ERA5) have no spatial structure below ~25 km; resolving below 1 km from these inputs is unsupported. The level is anchored to the per-year Van Donkelaar **area** mean (β ≡ 1); the KOALA 24.5 µg/m³ figure is a 2019 valley-floor / populated-core point, not the basin-area mean, and no longer scales the level.

---

## Methodological Evolution

The current architecture is the result of several explicit pivots, each driven by a measured failure of the prior approach. They are summarised here so the design choices are legible; the full record lives in `docs/REDESIGN_2026-05-08.md`, `docs/AUDIT_2026-05-08.md`, and the session log at `memory/SESLOG.md`.

| Date | Pivot | Reason |
|---|---|---|
| 2026-03 | QSS spatial PINN → **TD-PDE temporal PINN** | QSS lost spatial ordering of stations under physics pressure (λ_pde ≥ 0.38 collapsed the field). TD-PDE with the v7 curriculum (pure-data Phase 1 → ramped λ_pde to 0.15 max) recovered ordering on the training stations. The TD-PDE result was later moved to a supporting experiment, since spatial PINN work was cut entirely and the temporal anchor was solved more reliably by gradient-boosted trees. |
| 2026-05-04 | SharedTerrainAnsatz → **ConvCNP residual learner** for spatial | Two of the six Whiteman-ansatz parameters hit their bounds across the source-city set (earlier versions of this file said all six); the rigid functional form could not represent valley physics in different regimes. ConvCNP residual learning was adopted; the ansatz failure is retained as a documented diagnostic. |
| 2026-05-17 | CAMS as label → **CAMS as feature** (Stage A v2 reframe) | v1 used KOALA both to calibrate CAMS labels (×0.598) and to validate the result (r = 0.515) — circular by construction. v2 promotes FECT-calibrated PurpleAir to labels and demotes CAMS / GEOS-CF to features; daily LOMO R² moved from 0.631 to 0.689. |
| 2026-05-20 | Daily v2 → **hourly v3** | Hourly residual target with per-sensor offsets enables diurnal-cycle reproduction (against Senarathna 2024, r = +0.865). After a 39-feature Tier-1 rebuild failed to lift pooled R² above 0.581, the R² ≥ 0.60 target was closed as an honest near-miss; sensor expansion was identified as the binding constraint, not architecture. |
| 2026-05 | N = 5 → **N = 3** source cities + **PVAF v1** | Bogotá and Mexico City were dropped from Stage B cross-validation as different atmospheric regimes (Mexico City GEOS-CF over-predicts by a factor of ~4.6). PVAF v1 was launched to select additional highland-valley analogues by physics-similarity scoring before Kandy production maps are regenerated. |
| 2026-05-22 | Gaussian NLL → **Student-t(df = 5) + split-conformal** for UQ | ConvCNP v13 satisfied point-skill targets but Gaussian likelihood let σ collapse (cov90 fell to 0.54–0.73). v14 switched to Student-t for robust point estimation; per-(city × hour-of-day) Mondrian conformal calibration restored cov90 ∈ [0.85, 0.95] across all source cities without retraining. |
| 2026-05–06 | ConvCNP zero-shot map → **additive decomposition production model** | The N = 3 zero-shot spatial map was spatially over-smoothed (only Kathmandu is a true highland-valley analogue), and a Sim2Real fine-tune on the two FECT sensors memorised sensor coordinates rather than basin physics. The deployable spatial product was rebuilt as a physically-structured additive decomposition (Van Donkelaar-anchored emission pattern + congestion-weighted traffic source + terrain confinement + WindNinja diagnostic winds); the ConvCNP work is retained as the exploratory predecessor. A check in December 2026 showed that it had also scored below the plain mean of its input stations. |
| 2026-08 | Single-city model → **cross-city value-of-information ladder** | Kandy has no monitor, so the useful question became how much each observation is worth to a city without one. A declared information budget, checked in code in both directions, replaced ad hoc feature sets after an under-used bottom rung was found to inflate every gain above it. |
| 2026-09 | One split → **split-averaged ladder (v2)** | Results from one random station split and one learner seed proved to be single draws: a headline tropical effect excluded zero in 3 of 20 splits. Every effect is now averaged over 21 splits × 5 seeds before inference. |
| 2026-09–10 | Discovery → **registered confirmation and robustness tests** | The frozen estimator was tested once on 76 fresh cities, then under a richer baseline, other learners and full station networks, each registered before scoring (OSF ueyfr, b379r, jea58, mhgna). |

---

## Stage A — Satellite-ML Temporal Anchor

Two parallel tracks are maintained: a daily anchor (v1) and an hourly RECAP residual learner (v3). The daily track stays in the repository as a 22-year chronology for Kandy; the hourly track is the operational temporal product.

**v1 — daily, 2003–2025 (8,279 days, 44 features).**

| Metric | Value |
|---|---|
| Held-out LOMO R² | 0.631 |
| RMSE | 4.82 µg/m³ |
| 90 % PI coverage | 89.4 % |
| KOALA 2019 monthly r | 0.515 (n = 12) |
| KOALA 2019 bias | +0.09 µg/m³ |

Bias correction is a flat annual scalar ×0.5984 = 24.5225 / 40.98 (KOALA annual / CAMS 2019 raw). Monthly correction was tested and rejected (R² dropped to 0.507–0.519); MERRA-2 blending was tested and rejected (r(CAMS, MERRA-2) = 0.177 over Kandy).

Top SHAP drivers: wind_speed (3.594), pm25_prev_month_mean (0.809), rwp (0.641), vvc (0.577), aod_blh_ratio (0.555).

**v3 — hourly residual target (`pm25 − c_prior_anchored`), 2018–2026 (19,686 sensor-hours, 33–39 features).**

| Metric | v3.0 (33 feat) | v3-extended (39 feat) |
|---|---|---|
| Pooled hourly LOMO RMSE | 7.76 µg/m³ | 7.78 µg/m³ |
| Pooled hourly LOMO R² | 0.583 | 0.581 |
| 90 % PI coverage | 0.865 | 0.867 |
| 90 % PI width | 22.3 µg/m³ | — |
| CRPS | 2.9 | — |

⚠ **These are the lagged nowcaster's scores, not the deployed anchor's (corrected 2026-10-07).** The v3.0 blend uses
observed PM2.5 from earlier hours as features. The deployed temporal anchor `T(t)` is the **lag-free** model, which must
predict hours with no sensor; its own pooled hourly leave-one-month-out skill is **R² 0.33, RMSE 9.87 µg/m³, 90 %
coverage 0.72 before conformal correction**. Simple lag-1 persistence reaches R² 0.76 on the same sensor-hours, so the lagged
blend's 0.58 says little. Most of `T(t)`'s skill is seasonal and daily (daily r 0.69, monthly r 0.89).

The **deployed** anchor is the lag-free LightGBM quantile model (q05/q50/q95) with a Mondrian split-conformal adjustment on its leave-one-month-out residuals (cells: calendar month × hour band). The lagged LightGBM + CatBoost + XGBoost blend with CV+ Mondrian calibration is a retired nowcaster, kept for the record. Per-sensor offsets `b_FECT` (Akurana −9.105, Hantana −13.749 µg/m³) anchor the residual target to zero mean by construction.

Against Senarathna 2024 diurnal pattern: r = +0.865 (morning peak 07 LT match, evening peak 18–19 LT with 1 h drift). Embassy Colombo out-of-domain coverage (2019–2025): cov90 = 0.861, RMSE = 9.51, R² = 0.452 — point skill degrades out-of-domain but the predictive interval transfers honestly.

For the production decomposition the Stage A anchor is regenerated as a **lag-free** gradient-boosted series (LightGBM-only) on exogenous drivers, re-anchored per year to the bias-corrected Van Donkelaar level and amplitude-sharpened to the observed FECT diurnal and seasonal swing. Lag-free is used because 2024 FECT coverage is too sparse for reliable autoregression.

---

## Production Spatial Model — Additive Background + Increment Decomposition

The deployable Kandy spatial product. It replaces the held ConvCNP zero-shot map and is the model carried into the supervisor-facing reporting. The concentration at position $(x,y)$ and hour $t$ is written as a regional background plus a locally shaped increment (Lenschow apportionment):

```
PM(x, y, t) = B(t) + [ T(t) − B(t) ] · P_local(x, y, t)
```

- **B(t)** — regional and transboundary background, horizontally uniform per hour. Built as a rural Van Donkelaar floor (10th percentile of a ±0.45° box) scaled by the GEOS-CF daily seasonal shape; **daily resolution, diurnally flat** — a known limitation, see below. It is levelled by a local fraction `f` set per year in the range 0.20–0.28, originally bracketed [15 %, < 50 %] from source-apportionment literature (World Bank 2022; Seneviratne 2017) and **not** satellite-tuned. That prior is now superseded as an estimate — see [Local/regional partition](#localregional-partition--a-constraint-dependent-bound-f--051).
- **T(t)** — the Stage A v3 lag-free temporal anchor, conformal-wrapped and amplitude-sharpened (above): the seasonal swing to the FECT sensors, the hour-of-day shape to the CEA regulatory station (2019 to mid-2021).
- **P_local** — unit-mean local pattern: the normalised product of the Van Donkelaar satellite surface and boundary-layer-scaled terrain confinement $M = 1 + \kappa\,w(\mathrm{BLH})\,c(x,y)$, the construction scored in the ten analogue cities. Because $P_	ext{local}$ has unit basin mean, the basin-average concentration is preserved at $T(t)$ (to within 0.6 %) and only the spatial *arrangement* of the local increment is structured. A transport overlay $A_	ext{transport}$ (a road-traffic emission surface dispersed on **WindNinja** winds) was part of the delivered pattern until 2026-10-11; it lowered rank agreement with held-out stations in ten cities and was removed (`build_additive_field_v2.PATTERN`). ⚠ The public webapp still serves the earlier, dispersed field.

**Level anchor (area-not-floor).** The basin level is set directly to the per-year Van Donkelaar area mean ($\beta \equiv 1$); KOALA 24.5 µg/m³ is a 2019 valley-**floor / populated-core** point, not the basin-area mean, and is no longer used to scale the level. Two independent satellite area products agree below it (VanD ≈ 19.7, GHAP ≈ 17.0 for 2019), and the confinement field reproduces KOALA at the NIFS pixel unforced.

**Results (2019–2023).** Basin annual mean 13.6–16.8 µg/m³ after re-anchoring to the CEA station (per year 15.8 / 15.2 / 13.6 / 14.9 / 16.8; satellite level alone gave 19.7 / 19.0 / 17.0 / 18.7 / 20.9; 2021 COVID/fuel-crisis low). Seasonal MAM > DJF > SON ≈ JJA (monsoon washout); diurnal bimodal with morning and evening peaks either side of a midday dip, the deep night the daily minimum as at the CEA station, to whose 2019 to mid-2021 hourly cycle the shape is fitted. Against Senarathna 2019 (KOALA, NIFS; a consistency anchor, not a validation): diurnal r = 0.82, both rush peaks at 07 and 18 LT, March maximum; monthly r = 0.52 [−0.01, 0.87], because the field falls faster than KOALA after April and its monsoon trough is deeper (re-checked on the delivered field 2026-10-26, ledger F.150). Every cell and hour carries a nominal 90 % prediction interval, widened ×1.55 against the CEA station (below); it contains 87 % of the station's held-out hours and 89 % of the FECT sensors' hours, but rests on one station and omits several uncertainty sources, so it is indicative, not calibrated.

**Independent corroboration (not validation).** GHAP (Wei et al., 1 km, methodologically distinct from Van Donkelaar): seasonal r = +0.909; basin level within ≈ 6 %; fine-spatial r = +0.13 (both products smooth at that scale); inter-annual ≈ 0 (trend low-confidence). TROPOMI NO₂ corroborates emission placement (core > edge). The model reproduces high-concentration episodes on dates of documented haze (Nov 2019, Dec 2022); their regional origin is inferred by the model, not independently established.

**Exposure and health.** A dynamic population-weighted exposure (home, work and commuting time) is computed on the delivered field. Weighting by where people live and work raises it only about 2 % above the area mean; the ~6 % sometimes quoted includes an assumed commuting (in-vehicle) enhancement of 1.5 whose cited source reports in-vehicle/roadway ratios of 0–1, so the uplift is stated as **about 2–6 %, depending on that assumption** (ledger F.148). Because the spatial pattern itself is a prior, exposure contrasts are assumed-pattern quantities. No attributable-mortality estimate is reported: the response function needs age-specific (25+) mortality not yet obtained, the concentration level is unresolved, and the uncertainty cannot yet be propagated. An earlier figure was withdrawn. All four exposure tiers sit *below* the 2019 KOALA point (24.5 µg/m³), which is a valley-floor measurement, not an area mean.

**Known limitations.** The fine-scale spatial *magnitude* of the core enhancement is imposed from physics and not independently measured — no public monitoring network anywhere samples the valley-floor-to-ridge gradient (a several-hundred-valley screen confirmed floor-clustering is universal), and **five independent tests** now establish that it cannot be learned from public covariates either (learned-pattern null; dynamic-transport null; two emission-proxy nulls; and an AlphaEarth Earth-representation-embedding null replicated in three valleys). The ceiling is information-limited, not model-limited. The confinement strength $\kappa$, the local fraction, the traffic emission scaling, and the transport amplitude are literature priors, not Kandy-calibrated. These are exactly the quantities that elevation-spanning local ground data would resolve. A controlled experiment (2026-10-20, F.142) varied $\kappa$ from zero to three times its prior: no metric at the CEA station moved, while the map's night contrast ranged from 1.05 to 1.25, so the map's contrast is a property of the prior.

**Interval coverage.** As first delivered, the 90 % interval contained only **68.7 % of the CEA station's held-out hours (2021-07 → 2023), with misses on both sides** and a median offset of +0.8 µg/m³: too narrow, not off-centre (the one-sided miss seen at the two FECT sensors, which calibrated the anchor, belongs to those sensors). Two corrections were fitted on the station's 2019 to mid-2021 hours and checked on the later ones under rules fixed before scoring (`kandy_pm25/docs/diurnal_and_interval_widening_spec_2026-10-12.md`): the daily cycle refitted to the station (held-out coverage 71.4 %), then the spread of T's quantiles widened **×1.55** before assembly. Held-out coverage is now **87.1 %** (4.5 % below, 8.4 % above; 95 % of daily means), at the cost of a wider band (mean width 26 → 39 µg/m³). It is sized for a point like the station and is conservative for a 1 km cell mean. Split by pollution level and season (F.140), it is near nominal on ordinary hours but contains only 77 % of hours above 35 µg/m³ (every miss above it) and 71 % in the south-west monsoon. The earlier standing prediction that any point measurement would read the model ~40 % high is withdrawn. Scripts `kandy_cea_interval_check.py`, `kandy_interval_widen_fit.py`, `kandy_diurnal_cea_scenario.py`.

**Field tiers.** Three variants exist and are not interchangeable. `additive_v2` is the **locked** tier the paper and the multi-city scorecard are scored on (2019–2023). `additive_v3` adds a bounded, mean-zero *pattern floor* on ventilated hours — without it the increment split renders well-mixed hours perfectly flat, which held-out Medellín stations show the real atmosphere never is; it is T-lock-exact by construction, leaves structured hours byte-identical, and is what the web application serves. A separate **driver-anchored extension tier** covers 2024–2026, where the satellite level anchor no longer reaches, and is labelled as such everywhere it appears.

Code: `kandy_pm25/src/stage1_satml/decomp/` (build + figure suite) and `src/stage1_satml/models/predict_T_anchor_v3.py`. Canonical figure suite: `decomp/paper_figures.py` (F1–F13). Plans: `docs/additive_background_increment_plan_2026-06-04.md`, `docs/kandy_production_plan_2026-05-29.md`.

---

## Local/regional partition — a constraint-dependent bound, f ≈ 0.51

The split between the regional background `B(t)` and the local increment is set by the non-negativity constraint described in the Overview: **f = 0.505** at baseline, 0.447–0.518 across cap specifications and 0.565 with a 48-hour window (0.479 before the daily cycle was refitted to the CEA station, 2026-10-12), and 0.540 if the training record used an hourly rather than constant humidity correction — a controlled rebuild the CEA station disfavours (paired daily error worse, interval excluding zero; F.143), so the constant correction is kept. It is a property of the decomposition, not a measurement of locally emitted mass. The record below is how the earlier literature prior was found wanting.

**The shipped prior is refuted.** Five independent lines converge well above it:

| Line | Estimate of `f` | Independent of the model? |
|---|---|---|
| Hierarchical Bayesian pooling over 4 cities, Kandy held out | **0.392** [0.258, 0.525] | fitted on other cities only |
| Coherence floor (a within-day-flat `B` cannot exceed the day's minimum total) | **≥ 0.410** | uses the shipped anchor alone |
| NBRO island-network background instrument | **0.446** | yes — external measurement |
| Holiday natural experiments (Sunday / Poya / fixed holidays) | 0.24 – 0.52 | yes — external event structure |
| Source-apportionment literature bracket | [0.15, 0.50] | yes |
| **Shipped value** | **0.244** | — |

The hierarchical fit also recovers a **multiplicative attenuation `ρ = 0.426 ± 0.066`** in the project's own simulation-based inference: that inference systematically recovers only ~43 % of the true fraction, which explains why it read low at every locally-dominated city.

**Why the shipped value was not simply raised.** An independent background, pointwise coherence, `f` inside the literature bracket, and the observed wet/dry seasonal ratio are **four constraints on three degrees of freedom**. Five separate background reconstructions were built and gated; each satisfies three constraints and breaks the fourth, and which one breaks depends only on which was left unconstrained. The best candidate reached `f = 0.438` — matching the external instrument — and improved coherence from 28.5 % to 7.4 %, but drove the seasonal ratio to 0.349 against an observed 0.53, so it was rejected on the same gate that rejected the earlier attempts.

**What ships instead.** No model quantity was changed. Hours where the split cannot be made coherently now say *"Local contribution not resolvable this hour"* with the reason, rather than printing a spurious 0 % local share. The binding gap is specific and cheap to close: **1.8 % of hours put the total below the measured regional floor**, and that floor is an island-wide percentile pooling coastal stations while Kandy is inland and elevated. One in-basin or upwind monitor determines which side is wrong and collapses the over-determination. This is a measurement, not a reformulation.

---

## Transfer validation — the multi-city scorecard

Kandy has no held-out network, so the model is evaluated where analogous cities *do* have one: the production pipeline is run end-to-end at each city under **the same two-sensor information budget Kandy has**, and scored against that city's withheld monitors. This is the "borrowed ground truth" design.

**Panel: N = 10 cities, 5 countries, 2 continents** (Xichang, Chiang Mai, Bazhong, Chandigarh, Kathmandu, Baoji, Tai'an, Yichang, Medellín, Bogotá).

| Axis | Result | Gate tally |
|---|---|---|
| Seasonal correlation | 0.97 – 1.00 | 10/10 met |
| Diurnal correlation | 0.60 – 0.97 | 8/10 met |
| Level bias | −4 % to +30 % | 8/10 met |
| Fine within-city spatial rank | ρ 0.07 – 0.78 | **4 of 9 estimable** met |

The honest reading: **temporal structure and level transfer robustly across regimes; fine within-city spatial rank does not.** The spatial gate's failure pattern is itself the evidence for the information ceiling. Two results are worth stating because they were predicted wrongly beforehand — Medellín and Bogotá, the two cities where relief is weakest or absent, rank *highest* on fine spatial skill, which locates the spatial signal in the **emission surface rather than in terrain relief**. Chandigarh's spatial rank is **not estimable** (fewer than four co-located held-out stations) and is reported as such, never as a measured null.

---

## Deliverables

| Artefact | Status |
|---|---|
| **Kandy PM2.5 Explorer** — public web application, client-side field reconstruction | live, 2019–2026 + demonstration forecast tier |
| **Medellín showcase app** — the same engine where a city *does* have ground truth | live, 2018–2024 |
| **Paper 1** — the information-budget study (`papers/paper1_information_budget/`) | being redesigned (version 2, December 2026); the first version's draft and figures are kept as a record |
| **Preprint** (`kandy_pm25/docs/reports/preprint_kandy.pdf`) | 30 pp Kandy model preprint (2026-06/07); its value-of-information claims are superseded by Paper 1 |
| **Standalone model release** — `daminda1108/kandy_pm25_model`, MIT | v1.0.0 |
| **Technical reference** — 20-part model reference + epistemic ledger | current |

The forecast tier is labelled a **demonstration** in the interface and in every string: it is driven by an archived forecast-driver backtest at Medellín showing a skill improvement of **+0.120** over 24-hour persistence on a clean temporal split. An earlier figure of +0.223 was inflated by training-window leakage and must not be quoted.

---

## Stage B — Cross-City Spatial Residual Learner

**Superseded as the production spatial map by the additive decomposition above; retained as the exploratory cross-city experiment that motivated it.**

> **Correction (2026-12-25).** The scores in this section were compared only with the reanalysis prior. In the test, 30 % of the
> held-out city's stations were given to the network as same-hour input. The plain mean of those same stations does better:
>
> | | v14, 3 cities | v15, 10 cities |
> |---|---|---|
> | r, network | 0.599 | 0.554 |
> | r, mean of its input stations | **0.824** | **0.846** |
> | RMSE (µg/m³), network | 17.2 | 23.9 |
> | RMSE (µg/m³), mean of its input stations | **10.8** | **15.1** |
>
> Within an hour, its correlation between stations was below 0.1, so it had almost no spatial skill. This is a negative result
> (ledger F.189).

Spatial estimation of `pm25 − c_prior_scaled` (additive residual against a GEOS-CF reanalysis prior, anchored per city). Framed as exploratory cross-city transfer; the spatial product inherits structure from priors and from cross-city training as much as from the source-city data themselves.

**Reanalysis prior (preprocessing step inside Stage B).** GEOS-CF PM25_RH35_GCC at 0.25° hourly is scaled per city by `c_prior_scaled = c_prior × city_ratio`, where `city_ratio = mean(pm25) / mean(c_prior)` is computed on per-row station–timestamp overlap. The Kandy ratio is 0.536 (= 24.5 / 45.7, KOALA / GEE GEOS-CF mean). This corrects the well-documented GEOS-CF over-prediction in tropical Asia and prevents prior-inflation in the residual.

**Source cities (N = 3, locked).** Medellín (11 stations, lowland control), Chiang Mai (8, tropical analogue), Kathmandu (45, dense valley). Bogotá and Mexico City were dropped as different atmospheric regimes. *(Historical: the roster was intended to expand via PVAF. That expansion happened, but into the **decomposition** transfer panel described above, not into ConvCNP training — the ConvCNP line was retired before the expanded source set could be used.)*

**Architecture.** deepsensor 0.4.2 ConvNP. UNet (32, 64, 128), 625,989 parameters. Student-t(df = 5) likelihood for robust point estimation; cosine LR 5 × 10⁻⁵ → 1 × 10⁻⁶, gradient clip 1.0. Inputs: station context (lat, lon, pm25) with per-station BLH, c_prior, diurnal and DOY harmonics; gridded auxiliaries c_prior, ERA5(-Land) BLH / u10 / v10 / T2m / dewpoint / precip, SRTM DEM, delta_z, OSM road density, VIIRS NTL.

**Per-city scaling factors** (locked in `kandy_pm25/config.py`, row-mean ratios):

| City | Station mean (µg/m³) | GEOS-CF mean (µg/m³) | Ratio |
|---|---|---|---|
| Medellín | 21.7 | 26.5 | 0.807 |
| Chiang Mai | 12.2 | 23.0 | 0.593 |
| Kathmandu | 61.2 | 77.4 | 0.560 |
| Kandy | 24.5 (KOALA) | 45.7 | 0.536 |

**Cascade history** (canonical: `docs/kaggle_kernel_log.md`). Each version adds a clean ablation.

| Version | Change | Mel r | ChiMai r | KTM r | Mean r | KTM bias (µg/m³) | cov90 |
|---|---|---|---|---|---|---|---|
| v11 | row-mean ratio fix | 0.170 | 0.682 | 0.427 | 0.426 | +11.59 | KTM 0.870 |
| v12 | + OSM road density | 0.174 | 0.698 | 0.456 | 0.443 | +9.09 | KTM 0.857 |
| v13 | + VIIRS NTL + wider terrain raster | 0.280 | 0.820 | 0.590 | 0.563 | +6.48 | collapsed 0.54–0.73 |
| v14 | Student-t(df = 5) likelihood | 0.321 | 0.795 | 0.682 | 0.599 | +0.14 | uncalibrated 0.51–0.75 |
| v14 + conformal | per-(city × hour-of-day) Mondrian conformal | — | — | — | — | — | 0.895–0.930 |

UQ pipeline (locked): Student-t(df = 5) NLL during training for a robust median, plus split-conformal scaling at inference for calibrated 90 % intervals (Vovk 2005; Romano et al. 2019). KTM analogue scale factor q̂ = 3.13 (scalar) or q̂ ∈ [2.13, 3.54] (per hour-of-day).

**Kandy zero-shot inference (retired).** The inference script filled the PM2.5 residual with zeros at every grid cell and passed that table to the network as observations. The maps were therefore conditioned on invented data, and the table below is kept only as a record (ledger F.190). 2.25 M predictions on a 1 km × hourly grid for 2024 using checkpoint `convcnp_v13_holdout_medellin_seed3.pt` with conformal scale q̂ = 3.13 (KTM highland-valley analogue).

| Anchor | Value | Reference | Result |
|---|---|---|---|
| Annual mean | 22.1 µg/m³ | KOALA 24.5 ± 5 µg/m³ | within envelope |
| Seasonal contrast | DJF 27.7 / MAM 26.3 / JJA 11.5 / SON 23.0 | Senarathna 2024 + monsoon scavenging | qualitative match |
| Diurnal shape | nocturnal plateau ~37; sharp 06 → 10 LT collapse; midday trough 12–15 LT ~7; evening 17–23 LT rebuild | Senarathna 2024 | shape match; morning peak phase off by ~4 h |

Three known limitations are explicitly disclosed: the morning-peak phase error (model 03 LT vs Senarathna 07 LT, attributable to absence of Sri Lankan emission-timing data in training); a negative-value tail (−12 µg/m³ at the extreme, clipped at zero for plotting); and an N = 3 source set with only Kathmandu as a true highland-valley analogue. The Kandy spatial product was held as preliminary for these reasons and is now retired.

A Sim2Real fine-tune on the two available FECT sensors (Akurana, Hantana) was attempted and produced a negative result: r → 0.9999 at the exact sensor pixels but city-wide annual mean inflated to 37 µg/m³ via wild extrapolation. The model memorised the exact sensor coordinates as identity keys rather than basin physics. This is retained as a documented ablation supporting the case for ≥ 5 spatially diverse sensors.

Anchors are framed as **structural-consistency checks pending field validation**, not as validation in the strict sense. KOALA, Senarathna, and MAIAC each play dual roles as upstream calibration anchors and downstream consistency checks; the framework cannot validate against an anchor it was calibrated to.

---

## Supporting Experiments

These workstreams are documented in the repository because they were carried out, produced artifacts, and informed the current design. None of them feeds the current Stage A or Stage B deployment pipeline; they are retained for transparency.

### Cross-continental PINN transfer experiment (Medellín → Chiang Mai)

A time-dependent advection–diffusion PINN (FourierPINNV3, 76,261 parameters) was pre-trained on Medellín and validated on Chiang Mai, to test whether a physics-informed network with the right curriculum could transfer cross-continent. **It did not show that (corrected 2026-12-25, ledger F.191).** The reported scores, R² = 0.932 at Medellín and 0.765 at Chiang Mai, are not a validation. The 11 Medellín stations and dates are the ones used in training. Chiang Mai is scored on 3 stations whose daily mean was part of the training loss. R² is computed on long-term station means, so it rests on 11 and 3 points. Both values are the best of 49 evaluations, and training ended at 0.22 and 0.49. The curriculum used is a three-phase schedule (pure-data Phase 1 → λ_pde ramp → λ_pde = 0.15 steady); λ_pde > 0.15 collapses spatial ordering.

No conclusion about transfer to an unmonitored city follows from this experiment. Spatial PINN work over Kandy was cut after the rigid Whiteman-ansatz identifiability failure (see next experiment), so this checkpoint is not used as a feeder for Stage B. Code: `kandy_pm25/src/stage2_transfer/`. Canonical checkpoints: `results/models/stage2_medellin_pinn/td_pinn_v1/checkpoints/epoch_01400.pt`, `results/models/stage2_chiangmai_pinn/td_pinn_v1/checkpoints/epoch_02200.pt`.

### SharedTerrainAnsatz identifiability diagnostic

A six-parameter rigid Whiteman terrain ansatz (`H_trap`, `α_v`, `w_stab`, `w_wind`, …) was fit jointly across Medellín, Chiang Mai, and Kathmandu. Two of the six parameters, the trapping depth and the valley-shape exponent, were driven onto their bounds; LOOCV held-out skill on the held-out city collapsed to noise. The failure mode is identifiability: the ansatz functional form cannot simultaneously represent valley physics in regimes as different as Medellín (lowland), Chiang Mai (broad valley), and Kathmandu (dense bowl). This motivated the move to a data-driven ConvCNP residual learner for Stage B. Code: `kandy_pm25/src/stage3_pinn/models/shared_terrain_ansatz.py`.

### PVAF v1 — Physics-based Valley Analogue Finder

A supporting tool, not a deployed stage. PVAF scores candidate cities against Kandy across four feature families (terrain, climate, emissions, monitoring coverage) to select highland-valley analogues. Tier-1 sanity on the N = 4 set ranks Chiang Mai > Kathmandu > Medellín, matching the v14 LOOCV transfer-r rank order (Spearman ρ = 1.0). Its lasting role is as the city-similarity component that seeded the decomposition transfer panel; a v2 rescoring added pollution magnitude and seasonal pattern as first-class axes after v1's magnitude-blindness selected industrial basins 3–4× dirtier than Kandy. Code: `kandy_pm25/src/pvaf/`. Plan: `docs/pvaf_v1_plan.md`. Pre-registration: `osf.io/ykdb9` (locked 2026-05-23).

---

## Repository Structure

```
ProjectCD/
├── README.md                    This file — public overview
├── PROJECT_ARCHITECTURE.md      How the model is built (maths, module map, flow, tests)
├── CLAUDE.md                    Active session instructions (single source of truth for current state)
├── PROJECT.md                   Stage results, data inventory, epistemic status
├── memory/SESLOG.md             Session log (history of decisions and runs)
├── docs/
│   ├── AUDIT_2026-05-08.md      Hostile peer-review audit and fix log
│   ├── REDESIGN_2026-05-08.md   From-scratch redesign
│   ├── kaggle_kernel_log.md     Kaggle kernel run history
│   ├── osf_prereg_*.md          Pre-registrations and amendments
│   ├── pvaf_v1_plan.md          PVAF v1 plan and methodology
│   └── archive/                 Superseded plans and reports (banner-marked)
├── kandy_pm25/docs/             Registrations (prereg_*.md), results records, model reference + ledger, preprint
├── papers/paper1_information_budget/  Paper 1: reference draft, supplement, figure builder, bibliography
├── #writing/                    Thesis sources and build (chapters, figure and table generators)
├── kandy_webapp/                Kandy PM2.5 Explorer (separate public repo)
├── medellin_webapp/             Medellín showcase app (separate public repo)
├── kandy_pm25_release/          Standalone model release (separate public repo, MIT)
├── kandy_pm25/
│   ├── config.py                All paths, constants, city ratios — single source of truth
│   ├── requirements.txt
│   └── src/
│       ├── stage1_satml/        Stage A satellite-ML + production decomposition
│       │   ├── decomp/          Additive decomposition: build_*, paper_figures.py (F1–F13),
│       │   │                    health_burden.py, exposure_weighting.py, terrain_transport.py
│       │   ├── features/        vandonkelaar.py (level anchor), dataset builders
│       │   └── models/          predict_T_anchor_v3.py (T(t)); XGBoost / LGBM / CatBoost
│       ├── stage2_transfer/     Cross-continental PINN experiment (supporting)
│       ├── stage3_pinn/
│       │   ├── data/            CityConfig + multi-city loader
│       │   ├── models/
│       │   │   ├── fourier_pinn_v3.py        FourierPINNV3 used by supporting PINN experiment
│       │   │   ├── shared_terrain_ansatz.py  Identifiability diagnostic (supporting)
│       │   │   ├── convcnp_terrain.py        Stage B ConvCNP residual learner
│       │   │   └── _archive/                 Pre-pivot v1/v2 PINN models, do not import
│       │   ├── physics/         pde_residual_v3.py + source_kernel.py (PINN experiment)
│       │   └── training/        train.py (PINN experiment); train_convcnp.py (Stage B)
│       └── pvaf/                PVAF v1 analogue finder (supporting tool)
└── scripts/                     Standalone data-acquisition and validation scripts
    (the ladder, robustness and spatial-curve code is in kandy_pm25/scripts/: ladder_v2*.py,
     spatial_curve_*.py, openaq_archive.py, freeze_manifest.py, osf_lodge.py)
```

The narrative stages (A, B) and the directory workstream numbers (`stage1_satml/`, `stage2_transfer/`, `stage3_pinn/`) are distinct namespaces. Stage A code lives under `src/stage1_satml/`; Stage B code lives under `src/stage3_pinn/` (which also houses the supporting cross-continental PINN code that was historically called "stage 3" before the spatial PINN line was retired). Directory names are preserved to avoid breaking imports, Kaggle kernel paths, and the configuration constants.

---

## Setup

```bash
cd kandy_pm25
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Linux / macOS
pip install -r requirements.txt

# Authenticate APIs (one-time)
cdsapi-config                   # ERA5 and CAMS via Copernicus ADS
earthengine authenticate        # Google Earth Engine
```

See `kandy_pm25/SETUP_GUIDE.md` for detailed setup, including Kaggle access-token configuration for kernel pushes.

---

## Key Commands

```bash
# All commands run from kandy_pm25/

# --- Stage A ---

# Build merged daily dataset
python src/stage1_satml/features/build_dataset.py

# Train v1 XGBoost + quantile models
python src/stage1_satml/models/train_xgboost.py --no-shap

# Build v3 hourly residual dataset
python src/stage1_satml/features/build_dataset_v3_hourly.py

# Train v3 base learners and blend
python src/stage1_satml/models/train_lgbm_v3.py
python src/stage1_satml/models/train_catboost_v3.py
python src/stage1_satml/models/train_xgb_v3.py
python src/stage1_satml/models/blend_v3.py
python src/stage1_satml/models/conformal_v3.py

# --- Stage B ---

# ConvCNP cross-city LOOCV (Kaggle, T4 x2 GPU)
PYTHONUTF8=1 PYTHONIOENCODING=utf-8 .venv/Scripts/kaggle.exe \
    kernels push -p data/processed/stage2/kaggle_kernel_convcnp_v14/

# --- Supporting cross-continental PINN experiment ---

PYTHONUTF8=1 PYTHONIOENCODING=utf-8 .venv/Scripts/kaggle.exe \
    kernels push -p data/processed/stage2/kaggle_kernel_kandy_td_pinn_v7/
```

---

## Data Sources

| Dataset | Resolution | Period | Role |
|---|---|---|---|
| CAMS EAC4 reanalysis | 0.75° / daily | 2003–2025 | Stage A v1 training labels (KOALA-corrected) |
| GEOS-CF PM25_RH35_GCC | 0.25° / hourly | 2018–2026 | Decomposition background seasonal shape; Stage A driver; Stage B per-city scaled prior |
| ERA5 single-level | 0.25° / hourly | 2001–2026 | Wind, BLH, T2m, precipitation |
| ERA5-Land | 0.1° / hourly | 2001–2026 | High-resolution wind, T2m, dewpoint |
| ERA5 pressure levels | 0.25° / hourly | 2018–2025 | T925 (subsidence inversion proxy) |
| MODIS MAIAC AOD (MCD19A2) | 1 km / daily | 2001–2025 | Stage A feature; Stage B consistency anchor |
| TROPOMI NO₂ / CO | ~7 km / daily | 2018–2026 | Stage A features; NO₂ emission-placement cross-check |
| VIIRS Nighttime Lights | 500 m / monthly | 2018–2023 | Emission pattern; population-weighted exposure; Stage B feature |
| MERRA-2 aerosol | 0.625° / hourly | 2001–2026 | Diagnostic only — rejected as label |
| Van Donkelaar V6.GL02.04 | 1 km / annual | 1998–2023 | **Production level anchor (area mean) + S_emit emission pattern** |
| GHAP / GlobalHighPM2.5 (Wei et al.) | 1 km / monthly | 2017–2022 | Independent corroboration (seasonal r = 0.91); not a model input |
| SRTM 30 m DEM | 30 m static | — | Terrain confinement; WindNinja diagnostic winds |
| OpenStreetMap road network | Vector | 2025 | Congestion-weighted traffic emission source; Stage B road density |
| WorldPop population | ~100 m | 2020 | Population-weighted exposure |
| KOALA Kandy (Senarathna et al. 2024) | Annual + 12 monthly + diurnal | 2019 | 2019 floor/core consistency anchor; diurnal/monthly reference |
| FECT PurpleAir Kandy (Akurana + Hantana) | Point / hourly | 2018–2026 | Stage A v3 labels (per-sensor calibrated) |
| US Embassy Colombo (AirNow) | Point / hourly | 2019–2026 | Out-of-domain coverage check |
| SIATA Medellín | Point / hourly | 2018–2025 | Stage B source city |
| Air4Thai + PurpleAir Chiang Mai | Point / hourly | 2021–2025 | Stage B source city |
| AirGradient + GD Labs Kathmandu | Point / hourly | Oct 2025 – May 2026 | Stage B source city |

---

## Key Methodological Notes

- **Physics-structured, not black-box, at the spatial step.** The production field imposes its spatial structure from independently defensible physics (measured Van Donkelaar emission pattern, congestion-weighted traffic source, terrain confinement, WindNinja diagnostic winds) and learns only the temporal level from data. This is what avoided the cross-city ConvCNP failure mode, where the spatial pattern was inherited from the training cities rather than from Kandy.
- **Basin mean is preserved exactly.** `P_local` is normalised to unit basin mean, so the basin-average concentration equals the temporal anchor `T(t)` and only the spatial *arrangement* of the local quarter is structured. The level itself is the per-year Van Donkelaar **area** mean (β ≡ 1).
- **Additive, not multiplicative.** `PM = B + [T − B]·P_local` adds the regional background uniformly and structures only the local increment (the residual above the background estimate, not locally emitted mass); the earlier multiplicative `T·S·M` incorrectly modulated the transboundary background by the local pattern. A held-out ablation quantifies the difference: multiplicative inflates the held-out level by +26 % where monitors cluster on the valley floor, additive by −0 %.
- **The local fraction is a constraint-dependent bound, not a source apportionment.** A non-negativity constraint on the local increment caps the background and gives **f = 0.483** at baseline (0.433–0.492 across cap specifications, 0.547 with a 48-hour window). The earlier source-apportionment prior (~0.25) is retired. Because the field is T-locked, the level and the health burden do not depend on it; the attribution does. See [Local/regional partition](#localregional-partition--a-constraint-dependent-bound-f--051).
- **Native resolution 1 km hourly.** GEOS-CF (0.25°) and ERA5 (0.25°) have no spatial structure below ~25 km; resolving below 1 km from these inputs is unsupported.
- **Uncertainty quantification.** Mondrian split-conformal on the deployed anchor, widened ×1.55 to the CEA station's spread; nominal 90 % prediction interval on the production field, which under-covers at the Kandy sensors and across the ladder's cities. Coverage and calibration are reported alongside every r / RMSE.
- **Anchors are calibration anchors, not validators.** KOALA, Senarathna, GHAP, and the FECT sensors double as upstream calibration anchors and downstream consistency checks; they cannot independently validate. Agreement is reported as *corroboration*, never validation.
- **Fine-scale magnitude is the open item, and local ground data is the binding constraint.** The within-basin floor-to-ridge magnitude is imposed from physics and unmeasured — no public network anywhere samples that gradient (a several-hundred-valley screen confirmed floor-clustering is universal). Confinement strength, local fraction, traffic scaling, and transport amplitude are literature priors. Elevation-spanning local ground observation is the decisive next input; the transport overlay `A_transport` is shipped as a scenario, not a validated layer.
- **Reproducibility.** Regeneration chain and gotchas are documented in `CLAUDE.md`; Kaggle kernels and per-version metric tables in `docs/kaggle_kernel_log.md`; pre-registrations and amendments in `docs/osf_prereg_*.md`.

---

*This document mirrors the canonical state in [`CLAUDE.md`](CLAUDE.md) and [`PROJECT.md`](PROJECT.md). If you find a discrepancy between this README and the canonical state files, the canonical state files take precedence and this README is wrong.*
