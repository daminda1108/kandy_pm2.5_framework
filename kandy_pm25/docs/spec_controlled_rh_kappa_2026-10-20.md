# Spec — two controlled experiments on the delivered Kandy field, written before scoring (2026-10-20)

Improvement plan items B1 (humidity label) and G2/F2 (confinement strength κ). Exploratory, not registered on OSF.
Committed before either script is run. **Non-destructive:** every arm is built in
`data/processed/experiments/rh_kappa_2026-10-20/`; no production file is read for writing.

Common scoring (identical for every arm; the CEA split of F.132 / F.139):
calibration window = CEA 2019-01-01 → 2021-06-30; held out = CEA days after 2021-06-30 (expected n 250).
Paired effects are arm − control squared daily error at CEA on held-out days, mean and 95 % moving-block bootstrap
(7-day blocks, 5,000 draws, seed 20261020). Positive = the arm is WORSE than the control. Metrics are reported per
metric, never averaged (#74).

---

## Experiment H — the humidity correction of the training label

**One factor changed:** the Barkjohn (2021) humidity term of the FECT label, constant RH 80 % (control, production)
vs hourly ERA5 RH (treatment). The raw sensor signal `cf1` is recovered from the production label by inverting the
constant-RH formula, so both labels come from the same measurements.

**Held identical across arms:** feature set, LightGBM hyperparameters and seed, residual definition
(`label − c_prior_anchored`), inference grids, the van Donkelaar additive re-anchor, the sharpening procedure
(each arm sharpened to ITS OWN label's month climatology and FECT hour climatology, then the fixed CEA hour factors
`diurnal_cea_r.json`), the coherence-capped background builder (`build_B_v2` with `T_override`).
Only q50 is rebuilt; intervals are not part of this question.

**Level:** each arm gets β refitted by the production rule (ratio of CEA mean to the arm's basin-mean T on the
calibration window), so a label-mean shift cannot masquerade as skill.

**Parity gate (must pass before the treatment is read):** the control arm rebuilt in the sandbox must reproduce the
production `T_q50` of 2019–2023 with relative max |Δ| < 1e-4 when given production β. If it fails, the experiment
stops and the cause is reported.

**Outcomes:** held-out daily r, within-month r, RMSE, bias; paired squared-error effect vs control; month-climatology
r vs CEA (all days); held-out hourly night(00–04)/midday(14) and 07/midday ratios vs CEA; f = 1 − mean B / mean T,
per year and mean; β.

**Decision rule.** Adopt the hourly-RH label only if (i) the paired held-out squared-error effect has an upper 95 %
bound below zero (the treatment is better), and (ii) month-climatology r against CEA does not fall by more than 0.02.
Otherwise keep the production label, and report the f and diurnal changes as sensitivity.
**Known limit:** the CEA hour factors are held fixed; a full rebuild would refit them and re-impose the station's
hour shape, so diurnal differences here are upper bounds on what a rebuild would show.

---

## Experiment K — the confinement strength κ of the assumed spatial pattern

**One factor changed:** κ in `P = unit_mean(S_emit · (1 + κ · w(BLH) · c))`, arms κ ∈ {0, 0.075, **0.15 (control,
production)**, 0.30, 0.45}. H_ridge, S_emit, c, w, T, B, the interval widening and ε0 are held at production values.
Each arm is assembled with the production v2 split and the production `build_v3_from_v2`.

**Parity gate:** the κ = 0.15 arm must reproduce the production `additive_v3` `pm25_q50` with max |Δ| < 1e-3 µg/m³.

**Outcomes:** at the CEA cell: held-out daily r, RMSE, bias; paired squared-error effect vs control; held-out hourly
night/midday. Spatial: annual p90/p10 contrast and night (00–05) contrast; basin mean (must equal T, the T-lock);
population-weighted exposure uplift with `exposure_weighting._microenv_weights`. Point records: model annual mean
at the Attanayake site (7.2731 N, 80.6117 E) against its published 19.49 µg/m³ (2022-11-02 → 2023-12-31 period
mean as in `kandy_attanayake_pixel.json`).

**Reading.** κ is not identifiable from one station (CLAUDE.md, Lever 2). The experiment measures how much each
reported quantity depends on the prior. A quantity whose range across κ ∈ [0, 0.45] exceeds its stated uncertainty is
reported as **prior-dependent**. If any arm is better than control at CEA with the interval excluding zero, that is
reported but **does not change κ** (one site cannot calibrate a city-wide pattern).
