# Appendix F — The Epistemic Ledger

> The model's conscience in one table. Every quantity that enters the reconstruction,
> with its **provenance** (🔵 OBSERVED / 🟢 LEARNED / 🟠 IMPOSED), its value, its
> uncertainty, and — the column that matters most — **the specific observation that
> would confirm or refute it.** This is what makes the model auditable: anyone can
> see, at a glance, exactly how much of the answer is earned versus assumed.
>
> Rule of reading: a result is only as trustworthy as the *weakest-provenance* link
> in its causal chain. The headline **level** and **temporal/seasonal behaviour**
> rest on 🔵/🟢 links; the **fine-scale spatial magnitude** rests on 🟠 links — which
> is the whole reason for the honesty framing.
>
> *(Seeded in Batch 1 from Part IV; finalised in Batch 4 once Parts III/V add the
> data-source and physics quantities.)*

---

## F.1 Headline reconstruction

| Quantity | Symbol | Value (2019–2023) | Prov. | Uncertainty | Confirm / refute (falsifier) | §|
|---|---|---|---|---|---|---|
| Basin annual mean | $\langle\mathrm{PM}\rangle$ | 19.7 / 19.0 / 17.0 / 18.7 / 20.9 | 🔵 | ±~3 (two-product spread) | independent area product disagreeing >15 % | IV.7 |
| Basin-mean = anchor | — | Δ = 0.000 | derived | exact (theorem) | non-zero G1 ⇒ normalisation bug | IV.1.2 |
| Fine-scale core/edge magnitude | — | ~1.2× annual / ~1.4× night | 🟠 | **unquantified** | floor-to-ridge concurrent sensors | IV.5, IX |

---

## F.2 Temporal anchor $T(t)$

| Quantity | Symbol | Value | Prov. | Uncertainty | Falsifier | §|
|---|---|---|---|---|---|---|
| Residual target | $y$ | $\mathrm{pm25}-c_\text{prior,anch}$ | 🟢 | — | — | IV.2.1 |
| GEOS-CF ratio | $\rho$ | 0.5360 | 🔵 | from KOALA/GEOS means | re-derivation from new ground mean | IV.2.1 |
| Per-sensor offsets | $b_\text{FECT}$ | −9.105 (Ak), −13.749 (Han) | 🔵 | per-sensor fit | recalibration vs reference monitor | IV.2.1 |
| Pooled skill | R² | 0.583 | 🟢 | LOMO | more sensors lifting/lowering it | IV.2.3 |
| Coverage | cov90 | 0.865 | 🟢 | ∈[0.85,0.95] | held-out coverage outside envelope | IV.2.3 |
| Diurnal corr (post-sharpen) | r | ≈1.0 (vs FECT) | 🟢/🔵 | — | new sensor with a different diurnal shape | IV.2.5 |

---

## F.3 Background $B(t)$ and the split

| Quantity | Symbol | Value | Prov. | Uncertainty | Falsifier | §|
|---|---|---|---|---|---|---|
| Seasonal shape | $s_\text{GEOS}$ | GEOS-CF daily, mean 1 | 🔵 | GHAP r≈0.91 | independent product breaking Mar-peak/Aug-trough | IV.3.2 |
| Local fraction | $f$ | {.28,.25,.21,.20,.27}, ~0.24 mean | 🟠 | bracket [15 %, <50 %] | local PMF / paired urban–rural sensors | IV.3.3 |
| Background level | $B_\text{annual}$ | $(1-f)\cdot$VanD ; 2019 ≈14.8 | 🟠/🔵 | bracket [10.5, rural P25] | rural sensor measuring the floor directly | IV.3.3 |
| Background bracket | $B_\text{lo},B_\text{hi}$ | 10.5 ; rural P25 | 🔵/🔵 | hard floor = ridge obs | — | IV.3.3 |

---

## F.4 Spatial pattern $P_\text{local}=S\cdot M\cdot A$

| Quantity | Symbol | Value | Prov. | Uncertainty | Falsifier | §|
|---|---|---|---|---|---|---|
| Satellite surface | $S_\text{emit}$ | mean 1, ±10 % | 🔵 | weak contrast | finer surface product | IV.4.1 |
| Traffic source | $S_\text{traffic}$ | core ≈3.3× mean | 🟠 | **magnitude prior** | measured traffic counts / flow | IV.4.2 |
| Vehicular share | $\nu$ | 0.90 | 🟠 | tunable | local emission inventory | IV.4.3 |
| Emission clock | $e(t)$ | bimodal, mean 1 | 🟠 | EDGAR profile | local traffic-count diurnal | IV.4.3 |
| Confinement coeff | $\kappa$ | 0.15 | 🟠 | **uncalibrated** | floor-vs-ridge hourly contrast | IV.5 |
| Ridge height | $H_\text{ridge}$ | 300 m | 🟠 | **uncalibrated** | observed trapping-height threshold | IV.5 |
| Enclosure field | $c(x,y)$ | zscore$(-\Delta z)$, mean 0 | 🔵→🟠 | DEM-exact geometry | — (geometry is observed) | IV.5 |
| Wind field | $\mathbf u$ | WindNinja library | 🟠 | shape r=0.49 cross-city | basin wind-profiler/sonic | IV.6.1 |
| Transport amplitude | $a(t)$ | clip(…,0,0.5) | 🟠 | **amplitude prior** | drainage-sink test at Katugastota | IV.6 |
| Diffusivity / deposition | $K, v_d$ | solver constants | 🟠 | literature range | tracer/flux measurement | IV.6 |

---

## F.5 Level anchor and health

| Quantity | Symbol | Value | Prov. | Uncertainty | Falsifier | §|
|---|---|---|---|---|---|---|
| Level | $L=$VanD area | per-year, β≡1 | 🔵 | two-product triangulated | new area product | IV.7 |
| KOALA reference | — | ~24.5 (2019 floor/core; derived from monthlies, not printed in the source) | 🔵 | single site/year; 4 s.f. unsupported | re-measurement 2020–23 | IV.7 |
| GEMM params | $\theta,\alpha,\mu,\nu,C_0$ | 0.143, 1.6, 15.5, 36.8, 2.4 | 🟠 lit. | Burnett 2018 CIs | updated CRF | IV.8.2 |
| SL baseline | CDR, $f_\text{NCD+LRI}$ | 6.6/1000, 0.85 | 🔵 lit. | WB/WHO | age-stratified local rates | IV.8.2 |
| Population | pop | WorldPop, 422 314 | 🔵 | model-pop uncertainty | census | IV.8.1 |
| Attributable burden | — | ≈423/yr [231–616] | derived | from PM + CRF | local epidemiology | IV.8.2 |
| Dynamic exposure | $E_\text{dyn}$ | ≈24 (core ≈ KOALA) | derived | +7 % over area | personal-monitoring study | IV.8.1 |

---

## F.6 The one honest sentence

> **Everything about *when* and *how much* (the level, the diurnal/seasonal cycle, the year-to-year change) rests on observed or learned quantities and is corroborated by independent data. Everything about the fine-scale *where* (the within-basin floor-to-ridge magnitude) is imposed from physics and literature priors, because no public network samples that gradient. The model is honest exactly to the degree that this table is kept current.**

---

## F.7 Data-source provenance (retrieval-level)

| Source | Prov. | Retrieval uncertainty | Role | §|
|---|---|---|---|---|
| VanD V6 | 🔵 | AOD→PM₂.₅ conversion; sparse-monitor S-Asia | level + $S_\text{emit}$ | III.A.1 |
| GHAP | 🔵 | ML ensemble; quasi-independent | corroboration only | III.A.2 |
| GEOS-CF | 🔵m | tropical over-prediction (ρ<1) | prior + B shape | III.B.1 |
| ERA5 | 🔵m | 25 km; BLH over terrain uncertain | met backbone | III.C.1 |
| MAIAC | 🔵 | 84.5 % cloud-gapped | feature | III.D.1 |
| TROPOMI NO₂ | 🔵 | coarse; placement not magnitude | cross-check | III.D.2 |
| SRTM | 🔵 | near-exact at this scale | confinement + winds | III.E.1 |
| OSM | 🔵/🟠 | geometry obs; volumes inferred | $S_\text{traffic}$ | III.E.2 |
| KOALA/FECT | 🔵 | LCS over-read (calibrated); 2 floor points + 1 site-yr | $T$ labels + anchor | III.F |
| WindNinja | 🟠 | diagnostic; amplitude prior | winds | III.G.1 |
| COPERT/EDGAR | 🟠 | European/global factors at Kandy | $S_\text{traffic}$ mag., $e(t)$ | III.H.1 |

## F.8 Status

This ledger is **complete** for v1.0 of the model. It is the single artifact to keep current: any new Kandy measurement that calibrates an 🟠 ASSUMED quantity moves its row to 🟢/🔵, narrows its uncertainty, and resolves its falsifier — at which point the corresponding claims in Part IX move from CORROBORATED/ASSUMED toward PROVEN. The model's honesty is, operationally, the upkeep of this table.

---

## F.9 Addendum — falsifiers *tested* by the post-v1.0 transfer-validation arc (2026-06-13)

The v1.0 rows above are unchanged (they describe the released model). This addendum records where
the **transfer-validation / GeoAQ-Zero arc (Part XI)** has now *tested* a falsifier listed above —
**by cross-city transfer (LOCO), not by a Kandy measurement.** No production value changed; these
are status moves on the conscience, with the regime-gap caveat (panel cities are local-dominated;
Kandy is regional-dominated — see XI.1) attached to every row. Evidence on OSF `6puk9`.

| Quantity (row) | v1.0 falsifier | What the arc did | Status move |
|---|---|---|---|
| $T(t)$ skill (F.2) | "more sensors lifting/lowering it" + (implicit) can it work *sensorless*? | anchor-free $T(t)$, LOCO over 196 cities | **🟢 strengthened** — 97 % beat zero-GT baseline, seasonal r 0.95; Kandy sensorless level +4 % vs FECT. *Sensorless temporal anchor validated.* (XI.3 T-a, XI.4) |
| cov90 / conformal (F.2) | "held-out coverage outside envelope" | cross-city (shift-aware) conformal, LOCO | **🟢 strengthened** — cov90 0.91, Kandy-regime 92 % in-band; transfer-failure (0.769) fixed. (XI.3 U) |
| Local fraction $f$ (F.3) | "local PMF / paired urban–rural sensors" | SBI from satellite-only summaries (grid-ABC) | **🟠→🟠/🟢** — Kandy **posterior 0.18 [0.10,0.27]**; imposed year values sit at or above the posterior centre and **2019's 0.28 is just outside the upper bound**; data mildly prefer lower. SBC-calibrated. *Inferred, not just asserted; bracket unchanged in production pending promotion.* (XI.3 I) |
| Background $B(t)$ seasonal shape (F.3) | "independent product breaking Mar-peak/Aug-trough" | W2 trajectory verdict + B(t) v2 candidate | **context added** — transboundary share quantified as **seasonal** (JJA/DJF obs 0.39); v1.0 shape shown too flat (B>total in JJA); origin-conditioned B(t) v2 candidate fixes it (0.82→0.50), **not promoted**. (XI.2) |
| Confinement $\kappa$ (F.4) | "floor-vs-ridge hourly contrast" | panel ablation (F0.3) + SBI (I-3) | **🟠 confirmed UNIDENTIFIABLE from public data** — κ=0 beat κ=0.15 at 3/3 floor-sited panel cities; SBI κ posterior simulator-dependent/conflicting. Falsifier still requires a **Kandy vertical transect**; horizontal support is weak, vertical support unmeasurable. (XI.3 I, XI.3 Phase-0) |
| Fine-scale spatial magnitude / $P_\text{local}$ (F.1, F.4) | "floor-to-ridge concurrent sensors" | PatternNet (learned within-city pattern), LOCO 199 cities | **🟠 reinforced** — within-city pattern **not learnable** from public covariates (ρ 0.14, amplitude SD-ratio 0.34). The physics-imposed choice is *vindicated*; amplitude remains the open problem only sensors close. (XI.3 S) |
| $S_\text{emit}$ circularity (F.7 VanD) | (new, surfaced by the arc) | F0.1 audit: VanD V6 is monitor-fused (Shen 2024) | **caveat added** — partial circularity at monitored cities; **station-blind S_emit still clears the spatial gate** → zero-GT spatial-rank claim survives, bounded. (XI.3 Phase-0) |

**Net:** the *temporal* axis (the "when/how much") moved from corroborated to **transfer-validated
sensorless**; the *spatial* axis (the "where") is **unchanged in production** and its imposed status
is now *vindicated* (learning does not beat it) rather than merely assumed; $\kappa$ and the vertical
gradient remain the **permanent public-data fence**. The one-honest-sentence (F.6) still holds —
this arc tightened both halves of it without moving any production number.

---

## F.10 Addendum — the increment split (2026-07-09, production form change)

The one post-v1.0 change to the **assembly equation itself** (IV.1 → IV.1b): the additive form
inverted the spatial pattern whenever the hourly total dipped below the daily background
($T<B$, 38.5 % of Kandy hours — deep midday mixing), rendering the core *cleaner* than the rural
edge. Production now splits the increment by sign — $\mathrm{PM}=B+\max(T-B,0)\,P+\min(T-B,0)$ —
so the local pattern structures only accumulation; ventilation is spatially uniform.

| Property | Status | Evidence |
|---|---|---|
| T-lock under split | exact, both branches | theorem + G1 Δ = 0.000; `test_split_form_preserves_tlock` |
| Inversion removal | 38.2 % → 0.0 % midday core<periphery | webapp v2 audit; `test_split_form_removes_core_periphery_inversion` |
| Accumulation hours | **bit-identical to IV.1** | $\max/\min$ reduce to the plain form when $T\ge B$ |
| Provenance | 🟠 IMPOSED (physical argument: mixing dilutes the basin together) | falsifier: concurrent core+edge sensors on a ventilated midday hour showing a *preserved* spatial gradient |
| Alternatives tested | diurnally-shaped $B$ **rejected** (relocates inversion, 37.6 %) | webapp_v2 plan doc |
| Propagation | Kandy builder · multi-city `xichang_prod` · webapp export/reconstruction · release repo `kandymodel` | commits 75c2349, c642d30, c28d785 |

No headline number moved (T-lock exact; 2023 burden 425 unchanged); the change is in *where*
the ventilated-hour field puts its (now flat) spatial structure.

## F.11 Addendum — the ventilated-hour pattern floor (additive_v3, 2026-07-21)

The split (F.10) fixed the inversion but rendered ventilated hours **perfectly flat** — and
ground truth says that overcorrects. On the Medellín network the 220 hours where the model's
increment is ≤ 0.5 µg m⁻³ keep station spread σ ≈ 5.7 µg m⁻³ (relative 0.68 > 0.42 for structured
hours): near-source plumes persist through ventilation. Production adds a **bounded, mean-zero
pattern floor** $\varepsilon(t)(P-1)$, $\varepsilon(t)=\max(0,\varepsilon_0-\max(T-B,0))$ (IV.1c),
active only where the accumulation amplitude is below $\varepsilon_0$.

| Property | Status | Evidence |
|---|---|---|
| T-lock under the floor | exact ($(P-1)$ is mean-zero) | Δ = 0.000000 all years; webapp QA reconstruction 0.0012 µg m⁻³ |
| No re-inverted core | 0.0 % core<periphery | $\varepsilon_0\ge0$, accumulation-side $P$ mutes toward flat, never flips |
| Structured hours | **bit-identical to IV.1b** | floor inactive when $T-B\ge\varepsilon_0$ |
| Paper figures | unchanged | annual-mean spatial field 99.99 % corr v2↔v3 (floor averages out) |
| $\varepsilon_0$ (Kandy) | 🟠 METHOD-TRANSFER: 2.573 µg m⁻³ = 0.398 × mean accum. amplitude 6.465 | Medellín fit (slope 5.65, holdout-6 flat-hour RMSE 8.53→7.99) + cross-city no-degrade (KTM, ChiMai); relative form transferred (no Kandy network) |
| Distinct from rejected A2 | additive mean-zero ≠ multiplicative $1+a(P-1)$ | A2 inflated the *level* (monitors on high-$P$ side), cross-city 0/4 — the floor touches neither level nor structured hours |
| Provenance | 🟠 IMPOSED at Kandy (validated at Medellín, ported) | **falsifier: a Kandy mobile/transect campaign measuring real spatial spread on ventilated hours** |
| Propagation | fit+gate `flat_hour_residual_fit.py` · build `build_additive_field_v3.py` · webapp export/`store.js` · canonical `assemble_year()` param `EPS_FLOOR` (release + framework) · reference IV.1.3c | — |

Measured Kandy effect: flat-field hours 56.6 %→45.3 %, median spread 0.60→1.25, **annual means and
pop-weighted exposure unchanged** (+0.2 %). Like F.10, no headline number moved; the change is the
muted spatial texture the model now shows on ventilated hours instead of a featureless field.

## F.12 Addendum — the forecast tier (demonstration, 2026-07-27)

A **display tier, not a change to the model.** The frozen area-anchored anchor GBM is driven by
NASA GEOS-CF *forecast* fields instead of reanalysis, producing a +120 h basin-mean level that the
public explorer offers as selectable future hours. The locked 2019–2023 headline and the
2024–2026 extension tier are untouched.

| Property | Status | Evidence |
|---|---|---|
| Driver substitution costs little | **validated, off-target** | F-M2 at Medellín, clean split (train ≤2022, score 2023) vs 15 withheld stations: RMSE **5.71** vs 24 h persistence **6.49**, skill **+0.120**; seasonal r 0.974, diurnal r 0.965 |
| Anchor is satellite-independent | validated | F-K1: retraining without the 5 forecast-absent satellite features costs Δ −0.004 residual R² |
| Skill at **Kandy** | **not estimable** | no public in-basin station; nothing to score against. Displayed as a demonstration with borrowed evidence, never as a checked product |
| Interval calibration | **imposed, measured off the daily anchor** | sensorless anchor's nominal 90 % PI covers **70.7 %** (n=1215 d); k = **1.35** restores 90.0 % (direct search and split-conformal agree to 0.000); applied to the hourly forecast PI as a disclosed transfer |
| Forecast spatial pattern | **does not exist** | only the level is forecast; the map uses the (month, local-hour) `P_local` climatology of the most recent reconstructed year, banner-labelled |
| Background for forecast hours | inherited | $B = T\cdot(B/T)_{\text{month}}$ from the locked 2019–2023 chain — the extension-tier rule; a flat $B$ would flatten the monsoon field (gotcha #61) |
| Propagation | derivation `kandy_forecast_ood_widening.py` · constants `kandy_forecast_pack_update.py` · runner `kandy_webapp/live/kandy_live.py` · client `store.initForecast` · reference F.12 | — |

**Numbers discipline.** An earlier F-M2 run reported skill **+0.223** / RMSE 5.04 and a 12–36 h lead
sweep of +0.22…+0.44. That run trained on hours inside its own evaluation year while the persistence
baseline received no look-ahead; the clean split roughly halves the headline. Those figures must not
be displayed or quoted. Separately, under the clean split the forecast-driven anchor edges the
*analysis*-driven one (5.71 vs 5.96); this is **amplitude calibration, not forecast skill** —
correlation is identical (0.590 vs 0.592) and the analysis anchor's extra hour-to-hour variance is
unskillful at unchanged correlation. It is never to be described as beating reanalysis.

### F.12b — closing the record→forecast seam (2026-07-27)

The forecast tier exposed a structural discontinuity that had always existed and was
simply never visible: the reconstructed record can only reach about **now − 5 days**
(ERA5-Land latency), while the forecast begins at the newest model run, leaving a band
that **no dataset can fill retrospectively**. GEOS-CF serves analysis for a rolling
**25 h window only** (dated CFAPI requests are rejected) and its OPeNDAP replay archive
lags by months (verified 2026-07-27: coverage ends 2026-01-02).

Resolution — three tiers past the end of the anchored record, each labelled separately
rather than merged:

| Tier | Drivers | Lead | Completeness |
|---|---|---|---|
| extension (record) | ERA5-Land, rebuilt on demand | past | full field + met |
| **recent (nowcast)** | GEOS-CF **analysis**, 25 h rolling window logged hourly | 0 | full field + met |
| forecast | GEOS-CF forecast | +1…+120 h | full field + met |
| **level only** | forecast issued earlier, met not retained | past | field only — wind and weather **withheld** |

The nowcast step is the permanent fix: logged every hour, the rolling analysis window
accumulates into continuous coverage and the seam cannot re-form. `level_only` exists
only for the one-off band that predates it; those hours reconstruct a field (which needs
$T$, $B$ and $P$, not meteorology) but the wind layer and weather panel are hidden rather
than back-filled from a different met product.

Two defects were found closing this and are worth stating because both are recurrences:
**(1)** rebuilding `additive_v2` without rebuilding `additive_v3` left the exporter reading
a stale field against fresh anchors — the QA gate caught it at 5.61 µg m⁻³ (tol 0.25), the
same anchor-desync family as gotcha #65, and the fix is to rebuild the tier the exporter
actually reads. **(2)** payload JSON/gzip requests carried **no cache-busting**, so a
returning visitor kept the previous export while running the new code; data URLs are now
stamped with the module version read from `import.meta.url`.

## F.13 — the daily-B seam, quantified; and a seasonal re-level tried and REJECTED (2026-07-27)

Triggered by a user report that the webapp shows no emission structure "since April".
It does not, and the cause is not the extension tier or the forecast: it is the seam
between an **hourly** T(t) and a **daily-resolution** B(t), present in every year of
the record since 2019.

**Measured over all 66,193 shipped hours (2019-2026):**

| Quantity | Value |
|---|---|
| hours with $B>T$ (background exceeds the total) | **28.5%** |
| by month | ~2-13% Jan-Mar, **27-48% from April**, high through November |
| hours below the SBI posterior's own bound $f\ge0.10$ | 35.1% |
| monthly-mean $B/T$, locked years | Jan-Mar 0.53-0.63 · **Apr 0.89 · May 0.97 · Sep 1.11 · Oct 1.01 · Nov 0.96** |
| displayed local share | **negative** in Sep/Oct/Nov of most years (Sep 2022: −0.49) |
| median map spread | 5.7 µg m⁻³ (Mar) → **0.6-0.9 (May-Sep)** |

In May, September, October and November the **monthly mean** background exceeds 90% of
the monthly mean total, so this is not an hourly sampling artefact — the seasonal
partition itself is incoherent. Under the increment split every such hour renders
spatially uniform by construction, which is exactly the reported symptom. Independent
corroboration that the wet-season background runs high: W2 (D2) puts the observed JJA
level near the pristine marine floor at ~7.4 µg m⁻³ while the model's JJA **background
alone** is 8.50.

**The re-level (`scripts/kandy_background_relevel.py`) — built, gated, rejected.**
Bound monthly $B/T\le0.89$ and hourly $B\le0.9\,T$, redistributing multiplicatively so
each year's mean of $B$ is preserved exactly (hence the disclosed $f$ untouched).

| Property | Result |
|---|---|
| annual mean of B | preserved to 7e-15 µg m⁻³ |
| $B>T$ | 28.5% → **0.13%** (residual = hours where raw T itself is <0) |
| negative local shares | eliminated |
| W2 JJA/DJF background ratio | 0.544 → 0.490 (observed 0.53) — passes a 0.03 gate |
| **dry-season structure** | **2022 Mar local share 0.287 → 0.112; map spread 3.92 → 2.61** |
| **wet-season structure** | **little gained; 2023 May spread 1.11 → 0.62** |

**Rejected on that last pair.** Annual mass conservation means every month *below* the
ceiling is scaled UP to absorb what the capped months give back, and those months
outnumber the capped ones — so the season that currently renders well pays for the one
that does not, and the net effect is *less* spatial structure. A first redistribution
variant (proportional to headroom rather than multiplicative) was rejected earlier by
the W2 gate, which caught it driving the transboundary ratio to 0.447.

The three constraints — a coherent monthly partition, the disclosed annual $f\approx0.24$,
and the W2 seasonal background shape — **cannot all hold with a daily background**. That
is the case for Consolidation v3 (an hourly semi-mechanistic B), and this is now the
quantified argument for it rather than a stylistic preference. Code retained with
`RELEVEL = False` in `build_additive_field_v2.py`.

**Process note.** The first application was written as a separate post-processing step
and was silently discarded, because `build_additive_field_v2.py` regenerates B from
scratch. A fix to a derived artefact must live inside the code that derives it.

## F.14 — B(t) checked against instruments for the first time (NBRO network, 2026-08-01)

The regional background carries ~three quarters of Kandy's PM2.5 and had never been compared
with a measurement: everything constraining it was internal (a rural satellite floor, an
origin-conditioned seasonal shape) or indirect (W2 trajectories). The hourly `NBRO_AQ_snapshot`
task has since 2026-05-08 been logging **25 Sri Lankan stations in raw µg m⁻³**, giving a
~10-week overlap with the modelled record.

Method (`scripts/kandy_background_nbro_check.py`): exclude anything within 20 km of Kandy
(one station, "Kandy", dropped — it cannot be allowed to leak into a check of the background);
require ≥6 stations per hour; compare at **daily** resolution because B(t) is a daily product;
score B against the network's low percentiles, since B was *constructed* as a rural floor and
every individual station carries its own local increment.

| Target | Level (µg m⁻³) | r (daily) | Spearman | model − obs | ratio |
|---|---|---|---|---|---|
| network floor P10 | 5.35 | +0.293 | +0.236 | +3.38 | 1.63 |
| network P25 | 7.78 | +0.366 | +0.301 | +0.95 | 1.12 |
| network median | 11.49 | +0.367 | +0.371 | −2.76 | 0.76 |
| network mean | 14.18 | +0.270 | +0.349 | −5.45 | 0.62 |

n = 44 days (2026-05-10 → 07-21), median 13 stations/hour; modelled B = **8.73**.

| Property | Status | Evidence |
|---|---|---|
| Background **level** plausible | **corroborated** | B sits between the network's P10 and median, ratio 1.12 to P25 — where a regional floor belongs |
| Physical ordering | holds | floor < median < mean, as construction requires |
| Background **day-to-day variability** | **weakly verified** | r ≈ 0.37 daily (p ≈ 0.014 at n=44) — it tracks the regional air mass, but loosely. First quantification |
| Wet-season level | **runs HIGH** | applying a x1.35 low-cost-sensor correction puts the true regional floor near **5.76**, making B **1.51x** it |

**The wet-season result is the important one, and it is a THIRD independent line** on the
same conclusion, from an instrument rather than from the model's own internals:
(1) internal coherence — B > T in 28.5% of hours, monthly B/T to 1.14 (F.13);
(2) W2 D2 — model JJA background 8.50 vs observed ~7.4;
(3) **this** — B is ~1.5x the calibrated island floor over 44 wet-season days.

This changes the standing of the rejected re-level (F.13). That fix was rejected because
annual mass conservation forced the dry season to pay; but the constraint being conserved —
the annual f — now has external evidence against it in the wet season specifically. A
**non**-mass-conserving reduction of the wet-season background may simply be correct, with f
rising accordingly. It is the anchor Consolidation v3 should be built against, rather than
the model's own prior.

**Cannot establish:** no station is in-basin, so nothing here validates the Kandy field or
the local increment; the x1.35 correction is a literature assumption, not a measurement; all
44 days are wet-season, so DJF — when the transboundary background matters most — is
untested; an island floor proxies Kandy's inflow rather than measuring it.

## F.15 — Consolidation v3 built in two forms, both REFUTED; the seam is a LEVEL problem (2026-08-01)

F.13 quantified the daily-B seam and rejected a bounded re-level. F.15 attacks the same
defect architecturally, as the roadmap intended — an **hourly semi-mechanistic background**
(`scripts/kandy_background_v3.py`). Both formulations fail, and the failures localise the
problem precisely.

**Form 1 — rebuild B from local physics.** $B=L_{\text{class}}\cdot D\cdot W$ with dilution
$D=(H_{ref}/H)^{\alpha}$ and wet removal $W=e^{-\kappa R}$, $\alpha,\kappa,\tau$ fitted to
the NBRO regional floor.

| Diagnostic | Result |
|---|---|
| fitted $\alpha$ | **0.80 — bound-saturated** (cf. SharedTerrainAnsatz, **2 of 6** params bound-hit — ⚠ corrected 2026-09-04; this line read "all 6" and the recomputation in `paper2026_fig3_information_bound.py` reports 2 of 6, namely `H_trap_m` and `alpha_valley`) |
| coherence | B > T 28.5% → **21.8%**, still FAIL |
| W2 JJA/DJF | **0.427** vs observed 0.53, FAIL |
| agreement with NBRO floor | **r = −0.07**, against **+0.37 for the v2 daily background it replaced** |

The last row is a genuine finding: **the regional background's day-to-day variation is set by
what is advected in — chemistry and transport, which the GEOS-CF daily shape carries — not by
local dilution and washout.** That is what a background *should* do; it is determined upwind.
Rebuilding it from local meteorology discards real information.

**Form 2 — add only the missing diurnal physics.** $B_{v3}=B_{v2}\cdot D/\overline{D}_{\text{day}}$,
normalised within each calendar day so every daily mean is preserved exactly — hence $f$, the
W2 ratio and every seasonal quantity are invariant *by construction*, and only the diurnal
distribution changes.

| $\alpha$ | 0.0 | 0.2 | 0.4 | 0.6 | 0.8 | 1.0 |
|---|---|---|---|---|---|---|
| B > T | 28.6% | 28.1% | 27.8% | 28.0% | 28.5% | **29.1%** |
| background diurnal swing (µg m⁻³) | 3.65 | 9.27 | 14.73 | 19.70 | 24.18 | **28.19** |

**Coherence is flat in $\alpha$ and worse at the top end**, even at a physically absurd 28 µg m⁻³
background swing. B and T already share their diurnal driver, so adding a BLH response to B moves
it up at night and down at midday exactly as T does — $B/T$ barely changes — and at large $\alpha$
the background's night peak overshoots T, creating new incoherent hours to replace the fixed ones.

**Conclusion — the seam is a LEVEL problem, not a phase problem.** Three independent attempts:

1. mass-conserving seasonal re-level → fixes coherence, costs dry-season structure (F.13)
2. background rebuilt from local physics → external agreement collapses, two gates fail
3. diurnal dilution added to v2 → coherence unchanged at every $\alpha$

The only remaining lever is the **low-season level of B**, and lowering it necessarily raises $f$
above its disclosed band. F.14 says that lowering is probably right *in the wet season* (B is
1.51× the LCS-corrected island floor). But annual conservation makes the dry-season background
rise to compensate, and **no external measurement covers DJF yet** — the NBRO log began
2026-05-08, so its overlap is wet-season only. W2 makes a *higher* DJF background plausible (DJF
is 82% Bay-of-Bengal Indian outflow, IGP-origin FECT 27 µg m⁻³), so the compensating rise may
itself be correct.

**This is now blocked on a measurement rather than on a method, and the measurement is dated:**
the NBRO network accumulates DJF coverage from December 2026, at which point re-running
`kandy_background_nbro_check.py` decides between (a) lower wet-season B and accept f ≈ 0.30, and
(b) the F.13 re-level, whose dry-season cost may be a correction rather than damage. Until then
the shipped v2 background stands, with the defect disclosed.

## F.16 — A2: the anomaly target does NOT retire the sharpening patch, and A4 closes on evidence (2026-08-01)

The sharpening patches (`sharpen_T_diurnal`, `sharpen_to_locked`) exist because the lag-free
GBM regresses to the mean and damps the diurnal swing. A2's premise was that predicting the
**departure from a climatology** would put the amplitude in the climatology and retire the
patch at its cause — and, if the climatology could be made sensorless, would also shrink the
A4 disclosure gap. Both halves were tested on a clean temporal split (train ≤ 2022, score on
2023 hours never seen; gotcha #68), `scripts/kandy_anomaly_target_test.py`.

| variant | RMSE | diurnal r | **swing ratio** | seasonal r | level bias |
|---|---|---|---|---|---|
| a. direct GBM, no sharpening | 12.588 | 0.882 | **0.579** | 0.408 | +4.97% |
| b. direct + post-hoc sharpen (production) | 12.741 | 0.895 | **0.787** | 0.390 | +4.97% |
| c. **anomaly target**, FECT climatology | **12.373** | **0.902** | 0.696 | **0.420** | **+1.79%** |
| d. anomaly target, **sensorless** climatology | 12.847 | 0.874 | 0.609 | 0.376 | +6.45% |
| e. anomaly + post-hoc sharpen | 12.455 | 0.895 | 0.763 | 0.390 | +1.79% |

**Row (a) confirms the defect out-of-sample: the raw anchor reproduces only 58% of the observed
diurnal amplitude.** The patch is not cosmetic.

**The premise is refuted.** The anomaly target lifts the amplitude only to 0.696, short of the
post-hoc patch's 0.787, and combining both (e) still does not beat (b) on amplitude. Predicting
anomalies does *not* retire the patch family; the patch remains the best amplitude repair.

**Its apparent accuracy win does not survive production.** (c) improves level bias 4.97% → 1.79%
and RMSE 12.74 → 12.37, but production **re-anchors T(t) to the VanD area mean every year**, which
absorbs annual level bias entirely. What survives the re-anchor is shape: seasonal r +0.03,
diurnal r +0.007, and swing ratio **−0.09 (worse)** — i.e. marginal, and negative on the very axis
the patch exists for. **Not adopted; the locked anchor is unchanged.**

**A4 now closes on evidence rather than wording.** Row (d) replaces the FECT climatology with a
genuinely sensorless one — the cross-city panel-donor solar-time diurnal shape × a chemistry-prior
seasonal shape — and it is worse on *every* metric (swing 0.609, diurnal r 0.874, level bias
+6.45%, worst RMSE). So the shipped diurnal/seasonal shape's dependence on the two local sensors
is **real and necessary, not a presentational choice**. The preprint's §2 disclosure stands as
written, and can now cite a measurement: a sensorless shape was constructed and performs
measurably worse.

Note for interpretation: out-of-sample the production-style patch itself recovers only 0.787 of
the amplitude, because it maps onto the *training* climatology. In production it is fitted on the
full record, so the in-sample appearance is near-perfect — another instance of gotcha #68's family,
and a reason the shipped swing should not be quoted as validated skill.

## F.17 — the decomposition is OVER-DETERMINED: f, coherence and an independent background cannot all hold (2026-08-02)

Commissioned to (a) establish the background/local split from evidence rather than prior and
(b) build a true hourly background. Both were done. The result is structural, and it is more
important than either deliverable.

### The defect is year-round, not April
`scripts/kandy_f_reconciliation.py` introduces a bound nobody had computed: a background that
is flat within a day cannot exceed that day's MINIMUM total, so the shipped `T(t)` alone puts a
**hard floor** under f, with no external input at all.

| month | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| f shipped | .442 | .469 | .368 | .110 | .034 | .222 | .206 | .174 | **−.115** | −.013 | .043 | .369 |
| f floor | .375 | .349 | .321 | .362 | .406 | .395 | .440 | .455 | .446 | .460 | .473 | .434 |

**The shipped split is below its own coherence floor in 9 of 12 months — April through
December** — and annually **0.244 against a floor of 0.410**. April is merely where it becomes
visible. The seasonality is also inverted: the wet season needs the LARGEST local share (clean
marine inflow, so what is present is mostly local) and the model gives it the smallest. The
NBRO instrument agrees from outside — wet-season f = **0.446**.

### The over-determination
`scripts/kandy_background_v4.py` rebuilt B hourly with the level set by the NBRO instrument
(marine floor 5.76, measured), the day-to-day shape kept from GEOS-CF (the only term with
external support, r = +0.37), and a genuine diurnal dilution response. Sweeping the two free
parameters shows three constraints that cannot be jointly satisfied:

| choose | outcome |
|---|---|
| independent background dynamics + f ≈ 0.25 | **B > T in 28.5% of hours** — the shipped v2 defect |
| independent background dynamics + coherence | **f = 0.65–0.71**, outside the literature bracket [0.15, 0.50) |
| coherence + f ≈ 0.25 | B must track T day-to-day, i.e. B ≈ (1−f)·T — a background with no independent dynamics, making the split definitional rather than physical |

Solving instead against the W2 JJA/DJF ratio (0.53) forces the continental level to 19.45,
giving f = 0.182 and coherence 32.9% — worse than what it replaces. **W2's 0.53 is the outlier
among the three lines**, and it is the softest: it is a background ratio *inferred* from FECT
totals by air-mass origin, and that inference itself assumes a local share, so a larger true f
biases it.

### Two residuals worth recording
* **~1.8% of hours have T(t) below the measured regional floor of 5.76** — no background level
  can make those coherent. Either the wet-season T runs low, or the island P25 overstates
  Kandy's inflow (plausible: 24 stations including coastal towns, while Kandy is inland and
  elevated). **This is the most likely single point of failure and the cheapest thing to test
  next** — an in-basin or upwind rural station would settle it.
* Normalising the dilution term within each day, which an earlier version did to protect the
  daily series, makes the term inert: a daily-neutral factor cannot lower the midday background,
  which is the entire purpose. A real background's daily mean must be an OUTPUT.

### Status
No background was adopted. `kandy_background_v4.py` is retained as the assessment instrument.
The honest reading is that the additive decomposition, as currently posed, has one more
constraint than free function — and the resolution is a measurement (what is the actual regional
inflow over Kandy?), not a reparameterisation. Four rebuild attempts across F.13, F.15 and F.17
now agree on that.

## F.18 — the Lenschow envelope background: built, and rejected on the same gate as its predecessors (2026-08-03)

The last remaining reformulation. Rather than levelling the background independently and
hoping it stays under the total, estimate it the way the project's stated framework
(Lenschow 2001) actually prescribes: as the persistent LOWER ENVELOPE of the total.

    B(t) = L(month) . G(day) . D(hour),  L = a low quantile of hourly T within the month

Coherence then stops being a constraint to satisfy and becomes a property of the
construction. `scripts/kandy_background_v5.py`, swept over the envelope quantile and the
dilution exponent:

| envelope | f annual | B > T | JJA/DJF |
|---|---|---|---|
| P05 | 0.517 | 3.6% | 0.324 |
| **P10** | **0.438** | **7.4%** | **0.349** |
| P15 | 0.379 | 11.4% | 0.360 |
| P20 | 0.330 | 15.5% | 0.365 |
| P25 | 0.284 | 19.8% | 0.370 |

The P10 envelope is attractive on two axes: **f = 0.438 independently matches the NBRO
instrument (0.446) and clears the hard coherence floor (0.410)**, and coherence improves
roughly fourfold (28.5% → 7.4%).

**Rejected on the W2 gate.** It drives the JJA/DJF background ratio to **0.349** against an
observed **0.53** — a clear degradation of a validated transboundary result. The F.13
re-level was rejected for moving the same ratio to 0.447; applying a weaker standard here
because this attempt is more elaborate would be motivated reasoning. **Not adopted.**

### Why every reformulation fails the same way
Five attempts now (F.13, F.15 ×2, F.17, F.18). The pattern is consistent and is the finding:
a background with genuinely independent dynamics, pointwise coherence with the total, an f
inside the literature bracket, and the W2 seasonal shape are **four constraints on three
degrees of freedom**. Each attempt satisfies three and breaks the fourth, and which one
breaks depends only on which is left unconstrained.

The binding evidence gap is specific and cheap to close: **1.8% of hours have T(t) below the
measured regional floor of 5.76 µg/m³**, and the island P25 that supplies that floor pools 24
stations including coastal towns while Kandy is inland and elevated. **One in-basin or upwind
rural monitor would determine whether the wet-season total is too low or the regional floor
too high, and that single measurement collapses the over-determination.** No amount of
reformulation substitutes for it.

**Shipped model unchanged.** The visible consequence is handled at the display layer instead
(F.19): hours where the model cannot resolve a local increment now say so, rather than
rendering a flat field and a zero or negative local share with no explanation.

## F.19 — the split limitation is now stated where the viewer meets it (2026-08-03)

Display-layer consequence of F.13/F.15/F.17/F.18. On hours where the estimated background
is at or above the modelled total the increment is zero or negative, the field is spatially
uniform **by construction**, and the app previously printed "0%" local beside a flat map —
which reads as "there are no local emissions here". It is not that; it is that the split
cannot be made.

Those hours now say so, and link to a new method-page section that gives the frequency
(~28% of all hours, 2-13% Jan-Mar rising to 27-48% from April), the cause (a daily-resolution
background against an hourly total), what was attempted (five reformulations, each rejected
by a measurement), and what would actually resolve it (one in-basin or upwind monitor).

No model quantity changes. This is the only intervention in the whole arc that improves the
product without trading one validated result for another.

## F.20 — city-graph donor weighting: small, real, and bounded by extrapolation (2026-08-06)

`scripts/panel_city_graph_donor.py`. The donor diurnal shape is currently an UNWEIGHTED
MEAN over 199 CNEMC cities. This replaces it with a learned similarity kernel over city
descriptors — the GAGNN/HighAir construction, with cities as nodes, which is the only
graph formulation that applies at Kandy's sensor density (GraPhy loses to IDW below
~0.16 sensors/mi²; Kandy is 0.023).

| evaluation | unweighted mean | geographic kernel | learned kernel | gain |
|---|---|---|---|---|
| plain LOCO | 0.8216 | 0.8785 (100 km) | 0.8833 | +0.062 |
| **block CV > 500 km** | **0.8044** | 0.8245 (400 km) | **0.8359** | **+0.032** |
| block CV, **transferable descriptors only** | 0.8044 | — | **0.8213** | **+0.017** |

**Three findings, in order of importance.**

**(1) Plain LOCO is the wrong evaluation and overstates the gain by ~2×.** Every Chinese
panel city has close neighbours; Kandy has none. Spatial-block CV, which withholds all
donors within 500 km, is the evaluation that matches the use case, and it halves the gain.
Note that the learned kernel *overtakes* the geographic one under block CV — when nearby
donors are unavailable, descriptors are what is left.

**(2) The panel does not bracket the target.** The CNEMC panel spans 84.9–130.4 °E and
Kandy sits at 80.6 °E: **zero of 199 panel cities lie west of it.** Longitude is the
dominant fitted descriptor under block CV, so the +0.032 figure rests on extrapolating
the one feature that cannot transfer. Restricted to physically transferable descriptors
the honest gain is **+0.017**, and among those **relief dominates** (bandwidth 0.87 against
0.77 for magnitude and 0.00 for latitude) — terrain shapes the diurnal cycle through
boundary-layer confinement, which is physically the right answer.

**(3) A leak was caught and removed.** The first run included `peakiness`, derived from the
target city's *own* diurnal shape, and `log_stations`, a property of the monitoring
programme rather than the atmosphere. Neither is obtainable for an unmonitored target.
Removing them dropped plain LOCO from 0.860 to the values above. The admissibility rule is
now stated in the script: **a descriptor may be used only if it exists for a target with no
local observations.**

**Verdict: adopt as a method contribution for the panel work; it does not change Kandy.**
+0.017 on a donor shape that only enters the sensorless comparison is immaterial to the
shipped product, exactly as predicted before running. Its real value is the second finding,
which is an argument for the non-Chinese panel expansion.

## F.21 — a hierarchical estimate of f, and four independent lines converging (2026-08-06)

`scripts/kandy_f_hierarchical.py`. The project kept its hand-set `FRAC_LOCAL_YEAR` over the
SBI posterior on an INFORMAL argument: that the inference "runs low against the literature
bracket at every locally dominated panel city". With four cities that is estimable rather
than assertable.

The shortfall at the three locally dominated cities is not a constant offset (0.34, 0.50,
0.45) but a roughly stable RATIO (0.50, 0.34, 0.44). The distinction decides the answer:
an additive correction applied to Kandy gives f ≈ 0.61, outside every bracket, while a
multiplicative one lands near two independent estimates.

    f_c   ~ N(mu, tau)              population of cities, partial pooling
    SBI_c ~ N(rho . f_c, s_c)       the inference attenuates the true fraction
    lit_c ~ N(f_c, w_c)             literature bracket as a soft observation

Fitted on Xichang, Kathmandu and Medellín; **Kandy is held out of the fit**, so it never
informs the correction applied to it.

| quantity | result |
|---|---|
| SBI attenuation | **rho = 0.426 ± 0.066** — the inference recovers ~43% of the true fraction |
| **Kandy f** | **0.392, 90% CI [0.258, 0.525]** |
| shipped prior | 0.244 (0.20–0.28 by year) |
| raw SBI | 0.181 |

**Four independent routes now converge, and three of them were held out of this model:**

| line | value | used as input? |
|---|---|---|
| hierarchical estimate (this) | 0.392 [0.258, 0.525] | — |
| coherence floor, shipped anchor alone (F.17) | 0.410 | **no** — inside the CI |
| NBRO island network, wet season (F.14) | 0.446 | **no** — inside the CI |
| literature bracket | [0.15, 0.50] | soft |

**The shipped f = 0.244 is now positively refuted rather than merely "below a floor".** The
informal bias argument is confirmed and quantified: the SBI inference is attenuated by a
factor of about 0.43, which is why it looked low everywhere it could be checked.

**Caveats, and they are real.** Three fitting cities — this is the regime partial pooling
exists for, but the population parameters are weakly identified and the interval is
indicative. The literature bracket is an expert range treated as a normal likelihood, so its
tails are optimistic. `rho` is assumed common across cities; regime-varying attenuation is
not identifiable at n=3.

**What this does and does not change.** It does NOT resurrect any of the five rejected
background rebuilds: F.18 showed that a background built to deliver f ≈ 0.44 breaks the W2
seasonal ratio, and that remains true. What it changes is the STATUS of f — from a prior the
project distrusted to an estimate with an interval and four converging lines. The preprint
should carry this number, its interval, and the attenuation finding.

## F.22 — holiday natural experiments: a fifth, direct line on f, and the Sunday conflict resolves (2026-08-06)

`scripts/kandy_holiday_experiment.py`. A meteorology-controlled Sunday test had implied a
locally generated share of only 0.14-0.23, against four converging lines near 0.40 (F.21).
Sri Lanka supplies a better instrument: **Poya days**, monthly full-moon public holidays
that fall on a DIFFERENT WEEKDAY each month, so a holiday effect is identifiable while day
of week is held fixed — which the weekend test cannot do. Transboundary transport is
indifferent to Sri Lankan holidays, so any drop is local by construction.

Residuals are taken against (month × hour × ventilation-quintile) cell means; effects are
measured against ordinary working days. Poya dates are astronomical full moons in local
time (`ephem`); a gazette mismatch of one day dilutes rather than biases.

| instrument | n hours | effect | % of mean | p |
|---|---|---|---|---|
| Sunday | 2,517 | −1.077 | **−7.8%** | 4.2e-08 |
| **Poya (lunar public holiday)** | 603 | −1.626 | **−11.7%** | 1.7e-05 |
| Poya, *within* day-of-week | 558 | −1.422 | −10.3% | — |
| other fixed public holidays | 198 | −2.167 | **−15.6%** | 1.5e-03 |
| Sinhala/Tamil New Year (13–14 Apr) | 143 | +0.255 | +1.8% | 0.79 (null) |

**The ordering is the result.** Sunday (partial reduction) < Poya (full public holiday) <
other fixed holidays (full shutdown) is monotone in the degree of activity removed, which
is what a genuine local-activity signal must look like and what a confounder would not
produce.

**The apparent conflict was an artefact of using the weakest instrument.** Converting under
a 30–50% activity reduction:

| instrument | implied f |
|---|---|
| Sunday | 0.155 – 0.259 |
| Poya (within day-of-week) | 0.205 – 0.342 |
| Poya | 0.235 – 0.391 |
| other fixed public holidays | 0.313 – 0.521 |

The stronger instruments reach and overlap the four converging lines (hierarchical 0.392,
coherence floor 0.410, NBRO 0.446). **f ≈ 0.40 is now supported by a fifth line that
measures local activity directly**, and the earlier Sunday-based objection is withdrawn:
Sunday is a partial-activity day and understates the share.

**One unexplained anomaly, reported not explained away.** The Sinhala/Tamil New Year shows
**no effect at all** (+1.8%, p = 0.79) despite being the largest annual shutdown. Candidate
causes — April is the inter-monsoon transboundary peak, which may swamp the local signal;
large-scale holiday travel replaces commuting; celebratory burning offsets traffic — are
untested. n = 143 hours over few years is also thin. This is flagged as open.

**Standing caveats.** The effect sizes are assumption-free; the conversion to f is not, and
the 30–50% activity-drop assumption is unverified for Kandy and dominates the width. The
outcome is FECT point sensors, not the basin mean. Sources with no holiday cycle — domestic
cooking, waste burning, road dust — are invisible to this design and fall to the regional
side, so every figure here is a **lower bound** on the total local share.

## F.23 — the ~90% vehicular assumption, tested at last (2026-08-06)

The emission-timing profile e(t), the traffic-centrality emission surface, and hence the
shipped diurnal shape all rest on Kandy being roughly nine-tenths vehicular. That figure
came from an EDGAR sector prior and had **never been tested**. The holiday instrument
(F.22) tests it directly: if local emissions are vehicular, the holiday effect must
concentrate at rush hours; if they are cooking, waste burning or dust, it must be flat.

| window | mean holiday effect |
|---|---|
| rush (06–09, 17–20) | **−2.893 µg m⁻³** |
| off-peak (00–04, 11–14) | −0.789 µg m⁻³ |
| **ratio** | **3.67×** |

Hour by hour the effect peaks at **07:00 (−3.38)** and across **17:00–20:00 (−3.35, −3.26,
−3.42, −4.34)**, and is indistinguishable from zero at 00:00 (+0.10). **The assumption is
corroborated**: the local, activity-responsive component of Kandy's PM2.5 is strongly
bimodal and rush-hour timed, which is what a vehicle-dominated local source must look like
and what a 7-day-cycle source such as domestic cooking cannot.

Two consequences. First, e(t) moves from *imposed prior* to *prior with local observational
support*, which upgrades its claim tier. Second, a refinement is now visible: the observed
evening peak is **larger than the morning peak and later than e(t) places it** (maximum at
20:00 rather than 18:00). Adjusting e(t)'s evening lobe is cheap and is the one concrete
improvement this test identifies.

Caveats as F.22: FECT point sensors rather than the basin mean; the control is
month × hour × ventilation quintile rather than a full meteorological model; and sources
with no holiday cycle remain invisible, so this bounds the *timing* of the local component
without bounding its total magnitude.

## F.24 — does the anchor choice flatter the transfer validation? Partly, and not where expected (2026-08-06)

`scripts/anchor_choice_sensitivity.py`. Every headline transfer number comes from running
the model at a "two-sensor budget matching Kandy's scarcity", but the two anchors are not
drawn at random — the rule picks the **dirtiest and cleanest well-sampled stations**, with
full knowledge of every station's mean. Kandy's two sensors are simply wherever FECT put
them. If the extremal choice outperforms an arbitrary pair, the panel flatters Kandy.

Tested at Medellín (16 well-sampled stations, 2023, clean temporal split): the shipped
extremal pair against 30 random pairs, each scored on the stations it is not using.

| metric | shipped | random median | random p10–p90 | shipped beats |
|---|---|---|---|---|
| RMSE | 6.240 | 5.909 | 5.504–6.235 | **10%** |
| abs. level bias | 14.42% | 9.06% | 0.95–16.68% | **23%** |
| **seasonal r** | **0.970** | 0.960 | 0.944–0.968 | **97%** |
| diurnal r | 0.967 | 0.960 | 0.872–0.980 | 60% |
| hourly r | 0.588 | 0.588 | 0.549–0.608 | 47% |

**Two opposite effects, which an average across metrics would hide** — and the first
version of this script did exactly that, reporting a meaningless "47%, representative".

**Level and RMSE are PENALISED, not flattered.** The extremal pair is worse than 77–90% of
random pairs. The reason is a genuine estimator property: averaging the two extremes of a
skewed station distribution is a **biased estimator of the network mean**, whereas a random
pair is closer to an unbiased sample of it. **The panel's level claim is therefore
conservative rather than optimistic** — the opposite of the concern.

**Seasonal shape IS flattered**, at the 97th percentile. An arbitrary two-sensor city
should expect **seasonal r ≈ 0.960 (p10 0.944)** rather than the ~0.97 the extremal pair
achieves. The margin is about **+0.01**, so it does not overturn the seasonal claim, but the
scorecard's seasonal figures should be read as the favourable end of the achievable range,
and that qualification belongs in the paper.

**Scope.** Only the temporal anchor depends on sensor choice; `P_local` never sees a sensor,
so spatial rank is untouched. Absolute values here are not comparable to the scorecard
(clean temporal split, no amplitude sharpening, no full field build) — only the POSITION of
the shipped pair within the random distribution is meaningful. One city, 30 pairs; repeating
at Kathmandu (45 stations) would strengthen it.

## F.25 — the shipped interval, coverage-tested for the first time; and a pre-registered prediction (2026-08-06)

`scripts/kandy_interval_coverage.py`. Three coverage numbers circulate in this project and
refer to different objects: 0.865 (Stage A v3 LOMO, the hourly *anchor*), 0.707 (the
*sensorless* daily anchor, the basis for the forecast's 1.35× widening), and the coverage
of the interval the webapp and paper actually **ship** — which had never been computed.

Measured at the only place Kandy has observations, the two FECT sensor pixels (19,585
matched hours, 2019–2026):

| | coverage |
|---|---|
| **shipped 90% interval, as displayed** | **72.4%** |
| anchored tier 2019–2023 | 71.6% |
| extension tier 2024+ | 76.9% |
| by season | DJF 77.3 · MAM 81.7 · **JJA 61.7** · SON 65.4 |

That looks damning, and the first reading was that the intervals are too narrow. **They are
not.** The failure is almost entirely one-sided — observations fall *below* the lower bound
in 25.7% of hours and above the upper bound in only 1.9% — with a model-minus-observation
median of **+5.85 µg m⁻³ (+43%)**. That is a CENTRING offset, not a width problem, and it is
the documented area-versus-point geometry: a 1 km pixel mean sits above a point sensor
inside it, which is the same effect that makes the KOALA figure a valley-floor value rather
than a basin mean (gotcha #51), and which the residual-stage `b_FECT` constants (−9.105,
−13.749) already encode.

**Removing each sensor's own median offset restores nominal coverage:**

| sensor | offset | coverage after offset removal |
|---|---|---|
| Akurana (12451) | +5.16 | 87.2% |
| Hantana TR4 (33495) | +6.38 | 97.4% |
| **pooled** | | **91.5%** (nominal 90%) |

**The interval width is correct; the interval is not centred for a point comparison.** Both
statements should be made, because only stating the first would be misleading and only
stating the second would be alarming.

### A pre-registered prediction, and the reason it matters
The project's highest-value pending action is obtaining a local measurement — the CEA
archive, NBRO "Kandy 1", or a mobile campaign. **When that arrives, a naive comparison of
the shipped field against it will show the model roughly 40% high, and will look like a
catastrophic failure.** It is not: it is the expected area-versus-point offset, of order
**+5 to +6 µg m⁻³ at a valley-floor or ridge site**, and it must be removed before any
coverage or bias statement is made. Recording this in advance turns a future false alarm
into a confirmation, and makes the prediction falsifiable: an offset far outside that range
would indicate a genuine level error.

**Caveats.** The comparison is in-sample — T(t) is trained on and sharpened to these
sensors (gotcha #68) — so 91.5% is an optimistic bound on width calibration, not a
validation. Offsets are each sensor's own median, which is also in-sample. Two sensors,
one of them (Akurana) 0.93 km from its nearest pixel and outside the model's bounding box.
The seasonal pattern (JJA worst at 61.7%) is consistent with the wet-season high bias
already seen from three other directions (F.14, F.17, F.22) and is not explained away here.

---

## F.26 — spatial rank: bootstrap intervals, and the panel splits in two

`scripts/spatial_rho_bootstrap.py` → `results/figures/multicity/spatial_rho_bootstrap.csv`.
The scorecard reported Spearman ρ from 0.78 down to −0.06 with **no intervals**, and the
preprint built a substantive ordering on those differences. Station-resampled bootstrap
(10,000 draws) + permutation test:

| city | n_ranked | ρ | 90% CI | p |
|---|---:|---:|---|---:|
| Medellín | 16 | 0.78 | [0.49, 0.93] | 0.0006 |
| Tai'an | 11 | 0.68 | [0.16, 0.97] | 0.023 |
| Bogotá | 17 | 0.67 | [0.35, 0.87] | 0.003 |
| Baoji | 16 | 0.59 | [0.12, 0.91] | 0.020 |
| Kathmandu | 38 | 0.39 | [0.10, 0.64] | 0.016 |
| Yichang | 10 | 0.13 | [−0.63, 0.75] | 0.73 |
| Bazhong | 9 | 0.10 | [−0.58, 0.70] | 0.81 |
| Xichang | 9 | 0.07 | [−0.68, 0.94] | 0.87 |
| Chiang Mai | 11 | −0.06 | [−0.62, 0.47] | 0.86 |
| Chandigarh | **2** | — | — | not estimable |

- **The finding is bimodality, not an ordering: 5 of 9 estimable cities are resolvable,
  4 are indistinguishable from zero** (p > 0.7, intervals spanning nearly the whole range).
  Never again interpret the rank order among Yichang/Bazhong/Xichang/ChiangMai.
- **🔴 A REPORTING DEFECT FOUND: `n` in the scorecard is the HELD-OUT count, but ρ is
  computed on the subset falling inside the modelled domain**, and they differ a lot —
  Chiang Mai 31 → **11**, Medellín 22 → **16**, Bogotá 20 → **17**, Chandigarh 4 → **2**.
  The paper printed the larger number beside the spatial column. Both are now reported.
- Chandigarh's n_ranked = 2 independently confirms "not estimable" (gotcha #69).

## F.27 — the visibility corroboration IS independent (tested, not asserted)

`scripts/visibility_partial_correlation.py` → `decomp/visibility_partial_correlation.{csv,json}`.
The preprint called VCBI visibility "a fully independent check" because the variable is not
a model input. **That reasoning is incomplete**: visibility is driven by humidity and rain,
and ERA5 humidity and rain ARE model drivers, so the raw r = −0.46 could be a shared cause.
Tested by partialling out humidity (from the same METAR) and rain + BLH (from **the model's
own ERA5 drivers** — the conservative choice, since it removes exactly the variance the
model consumes):

| control | r | p |
|---|---:|---:|
| none (raw) | −0.456 | 5e-20 |
| station RH | −0.515 | 9e-24 |
| RH + ERA5 rain | −0.508 | 4e-18 |
| RH + rain + BLH + T | −0.448 | 7e-14 (n=257) |

- **SURVIVES, and strengthens slightly.** Context: visibility↔RH r = −0.40 while model
  PM↔RH r = −0.07, so the two are not sharing that pathway.
- ⚠ **VCBI reports NO precipitation** in the ASOS archive (same defect as SKMD, gotcha #60),
  so a METAR-only rain control is vacuous — the ERA5 substitution is not optional.

## F.28 — two claims cut down to size: embedding power, and the Yichang "regime boundary"

`scripts/reviewer_response_stats.py` → `results/figures/multicity/reviewer_response_stats.json`.
- **The AlphaEarth null is underpowered and the preprint over-claimed it.** Minimum
  detectable partial ρ at 80% power: **0.65** (Medellín n=17), **0.82** (ChiMai n=10),
  **0.96** (KTM n=6). The test excludes only a LARGE independent embedding signal. It was
  described as "most directly" supporting the information ceiling; it cannot carry that.
  **The five "independent lines" are honestly three** — two pairs were restatements.
- **No selection-time descriptor predicts the Yichang failure.** Its emission mix is
  *identical* to Tai'an's and Bazhong's (0.45/0.55/0.00) and its climate/emission/magnitude
  scores sit inside the passing range; only topographic similarity falls marginally outside
  (0.63 vs [0.66, 0.74]) — and that threshold would also flag **Medellín (0.65), the
  panel's best city**. ⇒ **the applicability map is DESCRIPTIVE on the diurnal axis, not
  predictive.** A screen built now would be post hoc; deliberately not done.
- **Level bias is systematic, not symmetric:** median **+7.6%**, median |bias| 7.6%,
  IQR [+2.5, +12.1]%, 7/10 within ±10%, and only Baoji (−4%) below observed. "−4% to +30%"
  is a range, not a summary; the model runs high nearly everywhere, and that belongs in the
  health caveat.

---

## F.29 — W10: the emission clock e(t) is FITTED, not assumed (evening lobe)

`scripts/kandy_emission_clock_fit.py` → `decomp/kandy_emission_clock_fit.{csv,json}`;
implemented in `src/stage1_satml/decomp/emission_profile.py` behind `EVENING_FIT`.

A public holiday removes local activity and leaves transboundary transport untouched, so
the holiday-minus-working-day difference **at hour h** estimates the local emission clock
at hour h. Met and season are controlled by differencing against (month × hour ×
ventilation-quintile) cells, so the comparison is *within* hour-of-day and cannot
manufacture a diurnal shape. 971 treated sensor-hours, 2018–2025.

| quantity | EDGAR prior | measured (bootstrap 90% CI) | verdict |
|---|---|---|---|
| morning peak hour | 08:00 | 08:00 | **prior CONFIRMED** |
| evening peak hour | 17:00 | 19:00 [17, 21] | shifted later |
| evening/morning ratio | 0.97 | 2.14 [1.17, 4.35] | **prior REJECTED** (CI excludes it) |

- The prior said morning ≈ evening; **the data say the evening lobe is roughly twice the
  morning one.** The CI excludes the prior value, so this is not merely uncertainty.
- **Correction is deliberately partial:** evening lobe only, +1 h shift and ×1.479 gain,
  **shrunk toward the prior** (w = 0.40) in proportion to the CI width, because ~40 treated
  hours per bin is thin. Morning lobe, night floor and overall shape stay EDGAR.
  Agreement with the measured clock rises **r = 0.49 → 0.755**.
- **e(t) moves from an imposed prior to a prior with a local observational correction.**
- ⚠ Every holiday figure is a **lower bound** on local emission: sources with no holiday
  cycle (cooking, waste burning, road dust) are invisible to the instrument.
- ⚠ Implementation trap found and fixed: shifting the lobe with `np.roll` **wraps** the
  tail back onto the window start and punches a hole at 14:00. The shift is in *time*, not
  a rotation — use index clamping.

**Rebuild + propagation.** `build_overlay_predictions` → `build_spatial_uq` →
`build_additive_field_v2` → `_v3` → `webapp_export`. G1 T-lock **exact (Δ 0.000)** every
year; exporter **QA PASS at 0.0017 µg/m³** (tol 0.25); wind parity 0.0005 m/s.

**🔴 ONE CONSEQUENCE NEEDING A DECISION.** The locked additive_v2 annual means move in the
third decimal: **19.750 → 19.752 · 19.092 → 19.092 · 17.077 → 17.079 · 18.754 → 18.755 ·
21.036 → 21.038** (max **+0.002 µg/m³**, 0.01%). This is 100× below the QA tolerance and
far below the precision at which any number is published (the paper quotes 19.8 … 21.0),
and no exposure, burden or figure changes at quoted precision. But the standing rule is
that the **locked 2019–2023 headline is untouched**, and this touches it. Either the rule
is relaxed for a change of this size, or `EVENING_FIT = False` restores the previous
profile exactly. **Recorded rather than absorbed silently.**

---

## F.30 — W7: the ventilated-hour floor eps0 does NOT transfer (and the relative form is the worse of the two)

`scripts/eps_floor_hierarchical.py` → `decomp/eps_floor_hierarchical.json`, on the per-city
slopes `flat_hour_residual_fit.py` already produced.

`additive_v3`'s floor was fitted at **one** city and carried to Kandy in **relative** form
(a fraction of the city's own mean accumulation amplitude), because that seemed the more
physical normalisation — never because it was tested. With three cities it is testable.

| city | own eps0 (µg/m³) | mean accumulation | relative | Spearman ρ | n |
|---|---:|---:|---:|---:|---:|
| Medellín | 5.65 | 14.20 | 0.398 | 0.31 | 1,751 |
| Kathmandu | 0.93 | 29.40 | 0.032 | **0.03** | 4,429 |
| Chiang Mai | 16.68 | 12.77 | 1.306 | 0.21 | 14,016 |

Hierarchical fit (same machinery as F.21; per-city SE from the slope t-statistic implied by
ρ and n, so a city whose flat-hour structure is not emission-shaped is shrunk hard):

| form | population µ | between-city τ | τ / median within-city SE | max/min |
|---|---:|---:|---:|---:|
| absolute | 7.74 | 6.57 | **14** | 18× |
| relative | 0.577 | 0.534 | **18** | **41×** |

- **eps0 is NOT a transferable constant in either form.** Between-city variation dominates
  within-city uncertainty by more than an order of magnitude, so a value fitted at one city
  predicts another's only weakly.
- **🔴 The relative normalisation the shipped model uses is WORSE behaved than the absolute
  one** (41× spread vs 18×) — the opposite of the assumption that justified choosing it.
- **Kandy: shipped 2.573 vs pooled 3.73, 90% predictive [0.00, 9.40].** The shipped value is
  **inside** the interval, so it is not contradicted — but it is one draw from a wide
  distribution, not a determined quantity, and must be described that way.
- ⚠ Kathmandu's ρ = 0.03 means its slope is essentially **unidentified**: there is no
  emission-shaped structure in its flat hours to fit. Its 0.93 is noise, not an estimate,
  and the pooling treats it accordingly.

**No code change follows, and that is the point.** The floor's *safety* was never in
question: the no-degrade gates pass at all three cities, the form is mean-zero so T-lock
stays exact, and `EPS_FLOOR = 0` recovers `additive_v2` byte-identically. What changes is
the **claim tier** — the floor's magnitude at Kandy is a weakly-determined transfer, and the
paper should say so rather than presenting 2.573 as fitted. W7 closes as a measured
limitation, not a fix.

## F.31 — B(t) vs NBRO refreshed: the binding constraint is the SEASON, not the sample

Re-ran `kandy_background_nbro_check.py` with the NBRO log now at **90 days**
(2026-05-08 → 08-06), double the 44 in F.14. Overlap with the model is **unchanged at 44
days**, because the *model record* ends 2026-07-21 (ERA5-Land latency), not because the
observations are short. Every number reproduces exactly: modelled B = 8.73 sits between the
network P10 (5.35) and median (11.49), ratio 1.12 to P25, daily r ≈ +0.37, ordering
floor < median < mean holds, and B is 1.51× the ×1.35-corrected floor.

**Consequence for the plan:** extending the driver record would add ~11 days of *wet-season*
overlap and cannot change the conclusion. The gate that matters is **DJF**, when the
transboundary background dominates and no external check exists at all. From **December
2026** this script becomes decisive; before then, more days are not more information.

---

## F.32 — 🔴 the spatial rank statistic is UNSTABLE to an undocumented sampling convention

`scripts/spatial_pairing_diagnostic.py` → `results/figures/multicity/spatial_pairing_diagnostic.json`.

The published spatial column averages modelled values over all modelled hours and observed
values over all observed hours **separately**. Averaging both over the *same* hours instead
(an inner join on `(hour, station)`) changes the answer by **0.404 on average and 0.882 at
worst**, in **both directions**.

| city | published | hour-matched | shift |
|---|---:|---:|---:|
| Chiang Mai | −0.06 | +0.82 | **+0.88** |
| Yichang | +0.13 | +0.95 | +0.82 |
| Xichang | +0.07 | +0.75 | +0.68 |
| Kathmandu | +0.39 | +0.93 | +0.54 |
| Bazhong | +0.10 | −0.22 | **−0.32** |
| Medellín | +0.78 | +0.78 | −0.00 |
| Bogotá | +0.67 | +0.63 | −0.04 |

**Verified, not assumed.** The unpaired route reproduces the published scorecard to
**0.000** on the same stations, years and domain filter, so the cause is **isolated to
hour-matching alone**; and the merge is strictly one-to-one (`any_duplicate_keys: false`),
so no join defect inflates it.

**Mechanism, supported but not established.** The two cities with the most *even* station
coverage move least (Medellín CV 0.30 → −0.003; Bogotá CV 0.34 → −0.039) while the most
uneven move most (Kathmandu CV 1.15 → +0.54; Bazhong CV 1.01 → −0.32). Uneven reporting
periods let a station's observed mean encode **when** it reported rather than where it is.

**⚠ Neither statistic is trustworthy.** Unpaired lets sampling periods contaminate the
observed means; **paired hands every station the temporal weighting of its own
observations**, so a model with strong temporal skill and *zero* spatial skill would still
score well — and this model's seasonal *r* is 0.94–1.00.

**Consequence: F.26's bootstrap intervals understate the true uncertainty**, because they
resample stations while holding the convention fixed. The paper's central spatial result
rests on a measurement choice nobody documented.

## F.33 — the anomaly estimator, and why its favourable result was NOT adopted

`scripts/spatial_common_hours_test.py`, pre-registered in
`docs/prereg_common_hours_spatial_2026-08-07.md` **with the author's prior published in
advance** (that the corrected number would come out *lower*).

E1 removes each hour's network mean from both series **within that hour**, so season,
diurnal cycle, episodes and the entire temporal skill of the anchor are differenced away
before any station mean is taken.

| pooled | published | hour-matched | **E1 anomaly** |
|---|---:|---:|---:|
| spatial rank | +0.372 | +0.696 | **+0.621** |

| gate | outcome |
|---|---|
| C1 validity (E1 vs common-hours) | **FAIL — unevaluable**: the 80% quorum is reachable at only 3 of 9 cities. Where computable, agreement was **0.011**, sign 3/3 |
| C2 E1 < paired − 0.10 | **FAIL** (+0.621 vs +0.696) — **the author's contamination hypothesis is refuted at pooled level** |
| C3 permutation control | **PASS** (null centred +0.001; E1 above null p95 +0.520) |
| C4 branch | 8 of 9 ≥ 0.40 → "revise upward" |
| C5 analogues | Chiang Mai **+0.22**, Kathmandu **+0.43** — the two most Kandy-like cities are the panel's weakest |

**NOT ADOPTED, for two reasons.** The registered validity gate did not pass, and rewriting
a rule after seeing a result one likes is the exact behaviour this project criticised in
its own manuscript (the Yichang screen). More substantively, **the permutation null's p95
is +0.520**: at 4–17 stations a rank of 0.5 arises by chance easily, so "8 of 9 above 0.40"
is arithmetic, not significance — per-city p-values were never registered.

**The author's prior was WRONG** (E1 landed well *above* the published values, not below)
and is recorded as such. Per-city significance and a sparse-network estimator are
registered in `docs/prereg_spatial_significance_2026-08-07.md`; C1's design error — a gate
unreachable on the coverage this panel has — is the lesson applied there.

**Standing consequence either way:** three defensible estimators give +0.372, +0.696 and
+0.621 on identical data. That instability is now a reportable limitation of the spatial
claim, independent of which value is eventually adopted.

---

## F.34 — ✅ the spatial estimator is FIXED and VALIDATED; the claim stands, restated

`scripts/spatial_significance_test.py`, pre-registered in
`docs/prereg_spatial_significance_2026-08-07.md` (prior published in advance: *middle
branch expected, Chiang Mai expected to fail significance* — **both correct**).

| city | E1 ρ | p | null p95 | E1 τ | **E3 τ** | pairs | n |
|---|---:|---:|---:|---:|---:|---:|---:|
| Baoji | **+0.83** | 0.000 | +0.43 | +0.67 | +0.67 | 55 | 16 |
| Bogotá | **+0.80** | 0.000 | +0.41 | +0.63 | +0.58 | 134 | 17 |
| Xichang | **+0.78** | 0.016 | +0.58 | +0.67 | +0.73 | 15 | 9 |
| Tai'an | **+0.72** | 0.016 | +0.52 | +0.56 | +0.57 | 23 | 11 |
| Medellín | **+0.66** | 0.007 | +0.43 | +0.50 | +0.56 | 119 | 16 |
| Yichang | +0.60 | 0.080 | +0.55 | +0.47 | +0.52 | 21 | 10 |
| Bazhong | +0.54 | 0.308 | +0.77 | +0.33 | +0.17 | 12 | 6 |
| Kathmandu | **+0.43** | 0.007 | +0.27 | +0.33 | +0.29 | 675 | 38 |
| Chiang Mai | +0.22 | 0.512 | +0.53 | +0.16 | +0.23 | 47 | 11 |
| Chandigarh | not estimable (<4 ranked stations) | | | | | | |

| gate | outcome |
|---|---|
| **D2 validity** — E3 vs E1_τ | **PASS**, and emphatically: pooled \|d\| = **0.002**, sign **9/9** |
| **D3** small-n inflation | **PASS**: r(E1, n) = **−0.175** — if anything *negative*, so skill is not an artefact of network size |
| D1 significant at p<0.05 | **6 of 9** |
| **D4 decision** | **6 of 9** significant *and* ≥0.40 → **middle branch: the claim STANDS, restated on a corrected estimator** |
| D5 analogues | Chiang Mai **+0.22, p = 0.51 (not significant)** · Kathmandu +0.43, p = 0.007 |

- **The estimator is now sound.** Two constructions that remove the temporal confound by
  different routes — per-hour network-mean removal, and pairwise concordance on co-observed
  hours only — agree to **0.002** across all nine cities. E3 needs no global quorum, which
  is precisely the design error that made C1 unevaluable (F.33) and is not repeated.
- **The headline claim does not change: partial and regime-bounded.** What changes is that
  it now rests on a statistic that cannot launder temporal skill, with per-city
  significance attached. The tally moves from *4 of 9 clearing the 0.40 gate* to
  **6 of 9 significant and above 0.40**.
- **Bazhong (+0.54, p=0.31) and Yichang (+0.60, p=0.08) are NOT significant** despite
  respectable ρ — small networks (n=6, n=10) with null p95 of +0.77 and +0.55. Reporting ρ
  without its own null would have overstated both.
- **🔴 The Kandy-relevant reading is unchanged or slightly worse.** Kandy's closest
  climatic analogue, Chiang Mai, is **not significant**; Kathmandu is significant but the
  weakest of the six. The cities most like Kandy remain the ones where the spatial pattern
  is least recoverable, and that is the line the transfer argument depends on.

**ACTION — the paper's spatial column should be replaced** by E1 with per-city p-values,
the tally restated as 6 of 9, and the sampling instability of F.32 disclosed as a
limitation. The qualitative conclusion the manuscript already draws survives intact.

---

## F.35 — 🔴 the fuel crisis has the WRONG SIGN: a shipped assumption is contradicted

`scripts/kandy_activity_shocks.py`, pre-registered in
`docs/prereg_activity_shocks_2026-08-07.md` (prior published: S1–S3 expected to hold, S4
least confident). Same estimator as F.22 — residuals against (month × hour × ventilation)
cells, ordinary working days only, controls are the **same calendar weeks in 2019 and 2023**.

| shock | n | effect | implied f | p |
|---|---:|---:|---|---:|
| COVID lockdown (2020-03-20 → 05-11) | 911 | **−57.8%** | 0.72–0.96 | <1e-4 |
| Fuel crisis, peak (2022-03 → 09) | 294 | **+18.0%** | — | 0.001 |
| Fuel crisis, full (2021-11 → 2022-09) | 522 | **+34.6%** | — | <1e-4 |

- **S1 PASS.** The lockdown effect (−57.8%) dwarfs the fixed-holiday effect (−15.6%),
  which is what must happen if the holiday instrument measures local activity.
  **This retrospectively supports F.22.**
- **S4 FAIL, as registered in advance.** Implied f of 0.72–0.96 is far above the converging
  band [0.26, 0.53]. The registered caveat fires: in 2020 lockdowns across India suppressed
  the **transboundary** source too, so this is not a clean local experiment. **Upper bound
  only; it says little about f.**
- **🔴 S2 FAIL, and this is the finding. The fuel crisis has the OPPOSITE SIGN.**
  Concentrations were **higher** during severe fuel scarcity, not lower. The mechanism is
  fuel **substitution**, not activity reduction: Sri Lanka's 2022 crisis brought daily
  multi-hour power cuts (diesel generators) and cooking-fuel scarcity (biomass and waste
  burning). Less traffic, more dirty combustion — and the second dominated.
- **CONSEQUENCE FOR A SHIPPED QUANTITY.** `FRAC_LOCAL_YEAR` hand-lowers f for **2021
  (0.21)** and **2022 (0.20)** on the reasoning that the fuel crisis cut local emissions,
  and the manuscript defends those values as "reasoned rather than fitted". **The data
  contradict the reasoning for those two years** — local emissions plausibly *rose*. The
  2020 lowering (0.25) is untouched by this and remains defensible.
- ⚠ **MY OWN GATE ERROR, again.** S3 compared |Sunday| < |fuel| < |lockdown| on
  **magnitudes without checking sign**, so a *positive* fuel effect satisfied an ordering
  test meant to require a negative one. It printed PASS; it is **void**, and reported as
  failed on inspection. Same class as the A2 error (F.33 arc) — **a directional gate must
  test direction.**
- **Bounds:** n = 294 on the peak window; the cell control removes meteorology and season
  but **not** year-to-year changes in the regional background, so part of the +18% could be
  a dirtier 2022 inflow rather than local substitution.

**Net:** 2 of 4 predictions met. The holiday line of evidence for f **survives and is
strengthened** by S1; the fuel-crisis rationale in `FRAC_LOCAL_YEAR` **does not survive**
and should be withdrawn from the manuscript's defence of the year-to-year variation.

---

## F.36 — Test B re-run on the corrected estimator: 2/3, and the gate that mattered FAILED

`scripts/zone_contrast_corrected.py`. Test B (zone contrast on terciles of the traffic
emission surface) passed **3/3** on hour-matched means. Those means are contaminated
(F.32–F.34), so the test was re-run on per-hour network-mean-removed anomalies. **Gates
unchanged** — only the contaminated input was replaced.

| city | obs Δ | model Δ | sign |
|---|---:|---:|---|
| Bogotá | +7.20 | +2.78 | agree |
| Baoji | +6.50 | +5.99 | agree |
| Xichang | +3.18 | +2.73 | agree |
| Bazhong | +2.93 | +0.69 | agree |
| Tai'an | +1.95 | +0.49 | agree |
| Medellín | +1.49 | +1.39 | agree |
| Kathmandu | +1.21 | +4.54 | agree |
| Yichang | +0.97 | −0.13 | **disagree** |
| Chiang Mai | −0.17 | −0.08 | agree |

| gate | result |
|---|---|
| B1 slope > 0, CI excludes 0 | **PASS** — +0.720 [+0.070, +1.591] |
| B2 sign agreement ≥ 7 of 9 | **PASS** — 8 of 9 |
| **B3 recovers ≥ 2 station-null cities** | **FAIL** — only Bazhong |

- **B3 was the point of the test**, and it failed. The motivation for reporting zones was
  that aggregation might recover structure where per-station ranking finds none. It does
  not: of the three cities not significant under the corrected estimator, Bazhong recovers,
  **Chiang Mai's contrast is negligible (|Δ_obs| = 0.17)** and **Yichang disagrees in sign**.
- **What survives is real but redundant.** Zone contrast is genuine (B1, B2) — but it adds
  no information where the station rank is already absent, so it is a coarser restatement of
  the same signal, not a rescue. **It must not be presented as a validated replacement for
  the station rank**, and the paper's spatial claim stays as F.34 left it.
- B1's interval is wide and its lower bound is barely positive (+0.07); the slope of 0.72
  again indicates the model's zone contrast is **under-dispersed by roughly a third**,
  consistent with the amplitude deficit found independently at Medellín.
- **Prior scored:** I predicted a lower slope (wrong — +0.643 → +0.720), sign agreement
  below 9/9 (right — 8/9), B1 surviving (right) and B2 marginal (wrong — it passed cleanly).
  Two of four elements correct.

**Consequence:** the "measure at a coarser resolution" idea is closed. Combined with Test A's
falsification (pooled stagnant−ventilated gap −0.001), **neither re-measurement route
rescues spatial skill at the cities that lack it.** The ceiling survives both attempts to
argue it away, which is a stronger statement of it than before they were tried.

---

## F.37 — 🔴🔴 THE EXTENSION TIER (2024–2026) CANNOT REPRESENT THE EPISODE REGIME

`scripts/extension_tier_audit.py` → `decomp/extension_tier_audit.{csv,json}`.
Triggered by a user report of "physically implausible" estimates after 2023. **The report
is correct, the defect is structural, and it had never been tested for.**

**What is fine.** Annual means, monthly means (within ±12% of the locked climatology, with
the seasonal shape intact), diurnal swing (ratio 0.99 to locked), diurnal phase (peak 07,
trough 14), background ratio and accumulation fraction. On every *aggregate* diagnostic the
extension tier looks healthy — which is why this survived a year of review.

**What is broken: the tail.**

| threshold | locked (hours/yr) | extension (hours/yr) | ratio |
|---|---:|---:|---:|
| > 35 µg/m³ (WHO IT-1) | 955 | 635 | 0.66 |
| > 45 | 310 | 108 | **0.35** |
| > 55 | 84.8 | **0.5** | **0.01** |
| > 65 | 21.8 | **0** | **0.00** |
| > 75 | 6.0 | **0** | **0.00** |

The extension T maxes at **56.5 µg/m³ across all three years** (2024 56.5 · 2025 54.8 ·
2026 56.0) — a ceiling at the **99.2nd percentile of the locked distribution**. Roughly
**69 hours per year that the locked years do produce are unrepresentable**. Three
consecutive years capping within 1.7 µg/m³ of each other is the signature of a structural
ceiling, not of weather.

**Root cause, confirmed in the code.** `sharpen_to_locked()` in
`kandy_driver_tier_build.py` corrects the GBM's regression-to-the-mean by multiplicative
(hour-of-day) and (month) **climatological** factors. Its own docstring states the limit
plainly: *"Phase and synoptic variability are untouched."* The synoptic scale — which is
exactly where episodes live — was never corrected. Three compounding mechanisms:
1. a quantile GBM predicts **leaf averages**, which shrinks the tail at every timescale;
2. tree ensembles **cannot extrapolate** beyond training targets, so the locked maximum is
   a hard ceiling and the achieved ceiling sits well below even that;
3. the tier is **lag-free**, removing the persistence by which multi-day episodes build.

**Secondary defect (audit check E).** Mean 90% interval width is **27.3 µg/m³ in the
extension against 29.4 in the locked years** — *narrower* on the tier that is *more*
uncertain. The `infl` coverage inflation is fitted on the locked period and the q05/q95
heads are damped by the same GBM, so the interval neither widens for extrapolation nor
compensates for the damped centre.

**Tertiary (2026 only).** 2026 is built **ERA5-ONLY**: no GEOS-CF chemistry prior and
**no boundary-layer height**. BLH is the primary driver of stagnation, so 2026 has no direct
information about the mechanism that produces episodes. The fallback was validated on level,
monthly *r* (0.996) and hourly *r* (0.807) — **never on the tail**, the same blind spot.

**Also: 2026 is a PARTIAL year** (January–July, 4,825 h). Its record mean of 20.68 must not
be compared with a full-year mean; on the common Jan–Jul window the locked years average
20.97, so 2026 is unremarkable rather than high.

**CONSEQUENCE.** Anything the extension tier says about **episodes, exceedance hours, or
health burden after 2023 is wrong and wrong in a specific direction — too clean.** A user
browsing 2024–2026 in the explorer would reasonably conclude Kandy stopped having haze
events. Aggregate/annual statements from the tier remain defensible.

**RECOMMENDED FIX (not yet implemented).** Quantile delta mapping: map the extension T's
empirical distribution onto the locked distribution per month, which restores the tail while
preserving the GBM's ranking of which hours are dirty. It is the standard tool for exactly
this bias and can be **validated by holding out a locked year**. It fixes the *distribution*,
not necessarily event *timing*, and that distinction must be stated. Until then the tier
should be labelled **"climatological — does not resolve episodes"** wherever it is shown.

---

## F.38 — the nocturnal hotspots and flat daytime: what is real, and what is a hand-set constant

User report: "midnight high pollution ... daytime pollution very low." Investigated at three
levels. **Two of the three findings exonerate the model; the third does not.**

**1. The basin-mean diurnal shape is CORRECT — verified against observation.** Normalised
against the FECT record (2019–2023), model and observed agree to <0.07 at every hour:

| | night 00–04 | midday 12–15 | night/midday |
|---|---:|---:|---:|
| observed | 0.865 | 0.756 | **1.145** |
| model | 0.847 | 0.763 | **1.110** |

**Kandy's nights genuinely are dirtier than its middays**, and the model is if anything
slightly *flatter* at night than the measurements. ⚠ **This refutes gotcha #54**, which
states deep-night 00–05 is "≈ the daily MINIMUM". It is not: the observed minimum is at
14:00 (0.725) and deep night sits ~15% above it. **Gotcha #54 must be corrected.**

**2. Daytime flatness is largely real.** The transport amplitude
`a(t)=clip(e(t)·18/(wind·BLH), 0, 0.5)` has a median of **0.007–0.013 at 10:00–15:00** —
essentially zero — so midday fields are near-uniform at the basin mean. Deep convective
mixing genuinely homogenises a basin this size; the `additive_v3` ε-floor exists precisely
because *perfectly* flat was wrong, and midday max/min is now 1.13 rather than 1.00.

**3. 🔴 The extreme hourly contrasts are set by a HAND-CHOSEN CONSTANT, not by physics.**
Per-hour spatial statistics (2023) show maximum pixels reaching **100–203 µg/m³ on nights
and rush hours whose basin mean is only 20–30**, with max/min ratios of **3.5–4.7 at
06–07 and 18–23** against **1.13 at midday**. The cause is the cap:

| hours | % of hours where a(t) SATURATES at 0.5 | median raw a(t) |
|---|---:|---:|
| 06–07 | 8.9 – 12.7% | 0.09 – 0.10 |
| 18–21 | 8.1 – 15.6% | 0.09 – 0.12 |
| 10–15 | 0.0% | 0.007 – 0.013 |
| all | 3.6% | 0.031 |

On the ~4% of hours that saturate — calm, shallow boundary layer, rush-hour emissions — the
amplitude is **not determined by the meteorology at all**; it is pinned at the constant
`0.5`, which is roughly **10× the median** and was hand-set, never calibrated. **Those are
exactly the hours a user notices**, and their spatial amplitude has no empirical support.
This is `A_transport`, the layer the paper already ships as an unvalidated scenario — but
the paper quotes the *annual* core/edge contrast (1.20–1.25×) while the hourly maps reach
**4×**, and that gap is nowhere disclosed.

**⚠ Our own W10 change interacts with this.** The measured evening-lobe correction raised
e(t) at 20:00–23:00 by **+42%** (and lowered 00:00–04:00 by 17%), which raises the
late-evening amplitude further. The correction is evidence-based (F.29) and was already
shrunk toward the prior, so it stands — but it makes disclosure of the nocturnal amplitude
more pressing, not less.

**ACTIONS.** (a) correct gotcha #54; (b) disclose that hourly contrast reaches ~4× where the
annual figure is 1.2×, and that the cap is a prior; (c) consider deriving the cap from the
zone-contrast slope (F.36 measured the model under-dispersed at 0.72 on *annual* zone
contrast, which is the only empirical handle on amplitude the project has); (d) the ε-floor
and the cap are the two hand-set constants that shape every hourly map and neither is
calibrated.

---

## F.39 — ✅ the extension tail is CORRECTED and validated; disclosure added

`scripts/extension_tail_correction.py` (+ `extension_interval_widening`), fixing F.37.

**Method.** Not a naive remap of the extension distribution onto the locked one — that
would erase genuine interannual differences. Instead the estimator's **own damping
signature** is measured and inverted: leave-one-year-out over 2019–2023 gives out-of-sample
driver-GBM predictions for years where truth is known; per month, the gap between predicted
and true quantiles gives a multiplicative factor **indexed by quantile**; that factor is
applied to the extension years by the quantile each hour occupies within its own month. The
ranking of hours is untouched, so real year-to-year differences survive (2025 remains the
cleanest year).

**Validation — leave-one-year-out, fit on four, correct the fifth:**

| | raw | corrected | truth | corrected/truth |
|---|---:|---:|---:|---:|
| mean | 18.71 | 19.07 | 19.05 | **1.00** |
| p99 | 44.60 | 54.89 | 54.85 | **1.00** |
| max | 55.76 | 79.54 | 84.84 | 0.94 |
| hours > 55 | **1.8** | **88.2** | **84.8** | **1.04** |

Both gates pass (p99 within 10%, level within 5%). Applied:

| year | mean | p99 | max | h>55 |
|---|---|---|---|---|
| 2024 | 19.13 → 19.48 | 46.5 → 56.1 | 56.5 → **91.7** | 1 → **101** |
| 2025 | 17.72 → 18.09 | 44.9 → 54.9 | 54.8 → **75.3** | 0 → **88** |
| 2026 | 20.68 → 21.01 | 45.3 → 55.3 | 56.0 → **79.4** | 2 → **50** |

Interval widening applied in the same pass: extension mean 90% width **27.3 → 41–49 µg/m³**
against 28–30 locked, so the less-certain tier is now the wider one. **All five audit flags
cleared**; T-lock exact; exporter **QA PASS 0.0015**; 18 invariant tests pass.

**🔴 THE LIMITATION, and it must travel with the number.** This corrects the **marginal
distribution** of episodes, **not their timing**. Hourly correlation with truth is unchanged
by construction (0.836–0.890) — the correction cannot improve the GBM's ranking of which
hours are dirty. A specific hour in 2024–2026 is indicative of conditions, not a reading.
Weakest year is 2022 (corrected 101 vs 154 true hours >55; max 71.6 vs 102.8): it contained
an exceptional episode beyond the reach of a quantile correction.

⚠ **Process defect caught during the rebuild:** `kandy_extension_fields.py` defaults to
`--years 2024 2025`, so the first rebuild silently left **2026's field stale against its
corrected anchor** — the gotcha #65/#70 family again (a partial rebuild desyncs a consumer).
Verified fixed: 2026 basin now 21.01, matching its corrected T.

**Disclosure shipped**, not just recorded: the exporter's `tier_note` and the public method
page now state that the estimator under-produced episodes, that the correction fixes
frequency and not timing, and — separately — that the hourly spatial *sharpness* is set by an
uncalibrated bounded constant (F.38), so the annual ~1.2× contrast is the defensible figure
and a single dramatic hour is not.

---

## F.40 — the partition plan STOPS at step 1 (as registered) — but confirms the premise and adds a fourth line on f

`scripts/panel_reference_partition.py`, pre-registered in
`docs/prereg_partition_identification_2026-08-07.md`. The plan was to make the local fraction
an **estimated, time-varying** quantity, validated by transfer the way every other claim is.
Step 1 built the thing an estimator would be scored against: a reference partition at the
panel cities, using their dense networks and a leakage-free core/periphery split by traffic-
emission percentile, with an hourly Lenschow lower envelope across peripheral stations.

**Gate outcome: 3 of 10 cities pass; P4 required 5. THE PLAN STOPS.**

| gate | result |
|---|---|
| P1 periphery genuinely peripheral (sep ≥ 0.25) | **8 of 8** — separation 0.62–0.68 everywhere |
| P3 not a network-geometry artefact | **8 of 8** |
| **P2 reference physically ordered (≥95%)** | **3 of 8** — the binding failure |
| **P4 ≥5 cities pass** | **3 of 10 → FAIL** |

Passing: Kathmandu (98% ordered), Medellín (97%), Bogotá (99%). Failing on P2: Yichang (75%),
Chiang Mai (78%), Tai'an (86%), Bazhong (87%), Baoji (95%, just short). Not estimable:
Xichang (0 usable hours), Chandigarh (1 peripheral station).

**🔴 The most interesting result is WHY P2 fails, and it is not a detail.** P2 fails when the
peripheral 10th percentile *exceeds the network mean* — i.e. the periphery is not cleaner
than the core. That happens in **13–25% of hours at five cities with real, dense networks**.
This is the same pathology as Kandy's `B > T` in 28.5% of hours (F.17), which we have been
treating as an artefact of our own background construction. **It is not.** An
observation-based background, built from actual peripheral monitors, incurs it too.
Background/increment decomposition at *hourly* resolution appears to be intrinsically
ill-posed a fifth to a quarter of the time, whatever the background is built from.

Note the confound, which is why this is not stated more strongly: the passing cities are the
three with the largest peripheral groups (13, 6, 5 stations) and the failures cluster at 4.
With four peripheral stations a 10th percentile is a noisy statistic. So P2's failure is part
physics and part sampling, and this design cannot separate them.

**✅ The descriptive output — the reason step 1 was worth running anyway.**

| quantity | value |
|---|---|
| mean `f_ref` across passing cities | **0.398** |
| mean seasonal swing in `f` | **0.196** (median month_max/month_min **1.66×**) |
| mean diurnal swing in `f` | **0.170** |

- **The user's physical premise is CONFIRMED by measurement.** The partition moves by a
  factor of ~1.7 within a year and by 0.17 across the day. **A per-year constant is
  inadequate**, and that is now measured at real cities rather than argued.
- ~~**A FOURTH independent line lands on ~0.4.**~~ **⚠ WITHDRAWN — see F.41.** `f_ref = 0.398` was reported here as corroborating the ~0.4 estimates. The daily-resolution re-run gives **0.243** from the same method, same cities, same stations — differing only in averaging window. The reference is **resolution-dependent across nearly the whole disputed range**, so neither value may be used as evidence on the level. The claim should not have been made before its robustness was tested. The three genuinely independent lines (coherence floor, hierarchical fit, NBRO) are unaffected — none depends on this reference.

**What is NOT permitted from here.** Relaxing P4 to 3, or loosening the reference definition,
after seeing that exactly three cities passed, would be the post-hoc screening this project
criticised in its own review. Any follow-up — restricting to dense networks and accepting
N=3, or defining the reference at daily rather than hourly resolution — is a **new
pre-registration** with its prior published in advance, and must state that the earlier design
failed first.

**Prior scored:** I predicted P1–P4 would pass (**wrong** — P2 fails at 5 cities) and that
`f_ref` would vary roughly two-fold by regime (**right** — 1.66×).

---

## F.41 — the partition route CLOSES: both references fail, the coarse-CTM alternative fails, and the capability is now stated

### The daily reference also fails (`prereg_partition_daily_2026-08-07.md`)

Registered as a second attempt with **thresholds unchanged**, testing whether the hourly
failure (F.40) was sampling noise. **Q4: 4 of 10 pass, 5 required. As registered there is no
third attempt; the route is abandoned.**

| city | peri n | hourly ordered | daily ordered | Δ |
|---|---:|---:|---:|---:|
| Bogotá | 6 | 99% | 100% | +1 |
| Medellín | 5 | 97% | 100% | +3 |
| Baoji | 6 | 95% | **99%** | +4 |
| Kathmandu | 13 | 98% | 98% | +0 |
| Bazhong | 4 | 87% | 93% | +6 |
| Tai'an | 4 | 86% | 89% | +3 |
| Chiang Mai | 4 | 78% | 83% | +5 |
| Yichang | 4 | 75% | **75%** | **+0** |

**D1 — noise or physics? Mostly PHYSICS.** Sparse networks improved +4 points, dense +2, but
**every sparse city stayed below the gate** and Yichang did not move at all. The Lenschow
reference requires local sources concentrated in the core; where the dominant source is
**regional biomass smoke (Chiang Mai)** or **peri-urban industry (Yichang)**, the periphery is
not background — it is a source region. 🔴 **Chiang Mai, Kandy's closest analogue, fails at
both resolutions**, so even a passing panel would not have contained the cities that resemble
the target.

**🔴 The registered falsifier fired.** The prereg stated: *"If the daily mean f_ref moves far
from the 0.398 measured hourly, the reference is resolution-dependent and NEITHER version
should be trusted."* It moved to **0.243** — spanning nearly the whole disputed range, from
the shipped 0.244 to the ~0.4 the other lines support. **F.40's "fourth independent line" is
withdrawn** (corrected in place). What IS robust across both resolutions is the **shape**:
seasonal swing **1.66× hourly, 1.67× daily**.

**Prior scored:** Q2 improving (right, but insufficient), Q4 passing with 5–7 (**wrong**, 4),
D1 mostly noise (**wrong**, mostly physics).

### The coarse-CTM urban-increment alternative also fails, and instructively

The EMEP/GAINS/uEMEP family is the closest established analogue: a coarse CTM supplies the
regional background, a finer model the urban increment. GEOS-CF at 0.25° physically cannot
resolve a 15 km city, so its cell over Kandy *is* regional air. Tested over 16,090 hours:

| | mean | ratio to T | B < T | daily r |
|---|---:|---:|---:|---:|
| GEOS-CF raw | 46.3 | 2.35× | 15.7% | 0.445 |
| GEOS-CF × 0.536 | 24.9 | 1.26× | **39.9%** | 0.445 |

Implied `f` by month: **+0.18 (Feb) to −1.75 (Oct)**, annual mean **−0.61**. The background
exceeds the total 60% of the time. **Why it fails is the point:** EMEP's regional level is
trusted because it is validated against a continent of rural monitors; GEOS-CF's level at
Kandy is not, and our only scaling factor (0.536) was calibrated to match **total** observed
PM, not background. A total-calibrated number used as a background guarantees incoherence.
The method is sound; its critical ingredient — a trusted rural level — is precisely what
Kandy lacks. A remaining variant (learn GEOS-CF's *rural* bias at panel cities and transfer
it) is **not attempted**: the monsoon months are where the bias is worst and where transfer
is least likely to hold.

### ✅ CAPABILITY STATEMENT — what this project can and cannot claim about the split

- **CAN: the annual level, to roughly ±0.1.** Three independent lines converge — coherence
  floor **≥0.41**, hierarchical fit **0.392 [0.258, 0.525]**, NBRO instrument **0.446**. None
  depends on the failed reference. The shipped 0.244 is refuted.
- **CAN: the seasonal shape, qualitatively.** ~1.66× swing within a year, measured at panel
  cities and stable across resolution.
- **CANNOT: a validated time-varying f.** Not for want of an estimator — for want of anything
  credible to score one against. Two reference designs failed; the coarse-CTM route failed.
- **PROBABLY CANNOT AT ALL: an hourly split.** `B > T` in 28.5% of hours at Kandy was assumed
  to be our construction's defect. **It is not** — observation-based references at cities with
  real networks incur 13–25% hourly and 7–25% daily. Hourly background/increment decomposition
  appears close to ill-posed however the background is built. **This is a transferable finding
  worth publishing**, and it is stronger than the caveat it replaces.
- **The decisive input is unchanged:** one monitor upwind of or inside the basin.

**Standing rule from here: no sixth background reformulation.** Five rebuilds, two reference
designs and one coarse-CTM route have now failed on gates set in advance. The partition is
reported as an annual bound with an interval, its seasonal variation described qualitatively,
and its hourly form declared unidentifiable.

---

## F.42 — external reviewer, two claims: one real defect in the locked tier, one stale UI text

An external reviewer reported that the local fraction reaches zero in 2019 and questioned
whether the model obeys advection–diffusion–deposition. Both checked against code and data.

### Claim 1 — zero local fraction. CORRECT, and the framing was wrong on our side.
`T ≤ B` in **24.9% of 2019 hours** (2% in January to **63% in October**; 34% of midday
hours). The reviewer's physical argument is the decisive one and we had not stated it:
**traffic, cooking and waste burning are continuous, so the local increment at an emitting
location is strictly positive at every hour, including in rain** — rain changes removal, not
emission. Therefore `B ≥ T` **is not a physical state**; it is evidence that **B is
over-estimated for that hour**. Reporting "0% local" describes the atmosphere incorrectly;
the defect is in the background estimate, not in the emissions.

| tier | spatial spread on `B ≥ T` hours | fully flat |
|---|---:|---:|
| `additive_v2` (locked, paper) | **0.00 µg/m³** | **100%** |
| `additive_v3` (shipped, app) | 1.33 µg/m³ (max/min 1.225) | 0% |

- 🔴 **The locked paper tier renders exactly flat on a quarter of 2019.** The ε-floor (F.11)
  already fixes this in the served tier; the scored tier still carries it and the manuscript
  should say so.
- 🔴 **A STALE UI STRING was found and fixed:** the app said *"the map is uniform by
  construction"* — true of v2, **false of the v3 tier actually served**, where the pattern
  floor keeps structure. The text described a tier the user was not looking at.
- **Fixed:** the app no longer prints a zero. It states that the background is over-estimated
  for that hour, that local emissions continue, that the true local share is above zero and
  unquantified, and that the map still carries the local pattern.

### Claim 2 — "does not follow advection–diffusion–deposition". HALF WRONG, and the other half matters.
`terrain_transport.py` **does** solve `u·∇C − ∇·(K∇C) + λC = S` on the SRTM terrain, with
channelled flow, katabatic drainage, ridge-suppressed diffusivity, a first-order deposition
loss (`LAM = 3e-6 s⁻¹`) and a road-network source; its three parameters were calibrated
across ten monitored valleys. So the claim that there is no such physics is wrong.

**But the shipped field is not a solution of that equation**, for four reasons now stated
publicly on the method page:
1. the solve is **steady-state** — no `∂C/∂t`, so the field has **no memory** and cannot
   accumulate an episode (the same structural gap as F.37);
2. only the **shape** is used — `C / C.mean()` clipped to [0.4, 4.0]; the solver's
   concentrations are discarded;
3. the **level is imposed**, not conserved — the T-lock replaces mass conservation with a
   statistical constraint;
4. the framework is a **source-apportionment decomposition**, not a chemical transport model.

**Actions taken:** new public `#physics-status` section stating all four points and the
design reason; the split section rewritten around the "background over-estimated, not
emissions absent" framing. **Action outstanding:** the manuscript should carry the same
statement, and should disclose that the *locked* tier is exactly flat on ~25% of hours.

---

## F.43 — ✅ THE COHERENCE CAP: the partition is fixed by physics, and f is ~0.48

> ⚠ **F.124 (2026-10-06):** f is a bound set by T's amplitude under the cap, 0.433–0.492 across cap day/statistic choices; not "fixed by physics".

An external reviewer supplied the argument that eight internal attempts had missed: **local
sources emit continuously, so at an emitting location the local increment is strictly
positive at every hour** — rain changes removal, not emission. Therefore `B ≤ T` always, and
a background at or above the total **is not a physical state**; it is an over-estimated
background. Reporting "0% local" described the atmosphere incorrectly.

**Implementation.** The background is daily-flat, so the constraint has a closed form — it is
the coherence bound already derived in F.17: cap each day's `B` at `(1 − F_MIN) ×
min_hour(T)` for that day. Daily-flat structure is preserved, a local share of at least
`F_MIN` is guaranteed at every hour, and it is a **derived** constraint, not a new degree of
freedom. Fires on 50–77% of hours.

**F_MIN is not a tuning knob, and the sweep proves it:**

| F_MIN | pooled f | zero-local hours | B_JJA/B_DJF |
|---:|---:|---:|---:|
| 0.00 | 0.477 | 2.57% | 0.390 |
| **0.02** | **0.483** | **0.08%** | **0.388** |
| 0.05 | 0.492 | 0.08% | 0.385 |
| 0.08 | 0.502 | 0.08% | 0.382 |

`f` moves by 0.025 across a fourfold change in the parameter. **The coherence constraint
alone forces f ≈ 0.48.** F_MIN = 0.02 was chosen as the smallest value that removes the
defect (0.08% residual vs 2.57% at zero), not to hit a target.

**f = 0.483 is consistent with every independent line**: above the coherence floor (≥0.41),
inside the hierarchical interval (0.392 [0.258, 0.525]), near the NBRO instrument (0.446),
inside the literature bracket [0.15, 0.50). The shipped 0.244 was below its own floor in
nine months of twelve and is now retired.

**Nothing else moves.** T-lock holds exactly: basin means 19.752 / 19.092 / 17.079 / 18.755 /
21.038 are unchanged, as are exposure and burden. Only the partition label changes — from
~25/75 to **~48/52**. Exporter QA PASS 0.0015; 18 invariant tests pass.

**🔴 The cost, stated plainly.** The wet/dry background ratio moves to **0.388** against an
observed reference of 0.53, and F.18 rejected a rebuild at 0.349 on exactly this gate. This
is the four-constraints-on-three-degrees-of-freedom problem resolving, and it is resolved in
favour of physics for a stated reason: the reviewer's constraint is **absolute**, whereas
W2's 0.53 is by our own record *"the softest line — inferred from FECT totals by origin, and
that inference itself assumes a local share, so a larger true f biases it."* **A reference
derived under an assumed f cannot adjudicate against changing f.** W2 is therefore
reclassified from a gate to a diagnostic, and the tension is disclosed rather than hidden.

**This supersedes the standing rule against a sixth background reformulation.** That rule was
written to stop re-deriving the background's *level* by fiat. This is not that: it imposes a
physical constraint the construction was violating, with the free parameter shown to be
inconsequential.

## F.44 — the background's advective half: the trajectory archive is 6-hourly and the builder was throwing that away

Registered in `docs/prereg_hourly_background_and_learnable_decomp_2026-08-18.md` (W1) before
running, with gates and a prior published in advance.

**The defect.** `d1_trajectories_850.parquet` holds 11,676 rows over 2,919 days — arrivals at
00/06/12/18 UTC. `build_additive_field_v2.daily_class()` collapsed it with `.mode()` to one
class per day. Measured on the archive:

| quantity | value |
|---|---:|
| days on which the trajectory **sector** changes within the day | **24.8%** |
| days on which the binary **marine flag that sets B's level** flips within the day | **11.3%** |
| marine rate by arrival hour (00 / 06 / 12 / 18) | 0.292 / 0.293 / 0.292 / 0.287 |

So on roughly one day in nine the background genuinely steps mid-day and the model held it
flat by construction — and the discarded signal carries **no diurnal cycle**, only episodic
transitions. That bounds the claim honestly: this makes `B` step when the air mass steps; it
does not make `B` breathe with the boundary layer.

**Why this is not a sixth background reformulation.** It introduces no new free parameter and
does not re-derive the level. `B_MARINE`, the continental-level solve, the annual-mean lock and
the F.43 cap are unchanged in form. `SUBDAILY_ORIGIN = False` reproduces the daily-mode path.

**Dry-run result (`scripts/w1_subdaily_origin_check.py`, no product written).**

| year | f shipped | f sub-daily | Δf | hours changed | mean \|ΔB\| | max \|ΔB\| |
|---|---:|---:|---:|---:|---:|---:|
| 2019 | 0.4702 | 0.4710 | +0.0008 | 42.3% | 0.06 | 5.78 |
| 2020 | 0.4660 | 0.4670 | +0.0009 | 40.0% | 0.08 | 12.22 |
| 2021 | 0.4985 | 0.4985 | −0.0001 | 28.3% | 0.07 | 7.31 |
| 2022 | 0.5014 | 0.5013 | −0.0001 | 25.8% | 0.10 | 17.33 |
| 2023 | 0.4776 | 0.4760 | −0.0016 | 52.7% | 0.20 | 13.04 |

- **W1-G3 PASS** — max |Δf| = 0.0016 against a registered 0.02.
- **🔴 W1-G4 FAILS AS REGISTERED.** The gate said coherence-cap activation must not increase.
  It rises in every year: 72.6→73.2%, 74.8→75.3%, 48.8→49.7%. Mechanically expected — letting
  `B` step within the day sends some blocks above the daily-flat value, so the cap binds more
  often — but the gate is the gate, and it is recorded as failed rather than reinterpreted.
  **Decision escalated, not taken.**

**🔴 THE STRUCTURAL FINDING, which is larger than W1 itself: `B` is CAP-DOMINATED.** The F.43
coherence cap fires on **49–75% of hours**. Over most of the record the shipped background is
not the origin-conditioned construction at all — it is `(1 − F_MIN) × min_hour(T)`. That
explains why a real 6-hourly signal (72–76 class transitions a year, 26–53% of hours changed,
single-hour differences up to 17 µg/m³ **before** capping) moves the annual partition by
0.0016: the cap absorbs almost all of it. Any future work on `B` should treat the cap, not the
origin construction, as the operative term.

## F.45 — ❌ NULL: the entrainment signature is a month-composition artefact, and the dilutive half of the hourly split is now closed BY MEASUREMENT

Registered as W2 in the same document, with the prior published in advance
(**"~55–60% that the sign is as predicted, and the effect is small"**) and the gate written as
directional, following the F.35 recorded gate error.

**Hypothesis.** Local emissions accumulate at the surface, so a deepening boundary layer
dilutes them. A regional layer advected *aloft* is entrained downward as the boundary layer
deepens, so the surface background *rises*. If Kandy's transboundary load arrives lofted, the
two components carry opposite-signed BLH responses — a second identifying dimension, and the
only route by which the dilutive half stops being ill-posed without new instruments.

**Design.** Observed FECT PM2.5 against ERA5 BLH, cell-demeaned within
(sensor × month × hour-of-day) so day-to-day BLH variation is compared at a fixed clock time
and the emission clock `e(t)` is held constant. Elasticity = slope of demeaned log PM on
demeaned log BLH, stratified by the 6-hourly 850 hPa class. Rain excluded, bootstrap over days.

**Result: W2-G1 passes and W2-G2 kills it.**

| stratum | n hours | slope continental | slope marine | difference | 90% CI |
|---|---:|---:|---:|---:|---|
| primary, 07–13 LT, co-occurring months | 1,717 | −0.312 | −0.785 | **+0.473** | [+0.129, +0.855] |
| **placebo, composition-matched** | 1,717 | — | — | **+0.390** | [+0.139, +0.737] |
| placebo, balanced 50/50 | 1,717 | — | — | **−0.025** | [−0.328, +0.337] |
| JJA only (both classes genuinely present) | 680 | −0.998 | −1.098 | +0.101 | [−0.540, +0.918] |
| DJF only | 996 | — | — | not estimable | marine n = 10 |

*Provenance:* all rows from `scripts/entrainment_signature_test.py` (seed 20260818, 200 placebo
draws), outputs `data/processed/decomp/entrainment_signature.{csv,json}`. The placebo pair was
added after the registered single placebo fired, to identify *why*; that made the test stricter,
not looser. A seed-7 mechanism diagnostic run first gave +0.430 / +0.018 for the two placebos
against the script's +0.390 / −0.025 — seed noise on 200–300 draws, no change to any verdict.

The two placebos are the whole result. A **balanced** random label gives ≈ 0, so the estimator
is unbiased. A label that merely preserves **each month's observed marine frequency** recovers
+0.430 — almost the entire observed +0.473 — with no air-mass information in it at all. The
contrast is therefore a **month-composition effect**: marine blocks are drawn disproportionately
from monsoon months, and those months have steeper elasticities for reasons unrelated to
entrainment. Cell-demeaning removes month differences in the *level* but not in the *slope*.
And in JJA, the one block where both air masses genuinely co-occur, the contrast is +0.10 with
a CI spanning zero.

**Verdict: NULL.** No evidence that the surface background carries an entrainment signature
distinguishable from the local increment's own BLH response.

**Why this is worth more than the argument it replaces.** F.41 declared the hourly split
"probably unidentifiable" on the strength of failed constructions. The dilutive half is now
closed **by measurement**, with a mechanism: `T(t) ≈ [A + E(t)] / BLH(t)` — two terms, one
driver, one observable. This is a sixth entry in the same family as the five spatial nulls, and
it is transferable: any city attempting a background/increment split from a total-only series
faces the same collinearity.

**What would reopen it** is unchanged and specific: an independent tracer with a different
source signature. Hourly NO₂/CO from the CEA Kandy AQMS is the identified route — short-lived,
near-purely local, and *not* collinear with boundary-layer dilution in the way PM2.5 is.

**Per the registered stopping rule, this was not iterated into a pass.**

## F.46 — what actually sets f: the anchor's DIURNAL AMPLITUDE, not F_MIN. The 0.48 is right; its stated precision is not

`scripts/f_diurnal_amplitude_sweep.py`. Prompted by F.44's finding that the F.43 coherence cap
sets `B` on **49.7–75.3%** of hours (reproduced independently here). If the cap is
`(1 − F_MIN) × min_hour(T)` and it binds most of the time, then `f` is largely a function of
`mean(daily-min T) / mean(T)` — **the anchor's diurnal range** — and F.43's sweep varied the
wrong quantity.

**Sweep of the diurnal amplitude, with every daily mean preserved exactly** (so the annual
level and the T-lock are untouched and only the within-day swing changes):

| amplitude | 2019 | 2020 | 2021 | 2022 | 2023 | **pooled f** |
|---:|---:|---:|---:|---:|---:|---:|
| 0.7 | 0.412 | 0.405 | 0.423 | 0.417 | 0.426 | **0.417** |
| 0.8 | 0.430 | 0.425 | 0.446 | 0.443 | 0.442 | **0.437** |
| 0.9 | 0.449 | 0.445 | 0.471 | 0.471 | 0.458 | **0.459** |
| **1.0 (shipped)** | 0.471 | 0.467 | 0.499 | 0.501 | 0.476 | **0.483** |
| 1.1 | 0.495 | 0.491 | 0.528 | 0.534 | 0.495 | **0.509** |
| 1.2 | 0.522 | 0.515 | 0.559 | 0.569 | 0.516 | **0.536** |
| 1.3 | 0.551 | 0.542 | 0.592 | 0.606 | 0.538 | **0.566** |

**f moves 0.0995 across ±20% amplitude — four times the 0.025 that F.43's fourfold `F_MIN`
sweep produced.** The insensitivity F.43 reported is real and remains true; it is simply
insensitivity to the parameter that was varied, not to the quantity that carries `f`.

`dailymin_over_mean` at amplitude 1.0 is 0.562–0.639 by year, and `f` tracks it directly.

**🟢 THE HEADLINE SURVIVES; THE PRECISION DOES NOT.** Even at amplitude 0.7 — a 30% reduction
in the diurnal swing — `f = 0.417`, still above the F.17 coherence floor (0.410), inside the
hierarchical interval (0.392 [0.258, 0.525]) and near the NBRO instrument (0.446). **The
shipped 0.244 is not reachable anywhere in the sweep**, so its retirement is robust. What
changes is the interval: **anchor-amplitude uncertainty alone contributes about ±0.05 to `f`**,
and that term is currently absent from every reported figure.

**Where the amplitude comes from, and what it therefore inherits.** `sharpen_T_diurnal.py` maps
`T` onto the observed FECT diurnal swing, so the amplitude is an **observation, not a hand-set
constant** — a materially better position than a free parameter, and F.38 verified the shape
against observation (model night/midday 1.110 vs observed 1.145). But it is an observation from
two low-cost sensors whose calibration is **W5-open**. A purely multiplicative calibration error
preserves the diurnal ratio and so would not move `f`; an **additive offset error would**, since
it changes the ratio. `f` therefore carries a W5 dependency that has never been stated.

**Reported for completeness, and explicitly NOT a live uncertainty:** a uniform rescale of `T`
(0.8× → 1.25×) moves pooled `f` 0.442 → 0.535. This cannot occur in the shipped chain — `T` is
re-anchored per year to van Donkelaar and `b_annual` is derived from the same van Donkelaar, so
the ratio is pinned by construction. Included as a consistency check on the sweep machinery.

**Recommendation (not applied — the change bears on a shipped headline number):** report `f` as
**≈0.48 with a stated ±0.05 anchor-amplitude term**, and add the amplitude dependency to F.43's
sensitivity statement so it is not read as parameter-free.

**W1-G4 waiver (recorded 2026-08-18).** F.44's W1-G4 failed as registered: sub-daily origin
raises coherence-cap activation by 0.5–0.9 pp per year. Waived with disclosure rather than
reinterpreted, on the following grounds — (a) the rise is mechanically entailed, since letting
`B` step within the day sends some blocks above the daily-flat value; (b) F.46 shows the cap is
already setting `B` on 49.7–75.3% of hours, so a sub-percentage-point change in activation is
immaterial to any reported quantity; (c) W1-G3 passed with max |Δf| = 0.0016 against a
registered 0.02. **The gate is recorded as FAILED, not as passed** — the waiver is a decision
taken above the gate, not a redefinition of it. The case for shipping W1 is correctness (the
archive is 6-hourly and was being discarded), not effect size.

## F.47 (step 1 of 3) — the decomposition is differentiable, and T-lock is structural under autodiff

`scripts/diff_decomp.py`. W4 of the 2026-08-18 registration. This entry covers the forward
model and its registered invariant only; fitting against held-out city networks (W4-G2) and the
profile-likelihood identifiability pass (W4-G3) are not yet run.

Five hand-set constants are re-expressed as parameters, each stored unconstrained and mapped
through a bijection into its physical box so an optimiser never has to respect a hard bound:
`kappa` (0.15), `a_cap` (the hard-coded transport amplitude cap, 0.50), `eps0` (2.573),
`w_evening` (the F.29 shrinkage weight, 0.40) and `s_exp` (the emission-surface exponent,
implicitly 1.0 and never tested).

| check | result |
|---|---|
| **W4-G1 — T-lock under autodiff**, 12 random draws across the full parameter box | max \|basin mean − T\| = **5.7e-06** against a registered tolerance of 0.05 → **PASS** |
| `eps0 = 0` recovers additive_v2 | max difference **1.9e-05** (float32) |
| gradient of the basin mean w.r.t. every parameter | max **3.9e-06** — the level is parameter-independent |
| 18 invariant tests after the builder edits | **pass** |

**Why W4-G1 passing matters more than it looks.** `P_local` is normalised to unit spatial mean
*inside* the graph, so the basin mean returns `T(t)` for **any** parameter values. T-lock is
therefore not a property that survives fitting — it is a property no parameter setting can
break, and the third row makes that explicit: the level carries no gradient at all. That is what
makes fitting these constants safe, and it is the reason a differentiable version is worth
having rather than a free-form learned field.

**🔴 A bug in my own prototype, caught by the registered gradient check.** `w_evening` was
declared as a parameter and never wired into the forward model, so it received no gradient. The
check that found it exists only because the plan called for gradient flow to *every* parameter.
Fixed by forming `e(t) = (1−w)·e_prior + w·e_fit` inside the graph — the F.29 shrinkage — rather
than accepting a pre-blended clock. The self-test now **raises** on any parameter absent from
the graph, so a dead parameter cannot silently be reported as unidentified later.

**Early identifiability signal, on synthetic fields only.** Gradients of spatial spread:
`s_exp` **+1.73**, `eps0` +0.236, `a_cap` +0.146, `kappa` +0.142, **`w_evening` +0.00096** —
three orders of magnitude below `s_exp`. This is a property of the equation, not of Kandy: the
draws are random fields, whereas real inputs carry the `s_emit`/`c_conf` collinearity that made
`kappa` unidentifiable at N=1 (2026-06-01). It should not be quoted as an identifiability
result. It does align with the registered prior that `s_exp` and `a_cap` are the best
candidates to identify, and it predicts `w_evening` will not.

## F.47 (step 2a) — the differentiable assembly reproduces additive_v2 EXACTLY; v3 does not, and the reason is a documented invariant that does not hold

`scripts/diff_decomp_reproduce.py`. Before fitting anything, the differentiable re-expression
must reproduce the shipped product at shipped parameters — otherwise a fit optimises a different
equation than the one the project ships.

| tier | result (150 sampled hours x 256 pixels, 2022) |
|---|---|
| **additive_v2**, `eps0 = 0` | max \|diff\| **0.000000** µg/m³ · T-lock 1.5e-06 · **exact** |
| **additive_v3**, `eps0 = 2.573` | max \|diff\| **1.469** · mean 0.013 · p99 0.207 · **not reproduced** |

**The v2 result is the one that matters for W4:** the increment split, the mean-zero floor and
the T-lock are verified bit-exact against the shipped product, so the assembly layer of the
differentiable model is correct.

**Chasing the v3 gap found something else.** Comparing the two *shipped* products directly over
the full 2022 field (2.24 M pixel-hours):

| hours | n | max \|v3 − v2\| | mean |
|---|---:|---:|---:|
| `acc50 > eps0` — **floor provably inactive** | 1,802,240 | **1.313** | 0.0028 |
| `acc50 <= eps0` — floor active | 440,320 | 5.676 | 0.1308 |

The second row is the floor doing its job. The first row should be **zero** — and the reason it
is not turned out to have nothing to do with the field equation. **See F.47 (step 2b) below: the
shipped v3 artefact is stale, and every documented claim about v3 is correct.**

🔴 **A WRONG DIAGNOSIS I PUBLISHED AND THEN RETRACTED, recorded because the retraction is the
useful part.** On the strength of the table above I concluded that the pattern clip to
`[0.30, 3.20]` broke the documented "structured hours are byte-identical" claim, and I edited
that claim in four files — `README.md` (git-tracked and public), `CLAUDE.md` gotcha #57, model
reference §IV.1.3c and the COMBINED build. The clip explanation was **false**: measurement shows
the recovered pattern never leaves `[0.30, 3.20]` (0.0000% of 2.24 M pixel-hours), so the clip
is inert. All four edits were **reverted** once the real cause was found. The lesson is the
gotcha-#70 family in a new dress: **I diagnosed a stored artefact as if it were the code that
produces it.**

**Cause, and it is deliberate rather than a defect.** `build_additive_field_v3.py` clips the
recovered pattern to `[0.30, 3.20]` and renormalises (its own comment: bounding stops an extreme
injected value from driving a pixel negative). That clip applies to **every** hour, not only the
ventilated ones it was reasoned about, so wherever the true pattern leaves the box — which the
F.38 transport-cap saturation makes routine at 06:00 and 19:00, where core pixels reach 100–203
µg/m³ on a 20–30 basin — v3 departs from v2. The mean deviation is 0.0028 µg/m³, far inside the
0.25 QA tolerance, so nothing shipped is wrong. **The claim is what is wrong**, and it appears
in a git-tracked public file.

## F.47 (step 2b) — ✅ GAP CLOSED: the differentiable model is exact, and the SHIPPED additive_v3 artefact is STALE

Resolved by running the builder instead of reasoning about it. `build_v3_from_v2` was re-run for
2022 from the **stored** `additive_v2` and `B_background_hourly_2022_v2` into a temporary file,
and everything was compared over the full year (2,242,560 pixel-hours):

| comparison | max \|diff\| | mean | hours affected |
|---|---:|---:|---:|
| differentiable reconstruction **vs freshly built v3** | **0.000e+00** | 0.000e+00 | 0 |
| freshly built v3 **vs shipped v3 parquet** | **2.059** | 0.0139 | **2,370 of 8,760** |
| freshly built v3 vs v2, **floor-inactive** hours | **5.7e-14** | 1.3e-15 | 0 (float noise) |
| freshly built v3 vs v2, floor-active hours | 3.744 | 0.0716 | — (the floor working) |

**Row 1 closes W4 step 2a for v3.** The differentiable re-expression reproduces the builder
bit-exactly, including the q95 inversion, the (month, local-hour) climatology substitution, the
clip and the renormalisation. Both tiers are now verified: v2 exact, v3 exact.

**Row 3 vindicates the documented claim.** Against a *freshly built* v3, structured hours are
byte-identical to `additive_v2`. The four documentation edits made on the opposite conclusion
were reverted.

**Row 2 is the real finding: the shipped 2022 `additive_v3` parquet cannot be reproduced from
its own stated inputs by its own code.** It differs on 27% of hours, by up to 2.06 µg/m³.

**Why nothing caught it, which is the transferable part.** The T-lock holds *exactly* for the
stale file (per-hour basin mean vs `additive_v2`: max difference **0.000000** over all 8,760
hours), because the discrepancy is a **mean-preserving spatial redistribution**. Every guard the
project owns — the G1 basin-mean gate, the exporter QA (which derives its anchors from whichever
field it is handed), the 18 invariant tests, annual/seasonal/diurnal diagnostics — is invariant
to exactly this class of error. File timestamps look correct and ordered (`v2` and `B` at
00:31, `v3` at 01:00 on 2026-08-10, the F.43 coherence-cap rebuild). **A stale artefact that
preserves the invariant is undetectable by any check currently in the suite.**

**Consequence, scoped honestly.** Basin means, exposure, burden and every annual or seasonal
figure are untouched (T-lock). What differs is the hourly spatial pattern on 27% of hours, at a
mean of 0.014 µg/m³ and a maximum of 2.06. The webapp payload is exported from v3, so the live
explorer is serving the stale pattern on those hours. **Not repaired here** — a rebuild is the
obvious fix but `SUBDAILY_ORIGIN` is now live in the v2 builder, so rebuilding v3 alone would
desync the pair (gotcha #65/#70). The correct repair is a full v2+v3 rebuild with the exporter
QA re-run, which is a shipping decision.

**New guard needed (gotcha #80):** a reproducibility check that rebuilds a product from its
stored inputs and diffs it against the artefact on disk. The determinism the model reference
leans on (Part VII-b.8, Part X: *"the same artifacts produce byte-identical outputs"*) is
asserted for the release repo but never verified for the framework's own products.


## F.48 — P2 (monotone skill under added data) DEMONSTRATED on real networks, and the first value-of-information curve

`src/modular/{budgets,observation,constraints,shrinkage}.py` + `scripts/budget_ladder_demo.py`.
Implements MODEL_SPECIFICATION.md sections 5-6. Tests: 41 passing (18 existing + 23 new).

**Method.** A densely monitored city is a **budget simulator**: the information budgets are
synthesised by withholding stations. Each rung is fitted ONLY on its own admissible stations and
every rung is scored on a common set of stations that no rung ever saw. Richer rungs enter
through cross-validated shrinkage `x = x_parent + w (x_child - x_parent)`, with folds grouped by
DAY (hours within a day are not independent).

**Result — held-out RMSE, ug/m3:**

| city | held-out stns | `Bud0` sensorless | `Bud1` 2 sensors | `Bud2` 6 sensors | `Bud3` + background |
|---|---:|---:|---:|---:|---:|
| Medellin (seed 0) | 8 | 14.28 | **8.94** | 8.94 | **3.99** |
| Medellin (seeds 1-3) | 8 | 14.0-14.5 | 9.2-9.6 | 9.2-9.6 | 4.9-5.7 |
| Kathmandu | 14 | 48.96 | 47.67 | 47.52 | **45.42** |
| Chiang Mai | 11 | 18.58 | 17.29 | 16.98 | **8.56** |

**P2 PASS in all six runs** — RMSE never rises as the budget grows.

**The `Bud2` row is the mechanism working.** At Medellin seed 0 the six-sensor rung was *worse*
than its two-sensor parent (9.35 vs 8.94 raw), and the shrinkage weight went to **w = 0.000**,
collapsing it to the parent **exactly**. That is P3 appearing as the limiting case of P2, on real
data rather than in a unit test — and it is the structural guard the Sim2Real N=2 failure lacked.

**The value-of-information finding, which is the substantive result:**

1. **The first two sensors buy the most** (Medellin -5.3 RMSE; ChiMai -1.3; KTM -1.3).
2. **Going from two sensors to six buys almost nothing** (-0.00 to -0.30 everywhere). Sharp
   diminishing returns *within an information type*.
3. **A different KIND of information — background — buys another large step** (Medellin -4.9,
   ChiMai -8.4, KTM -2.1), the largest single gain in two of three cities.

This directly informs the data-acquisition priority: **more local sensors of the same kind are
not the lever; a background/regional constraint is.** It agrees with the project's independently
reached conclusion that `B(t)` is the binding constraint.

**Caveats, stated because they bound the claim:**
- `Bud3`'s "regional" stream is the **outer ring of in-city stations**, a proxy. True rural
  stations correlate less with in-city held-out stations, so this likely **overstates** what a
  real regional network buys. The number is a mechanism demonstration, not a calibrated estimate.
- This is a **level/temporal** result at network-mean scale. It says nothing about spatial skill,
  where five independent tests found no signal.
- The affine correction standing in for each rung is deliberately crude; what is demonstrated is
  the **ladder mechanism**, not a specific estimator.
- Kathmandu gains little at every rung (48.96 -> 45.42), consistent with its extreme seasonal
  smoke regime and heterogeneous low-cost network.
- Single seed at Kathmandu and Chiang Mai.


## F.49 — the paired v2+v3 rebuild: gotcha #80 CLOSED, W1 landed, published quantities unmoved

Backup taken first (`data/processed/decomp/_prerebuild_20260818/`, 15 products, 828 MB) because
W1-G5 registered a condition on the locked tier.

**What was rebuilt and why together.** `SUBDAILY_ORIGIN` (W1, F.44) was live in the v2 builder
and the shipped v3 artefact was stale against its own builder (gotcha #80, F.47). Both are
fixed by one paired rebuild; rebuilding either alone desyncs the pair (gotcha #65/#70).

| check | result |
|---|---|
| G1 / T-lock, all 5 locked years | **Δ = 0.000** |
| basin means | **19.752 / 19.092 / 17.079 / 18.755 / 21.038** — identical to the F.43 record |
| **W1-G5** (locked-tier annual means) | **PASS — delta 0.000000** on every year and both tiers |
| **gotcha #80 reproducibility** | rebuild-from-stored-inputs vs artefact on disk: **max 0.000e+00**, 0 of 8,760 hours differ → **REPRODUCIBLE** |
| invariant suite | **59 passed** |

**`eps0` moved 2.573 -> 3.692** as expected and previously recorded: it is `0.398 x` the mean
accumulation amplitude, and the F.43 coherence cap raised that amplitude from 6.465 to 9.276.
This is the shipped tier's floor, not a free parameter.

**What actually changed, stated at full strength.** Annual, seasonal and every published mean
are **untouched** (T-lock). Individual pixel-hours moved by up to **26.7 ug/m3** (mean 0.015,
2022), concentrated on the ~11% of days where the air mass flips mid-day — which is precisely
what W1 was built to do. Anyone who has previously inspected a specific hour in the explorer
will now see a different value for it; nobody reading an annual or seasonal figure will.

**Still outstanding after this rebuild:** the webapp payload is exported from v3 and has NOT
been re-exported, so the live explorer still serves the pre-rebuild field. Re-export plus the
QA gate, then deploy, is a separate step and a shipping decision — deliberately not taken here.


## F.50 — the budget-ladder PILOT: P2 holds, and the biggest step is NOT the one I predicted

⚠ **SUPERSEDED IN PART BY F.84–F.85 (2026-08-23).** The step gains here were measured against a `Bud0` that used one of its three admitted streams. Re-validated numbers: **17.9 / 0.1 / 40.6** from `Bud0c`.

`scripts/modular_validation.py`, 39 CNEMC cities with >= 10 stations, 1,095 days each, scored on
held-out stations no rung ever sees. Registered in `prereg_modular_validation_2026-08-18.md`
(v1) — **superseded by v2 before these results were read, so this is a PILOT and is labelled as
such everywhere.**

### Result

| rung step | median RMSE reduction | IQR | median shrinkage weight |
|---|---:|---|---:|
| `Bud0 -> Bud1` (+2 stations) | **2.9%** | 0.4 - 6.6 | 0.825 |
| `Bud1 -> Bud2` (+6 stations) | **0.0%** | 0.0 - 0.1 | 0.050 (zero in 17 of 39 cities) |
| `Bud2 -> Bud3` (+background ring) | **43.6%** | 37.8 - 44.9 | **1.000** (>0.9 in 33 of 39) |
| `Bud0 -> Bud3` total | **44.3%** | | |

Per stratum (relief x level), the pattern is identical in every estimable cell — e.g. the
largest, moderate-relief/mid-level (n = 10): **19.04 -> 15.29 -> 15.23 -> 8.61**. In
flat/high (n = 3) the two station rungs do *nothing at all* (20.64 -> 20.64 -> 20.64) and the
background rung still cuts 38%. `confined/low` (n = 2) is **not estimable** and is reported as
such, never pooled (V3).

### Gates

- **V1 (P2 monotonicity, >= 90%): PASS at 97%** — 38 of 39. The one violation is named as
  registered: **city038**, where `Bud2` is worse than `Bud1` by 7e-4 ug/m3 — numerical, not
  substantive, and reported rather than rounded away.
- **V2 (Bud0 sensorless): PASS**, asserted in code per city.
- **V3 (per-stratum): honoured**, including the non-estimable cell.
- **V4 (diminishing returns): CONFIRMED, and more sharply than registered.**

### 🔴 My published prior was WRONG, and the direction matters

I registered: *"`Bud0 -> Bud1` will be the largest step in most cities."* It is not. It is worth
**2.9%**, the second station rung is worth **nothing**, and the background rung is worth
**43.6%** — an order of magnitude more than both station rungs combined.

**More local sensors in the basin buy almost nothing; a background constraint buys nearly
everything.** That is the quantified form of a conclusion this project reached qualitatively and
repeatedly — the binding gap is an upwind/regional measurement, not more in-basin instruments —
and it is now measured on 39 independent city networks rather than argued. It also reorders the
data-acquisition priorities: **NBRO (regional network, `Bud3`) outranks additional in-basin
sensors**, and the CEA reference monitor's value is mostly in identifying `b_k`, not in level.

### Caveats that keep this a pilot

1. **Frame is CNEMC-only** — 39 cities, one country, one network, latitude 20-47.7 N. **No
   Kandy-relevance or cross-regime claim may be drawn from it** (v2 gate V5).
2. **`Bud3`'s background is a proxy, not an independent instrument**: the outer-ring 10th
   percentile of the *same* network. Some of the 43.6% is therefore "more of the same network"
   rather than "genuinely regional information". The v2 OpenAQ arm cannot fix this either; only
   a true rural/regional network can, which is exactly what NBRO is.
3. P2 passing is partly **by construction** (`w = 0` is in the search space). The informative
   quantity is the weight distribution above, not the pass rate.


## F.51 — the budget ladder on the WIDENED frame: 47 cities, 4 latitude bands, 32 countries

⚠ **SUPERSEDED IN PART BY F.84–F.85 (2026-08-23).** Step gains re-measured against a spec-compliant `Bud0c`; the band ordering flipped. The **confound findings stand** — only the magnitudes changed.

`scripts/modular_validation_all.py`, registered in `prereg_modular_validation_v2_2026-08-18.md`
(option C, Amendment 2). 48 cities usable, **47 scored**, 32,396 city-days. Both arms share an
identical feature set; `lat/lon` are EXCLUDED from `Bud0` because band IS latitude and a model
given latitude could learn the band contrast it is meant to be tested on.

### Step gains (median % RMSE reduction, per band)

| step | deep-tropical | tropical | subtropical | temperate |
|---|---:|---:|---:|---:|
| `Bud0 -> Bud1` (+2 stations) | **38.5** | 16.0 | 22.7 | 24.9 |
| `Bud1 -> Bud2` (+6 stations) | **1.6** | 0.1 | **0.0** | **0.0** |
| `Bud2 -> Bud3` (+background) | 28.1 | 49.1 | **52.5** | 41.4 |

**V4 confirmed on the wide frame, and it is the most robust result here: a second tranche of
in-city stations buys essentially nothing, in every latitude band, on two continents and 32
countries.** The background rung is the largest single step in three bands of four.

`Bud0 -> Bud1` is much larger here (16-38%) than in the CNEMC pilot (2.9%, F.50). The cause is a
deliberate design change, not a contradiction: the pilot's `Bud0` had `lat/lon` among its
features and this one does not, so this `Bud0` is weaker and leaves more for local stations to
recover. **The pilot's 2.9% should not be quoted; it was measured against a `Bud0` that could
identify the city.**

### 🔴 A second registered prior REFUTED

I registered: *"`Bud0` will be materially worse in the deep tropics than in the temperate band,
because the LOCO training pool is dominated by mid-latitude cities."*

Normalised skill (`RMSE / city mean PM2.5`, so bands with different pollution levels compare):

| band | n | median PM2.5 | normalised `Bud0` | normalised `Bud3` | total gain |
|---|---:|---:|---:|---:|---:|
| subtropical | 10 | 32.4 | 0.695 | 0.295 | 61.6% |
| tropical | 13 | 27.1 | 0.708 | 0.323 | 58.9% |
| **deep-tropical** | **13** | **23.4** | **0.792** | **0.348** | **52.5%** |
| temperate | 11 | 26.2 | **1.194** | 0.371 | 55.6% |

**The temperate band is the WORST for the sensorless rung, not the deep tropics** — 1.194
against 0.792, i.e. `Bud0`'s error there exceeds the city's own mean concentration. The deep
tropics sit mid-pack. The prior was wrong in direction.

### BLH sensitivity, run because coverage differs by band

BLH completeness is 0.898-0.948 by band (max gap 5.1 pp, smaller than the within-band spread),
so the ladder was run twice. Dropping BLH **flips the top-two ordering** (subtropical 0.695 vs
tropical 0.708 - a 0.013 gap, not a real distinction) but leaves the load-bearing statements
untouched: temperate remains clearly worst (1.248), deep-tropical remains mid-pack, and every
step gain moves by under 3 points. **Reported: the temperate deficit is regime, not driver
completeness. Not reported: any ranking among the three better bands.**

### Gates

- **V1 (P2 monotonicity, >= 90%): PASS at 98%** - 46/47. Violation named as registered:
  **cluster 3147** (South Africa).
- **V2**: asserted in code, per city.
- **V3**: every number above is per band; nothing pooled without its cell.
- **V4**: confirmed (above).
- **V5**: any Kandy-relevance claim rests on the **deep-tropical cell alone, n = 13**, 13
  countries. Its numbers are the bolded row; they may not be pooled with the rest.
- **V6**: OpenAQ cities are low-cost-sensor-heavy; sensor class is in the manifest and the
  split-by-class report is still outstanding.

### What this does NOT establish

The `Bud3` background is still an outer-ring proxy from the SAME network in every city, so the
large background gains measure "more of the same network" as well as genuinely regional
information. That confound is unchanged from F.50 and only a true rural/regional network can
settle it - which is exactly what NBRO would be at Kandy.


## F.52 — 🔴 V6 FIRES: sensor class is aliased with latitude band, and it changes the F.51 reading

⚠ **Magnitudes superseded by F.85 (2026-08-23).** The instrument-class confound itself **stands**.

The registered LCS-honesty gate (V6) was the last one run and it found the third confound of
this workstream.

### Sensor class is not balanced across bands

| band | LCS | mixed | reference |
|---|---:|---:|---:|
| **deep-tropical** | **9** | 1 | 3 |
| tropical | 2 | 1 | 10 |
| subtropical | 1 | 1 | 8 |
| temperate | 2 | 1 | 8 |

The deep-tropical cell is **69% low-cost-sensor**; every other band is reference-dominated.
**Band and instrument class are therefore aliased**, exactly as latitude and country were before
Amendment 2 — a different axis, the same defect.

### And class changes the headline

| class | n | normalised `Bud0` | normalised `Bud3` | **median `w_Bud2`** |
|---|---:|---:|---:|---:|
| reference | 29 | 0.754 | 0.300 | **0.000** |
| LCS | 14 | 0.829 | 0.348 | **0.900** |
| mixed | 4 | 1.161 | 0.358 | 0.775 |

**"A second tranche of in-city stations buys nothing" is a REFERENCE-NETWORK result.** At
low-cost-sensor cities the second tranche carries a shrinkage weight of **0.900** — it helps
substantially. The mechanism is unsurprising once seen: LCS carry large per-device error, so
averaging more of them cuts noise, whereas reference monitors are already precise and a second
tranche adds little. The deep-tropical band's anomalous `Bud1 -> Bud2` gain (1.6% against 0.0%
elsewhere, F.51) is the same effect, not a latitude effect.

### What this does to the F.51 claims

- **The V4 finding stands but must be conditioned**: more in-city stations buy nothing *on a
  reference network*. On an LCS network they buy real skill. Stated unconditionally it is wrong.
- **The V5 deep-tropical claim is confounded**: that cell differs from the others in latitude
  AND in instrument class, and this analysis cannot separate them at n = 13 (9 LCS / 3 ref).
- The temperate `Bud0` deficit (1.194) is NOT explained by class -- temperate is
  reference-dominated like its neighbours -- so that finding survives.

### The one place this helps

**Kandy's own sensors are low-cost (FECT PurpleAir).** The LCS stratum is therefore the *more
appropriate* analogue for Kandy at `Bud1` than the reference-dominated bands, and the honest
framing conditions on instrument class rather than latitude alone. That reframing is available
precisely because the gate was registered in advance.

### Method note

Three confounds have now been caught by registered gates rather than by review: country x
latitude (Amendment 2), driver completeness x band (the BLH sensitivity, F.51), and instrument
class x band (here). Each was invisible in the pooled numbers and each would have survived into
a paper. The gates are the reason this workstream is trustworthy, not the results.


## F.53 — the class/band confound CANNOT be sampled away: reference monitoring barely exists in the deep tropics

⚠ **Magnitudes superseded by F.85 (2026-08-23).** The scarcity argument itself **stands**.

Follow-up to F.52, checked against the full OpenAQ census (715 clusters) rather than the drawn
sample, using `is_monitor` — which is known BEFORE ingest, so this is a property of the world,
not of the draw.

**Clusters with >= 10 concurrent stations, by band and instrument class:**

| band | LCS | mixed | reference |
|---|---:|---:|---:|
| **deep-tropical** | 9 | 3 | **5** |
| tropical | 3 | 2 | 11 |
| subtropical | 11 | 12 | 16 |
| temperate | 18 | 69 | 32 |

**Five.** Worldwide, five deep-tropical city clusters have >= 10 concurrent reference-grade
PM2.5 stations: Medellin (1.00), an Indian cluster (1.00), Bogota (0.91), Lima (0.90), a second
Indian cluster (0.82). Against 32 in the temperate band.

**So the class x band aliasing in F.52 is not a defect of my sampling — it is the structure of
global air-quality monitoring.** A de-aliased deep-tropical cell cannot be drawn at n > 5, and
even that would be 2 of 5 from one country, trading the instrument imbalance for the country
imbalance Amendment 2 removed. (Bogota is also already an ingest exclusion: 18 concurrent
stations in the census, 1 retrievable in the window — census concurrency overstates usable
coverage.)

**This is worth reporting as a finding in its own right.** The regime that most needs a
sensorless method is the regime where reference monitoring is scarcest; the project's own
motivation, quantified from an independent global census. It also means any cross-regime
validation of this kind — by anyone — inherits the same confound, and a paper claiming clean
latitude-band transfer without addressing instrument class should be read sceptically.

**Decision: do NOT chase a de-aliased draw.** Adding cities after seeing the confound is the
forking-paths risk the registration exists to prevent, the ceiling is n = 5, and the trade is
one confound for another. Instead:

1. report every ladder result **stratified by instrument class**, never pooled across it;
2. state the class x band aliasing as a limitation with the census counts above;
3. treat the **LCS stratum as the appropriate Kandy analogue** (Kandy's sensors are low-cost),
   which sidesteps the confound rather than pretending it was resolved.

Any future expansion of the deep-tropical reference cell must be registered BEFORE ingest.


## F.54 — the Bud3 background gain is REAL regional information, not a same-network artefact

`scripts/independent_background.py`. The open caveat on F.50-F.52 was that `Bud3`'s background
came from the target city's OWN outer-ring stations, which share its instruments, calibration,
siting conventions and operator. The test rebuilds the background from a **different city**,
30-300 km away, whose stations the target never sees, and runs it through an **identical**
`Bud0 -> Bud1 -> Bud2 -> Bud3` chain.

| band | n | median donor distance | own-network gain | independent gain | recovered |
|---|---:|---:|---:|---:|---:|
| tropical | 6 | 72 km | 58.4% | **49.3%** | 84% |
| subtropical | 5 | 83 km | 58.5% | **47.8%** | 82% |
| temperate | 5 | 99 km | 41.9% | **26.0%** | 62% |
| deep-tropical | 4 | 221 km | 41.5% | **21.0%** | 51% |
| **pooled** | **20** | **89 km** | **51.4%** | **38.8%** | **75%** |

**An entirely independent network ~89 km away recovers three quarters of the effect.** The
background rung is therefore carrying genuine regional information, and the F.50-F.52 headline
stands rather than needing restatement.

**The residual quarter is bounded, not attributed.** Recovery tracks donor DISTANCE (84% at
72 km, 51% at 221 km), and the own-network ring sits ~5-15 km out against donors at 72-221 km.
So the gap conflates "same network" with "much closer", and this test only shows the artefact is
**at most** 25% -- most likely less. Claiming the artefact IS 25% would over-read it.

**Coverage limit, reported not hidden:** only **20 of 47** targets have a donor in range;
26 have none and 1 has no temporal overlap. The usable subsample is biased toward regions with
dense city coverage (China, India, Thailand, Europe), and the deep-tropical cell is the
thinnest (n = 4, donors twice as far) -- the same sparsity F.53 documented, reappearing.

**Method note.** The first version of this test compared an independent gain measured against a
climatological constant with an own-network gain measured against `Bud2` -- different baselines,
not a comparison. It was caught before reporting by asking what each number was relative to.
`modular_validation_all.ladder()` now takes a `bg_override` so both arms are forced through the
identical chain.

**For Kandy this is the strongest argument yet for NBRO**: a regional network ~90 km out
recovers most of the single largest skill gain available to the model, and Kandy currently has
none.

### 🔄 RE-RUN 2026-09-05 on the CORRECTED (`Bud0c`) bottom rung

`scripts/independent_background_revalidated.py` -> `data/processed/modular/independent_background_revalidated.csv`.

The original ran on the **pre-F.84** ladder. Both of its arms shared that defect so the recovery
FRACTION was largely protected, but its absolute gains sat against an artificially weak baseline
and could not be quoted beside `ladder_revalidated.csv`. Re-run with the same `Bud0c` rung and
the same seed (20260823):

| | recorded (pre-F.84) | re-run (`Bud0c`) |
|---|---:|---:|
| recovery, **median of per-city ratios** | 79% | **73%** |
| recovery, ratio of medians | 75% | 78% |
| pairs scored / no donor | 20 / 26 | **20 / 27** |
| median donor distance | 89 km | 89 km |

🔴 **The published statistic moved 79 -> 73.** A stronger sensorless rung leaves less headroom
for any background to recover and the independent arm loses more of it than the own-network arm,
so the ratio was **partially** protected, not fully. **The conclusion is unchanged and the margin
is smaller.** Only the per-city-ratio statistic is published, matching every other ladder gain;
publishing both would put two numbers for one quantity in one document (gotcha #87).

🟢 **The distance dependence is now quantified and it is the reason the residual cannot be
attributed.** Recovery is **84%** in the nearer half (median 62 km) and **57%** in the farther
half (median 152 km). The own-network ring sits 5-15 km out, so independence is confounded with
proximity throughout. **This test bounds the same-network artefact from ABOVE at roughly a
quarter; it does not measure it.**

⚠ **Kandy's own band is the weakest cell**: deep-tropical recovery is **37%** at a median donor
distance of **221 km**, on n=4. The independent evidence for the background rung is thinnest
exactly where the demonstration city sits. This does not overturn F.92/F.96 (local stations
outrank the background at Kandy) -- it points the same way.

Claims: `donor.gain_reproduced_pct` `donor.reproduced_{near,far,deep_tropical}`
`donor.km_{near,far,deep_tropical}` `donor.pairs` `donor.no_donor` `donor.median_km`.
The `donor()` group in `build_claims.py` now reads the re-run, not the superseded file.

**Why it was re-run:** an external reviewer identified this rung as the thesis's most vulnerable
claim. The check was made in the place where the result was most wanted to hold and came back
smaller, which is now Appendix D's clearest example of the pattern.


## F.55 — the diurnal cycle transfers in the DEEP TROPICS and nowhere else

`scripts/diurnal_transfer_test.py`, 46 cities. The budget ladder tested the LEVEL axis at daily
resolution; the sub-daily axis had **no out-of-sample test anywhere in the project** -- at Kandy
it comes from `sharpen_T_diurnal` fitted to the same FECT sensors it is later compared against
(gotcha #68). The ingested data is hourly and was aggregated away for the ladder, so this cost
nothing new.

Leave-one-city-out: predict a city's unit-mean 24-h shape (local SOLAR time, since the cycle is
driven by the sun and not by time-zone legislation) from other cities only.

| band | n | observed amplitude | r (global shape) | RMSE flat | RMSE transferred | vs flat |
|---|---:|---:|---:|---:|---:|---|
| **deep-tropical** | 13 | **1.729** | **0.665** | 0.156 | **0.116** | **26% BETTER** |
| tropical | 13 | 1.328 | 0.620 | 0.083 | 0.084 | no gain |
| subtropical | 10 | 1.311 | 0.137 | 0.077 | 0.099 | **worse** |
| temperate | 10 | 1.289 | 0.223 | 0.076 | 0.092 | **worse** |
| pooled | 46 | 1.37 | 0.515 | 0.0956 | 0.1008 | **5.5% WORSE** |

**Pooled, a transferred diurnal shape is WORSE than assuming no cycle at all**, and it beats
flat in only 57% of cities -- barely above a coin flip. The pooled number is the honest headline
and it is a null.

**But the effect is entirely regime-dependent, and the regime where it works is Kandy's.**
Deep-tropical cities have a large, consistent cycle (amplitude 1.73 against ~1.29 at
mid-latitudes), so there is real shape to transfer; mid-latitude cycles are weak and a
transferred shape mostly injects noise. Selecting donors by latitude band does NOT help
(`same_band` is no better than `global`), so what matters is that the target HAS a strong cycle,
not that the donors are nearby in latitude.

**Two limits that stop this replacing local sensors:**
1. **Phase error: 2.0 h median, NOT the 4 h first reported** -- see the correction below.
2. **Amplitude is damped in transfer** (1.26 against 1.37 observed) -- the same
   regression-to-the-mean that `sharpen_T_diurnal` exists to undo, now measured across 46
   cities rather than inferred at one.

**Consequences.**
- The project's insistence that `Bud0` supplies no usable diurnal cycle is **vindicated for
  mid-latitudes and softened for the deep tropics**: a sensorless Kandy could get r ~ 0.67 and
  26% better than flat, but with a 4-hour phase error and a damped swing.
- **This bears directly on F.46.** `f` depends on the anchor's diurnal AMPLITUDE, and transfer
  damps amplitude by ~8%. A sensorless Kandy would therefore land at a different `f` than the
  FECT-sharpened one -- so the sensorless and two-sensor tiers do not merely differ in
  precision, they differ in the partition they report.
- Gotcha #68 stands: the local sensors are doing real work on the diurnal axis, and no amount
  of cross-city transfer replaces them.


### F.55 correction — the "4-hour phase error" was mostly a metric artefact

Diagnosed on request rather than left standing. `argmax` is the wrong phase statistic here:
**45 of 46 cities are bimodal**, with a median secondary/primary peak ratio of **0.933**, and in
**27 cities the two peaks are within 10%** of each other. `argmax` therefore flips between the
morning and evening peak on the slightest perturbation and reports a large "phase error" that is
really a peak-selection artefact.

Circular cross-correlation is the right statistic. Re-measured:

| statistic | value |
|---|---:|
| median \|argmax error\| (as first reported) | 4.0 h |
| **median \|cross-correlation lag\|** | **2.0 h** |
| median r at lag 0 | 0.515 |
| **median r at best lag** | **0.808** |

So the transferred shape has close to the right FORM (r = 0.81 once aligned) and a modest timing
offset -- not a shape that lands a rush peak in the afternoon.

**And the phase error is regime-split as sharply as everything else:**

| band | \|argmax err\| | **\|xcorr lag\|** | r at lag 0 |
|---|---:|---:|---:|
| **deep-tropical** | 1.0 h | **1.0 h** | 0.67 |
| tropical | 4.0 h | **1.0 h** | 0.62 |
| subtropical | 8.5 h | **7.5 h** | 0.14 |
| temperate | 3.5 h | **8.0 h** | 0.22 |

**In the tropics phase transfers to within an hour. At mid-latitudes it is 7.5-8 h out -- close
to anti-phase.** The physical reading: mid-latitude diurnal PM2.5 is heating- and
boundary-layer-driven with strong seasonality, so a two-year mean shape is weak (amplitude 1.29)
and its phase is near-arbitrary. That, not a failure of transfer, is what produces the pooled
null in F.55.

**Revised consequence for Kandy.** A sensorless deep-tropical diurnal cycle carries roughly a
**1-hour** phase error and r ~ 0.67, not a 4-hour error. That is materially better than F.55
first stated, and it moves the sensorless tier from "supplies no usable diurnal cycle" to
"supplies a usable one with a damped swing". The amplitude damping (~8%) and its knock-on to
`f` via F.46 are unchanged and remain the binding limitation.


## F.56 — ❌ the SECTOR-WEIGHTED emission surface does NOT rank stations better. Not adopted.

`scripts/spatial_pattern_test.py`. The gate was stated before running: the sector surface goes
into production only if it demonstrably ranks a city's own stations better than the shipped
traffic-centrality surface. Swapping one imposed pattern for another is not justified otherwise.

Spearman rank of station mean PM2.5 against the surface at each station's cell; each city tested
against ITS OWN permutation null (2,000 shuffles), never pooled.

| city | n | rho traffic | p | rho sector | p | mix used |
|---|---:|---:|---:|---:|---:|---|
| baoji | 19 | **+0.565** | 0.007 | +0.544 | 0.011 | vehic .35 / heat .65 |
| medellin | 17 | **+0.444** | 0.035 | +0.147 | 0.281 | vehic .85 / burn .15 |
| bogota | 22 | **+0.383** | 0.044 | +0.331 | 0.065 | vehic .80 / burn .20 |
| taian | 12 | +0.363 | 0.125 | −0.004 | 0.511 | vehic .45 / heat .55 |
| kathmandu | 35 | **+0.324** | 0.022 | +0.298 | 0.044 | vehic .40 / heat .10 / burn .50 |
| bazhou | 11 | +0.303 | 0.188 | **+0.413** | 0.115 | vehic .45 / heat .55 |
| xichang | 11 | +0.257 | 0.244 | **+0.395** | 0.117 | vehic .30 / heat .70 |
| yichang | 12 | −0.092 | 0.628 | **+0.232** | 0.246 | vehic .45 / heat .55 |
| chiangmai | 12 | **−0.623** | 0.984 | −0.546 | 0.966 | vehic .35 / heat .10 / burn .55 |

**Traffic-only: median rho +0.324, significant in 4 of 9. Sector: median +0.298, significant in
2 of 9.** The sector surface ranks better in 4 of 9 cities, median delta **−0.021**.

**VERDICT: the gate FAILS. The sector surface is NOT wired into production.** It is neutral on
median and it costs significance at two cities (Medellin 0.035 -> 0.281, Bogota 0.044 -> 0.065).
Held behind `src/modular/emission.py`, tested, unused.

**But it is not worthless, and the pattern of where it helps is informative.** It improves the
three heating-dominated Chinese cities (bazhou +0.11, xichang +0.14, yichang +0.32 -- and
yichang, the recorded industry-misplacement failure, flips from anti-correlated to positive) and
degrades the two Latin American cities where a modest declared burn share (15-20%) dilutes a
traffic pattern that was already working. That is consistent with the `emix` weights themselves
being wrong at Medellin and Bogota rather than with the sector method being wrong -- but `emix`
is a hand-declared prior and this test cannot separate the two.

**Two things this run also establishes:**
- **The spatial axis remains weak on its own terms.** Even traffic-only reaches significance in
  only 4 of 9 cities, consistent with the five prior spatial nulls.
- 🔴 **Chiang Mai is strongly ANTI-correlated (rho −0.62, p 0.98) under BOTH surfaces.** Its PM
  is regional biomass smoke, so proximity to the road network genuinely does not predict a
  dirtier station. This is a second documented anti-correlated city alongside Medellin
  (gotcha #23) and it belongs in the limitations: where the regional term dominates, the local
  emission surface can invert.
- **Kandy is not testable** (2 stations with >= 500 observations) -- which is the project's
  founding condition restated as a measurement.

**What would change the verdict:** inventory-derived `emix` (EDGAR/CAMS sector shares) instead
of hand-declared weights, an industrial proxy for the sector that currently has none, and real
fire data where the FIRMS placeholder is standing in.


## F.57 — DIAGNOSIS of the two weak axes, with the fixable and unfixable parts separated

Run so the model can be improved recursively rather than re-litigated. Hypotheses were tested,
not asserted; two of my own were refuted and one of my tests was degenerate.

### Spatial pattern — the defect is OVER-DISPERSION, and it is calibratable

| city | n | obs CV | pred CV | ratio | rho |
|---|---:|---:|---:|---:|---:|
| bogota | 22 | 0.312 | 0.244 | **0.78** | +0.383 |
| medellin | 17 | 0.195 | 0.279 | **1.43** | +0.444 |
| kathmandu | 35 | 0.186 | 0.267 | **1.44** | +0.324 |
| baoji | 19 | 0.123 | 0.408 | 3.33 | +0.565 |
| taian | 12 | 0.125 | 0.451 | 3.61 | +0.363 |
| chiangmai | 12 | 0.130 | 0.517 | 3.98 | −0.623 |
| bazhou | 11 | 0.093 | 0.386 | 4.16 | +0.303 |
| yichang | 12 | 0.056 | 0.259 | 4.64 | −0.092 |
| xichang | 11 | 0.113 | 0.712 | **6.31** | +0.257 |

**The emission surface predicts 3.6x more between-station contrast than exists** (median
predicted CV 0.386 against observed 0.125), and **`corr(rho, dispersion ratio) = −0.733`** --
the strongest relationship in the diagnosis. The three best-ranking cities are the three least
over-dispersed. This is a **calibration defect, not a structural one**, and it maps onto a
parameter that is already differentiable: the `S^s_exp` exponent in `src/modular/diff_decomp.py`,
whose synthetic gradient (+1.73) was the largest of the five. **Fitting `s_exp` so predicted
dispersion matches observed is a concrete, testable recursive improvement.**

Two further, smaller causes:
- **`corr(rho, observed CV) = +0.467`.** The pattern ranks well only where there IS spatial
  signal to rank. Yichang's stations span a CV of 0.056 -- essentially a flat city -- and no
  pattern can be validated against a flat truth. **Observed between-station CV should be an
  ADMISSIBILITY criterion: below some threshold the spatial claim is not testable, and saying so
  is better than reporting a null.**
- **30 of 151 stations share a grid cell** (20%), which imposes rank ties by construction and
  attenuates Spearman. A finer grid or per-cell aggregation removes it.
- **`corr(rho, n stations) = +0.570`** -- small-n cities are noisy, i.e. the test is
  underpowered at n = 9 cities. See the expansion note below.

### Sub-daily shape — mostly an INFORMATION limit, not a defect

Two hypotheses tested:

1. **Seasonal smearing — REFUTED.** Splitting the annual mean shape into DJF and JJA does not
   rescue mid-latitude transfer: subtropical r goes 0.097 (annual) -> 0.193 (DJF) -> −0.092
   (JJA); temperate 0.009 -> 0.124 -> 0.269. RMSE stays worse than flat in every season. The
   annual mean is not hiding two opposing seasonal cycles.
2. **Solar vs civil time — NOT TESTED; my test was degenerate.** I compared solar time against
   `round(lon/15)`, which is by construction within 30 minutes of solar, so the two agreed
   (r +0.411 vs +0.412) and nothing was learned. A real test needs actual time-zone data, where
   whole countries sit hours off their meridian (all of China on UTC+8, India on UTC+5:30).
   **The hypothesis stands open.**

What remains is an information limit: mid-latitude shapes deviate from flat by only ~7.6%
(flat RMSE 0.076) and are idiosyncratic between cities. There is little transferable signal
because there is little signal.

**The fixable part is the transfer METHOD.** Averaging raw curves across cities with different
phases and peak spacings smears them -- which is precisely why amplitude damps ~8% and 45 of 46
cities are bimodal with near-equal peaks. Transferring **parameters** (amplitude, phase,
peak spacing, morning/evening ratio) and reconstructing the curve, rather than averaging curves,
is the recursive improvement. Predicting amplitude from a covariate (the BLH diurnal range is
the obvious candidate, and it is already in the driver table) rather than by averaging is the
second.

### On expanding the test panels

**Spatial: yes, and it is the binding constraint.** `rho` correlates with station count at
+0.570 and the panel is only 9 cities, so the axis with the least evidence also has the smallest
test. Expansion requires a traffic-centrality surface per city
(`build_xichang_traffic_emission.py --city`), which is an OSM/Overpass build -- bounded work, not
new data. Going from 9 to ~40 cities would make the spatial claim defensible for the first time.

**Diurnal: no.** It already runs on all 46 ingested cities and the answer is clear and
regime-split. More cities would sharpen the mid-latitude null, which is not the useful direction.


## F.58 — spatial test expanded 9 -> 47 cities: NO single emission proxy works everywhere

`scripts/spatial_proxy_scan.py`. Rather than replicate the OSM traffic-centrality build for 37
more cities -- which would enlarge the test of ONE proxy already known to be 3.6x over-dispersed
(F.57) -- four global source proxies were sampled directly at **636 station coordinates across
47 cities**, at the station point and over a 2 km neighbourhood. No grid, no Overpass, minutes
rather than hours.

### Pooled: every proxy is weak

| proxy | median rho | positive in | \|rho\| > 0.5 in | estimable |
|---|---:|---:|---:|---:|
| **population 2 km** | **+0.207** | 70% | 17% | 47 |
| built 2 km | +0.197 | 64% | 13% | 44 |
| population point | +0.152 | 66% | 23% | 47 |
| ntl point | +0.143 | 62% | 17% | 47 |
| built point | +0.124 | 64% | 21% | 47 |
| ntl 2 km | +0.119 | 64% | 17% | 47 |
| fire 2 km | −0.013 | 19% | 4% | 18 |
| fire point | −0.032 | 13% | 4% | 13 |

The best single proxy reaches **rho +0.207**, and no proxy exceeds \|rho\| > 0.5 in more than a
quarter of cities. **The traffic surface's +0.32 on the 9-city panel now looks optimistic** --
that panel was small, valley-selected and mid-latitude-weighted.

### The result that matters: the best proxy is REGIME-SPECIFIC

| band | n | best proxy | rho | worst proxy | rho |
|---|---:|---|---:|---|---:|
| deep-tropical | 13 | population 2 km | **+0.210** | fire point | −0.160 |
| subtropical | 10 | built 2 km | **+0.230** | fire 2 km | −0.320 |
| temperate | 11 | ntl point | **+0.441** | fire point | +0.018 |
| tropical | 13 | fire 2 km | **+0.494** | ntl point | −0.073 |

**Fire is the BEST predictor in the tropical band (+0.494) and the WORST in the subtropical
(−0.320). Night lights are best in temperate (+0.441) and worst in tropical (−0.073).** No fixed
surface can be right in all four.

**This vindicates the multi-source premise and condemns the current implementation at the same
time.** A traffic-only surface is wrong by construction for most regimes; but so is any single
fixed sector weighting, which is why the hand-declared `emix` did not help in F.56. The
weights need to be regime-dependent and evidence-based, not declared per city by hand.

### Caveats, stated at full strength

- **Fire is estimable in only 18 of 47 cities** (13 at point scale) -- most cities have no FIRMS
  detections at all, the same gap that made Kathmandu fall back to a placeholder. The tropical
  +0.494 therefore rests on a handful of cities and should be treated as a lead, not a result.
- Band-level "best proxy" differences come from 10-13 cities each with 6-35 stations. They are
  suggestive of regime-dependence, not a quantification of it.
- All of this is between-station rank on time-averaged means. It says nothing about whether the
  pattern is right hour by hour.

### What it changes

1. The **`emix` weights should be fitted per regime** against exactly this kind of held-out
   station rank, not hand-declared. That is a concrete, registrable next experiment and it now
   has a 47-city frame to run on.
2. **Fire should not be used as a spatial proxy** on current evidence -- it is negative pooled
   and unavailable in 60% of cities. The burn SECTOR may still be real; the FIRMS SURFACE is not
   a usable spatial allocator for it.
3. The honest ceiling for the spatial axis, on the largest frame the project has assembled,
   is **rho ~ 0.2 pooled**. Any claim of fine-scale spatial skill must live inside that number.


## F.59 — ❌ S1: fitted regime-specific emission weights do NOT beat a single proxy. Not adopted.

Registered as experiment S1 in `prereg_modular_validation_v2_2026-08-18.md` before running, with
the prior published: *"modest or no gain is the expected outcome... a null would be consistent
with the five prior spatial nulls."*

Leave-one-city-out **within band**, weights non-negative and summing to one, scored on the
held-out city's stations.

| band | n | fitted | population 2 km | equal-weight | fitted − pop2 |
|---|---:|---:|---:|---:|---:|
| temperate | 11 | **0.434** | 0.169 | **0.434** | +0.265 |
| subtropical | 10 | **0.248** | 0.108 | 0.178 | +0.140 |
| deep-tropical | 12 | 0.165 | **0.266** | 0.248 | **−0.101** |
| tropical | 12 | −0.046 | 0.019 | **0.145** | **−0.065** |
| **pooled** | **45** | **0.203** | **0.207** | **0.202** | **−0.004** |

- **S1-G1 FAIL** — fitted (0.203) does not beat population 2 km (0.207) pooled.
- **S1-G2 FAIL** — deep-tropical loses 0.101 and tropical 0.065, both beyond the 0.05 bound.
- **S1-G3** — weights reported in full below; none collapses onto a single proxy, all are
  diffuse (0.03-0.34), which is itself the diagnosis: there is little signal to apportion.

**The decisive comparison is fitted vs EQUAL-WEIGHT, not fitted vs population.** Pooled they are
0.203 and 0.202 -- identical. In the temperate band, equal weights score **exactly** what the
fit scores (0.434 both). So where multi-proxy helps, what helps is *using more than one proxy at
all*, not *choosing the weights*. And in the two tropical bands fitting is actively worse than
equal weights (0.165 vs 0.248; −0.046 vs 0.145) -- it overfits 6 weights to 10-12 cities.

**Per the registered stopping rule the fitted weighting is NOT adopted.** The hand-declared
`emix` stays and F.56's verdict stands.

**A limitation that bears on the one band with a real lead.** Fire had to be dropped from the
fit: only **27 of 47** cities have all eight proxies finite, against 45 without fire. So the
tropical band -- where F.58 found fire the best single proxy at +0.494 -- was fitted *without*
the proxy that mattered there, and it is also the band where the fit did worst. That is not
evidence against regime-specific weighting; it is evidence that the fire surface's 60%
unavailability blocks the test.

**Published prior, scored honestly:** I predicted modest-or-no gain (**correct**) and that
temperate was the most likely band to gain (**correct**, +0.265). The pooled null was expected,
not discovered.

**Where this leaves the spatial axis.** Three surfaces have now been tested on this frame --
traffic-centrality (rho +0.32 on 9 valley cities, F.56), single global proxies (rho +0.21 on 47
cities, F.58), and fitted regime weights (rho +0.20, here). **They agree on a ceiling near
rho ~ 0.2 and none of them moves it.** The constraint is not the surface; five nulls, plus these
three, now say the same thing from different directions.


## F.60 — 🔴 A LOCAL SPATIAL NETWORK DOES NOT PREDICT ITS OWN HELD-OUT STATIONS

Prompted by the question "do cities that HAVE a local spatial network work as expected?" -- and
it exposed that `Bud4`, the rung where the registry says `P` becomes estimable, had been
declared but **never exercised**. The ladder only ever ran `Bud0` to `Bud3`.

**The test.** 30 cities with >= 12 stations. Leave-one-station-out: predict each station's mean
PM2.5 from the OTHER stations of the same city by inverse-distance weighting -- a local network
used as a network, no physics, pure observation. Compared against the city mean (flat) and
against the imposed population proxy.

| predictor | median rho | notes |
|---|---:|---|
| **imposed population proxy** | **+0.188** | external, no local observation |
| IDW from the city's own stations | **+0.059** | a real local network |
| nearest-neighbour station | +0.014 | |

| | |
|---|---:|
| RMSE skill of IDW vs assuming the city mean | **−0.092** (WORSE than flat) |
| cities where the network beats flat | **7 of 30** |
| median nearest-station spacing | **4.1 km** |

**At 4 km spacing, one station's long-term mean cannot be predicted from its neighbours.** The
observational network performs WORSE than assuming the city is spatially uniform, and worse than
an imposed global population raster that never saw a single local measurement.

### Why this reframes the whole spatial axis

Between-station differences in long-term mean PM2.5 are **not a smooth field sampled at points**.
They are dominated by micro-siting -- kerbside against courtyard against rooftop -- which is
sub-grid at 1 km and not spatially interpolable at 4 km. That single fact retrospectively
explains a long list of separate puzzles:

- the five spatial nulls;
- Medellin's anti-correlation with terrain (gotcha #23) and Chiang Mai's rho −0.62 (F.56);
- the rho ~ 0.2 ceiling that three unrelated surfaces converged on (F.56, F.58, F.59);
- and F.47's observation-operator finding that the point-vs-area offset is **sub-grid**, not
  resolved-scale.

They are all the same phenomenon seen from different angles.

### 🔴 This weakens a recommendation I have made repeatedly

I have been arguing that a local spatial network -- the CEA passive NO2 archive -- is THE lever
for the spatial axis. **On this evidence a network of point monitors at kilometre spacing would
not deliver a coherent spatial field**, because such networks do not do so anywhere in the
47-city frame. The recommendation needs qualifying: NO2 remains valuable for the `f` partition
and as a local activity tracer (F.45), but it should not be sold as the fix for `P_local`.

### Caveats, and they are real

- This tests **2-year station means**. Daily or hourly spatial coherence could be higher, since
  a synoptic episode lifts every station together. The model's `P_local` is however
  predominantly a time-averaged pattern, so the time-averaged test is the right first one.
- The comparison is not symmetric: the population proxy carries external information while IDW
  sees only ~11 neighbouring points.
- **It is not universal.** 7 of 30 cities do beat flat, some strongly (rho 0.81 with 42% RMSE
  skill; 0.76 with 39%). Something distinguishes them and it is not obviously station count or
  spread. Worth a follow-up: if the distinguishing feature is identifiable in advance, it
  becomes an admissibility condition for claiming spatial skill at all.

### Consequence for the specification

`Bud4` in `src/modular/budgets.py` asserts that a spatial network makes `P` estimable. **That
assertion is now unsupported and must be marked as such** -- it was a design assumption, and the
first test of it fails. The budget ladder's other rungs are validated; this one is not.


## F.61 — R2/R3: adding the LUR predictor set, ROADS INCLUDED, does not move the spatial ceiling

Full predictor set built as R1 of the remediation plan: **636 stations, 47 cities, 67 columns** --
road length by class at 50/100/300/500/1000 m, distance to nearest major road, NDVI, Hansen tree
cover, JRC water, ESA land-cover fractions, GHS built volume (total and non-residential),
population and night lights, each at 100/300/1000/2400 m. GEE 47/47, OSM 47/47, zero failures.

### R3 — transferable LUR (leave-one-CITY-out), the question that matters for Kandy

| band | n | LUR | population baseline |
|---|---:|---:|---:|
| temperate | 11 | **0.458** | 0.275 |
| deep-tropical | 13 | 0.236 | **0.259** |
| subtropical | 10 | 0.234 | 0.212 |
| tropical | 13 | 0.145 | 0.105 |
| **pooled** | **47** | **+0.275** | **+0.245** |

Difference **+0.025**, 95% CI **[−0.014, +0.164]** -> **R3-G1 FAIL**.

**🔴 The decisive number: adding roads moved pooled rho from +0.273 to +0.275.** The
GEE-only run (no roads) and the full run are indistinguishable. The literature's strongest
predictor -- "major roads within 100 m" -- **buys essentially nothing here**, even though forward
selection does pick road variables first (`road_minor_50` and `road_major_500` are among the six
most-selected).

**This substantially refutes the missing-predictor hypothesis I raised in the remediation plan**,
and correspondingly **restores support for the ceiling**: rho ~ 0.2-0.28 now survives the
addition of the predictor set that was supposed to break it. The ceiling moves back from
"hypothesis" to "supported finding" -- this time on adequate instrumentation.

One exception worth keeping: the **temperate** band gains materially (0.458 vs 0.275). The
**deep-tropical band -- Kandy's -- is the one band where LUR LOSES to a plain population raster**
(0.236 vs 0.259).

### R2 — local LUR is NOT ANSWERABLE on this frame, by either method

| variant | pooled median held-out R2 | rho |
|---|---:|---:|
| ridge, full predictor set | **−0.194** | −0.191 |
| forward selection, <= 3 predictors | **−2.350** | +0.004 |
| forward selection, cities with >= 20 stations (n = 5) | −0.158 | |

Both are catastrophically negative, and the classical forward-selection variant is *worse* than
ridge -- selection instability on 11 training points. **R2-G1 fails, and it fails for reasons of
power, not atmosphere.** I set that gate at 0.30 by importing a threshold from studies using
40-80 sites per city without checking our frame supports it; our median is 12 and only 5 cities
reach 20. **R2 as specified was unanswerable from the start.**

### The structural reason our frame is weaker than the LUR literature's

Published LUR campaigns **site monitors deliberately across land-use contrast** -- that is the
design. Regulatory and low-cost networks are sited for compliance and population exposure, not
to span a predictor space. So our 636 stations are not a LUR design; they are a convenience
sample that happens to have coordinates. That limits R2 and R3 in a way no additional predictor
can fix, and it should be stated whenever the comparison with published R2 = 0.43-0.83 is made.

### Standing corrections, updated

- The **ceiling claim (F.56/F.58/F.59) is REINSTATED** as supported, having survived a
  proper predictor set. My downgrade of it in the remediation plan was the right call on the
  evidence then available and is now reversed by the evidence.
- **F.60's withdrawal STANDS**: interpolation and regression are still different things, and
  the LUR literature still shows regression works where interpolation does not -- on
  purpose-designed networks. Ours is not one.
- **R4 (`Bud4` as recalibration) is now much less promising.** If a transferred LUR barely beats
  a population raster, local recalibration of it has little to recalibrate. The CEA NO2
  recommendation stays qualified for spatial purposes; its value for `f` and as an activity
  tracer (F.45) is unaffected.


## F.62 — ❌ R5: decomposing the diurnal cycle does not rescue it. The dilution term is ~zero.

Final item of the 2026-08-19 remediation plan. 46 cities with both a PM2.5 diurnal shape and a
24-point ERA5 boundary-layer climatology (48 pulled, 0 failures).

Model, in logs because the BLH cycle spans ~40x:
`log P(h) = a * log(BLH_ref / BLH(h)) + e(h) + const`, fitted leave-one-CITY-out, with the
target supplying its OWN BLH curve (reanalysis, no local measurement, so Bud0-admissible).

| band | n | flat | whole-shape | decomposed | r(decomposed) |
|---|---:|---:|---:|---:|---:|
| deep-tropical | 13 | 0.1563 | **0.1159** | 0.1192 | 0.627 |
| tropical | 13 | 0.0832 | 0.0838 | 0.0845 | 0.599 |
| subtropical | 10 | **0.0769** | 0.0991 | 0.1010 | 0.130 |
| temperate | 10 | **0.0759** | 0.0917 | 0.1021 | 0.210 |
| pooled | 46 | **0.0956** | 0.1008 | 0.1010 | — |

- **R5-G1 FAIL** — decomposed is **5.6% worse than flat**, against the whole-shape method's
  5.5% worse. No improvement whatsoever.
- **R5-G2 FAIL** — deep-tropical degrades from +25.8% to +23.7% better than flat.
- Both methods beat flat in the same **26 of 46** cities.

### 🔴 The diagnostic that explains it: the fitted dilution exponent is 0.054

`a = 0.054` against 1.0 for pure inverse-BLH dilution. **The boundary layer's ~40-fold diurnal
swing produces almost no diurnal swing in city-mean PM2.5** (observed amplitude ~1.37x). So
there is no large physical component to peel off and transfer -- the premise of the
decomposition is empirically absent.

**Why this is coherent with the project's own model rather than a surprise.** In the additive
decomposition `PM = B + local`, only the LOCAL increment is diluted by the local boundary layer;
the regional background `B` is already well-mixed through a deep layer and does not dilute with
it. Where `B` is the larger term -- which F.43's `f ~ 0.48` says is roughly half of Kandy and
more elsewhere -- the diurnal dilution signal is buffered by construction. Emissions also peak
when the boundary layer is shallowest (morning and evening), so the two effects partly cancel in
the observed cycle.

### The remediation programme is now complete, and it is a set of nulls

| item | outcome |
|---|---|
| R1 predictor build | done: 636 stations, 47 cities, roads + 14 GEE predictors at 4-5 radii |
| R2 local LUR | **not answerable** -- median 12 stations vs 40-80 in published LUR |
| R3 transferable LUR | **FAIL** -- roads moved pooled rho from +0.273 to +0.275 |
| R4 `Bud4` recalibration | deprioritised -- nothing left to recalibrate |
| R5 diurnal decomposition | **FAIL** -- dilution exponent 0.054, no physical component to transfer |

**Both weak axes now have ceilings that survive proper instrumentation**, which is a stronger
statement than the project could make before: the spatial ceiling (rho ~ 0.2-0.28) survived the
addition of the literature's strongest predictors, and the diurnal ceiling survived a physically
motivated decomposition using each city's own boundary-layer physics.

**What remains true and useful:** the deep-tropical diurnal cycle DOES transfer (+25.8% better
than flat, r 0.63, ~1 h phase error) -- and that is Kandy's regime. The failure is at
mid-latitudes, where the cycle is weak (amplitude 1.29) and idiosyncratic.


## F.63 — ❌ Colombo does NOT substitute for a regional network at Kandy: the highlands decouple them

Tested because F.54 measured that an independent network at a median **89 km** recovers **75%**
of the background rung -- the largest gain in the whole programme -- and Sri Lanka turns out to
have three OpenAQ locations, all inside that admissible window:

| location | distance from Kandy | class | record ends |
|---|---:|---|---|
| Colombo (AirNow) | **93.4 km** | reference | 2025-04 |
| US Diplomatic Post, Colombo | 95.9 km | reference | 2025-03 |
| Jaffna (Clarity) | 272.8 km | low-cost | 2026-05 (live) |

Colombo sits almost exactly at the F.54 median donor distance, is reference-grade, and **its
data was already on disk** (1,661 daily rows, 2019-01 to 2025-04, from the old Embassy
out-of-domain test). If a donor were going to work anywhere, it was this one.

### It does not work

A skill test at Kandy would be circular -- `T(t)` is FECT-calibrated (gotcha #68) -- so the
question tested is the one prior to skill: **does a donor 93 km away share air-mass variability
with Kandy?** Observations only, no model.

| | |
|---|---:|
| Kandy (FECT) vs Colombo, daily | **r = 0.604** (Spearman 0.651, monthly 0.673), 937 days |
| benchmark: 20 donor/target pairs in the 47-city frame | median **r = 0.909** |
| benchmark at 60-130 km (n = 10) | median **r = 0.923** |
| Kandy-Colombo percentile | **0th -- below every benchmark pair** |

**Attenuation checked, because the comparison is not like-for-like.** Benchmark pairs are 10+
station city-means on both sides; Kandy is a 2-sensor low-cost mean. The two FECT sensors
correlate at r = 0.603 with each other (Spearman-Brown reliability 0.752), so the corrected
upper bound is **r ~ 0.70** -- still the weakest pair in the set. ⚠ That correction rests on
only **35 overlapping sensor-days** and is therefore imprecise; it is the right adjustment, not
a precise one.

**The physical reading.** Colombo is coastal and at sea level with marine inflow; Kandy is
inland and elevated behind the central highlands, and during the south-west monsoon the two sit
on opposite sides of that barrier -- Colombo windward and wet, Kandy leeward. The highlands
decouple them. F.54's 75% recovery was measured on pairs correlating at ~0.92; at 0.60-0.70 far
less should be expected. Jaffna is worse on both axes: 273 km (where F.54 recovery had already
fallen to ~51%) and low-cost rather than reference.

### Consequence

**There is no free substitute for a regional network near Kandy.** The background rung stays
imposed rather than observed, and **NBRO remains the highest-value acquisition with no local
alternative** -- which is worth knowing precisely because the formal data routes are slow.

Do not re-propose Colombo as a background donor. It is admissible by distance and useless by
correlation, and the reason is topographic rather than fixable.

**Ranking of the blocked data, now measured rather than assumed:**
1. **NBRO (regional background)** -- highest value, no substitute (F.54, this entry).
2. **CEA reference monitor** -- closes W5, tightens `f`'s +/-0.05 (F.46), and adjudicates the
   pre-registered F.25 prediction. Bounded but real.
3. **CEA passive NO2 (spatial)** -- **demoted**: F.60/F.61 show a local spatial network does not
   make `P_local` estimable. Its value is the `f` partition and activity tracing (F.45), not
   the spatial field.


## F.64 — 🟢 W5 CORROBORATED at Akurana by a BAM-anchored study, and three further constraints extracted

Source: **Dhammapala, Basnayake, Premasiri, Chathuranga, Mera (2022)**, *PM2.5 in Sri Lanka:
Trend Analysis, Low-cost Sensor Correlations and Spatial Distribution*, AAQR 22(5), 210266
(open access). Read in full from `references/papers/aaqr-21-10-oa-0266.pdf`.

**This is the first time the project's own ground truth has been checked against a
reference-grade instrument.**

### 1. The FECT Akurana sensor appears IN this paper, BAM-anchored

The authors co-located PurpleAir and Atmos sensors with the **US Embassy BAM** (a Federal
Equivalent Monitor) in Colombo, derived correction factors, and applied them to six other
PurpleAir sensors around Sri Lanka -- **one of which is Akurana**, the project's own sensor 12451.

| source | Akurana daily PM2.5 |
|---|---|
| Dhammapala, BAM-anchored PA correction (2019-06..2021-07) | **~18-19** (read from Fig. 9a boxplot) |
| **project FECT 12451, full record** (2018-07..2026-04, 884 days) | **median 15.0, mean 17.8** |

**These agree.** W5 -- the largest unverified link in the chain -- moves from *unvalidated* to
*corroborated at Akurana*. ⚠ Caveats: different periods, and the paper's value is read off a
boxplot, not a printed number.

**🔴 A false alarm I nearly recorded.** Restricting to the paper's exact window gave a project
Akurana median of **9.5** against their ~18-19, which looked like a 2x calibration failure. That
window contains only **35 overlapping days** for this sensor. The full record removes the
discrepancy entirely. **Second time this session a ~35-day sample nearly produced a wrong
conclusion** (the other was the FECT inter-sensor reliability in F.63). Thin overlap windows in
this project are a recurring trap.

### 2. Their published PurpleAir correction, for Sri Lanka, BAM-anchored (their Table 2)

    PurpleAir daily   PM = 0.517 x SensorPM - 0.162 x RH% + 13.5
    PurpleAir hourly  PM = 0.525 x SensorPM - 0.191 x RH% - 0.154 x T degC + 20
    Atmos daily       PM = 0.913 x SensorPM - 3.6

They also report that PurpleAir's selectable **"Woodsmoke" (Australian) conversion** lands within
**4.2%** N-RMSE of their own factor, and US EPA's within 5.9%. A usable, citable, locally-derived
alternative to the project's transferred LCS slopes.

### 3. 🔴 The Kandy source mix is contradicted by their Table 1

They tabulate a **Kandy (Katugastota) source-apportionment study** (Seneviratne *et al.*, 2017,
covering 2012-2014):

| source | Kandy |
|---|---|
| **traffic** | **8%** |
| biomass burning | identified, not quantified |
| industry | identified, not quantified |
| sea salt | 3% |
| road dust / soil | 4% |

The project's `emix` for Kandy is **`vehic = 0.85`**, and CLAUDE.md states "Kandy ~90% vehicular"
with W6 recorded as **CLOSED / corroborated** (F.23). **A published PMF study at Kandy puts
traffic at 8%.** The column is incomplete -- biomass and industry are unquantified, so the
percentages do not sum -- and the study predates the record by a decade. But the tension is
large enough that **W6 should be REOPENED**, and the ~90% figure should not be restated until
its provenance is re-checked against this source.

### 4. Two further usable constraints

- **Nawalapitiya** (rural Central Province, ~25 km from Kandy, "little urban influence") reports
  **~13 ug/m3** with the lowest diurnal profile of the six PA sites. This is the closest thing to
  a **rural background reference in Kandy's own airshed** the project has found -- relevant to
  F.63, which established that coastal Colombo cannot serve that role.
- **Long-range transport adds ~8 ug/m3** on average at Colombo (trajectory-cluster difference),
  with Bangladesh/India air masses up to 45 ug/m3 -- an independent external number for the
  transboundary contribution.

Also noted: Colombo BAM annual means **31.9 (2018), 23.5 (2019), 19.5 (2020)**; NBRO operated a
temporary BAM at Colombo Municipal Council Nov 2020-Mar 2021; and the paper publishes a kriged
**1 km annual PM2.5 map of Sri Lanka** with an interactive supplement.

**What this does NOT provide:** daily time series. The regional-background rung (F.54/F.63)
remains open -- Nawalapitiya is a lead, not a dataset.

## F.65 — 🟢 TWO independent Kandy point records recovered from the literature; the model is bracketed by them (2026-08-22)

Two of the three papers the user supplied carry **PM2.5 measured in Kandy**, at sites that are
neither of the FECT sensors. Until now the only non-FECT Kandy observation in the project was
the single KOALA year (2019). This raises that count to three, and covers **2021–2024**.

### Record 1 — NBRO, Kandy (KAN), 24-h, 2021 and 2022

Nirmani *et al.* (2025), *CLEAN — Soil, Air, Water* 10.1002/clen.70051, Table 1. Obtained from
NBRO by official request; **N = 360 days in each year**, i.e. near-complete.

| | 2021 | 2022 |
|---|---:|---:|
| observed mean | **19.6** | **22.7** |
| observed median | 18.0 | 21.0 |
| observed max | 44 | 75 |
| **model, NBRO-Kandy-1 pixel** | **19.74** | **22.11** |
| model area mean | 17.08 | 18.76 |

**The model reproduces the observed annual mean at that pixel to +0.7% (2021) and −2.6% (2022)**,
and reproduces the observed interannual step (+2.4 modelled vs +3.1 observed). This is the first
time the model's *field* — not its basin mean — has been checked against a Kandy observation at
a location that played no part in building it. The pixel value is 15.6% above the area mean; the
whole of that lift comes from imposed physics (`S_emit` × confinement), never fitted to any Kandy
station, so the agreement is a genuine out-of-sample test of the spatial pattern's **magnitude**
at the core. It is consistent with the area-vs-floor geometry of gotcha #51.

**Three caveats, all material.**
1. ⚠ **The station coordinate is an assumption.** The paper gives no coordinates. I used NBRO
   "Kandy 1" (7.2939 N, 80.6414 E) from the live-network record. Sensitivity: every pixel within
   3 km of the city centre lies in **15.8–20.8** (2021) and **17.2–23.3** (2022), so the
   observation sits at the upper end of the plausible-pixel range in both years but the match is
   not knife-edge. A non-core station would make the model too low.
2. ⚠ **Instrumentation is unknown** — the paper states explicitly that NBRO supplied no
   instrument or protocol details. It cannot be called reference-grade.
3. Two numbers, not a series. **No daily r is possible from this source.**

**Seasonal cross-check:** Nirmani reports KAN's 2021 maximum monthly mean in **April (29.4)**;
the model's peak month at that pixel is **March (33.3)**, with April 23.9. Gross shape agrees
(Feb–Apr high, Jun–Sep low ~10) with the peak **one month early** in the model.

### Record 2 — a low-cost sensor at Kandy, BAM-calibrated, Nov 2022 – Feb 2024

Attanayake, Senarathna, … Bowatte (2025), *J. Hazard. Mater. Adv.* 19:100782, Table 1.
**Kandy site 7.2731 N, 80.6117 E**, 164 daily points, **mean 19.49**, SD 9.32, range 4.99–52.09.

| | obs | model, that pixel | model area |
|---|---:|---:|---:|
| 2022-11-02 → 2024-02-29 | **19.49** | **25.01** | 22.16 |
| anchored portion only (→2023-12) | — | 24.07 | — |

**Here the model runs +28% high.** The two observational records therefore **disagree with each
other by more than the model disagrees with either**: the LCS window is seasonally loaded toward
the high season yet reads *below* NBRO's 2022 annual mean. The model puts the two sites within
**2–3%** of one another (matched windows), so this is not a spatial-pattern failure the model
could repair — it is a disagreement between two observation records.

⚠ The 164 points are a **clear-sky subset** of 485 calendar days (PlanetScope cloud filtering),
and Table 1's two-row-per-site layout leaves the train/test split ambiguous (a second row reads
12.41). Treat 19.49 as indicative, not as a period mean.

### 🔴 The standing picture this creates

Of four independent Kandy point records, **three sit below the model** (FECT Hantana ~+44%,
FECT Akurana per F.64, RF-CNN LCS +28%) **and one matches it** (NBRO). The three low ones are
all low-cost sensors carrying a downward calibration correction (gotcha #37; Dhammapala's
`0.517 × sensor − 0.162 × RH + 13.5`); the one that matches has an undocumented instrument. This
is **not** resolvable from the literature, and it is a **level** question — the axis the
programme calls strong. It should be stated as an open discrepancy, not resolved by choosing the
record that agrees.

### ⚫ ACQUISITION LEAD — WITHDRAWN THE SAME DAY: the Kandy BAM is defunct

Attanayake *et al.* calibrate their network against **BAM-1020 monitors at the American Club,
Colombo and at Torrington Park, Kandy**. A regulatory-grade instrument in Kandy city appears in
no previous data survey in this project. It is operated within the Peradeniya/NIFS–Duke
collaboration (Bowatte, Senarathna, Bhave, Bergin, Carlson) — **the user's own university**.
Data availability is "on request". This is a **cheaper and closer route than CEA**, and unlike
NBRO it would supply an instrument-documented series at a known Kandy location.

**⚫ CORRECTION, same day (user):** the Torrington Park instrument is **no longer operating**.
The lead is withdrawn. It remains valuable as **provenance** — it is why the RF-CNN Kandy series
and Dhammapala's PurpleAir correction are traceable to a reference standard at all — but it is
not a data route. **CEA is the only route to a Kandy reference monitor**, which promotes the CEA
letter from one option among several to the single acquisition that can close **W11** (the level
discrepancy this entry opened) and **W6** (F.66) together. Recorded so the lead is not
re-proposed from this entry later.

## F.66 — 🔴 W6 REOPENED: traffic is 7.6% of Kandy's PM2.5 mass, and biomass burning is 14.1% (2026-08-22)

F.64 flagged a secondary table putting Kandy traffic at 8%. **The primary source has now been
read** — Seneviratne *et al.* (2017), *AAQR* 17:476–484, doi:10.4209/aaqr.2016.03.0123, the same
study CLAUDE.md already cites in support of the regional-dominated partition.

GENT stacked-filter sampler, ~137 fine-fraction samples, weekdays, **23 Jun 2012 – 20 Oct 2014**,
at the Department of Meteorology station in **downtown Katugastota** (~4 km N of Kandy centre).
EDXRF + smoke-stain-reflectometer BC, EPA PMF v5, five factors:

| PMF factor | share of mean fine mass |
|---|---:|
| soil / crustal | 3.8% |
| sea salt | 3.2% |
| **automobile traffic** (S, Br, Zn, Pb, BC) | **7.6%** |
| **biomass burning** (K, Si, BC, organic) | **14.1%** |
| metallurgical industry (Kandy brassware) | identified; share not stated in text |

### What this does and does not contradict

**It does not contradict F.23.** F.23 measured the *timing* of the activity-responsive local
component via the holiday instrument (rush/off-peak effect ratio **3.67×**, peaks at 07:00 and
17:00–20:00) and stated in its own caveats that it "bounds the **timing** of the local component
without bounding its total magnitude". A vehicular *timing* signature and a modest vehicular
*mass* share are compatible: traffic can dominate the part of the signal that responds to human
activity while contributing a minority of the mass.

**It does contradict the way the figure has been stated.** "Kandy ~90% vehicular" appears in
CLAUDE.md, in the `emix` entry (`vehic = 0.85`), and in the diurnal-profile provenance. Read as a
share of PM2.5 mass it is **wrong by an order of magnitude**, and it is wrong in a specific
direction: **biomass burning is roughly twice traffic** at Kandy, and the CPF points south toward
the Temple of the Tooth — incense and oil lamps — plus open burning, neither of which follows the
road network.

Arithmetic worth stating: with the coherence-capped partition **f ≈ 0.48**, traffic at 7.6% of
total mass is about **16% of the local increment**, not 85%.

### Consequences

1. **W6 moves from CLOSED/corroborated to OPEN, with a corrected reading.** The defensible
   statement is: *traffic is the dominant driver of the local increment's sub-daily **timing**
   (measured, F.23); it is a minority of local PM2.5 **mass** (measured, this entry).* The
   "~90% vehicular" phrasing must not be restated anywhere.
2. **This is the strongest case yet for wiring the sector-weighted `S_emit`** (built and tested,
   F.50, not in production). Kandy's `emix` should carry a substantial burning sector rather than
   `vehic ≈ 0.85`. ⚠ But note the measured spatial ceiling (F.56/F.61): three emission-surface
   variants have already failed to move ρ, so this is a **correctness and honesty fix, not an
   expected skill gain** — and it must not be sold as one.
3. **Kandy's FIRMS problem is the Kathmandu problem.** F.50 recorded that Kathmandu returns zero
   FIRMS detections because kilns burn continuously rather than as open flame. Incense, oil lamps
   and domestic open burning at Kandy are equally invisible to FIRMS, so a burning sector here
   has **no admissible proxy** either. That is a limitation to declare, not to engineer around.

### ⚠ The site is Katugastota, not the urban core — raised by the user, and it matters

The PMF apportions the mass measured **at one fixed point**: the Department of Meteorology
station in downtown Katugastota, roughly 4 km north of the Kandy core. It is not a district
aggregate, but neither is it the congested core the model's `S_emit` peak represents (Kandy
lake, the Temple of the Tooth, the bus stands). A core-sited PMF would plausibly return a
**higher** traffic share, and the study's own CPF for the traffic factor points to main roads
within 5 km of the site.

Two things stop this from rescuing the ~90% figure. First, the gap is an order of magnitude, and
no plausible core-vs-suburb gradient closes it — the model's own measured within-city contrast
is only about ±10%. Second, the **biomass factor's CPF points south, toward the Temple of the
Tooth**, and the paper attributes it to incense, oil lamps and open burning: the burning source
is being traced *toward the core*, not away from it into the rural district. So the correct
reading is that **7.6% bounds Katugastota rather than the core**, while the direction of the
error is more likely to raise traffic somewhat than to raise it sixfold.

This is now the clearest argument for the acquisition in F.65 — a core-sited instrument would
settle both the level discrepancy and this source-mix question at once.

**Further caveats, stated so they are not lost:** 2012–2014, a decade before the modelled
record; weekday-only sampling; the paper itself notes the traffic contribution "dropped
substantially" after January 2013 following a change to Kandy traffic regulations; and the
quantified factors sum to well under 100%, so an unapportioned remainder exists, part of which
the authors attribute to long-range transport landing inside the biomass factor.

## F.67 — ⚠ provenance: Nirmani's meteorology is reanalysis, not Sri Lankan station data (2026-08-22)

The user supplied the meteorological dataset Nirmani *et al.* (2025) cite (Kaggle
`rasulmah/sri-lanka-weather-dataset`). Inspected: **30 cities, 2010-01-01 → 2023-06-17**, with
the **Open-Meteo / ERA5 daily schema** (`weathercode`, `et0_fao_evapotranspiration`,
`shortwave_radiation_sum`, sunrise/sunset) and coordinates snapped to a 0.1° grid — Kandy at
**7.3 N, 80.6 E, elevation 510 m**.

It is **reanalysis, not observations**. Two consequences:

1. **No new information for this project.** ERA5 is already ingested natively at finer resolution,
   with WindNinja providing the terrain-resolved wind field. Nothing here is additive.
2. **It weakens Nirmani's local-source attribution at Kandy specifically.** Their CBPF analysis
   assigns local sources by wind speed and direction; for a station in a steep valley basin, a
   0.1° reanalysis wind cannot resolve channelled or drainage flow — the precise deficiency that
   motivated WindNinja here (gotcha family around `A_transport`). Their **concentration** numbers
   (F.65) stand on their own; their **directional source inference** for Kandy should be treated
   as weak evidence.

This does not affect F.65: Table 1's PM2.5 statistics come from NBRO, not from this dataset.

## F.68 — 🟢 A 25-site Kandy transect measured the spatial ceiling's CAUSE: the traffic signal is real and it is SUB-GRID (2026-08-22)

`references/papers/162-1-1080-1-10-20090108.pdf` — Elangasinghe & Shanthini (2008),
*J. Natl. Sci. Found. Sri Lanka* **36**(3):245–249. High-volume sampler (Envirotech APM 460,
cyclone attachment), PM10 on glass microfibre, **25 sites in and around Kandy**, 3-hour samples
**11:00–14:00**, dry days, **Jan 2004 – Jun 2006**, inlet at 1.5 m breathing height, with a
**traffic count taken at every site**.

This is the **densest spatial sampling of Kandy that exists**, and the project had never seen it.

### The measurement

| site | context | traffic (veh/h) | PM10 (µg/m³) |
|---|---|---:|---:|
| 4.2 Katugastota junction | A9, congested | **2640** | **340** |
| 3.1 Gatambe temple | Kandy–Peradeniya road | 1785 | 230 |
| 4.1 Kadugannawa bend | A1, climbing, uncongested | 1260 | 220 |
| 3.2 Botanical Gardens **entrance** | on the road | — | **110** |
| 2.1–2.3 in-city, inside school grounds | off-road, urban | — | **25–40** |
| 5.1–5.3 rural schools | <1 veh/min | — | **10–20** |
| 5.5 Botanical Gardens, **300 m from the road** | off-road, same garden | — | **4** |

**PM10 vs traffic intensity: R² = 0.82.** Seven of 25 sites exceed the 150 µg/m³ USEPA daily
standard on a 3-hour midday sample.

### 🟢 Why this matters more than any other Kandy record found this year

**110 → 4 µg/m³ over 300 metres, inside one botanical garden.** That is a ~27× decay across less
than a third of one model grid cell.

The programme has established a spatial ceiling of **ρ ≈ 0.2–0.28** six independent ways
(F.56/F.58/F.59/F.61) and explained it as *"regulatory and low-cost networks are convenience
samples, not a LUR design"*. That explanation was inferred from a 47-city panel. **This is the
first direct, local, quantitative measurement of the actual cause**, and it is a stronger and
more defensible statement:

> Kandy's within-city PM signal is **enormous** — a factor of tens — but its decay length is
> **tens to hundreds of metres**. A 1 km grid cell integrates over exactly that decay. The
> spatial pattern the model cannot recover is not absent from the city; it is **sub-grid by
> construction**, and no predictor at 1 km can recover it.

This converts the ceiling from *"our data are inadequate"* to *"the quantity is not defined at
the resolution we model"* — a change-of-support statement, which is precisely what the
observation operator in `MODEL_SPECIFICATION.md` §10.1 exists to express. It also retrospectively
justifies `Bud4`'s demotion (F.60/F.61): a spatial network of roadside monitors cannot make a
1 km `P` estimable, because the monitors and the grid cell are not measuring the same thing.

### ⚠ This does NOT resolve W6 — and must not be used to

Traffic explains **82% of the roadside PM10 spatial variance** here; Seneviratne 2017 puts
traffic at **7.6% of ambient PM2.5 mass** at a fixed suburban site (F.66). These are **not in
conflict and not the same quantity**: different pollutant (PM10 carries a large coarse road-dust
fraction that PM2.5 does not), different geometry (kerbside at 1.5 m vs ambient), and different
measurand (**variance explained across sites** vs **share of mass at one site**). Anyone tempted
to close W6 by citing R² = 0.82 is comparing a spatial-variance statistic with a mass fraction.

### A second, weaker use: an ambient bracket

The authors nominate their off-road urban sites as background: **25–40 PM10** in-city, **10–20**
rural. At a typical Sri Lankan urban PM2.5/PM10 of ~0.5–0.6 that implies roughly **13–24 µg/m³
PM2.5 in-city** and **5–12 rural** — which brackets the model's 17–21 basin mean. ⚠ Treat as
indicative only: the ratio is assumed rather than measured here, and the record is 2004–2006,
roughly fifteen years before the modelled period.

### Caveats, stated so they are not lost

PM10, not PM2.5 · **3-hour midday samples only** — and 11:00–14:00 spans the model's measured
diurnal **trough** (F.38), so these roadside values are high despite being drawn from the
cleanest hours of the day · dry days only · 2004–2006 · single 3-h sample per site, so no
temporal statistics and no formal uncertainty · site coordinates are given as descriptions, not
lat/lon, so a pixel-level comparison would require geocoding 25 place names.

### One agreement worth recording without overclaiming

The paper's **maximum is Katugastota**. The WindNinja drainage solver independently places the
model's **nocturnal** maximum down-valley at Katugastota (~28 vs core ~26). The agreement is
real but the mechanisms are different — a midday roadside traffic peak against a nocturnal
drainage sink — so this is a coincidence of location, **not** a validation of the transport
overlay, which remains unscored.

## F.69 — 🔴 THE SPATIAL AXIS TESTED AT KANDY FOR THE FIRST TIME: the model's whole dynamic range is 1.23×, the city's is 85× (2026-08-22)

F.68 recovered a 25-site PM10 transect of Kandy. This entry **geocodes it and scores the model
against it** — the first time the model's spatial pattern has been tested against a
within-Kandy observation set at all. `/tmp/elan_test.py`, result in `/tmp/elan_result.csv`.

**Geocoding** used OSM Overpass (the database, not Nominatim's search index, which mis-resolved
Kandy's Girls' High School to *Trincomalee*). 12 of the 25 sites carry a stated value or a stated
cluster range and fall inside the model bbox; Kadugannawa (obs 220) is 5 km west of the domain
and was dropped. Model = `additive_v3` q50, **2019–2023, hours 11–13 LT** to match the paper's
11:00–14:00 sampling window. Grid is **16×16 at 998 × 999 m**.

| id | site | obs PM10 | model PM2.5 | pixel |
|---|---|---:|---:|---|
| 4.2 | Katugastota junction | **340** | 25.06 | 7.3219, 80.6295 |
| 3.1 | Gatambe temple | 230 | 24.51 | 7.2680, 80.6023 |
| 1.1/1.2/1.4/1.7 | city roadside | **>150** | 23.6–25.4 | — |
| 3.2 | **Botanical Gardens ENTRANCE** | **110** | **23.90** | 7.2680, 80.5932 |
| 2.1/2.2/2.3 | city, inside school grounds | 25–40 | 24.0–25.4 | — |
| 5.1 | Gannoruwa school (rural) | 15 | **20.72** | 7.2859, 80.5932 |
| 5.5 | **Botanical Gardens, 300 m INSIDE** | **4** | **23.90** | 7.2680, 80.5932 |

### The paired-site test — this is the result

Two of the paper's sites are, by its own design, the **same place sampled at two microsites**.

| pair | separation | same pixel? | **observed ratio** | **model ratio** |
|---|---:|:---:|---:|---:|
| Bot. Gardens entrance vs 300 m inside | **303 m** | **yes** | **27.50×** | **1.000×** |
| Girls' High School junction vs inside grounds | 0 m | **yes** | **4.62×** | **1.000×** |

The model returns **identical values by construction**. The geocoding independently corroborates
the paper: the A1 passes **298 m** from the garden centroid against the paper's stated "about
300 m".

### 🔴 The headline number

| | spread across the 12 sites |
|---|---|
| **observed** | 4 → 340 µg/m³ = **85×** |
| **model** | 20.72 → 25.43 µg/m³ = **1.23×** |

**The model's entire dynamic range across Kandy is smaller than the difference between two points
300 metres apart inside one botanical garden.**

Rank correlation is **ρ = +0.44** (n=12, p=0.16) and **+0.58** on the 8 uncensored sites
(p=0.13) — **neither significant**, and consistent with the ρ ≈ 0.2–0.28 ceiling measured on the
47-city panel (F.56/F.61). What the model *does* get right is the coarse ordering: the rural
Gannoruwa site is its minimum (20.72) and Katugastota its near-maximum (25.06). **The ordering is
not wrong; the amplitude is compressed by a factor of ~70.**

### What this establishes, and what it does not

**Establishes.** The spatial ceiling is a **change-of-support limit, not a data-quality
complaint**. Kandy's within-city signal is enormous and its decay length is ~10²  m; the model
integrates over 1 km. No predictor, no network, and no learner operating on a 1 km grid can
recover a contrast that is averaged away inside a single cell. This is the strongest available
support for the F.60/F.61 demotion of `Bud4`, and it should be the way the limitation is stated
in the manuscript — a *definition* problem, not a *skill* problem.

**Does not establish.** That the model is wrong. Every site here is a **3-hour kerbside or
grounds sample at 1.5 m**; the model reports a **1 km areal mean**. Those are different
measurands, and the observation operator (`MODEL_SPECIFICATION.md` §10.1) exists precisely to
say so. A 1 km mean *should* sit near the middle of a distribution running 4 → 340, and it does.

### ⚠ Caveats, stated so they are not lost

**PM10, not PM2.5** — the 85× spread is inflated by coarse road dust that PM2.5 carries far less
of, so it is an **upper bound** on the PM2.5 contrast. ⚠ The paired ratios are within-pollutant
and unaffected. · 3-hour single samples, dry days, midday only, **2004–2006**, ~15 years before
the modelled record. · Four sites enter as **censored at ">150"**, which compresses the observed
rank at the top and biases ρ; the uncensored subset is n=8. · Cluster values 25–40 and 10–20 are
entered at their midpoints. · Site coordinates are geocoded from place descriptions, not
surveyed; the paired test is robust to this (both members move together) but the rank test is
not. · **n = 12 of 25** — the remaining 13 sites have no stated value, so a fuller test would
need the underlying Figure 1 data from the authors.

## F.70 — 🟢 A SECOND within-Kandy survey (NBRO, 30 sites) and the support-scaling ladder (2026-08-22)

Mining the reference lists of the Kandy papers (the Dhammapala method) produced a **second
spatial survey of Kandy**, retrievable free.

**Premasiri, Samarasinghe & Lakmali (2010)**, *Population exposure risk assessment to air
pollution in Kandy city area*, **National Building Research Organisation**, symposium volume.
⚠ **The NBRO domain has moved: `nbro.gov.lk` now 301-redirects to `nbri.gov.lk`.** Every NBRO
URL in this project's notes and letters should be updated.

**What it contains.** Active sampling of **PM10, NO₂ and SO₂ at 5 locations** (1 h / 8 h / 24 h),
plus **passive NO₂ and SO₂ at 28 locations in 2010 and 15 in 2011** (weekly, two weeks), across
the Kandy Municipal Council area (26 km², 120,000 residents plus ~100,000 daily visitors),
GIS-interpolated to a spatial AQI surface.

| site | PM10, 24 h (µg/m³) |
|---|---:|
| **Good Shed** (bus stand) | **89** |
| Trinity College | 65 |
| Tennis Court | 56 |
| Dalada Maligawa | 42 |
| **Wells Park** | **30** |

Their spatial conclusion: **AQI > 50 over less than 1% of the KMC land area** — "the core of
Kandy town covering two bus stands and its immediate surroundings" — with **99% of the
population** in AQI < 50. They attribute the pattern to vehicular emission and note evening
levels above morning, consistent with F.38 and with the accumulation mechanism.

### 🟢 The support-scaling ladder — this is the useful result

Three independent Kandy datasets now measure the *same city's* spatial contrast at three
different averaging supports:

| measurement | support | observed spread |
|---|---|---:|
| Elangasinghe 2008, 25 sites | **3 h, kerbside, 1.5 m** | **85×** |
| Premasiri 2010, 5 sites | **24 h, fixed sites** | **3.0×** |
| this model | **1 km, hourly→annual** | **1.23×** |

**The contrast collapses monotonically as the averaging support grows** — 85× → 3.0× → 1.23×.
That is exactly the behaviour a change-of-support argument predicts, and it converts F.69 from a
single striking comparison into a **quantitative scaling relationship measured in one city**.
It also reframes the model's 1.23× as *approaching the right answer for its own support* rather
than as a failure: at 24-h fixed-site support the true contrast is already down to 3×, and a
1 km areal mean must sit below that again.

⚠ **This does not make the model's 1.23× correct** — 3.0× at 24 h against 1.23× at 1 km is still
a gap, and these five sites all sit within roughly 1.5 km of one another in the core, so they
likely span only one or two model pixels. **Pending:** geocode the five sites and score the model
against them, as F.69 did for Elangasinghe. Overpass was unavailable when this entry was written;
the test is small and should be run.

### Caveats

2010; PM10 not PM2.5; **n = 5** for PM10 (the 28-site network measured NO₂ and SO₂ only, not
particulates); a symposium paper rather than a journal article, with no stated instrument model
or detection limits; and the AQI surface is GIS interpolation between sparse points, which F.60
established is a weak estimator. The **28-site passive NO₂ network is nonetheless the densest
Kandy air-quality sampling on record** and would be the natural target if the passive-sampler
route is ever revisited — noting F.45's demotion of passive NO₂ for `P_local`.

## F.71 — 🟢 A 20-site Kandy study completes the support ladder, sharpens W6, and fixes my PM2.5/PM10 assumption (2026-08-22)

Five further papers, supplied by the user after the reference-list sweep.

### 1. A fourth rung, and the ladder is now monotone across four supports

**Wickramasinghe, Karunaratne & Sivakanesan (2011)**, *Atmos. Environ.* **45**:2642–2650.
High-volume sampler, **8-hour** PM10 at **20 sites in Kandy**, stratified by land use *and* by
source strength — the only Kandy study that samples a designed spatial contrast.

| stratum | PM10 (µg/m³) | range |
|---|---:|---|
| **U/HT** urban heavy traffic | **167** | 92–221 |
| S/HT suburban heavy traffic | 143 | 117–153 |
| S/LT suburban light traffic | 104 | 82–126 |
| R/B/HF rural, high firewood | 90 | 55–134 |
| U/LT urban light traffic | 86 | (n=1) |
| **R/B/LOF** rural, low firewood | **83** | 65–101 |
| overall | 129 | 55–221 |

Stratum means span **2.0×**; individual sites span **4.0×**.

**The support-scaling ladder, now four rungs:**

| measurement | support | spread |
|---|---|---:|
| Elangasinghe 2008, 25 sites | 3 h, kerbside, 1.5 m | **85×** |
| Wickramasinghe 2011, 20 sites | 8 h, area-representative | **4.0×** (sites) / **2.0×** (strata) |
| Premasiri 2010, 5 sites | 24 h, fixed | **3.0×** |
| this model | 1 km, hourly→annual | **1.23×** |

Monotone collapse with increasing support, across four independent datasets in one city. The
**stratum means** are the closest analogue to what a 1 km cell represents — an areal average over
a land-use type — and at **2.0×** they are the nearest thing to a fair target the literature
offers. The model's 1.23× is below that, but by a factor of 1.6, not a factor of 70.

### 2. 🔴 W6 — the evidence now supports a GRADED emix, and both extremes are wrong

Wickramasinghe's source apportionment, from PAH signatures across the 20 sites:

- **"in the urban and suburban areas automobile emissions are the predominant daytime source"**
- **"domestic firewood burning is the major in rural areas, its commercial use has played a
  significant role in U/HT sites"**
- U/HT is "attributed principally by automobile emissions **and significant contribution from
  firewood combustion as well**"

This is the first evidence that **resolves the F.66 tension by geography rather than by choosing
a side**, and it vindicates the user's objection that Katugastota need not represent the core:

| | claim | verdict |
|---|---|---|
| `emix vehic = 0.85` ("~90% vehicular") | traffic overwhelmingly dominant everywhere | **REFUTED** (F.66) |
| traffic = 7.6% of mass (Katugastota) | traffic marginal | **bounds one suburban site**, not the core |
| **traffic predominant in the urban core, firewood co-dominant there and dominant rurally** | graded by land use | **supported** (this entry) |

⚠ **PAHs are a combustion tracer, not PM2.5 mass.** "Predominant source of PAHs" does not mean
"predominant share of PM2.5 mass" — PAH mass is a vanishing fraction of PM. What this licenses is
the **ordering and its spatial gradient**, not a percentage.

**Recommendation for `emix`:** Kandy's urban core is defensibly **traffic-led with a substantial
burning sector** — of order `vehic ≈ 0.5–0.6`, `burn ≈ 0.3–0.4` — rather than 0.85 or 0.08. ⚠ As
F.66 already noted, this is a **correctness fix with no expected skill gain** (the spatial ceiling
is a support limit, F.69/F.70), and the burning sector still has **no admissible FIRMS proxy**.

### 3. ⚠ CORRECTION to F.68 — my PM2.5/PM10 conversion was too high

F.68 converted Elangasinghe's PM10 to PM2.5 "at a typical Sri Lankan urban ratio of ~0.5–0.6".
**Measured Sri Lankan value: 0.40** — "40% of the PM10 fraction is composed of PM2.5 particles"
(Seneviratne *et al.* 2004, via Ileperuma 2020). The F.68 bracket was optimistic by ~25–50%.

Restated with 0.40: Elangasinghe's off-road in-city sites (PM10 25–40) imply **PM2.5 10–16**, and
his rural controls (10–20) imply **4–8**. Both now sit *below* the model's 17–21 basin mean rather
than bracketing it — which is expected, since those are the paper's *cleanest* sites, not areal
means. **The F.68 "ambient bracket" should be treated as withdrawn**, not tightened; it was the
weakest use of that paper and it is now the wrong sign.

⚠ A second source, **Premasiri *et al.*, "Particulate pollution and ratio of SPM:PM10:PM2.5 in
Colombo atmosphere"** (NBRO), **contradicts itself**: its abstract gives SPM:PM10:PM2.5 = **4:3:2**
(ratio 0.67) and says "65% is PM2.5", while its own results section says "**35% is PM2.5**". The
paper also notes sea spray sits in the coarse fraction, which pushes the ratio *down* and favours
the 0.35 reading. **Use 0.40, cite Seneviratne 2004, and do not cite the 4:3:2 figure.**
Colombo Fort annual PM10 **84**, Met Dept background **54** — an urban/background contrast of
1.56× at 24-h support, consistent with the ladder.

### 4. 🟢 CEA's Kandy station is confirmed, and its 2019 data is already published as a FIGURE

Ileperuma (2020), *Ceylon J. Sci.* **49**:225–238: **"In 2018, two automated air quality monitoring
stations were installed at Battaramulla and Kandy."** His **Figure 6 plots PM2.5 and PM10 at
Battaramulla and Kandy for 2019, sourced to the Central Environmental Authority.**

Two consequences. First, it **corroborates CEA's own account** of the Kandy AQMS (F.-block,
2026-08-12: hourly from 2019). Second, **a reference-grade Kandy PM2.5 series for the KOALA year
already exists in the published literature** — as a figure, so the numbers are not extractable
from the text, and I have **not** read values off it.

🔴 He also states the values "most … exceeded the Sri Lanka standards" and that **"the data for
Kandy are often higher than the corresponding values for Colombo."** ⚠ **Do not convert this into
a number.** It is ambiguous whether "most values" refers to PM10, PM2.5 or both, and if it means
24-h PM2.5 above the 50 µg/m³ standard it would be far above KOALA's 24.5 and the model's ~19.7.
That is a **flag on W11, not a measurement.** It should be resolved by the CEA data request, which
is now the only route (the Torrington Park BAM being defunct), and not by reading a figure.

### 5. Minor

**Meegahakotuwa & Nianthi (2018)**: **48 rain-gauge stations in Kandy District, 1981–2010**;
district annual mean **1840 mm**; and a **Katugastota (Kandy) Meteorological station record back
to 1875**. Consistent with gotcha #63, where IMERG landed at 0.98× the DoM Katugastota gauge.
Not additive to the model, but it names a long gauge record inside the domain.

⚠ **`airpollutionKandyVilani.pdf` is a scanned image** (CCITT stencil, no text layer) and was not
read. It needs OCR before it can be assessed.

## F.72 — 🟢 W2's founding citation READ AT LAST: it corroborates "seasonal, not chronic", and names a rural background site 8 km from Kandy (2026-08-22)

`references/papers/airpollutionKandyVilani.pdf` — **Abeyratne & Ileperuma (2006)**, *J. Natn.
Sci. Found. Sri Lanka* **34**(3):137–141. A scanned image with no text layer; read visually.

The project has cited this paper since the beginning as the origin of the transboundary framing
(`[Abeyratne2006]` in the manuscript) **without anyone having read it**. It is a stronger source
than assumed.

### Design

Passive diffusion samplers (Ferm 1991 type) for **NO₂, SO₂ and O₃**, weekly, exposed 4–6 days at
1.5 m, analysed colorimetrically/turbidimetrically. **Three sites:**

| site | role |
|---|---|
| **Bogambara** | congested Kandy city site |
| **King's Street** | Kandy city, 1 km away, less congested |
| 🟢 **Arambekade** | **rural background, 8 km from Kandy** |

**Feb 2002 – Dec 2004** for the two city sites; the background site to **July 2003**. Method
validated against the Colombo Fort automatic station over nine paired occasions per pollutant:
deviations **−10.45% (NO₂), +1.92% (SO₂), +5.88% (O₃)** — i.e. the passive method was checked
against a reference instrument, which is more than can be said for the FECT slopes (W5).

### 🟢 The transboundary result — and why it corroborates W2

Weekly means binned by monsoon (their Table 1, per-cent contribution):

| monsoon | SO₂ | NO₂ | O₃ |
|---|---:|---:|---:|
| south-west | 31 | 28 | 28 |
| **north-east** | **46** | **43** | **39** |
| inter-monsoon | 23 | 28 | 33 |

Their argument is a **spatial falsification test**, and it is a good one: Sri Lanka's major
domestic pollution source is the Western Province, **south-west** of Kandy, so a locally-driven
signal must peak in the SW monsoon. **The opposite is observed** — the maximum is in the NE
monsoon, when air arrives from the north-east, where Sri Lanka has no appreciable local sources.
The residual explanation is long-range transport from India and China, and SO₂ carries it most
strongly (46%) because those regions burn high-sulphur coal.

**This independently corroborates the project's W2 verdict** ([[project-w2-transboundary-verdict]]:
*Kandy is intrinsically clean and episodically loaded; the regional share is SEASONAL, not
chronic*), from a different decade, different pollutants and an argument the project did not use.
W2 was previously supported by our own decomposition plus trajectory work; it now has an external,
independent, published line.

### 🟢 A named rural background site in Kandy's own airshed

**Arambekade, 8 km out**, read **consistently lower for all three pollutants** than both city
sites. F.63 established that coastal Colombo (93 km) cannot serve as Kandy's background donor
(r 0.604 against a 0.923 benchmark), and F.64 flagged Nawalapitiya as a lead. Arambekade is a
second such site, and unlike Nawalapitiya it has a **published record of being operated as a
background station**. ⚠ Gas-phase only, 2002–03, passive weekly — **not** a PM background series.
It is a *siting* lead for any future campaign, not a dataset.

### ⚠ W6: this does NOT re-close it, and the reason matters

The paper states: **"Since there are no power plants or major industries around the Kandy city,
vehicular emissions are the main source for SO₂ in Kandy"** — with 65,000 vehicles/day entering
Kandy in 2003 and 85,000/day in 2004, and a fall in SO₂ after March 2004 tracking Ceylon
Petroleum's diesel sulphur cut from 0.50% to 0.25%. That last point is a genuine attribution: a
**fuel-composition change moved the signal**, which is about as clean a causal link to vehicles
as observational work gets.

**But SO₂ is not PM2.5 mass.** Wood is a low-sulphur fuel, so biomass burning produces little SO₂
and a great deal of particulate. "Vehicles dominate Kandy's SO₂" is therefore **fully compatible**
with "biomass burning contributes a large share of Kandy's PM2.5 mass" (F.66: 14.1% vs traffic's
7.6% at Katugastota). Reading this paper as vehicular dominance *of PM* would repeat exactly the
tracer-for-mass error F.71 warned about. **W6 stays as F.71 left it — narrowed to a graded
`emix`, not closed.**

### Two further numbers worth keeping

- **Kandy runs dirtier than Colombo in the gas phase.** Annual mean NO₂ **0.031 ppm** at Kandy vs
  **0.026 ppm** Colombo (2001); SO₂ **0.032 ppm** vs **0.018 ppm** — Kandy ~**1.8×** Colombo. This
  is a third independent statement of the same thing (Ileperuma 2020 says Kandy "often higher than
  Colombo"; Premasiri's NBRO study says the same), and it is relevant to **W11**: if Kandy really
  does sit above Colombo, a model that reads ~19.7 against Colombo's US-Embassy record deserves
  scrutiny. ⚠ Gases, not PM, and 2001 — a flag, not a measurement.
- Exceedance rates over the study: **NO₂ 14%, SO₂ 41%, O₃ 28%** of occasions above the Sri Lankan
  ambient standard; SO₂ 43% on the monthly averages.

## F.73 — 🟢 The budget ladder is NOT contaminated by change-of-support, and the bias runs the safe way (2026-08-22)

The claims audit raised that the panel's **spatial** arm compares a 1 km areal field with point
monitors. The obvious follow-up — *does the same defect contaminate the budget ladder, which is
the paper's second contribution?* — was asserted to be safe rather than tested. It has now been
tested. `/tmp/support_test2.py`.

### 1. The ladder's target is an aggregate, not a point

`modular_validation_all.py:119` — the scored quantity is
`s.groupby("date").pm25.mean()`, the **city-daily network mean over the withheld stations**, and
the tier inputs at line 177 are means over the selected stations. A network mean over *n*
stations approximates the areal mean far better than any single monitor, with a
representativeness error falling roughly as `1/sqrt(n)`. The mismatch is therefore **structurally
smaller than in the spatial arm**, where a single station is compared with a single pixel.

### 2. The residual bias is CONSERVATIVE — it understates our own claim

A support error enters as a common floor `s` added in quadrature to every tier's RMSE. Because
the ladder reports a **fractional** reduction, that floor **compresses** the measured gain:

| true gain | s=0 | s=2 | s=4 | s=6 |
|---|---:|---:|---:|---:|
| 30% | 30.0 | 28.6 | 25.1 | **20.9** |
| 50% | 50.0 | 47.2 | 40.5 | **33.0** |

**The reported step gains are a lower bound on the true value of information.** A reviewer
raising change-of-support against the ladder is arguing that our numbers are too *small*.

### 3. Empirically, rungs 1 and 2 show no dependence on target quality

If support error mattered, cities whose target is better estimated (more withheld stations)
should show systematically different gains.

| step | ρ vs `n_held` | p | many (n≥4) | few | Δ |
|---|---:|---:|---:|---:|---:|
| `Bud0→Bud1` | −0.207 | 0.162 | 22.3% | 22.8% | −0.5 pp |
| `Bud1→Bud2` | −0.136 | 0.363 | 0.0% | 0.0% | 0.0 pp |
| **`Bud2→Bud3`** | **+0.344** | **0.019** | **43.1%** | **28.1%** | **+15.0 pp** |

⚠ **The background rung does depend on network size**, significantly. But the natural explanation
is **not** support: `Bud3`'s background is an **outer-ring proxy drawn from the same network**, so
a city with more stations can build a genuinely better background — an effect already on record
as the standing caveat on that rung. Support and proxy-quality are confounded here and this test
cannot separate them. **State the caveat; do not claim the rung is clean.** Rungs 1 and 2 are
clean.

### 4. Consequence for the paper

§4 (the value of information) stands, with one added sentence stating that the reported gains are
a lower bound. **The change-of-support reframe is confined to the spatial arm**, exactly as the
claims audit assumed — but it is now measured rather than assumed.

## F.74 — 🔴 "Four guaranteed properties" is wrong: two guarantees, one mechanism, one unrun (2026-08-22)

`MODEL_SPECIFICATION.md` §132–137 and §179–185 were read against what has actually been run,
because a reviewer will go straight here.

| | claim | reality | how it must be stated |
|---|---|---|---|
| **P1** conservation | "C1 holds at every budget and every parameter value" | analytic, plus `T1` across the parameter box. ⚠ But the built field runs **+0.39 to +0.56% above the anchor** | **a guarantee of the formulation**, realised in the build "to within 0.6 per cent" |
| **P2** monotonicity | "skill does not decrease as budget increases" | **not a theorem** — it is *enforced* by CV-selected shrinkage and then *demonstrated*: **46/47 cities (97.9%)**, and **47/47 (100%)** if the `Bud3` rung is excluded. The single violation is city 3147 | **a design mechanism with measured support**, never "guaranteed" |
| **P3** exact nesting | bit-exact reduction of `Bud_i` to `Bud_{i-1}` | **genuinely proven and tested** — parameterised byte-comparison over every adjacent tier pair | **the strongest claim in the set**; lead with it |
| **P4** declared identifiability | profile-likelihood interval per parameter per budget | **machinery ready, NOT RUN** | **a commitment, not a property.** Either run it before submission or demote it explicitly |

🔴 **"Four guaranteed properties" must not appear in the paper.** The defensible statement is
**two guarantees (P1, P3), one enforced-and-measured mechanism (P2, 97.9%), and one commitment
not yet discharged (P4)**. P4 is the exposed one: presenting an unrun analysis alongside a
bit-exact test in a list headed "guaranteed" is the kind of thing that costs a reviewer's trust
across the whole paper.

**Recommended action before submission:** run P4. The machinery exists (`src/modular/`), and a
profile-likelihood sweep per budget is cheap next to what has already been spent. If it is not
run, P4 must be reworded as a declared design intent and dropped from any list of properties.

## F.75 — 🟢 P4 RUN AT LAST: identifiability per parameter per budget, and the one identifiable parameter was never fitted (2026-08-22)

F.74 found P4's machinery "ready, not run" and recommended running it before submission. Done:
`scripts/p4_identifiability.py`, three fitting cities (Medellín, Kathmandu, Chiang Mai), real
emission surfaces, real terrain, real station coordinates, real observation noise. Profile
likelihood per parameter per budget; 95% interval from `Δ(−2 log L) ≤ 3.84`; a parameter whose
interval spans its whole prior box is UNIDENTIFIED. Output
`data/processed/modular/p4_identifiability.csv` (45 rows).

**Median fraction of the prior box covered by the 95% interval (1.00 = wholly unidentified):**

| parameter | `Bud1` (2 stn) | `Bud2` (8 stn) | `Bud3` (+background) |
|---|---:|---:|---:|
| **`s_exp`** emission-surface exponent | **0.00** | **0.00** | **0.00** |
| `a_cap` transport amplitude cap | 0.33 | 0.00 | 0.00 |
| `kappa` terrain confinement | **1.00** | 0.33 | 0.67 |
| `eps0` ventilated-hour floor | **1.00** | 0.50 | 0.50 |
| `w_evening` e(t) evening lobe | **1.00** | 0.67 | **1.00** |

**12 of 45 fits saturate a bound** — reported here rather than hidden, as the specification
requires.

### Three standing project claims independently corroborated

This analysis shares no method, no data and no code path with the results it reproduces.

- **`kappa` is unidentifiable at a two-sensor budget.** The U7 cross-check reached the same
  conclusion by a completely different route (δz-confinement is collinear with NTL-source on the
  valley floor) and κ was kept as a prior at 0.15. **P4 confirms it, and quantifies the budget at
  which it changes: 8 stations.**
- **`eps0` is not determined.** W7/F.30 closed as "inside a pooled bracket, not contradicted but
  not determined". P4 says the same: wholly unidentified at `Bud1`, still only half-constrained
  at `Bud2`.
- **`w_evening` is weak everywhere.** F.29 set it by shrinkage at 0.40 rather than fitting it.
  P4 says it could not have been fitted at any budget tested.

### 🔴 The finding that is new, and awkward

**`s_exp` is identified at *every* budget including Kandy's own — and it has never been
estimated.** `diff_decomp.py` documents it as "implicitly 1.0, never tested", and production
carries it at 1.0 by default.

So the single parameter the data can actually constrain is the one the project never fitted,
while three of the four that were argued over at length are the ones the data cannot constrain.
That is exactly the inversion a declared-identifiability analysis exists to catch, and it is an
argument for P4 belonging in the paper rather than in an appendix.

**Action:** fit `s_exp` at Kandy's `Bud1` and report it with its profile interval. ⚠ Expect the
spatial *rank* to be unmoved — `s_exp` is a monotone transform of `S_emit`, so it cannot change
Spearman ρ (a trap already recorded once). What it can change is the **contrast amplitude**,
which is precisely the quantity F.69/F.71 showed is too compressed (1.23× against a fair target
of ~2.0×). **This is the first concrete, evidence-backed route to the amplitude problem.**

### Caveats

Simulation-based recovery on real geometry, not a fit to real observations — which is the correct
design for a question about the *budget* rather than about one fit, but it assumes the model is
correctly specified and so gives an **optimistic** bound: a parameter unidentifiable here is
unidentifiable in practice, while one identified here may still fail against real data.
`H = 96` hours, grid of 7, 150 Adam steps per profile point; `a_trans`, `w_blh`, `e_prior` and
`e_fit` are drawn as realistic surrogates rather than loaded per city.

## F.76 — 🔴 The support-collapse mechanism is REAL but MODEST; my four-rung "ladder" framing is confounded and must be restated (2026-08-22)

Run to defend F.71's support ladder against the obvious objection that its four rungs come from
four incompatible studies. `scripts/support_collapse_test.py`, three cities with dense networks,
same instrument class and era within each city. Across-station contrast (p90/p10, median over
time steps, ≥5 concurrent stations) as a function of averaging window.

| window | Medellín | Kathmandu | Chiang Mai |
|---|---:|---:|---:|
| 1 h | **2.53** | **1.84** | **1.82** |
| 3 h | 2.16 | 1.72 | 1.76 |
| 8 h | 1.91 | 1.54 | 1.65 |
| 24 h | 1.71 | 1.38 | 1.56 |
| weekly | 1.57 | 1.29 | 1.48 |
| monthly | 1.51 | 1.26 | 1.49 |
| annual | **1.50** | — | — |

**Monotone in Medellín and Kathmandu; Chiang Mai breaks by +0.01 at one step (within noise).**

### 1. 🟢 The mechanism is confirmed

Contrast does fall monotonically with averaging support in real, internally consistent,
same-instrument data. That was the thing to establish and it is established.

### 2. 🔴 But the effect is SMALL, and that refutes my framing of F.71

Total collapse from 1 h to the longest window: **1.69× (Medellín), 1.46× (Kathmandu),
1.22× (Chiang Mai)**. The Kandy ladder runs **85× → 1.23×, a factor of 69**.

**Temporal averaging therefore explains only a small fraction of the Kandy ladder.** I presented
that ladder as a clean "collapse with averaging support" and proposed it as the paper's headline
figure. That framing is **confounded**: across its four rungs, *support* and *siting design* move
together. Elangasinghe deliberately sampled from a bus terminus to the inside of a botanical
garden — the extremes — while the 8-hour, 24-hour and model rungs progressively do not. Most of
the 69× is **siting contrast**, not averaging.

**This is the same error the remediation plan recorded in its own §1** — several measurements
agreeing is not confirmation when they share a structure — and I made it again, one level up. The
test was run to catch exactly this, and it caught it.

### 3. 🟢 What survives, and it is stronger than the ladder

**F.69's paired-site result is unconfounded and it carries the argument alone.** Two microsites
**300 m apart, both 3-hour samples, both in one 998 m pixel**: observed **27.5×**, modelled
**1.000×**. Support is held fixed; only location varies; the model cannot represent the
difference *by construction*. That is a direct demonstration that the signal is sub-grid, and it
needs no scaling law.

### 4. 🟢 And a genuinely new number: at MATCHED support the model is close to right

The fair comparison is like-for-like — annual, network-scale contrast:

| | annual p90/p10 |
|---|---:|
| Medellín observed | **1.50** |
| Kathmandu observed (monthly) | 1.26 |
| Chiang Mai observed (monthly) | 1.49 |
| **Kandy, this model** | **1.23** |

**At matched averaging support the model's within-city contrast sits inside the observed range.**
The apparent catastrophic failure (1.23× against 85×) was almost entirely an artefact of
comparing an annual areal mean with 3-hour kerbside samples. ⚠ The model is at the **low end** —
1.23 against 1.26–1.50 — so it is plausibly still slightly under-contrasted, which is consistent
with the `s_exp` route in F.75. But it is not out by a factor of 70, and the paper must not imply
it is.

### 5. What the paper must now say

- **Lead with the paired-site test**, not the ladder. It is clean, visual, and unconfounded.
- **Report the temporal collapse as a verified secondary mechanism** with its real magnitude
  (1.2–1.7×), not as the explanation for the whole gap.
- **Report the matched-support comparison** — this is the honest statement of the model's spatial
  amplitude, and it is far more favourable than anything previously claimed.
- **State plainly that the Kandy literature rungs confound support with siting design**, and that
  the siting component is the larger one. That is a limitation of the *literature*, not of the
  model, and saying so pre-empts the reviewer who spots it.

⚠ The spatial half of the support effect — what happens when a point is averaged over 1 km —
**cannot be measured from point networks at all**. That is why the Kandy literature, which samples
at 300 m separations, is needed for it, and why F.69 remains the load-bearing evidence.

## F.77 — 🟢 THE AMPLITUDE QUESTION CLOSES: the shipped field is already right for its support, and `s_exp` must not be changed (2026-08-22)

F.75 found `s_exp` identifiable but never fitted, and flagged it as "the first evidence-backed
route to the amplitude problem". Fitting it settles the amplitude problem in the opposite
direction to the one expected. `scripts/fit_s_exp.py`.

### 1. `s_exp` cannot be fitted at Kandy, by construction

**Akurana (7.366 N) is outside the 15 × 15 km domain** (gotcha #49). Only Hantana is in-domain,
so Kandy has **one** usable sensor and a spatial-contrast parameter is unfittable there. It must
be fitted on the panel and transferred — the eps0 situation exactly (W7/F.30).

### 2. Fitted on the panel, it does not transfer — and it points the wrong way

Matching the model's across-station contrast to the observed, at matched support:

| city | stations | observed p90/p10 | model at `s_exp=1` | fitted `s_exp` |
|---|---:|---:|---:|---:|
| Medellín | 20 | 1.469 | **2.059** | **0.45** |
| Chiang Mai | 10 | 1.349 | **3.844** | **0.25** (saturated) |

Kathmandu had only 6 in-domain stations and was skipped. Fitted values span **0.25–0.45, a
ratio of 1.8×** — **does not transfer**, the same verdict as eps0.

And the sign is the opposite of the expectation: I predicted `s_exp > 1` to *raise* amplitude.
The data say **< 1** — the traffic surface needs damping, not sharpening.

### 3. 🔴 The reason: the two candidate surfaces bracket observation by orders of magnitude

| surface | p90/p10 | max/min |
|---|---:|---:|
| **`S_emit`** (VanD satellite — the **headline** `P_local`) | **1.11** | 1.18 |
| *observed annual network contrast* | *1.26 – 1.47* | — |
| **`S_traffic`** (centrality × EF — used in `A_transport`) | **22.7** | **2,168,202** |

The satellite surface is far too flat; the traffic-centrality surface is far too sharp. ⚠ That
max/min of 2.2 million is a near-zero minimum at unroaded pixels — a numerical property of
log-tempered centrality worth knowing about, and a reason the surface is only ever used
multiplicatively inside a normalised, capped amplitude term.

**The panel fit was measuring `S_traffic`, not the headline surface.** That is why it demanded
damping.

### 4. 🟢 And the shipped field is already close to right, like for like

| | annual p90/p10 |
|---|---:|
| **Kandy, shipped field** | **1.232** (max/min 1.392) |
| Kathmandu observed | ~1.26 |
| Chiang Mai observed | 1.35 |
| Medellín observed | 1.47 |

Statistic, support and averaging period all matched. **The shipped field sits just below the
observed range, not outside it.**

⚠ This also corrects a statistic mismatch in **F.76**, which compared the model's *max/min*
(1.23, from F.69's 12 site pixels) against observed *p90/p10*. The like-for-like model value is
**p90/p10 = 1.232** — numerically almost identical by coincidence, so F.76's conclusion is
unaffected, but the comparison there was not strictly like for like and this entry supersedes it.

### 5. Verdict

**There is no amplitude crisis, and `s_exp` stays at 1.0.**

The apparent catastrophe of F.69 — 1.23× modelled against 85× observed — was a change-of-support
and siting artefact. F.76 removed most of it; this removes the rest. The model's spatial
**amplitude** is approximately correct for the support it reports at. What it cannot do is place
that contrast correctly, which is the measured ρ ≈ 0.2–0.28 ceiling and a separate, genuine,
already-documented limitation.

**Do not change `s_exp` in production.** Report it as *identifiable, fitted on the panel, found
non-transferable (0.25–0.45), and therefore held at its prior of 1.0* — which is a complete and
honest P4 disclosure, and the same treatment eps0 already receives.

## F.78 — 🔴 THE COLOMBO ZERO-SHOT TEST FAILS, and every registered prior was wrong (2026-08-22)

🔴 **RETRACTED AS STATED; see F.86/F.87 (2026-08-23).** Scored against the under-powered `Bud0` of F.84. With a spec-compliant `Bud0c` the level bias goes **+31.3% → −4.4%** and seasonal r **0.55 → 0.93**. What survives: no day-to-day skill beyond climatology.

Pre-registered at **https://osf.io/nxqgb/**, registered `2026-08-22T17:29:53Z` — **before
`scripts/colombo_zeroshot_test.py` existed**. This is the project's only third-party-verifiable
registration. Design, gates and priors were fixed there and are unchanged here.

### The technical pre-check passed, so this is a real result

The pre-registration's §7 required that Colombo's driver distributions fall inside the panel's
per-feature ranges before any scoring, precisely so a units or aggregation mismatch could not be
mistaken for a regime failure. **All seven features passed** (temperature 300.8 K inside
[265.6, 308.8]; BLH 553 m inside [51, 1601]; etc.). The failure below is not an artefact.

### Result — 1,661 days against the US Embassy BAM

| gate | value | criterion | |
|---|---:|---|---|
| **C-G1** daily RMSE | **17.68** | within [13.43, 45.54] | **PASS** |
| **C-G2** seasonal r | **0.550** | ≥ 0.60 | **FAIL** |
| **C-G3** level bias | **+31.3%** | \|bias\| ≤ 40% | **PASS** |
| **C-G4** R² vs day-of-year climatology | **−4.069** | > 0 | 🔴 **FAIL** |

Plain R² against the mean: **−0.896**. Observed mean 20.54, modelled **26.96**.

**C-G4 was registered as the decisive gate and it fails catastrophically.** The sensorless tier
is roughly **five times worse than simply knowing the date**, and worse than predicting the
long-run mean. The two passes are hollow: C-G1 passes only because the band was calibrated on a
panel containing far dirtier tropical cities, and C-G3 passes only because +31.3% happens to sit
under an arbitrary 40%.

### 🔴 All three registered priors refuted, one with the wrong sign

| prior | outcome |
|---|---|
| seasonal r ≥ 0.6 | **0.550 — refuted** |
| level **15–40% LOW** (sea salt unrepresented) | **+31.3% HIGH — refuted, wrong sign** |
| "survives on seasonal and daily, fails on level" | **exactly inverted — refuted** |

I reasoned that unmodelled marine aerosol would make the model read low. The opposite happened.
The likely mechanism is the reverse: the panel's tropical arm is dominated by much dirtier South
Asian and African cities, so the learner maps tropical-monsoon drivers onto high concentrations,
while Colombo is a **well-ventilated coastal city that is clean for its band**. Sea-breeze
ventilation is invisible to the seven drivers.

### What this bounds

🔴 **"The sensorless tier works anywhere" is refuted.** It fails at a coastal city **in the same
country and monsoon as the target**. Any claim of general applicability must now be stated as
**valley and basin regimes**, which is what the panel that supports it actually sampled.

🟢 **It does not invalidate Kandy**, which is a valley basin, in regime, and — importantly — is
**not run at `Bud0`**. Kandy's production chain is `Bud1`: it has two local sensors and a
satellite level anchor.

🟢 **And it is arguably the strongest demonstration in the programme of why the budget ladder
matters.** The registered ladder result is that `Bud0→Bud1` buys a **38.5% median RMSE reduction
in the deep tropics**. Colombo shows what `Bud0` alone is worth out of regime: less than
climatology. The paper's thesis is that the information budget must be declared and its value
measured — and here is a city where the sensorless budget is simply **not sufficient**, stated
with the threshold written down beforehand.

### Caveats

One city, one point monitor. The change-of-support limit (F.69/F.77) applies to this comparison
as to every other. Higher rungs could not be tested — Sri Lanka has too few OpenAQ stations to
populate `Bud1`+ — so **this bounds the sensorless tier only**, and the natural follow-up (does
`Bud1` rescue Colombo?) is unanswerable with public data. ⚠ The pool built 48 cities against the
ladder's 47; one city yielded drivers but no ladder row. Immaterial to this result, worth a check.

**Per the stopping rule, this is reported once, as run. No re-specification.**

## F.79 — 🟢 P2 is NOT violated: the "46/47" was our own gate counting a missing rung as a failure (2026-08-23)

F.74 recorded P2 (monotone skill under added data) as holding at **46/47 cities, 97.9%**, with
one unexplained violation. Chasing the exception dissolved it.

**City 3147** (subtropical, OpenAQ, `n_held=3`, 282 days):

| rung | RMSE |
|---|---:|
| `Bud0` | 17.973 |
| `Bud1` | 12.679 |
| `Bud2` | 12.665 |
| `Bud3` | **NaN** |

**Every rung it has improves.** It has only three because with `n_held = 3` there are too few
stations to form `Bud3`'s outer-ring background proxy, so that rung is *undefined*, not worse.

🔴 **The gate counted it as a failure because it fills a missing rung with `+inf`** —
`modular_validation_all.py:268`, `L.rmse_Bud3.fillna(np.inf) <= L.rmse_Bud2`. A city that cannot
form a tier is treated as a city where more data made things worse.

**Corrected:**

| statement | value |
|---|---|
| monotone on `Bud0→Bud1→Bud2`, all cities | **47/47** |
| monotone on every rung that **exists** | **47/47** |
| monotone among the 46 cities with all four rungs | **46/46** |

**P2 holds at 47/47.** The 97.9% figure understated it and must not be quoted again. ⚠ The same
`fillna(np.inf)` sits in the production gate and should be corrected there, or the V1 gate will
keep reporting a violation that does not exist.

This is a strengthening found only by chasing an exception rather than reporting it as noise —
and it is the second time this session that a "failure" turned out to be an artefact of our own
measurement (cf. F.73, where a support penalty proved to bias the ladder conservatively).

## F.80 — ⚠ The P1 drift explained: the stored pattern's mean is ~1.004, not exactly 1 (2026-08-23)

The shipped field runs **+0.39 to +0.56%** above its anchor every year and the project reports
conservation "to within 0.6 per cent" **without knowing what consumes the 0.5%**. Diagnosed.

| year | field basin mean | `T_q50` | drift |
|---|---:|---:|---:|
| 2019 | 19.7517 | 19.6614 | **+0.459%** |
| 2020 | 19.0923 | 19.0188 | +0.386% |
| 2021 | 17.0786 | 16.9976 | +0.477% |
| 2022 | 18.7550 | 18.6509 | **+0.558%** |
| 2023 | 21.0377 | 20.9328 | +0.501% |

### It is systematic, one-sided, and proportional to accumulation

- **100.00% of hours drift positive. Not one hour is exact.**
- Absolute drift: median +0.011, mean +0.105, max +2.39 µg/m³.
- `corr(absolute drift, T) = +0.494` — the drift scales with concentration.
- Cleanest decile of hours **+0.052%**; dirtiest decile **+0.810%**.
- 🔴 **Not a quantile artefact.** q05, q50 and q95 all drift alike (+0.27, +0.37, +0.37%), so
  this is not "mean of a median field ≠ median"; the whole field sits above its anchor.

### Mechanism

The formulation is analytically exact: with `mean(P) = 1`, `mean(PM) = T` in both the
`acc ≥ eps0` and `acc < eps0` branches. But if `mean(P) = 1 + e`, then
**`mean(PM) − T = acc · e`** — always positive for `e > 0`, and proportional to accumulation.
That is exactly the observed signature.

**Implied `mean(P_local) ≈ 1.004`, not 1.000.**

The most likely source is the pattern-recovery step: gotcha #65 records that `P` is recovered by
inverting the split (from the **q95** side) and that a **bounded (month, hour) climatology is
substituted where the increment is too small to invert**. A substituted climatology has no reason
to carry a mean of exactly 1, and injecting it on a subset of hours would produce precisely this
small, one-sided, accumulation-proportional excess.

### What to say, and what to do

**Say:** P1 is a guarantee of the *formulation*, realised in the *build* to **within 0.6 per
cent**, and the residual is a normalisation drift of the stored pattern (~0.4%), not a failure of
the conservation identity. That is a stronger and more honest statement than the current silent
"to within 0.6%".

**Do (optional, low priority):** renormalise `P` to unit mean after the climatology substitution.
⚠ Expect the basin means to move by ~0.4% — which would change every published annual figure by
that amount, so it must not be done casually before submission. **Recommend documenting rather
than fixing**, since the effect is smaller than every uncertainty the paper reports.

## F.81 — 🟢 The budget ladder is a property of the INFORMATION, not the estimator: even a linear model reproduces it (2026-08-23)

🔴 **RE-RUN AND REFUTED at `Bud0c` — see F.88 (2026-08-23).** On the spec-compliant 68-feature bottom rung the linear model **collapses** (RMSE 35.0 vs 18.9) and the first-rung spread goes from 1.8 pp to **38.5 pp**. The surviving claim is *robust across NON-LINEAR estimators*, never *"even a linear model reproduces it"*.

The whole value-of-information result rests on one `HistGradientBoostingRegressor` with one
hyperparameter setting. If the step gains moved when the estimator changed, the ladder would be a
property of that learner rather than of the observations. Tested with four estimators spanning
boosting, bagging and a plain linear model. `scripts/tier2_robustness.py`.

| `Bud0` learner | median `Bud0` RMSE | `Bud0→Bud1` | `Bud1→Bud2` | `Bud2→Bud3` |
|---|---:|---:|---:|---:|
| HistGBM (shipped) | 20.96 | 23.6% | 0.0% | 40.1% |
| HistGBM shallow (depth 3) | 20.25 | 24.1% | 0.0% | 37.9% |
| RandomForest | 20.74 | 22.4% | 0.1% | 39.6% |
| **Ridge (linear)** | 20.56 | **24.2%** | 0.0% | **36.8%** |
| **spread** | 0.7 | **1.8 pp** | **0.1 pp** | **3.3 pp** |

### 🟢 A linear model reproduces the ladder

This is stronger than the robustness check it was meant to be. **Ridge regression on seven
drivers recovers the same step gains as gradient boosting** — 24.2% vs 23.6% on the first rung,
36.8% vs 40.1% on the background rung — and reproduces the flat middle rung exactly.

The consequence for the paper: **the value of each observation increment is a property of the
information, not of model capacity.** The ladder cannot be dismissed as an artefact of a
particular learner or of over-fitting, and the contribution does not depend on any ML
sophistication at all. That is a considerably more durable claim than "our GBM improves when we
give it more data".

It also reinforces the standing conclusion that the binding constraint is **data content, not
model class** — the same finding the dynamic-transport and spatial nulls reached from the other
direction.

⚠ Median `Bud0` RMSE here is 20.96 against `ladder_all.csv`'s 21.19: this run's pool built 48
cities to the ladder's 47 (one city yields drivers but no ladder row, noted in F.78). Immaterial
to the comparison, since all four learners share the same pool.

⚠ The monotone percentages printed by this script (91–96%) carry the **`fillna(np.inf)` defect of
F.79** and understate P2. Corrected: P2 holds on every rung that exists.

## F.82 — 🟡 The v3 R² finally has an interval, and H3's "near-miss" is not distinguishable from a pass (2026-08-23)

The Stage A v3 pooled LOMO R² of **0.581** has been a single-run point estimate since 2026-05 and
was listed as open housekeeping. Bootstrapped.

**Cluster bootstrap over the 53 non-empty LOMO folds** (B = 2000) — clustered because rows inside
a station-month fold are not independent:

| | point | 95% CI |
|---|---:|---|
| **R²** | **0.5814** | **[0.4849, 0.6441]** |
| RMSE | 7.784 | [7.079, 8.511] |

### 🟡 The consequence for H3

The pre-registered gate was **R² ≥ 0.60**, closed as an "honest near-miss at 0.581".
**The 95% interval includes 0.60.** The data therefore **do not distinguish a pass from a
failure** on this gate. Calling it a near-miss was directionally right and is now quantified: the
point estimate misses, the interval covers.

The paper should state it that way — *0.581, 95% CI [0.485, 0.644], not separable from the 0.60
threshold at this sample size* — rather than either claiming the gate or conceding it.

### ⚠ A methodological point worth carrying

A **naive i.i.d.** bootstrap gives **[0.563, 0.597]** — **4.7× narrower**, and it would have
*excluded* 0.60 and licensed the confident claim "significantly below the gate". Ignoring the
fold structure would have produced exactly the wrong conclusion with apparent precision.

⚠ Caught en route: `q50_blend` in `predictions_blend_v3.parquet` is already the **absolute**
prediction, not the residual. Adding `c_prior_anchored` to it (the natural reading of the v3
architecture) gives **R² = −3.56**. The column is post-reconstruction. Anyone recomputing v3
metrics should verify against the recorded 0.581 before trusting a number.

## F.83 — 🔴 Colour-vision check, never run before: three palettes pass, `turbo` fails (2026-08-23)

The locked palette set has never been checked for colour-vision deficiency, which affects roughly
8% of male readers. Simulated deuteranopia, protanopia and tritanopia and tested each map for
**monotone lightness** — the property that lets a reader with CVD still read high from low.

| palette | role | monotone under all three simulations? |
|---|---|---|
| **YlOrRd** | PM heatmaps (headline) | ✅ yes |
| **inferno** | emission surfaces | ✅ yes |
| **magma** | uncertainty | ✅ yes |
| **RdBu** | signed/diverging | ✅ non-monotone *by design*; both arms stay distinguishable — red–blue is CVD-safe where red–green is not |
| 🔴 **turbo** | **episode scale** | ❌ **NOT monotone — under normal vision or any simulation** |

**`turbo` is the only failure, and it is used for the episode scale** — the nowcast panel switches
to it whenever the field's 98th percentile exceeds 35 µg/m³ (WHO IT-1). So the palette chosen for
the *most consequential* maps in the product is the one a reader cannot reliably order. Its
lightness range also collapses from 0.768 under normal vision to **0.542 under tritanopia**.

Turbo is a rainbow-family map; non-monotone lightness is a known property of the family and is not
specific to CVD — even a normal-sighted reader can misread ordering in it.

**Recommendation:** replace `turbo` on the episode scale with **inferno**, which is already in the
locked set, passes every simulation, and remains visually distinct from YlOrRd so the "this is an
episode" signal is preserved. ⚠ Cheap to change, but it alters published figures — do it once,
deliberately, as part of the figure rebuild rather than piecemeal.

**Still pending:** the Premasiri 5-site pixel test. Overpass was unavailable on both attempts. Its
value fell after F.76 showed the four-rung ladder confounds support with siting, so a fifth rung
adds little; what it would still give is a second within-Kandy check at 24-h support.

## F.84 — 🔴🔴 THE VALIDATED `Bud0` IS NOT THE SPECIFIED `Bud0`: the ladder's bottom rung is under-powered by two of its three admitted streams (2026-08-23)

**Raised by the user from first principles, verified, and confirmed.** This is the most serious
defect found in the programme, and it reaches the headline number.

### The three layers disagree

| layer | what `Bud0` is |
|---|---|
| **specification** — `budgets.py:81`, `_BASE` | `SATELLITE_LEVEL` + `DRIVERS_REANALYSIS` + `STATIC_GEO` |
| **pre-registration** — `prereg_modular_validation_v2`, §2 table | "drivers **+ static covariates**, no observation of this city" |
| 🔴 **implementation** — `modular_validation_all.py:43`, `FEATS` | `temperature_2m`, `u/v` wind, `wind`, `boundary_layer_height`, `doy_sin`, `doy_cos` — **drivers only** |

**The scored `Bud0` uses one of its three admitted streams.** It has no satellite level, no
terrain, no population, no road network, no emission proxy. It is not "sensorless"; it is
**meteorology-only**, and it knows nothing about the place beyond its weather.

### What this invalidates

🔴 **The headline `Bud0→Bud1` gain of ~24% is inflated**, because the baseline it is measured
against is artificially weak. A `Bud0` carrying a satellite level anchor starts far closer to the
truth, so the marginal value of the first two stations must be **smaller** — possibly much
smaller.

🔴 **The `Bud2→Bud3` background gain (~38–40%) is also suspect**, and in the same direction: a
satellite level product already carries regional information, so part of what the background rung
currently "buys" may simply be information `Bud0` was entitled to and never given.

🔴 **The Colombo failure (F.78) was scored against this strawman.** Its diagnosis stands —
the tier has no information about the place — but that is now revealed as an *implementation*
deficiency rather than a property of sensorless estimation, which is a materially different
claim. **F.78 must be re-run before it is reported.**

🔴 **The production Kandy chain is not the panel's `Bud1`.** Production re-anchors to Van
Donkelaar annually; the panel's `Bud1` is meteorology + two sensors. The tier validated and the
tier shipped are different objects.

### What survives untouched

- **P3** bit-exact nesting — structural, independent of feature content.
- **The change-of-support results** (F.68/F.69/F.76/F.77) — a different axis entirely.
- **P4 identifiability** (F.75) — run on the decomposition parameters, not the ladder.
- **The qualitative finding that the background rung is the largest step** may well survive, but
  its *magnitude* cannot be quoted until re-run.
- **Learner-independence** (F.81) survives as a statement about estimator choice, but it was
  measured on the wrong `Bud0` and should be re-run alongside.

### 🔴 The deeper architectural finding

**The admissibility machinery is one-sided.** `budgets.require()` raises when a tier *touches a
stream it does not admit* — it prevents cheating upward. **Nothing checks that a tier uses what it
is entitled to.** A rung can silently under-use its budget, which inflates every gain measured
above it, and the registry will pass it.

Gate **V2** asked only whether `Bud0` was *genuinely sensorless* (LOCO excludes the target city's
stations — it does). Nobody asked whether `Bud0` was *genuinely `Bud0`*.

**Fix:** add the dual check — assert that each tier's fitted feature set **covers** its admitted
streams, not merely that it does not exceed them. This is the same class of error as gotcha #73
(admissibility enforced by discipline rather than construction) and belongs in `budgets.py`.

### Remediation

1. Rebuild `Bud0` with **`STATIC_GEO`** — available now for all 47 cities from
   `lur_predictors.csv` (roads at five radii, NDVI, tree cover, water, land cover, built volume,
   population, night lights, 636 stations).
2. Add **`SATELLITE_LEVEL`** — needs a per-city satellite PM2.5 pull; not currently on disk for
   the full panel.
3. Re-run the ladder, the learner-sensitivity check, and **Colombo**.
4. Re-register before re-running Colombo, since the design has changed materially.

⚠ **Expect the ladder to flatten.** If it does, that is a finding — *a satellite level anchor
substitutes for local stations* — and arguably a more useful one for the network-design audience
than the current numbers. It must not be presented as a disappointment, and the current numbers
must not be quoted in the interim.

## F.85 — 🟡 THE RE-VALIDATED LADDER: the old numbers were inflated but the story survives; five of eight registered priors refuted (2026-08-23)

Pre-registered at **https://osf.io/g6hqb/** (2026-08-23T04:21:32Z), before the satellite pull and
before any number existed. `scripts/revalidate_ladder.py`, `ladder_revalidated.csv`.

**R-G3 passed in the live pipeline, and `require_covers()` correctly rejected `Bud0a` as
under-powered** — the F.84 fix works against the real defect, not only in a unit test.
**R-G5 passed: 57/57 cities have a satellite level.**

### The decomposed bottom rung

| rung | median RMSE | step |
|---|---:|---|
| `Bud0a` drivers only | 21.944 | — |
| `Bud0b` + static geography | 20.312 | **10.81%** |
| `Bud0c` + satellite level | 19.987 | **7.62%** |

### The ground rungs, from each bottom

| bottom | →`Bud1` | →`Bud2` | →`Bud3` |
|---|---:|---:|---:|
| `Bud0a` (the old, under-powered rung) | **25.57%** | 0.26% | 43.34% |
| `Bud0b` | 17.32% | 0.12% | 39.04% |
| **`Bud0c`** (spec-compliant) | **17.85%** | **0.10%** | **40.56%** |

### 🔴 Registered priors: three held, five refuted

| prior | predicted | actual | |
|---|---|---:|---|
| geography step | 5–15% | **10.81%** | ✅ held |
| **satellite step** | **25–45%, the largest step below the ground rungs** | **7.62%** | ❌ **badly refuted** |
| `Bud0c→Bud1` | 5–15% | **17.85%** | ❌ refuted (it *is* below 24%, but not by what I claimed) |
| `Bud1→Bud2` | ~0% | 0.10% | ✅ held |
| `Bud2→Bud3` | 15–30% | **40.56%** | ❌ **refuted — essentially unchanged** |
| **overall: the ladder flattens** | flattens | **modest only** | ❌ largely refuted |
| coastal (a): `Bud0a` worse at coastal | worse | **better**, 19.55 vs 26.56 | ❌ refuted |
| **coastal (b): satellite helps coastal more** | larger | **24.38% vs 6.18% — 4×** | ✅✅ **strongly held** |

### What this means

🟡 **The old headline was inflated, but only moderately, and the qualitative story survives.**
`Bud0→Bud1` falls from **25.6% to 17.9%** — a real ~30% relative correction that had to be made —
while `Bud2→Bud3` is essentially unchanged (43.3 → 40.6). **The background rung remains the
largest step in the programme**, in-city stations beyond the first two still buy nothing, and the
first two stations still buy a great deal. F.84 was a genuine defect and it did **not** overturn
the finding.

🔴 **The satellite level is worth far less than I predicted, and that is the interesting result.**
7.6%, against a registered 25–45%. ⚠ **Post-hoc explanation, flagged as such:** GHAP supplies an
**annual** level while the target is a **daily** city mean, and daily RMSE is dominated by
day-to-day variance that an annual constant cannot touch. If so, a *daily* satellite product
would be a different test — and that is a hypothesis for a future registration, not a rescue of
this one.

🟢 **Static geography (10.8%) beats the satellite level (7.6%).** Population, built volume and
night lights carry more usable information about a city's daily PM2.5 than an annual satellite
level does. Unexpected, and directly useful for the network-design framing.

### 🟢 The coastal test: half the F.78 diagnosis confirmed, half refuted

| | n | `Bud0a` RMSE | `Bud0c` RMSE | gain |
|---|---:|---:|---:|---:|
| inland | 27 | 26.56 | 26.14 | **6.18%** |
| **coastal (<50 km)** | **21** | **19.55** | **12.91** | **24.38%** |

**Satellite level helps coastal cities four times as much as inland ones.** That is the registered
prediction (b), confirmed at n=21 vs 27 — and it supports the F.78 reading that the failure mode
is *a tier with no information about the place beyond its weather*, since coastal cities are
exactly where meteorology least predicts concentration.

⚠ **Prediction (a) is refuted:** coastal cities are *easier* at `Bud0a` (19.55 vs 26.56), not
harder. So coastal cities are not intrinsically hard — they are **intrinsically mis-levelled** by
a meteorology-only tier, and a level anchor fixes it.

⚠ **Checked before reporting:** coastal is **not** confounded with instrument class (Fisher exact
**p = 0.382**; the matching n=21 in both strata was coincidence — the sets share only 11 cities).
It **is** partially associated with band (9 of 13 deep-tropical cities are coastal), so the
coastal claim must be reported alongside the band stratification, never instead of it.

### R-G2 monotonicity, on every rung that exists (F.79 convention)

`Bud0a` 47/48 · `Bud0b` **45/48** · **`Bud0c` 48/48**. The spec-compliant bottom rung is the only
one that is perfectly monotone — a small point in favour of the corrected design, and the three
`Bud0b` violations should be named if that rung is reported.

### Consequence

**The suspension of F.50–F.53 is lifted with corrected numbers**: quote **17.9% / 0.1% / 40.6%**
from `Bud0c`, never the old 24%/0%/38–40%. Colombo (F.78) must still be re-run against `Bud0c`
before its conclusion is restated.

## F.86 — 🟢 COLOMBO RE-RUN: the F.78 diagnosis was RIGHT, the level failure vanishes, and the residual failure is now precisely located (2026-08-23)

Pre-registered gates R-G6, https://osf.io/g6hqb/. Re-run against the spec-compliant `Bud0c`.
`data/processed/modular/colombo_zeroshot_bud0c.csv`.

| gate | F.78 (`Bud0a`) | **now (`Bud0c`)** | criterion | |
|---|---:|---:|---|---|
| C-G1 daily RMSE | 17.68 | **10.10** | in [13.43, 45.54] | ⚠ outside, **on the favourable side** |
| C-G2 seasonal r | 0.550 | **0.950** | ≥ 0.60 | ✅ **PASS** |
| C-G3 level bias | **+31.3%** | **−1.8%** | ≤ 40% | ✅ **PASS** |
| C-G4 R² vs climatology | −4.069 | **−0.655** | > 0 | ❌ **FAIL** |
| plain R² | −0.896 | **+0.381** | — | — |

Observed mean 20.54; modelled **20.16**.

### 🟢 The diagnosis in F.78 was correct

F.78 attributed the Colombo failure to *a tier carrying no information about the place beyond its
weather*. Giving it a satellite level anchor **fixes almost exactly what that predicted**: level
bias collapses from **+31.3% to −1.8%**, seasonal correlation rises from **0.550 to 0.950**, and
plain R² goes from **−0.896 to +0.381**. The registered prior "bias falls below 15%" **holds**.

This also confirms, from the target's own regime, the panel finding that a satellite level is
worth four times more at coastal cities (F.85).

### 🔴 But C-G4 still fails, and the failure is now precisely located

R² against day-of-year climatology remains negative (**−0.655**), so the registered prior "turns
positive" is **refuted**. The precise statement is now available and is much more useful than
F.78's blunt one:

> At Colombo the model reproduces the **annual level** (−1.8%) and the **seasonal cycle**
> (r = 0.95) well, and adds **no day-to-day skill beyond the seasonal climatology**. Daily
> variation there is driven by sea-breeze onset, which the seven meteorological drivers do not
> resolve.

Failing to beat a day-of-year climatology while matching level and season is a *specific*
deficiency, not a general failure to transfer.

### ⚠ C-G1 "fails" by being too good — the gate was mis-specified

RMSE 10.10 falls **below** the band's lower bound of 13.43. The registered interpretation of a
C-G1 failure was "Colombo is an outlier against the panel, so the generality claim narrows"; that
reading **does not apply** when the model is better than the panel's 10th percentile. The concern
was one-sided and the gate was written two-sided. **Reported as a technical failure with the
registered interpretation explicitly withdrawn** — not reinterpreted as a pass.

### 🔴 DEVIATION FROM THE REGISTRATION, declared

**Colombo has no entry in `lur_predictors.csv`**, so its `STATIC_GEO` block was filled with the
**panel median**. Colombo's `Bud0c` therefore carries real drivers and a real satellite level but
**substituted geography** — it sits between `Bud0b` and `Bud0c`, not at `Bud0c`.

⚠ This is uncomfortably close to the very defect F.84 is about, and it matters: static geography
was worth **10.8%** on the panel. The registration did not anticipate that an out-of-panel city
would lack the predictor set.

**Consequence:** this is a **partial** `Bud0c` test. The level and seasonal results are unlikely
to be affected — they are driven by the satellite anchor — but C-G4 might be. **Pulling Colombo's
real LUR predictors and re-running is the honest follow-up**, and until then C-G4's failure should
be stated as *provisional*.

### Net

F.78's headline — "the sensorless tier fails at Colombo" — **must be retracted as stated**. What
survives is narrower and better evidenced: a **meteorology-only** tier fails badly out of regime;
adding a globally available satellite level repairs the level and the seasonal cycle almost
completely; and what remains unrecovered is **day-to-day variation at a coastal site**, provisional
on the geography substitution above.

## F.87 — 🟢 The F.86 deviation is closed: Colombo's real geography changes nothing, so C-G4's failure is confirmed (2026-08-23)

F.86 declared a deviation — Colombo has no entry in `lur_predictors.csv`, so its `STATIC_GEO`
block was filled with the panel median, making it a *partial* `Bud0c` test and C-G4's failure
**provisional**. Colombo's real predictors have now been pulled with the **same `gee_city()` and
`osm_city()` functions that built the panel's**, at the US Embassy monitor (6.909 N, 79.875 E).
All 67 columns returned; none missing. `data/processed/modular/lur_predictors_colombo.csv`.

### The substitution was materially wrong — and it made no difference

Colombo's real geography differs from the panel median on every predictor that matters:

| predictor | Colombo | panel median |
|---|---:|---:|
| `ndvi_1000` | **0.462** | 0.334 |
| `ntl_1000` (night lights) | **18.5** | 29.1 |
| `built_1000` | **42,419** | 31,908 |
| `road_major_300` | **1.789** | 0.000 |
| `dist_major_km` | **0.170** | 0.354 |

The Embassy site is greener, darker, more built, and sits **170 m from a major road** against a
panel median of 354 m. So the median substitution was not a harmless stand-in.

### The result is unchanged

| gate | median geo (F.86) | **real geo** | criterion | |
|---|---:|---:|---|---|
| C-G1 RMSE | 10.10 | **10.23** | in [13.43, 45.54] | ⚠ outside, favourable side |
| C-G2 seasonal r | 0.950 | **0.931** | ≥ 0.60 | ✅ PASS |
| C-G3 level bias | −1.8% | **−4.4%** | ≤ 40% | ✅ PASS |
| **C-G4 R² vs climatology** | −0.655 | **−0.699** | > 0 | ❌ **FAIL** |
| plain R² | 0.381 | **0.365** | — | — |

Every metric moves by a trivial amount. **C-G4's failure is confirmed and no longer provisional.**

### What this settles

**The residual deficiency at Colombo is real**: with a correct, spec-compliant `Bud0c` carrying
real drivers, real satellite level and real geography, the model reproduces the **annual level**
(−4.4%) and the **seasonal cycle** (r = 0.93) but adds **no day-to-day skill beyond a day-of-year
climatology**. That is a specific, located deficiency — sea-breeze-driven daily variation the
seven meteorological drivers cannot resolve — and it is not an artefact of any substitution.

It also mildly reinforces F.85's surprise that static geography is worth less than expected for a
*city-mean daily* target: swapping a whole geography block for another changed daily RMSE by
**0.13 µg/m³**.

⚠ **Minor inconsistency, recorded:** the GHAP satellite level was sampled at 6.9271 N, 79.8612 E
(city centroid) while the LUR predictors were sampled at the Embassy monitor 6.909 N, 79.875 E —
about 2 km apart. Immaterial for an annual level averaged over a 5 km buffer, but the two should
be reconciled to a single coordinate if this is repeated.

## F.88 — 🔴 F.81 IS REFUTED at `Bud0c`: the linear model collapses, and the first rung is NOT estimator-independent (2026-08-23)

F.81 concluded that the budget ladder is *"a property of the INFORMATION, not the estimator"*
because four learners — including plain Ridge regression — gave step gains within 1.8 pp. I
described that as one of the most durable claims in the programme. **It was measured on the
pre-F.84 `Bud0` (7 meteorological features) and it does not survive the correction.**

`scripts/learner_sensitivity_bud0c.py`, re-run against the spec-compliant `Bud0c` (68 features).

| learner | `Bud0c` RMSE | `Bud0c→Bud1` | `Bud1→Bud2` | `Bud2→Bud3` |
|---|---:|---:|---:|---:|
| HistGBM (shipped) | **18.91** | **11.7%** | 0.3% | 40.8% |
| HistGBM shallow | 19.76 | 14.2% | 0.3% | 40.3% |
| RandomForest | 19.92 | 14.0% | 0.6% | 43.4% |
| 🔴 **Ridge (linear)** | 🔴 **35.01** | 🔴 **50.2%** | 0.1% | 38.8% |
| **spread** | **16.09** | **38.5 pp** | **0.46 pp** | **4.60 pp** |

*F.81 on the old `Bud0` gave spreads of 1.8 / 0.1 / 3.3 pp.*

### Why it breaks, and why that is the interesting part

Ridge kept up on **seven meteorological drivers**. On **68 features** — including population,
built volume, night lights, road density and a satellite level — a linear model cannot exploit
the information, so its `Bud0c` is nearly **twice as bad** (35.0 vs 18.9). The first two stations
then appear to "buy" **50%** rather than **12%**, because they are correcting a badly wrong
baseline rather than adding to a good one.

🟢 **The corrected claim is more useful than the one it replaces:**

> **The measured value of a monitor depends on how well you can exploit the data you already have
> for free.** A model unable to use satellite and geography makes monitors look four times more
> valuable than they are. Value of information is not a property of the information alone — it is
> a property of the information *and the estimator's capacity to use it*.

For a network-design audience that is a sharper and more actionable message than
estimator-independence would have been: *before buying a monitor, check whether your model is
already leaving free information on the table.*

### What survives

- **Among learners that can represent non-linearity** — the two GBMs and the random forest —
  the ladder is robust: 11.7 / 14.2 / 14.0%, a spread of **2.5 pp**. The claim is therefore
  *"robust across non-linear estimators"*, **not** *"even a linear model reproduces it"*.
- 🟢 **`Bud1→Bud2` ≈ 0 holds under every learner including Ridge** (0.1–0.6%, spread **0.46 pp**).
  This is now the most estimator-robust result in the ladder.
- 🟢 **`Bud2→Bud3` is robust** at 38.8–43.4%, spread 4.6 pp.

### ⚠ Two things to state whenever these numbers are used

1. **This run uses complete cases** (Ridge cannot take NaN), so it scores **46 cities**, while
   F.85's ladder scores 48 with a NaN-tolerant learner. HistGBM's `Bud0c→Bud1` is therefore
   **11.7%** here against **17.9%** there. The **cross-learner comparison within this run is
   valid**; the two runs' absolute gains are not directly comparable and must not be mixed.
2. The RandomForest was **deliberately capped** (100 trees, `n_jobs=2`, depth 14) after
   `n_jobs=-1` was killed for memory on 68 features × 46 LOCO fits. A larger forest might close
   a little of its gap to HistGBM; it would not change the Ridge conclusion.

**F.81's banner is upgraded from "should be re-run" to "re-run and refuted at `Bud0c`".**

## F.89 — 🔴 S1 REFUTED: the sub-grid field exists, carries contrast, and still does not place it (2026-09-01)

**Registered at https://osf.io/bkpyr/ before running.** Script `scripts/s1_subgrid_placement.py`;
product `data/processed/modular/s1_subgrid_placement.csv`.

**What opened it.** `S_traffic_kandy.npz` ships `E_fine` at 160×160 (**94 m**) beside the 16×16
(**998 m**) surface the shipped product reports on. At the paired botanical-garden microsites the
shipped field gives **1.000×** and raw `E_fine` gives **2.25×**, correctly signed, against
**27.5×** observed. The model therefore contains sub-grid structure it discards, and the
question was whether that structure survives physics.

**It does not place the contrast.** A pure forward run of the calibrated terrain solver at 94 m,
forced with the transect's own 11–13 LT climatology (u +0.62, v −0.27 m/s, BLH 1015 m), nothing
fitted:

| | observed | production 238 m | **fine 94 m** |
|---|---:|---:|---:|
| botanical garden pair | **27.5×** | 1.165× | **1.135×** |
| transect rank ρ (n=12) | — | +0.385 | **+0.383** |

**Registered outcomes: S1a REFUTED, S1b HELD, S1c REFUTED, S1d HELD.** Going from 238 m to 94 m
changes the paired ratio from 1.165 to 1.135 and the rank correlation from +0.385 to +0.383 —
i.e. **nothing**. This is the strongest available form of the ceiling claim and, per the
registration, **the question is now closed**: the model cannot place within-city contrast even at
94 m with its own high-contrast emission field.

🟢 **But the contrast is not lost to resolution — that premise is refuted too.** The field-wide
budget, p90/p10 over positive cells:

| stage | p90/p10 | lost |
|---|---:|---:|
| raw `E_fine`, 94 m | 63.85× | — |
| + `log1p` tempering | 47.61× | ×1.34 |
| + dispersion at 94 m | 35.70× | ×1.33 |
| + solve at 238 m | 26.01× | ×1.37 |
| + report at 998 m | 18.70× | ×1.91 |

The dispersed field still spans **18.7× at the shipped 998 m resolution**. So there is plenty of
contrast; it is simply **in different places than the transect measured**. The limitation is one
of *placement*, not of *dynamic range* or of *support* — which sharpens, and partly corrects, the
change-of-support framing of F.68/F.70/F.76.

⚠ **Why the shipped field nonetheless spans only 1.23×.** `A_transport` is the unscored scenario
layer; the **headline** `P_local` uses `S_emit` (VanD satellite, p90/p10 **1.11**), not the
traffic surface (22.7×). The shipped field's flatness is a consequence of **which surface was
chosen for the headline**, not of resolution. F.77 already bracketed observation between the two;
S1 shows the high-contrast option would not have helped, because its contrast is misplaced.

🔴 **A data defect found in passing, and it weakens a published-facing claim.** The
"school junction vs its grounds" pair — reported in F.69 as 4.6× observed against 1.000×
modelled — **has a single coordinate for both sites** (7.2870, 80.6262). The model returns
1.000× because it is being asked about *the same point twice*. That pair is **not a spatial
test** and must be withdrawn; only the botanical-garden pair (7.2682/80.5974 vs 7.2707/80.5963,
~304 m apart) is genuine. The paper's money figure survives on one pair, not two.

## F.90 — 🔴 R2 REFUTED: `A_transport`, scored at last, does not improve spatial rank — it costs it (2026-09-01)

**Registered at https://osf.io/bkpyr/ before running.** Script `scripts/r2_score_atransport.py`;
product `data/processed/modular/r2_atransport.csv`.

`A_transport` has shipped as an unscored "scenario" since 2026-06-02 and was the most attackable
thing in the paper. The registration allowed two outcomes: score it, or state in the abstract
that the headline field excludes it. It is now scored.

**The counterfactual.** The layer's entire job is to redistribute an emission surface through
terrain-steered advection and dispersion, so the honest control is that same surface,
undispersed. Both scored identically against the same held-out stations, nothing fitted, the
solver's cross-city calibrated parameters, stable-calm regime.

| | median across the panel |
|---|---:|
| `rho_S` — raw emission surface | **+0.371** |
| `rho_C` — after the terrain solver (`A_transport`) | **+0.274** |
| delta | **−0.026** |

**Improves rank in 3 of 10 cities; Wilcoxon on the paired deltas p = 0.496.** So the layer is not
significantly harmful either — it is simply **not doing the job it is in the model to do**.

**R2a REFUTED · R2b HELD.** Per the registration this resolves the item: **the abstract must
state that the headline field excludes `A_transport`**, and now with evidence rather than as a
hedge.

🟢 **And it agrees with F.89 from the opposite direction.** S1 found the dispersed field's
contrast is real but *misplaced*; R2 measures what that misplacement costs — dispersing the
emission surface moves the panel median rank **down** from +0.371 to +0.274. Two independent
lines, one conclusion: **the dispersion step relocates contrast to the wrong places.**

⚠ **A consequence for the spatial-ceiling framing.** The *undispersed emission surface* scores
**+0.371**, which is **above** the 0.2–0.28 ceiling quoted throughout. The ceiling was measured
on model fields that had already been through this machinery. The honest statement is that the
ceiling applies to the *shipped construction*, not to every possible use of the emission proxy.

⚠ **Scope, stated plainly.** This tests the layer's SPATIAL contribution under the stable-calm
regime it was calibrated for. It does not test the diurnal timing factor `e(t)` and cannot —
panel scoring is on station means. Chandigarh flips sign (+0.486 → −0.486) at n=6; gotcha #69
already warns that Chandigarh's n is too small to carry a conclusion, and it is not driving the
median.

## F.91 — 🟢 S2: a within-pixel distribution exists, is gauge-exact, and says most spatial variation is SUB-GRID (2026-09-01)

**Registered at https://osf.io/bkpyr/ before running.** Script
`scripts/s2_within_pixel_distribution.py`; product `data/processed/modular/s2_within_pixel.csv`.

**Why it is the right product.** F.89 killed the pointwise version: at 94 m the model still
cannot say *which* corner of a cell is dirty. A distribution does not need placement — *"this
cell spans roughly this range"* is defensible where *"it is worse at your corner"* is not.

**Construction.** The model is additive and `B` is spatially uniform, so only the increment may
be structured: `PM_fine = B(t) + increment_cell(t) · w_fine`, with `mean(w) = 1` inside every
cell. That is the specification's own gauge argument (C1/C4) applied one level down, and it
makes the cell mean exactly preserved.

| | value |
|---|---:|
| between-pixel p90/p10, midday 2023 | **1.049×** |
| **within-pixel p90/p10, median cell** | **1.218×** |
| within-pixel p90/p10, 90th-percentile cell | 2.075× |
| max cell-mean drift | **7.11e-15** µg/m³ (gate 0.05) |

🟢 **S2a HELD, and it is the finding.** The spread *inside* a typical pixel (1.218×) is larger
than the spread *between* pixels (1.049×). By the model's own structure, **most of Kandy's
midday spatial variation is sub-grid** — which is what F.68/F.89 imply and what no shipped
product has ever expressed.

🟢 **S2c HELD exactly** (7.11e-15). P1 survives the extra level; the distribution is a
decomposition, not a re-level.

🔴 **S2b HELD but the test is near-degenerate, and it must not be quoted as validation.**
Predicted within-cell spread is ~1.2× while the observed sites span 85×, so every high site
saturates at quantile 1.00 and every low site at 0.00. The scored contrast (kerbside 0.88 vs
quiet 0.00) therefore **re-detects the known amplitude gap rather than testing within-cell
ordering**. The single non-saturated case runs the *other* way: Botanical Gardens entrance,
observed 110, sits at quantile **0.17** of its own cell. **Report S2b as uninformative.**

⚠ Two scope notes. The 1.049× between-pixel figure is **midday-only** and must not be confused
with the **1.232×** annual figure quoted elsewhere; midday is ventilated and therefore flatter.
And per-site values exist only for Elangasinghe — Wickramasinghe (4.0×) and Premasiri (3.0×)
are published spreads only, so the support-ordering half of S2b could not be tested at all.

## F.92 — 🔴 R1: the standing acquisition advice is a POOLED number, and Kandy's own band inverts it (2026-09-01)

Script `scripts/r1_network_design.py`; product `data/processed/modular/r1_network_design.csv`.
No new modelling — this is the ladder turned into the question a ministry actually asks.

**The programme's standing advice** has been *chase the regional background first*: the
`Bud2→Bud3` rung is the largest measured gain anywhere in the study (**40.6%** pooled) against
**17.8%** for the first two in-city stations. That advice is written into `CLAUDE.md` §3 and into
the improvement plan.

**Stratified, it inverts in Kandy's own band:**

| stratum | n | +2 stations | +6 more | +background |
|---|---:|---:|---:|---:|
| POOLED | 48 | 17.8% | 0.1% | **40.6%** |
| **deep_tropical (Kandy)** | 13 | **21.9%** | 0.9% | **8.5%** |
| tropical | 10 | 6.7% | 0.1% | 39.8% |
| subtropical | 7 | 29.7% | 0.3% | 36.0% |
| temperate | 7 | 33.5% | 1.1% | 31.6% |

**In the deep tropics the first two local stations are worth 2.6× the regional background rung**,
and the pooled row that says otherwise is computed mostly from bands Kandy is not in. Recommending
NBRO to Kandy on the strength of the pooled number is the same error this programme keeps
making — a quantity attributed to the wrong stratum (F.84, C2, C7, C1).

**At Kandy's level (21 µg/m³):** 2 local stations ≈ **4.6 µg/m³** of RMSE · a regional background
station ≈ **1.8** · stations 3–8 ≈ **0.2**.

🔴 **PROVISIONAL, and the caveat is load-bearing.** The recorded explanation for the deep-tropical
background collapse (28.1% → 8.5%) is that *the satellite level substitutes for a background
station there*. C1 established that the satellite stream is **GHAP — a fused product trained on
this panel's own OpenAQ and CNEMC monitors**. If a contaminated satellite stream is standing in
for a background station, the substitution is **leakage, not physics**, and the background rung is
undervalued in this band. **This recommendation must be re-derived once C1 re-runs with raw MAIAC
AOD.** Recorded before the re-run, not after.

⚠ n = 13 for the deep-tropical cell; subtropical and temperate are n = 7.
🟢 "Stations 3–8 buy nothing" is unaffected — robust across every learner tested (F.88, spread
0.46 pp) and the single most estimator-stable result in the ladder.

**Instrument class, if stations are added:** median `w_Bud2` LCS **0.575** vs reference **0.350** —
low-cost units gain more from extra devices because per-device error averages down, while a
reference monitor's third-to-eighth unit still buys close to nothing.

## F.93 — 🟢 THE DECOMPOSITION GETS ITS FIRST CHEMICAL CORROBORATION — and one prediction fails usefully (2026-09-01)

**Registered at https://osf.io/kx23c/ before running.** Script `scripts/chemistry_origin_test.py`;
product `data/processed/modular/chemistry_origin_test.csv`. 1,826 days of GEOS-CF speciation
against 11,676 back-trajectory arrivals; sector is derived from trajectory geometry, **not** from
GEOS-CF chemistry, which is what makes the test admissible (the obvious test — `B(t)` against the
secondary fraction — is circular, because `B`'s shape is itself `geoscf_daily_shape`).

**Secondary fraction by air-mass origin, and the ordering is clean:**

| sector | n | median `sec_frac` | 95% CI | OC/BC |
|---|---:|---:|---|---:|
| SW_marine | 546 | **0.324** | [0.316, 0.329] | 14.2 |
| other | 380 | 0.340 | [0.334, 0.344] | 14.2 |
| local_recirc | 82 | 0.387 | [0.375, 0.405] | 14.1 |
| BoB_marine | 719 | 0.395 | [0.390, 0.400] | 13.7 |
| Penin_India | 84 | 0.405 | [0.387, 0.427] | 13.8 |
| IGP_E_India | 15 | **0.447** | [0.412, 0.512] | 12.4 |

🟢 **C-H1 HELD, strongly.** Continental-Indian air is more secondary-rich than marine:
**0.410 vs 0.365**, Mann–Whitney **p = 3.1e-09**, and it survives the pre-declared sensitivity to
days where all four arrivals agree (0.426 vs 0.365, p = 4e-08, n = 40 vs 995).

**This is the first chemical support the decomposition has ever had.** Air the trajectories call
transported is measurably aged; air they call marine is not. The claim that `B` represents
transported aerosol is no longer statistics-only.

🔴 **C-H2 REFUTED, and this is the finding.** `local_recirc` is **not** the freshest sector
(0.387); **SW_marine is** (0.324). Recirculated local air is *more* secondary-rich than clean
monsoon air. Two mechanisms, both physical: SW monsoon air is wet, and sulphate and nitrate are
hygroscopic and efficiently scavenged; and **stagnation gives local precursors time to age in
place**. So *"local increment = fresh primary"* is too simple — under stagnation the local
increment itself acquires secondary mass. The decomposition still partitions correctly by
*origin*, but its chemical story needs this qualification.

⚠ **C-H3 HELD only nominally and must be reported as uninformative.** The continental–marine gap
is **+0.021** in DJF–MAM against **+0.019** in JJA. The registered criterion was "larger", and
0.021 > 0.019 satisfies it arithmetically while being indistinguishable from noise. **There is no
seasonal modulation of the gap worth claiming.**

🟢 **C-H4 HELD decisively.** OC/BC exceeds 5 in **every month**, minimum monthly median **13.2**,
against ~1–2 for traffic-dominated aerosol. A biomass-burning signature year-round — the **third**
independent line refuting "Kandy ~90% vehicular", after the Katugastota PMF (F.66) and the
PM2.5–NO₂ decoupling.

⚠ **"Marine" is not homogeneous** and the pooling in C-H1 is cruder than it looks: SW_marine
(0.324, Indian Ocean) against BoB_marine (0.395, Bay of Bengal, downwind of India). The Bay of
Bengal sector sits *above* local recirculation. Future work should split them.

⚠ **Scope.** GEOS-CF is a model at ~25 km: this corroborates or contradicts, it cannot validate.
It tests the **temporal** origin claim, not the spatial one. `IGP_E_India` is n = 15.

## F.94 — ⚫ R3 BLOCKED on data availability, and the attempt settles how to position the competitor (2026-09-01)

**Registered at https://osf.io/bkpyr/ §5.** R3 proposed benchmarking the Kandy field against
EGU26-9786 (Aunan, Amarakoon, Jayawardena et al., CICERO / Oslo), *"the first high-resolution
(1 × 1 km, daily) PM2.5 dataset for Sri Lanka"* — a free external check on the **level** axis,
which is where W11 is open.

**It cannot be run.** The conference abstract carries **no DOI, no repository and no download
link**, and no peer-reviewed version exists yet. Routes tried: the Copernicus abstract itself, a
search for a published or preprint version, and a check for any dataset landing page. The only
remaining route is **contacting the authors**, which is the user's action, not mine.

🟢 **But the abstract answers the question R3's own caveat raised.** The dataset is built by
*"combining in-situ measurements, satellite retrievals, and reanalysis products using a hybrid
modeling framework"* — i.e. **the same class of monitor-trained fusion as GHAP** (C1). The
pre-registration said in advance: *"agreement is not validation — if it is also a monitor-trained
fusion it shares GHAP's contamination and much of our driver set, so agreement partly measures
shared inputs."* That caveat is now **confirmed as applicable rather than hypothetical**, and it
was recorded before any comparison, so a favourable result could not have been over-read.

**Consequence for positioning, which is the useful outcome.** The competitor is a *fused product*;
this work is a *tier-declared decomposition*. They answer different questions — theirs is "what
was the concentration", ours is "what information would you need to trust an answer". The paper
should cite EGU26-9786 as the state of the art for a Sri Lankan field and distinguish on
**method and claim**, not compete on accuracy against a dataset we cannot obtain.

⚠ Their reported finding that **relative humidity is a key confounder and precipitation modifies
the PM2.5–hospitalisation relationship** is independently interesting: it is consistent with the
scavenging signal found here today (PM2.5 *rises* as it gets drier at both FECT sensors), from a
different dataset and a different endpoint.

## F.95 — 🟢 C1 RESOLVED: an honest satellite stream is worth as much as the fused one, and "geography beats satellite" survives (2026-09-01)

**Registered at https://osf.io/bkpyr/ §1 before running.** Script
`scripts/c1_satellite_stream_ladder.py`; product `data/processed/modular/c1_satellite_ladder.csv`.
⚠ The first execution was **invalid and discarded** — the MAIAC stream had been pulled for
2019–2022 against a frame that is 86% post-2023, so the rung was fitted on an all-NaN column
(gotcha #85). Re-pulled 2019–2026; post-merge coverage median **49.5%**, and
`require_stream_coverage` now asserts it before the fit.

Three rungs, identical frame (47 stream-complete cities), learner, seed and LOCO folds:

| rung | median RMSE | step from `Bud0b` |
|---|---:|---:|
| `Bud0b` drivers + geography | **19.35** | — |
| `Bud0c-raw` + MAIAC AOD | **19.37** | **+5.97%** |
| `Bud0c-fused` + GHAP level | **20.94** | **+5.37%** |

**P1 HELD · P2 HELD · P3 REFUTED · P4 REFUTED · P5 HELD.**

🟢 **P3's refutation is the finding, and it is good news.** I registered that the fused product
would show a measurable **excess** over raw AOD — the signature of the extra drivers and the
indirect monitor leakage it carries. **It does not. Raw MAIAC AOD is marginally BETTER
(+5.97% vs +5.37%, an excess of −0.61 pp.)** So the value GHAP appeared to add at a monitored
city is **not** recycled information showing up as skill; it is simply satellite information that
raw AOD supplies just as well.

**The consequence is that C1's methodological problem has a free fix.** The circularity objection
was real — GHAP trains on this panel's own OpenAQ and CNEMC monitors — but it costs nothing to
avoid. **Switch `SATELLITE_LEVEL` to raw MAIAC AOD**: admissible, no leakage, no shared drivers,
and it performs at least as well. The paper can state its satellite stream is an actual
radiometric observation without giving anything up.

🟢 **P5 HELD — the headline survives an honest stream.** Static geography (10.8%) still beats the
satellite level (5.97%). That claim was in doubt precisely because the 7.6% was a mixture; it is
now measured against a clean stream and stands.

⚠ **P4 refuted, exactly as flagged in advance.** No association between the fused excess and
station count (rho = −0.089, p = 0.551, n = 47). Per the registration this means the leakage is
reported as **an argued methodological risk, not a measured effect** — and P3 now shows it does
not manifest as skill either way.

⚠ **Two metrics disagree in direction and both are reported (gotcha #74).** `Bud0c-fused` has a
**higher median RMSE** (20.94 vs 19.35) while showing a **positive median per-city gain**
(+5.37%). Most cities improve slightly, but the fused stream evidently hurts some badly enough to
move the median value. That is a further mark against GHAP and should be looked at before it is
ever reinstated.

⚠ **11 of 47 cities carry AOD on fewer than 30% of days** — genuine cloud, not a broken merge.
That an honest satellite stream is *unavailable half the time in the tropics* is a real limit on
sensorless methods, and it rhymes with F.53: the regime that most needs them is the regime where
the inputs are thinnest.

## F.96 — 🔴🟢 F.92 RE-DERIVED ON THE HONEST STREAM: the inversion is not just confirmed, it DOUBLES — and the leakage was hiding somewhere else entirely (2026-09-01)

Script `scripts/ladder_maiac.py`; products `ladder_maiac.csv`, `ladder_maiac_comparison.csv`.
`ladder_revalidated.csv` is **not** overwritten — it is what F.85 and OSF `g6hqb` rest on, and
the C1 registration called for the ladder to be reported both ways.

F.95 fixed the bottom rung; every rung **above** it was still computed on GHAP, so F.92's
acquisition recommendation was still resting on a monitor-trained stream. Re-run end to end with
raw MAIAC AOD, identical learner, seed and folds:

| stream | n | +2 stations | +6 more | +background |
|---|---:|---:|---:|---:|
| GHAP (fused) | 48 | 17.8% | 0.1% | **40.6%** |
| **MAIAC (raw)** | 47 | **23.6%** | 0.1% | 37.1% |

**Deep tropics — Kandy's own band:**

| stream | n | +2 stations | +background | verdict |
|---|---:|---:|---:|---|
| GHAP (fused) | 13 | 21.9% | 8.5% | local wins 2.6× |
| **MAIAC (raw)** | 13 | **43.7%** | **10.3%** | **local wins 4.2×** |

🟢 **F.92's inversion survives and roughly doubles.** On an honest satellite stream the first two
local stations buy **43.7%** in Kandy's band against **10.3%** for a regional background. The
provisional caveat is discharged: **CEA outranks NBRO for Kandy, and by more than we thought.**

🔴 **AND THIS IS WHERE THE LEAKAGE WAS.** C1's P4 looked for GHAP's contamination as an *excess
in the satellite's own skill* and found none (rho = −0.089, p = 0.551), so F.95 reported the
leakage as an argued risk rather than a measured effect. **P4 was looking in the wrong place.**
The contamination does not inflate the satellite rung — it **deflates the rung above it**.
A monitor-trained product at a monitored city already encodes part of what that city's own
monitor would tell you, so adding the monitor appears to buy less: **17.8% against 23.6% pooled,
and 21.9% against 43.7% in the deep tropics.** GHAP was suppressing the measured value of a
local station by roughly **half** in the band that matters most.

**The general lesson, which is the publishable one.** A fused product used as a covariate does
not flatter itself — it flatters the *baseline*, and so **understates the value of the
observations it was trained on**. Any value-of-information study that prices monitors against a
monitor-trained product will under-price them. That is a methodological result about a practice
the whole field engages in, and it was invisible until the ladder was re-run on a stream with
clean provenance.

⚠ n = 47 rather than 48 (one city lacks usable AOD); the two ladders are otherwise identical in
learner, seed, folds and frame construction. ⚠ MAIAC is daily where GHAP was an annual scalar, so
provenance and temporal resolution both differ — the comparison is "honest stream vs fused
stream" as registered, not a controlled test of provenance alone.


## F.97 — the ladder is PATH-DEPENDENT, and the tropical inversion survives an interval only on the clean stream

`scripts/ladder_order_and_bootstrap.py` → `ladder_order_variants.csv` · `ladder_bootstrap.csv` ·
`ladder_order_summary.json`. Both tests were prompted by an external methodological review, and
neither needed new data.

### (a) Does the ladder measure the information, or the ORDER it was added in?

Every gain is a marginal at a POSITION, so the estimand is a path-dependent marginal. One
reordering is **impossible by construction and that is itself the finding**: the background
enters as a second regressor whose coefficient is fitted against LOCAL station data, so a
"background before any local station" rung has no target and cannot be built. **A background is
only ever priceable given some local observation.** The ladder's order is partly forced.

Permuting where the background sits relative to stations 3–8, over **46 cities**, both routes
ending at the same information set:

| quantity | production order | background one step earlier |
|---|---:|---:|
| what a background buys | **40.56%** | **38.03%** |
| what stations 3–8 buy | **0.13%** | **2.81%** |

🟢 **The background result is ORDER-ROBUST** — largest step in either position, moving by ~2 pp.

⚠ **The redundancy result is order-robust in CONCLUSION, not in MAGNITUDE.** Stations 3–8 buy
**21× more** with a background present (2.81 vs 0.13) and are still small. Part of that is not
local information: with 6 stations the fitted background COEFFICIENT is sharper, so some apparent
gain is a better-estimated background. **Never quote 0.1% as a fixed quantity.**

🔴 **The two orders reach the same information and NOT the same skill** — median final RMSE
differs by **0.106 µg/m³**. The shrinkage estimator accumulates differently along different
paths. Path dependence is a property of the measurement, not only of the presentation.

⚠ Also note what the shrinkage does epistemically: because a tier retreats toward the tier below
when a stream does not help, **the ladder cannot discover that a stream is HARMFUL**, only that
it is not usable. A ~0 rung means *no attainable improvement*, not *no information present*.

### (b) Uncertainty over CITIES, not city-days

28,930 city-days is not n=28,930; days within a city are strongly correlated. Bootstrapping
**cities** with replacement, 2000 resamples:

| step | median | 95% over cities |
|---|---:|---|
| first two sensors | 17.85% | **[4.6, 23.5]** |
| stations 3–8 | 0.10% | **[0.0, 0.9]** |
| a background series | 40.56% | **[26.7, 45.2]** |

🟢 **The tightest result is the NULL.** Stations 3–8 are bounded above at 0.9%. The two positive
effects are pinned down to no better than roughly a factor of two.

### (c) 🔴 THE DEEP-TROPICAL INVERSION DOES NOT SURVIVE ON THE FUSED STREAM

Paired within city (the two gains are measured on the SAME city), bootstrapped over cities, n=13:

| satellite stream | paired advantage of 2 sensors over background | favours sensors | excludes 0 |
|---|---:|---:|---|
| **GHAP (fused)** | **+3.6 pp [−14.3, +36.3]** | 54% | **NO** |
| **MAIAC (raw)** | **+33.3 pp [+7.0, +50.1]** | 77% | **YES** |

🔴 **F.92's inversion, measured on GHAP, is a coin flip at 54% of cities and its interval spans
zero.** Stated as a procurement recommendation it was not supportable. **F.96's, on the honest
MAIAC stream, is.** Same 13 cities, same procedure, differing only in the satellite stream.

🟢 **This is the sharpest consequence of C1/F.95 anywhere in the programme.** The contaminated
covariate did not merely shift the numbers — **it destroyed the significance of the finding that
matters most for Kandy.** A monitor-trained product understates what a monitor is worth, and in
the deep tropics it understated it enough to hide the inversion entirely.

⚠ The pairing test was **not pre-registered**; report as post-hoc. ⚠ n=13 and the upper end runs
to +50 pp. **Quote F.96/MAIAC for the recommendation, never F.92/GHAP alone.**

Claims: `order.*` `inv.{ghap,maiac}.*` `boot.{ghap,maiac}.{pooled,deep_tropical}.*`.


## F.98 — chemistry, deepened: one usable result, one registered null, one invalid test

Three strands run 2026-09-05 after an external reviewer characterised chemistry as a *supporting*
discipline rather than a core one. Scripts `chemistry_mechanism.py` · `species_partition_kandy.py`.
**Two of the three returned nothing usable, and the reasons differ instructively.**

### (a) 🔴 REGISTERED NULL — does composition explain what latitude band only LABELS?

Pre-registered at `docs/prereg_chemistry_mechanism_2026-09-05.md`, **lodged and pushed before the
analysis was written** (commit `20c4d57`). The `sec_frac` direction was one-sided because it was
committed in `pull_panel_speciation.py` on **2026-09-01** (`b9fd181`), four days before any
correlation was computed. The `oc_bc` test was promoted after an exploratory probe and is
therefore two-sided, corrected separately, and **may never be called pre-registered**.

**All 3 confirmatory hypotheses: UNDETECTABLE at this power.** Largest partial rho **0.135**
against a detection limit of **0.431**. Not a near miss — an order of magnitude short.

🔴 **AND THE DEVIATION IS THE FINDING.** The registration expected n=46; the analysis scored
**n=35**, because controlling for band **drops the 11 CNEMC cities, which carry no band**.
Decomposing the exploratory signal that motivated the study:

| group | n | rho(OC/BC, local-over-background advantage) | p |
|---|---:|---:|---:|
| pooled | 46 | **+0.388** | 0.0078 |
| banded only | 35 | **+0.093** | 0.595 |
| CNEMC only | 11 | **+0.036** | 0.916 |

**A correlation significant at p=0.008 survives in NEITHER group on its own.** CNEMC sits at low
OC/BC (5.69) and low advantage (−39.0); the banded cities at high (9.41) and high (+7.0). The
"chemical relationship" is the line joining two clusters that differ in network, instrument class
and country. **The F.52 class×band confound reappearing wearing a chemical variable's name.**
Caught only because the registered design controlled for band instead of pooling.

### (b) ⚠ INVALID TEST — is the split chemically coherent species by species?

Prediction stated in the script docstring and **committed before running** (`9df352f`), the same
device that made (a)'s direction citable: black carbon has no secondary source and is the purest
local tracer; sulphate forms over hours to days and is the purest aged-regional tracer; so
`f(BC) > f(sulphate)` under one common estimator.

**Result: 0.387 vs 0.444, gap −0.057, rank agreement rho = −0.500.** The order is *reversed*.

🔴 **NOT REPORTED AS A REFUTATION, because the negative controls fail.** Kandy is an inland
valley with **no local sea-salt source at all** and no dust source of consequence, so both have a
true local fraction near zero. The estimator returns **dust 0.806** and **sea salt 0.645** — the
two HIGHEST values of any species. An estimator ranking material with no local source above the
purest local tracer is measuring **episodic temporal variability**, not origin: dust and sea salt
arrive in transport events and are the most episodic species present.

**The species prediction is NEITHER held NOR refuted. It is untested.** Reporting the reversal as
a chemical refutation would report an instrument failure as a finding. ⚠ The controls were read
**after** the run, not declared before it; that is a design weakness, not a defence. Their
expected value follows from geography rather than from the result, which is the only reason this
is a control argument and not special pleading.

**What would make it answerable:** measured speciation at sub-daily resolution. The model's `B`
is flat *within a day*, and a floor-based estimator needs exactly that structure to mean anything.
Daily modelled composition cannot supply it.

### (c) 🟢 THE ONE THAT WORKS — bounding what an intervention could remove

The thesis **withdrew** "removing every local source removes half the problem" (no chemistry, so
local increment ≠ locally emitted primary material). Withdrawal leaves a policy reader with
nothing. Fréchet bounds replace it, with no assumption beyond `f` and the secondary share `S`:

```
L <= min(f, 1-S)      L >= max(0, f-S)      f = 0.4828,  S = 0.392 (GEOS-CF)
```

🟢 **The locally emitted primary share at Kandy is between 9.1% and 48.3% of concentration.**
The lower bound responds **immediately** to local emission control. The upper bound equals the
whole local increment and requires every locally formed secondary particle to vanish too — **so
the withdrawn claim sat at the TOP of a range, not in the middle of one.** The width is set
entirely by not knowing how much of the increment is secondary, which makes a speciated Kandy
measurement the item that would narrow it.

⚠ GEOS-CF is a **model at ~25 km**. `S` is a modelled share and must never be presented as
measured speciation.

### Standing consequence

**Chemistry remains a SUPPORTING discipline and the thesis says so.** These three strands add one
usable bound, one bounded null and one honest non-result. They do not add a chemical mechanism,
and `§6.7`'s statement that the model contains no chemistry is unchanged. ⚠ **Do not bolt on a
CTM** — it would be unvalidatable at Kandy for exactly the reasons Chapter 1 gives.

Claims: `chem.mech.*` `chem.cluster.*` `chem.species.*` `chem.secondary_share`
`chem.intervention_{lo,hi}`.


## F.99 — a sensor network for Kandy, designed as an experiment, and the criterion that would have rejected it

`scripts/{design_sensor_network,design_comparison,pull_kandy_receptors,plot_sensor_design,plot_design_justification}.py`.
Plan `docs/sensor_placement_plan_2026-09-05.md`; thesis §9.7.

### 🔴 THE NUMBER THE DESIGN TURNS ON

The fine emission surface spans **65x** from p10 to p90 at 94 m across the 15x15 km domain.
**The existing in-domain records sit between the 61st and 100th percentile.** The entire lower
**61%** is unsampled, and one of the two FECT sensors is **outside the domain altogether**.
**A network cannot recover a gradient it never straddles** — the most likely reason six searches
for spatial structure found none.

### The design: 35 sites, 5 strata, stratified on PHYSICS as well as emissions

| stratum | n | answers |
|---|---:|---|
| **A** anchor | 1 | the level discrepancy; calibrates every other unit |
| **B** design | 12 | cLHS over **7 covariates**: emission, population, height above valley floor, `delta_z`, nocturnal ventilation, nocturnal convergence, day/night ventilation ratio |
| **C** paired | 9 | 3 triplets at 0/100/300 m **along the gradient**, all inside one cell |
| **E** vertical | 5 | **8 to 291 m above the local valley floor** |
| **D** receptor | 8 | named schools/clinics, **held out of all fitting** |

🟢 **The vertical stratum exists because of this project's own null.** The dynamic-transport
diagnostic was diagnosed as a DATA problem: monitored stations worldwide sit on the valley floor
and never straddle the floor-to-ridge gradient. Kandy has 846 m of relief. This is the axis no
network on Earth samples.

⚠ **SVF measured and DROPPED.** CV **0.023**, IQR **0.021** on a 0-1 scale — very nearly a
constant, because the ridges sit 5-10 km out. Independently reproduces gotcha #21. A near-constant
covariate in cLHS consumes an optimiser dimension and dilutes the rest. Dropping it moved design
coverage from the 33rd-97th percentile to the **12th-98th**.

⚠ **Nocturnal convergence smoothed at source.** The wind library is 64x64 (~230 m); a finite
difference on it is dominated by numerical noise, and regridding that to 94 m would have cLHS
chasing artefacts of the differencing scheme while advertising resolution the flow field lacks.

🟢 **Logistics is a CONSTRAINT, never an objective.** Only **19,467 of 25,600 cells (76%)** lie
within 400 m of a road and are serviceable; the rest are removed **before** optimisation.
**Making access an objective is precisely how convenience sampling happens.**

### 🔴 THE FINDING: the textbook criterion endorses the convenience sample

Five designs, same grid, same 7 covariates, same metrics:

| design | rel D-efficiency | gradient covered | KS from domain (lower better) |
|---|---:|---:|---:|
| D-optimal | 1.00 | 90 | 0.344 |
| **existing network** | **0.88** | 37 | 0.556 |
| **road-sited (the convention)** | **0.70** | **1** | 0.509 |
| hybrid | 0.48 | 78 | 0.205 |
| random | 0.42 | — | 0.238 |
| **proposed (cLHS)** | **0.35** | **94** | **0.127** |
| population-weighted | 0.31 | 52 | 0.396 |

🔴 **D-efficiency ranks the two designs ALREADY KNOWN TO PRODUCE NULLS above the one built to
break them.** Road-siting earns 0.70 while sampling **ONE percentile** of the emission gradient,
because D-efficiency rewards spread on the remaining covariates and is **indifferent to collapse
on the one that matters**. D-optimal also stacks two sensors **211 m apart**.

⚠ **The cost is real and stated:** the proposed design gives up **65%** of D-efficiency and sits
**below a random draw** on that measure. The defence is not that the criterion is wrong in
general — it is that D-efficiency is defined relative to an ASSUMED model, this project's six
nulls are the record of that assumption failing, and the campaign exists to test whether better
sampling rescues it. **Buying coefficient precision for a model that does not work is buying the
wrong thing.**

🟢 **n = 12 is set by SATURATION, not budget.** Beyond 12 design sites a further site improves
representativeness by <0.01, averaged over **5 seeds**. ⚠ A single seed produced a D-efficiency
curve reading 0.46, 0.34, 0.68, 0.78, 0.65 with n — pure sampling noise that invents a knee.

### 🟢 Susceptible groups sit where the model is weakest

**150 receptors mapped** (OSM, a LOWER BOUND — a missing school is invisible). **78 (52%) sit
above the 90th percentile** of the emission proxy; the **median school is at the 90.8th**.
⚠ A statement about a PROXY, which is the argument for measuring rather than asserting it.
⚠ Two bases published and named: `net.receptors_mapped` (150) vs `net.receptors_distinct` (111,
after collapsing institutions within 150 m). They differ and both appear, so neither is a
surprise.

### What it CANNOT do, stated in the plan

Cannot narrow the **9.1-48.3%** intervention bound (needs filter sampling). **Under-samples
residential biomass burning** — 14.1% of mass vs traffic's 7.6% — because it stratifies on a
road-centrality surface. **Outdoor workers are not in it at all**: no fixed location, so they
need personal or mobile sampling.

### 🔴 The premise is FALSIFIABLE and that is the point

If a deliberately contrasted network still yields rank correlation near the **0.309** a single
free raster achieves, the information-limited reading is confirmed **far more strongly than six
convenience-sample nulls could confirm it**. **Register that outcome as a success before
deployment**, so it cannot afterwards be called a failed campaign. If it rises materially, the
ceiling was a sampling artefact and the spatial chapters are a statement about network design.
**A design that can only succeed is not an experiment.**

### Defects caught while building
1. Both members of each pair initially carried the **SAME coordinate** — the artefact the
   Elangasinghe re-analysis already had to withdraw once (F.69). Offsets now real and asserted.
2. Two receptors **30 m apart** counted as two sites. Thinned at 150 m.
3. `plot_design_justification.py` carried a **hardcoded 0.92** that went stale when the covariate
   set changed; the real value is 0.70. Now read from the comparison file. **The figure was
   asserting a number the data contradicted** — the exact defect gotcha #86 describes.

Claims: `net.*` (39). Figures: `sensor_design_kandy.png`, `sensor_design_justification.png`.


## F.100 — 🔴 the campaign cannot answer its own headline question, and the power calculation said so BEFORE deployment

`scripts/campaign_power.py` → `campaign_power.json`. Registered at
`docs/prereg_kandy_campaign_2026-09-05.md`. **Genuinely blind**: no instrument bought, no site
visited, no observation exists. Unlike the two registrations lodged earlier the same day, there
was nothing to have peeked at.

### 🔴 THE FINDING

The campaign was conceived to settle **"is the spatial ceiling a sampling artefact?"** Six nulls,
every network a convenience sample, a deliberately contrasted network to break the tie.

With **18 sites available to fit a spatial pattern** (anchor + design + vertical; the paired
offsets are within-cell replicates, the receptor stratum is held out), beating the benchmark
**rho = 0.309** requires reaching **0.61 to 0.78** depending on how far the campaign pattern
departs from the benchmark predictor. That is a required gain of **+0.30 to +0.47**.

**The 46-city panel resolved 0.130.**

| target | r_pp 0.50 | r_pp 0.70 | r_pp 0.85 |
|---|---:|---:|---:|
| sites needed to reach a 0.130 gain | **304** | **187** | **96** |

**Matching the panel in ONE city needs 96 to 304 fitting sites**, against the 18 proposed and the
12 at which the design's representativeness saturates. Those are different criteria answering
different questions; the design satisfies the second and not the first.

🔴 **H1 DEMOTED TO EXPLORATORY BEFORE DEPLOYMENT.** The campaign must not be proposed, funded or
written up as resolving the spatial question. Doing so would repeat, with instruments and money,
the exact error Chapter 5 documents: an experiment that cannot see the effect it seeks, reporting
its silence as evidence.

### 🟢 What the campaign IS well powered for — the new confirmatory set

| test | power | limit |
|---|---|---|
| **C1 within-cell ratio** | 🟢 **decisive in weeks** | resolves a ratio to **1.044** after 7 days, **1.021** after 30. Competing predictions: model **1.58** vs the one Kandy observation **27.5**. Separated by an order of magnitude. Power comes from HOURS averaged, not sites. |
| **C2 drainage sink** | 🟢 well powered | sign test, unit = **NIGHT** not site. 90 nights detects a sink exceeding the core on **63.1%**; 365 nights on **56.5%**. |
| **C3 level anchor** | 🟢 one instrument | settles the W11 discrepancy on its own. **Registered in advance:** if the reference reads BELOW the model, the three low-cost records were right and the model reads high — not to be explained away by preferring the record that agrees. |

⚠ **E2 vertical transect also demoted.** At 5 sites the detection limit is **|rho| >= 0.942**,
close to a perfect monotone relationship. Adding transect sites is the cheapest route to making
it confirmatory in a later campaign, noted so the option stays visible.

### Why this matters beyond the campaign

**Second time in this project that computing a detection limit in advance changed what was worth
DOING rather than how it would be reported.** The first (Chapter 8 / OSF `2jyfg`) converted five
uninformative nulls into one bounded claim. This one stopped a campaign being sold for something
it could not deliver, **while the cost of changing course was still a paragraph.**

### Corrections forced by this

1. Thesis §9.7 rewritten: the falsification subsection previously said both outcomes were worth
   the money and the ceiling question was answerable. It is not, at this size.
2. §9.7's opening list: "testing whether the spatial ceiling is a sampling artefact" replaced by
   "testing the flow physics the model imposes and has never validated".
3. `sensor_placement_plan_2026-09-05.md` §6 rated this **"Probably"** and flagged that the limit
   should be computed. Computing it moved it to **"NOT AT ALL"**. The reversal is left visible in
   the document rather than silently edited.

🟢 **LODGED ON OSF 2026-09-06T02:10:05Z as [`ad3py`](https://osf.io/ad3py/)**, project
[`r7a3w`](https://osf.io/r7a3w/), Open-Ended Registration, full text in the project wiki.
**Genuinely prospective**: no instrument bought, no site visited, no observation exists.

⚠ **Two OSF API traps, recorded because they cost three failed POSTs.** A registration is
refused without a subject, and the two endpoints demand DIFFERENT shapes for the same
information: `/nodes/{id}/` wants `subjects` as a list of full hierarchical PATHS from the
taxonomy root, `/draft_registrations/{id}/` wants a FLAT list of leaf ids. Setting only the node
leaves the refusal in place while naming the node, which misdirects. Both are now set by
`scripts/osf_lodge.py`, which also queries the collection **before** creating anything and
refuses to lodge a second registration with the same title (gotcha #89).

Claims: `camp.*` (8). Registration void conditions are stated in the prereg §5.


## F.101 — costing the campaign, and a re-scope that is not worth doing

`scripts/campaign_costing.py` → `campaign_costing.{csv,json}`. Plan §8 and §9; thesis §9.7.

### The budget has a shape, and it is not the one the re-scope question assumed

| line | n | unit USD | USD | provenance |
|---|---:|---:|---:|---|
| low-cost outdoor monitors | 38 | **225** | 8,550 | **vendor published**, AirGradient Open Air O-1PST |
| spares, 15% | 6 | 225 | 1,350 | design choice, not a citation |
| **low-cost subtotal** | 44 | | **9,900** | (kit build: **5,500**, saves 4,400 + assembly labour) |
| reference anchor | 1 | 10,000–40,000 | 10,000–40,000 | **US EPA: regulatory monitors cost "tens of thousands". A RANGE from a public statement, NOT a quote** |
| **INSTRUMENT SUBTOTAL** | | | **19,900–49,900** | |

⚠ **NOT costed, deliberately:** mounting, enclosures, power, connectivity, import duty,
installation labour, 12 months servicing, co-location space. None is published for Sri Lanka.
Each is a line item with an empty unit price. **A number typed there would be a guess wearing a
budget's clothes.**

🟢 **AirGradient chosen for CONTINUITY, not price.** The project already holds per-device
calibration coefficients for AirGradient units (gotcha #37) and the ingest already classifies
them (gotcha #38). A different vendor means re-deriving a calibration that is in hand.

### 🔴 The largest line may not be a purchase

The anchor is **1× to 4× the entire low-cost network**. CEA has granted access in principle to a
Kandy regulatory station with hourly PM2.5/PM10/gases and full met including a rain gauge. **If
that agreement completes, C3 is answered by a letter and the subtotal falls to ~9,900.** A
campaign costed without pursuing that route first **overstates its own price by more than the
rest of the budget combined.**

### 🔴 THE RE-SCOPE IS NOT WORTH DOING, and that is the finding

F.100 demoted H1, which was the design stratum's main justification. Cutting the stratum:

| design sites | ks_mean | vs 12 | saved USD | verdict |
|---:|---:|---:|---:|---|
| 12 | 0.1297 | — | — | registered design |
| **10** | 0.1292 | **−0.0005** | **450** | **indistinguishable** |
| 8 | 0.1401 | +0.0104 | 900 | real but small, **+8%** |
| 6 | 0.1673 | +0.0376 | 1,350 | **cliff, +29%. Do not.** |

**Cutting 12→10 saves 450 dollars — under 3% of the low-end subtotal.** At 225/unit **no
plausible re-scoping of a low-cost network changes the shape of this budget.** The anchor does.
**Recommendation: keep the stratum at 10 or 12 indifferently; spend the effort on the CEA
agreement.**

⚠ Does **not** void `ad3py`: the stratum serves E1, already exploratory, and the void conditions
(§5) concern the paired triplets, the nights and the anchor. Reported as a dated deviation.

### The three tensions, resolved

**(1) The stratum lost its justification.** Partly true. Two survive: the exploratory spatial
test, and — newly — **it would make Kandy the only deliberately sited city in a 48-city panel of
convenience samples**, which is worth more to the multi-city frame than to Kandy. 🟢 That
justification was arrived at AFTER the original failed and is labelled as such, not presented as
foresight. And §8.4 makes it moot on cost.

**(2) Saturation is not a power criterion.** True, and **the number was over-precise.** 10 and 12
sites differ by **0.0005** against a seed s.d. of **0.0092**. 🔴 **The saturation point is a RANGE
of 10–12, not a value of 12**, and the figure's single dashed line is corrected to a band. New
claims `net.saturation_{lo,hi,seed_sd}`. ⚠ Caught a second defect while fixing it: the first
implementation anchored "indistinguishable" on the range MINIMUM rather than on the design point,
returning lo = hi = 16, which answers a question nobody asked.

**(3) C1 rests on one 2008 PM10 measurement.** True, **and the test is robust to it**, which is
what matters. The decision rule uses **the model's own 1.58 prediction**, not the 27.5 figure:
C1 holds if the observed ratio exceeds 1.58 by more than the resolution (**1.044** at 7 days).
If the truth is 3, or 5, or 10, C1 still resolves it. It becomes marginal only if the truth sits
within ~0.04 of 1.58 — **which would itself be the finding**, since it would mean the model's
fine surface is right about within-cell contrast.

Claims: `cost.*` (12), `net.saturation_{lo,hi,seed_sd}`.


## F.102 — 🔴 TWO sensors was Kandy's number, not a measured optimum. The saturation is at ONE.

`scripts/station_count_curve.py`. Prompted by the user asking whether the ladder's emphasis on
two sensors reflected Kandy having two, or a genuine finding. **It reflected Kandy having two,
and the spec says so in as many words.**

### The design choice, documented and never disclosed in the prose

`src/modular/budgets.py`:
* `SENSOR_PAIR = "sensor_pair"  # <= 2 local low-cost sensors (the Kandy budget)`
* `BUD1` note: *"two elevation-gradient sensors. **The deployed Kandy budget.**"*

So the first ground rung was sized to match the demonstration city. Defensible as a design
choice — the point is to price the tier Kandy occupies — but **the two-station figure had never
been checked against any other count**, and the thesis reported "the first two sensors buy 17.8
per cent" as though two were a measured optimum.

### 🔴 THE SWEEP: one station does essentially all the work

Same frame, same `Bud0c`, same seed, only k varies. Each k shrunk toward the SENSORLESS rung so
every count is scored against the same parent (chaining k-1 → k would be path-dependent).

| k | cities | cumulative gain | step |
|---:|---:|---:|---:|
| **1** | 47 | **17.02%** | **+17.02** |
| 2 | 48 | 17.85% | +0.83 |
| 3 | 48 | 17.38% | −0.46 |
| 4 | 48 | 18.50% | +1.11 |
| 5 | 48 | 18.82% | +0.33 |
| 6 | 48 | 18.60% | −0.23 |
| 7 | 48 | 17.98% | −0.62 |
| 8 | 42 | 17.36% | −0.62 |

**Non-monotone from k=2 onward**, which is the signature of noise rather than structure. Paired
within city and bootstrapped over cities (2000):

| k vs 1 | paired median | 95% |
|---:|---:|---|
| 2 | **+0.01 pp** | [+0.00, +0.10] |
| 4 | +0.13 pp | [+0.00, +0.42] |
| 8 | +0.15 pp | [+0.00, +0.70] |

🟢 **No count from 2 to 8 beats one station by more than 0.15 percentage points.** One station
gives **17.02% [4.98, 21.83]**.

**The redundancy begins at the SECOND monitor, not the third.** This makes the finding STRONGER
than the ladder's own rungs could express: *one local observation captures essentially everything
a city-mean model can extract from local observation.*

⚠ Pooled, **not band-stratified** — does not establish that one station suffices inside the
deep-tropical band where F.97's inversion is measured. ⚠ Prices stations for a DAILY CITY-MEAN. A
second sensor is what makes a between-sensor comparison possible at all, which is how the
`donor.kandy_sensor_reliability` = 0.603 and the interval centring of §7.9 were obtained. **A pair
buys quality assurance the model does not score.**

### 🔴 AND A PROSE ERROR THE SWEEP EXPOSED

`ladder()` sets `b2 = pool[:min(6, len(pool))]` — the second ground rung uses **SIX** stations, so
the step from `Bud1` adds stations **3, 4, 5, 6**. The thesis described it as **"monitors three to
eight"** in six places, plus "three through eight" in Ch9 and T9_1.

Not merely wider: **the two ranges have opposite signs.** Stations 3→6 give **+0.75 pp**;
stations 3→8 give **−0.49 pp**. All nine occurrences corrected to "three to six" or reworded.

⚠ **Claim keys containing `stn3to8` are HISTORICAL AND WRONG** (`boot.*.stn3to8.*`,
`order.stn3to8_*`). They describe the 2→6 step. **Not renamed**: a key rename breaks every
reference in one commit and the gate cannot distinguish a rename from a drift. The notes carry
the correction and the prose says "three to six".

### Family

Third instance of spec, prose and implementation disagreeing without anything catching it —
after **F.84** (`Bud0` using one of three admitted streams) and gotcha **#85** (MAIAC coverage
inherited from a different stream's pull). Every gate in the project checks that a number is
CURRENT; none checks that a number is DESCRIBED correctly. **Found by a user asking why the
number was two.**

Claims: `stn.*` (7).


## F.103 — 🔴 deliberate siting does NOT beat convenience siting, tested on 43 dense-network cities

`scripts/siting_experiment.py` → `siting_experiment{,_fixed}.{csv,json}`. Prompted by the user
pointing out the obvious: F.100 said ONE city cannot test the campaign's premise, but the panel
is full of cities with dense networks, and **each of them can be made into both designs by
choosing which of its own stations to fit on**.

### The design

43 cities, 601 stations, 7 covariates. Half of each city fitted, half held out, 40 repeats.
Four fitting subsets, same RidgeCV model on each, Spearman against the held-out stations.

* `clhs` — conditioned Latin hypercube over station covariates. **The proposed design.**
* `convenience` — most road nearby. **What compliance networks actually do**, and what produced
  every frame this project has measured a null on.
* `spread` — maximin geographic separation.
* `random` — the baseline.

⚠ The model MUST be multi-covariate. A monotone function of one covariate cannot have its
held-out RANKING changed by the fitting set, so the experiment would be vacuous by construction.

### 🔴 THE RESULT, and the trap inside it

| method | median rho | best in |
|---|---:|---:|
| **clhs** | **0.257** | 16 |
| spread | 0.200 | 8 |
| **convenience** | **0.143** | 12 |
| random | 0.143 | 7 |

That table says deliberate siting nearly DOUBLES convenience siting. **It is wrong.**

**Paired within city: −0.044 [−0.095, +0.118], winning in 19/43 — FEWER THAN HALF.**

🔴 **Difference of medians +0.114 against a paired median of −0.044.** They point opposite ways,
and the difference of medians is the flattering one. **SECOND TIME IN ONE SESSION** — F.102's
temperate band did exactly this (+12.91 vs +0.14). Both times the project's standing rule,
*median of ratios and never a ratio of medians*, is what catches it. Had the median table been
reported, the claim would have been that deliberate siting doubles spatial skill.

⚠ **UNDETECTABLE, not refuted.** The interval spans zero and does not exclude a +0.118 advantage.

### ⚠ The promised robustness check RETURNED NOTHING, and the reason is arithmetic

Each method picks its own fitting set, so each is scored on a DIFFERENT held-out set — a method
could win by leaving an easier remainder. The docstring promised a fixed-holdout re-check before
any winner was believed. It was run (`--fixed-holdout`, `_fixed` outputs).

🔴 **It is uninformative by construction on this panel.** Median city = 12 stations, so a
held-out third = **4**, and a Spearman on 4 points is **quantised to steps of 0.1** (observed
commonest values: exactly 0.4, 0.8, −0.4). Every paired median collapsed to **exactly 0.0000 with
a zero-width interval**, and clhs/convenience/random all showed median rho 0.200. Settling it
needs cities of 24+ stations to leave 8 held out; about **five** exist. **Reported as a limit of
the panel, NOT as a confirmation.**

### 🔴 CONSEQUENCE: the campaign's spatial ambition is dead TWICE OVER

* **F.100**: a campaign of this size cannot DETECT a siting effect at Kandy (needs 96–304 sites).
* **F.103**: there is probably no siting effect TO detect.

The exploratory spatial test that survived F.100 does not survive F.103. **The campaign must no
longer be described as testing the spatial ceiling in any form.** And the gap between published
LUR (R² 0.43–0.83) and this project's convenience frames (rho ~0.3) is **NOT explained by
siting** — it is information.

**Design stratum:** its founding justification is gone. Two thin ones remain — making the
exposure field checkable beyond the three paired locations, and making Kandy the only
deliberately sited city in a 48-city convenience panel (itself weakened by this very result).
⚠ Per F.101 the cost either way is <3% of the instrument budget, so **this is a question about
what the campaign CLAIMS, not what it costs.**

### Minor
`--tag` wrote `_fixed` outputs correctly but the final `print` still named the defaults, which
for several minutes looked like the primary result had been overwritten. Fixed to print what was
written.

Claims: `site.*` (13).


## F.104 — 🟢 cities are NOT independent units, the intervals were too narrow, and every conclusion survives anyway

`scripts/cluster_bootstrap.py` → `cluster_bootstrap.{csv,json}`. Raised by an external reviewer
and correct as stated: the ladder's intervals resample cities independently, but cities share
national programmes, instrument fleets, siting conventions, calibration practice and processing
chains. **Eleven of the forty-eight belong to one national network.**

### The construction

A two-level bootstrap: clusters resampled with replacement, then cities resampled within each
drawn cluster. The cluster is (network × country); CNEMC is one cluster of 11, OpenAQ cities
cluster by country. **48 cities fall into 29 clusters, 23 of them singletons.**

### 🔴 The reviewer is right about the width

| step | median | city 95% | **cluster 95%** | wider by |
|---|---:|---|---|---:|
| first two sensors | 17.85 | [4.57, 23.49] | **[4.53, 31.94]** | **1.45×** |
| stations three to six | 0.10 | [0.03, 0.89] | **[0.02, 1.37]** | **1.56×** |
| a background series | 40.55 | [27.89, 45.31] | **[22.30, 49.93]** | **1.59×** |

On the MAIAC ladder the background rung widens by **1.97×**. So the city count overstates the
effective sample size everywhere, and **an interval quoted over cities is optimistic by roughly
half again.**

### 🟢 And every conclusion survives, the null most of all

- The background remains the largest gain, with a lower bound of **22.3%**.
- **Stations three to six remain bounded above by 1.37%** (0.54% on MAIAC). *A null that
  survives a wider interval is strictly stronger than one that does not*, so the redundancy
  result is **improved** by the objection rather than damaged by it.
- The first two sensors keep a lower bound of 4.5%.

### 🟢 THE DEEP-TROPICAL INVERSION IS COMPLETELY UNAFFECTED — and the reason matters

| stream | paired | city 95% | cluster 95% |
|---|---:|---|---|
| GHAP | +3.60 pp | [−14.34, +36.27] | **[−14.34, +36.27]** |
| **MAIAC** | **+33.34 pp** | [+7.00, +50.07] | **[+7.00, +50.07]** |

Identical to four decimal places. **The 13 deep-tropical cities fall into 12 clusters**, so that
band is almost entirely singletons and there is no clustering to correct for. The reviewer's
objection therefore bites on the **pooled** numbers, which are dominated by CNEMC, and **not on
the band-stratified recommendation that Kandy actually depends on.** That is a useful and
slightly surprising asymmetry: the pooled result is the one with the dependence problem.

### 🔴 A statistic that had to be withdrawn from its own output

The first run reported an intra-class correlation of **0.82 to 0.99**, which reads as
overwhelming network dependence. **It is an artefact of the grouping.** Twenty-three of the
twenty-nine clusters hold a single city, and a singleton has zero within-cluster variance by
construction, so its entire deviation is booked as between-cluster variance and the statistic is
dragged toward one regardless of the truth. Restricted to cities that have a cluster sibling the
ICC is **0.23 to 0.65** — still substantial, and now meaningful. **The honest headline diagnostic
is the interval width ratio**, which comes from resampling and carries no such artefact.

Claims: `clust.*` (23).

---

## F.105 — 🟢 the spatial null is a property of the DATA, not of one model family — seven families, none wins

`scripts/spatial_tournament.py` → `spatial_tournament.{csv,json}`. The external reviewer's
methodological omission, fairly identified: the registered null compared one learned family
against one raster, and never tried the conventional spatial toolkit.

### 🔴 A distinction the objection does not make, and it decides half the answer

Two of the four families named — **kriging and geographically weighted regression** — estimate a
surface *from observations at the target*. Kriging interpolates between measured points; GWR fits
a local regression around each location from nearby measured points. **A city with no monitors has
no nearby measured points.** They are `Bud4` methods proposed for a `Bud0` problem. Rather than
exclude them by argument the tournament runs twice, admissible and oracle.

### The admissible arm — leave-one-CITY-out, 47 cities, 636 stations, 60 predictors

| family | median ρ | paired vs benchmark | 95% over cities | beats |
|---|---:|---:|---|---:|
| **benchmark** (built-up 2.4 km) | **0.301** | — | — | — |
| GP on covariates | 0.301 | **+0.018** | [−0.012, +0.056] | 25/47 |
| random forest | 0.280 | −0.026 | [−0.091, +0.047] | 20/47 |
| **stepwise LUR** (as published) | 0.266 | **+0.010** | [−0.049, +0.070] | 26/47 |
| ridge / mixed effects | 0.250 | −0.000 | [−0.091, +0.073] | 23/47 |
| elastic net | 0.212 | −0.012 | [−0.057, +0.062] | 22/47 |
| gradient boosting | 0.196 | −0.081 | [−0.119, +0.091] | 19/47 |

**Not one admissible family beats the benchmark by more than the registered detection limit of
0.130.** The best is +0.018. **Conventional stepwise land-use regression — the exact class the
reviewer named, and the class that reaches R² 0.43–0.83 in published campaigns — buys +0.010.**
A linear mixed model with a city random intercept, the hierarchical structure asked for
separately, is indistinguishable from ridge.

### The oracle arm — the target city's OWN stations visible, and it is WORSE

| family | median ρ |
|---|---:|
| IDW | 0.190 |
| GWR | 0.073 |
| kriging | 0.048 |

🔴 **All three sit below the admissible benchmark of 0.301.** A city that HAS a network, using the
methods designed for that case, ranks its own stations worse than a single free raster ranks a
city it has never seen. This independently reproduces **F.60** and extends it from IDW to kriging
and GWR.

### 🔴 A BROKEN FIRST RUN, and the mechanism is worth keeping

The oracle arm first reported kriging at **−0.833** — not poor but near-perfect *anti*-correlation,
which is a signature of an artefact rather than a result. Cause: the target was standardised within
city using **every** station, so it sums to zero; hold one out and the mean of the remainder is
exactly −z_i/(n−1), a strictly decreasing function of the held-out value. **Measured directly, the
leave-one-out training mean correlates with the held-out value at exactly −1.000 in all 46
cities.** Any model reverting toward its training mean is dragged toward −1 whatever its skill.
The fix is the standard rule that was broken: **fit the normalisation on training points only.**
Corrected, kriging is 0.048. The admissible arm never had the problem, because the whole target
city is withheld.

Claims: `tour.*` (21).

---

## F.106 — 🔴 the representativeness error IS externally identifiable, and it is 2.6 to 17 times too small

`scripts/srep_external_check.py` → `srep_external_check.{csv,json}`. The reviewer's sharpest
technical point, quoted in the script: *"you are effectively asking the model to help estimate how
wrong its own unresolved spatial representation is. What external information identifies `s_rep`?"*

### The external identification

Wherever two or more instruments fall **inside one model cell**, the spread between them measures
the point-versus-area error directly, with no field consulted and no pattern assumed. The panel
contains **14 such cells holding 36 instruments across 12 cities**; Kandy's 2004–06 transect
contains **3 more holding 7 sites**.

| source | within-cell CV | × the model |
|---|---:|---:|
| **panel instruments** | **0.140** | **2.6** |
| **Kandy transect** (lower bound) | **0.911** | **16.9** |
| model `s_rep` proxy | 0.054 | 1.0 |

🔴 **The estimator is too small by a factor of at least 2.6, and at Kandy by at least 17.** The
Kandy figure is a *lower* bound because three of its seven sites are censored at an upper sampling
limit, and censoring can only shrink an observed spread — so the bias runs toward the model and
cannot have manufactured the conclusion.

### ⚠ WHAT THIS DOES AND DOES NOT AFFECT — the distinction decides the consequence

`representativeness_sigma` appears **only** in `src/modular/observation.py` and its tests. It is
**not wired into production**, and the shipped 90% interval's width comes from the conformal
`T05–T95` propagation instead. So this does **not** overturn gotcha #75: the shipped width is
right for the **areal** quantity, and de-biasing each sensor's own offset still restores coverage
to 92.2%.

What it does is **catch a defect in the target architecture before it did any damage.** The
specification requires the observation model to exist *before* any CEA or NBRO record is ingested,
precisely so the first comparison is not another naive co-location. Had `s_rep` been wired in as
written, the first point-level interval built against real Kandy data would have been **too narrow
by a factor of three or more**, and the resulting apparent over-confidence would have looked like
a field error rather than an operator error.

**The honest statement, now with a number:** the interval is calibrated for an areal quantity and
understates point-level uncertainty; the observation model must take `s_rep` from co-located
instruments, not from the field's own neighbourhood gradient.

Claims: `srep.*` (8).

---

## F.107 — 🟢 an independent Sri Lankan calibration study corroborates F.63 and prices the instrument-class confound

Senarathna, Attanayake, Bergin, Bhave, Vithanage, Harischandra & Bowatte (2026), *Environmental
Monitoring and Assessment* **198**(7):786, DOI `10.1007/s10661-026-15623-4`, published 2026-06-30.
Verified through Crossref and Europe PMC. Flagged by an external reviewer as absent from the
bibliography; it was published after the literature sweep.

**Three of its authors are already load-bearing in this project** — Senarathna supplies the
diurnal reference, Attanayake the RF-CNN record (F.65), and Bowatte is the supervising author.

### What it supplies

- 🟢 **INDEPENDENT CORROBORATION OF F.63.** *"The effectiveness of calibration models developed in
  Colombo decreased when they were applied to PM2.5 data from Kandy, suggesting limited
  transferability across different climatic zones."* F.63 reached the same conclusion from a
  different quantity — daily concentration correlation **r = 0.604** against a **0.846** benchmark
  — and concluded the central highlands decouple coastal Colombo from inland Kandy. **Two
  unrelated measurements, one conclusion. Colombo stays refuted as a Kandy donor.**
- 🔴 **A MECHANISM FOR THE INSTRUMENT-CLASS CONFOUND.** Applying a wet-season calibration to
  dry-season data produces a mean absolute percentage error of **26.57%**. The deep-tropical cell
  of this project's panel is **69–77% low-cost**, against 25% elsewhere, so a season-dependent
  calibration error is a concrete route by which part of the band difference could be **measurement
  behaviour rather than atmospheric behaviour**. This does not overturn the inversion — it names
  the confound the thesis had only been able to label.
- 🟢 **A BOUND ON DEVICE-TO-DEVICE NOISE.** Harmonised sensors agree to **10% variability**, which
  is the quantity behind `w_Bud2` differing between reference (0.000) and low-cost (0.900) strata:
  averaging more low-cost devices cuts noise, averaging more reference monitors does not.
- ⚠ **A LIVE QUESTION ABOUT THE TORRINGTON PARK BAM.** The study's Kandy reference is a **BAM-1020
  at Torrington Park**, the instrument this project recorded as **defunct** on the user's report
  (2026-08-22). Either the record is historical or the instrument was operating during their
  campaign. **This is worth resolving**, because F.101 prices a reference anchor at 10,000–40,000
  USD and a working or recoverable BAM in Kandy changes the largest line in the campaign budget.
  Recorded as an open question, not a correction.
- 🟢 Kandy-specific models incorporating temperature and relative humidity reach **R² 0.84 wet /
  0.92 dry**, so a well-calibrated low-cost sensor at Kandy is achievable — relevant to the
  campaign's co-location protocol.

⚠ Different sensor type from FECT's (TSI BlueSky against PurpleAir), so this does not directly
re-validate W5; it corroborates the *practice*, not the specific slopes.


## F.108 — 🔴 an abstract sentence that mislabelled which sensitivity axis it was quoting

Caught by the external reviewer on the rebuilt document. The abstract read *"sensitive to the
definition of the background window across the range 0.466 to 0.501"*. **Those numbers are the
min and max over ANCHORED YEARS** (`partition.f_lo`/`f_hi`), not over window definitions. The
partition has **three separate sensitivity axes** and the body reports all three correctly:

| axis | range |
|---|---|
| anchored years | **0.466 – 0.501** |
| `F_min` parameter sweep, fourfold | 0.482 – 0.509 |
| **background-window form** (calendar-day → 24 h → 48 h) | **0.489 – 0.547** |

The abstract attached the right numbers to the wrong descriptor, which understated the
window-form sensitivity by excluding its largest member — the 48-hour form at 0.547, which the
body already flags as drifting because the window exceeds the timescale on which `B` is defined.
**Introduced 2026-09-07 while tightening the abstract in response to the same reviewer's earlier
round**, so it is a defect created by a correction. Now reads: *across the anchored years the
fraction ranges 0.466 to 0.501; alternative background-window definitions give 0.489 to 0.547,
the upper end belonging to a window longer than the timescale on which the background is defined.*

⚠ **The claims gate could not have caught this.** Every token resolved correctly; what was wrong
was the English clause naming what the tokens measured. **The gate protects values, not the
sentences that describe them** — the third distinct instance of that limit after gotchas #86
(a figure drawing a retired input) and #90 (a build reading a stale table).

### The rest of the round was claim calibration, not repair
The reviewer's own framing, and it is the right one: *"the core experimental architecture works;
some individual estimands need narrower interpretation."* Four wordings tightened, none of them a
model change.
- **The deep-tropical ordering** now carries its own bounding sentence: *the available panel
  supports a deep-tropical ordering in which local observations outperform the background proxy;
  the extent to which that reflects an atmospheric regime rather than a measurement regime remains
  unresolved.* Abstract and §7.3 both.
- **The background rung's conditionality reaches the abstract**, including the fall to
  **37%** donor recovery in Kandy's own stratum, so the abstract states transferable information
  rather than a figure a rural station would deliver at Kandy.
- **The partition's first appearance** (§2.3, where a reader meets it before Chapter 6) now
  carries the assumptions and the "not a source apportionment" qualifier, which previously lived
  only in §6.6.
- **"Marginal predictive value" is now the dominant term in results**: §7.2's heading, Table 7.1's
  caption, and the abstract's statement of the estimand. *Value of information* is reserved for
  the conceptual frame in Chapter 3. Table 7.1's `Bud1 → Bud2` row also had "six further sensors"
  where the code takes `pool[:6]`; corrected to **stations three to six** (gotcha #92 again, a
  tenth site).


## F.109 — 🔴 THE KANDY RECOMMENDATION IS A STATEMENT ABOUT AVERAGE DAYS; ON EPISODES THE ORDERING REVERSES

`scripts/loss_sensitivity.py --stream maiac` → `loss_sensitivity.{csv,json}`. The external
reviewer's largest surviving methodological point: *"your entire observation-value framework uses
daily RMSE... a station that contributes almost nothing to ordinary daily RMSE might be extremely
valuable for high-PM episodes."* The thesis had conceded this in prose. **Conceding is weaker than
measuring, so the ladder was re-scored.** Nothing about the construction requires RMSE: the tiers
are nested and the shrinkage is fitted identically whatever the scoring rule.

Four losses, on the **honest MAIAC stream** (scoring this on the retired fused product would not
answer the question asked): `rmse` · `mae` · **`tail`**, RMSE on days in the city's observed top
decile · **`exceedance`**, one minus balanced accuracy at the WHO 24-hour guideline of 15 µg/m³.

### 🟢 Two results are LOSS-ROBUST, and one of them is strengthened

| step | rmse | mae | tail | exceedance |
|---|---:|---:|---:|---:|
| first two sensors | 22.88 | 23.13 | **5.22 [−3.3, 15.6]** | **0.00 [−1.3, 4.8]** |
| **stations three to six** | **0.13** | **0.00** | **0.00** | **0.00** |
| **a background series** | 33.13 | 34.08 | **39.47** | **33.42** |

🟢 **The redundancy null survives every loss.** The natural counter-argument — that extra stations
earn their keep on episodes rather than on average days — is exactly what `tail` and `exceedance`
would reveal, and they show **zero under both**. This is the single most exposed result in the
thesis and it is now the most robust.
🟢 **The background rung is largest under every loss, and largest of all on the TAIL (39.47%).**
A regional background carries the episode signal, which is coherent with W2: Kandy's episodes are
substantially transboundary events, and a background series is what sees them coming.

### 🔴 AND THE RESULT THAT DOES NOT SURVIVE IS THE ONE KANDY DEPENDS ON

The deep-tropical inversion, paired within city, n=13:

| loss | local minus background | 95% over cities | favours |
|---|---:|---|---|
| rmse | **+33.67 pp** | [−2.28, +53.38] | local |
| mae | **+42.21 pp** | [−13.26, +50.40] | local |
| **tail** | **−16.38 pp** | [−26.22, +15.78] | **background** |
| **exceedance** | **−7.57 pp** | **[−32.10, −2.68]** | **background, EXCLUDES ZERO** |

🔴 **The ordering flips sign between average-day and episode losses, and on exceedance the
interval excludes zero in the background's favour.** The recommendation that Kandy should buy a
local observation before a regional one is therefore **a statement about daily city-mean accuracy**.
If the purpose is exceedance detection or health alerting — which Chapter 2 names as a stake —
**the measurement says the opposite.** The reviewer predicted precisely this and it is what
happened.

⚠ **This does not overturn Chapter 9's recommendation; it scopes it.** The delivered product is a
daily city-mean field, and for that product local wins. What changes is that the recommendation
may no longer be stated without naming its loss.

### ⚠ A fragility worth recording about the headline itself
This reimplementation reproduces the recorded RMSE inversion median closely (**+33.67** here
against the recorded **+33.34**) but its interval **includes zero** where the recorded one excludes
it (**[+7.00, +50.07]**). The difference is resampling detail on **n = 13**, not a disagreement
about the estimate. **An interval on thirteen cities that excludes zero under one bootstrap and
not under another is not a robust exclusion**, and the inversion should be quoted with that
fragility attached rather than as a clean significance claim.

Claims: `loss.*` (39).


## F.110 — 🔬 two independent reviewers, one measurable style claim, and five results promoted or demoted

Two further external assessments of the finished thesis, both landing at **91–93/100** and both
agreeing the methodology is sound and the remaining work is claim calibration. No computation
overturned anything; what changed is what the document *emphasises*.

### 🔴 A style claim that was checkable, and was checked
Reviewer 2 wrote that the construction *"X is not Y. It is Z"* recurred **"dozens of times almost
verbatim"** and might read as machine-written. **Counted, it appears 8 times in 33,694 words.**
The specific charge is wrong. But the underlying diagnosis is right, and two other tics are
genuinely uniform:

| tic | before | per 1000 words | after |
|---|---:|---:|---:|
| `rather than` | 189 | 5.6 | **147** |
| paragraph-opening **bold** | 178 of 535 paragraphs (**33%**) | — | **78 (15%)** |

Both ran at a near-constant rate in *every* chapter (4–8 and 2–12 per 1000), which is what makes a
voice read as machine-set. Thinned with rotating alternatives so that removing one tic did not
install another, skipping any occurrence already preceded by a comma. **Three rewrites broke the
sense and were repaired by hand** — one inverted a comparative (*"specifying one of those counts,
not the other"*), two were merely awkward. **A mechanical style pass needs a human read of every
diff**; the guard rails prevented syntax errors, not meaning errors.

### 🟢 Promoted: the dispersion failure is a headline, not a caveat
Both reviewers said the same thing and they are right. The raw emission surface ranks
neighbourhoods at **0.371**; passing it through the terrain-steered dispersion solver **lowers**
that to **0.274**, improving **3 of 10** cities. That was reported honestly in §8.4 and §6.1 and
mentioned in neither the abstract nor Chapter 1. **The measurement framework works better than the
spatial model it was built to evaluate.** Now stated in both.

### 🟢 Promoted: the loss reversal reaches the abstract
A skimming examiner could previously have missed that the Kandy recommendation inverts on episode
and exceedance losses (F.109), because it lived in §7.2.1 and §9.1. It is now in the abstract and
in Chapter 1's summary.

### 🔴 Demoted: the attributable-burden projection moved to **Appendix E**
Both reviewers, independently. Labelling it an illustrative projection was not enough, because a
figure of the form *"N deaths per year"* detaches from its caveats the moment anyone quotes it and
its interval propagates only the response-function uncertainty [⚠ corrected 2026-10-07 (F.124): the code propagates
the field's q05/q95 exposure through the central GEMM, so the interval carries field spread and NO response-function
uncertainty — `health_burden.py:91–104`]. §7.11 keeps the **exposure
weighting**, which is a measurement on this project's own raster; the mortality arithmetic is an
appendix with its own statement of why it is not a result.

### Four further narrowings
- **`partition.f` now prints to three significant figures, 0.483 not 0.4828.** The fourth digit is
  unsupported: the value moves 0.035 across anchored years and 0.058 across window forms. Displaying
  it read as *overclaiming by formatting* next to scrupulously hedged prose.
- **"Any analysis that prices observations against a covariate trained on them will under-price
  them"** → the measured statement: *in this nested construction, contamination showed up as an
  understatement of the rung above, not an inflation of the contaminated rung*. Generality untested.
- **What is validated is named**: a budget-matched measurement procedure on **monitored valley and
  basin cities**, applied to a monitorless one **by analogy**. The target is by construction the
  kind of city the validation set excludes, so the transfer is resemblance, not a transportability
  theorem.
- **Reproducibility restated as auditable and reproducible *conditional on obtaining the source
  datasets***, which the third-party data licences make the honest ceiling.

⚠ **Raised and NOT acted on, because it is the user's call:** reviewer 2 suggests the title and
framing should say outright that this is a value-of-information study carrying a Kandy case study,
not a Kandy air-quality map. The thesis argues that in its text; the title does not.
⚠ **Declined, on standing instruction:** both reviewers asked for a 15–25% length cut. Thesis
length is not a concern for this user, and the round added measured content.


## F.111 — 🟢 EO foundation-model embeddings do NOT break the spatial ceiling, and now the null is BOUNDED

`scripts/embedding_spatial_test.py` → `embedding_spatial_test.{csv,json}`.
**Registered at OSF [`6udm3`](https://osf.io/6udm3/)** (project `ng2tc`), lodged
2026-09-09 **before the script was written**. Prereg: `docs/prereg_embedding_spatial_2026-09-09.md`.

### Why it was run, given six prior nulls
One of those six used AlphaEarth embeddings (F.27) and returned partial ρ **+0.066**, p = 0.80. But
**F.28 already retracted how hard that null could push**: its minimum detectable partial ρ was
**0.65 / 0.82 / 0.96** on 17 / 10 / 6 stations. It excluded only a *large* effect. Meanwhile F.105
built a frame resolving **0.130** on **47 cities and 636 stations**, and the embeddings had never
been tested on it. An external reviewer independently named the gap: the benchmark is *"the best
predictor among the predictors you happened to assemble, not a mathematical maximum."*

### The result: all three confirmatory tests fail, as registered

`GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL`, 64 dims, 10 m, 2023 mosaic, 100 m buffer, **100% coverage
of 636 stations**. Leave-one-CITY-out, both sides standardised within city.

| model | median ρ |
|---|---:|
| benchmark raster (`lc_built_2400`) | 0.301 |
| **embeddings alone** | **0.327** |
| 60 existing predictors | 0.250 |
| existing + embeddings | 0.273 |

| test | paired | 95% over cities | wins | verdict |
|---|---:|---|---:|---|
| **E1** embeddings vs benchmark | **−0.028** | [−0.170, +0.084] | 21/47 | fail |
| **E2** +embeddings vs existing | **−0.002** | [−0.064, +0.049] | 23/47 | fail |
| **E3** partial ρ, benchmark removed | **+0.191** | **[−0.007, +0.355]** | — | undetectable |

🟢 **The claim this licenses:** *on 47 cities and 636 stations, 64-dimensional EO foundation-model
embeddings do not beat the best single globally available raster by more than 0.130 in rank
correlation.* **The previous embedding null could resolve 0.65; this one resolves 0.130** — a
five-fold tightening of the same question, and it converts an underpowered null into a bounded one
exactly as Phase 2 did for the learned pattern. **The seventh null, and the second with a detection
limit fixed in advance.**

### 🔴 GOTCHA #91 FOR THE THIRD TIME, and it would have been the headline
Unpaired, **embeddings post the highest median of anything tested, 0.327 against the benchmark's
0.301** — they appear to beat the best free raster and to beat the entire 60-predictor set. **Paired
within city the same comparison is −0.028, winning 21 of 47.** Opposite signs again. Had the median
table been reported as the result, this would have been written up as *foundation-model embeddings
break the spatial ceiling*. Third occurrence after F.102's temperate band (+12.91 vs +0.14) and
F.103's siting experiment (+0.114 vs −0.044).

### ⚠ E3 is marginal, not zero, and that is the honest reading
The partial correlation is **+0.191 with a lower bound of −0.007** — it fails by seven thousandths.
It is also **roughly three times F.27's point estimate of +0.066**, measured with far more power. The
registered verdict is *undetectable* and that stands, but *"embeddings carry no independent signal"*
would be a stronger statement than the data support. **This is the quantity a follow-up should
target**, and the obvious design is more cities rather than more bands.

### What did not need checking
The registration made a PASS provisional on auditing AlphaEarth's training corpus for ground-monitor
ingestion (the C1/F.95 lesson). **A failure needs no such check**, because contamination could only
have inflated the score. The audit is therefore not required and was not done.

### Context that makes the null unsurprising rather than disappointing
Published prior art closest to this test ([Quito, *Remote Sensing* 17:3472,
2025](https://www.mdpi.com/2072-4292/17/20/3472)) reports R² ≈ 0.71 for NO₂ and SO₂ from these same
embeddings but only *moderate* accuracy for **PM2.5** — the pollutant here. NO₂ is a sharp local
traffic tracer; PM2.5 is regionally dominated and partly secondary. And F.68/F.69 establish that
Kandy's within-city signal decays over tens to hundreds of metres, so the pattern is **sub-grid by
construction** and no annual surface covariate can place it. ⚠ A null still does **not** establish
that sub-kilometre PM2.5 is unpredictable; it bounds what this information recovered on this frame.

Claims: `emb.*` (14).

### F.111b — a cheap screen that rules out the next obvious covariate before anyone builds it

Two gaps surfaced while investigating what else GEE could supply, both admissible at `Bud0`.

**🔴 The 60 LUR predictors contain no chemical tracer.** Every one is a land-surface proxy: NDVI,
tree, water, population, built-up, night lights, land cover, roads, distance-to-road. A satellite
NO₂ column would be a direct observation of co-emitted combustion, and the Quito study found NO₂
far more predictable from these same embeddings (R² ≈ 0.71) than PM2.5. It is the most obvious
remaining candidate.

**It was screened in one probe rather than tested in a full experiment.** For a covariate to place
within-city structure it must first *vary* within a city. Median within-city coefficient of
variation, 8 cities and 90 stations, TROPOMI NO₂ 2023 annual mean:

| quantity | median within-city CV |
|---|---:|
| TROPOMI NO₂ column | **0.198** |
| the benchmark raster (built-up, 2.4 km) | **0.445** |
| the target itself (observed PM2.5) | 0.214 |

**NO₂ carries 0.45× the within-city contrast of the benchmark that already fails to clear the
bar**, which is what a 3.5 × 5.5 km pixel predicts against a 1 km target. ⚠ Its CV happens to sit
near the target's own (0.198 against 0.214), and that is a coincidence of scale, not evidence:
matching variance is not matching pattern. **Recorded as a screen, not a null** — no bar was
registered and none was tested. NO₂ as a *daily city-level driver* on the temporal axis is a
different question and remains untested.

**🔴 The ladder's driver set contains no precipitation and no humidity.** `FEATS` is temperature,
u/v wind, wind speed, boundary-layer height and two day-of-year terms, so **wet removal is entirely
absent from the model's meteorology**. Table 9.1 already carries this as `NO MEASUREMENT: a known
structural gap`. ERA5-Land daily precipitation is global, free, and returned values at 29 of 30
probe stations (⚠ de-accumulate, gotcha #60).

⚠ **This is not a cheap change despite being a cheap pull.** Precipitation enters `Bud0a`, the
bottom rung, and **F.84 is the record of what happens when the bottom rung moves: every gain above
it changes.** Adding it means re-running and re-registering the ladder, not appending a column.


## F.112 — 🟢 NO F.84 REPEAT: the unused driver was unused harmlessly, and a fourth medians trap

`scripts/precip_ladder_test.py` → `precip_ladder.{csv,json}`.
**Registered at OSF [`z89kt`](https://osf.io/z89kt/)** (project `x7a8j`), lodged before the script
was written. Prereg `docs/prereg_precipitation_ladder_2026-09-09.md`.

### What was actually being tested
Not a data gap. **`total_precipitation_sum` was already in the scored frame** — pulled, merged, and
never referenced, because it is absent from `FEATS`. So `Bud0a` held a driver its budget admits,
in its own inputs, unused. **That is the F.84 defect class**, which moved the headline from 25.6%
to 17.9%. `require_covers()` cannot catch it: it asserts coverage at *stream* level and cannot see
an unused variable inside an admitted stream.

### 🟢 The result — P1 and P2 both REFUTED, which is the good outcome

Both arms fitted on **one fixed city set**, identical seed, station roles and machinery; the only
difference is one feature.

| registered prediction | result | verdict |
|---|---|---|
| **P1** the bottom rung improves | **−0.129%** [−4.561, +5.780] | **REFUTED** |
| **P2** the gains above it shrink | paired **+0.000** [−4.88, +1.61] | **REFUTED** |
| **P3** the redundancy null survives | 0.37 → 0.69, paired **+0.000** [−0.01, +0.23] | **HOLDS** |
| **P4** the background stays largest | 28.53 → 32.12 | **HOLDS** |
| **P5** deep-tropical ordering does not reverse | +19.84 → **+9.20** pp, both exclude zero | **HOLDS in direction** |

**There is no F.84 repeat.** An 11 km reanalysis daily rainfall total does not improve daily
city-mean prediction on this panel, so the variable was unused *harmlessly* and no published gain
is overstated because of it. **This closes the `NO MEASUREMENT` row Table 9.1 carries for
precipitation** — it is now a measured null rather than an unexamined gap.
⚠ It is **not** evidence that wet removal does not matter. It is evidence that this product, at
this resolution, on this loss, does not help.
⚠ **P5 holds in direction but its magnitude halves**, +19.84 → +9.20 pp. Both intervals exclude
zero, so the recommendation survives, but the deep-tropical margin is sensitive to the driver set
as well as to the satellite stream (F.97) and the loss (F.109).

### 🔴 GOTCHA #91 FOR THE FOURTH TIME — and this is the most instructive instance yet
Unpaired, the first-two-sensors gain reads **35.05% without precipitation against 27.42% with**, a
7.6-point drop that is exactly the shrinkage **P2 predicted**. Paired within city it is
**+0.000 [−4.88, +1.61]**. **The unpaired comparison would have CONFIRMED a registered prediction
that the paired comparison refutes.** Every previous instance (F.102, F.103, F.111) produced a
flattering number; this one produced a *confirming* number, which is harder to resist. Registering
the analysis is what made it visible.

### ⚠ These numbers are NOT the published ladder, and must not be quoted as it
The coverage gate keeps **37 of 48 cities**, 35 of which score in both arms. On that subset the
first rung reads **35.05%** against the published **17.9%** on 48 cities. That gap is the city
subset, not precipitation. **The two arms are comparable to each other and neither is comparable to
the headline.**

### ⚠ A hypothesis about the exclusion, tested and refuted
ERA5-Land has no data over water (a recorded trap), so the obvious expectation was that the
low-coverage cities would be coastal. **They are the opposite.** Excluded cities are **18% coastal
against 51%** for those kept, with a median coast distance of **187 km against 46 km**. The gap is
inland, not maritime, and its cause is unidentified. Recorded because the plausible explanation was
checked rather than assumed.

Claims: `precip.*` (16).

⚠ **CORRECTED BY F.113 (2026-09-23).** Every number in this entry was fitted with city 3147 carrying
NaN geography. The corrected values, and a different reading of **P4**, are in F.113. This entry
is kept unchanged as the record of what was reported.

---

## F.113 — 🔴 a C7 defect in three ladder scripts, and a pooled headline that does not survive pairing

**Found 2026-09-21** by the pandera structural guard (`src/modular/schemas.py`). **Fixed and
re-scored 2026-09-23** (`restrict_to_stream_complete`, commit `ccef683`). Old outputs:
`data/processed/modular/_backup_pre_c7fix_2026-09-23/`.

### The defect
City **3147** (South Africa, subtropical, 518 city-days) is in the ladder pool but absent from
`bud0_static_geo.csv`. A left merge gave it **NaN for all 60 geography features**, and gradient
boosting fitted it without a warning. The C7 guard (`require_covers_units`) had only been wired into
`c1_satellite_stream_ladder.py`; three later scripts never received it:
`ladder_order_and_bootstrap.py` (F.97), `loss_sensitivity.py` (F.109), `precip_ladder_test.py`
(F.112). `ladder_maiac.py` (**F.96**) already filtered to geography cities and is **unaffected**.
3147 was never itself scored in F.112; it entered as **training data for every other city**. The
effect was not small.

### What moved (58 claims regenerated; `build_claims.py --check` reproduces all 566)
| result | before | after | consequence |
|---|---|---|---|
| **F.109** deep-tropical RMSE inversion | +33.7 [−2.3, 53.4] | **+33.3 [7.0, 50.1]** | Now reproduces F.96/F.97c. **F.109's "fragility" reading (the interval spans zero because of resampling detail on 13 cities) is WITHDRAWN: the gap was this defect.** |
| F.109 exceedance inversion | −7.57 [−32.1, −2.68] | **−15.9 [−38.1, −1.54]** | Excludes zero on both. The sign-flip stands, and is larger. |
| F.109 background gain, rmse / mae / tail / exceedance | 33.1 / 34.1 / 39.5 / 33.4 | **37.1 / 38.0 / 38.4 / 28.0** | Tail is still the largest, now by 0.4 points over mae. |
| **F.97** stations 3–6, without / with background | 0.13 / 2.81 % | **0.23 / 2.97 %** | Order-robust in conclusion. "More than twenty times" becomes **about thirteen times**. |
| F.97 background after 2 / 8 stations | 38.03 / 40.56 % | **37.61 / 38.44 %** | Still order-robust. |
| **F.112** P1 bottom rung | −0.13 % | **−1.04 % [−5.5, +4.3]** | Still REFUTED. |
| F.112 P2 first two sensors, paired | +0.000 | **−0.30 [−2.1, +3.2]** | Still REFUTED. |
| F.112 P5 deep tropics without / with | +19.8 / +9.2 | **+16.4 / +8.6** | Still halves; the with-precipitation interval now spans zero [−3.8, +34.6]. |
Unaffected: F.96, the city bootstrap (`ladder_bootstrap.csv` reads published outputs), F.97c's
paired inversion.

### 🔴 F.112 P4 was never supported when paired, even before the fix
F.112 recorded **P4 "the background stays largest": HOLDS** from the medians 32.12 vs 27.42. That
is a difference of medians. **Paired within city** (background gain minus first-two gain, median,
4,000-draw bootstrap over cities) on the same 35 cities:
**old −0.99 [−9.2, +13.8], 17/35 · new +0.02 [−8.6, +7.2], 18/35.** The two gains are
**indistinguishable** on this subset. **P4 is NOT SUPPORTED.** Gotcha #91, fifth instance. The
F.112 "most instructive instance" (unpaired 35.05 vs 27.42 would have confirmed P2) **disappears on
corrected data**: 31.7 vs 31.9.

### 🔴 EXPLORATORY, post hoc: the pooled "background is the largest gain" fails pairing on MAIAC
Not registered. Computed 2026-09-23 because F.112's P4 raised the question for the full panel.
Paired within city, background gain minus first-two gain, `Bud0c` bottom rung:

| stream | unpaired medians (bg vs first two) | **paired** | background larger |
|---|---|---|---:|
| GHAP (fused, retired by F.95) | 40.6 vs 17.8 | **+14.6 [+3.1, +27.2]** | 32/46 |
| **MAIAC (raw, the admitted stream)** | 37.1 vs 23.6 | **+2.3 [−10.9, +21.4]** | 24/46 |
| MAIAC, deep tropics | 10.3 vs 43.7 | **−33.3 [−50.1, −7.0]** | 3/13 |

**On the stream the project uses, "a background series is the largest single gain" across the pooled
panel is a composition effect, not a within-city result.** It holds only on the retired fused stream.
**What survives pairing is band-specific:** in the deep tropics local sensors beat the background
(the F.96/F.97c number, itself post hoc per F.97c). Neither the pooled pairing test nor the band
inversion is covered by an OSF registration (`bkpyr` registers C1/S3, S1, S2, R2, R3 only).

### Lessons
- A structural guard found what four review rounds and every claims gate missed: **the claims gate
  checks that a number is current, not that the frame behind it is whole.**
- **Wire a guard into every script that builds the frame, not the first one.** C7 was "fixed in
  code" for three weeks while three scripts kept the defect.
- **Every A-versus-B comparison of rung gains must be paired.** This includes comparisons of two
  steps in the same ladder, not only comparisons of two arms.

Claims: `loss.*`, `order.*`, `precip.*` (58 regenerated). Pairing numbers above are computed, not
yet tokenised.

---

## F.114 — 🔬 the remaining unpaired headline comparisons, paired: one survives, one sharpens, two fall

**EXPLORATORY, post hoc, 2026-09-25**, prompted by the Paper 1 scope audit
(`docs/paper/paper1_scope_audit_2026-09-25.md`). Every row is the median of within-city
differences, 4,000-draw bootstrap over cities (seed 20260925), from files already on disk
(`ladder_maiac.csv`, `loss_sensitivity.csv`, `ladder_order_variants.csv`; MAIAC stream, city 3147
excluded). Not cluster-bootstrapped; F.104 says pooled intervals widen 1.45–1.97× under clustering.

| comparison | unpaired medians | **paired** | cities > 0 | verdict |
|---|---|---|---:|---|
| geography step minus satellite step (bottom rung) | 10.07 vs 5.97 | **+3.46 [−2.10, +15.15]** | 28/47 | **"geography beats satellite" NOT SUPPORTED** |
| background minus first two, RMSE | 37.1 vs 24.6 | **+2.25 [−9.19, +21.36]** | 24/46 | tie (= F.113) |
| background minus first two, MAE | 38.0 vs 22.8 | **+4.26 [−8.67, +26.75]** | 26/46 | tie |
| background minus first two, **tail** (top-decile days) | 38.4 vs 8.6 | **+32.15 [+14.29, +43.76]** | 34/46 | **background wins, robustly** |
| background minus first two, **exceedance** | 28.0 vs 0.0 | **+28.21 [+14.96, +53.23]** | 32/39 | **background wins, robustly** |
| stations 3–8 with a background present minus without | 2.97 vs 0.23 | **+1.07 [+0.12, +5.59]** | 31/46 | real but ~1 pp; the "13×" ratio overstates it |
| background after 8 stations minus after 2 | 38.44 vs 37.61 | **+0.65 [+0.14, +3.30]** | 32/46 | order-robust within ~1 pp |

### What this changes
- **The loss-dependent ordering is now a PANEL result, not only a band result.** On average-day
  losses a background series and two local sensors are indistinguishable across the panel; on
  episode losses the background wins in about three cities of every four, and the interval
  excludes zero. Combined with F.97c (deep tropics, local wins on RMSE) and F.109 (deep tropics,
  background wins on exceedance), the paired picture is: **what an observation is worth depends
  on the loss first and the climate band second.**
- **"Static geography beats the satellite level" is withdrawn as a finding.** It compared two
  medians from different runs.
- The ordering effect on stations 3–8 is real and small; quote it as about one percentage point,
  never as a ratio.

### Cluster bootstrap (added 2026-09-25, F.104 method)
Two-level resample (network × country clusters, then cities), 4,000 draws, `cluster_bootstrap.py`
functions reused. Background minus first two: **tail +32.15, cluster [+2.26, +43.81]; exceedance
+28.21, cluster [+6.20, +53.24]**, both still excluding zero (28 and 24 clusters). RMSE cluster
[−26.8, +31.6] and MAE [−26.8, +29.3] remain ties. Stations 3–8 ordering effect: cluster
[+0.00, +5.95], borderline. Geography minus satellite: cluster [−3.90, +38.83], still a tie.
**Quote the episode result as robust in direction and uncertain in size** (lower bounds +2 to +6).

Not yet tokenised as claims.

## F.115 — 🔴 the verification pass: labels, frames, four unpaired verdicts, a miscounted registry, and a headline that was one lucky split

**2026-09-25. Re-run of every ladder analysis after a code audit** (user: "make sure nothing is shaky, faulty
or inaccurate"). Plan and full log: `kandy_pm25/docs/verification_rerun_plan_2026-09-25.md`; outputs and
old-vs-new logs in `data/processed/modular/verify_2026-09-25/`; old outputs in
`modular/_backup_pre_verify_2026-09-25/`.

### Defects found and fixed (code)
| defect | effect | fix |
|---|---|---|
| **CNEMC cities unbanded and classed LCS** in every ladder output (band/class merged from the OpenAQ-only manifest; `NaN >= 0.5` is False) | band results covered OpenAQ only; class split read 20 ref / 27 LCS instead of 31 / 16. Deep-tropical results unaffected (no CNEMC city is deep-tropical) | `src/modular/city_meta.py` (`attach_meta`, refuses a missing band) |
| **city 3147 still in `revalidate_ladder.py` and `station_count_curve.py`**; `colombo_zeroshot_bud0c.py` and `learner_sensitivity_bud0c.py` also dropped the censored city 2168 | GHAP pooled first-two 17.85 → **14.95 %**, background 40.56 → **38.44 %** | ONE shared frame builder, `scripts/ladder_frames.py` (verified identical to the MAIAC frame, 30,303 × 77) |
| silent `except Exception: continue` in every scoring loop | cities dropped without a name (1677: no outer ring; 143: < 30 overlap days at k = 1) | `src/modular/runlog.py` (`DropLog`) |
| **four unpaired verdicts** (gotcha #91): independent-background "73 %" (ratio of medians), the loss script's "background largest", z89kt P4, and the order test's "more than twenty times" | see below | paired within city everywhere |
| precip script printed P3/P4 but never computed a verdict | verdicts had been typed | computed in code; P3 "not adjudicable" (no bound registered) |
| "stations 3–8" labels (b2 = pool[:6]) | cosmetic but wrong | relabelled from the slice |

### Corrected numbers (MAIAC unless stated)
- **Order test (F.97):** background after stations 3–6 37.07 %, before 33.12 %; stations 3–6 0.12 % / 2.07 %
  (~17×; GHAP ~13×). "More than twenty times" retired.
- **Station count (F.102):** one station **23.4 % [8.96, 38.88]** (n 46); a second adds **+0.09 [−0.01, +0.35]**
  paired. (CONTEXT's "17.02 [4.57, …]" was the old GHAP value, not a typo.)
- **Independent background (F.54 re-run), paired:** per-city recovery **71 % [44, 82]** (n 19; GHAP 73 % [56, 84]),
  paired −13.8 pp [−20.6, −7.8]; 83 % at ~62 km, 45 % at ~152 km. 20/47 cities have a donor; 4 deep-tropical.
- **Cluster bootstrap (F.104):** 47 cities in **28** clusters (not 29); widening **1.15–2.21×** (not 1.45–1.97).
- **Precipitation (z89kt), verdicts computed:** P1 refuted, P2 refuted, **P3 not adjudicable**, **P4 refuted**
  (+0.02 [−12.63, +7.15]), P5 held in direction ⇒ **1 held / 3 refuted / 1 not adjudicable** (was 3 / 2).
- **Colombo (g6hqb priors), corrected frame:** bias +1.4 % (held), R² vs climatology −0.634 (refuted).
- **Learners (F.88):** background gain 36.8–39.8 % and the stations 3–6 null are robust across HGB, shallow HGB,
  RF and Ridge; the first-two gain is not (22.5–41.3 %: it tracks the weakness of the baseline).
- **Detection limits:** each spatial test now has its own (same simulation): 2jyfg 0.130; 6udm3 E1 **0.180**,
  E2 **0.080**; F.105 families 0.09–0.16. Learned pattern paired **+0.022 [−0.062, +0.050]**, 25/46. Every null stands.
- **D-7 count:** 23 of 47 merged pairs non-concurrent (the lodged 4whsc text says 22).

### Registry (C4)
`#writing/registrations.json` rewritten after an audit of every registration document against this ledger:
seven run registrations hold **48 predictions — 26 held, 17 refuted, 5 not tested / not adjudicable** (was
38 / 25 / 13: bkpyr's C1 and R3 and two g6hqb priors were missing, and nxqgb counted gates, not priors).
Twelve registrations lodged, including amendment 3 (79qkw, pending). **"11 registrations, 13 of 38 refuted" is retired.**

### The headline was one split
The deep-tropical inversion (F.96, F.97c: −33.3 [−50.1, −7.0]) was measured on ONE station split and ONE learner
seed. Over 20 other splits its median is −22.6 (range −36.4 … −4.6) and its interval excludes zero in 3/20;
the learner seed alone moves the first-two gain 11.2–23.0 %. Split-averaged (21) and learner-bagged (5), the
inversion is −28.7 [−36.3, −7.7] (cluster) — but under the 18 h completeness rule two cities lose the background
rung and it becomes −25.0 [−36.2, +8.3]. Its fate under the full redesign is F.116.
**Retired:** "4.2× local advantage", "robust" for the inversion, "background is the largest single gain" (pooled).

## F.116 — 🔬 ladder v2: a deployable estimator, a discovery/confirmation split, and the deep-tropical inversion demoted to exploratory

**2026-09-25 → 27. EXPLORATORY (discovery panel).** User directive: *"if our methods and tests don't seem
robust or scientific enough, redesign and redo them."* Plan and full log:
`kandy_pm25/docs/redesign_ladder_v2_plan_2026-09-25.md`. Code frozen at commit `ba0da66` (per-file SHA-256
in `docs/ladder_v2_freeze_manifest.json`). Registration draft (NOT lodged, awaiting the user):
`docs/prereg_ladder_v2_confirmation_DRAFT_2026-09-26.md`.

### Why a redesign, not more fixes
After F.115 every result on the 47 cities was post hoc, and the estimate was one draw: one station split and
one learner seed each moved the headline (first-two gain 11–26 %), the shrinkage weight was chosen against the
scoring stations, static geography was averaged over sites a third of which were the scoring stations, and
there was no daily completeness rule.

### Ladder v2 (E1–E10)
Per-city effect = median over **21 station splits**; sensorless rung = median over **5 learner seeds**;
shrinkage weight **cross-fitted from the other cities**; static geography from **40 random points in the
GHSL urban centre** (GHS_SMOD_V2-0 class 30; 56 of 57 cities, one suburban fallback); station-day valid with
**≥ 18 h** (EPA 40 CFR 50 App. N), equal weight per station; **every city's drivers from one function** after
fixing its chunking; reconstruction and prospective arms reported separately; cluster bootstrap primary.
**Parity:** at v1 settings v2 reproduces the stored v1 ladder to 1e-9 (47 cities, all rungs).

### Two defects found while building it
- **`pull_city` never requested the head or tail of any window** (its quarterly chunks began at the first
  quarter start after the window opened). Every discovery city lost those days silently; the earlier stated
  cause ("ERA5 not yet published") was wrong for most of them. Fixed; all cities re-pulled; the frame gains
  **1,575 city-days (+5 %)**.
- The discovery CNEMC drivers came from a different pull than every other city's (r 0.96–0.998 with it);
  now one function for all.
- Monitor sites are ~**50 % denser** in population and buildings than the urban centre they sit in, and their
  near-point road features do not rank cities the way random points do (ρ ≈ 0): site-based geography
  describes the monitored neighbourhoods, not the city.

### Discovery results (MAIAC, reconstruction, median [two-level cluster 95 %])
| effect | v2 |
|---|---|
| first two stations | **+21.8 % [10.5, 52.9]** |
| stations 3–6 | **+0.54 [0.21, 0.80]** |
| same-network background | **+34.4 % [15.4, 62.2]** |
| background − first two (pooled, paired) | +4.8 [−23.6, +52.1] |
| latitude slope of that difference (joint with reference fraction) | +1.09 /° [−0.69, +3.35] |
| deep tropics, background − first two | **−27.4 [−47.8, +11.8]** (n 12) |
Prospective arm: first two +12.5 %, background +38.4 %, deep tropics −4.1 [−56.1, +1.3]. GHAP: first two
+15.1, background +38.9, pooled difference +13.9 [−3.7, +55.7], deep tropics +2.2.

### Verdicts
- **Robust across every variant tried:** the first stations help; stations 3–6 add less than a point; a
  same-network background helps.
- **Not robust:** any pooled ordering of background vs first stations; any latitude moderation; the size of
  the first-station gain (22–41 % across learners, 11–26 % across seeds and splits).
- **The deep-tropical inversion (F.92/F.96/F.97c) is DEMOTED to exploratory.** Local stations lead in direction
  under every variant, but under v2 the interval crosses zero, the completeness rule removes two cities' outer
  rings, and the sign reverses prospectively. **It cannot be confirmed with public data**: the fresh pool holds
  4 tropical cities.
- The Kandy recommendation "local stations first, 4.2×" is withdrawn; CEA local stations and an NBRO background
  are complementary, not ranked.

### Confirmation (designed, not run)
76 fresh cities in 30 countries (cap 4 per country, user decision 2026-09-26), selected from metadata only;
63/76 reference-dominated, 4 tropical. Endpoints H1 (first stations > 0), H2 (stations 3–6 inside ±1, bound
fixed before the final discovery run), H3 (background > 0), H4 (ordering, two-sided), M1 (latitude slope > 0,
declared underpowered). The scorer refuses to touch confirmation PM2.5 until the registration is lodged.

### F.116 addendum (2026-09-27) — order and station count on v2; H5 registered
`ladder_v2_secondary.py`, parity with the production v2 ladder exact on 949 city-splits (an assert in
the script caught two implementation differences before any number was used). **Order:** background
+34.4 [15.4, 62.2] after stations 3–6, +31.8 [13.4, 61.5] before; stations 3–6 +0.54 [0.21, 0.80] without
a background, +2.39 [1.49, 3.44] with; same endpoint. Order-robust. **Station count:** one station +14.5 %
[8.4, 51.8]; **a second adds +0.93 [0.37, 1.50] points paired** (v1: +0.09); 3–8 stations +1.2 to +1.4 over
one, then flat. **F.102's "saturation at ONE station" is revised**: v1's in-sample shrinkage could zero a
noisy extra station; with cross-fitted weights the second station is worth about a point. **Secondary
losses (v2):** background − first two is a tie on RMSE but +27.5 [2.7, 55.0] on the tail and +34.5
[11.0, 65.9] on exceedance (prospective +33.3 / +43.2); registered as confirmatory **H5** (user, 2026-09-27).

## F.117 — 🟢 ladder v2 CONFIRMED on 72 fresh cities: first stations help (less than discovery said), a same-network background helps more, latitude undetectable

> ⚠ **F.124 (2026-10-06):** H4/H5's ordering comes from rung construction (calibration-only first stations vs same-day background). Like for like, background − first two is −0.22 [−0.60, +0.04]; both ≈ +58 %.

**Registered:** OSF `ueyfr` (project `dm9zf`), 2026-09-28 04:24:22 UTC, before any OpenAQ PM2.5 of the
76 confirmation cities was downloaded (CNEMC on disk, disclosed). Frozen code `e6b744b`, 27 files
re-hashed identical before the single scoring run. Deviation E-1 (execution only: parallel ingest;
a restarted sequential ingest duplicated 5 cities with identical counts) logged before scoring.
Ingest audit: 0.00 % silent file loss in all 64 OpenAQ cities. 72 scored; 4 excluded by rule.

| id | confirmation (reconstruction, RMSE, cluster 95 %) | verdict |
|---|---|---|
| H1 first two | +8.53 [3.07, 25.12] | supported — **less than half discovery's +21.8** |
| H2 stations 3–6 | +0.22 [0.12, 0.50] | supported (inside ±1) |
| H3 background | +41.10 [26.77, 62.84] | supported |
| H4 background − first two | +24.58 [4.07, 47.80] | **ordering found: background > first two** (undetermined on discovery) |
| M1 \|lat\| slope | +0.53 [−1.79, +1.49] | not supported — undetectable, as stated in advance |
| H5 the same, exceedance | +59.33 [33.93, 67.73] | supported |

Prospective arm reproduces every verdict. Secondary: the first two stations add nothing detectable on high
days (tail −2.66 [−10.31, +3.74]) or for exceedances; the background dominates both. Exploratory, after
scoring: without CNEMC (one cluster, 12 cities) H4 is +11.46 [1.35, 33.33], so the ordering does not rest on
the Chinese network; CNEMC alone +63.9.

**Consequences.** (1) The "first two stations ≈ +22 %" headline is retired; quote **+8.5 % [3.1, 25.1]**.
(2) "No pooled ordering" (F.116) is superseded for this population: a same-network background outranks
the first two local stations on every loss. (3) Nothing is confirmed about latitude or the deep tropics;
the discovery inversion (−27.4, n 12) stays exploratory. (4) Scope: 50/72 temperate, 63/76 reference;
the background is a same-network series, which an independent network recovers only ~71 % of.
Record: `kandy_pm25/docs/confirmation_results_2026-09-28.md`.

### F.117 addendum (2026-09-28) — the GHAP "deflation" claim does not survive v2 pairing
EXPLORATORY. Paired within city on the discovery panel, v2 estimator, MAIAC − GHAP, two-level cluster
bootstrap (4,000 draws): first two stations **+2.28 [−0.59, +16.85]** (MAIAC higher in 65 % of 46 cities);
background **−1.52 [−3.84, −0.46]**; background − first two **−5.53 [−16.84, −1.45]** (27 % > 0, n 45).
**F.96's "a monitor-trained product deflates the rung above; GHAP understated a local station by about
half" is retired** as a paired result: the first-station difference crosses zero. What survives: a
monitor-trained covariate **tilts the ordering toward the background**. Paper 1 contribution 3 and §3.4.2
rewritten to match.

### F.117 addendum 2 (2026-09-28) — OSF registry verified; amendment 3 re-lodged; two dates corrected
All 13 registration ids resolve on OSF; none withdrawn. **Amendment 3 (D-8)**: the 2026-09-23 submission
never became a registration (draft left as draft; found 2026-09-28). Registered from the same project and
draft as **`4qs9c`** (2026-09-28 08:43:26 UTC, pending approval) with a dated §5 that discloses wave 1, the
void tabpfn-9.0.0 run and the 80-task cross-machine check, and corrects "reproducible on any machine" to
"deterministic within one environment". **Dates:** `6udm3` (embeddings, F.111) and `z89kt` (precipitation,
F.112) were registered **2026-09-07 23:04 / 23:39 UTC**, not 2026-09-09 as recorded from their filenames;
6udm3 precedes the first commit of `embedding_spatial_test.py` by ~8 minutes.

## F.118 — 🟢 the confirmed ladder survives a much richer sensorless baseline (OSF `b379r`)

Registered 2026-09-28 12:34 UTC before any rich-stream result; frozen `831df9a`; parity with `ueyfr`
2.8e-14; no city excluded. Adding CAMS NRT PM2.5, Copernicus terrain (ocean-masked), FIRMS fires, TROPOMI
NO2, IMERG precipitation and day of week (13 features) improves Bud0 by **+13.1 % [9.2, 16.2]** on the 72
confirmation cities. Under it: first two **+8.9 [3.6, 15.3]**, stations 3–6 **+0.24**, background
**+35.6**, background − first two **+21.7 [3.8, 40.7]**, exceedances **+45.4 [27.9, 58.3]**. 6 of 7
predictions as registered; **R3 refuted**: the first-station gain did not shrink (paired −0.7 [−7.1, +1.7]).
**Consequence:** the ladder's verdicts are not an artefact of a weak baseline; "the gains are inflated by an
under-informed Bud0" is answered for these streams. Record: `docs/rich_baseline_results_2026-09-28.md`.

## F.119 — 🔬 the spatial learning curve, scored: cities split, deep prior flat, siting irrelevant, reach ~1 km

> ⚠ **F.124 (2026-10-06):** X5 interval [0.00, 0.00] was a pooling bug (per-k values in F.124); "cities split" not supported (3/18 cross after Holm); detection limit 0.51 with the empirical SD.

OSF `rqn4y` + `26hp8` + `4whsc` + `4qs9c`; scored once 2026-09-28 after the preflight (E8/E9 CPU-only,
consolidated from 7 kernels, all finite). Primary frame 18 cities / 7 countries, detection limit 0.28.
**Held:** X2 (kriging/RK beats the free raster by k ≤ 35 in 11/18 cities), X3 (ridge LUR saturates at k = 3,
within δ of the raster), X4 (no curve beyond the within-cell ceiling), X5 (cLHS vs random: nothing
resolvable; the coded 0.00 is a tie artefact, station-using estimators within ±0.012), X7 (reach 1.0 km),
X9 (no deep estimator beats regression kriging by > δ; E10 +0.065 at most), X11 for E10. **Refuted:** X1
(IDW does not rise monotonically), X6 (per-day curves not below static for E3, E4, E9), X10 (TabPFN with
coordinates is worse than without at k = 12: −0.052 [−0.103, −0.018]). **Not testable:** X12 (E11 failed its
control). Cities split: 5 cross at 3 stations, 7 never cross. **No station count for a Kandy map follows**
(1 tropical city in the frame). Record `docs/spatial_curve_results_2026-09-28.md`.

## F.120 — 🟢 the confirmed verdicts do not depend on the learner; deep learning does not beat trees here

OSF `jea58`, scored once 2026-09-29; parity with `ueyfr` 2.8e-14. With the Bud0c learner replaced by
TabPFN 8.5.0 (L1), a 14-day GRU (L2) or HGB plus four ventilation-physics features (L3): **all 12 directional
verdicts held** (H1, H2, H3, H5 under each). Bud0 skill vs HGB: TabPFN **−11.1 % [−50.9, −1.1]** (worse), GRU
**+1.8 [−4.3, +8.9]**, physics **+2.0 [−0.3, +4.6]** (no detectable change). H4 ordering (background > first two)
holds under L2 (+25.7 [9.3, 49.3]) and L3 (+25.0 [3.1, 48.3]) but not under L1 (+8.3 [−5.4, +40.6]), where the
weaker baseline makes the first two stations worth +18.6 %. **Consequence:** the ordinary-day ordering depends
on the quality of the sensorless estimate; the exceedance ordering and every directional verdict do not.
Record `docs/learner_robustness_results_2026-09-29.md`.

## F.121 — 🔴 design audit: the station cap and the record window shaped two results (2026-10-04)

(A1) The OpenAQ ingest took at most **12 stations and the last 2 calendar years per city**. The cap binds in
45/63 confirmation and all discovery OpenAQ cities and leaves **1–2 stations for the background rung** that
carries H3/H4/H5. (A2) The spatial curve drew **one year per site**; 21/62 candidate clusters lost more than half
their sites at the window step (Bangkok 86 → 11; Colombia, Mexico, India, Vietnam, two Brazilian clusters lost
entirely or nearly), leaving one tropical city in the frame. **Registered results stand as registered;** both
were re-tested under new registrations with full networks and full records (test A, OSF `mhgna`, F.122; test B,
OSF `fu59b`, F.123). Smaller items B1–B5 (precipitation stream coverage, the Premasiri pixel test, BLH from four
hours, the D-2 table entry, a census row limit) are tracked as exploratory follow-ups.

## F.122 — 🟢 the confirmed ladder does not depend on the station cap (test A, 2026-10-05)

OSF `mhgna`, scored once 2026-10-05; parity gate 72/72 vs `ueyfr` (2.8e-14) before lodging. Every OpenAQ city
re-entered with up to 40 locations over its full driver window (median 17 used per confirmation city, cap 12);
75 confirmation cities scored (72 under the cap), 72 with a background rung (68). **All registered verdicts
hold:** N1 first two +7.68 [3.24, 19.95]; N2 stations 3–6 +0.46 [0.26, 0.73]; N3 background +46.02 [34.26,
63.16]; N4 background − first two **+32.01 [11.59, 50.45]**, ordering found; N5 exceedance +63.38 [33.54,
71.83]. N6 (paired change vs `ueyfr`): H3 +0.54 and H5 −0.22 include 0; **H4 +2.39 [0.57, 8.91] excludes 0**,
but against the old cap re-applied to the same records it includes 0 (+3.18 [−0.40, +9.54]). The re-applied
cap reproduces `ueyfr` closely, not exactly: 1,313 in-window hourly rows of archive back-fill in 7 cities refit
the pooled sensorless rung. **Consequence:** the background verdicts were not an artefact of a one- or
two-station background; the background's advantage is, if anything, larger with full networks. Record
`docs/full_network_ladder_results_2026-10-05.md`.

## F.123 — 🔬 the spatial curve on full records: tropical cities qualify and look like temperate ones (test B, 2026-10-05)

> ⚠ **F.124 (2026-10-06):** 3/23 cities cross after Holm, not 15/23; tropical − other −0.22 [−0.45, +0.02]; detection limit 0.35; GHAP benchmark ≈ built-up raster.

OSF `fu59b`, scored once 2026-10-05 (E0–E7; deep arms not re-run). **F1:** with each site's full record the frame
grows to **23 primary cities** (960 sites, 9 countries; registered 18 / 745 / 7), including the first deep-tropical
city (Bangkok, 65 sites); band arm 8 (6). **F2:** X1–X7 repeat the registered verdicts **except X4**, now refuted:
in London and Bangkok the within-cell ceiling is negative (−0.28, −0.57) because sites sharing a 1 km cell
disagree, while estimators still recover the city-scale ranking. X2 holds at 15/23 cities crossing the raster
(8 at three stations; 8 never); reach 1.0 km; cLHS ≈ random. S-1: X2 not held (48 %). **F3 (exploratory):**
8 tropical cities, detection limit 0.28: none above the temperate envelope; three partly or wholly below; station
estimators beat the raster at k = 3 in all 7 scorable. **Consequence:** the earlier "no station count for Kandy
follows" softens to "a handful of reference stations is the right order of magnitude, tropical cities included";
no specific number. Deviation B-1 (E7 per frame). Record `docs/spatial_curve_full_record_results_2026-10-05.md`.

### F.119 addendum (2026-10-05) — pre-scoring record of the registered curve, absorbed from CLAUDE.md
Frame D3: 18 primary cities, 745 sites, 7 countries; S-1 frozen beside it. **D-6:** road covariates from 37 Geofabrik
extracts (9.05 GB, MD5-verified, minimum-size cover by polygon containment) instead of live Overpass; cross-check on the two
cities Overpass had finished: Spearman 1.000, zero difference. **D-7:** the leakage self-test, not the guard, was wrong
(compared each instrument over its own days, skipped QC; 23 of 47 merged pairs are replaced instruments): corrected PASS 0.080
(0.699 without twin). **E10 (ConvGNP)** passed its positive control on all three seeds (0.610 / 0.599 / 0.604 vs oracle 0.635);
**E11 (TNP-D)** failed (−0.027 / −0.104 / −0.006), checked for a code defect first; its real-data results are not interpreted.
**D-8:** E8/E9 scored on CPU only (GPU autocast matched CPU in 8/48 re-scores, median |Δρ| 0.073). Synthetic positive control
PASS (E3 0.540 vs oracle 0.554 at k = 35).

### F.123 addendum (2026-10-05) — X-T terrain moderator, exploratory, both frames
`spatial_curve_moderators.py` (4 terrain descriptors × 4 curve outcomes, two-level bootstrap, permutation p): **0 of 16
intervals exclude zero** in the registered frame (18 cities; min p 0.088, site range vs E3 advantage at k = 12, ρ −0.44) and
**0 of 16** on full records (23 cities; min p 0.111, slope vs E3 skill at k = 12, ρ +0.38). Undetectable at ρ ≈ 0.5;
terrain partly aliased with network (3 of 4 enclosed cities Korean). Outputs `spatial_curve{,_full}/analysis/moderators_terrain.csv`.

## F.124 — 🔴 external review: the ladder's ordering is a property of HOW stations are used; spatial-curve and partition claims narrowed (2026-10-06)

An adversarial code review written as an outside referee would, with every finding answered by computation. Plan and full
log: `docs/review_remediation_plan_2026-10-06.md`. **Registered results stand as registered; what changes is what they
mean.** Everything below is post-hoc and EXPLORATORY (a fresh registered Test C was declined: no fresh dense pool).

**(1) The rungs were not compared like for like (R1–R4).** In `ladder_v2.rungs` the first two / six stations only fit an
intercept and slope to Bud0 — their reading never enters that day's prediction — while the background rung uses its
stations' SAME-DAY reading, and from more stations. `scripts/ladder_v2_review.py` puts every stream on equal terms (each
regressed with Bud0 against stations 3–6, same-day, cross-fitted shrinkage; parity with ueyfr 2.8e-14). Union, n = 100:
first two same-day **+58.8 % [44.9, 69.0]**, registered background +57.7, a background from two stations +57.2, the mean of
two other stations +59.0; **background − first two −0.22 [−0.60, +0.04]** (exceedance −0.11 [−2.49, 0.00]); confirmation
cities alone −0.15 [−0.82, +0.23]; prospective (every stream keeps reporting) +0.03 [−0.40, +1.00]. Same cities,
registered construction: +13.7 / +40.8 / +22.6. ⇒ **H4/H5's ordering is produced by use, not by information. Two
same-day stations of any kind cut daily error by ~58 %; used as a calibration only, ~9–14 %.** **Full networks (L2, 111 union cities, outer set ~10 stations):** two outer stations match the first two
(P10 −0.84 [−1.43, −0.29]; mean +0.07 [−0.38, +0.22]); the all-outer background leads by **+2.48 [1.14, 3.72]**
(exceedance +3.74 [1.42, 6.95]; prospective +2.37 [0.89, 4.11]) against +27.9 under the registered construction on
the same cities: a small COUNT effect, no KIND effect, ~90 % of the ordering is use. **Leave-one-NETWORK-out Bud0 (L3):** registered gains grow slightly (confirmation
first two **+13.3 %** vs 8.5, background +42.5 vs 41.1, H4 +25.9 vs 24.6) — leave-one-city-out flattered Bud0
modestly; like for like unchanged (−0.21 [−0.55, +0.13]). **Station-count curve read on the day** (`ladder_v2_review_k.py`, 86
cities, full networks): k = 1/2/3/5/8 → **+42.1 [31.8, 54.9] / +53.3 / +55.8 / +58.4 / +60.9 %**; second station +4.48
[2.51, 5.91]; as recalibration ~11 % flat for every k. F.116's "saturation after one or two stations" is a property of the
recalibration. **Data-QA sensitivity (2026-10-07):** CNEMC timestamps were China Standard Time stored as UTC and ~35 % of CNEMC rows
duplicated; corrected (`--clean`): first two same-day +58.9 [47.7, 68.2], background − first two −0.14 [−0.70, +0.21];
CNEMC level 70.8 % vs other networks 52.4 % — the pooled ~58 % mixes the two; report by network. H2 (+0.2) is close to
guaranteed by construction (two stations already fix a two-parameter map). Quote H1–H5 as "as constructed"; never
"a background is worth more than local stations".

**(2) Spatial learning curve (F.119/F.123).** (a) **Bug S1:** the X5 summary pooled cLHS − random over every estimator,
including E0/E1, which do not depend on the sites chosen, so 42–44 % of differences are exactly 0 and the interval was
[0.00, 0.00]. Per estimator and k (kriging): registered k=3 +0.013 [−0.062, +0.061], full k=3 0.000 [−0.049, +0.046],
k=5 −0.024 [−0.042, +0.024]. X5's substance survives (two-sided, every k). (b) **"Cities split" is not supported:** a
Fisher-z random-effects analysis finds no significant between-city heterogeneity on full records (Q p 0.06–0.26,
I² 0.23–0.42); only 2/23 cities are individually distinguishable; with a Holm correction **3/23** (full) and 3/18
(registered) cities cross the raster, not 15/23 and 11/18. (c) Tropical − other, kriging − raster, k=3: **−0.22
[−0.45, +0.02]** (full) — "inside the temperate envelope" becomes "no difference resolved; the point estimate favours the
raster in the tropics". (d) The registered detection limits assumed SD 0.20; the empirical SD is 0.31/0.37, giving
**0.35** (full) / **0.51** (registered), not 0.24/0.28. (e) **Satellite benchmark** (GHAP annual 1 km at 1,506 sites):
rank skill +0.125 vs built-up +0.097; GHAP − raster +0.018 [−0.143, +0.170]; kriging k=3/5/8 − GHAP +0.012/+0.002/−0.017.
Neither free products nor 3–8 stations rank neighbourhoods usefully (ρ ≈ 0.1–0.15). (f) "Reach ~1 km" is the first
distance bin's resolution.

**(3) The local fraction (F.43).** f ≈ 1 − mean(daily min T)/mean(T) wherever the cap binds (49–75 % of hours), so it is
a bound set by T's amplitude, not identified by data. The production cap uses UTC days (05:30 local). Across day
boundary (UTC/local) and statistic (min, 2nd-lowest, 3-h running min, P10): **f 0.433–0.492** (production 0.483;
reproduced exactly). Quote "about 0.45–0.5, a bound under the coherence cap", never "fixed by physics".

**(4) Humidity (K1).** The FECT label uses Barkjohn with RH fixed at 80 %. With hourly ERA5 RH (07 89 %, 14 69 %, 19 87 %,
02 94 %) the normalised diurnal peak/trough falls **1.82 → 1.62** (~11 % less swing); the sensor-level f proxy is
unchanged (0.547 → 0.545). A full kappa-Köhler correction inverts the cycle (over-correction). The diurnal shape the
model is sharpened to cannot be fixed without co-location against a reference (CEA).

**(5) Off-the-shelf baseline at Kandy (K9).** NBRO Kandy obs 19.6/22.7 (2021/22); GHAP at that pixel 17.6/18.8 (−10/−17 %);
model 19.7/22.1. The chain beats GHAP at the one reference-like record (one site, instrument undocumented).

**(6) Health burden (K7).** GEMM (ages 25+, age-specific) was applied to the all-age crude rate over the whole domain;
correction needs GBD age-specific baselines (author download). Burden stays an illustrative appendix.

Scripts: `ladder_v2_review.py`, `spatial_curve_x5_erratum.py`, `spatial_curve_reanalysis.py`,
`spatial_curve_satellite_benchmark.py`, `kandy_f_sensitivity.py`, `kandy_rh_sensitivity.py`. Claims `v2.*` in
`build_claims.py` (`registered_v2`).

## F.125 — 🔬 the deployed Kandy temporal anchor placed on the ladder: strong where its sensors observed, no gain where they did not (2026-10-10)

EXPLORATORY; spec committed before scoring (`docs/kandy_model_rung_spec_2026-10-10.md`, a45cf0c); results
`docs/kandy_model_rung_results_2026-10-10.md`; claims `v2.km.*`. The field's city mean is T(t) exactly, so the anchor was
scored on the ladder's daily city-mean target (104 cities, 21 splits, cluster bootstrap over 49 networks), with the
anchor chain of `src/transfer_validation/t_anchor.py` at daily resolution (GEOS-CF prior + ERA5 daily met; per-year
van Donkelaar re-anchor) and the first two pool stations as its anchor pair. **Reconstruction:** gain vs Bud0
**+32.7 % [25.9, 41.9]**, +17.0 points over the same two stations used as calibration [6.7, 21.4], −22.2 points short
of reading them on the day [12.1, 32.6]; r 0.86. **Prospective:** +4.8 [−2.8, 25.8], −6.4 vs calibration [−12.7, +3.0],
r 0.67. Chain without stations: r 0.65 (> Bud0 0.58) but RMSE −51 % (overstated amplitude). Level +8 % / +18 % above the
withheld mean (same sign as W11). Nominal-90 interval covers 0.70 / 0.80. **Quote:** "where its anchor stations observed
the period, the deployed chain cuts daily error by about a third against a generic sensorless estimate; where they did
not, by no resolvable amount." Never quote the reconstruction gain as skill on unobserved days.

## F.126 — 🔬 second external review answered by computation: humidity scenario and the dispersion benchmark (2026-10-10)

EXPLORATORY. **(a) Humidity scenario** (`scripts/kandy_rh_scenario.py`; production scenario parity 0.0 for T and B): the
hourly-RH Barkjohn label carried through T(t) by the ratio of the labels' hour/month climatologies, annual mean
restored, B rebuilt by the production code. Robust: level (identical), f **0.483 → 0.488**, daily r with sensors 0.857 →
0.855, timing of peaks and trough. Not robust: peak/trough **1.93 → 1.68**, night/midday **1.16 → 0.95** (night falls
BELOW midday — gotcha #54's "night above midday" is calibration-dependent), seasonal swing 3.43 → 3.96; cov90 0.764 → 0.721.
Learner not retrained (stated). **(b) Dispersion on identical sites** (`scripts/r2b_dispersion_benchmark.py`, extends
registered R2; parity with R2 0.0): median ρ raw emission surface **0.371**, dispersed (delivered) **0.274**, ESA WorldCover
built-up within 1 km **0.393**; dispersion beats raw in 3/10, built-up beats dispersed in 6/10; P90/P10 contrast observed
1.27 vs raw 3.98 vs dispersed 5.77. ⇒ the dispersion step is a declared choice, not a validated improvement. Thesis A:
§3.2.5, §3.3.4, Table T4_ledger, T3_validation_summary, TA_ladder_status; claims `rh2.*`, `r2b.*`.

**F.126 addendum — third review round (2026-10-10).** (i) **Attributable burden WITHDRAWN** from thesis A (user decision):
the method is given in Appendix I without a number, because GEMM needs age-specific (25+) GBD mortality not yet obtained,
the level is unresolved, and the old interval (field bounds through the central function) omitted response-function,
baseline, weighting and level uncertainty. Never quote 431 / 300 / 237–632. (ii) **Kandy representativeness factor 16.9 is
NOT a lower bound**: censoring shrinks the spread but different-day PM10 sampling widens it; net direction unknown. Panel
factor 2.61 uses long-term station means (not time-aligned). (iii) Humidity scenarios are alternatives, neither validated;
they do not bound the true cycle. Metric renamed "morning peak / midday". (iv) December 2022 episode = "model-inferred
regional episode" (uniformity is a property of the uniform background, not independent evidence of origin).

**F.126 correction (2026-10-11).** In R2 and the r2b benchmark the "raw emission surface" S is **VIIRS night-time
lights** (`calibrate_terrain_solver.load_city`), not the Kandy road-traffic surface; the comparison tests the dispersion
step, not Kandy's source surface. Thesis §3.3.4 corrected (it had said "road-traffic").

## F.127 — 🟢 clean-environment rerun by the author; fourth review answered (2026-10-11)

Fresh clones of the public repo + a fresh venv from `requirements-lock.txt` (THESIS_REPRODUCTION.md table). (1) The lock as
published at r3 was **not installable** (aiobotocore/s3fs pinned against botocore 1.43.5; unused, removed); two metadata
CSVs the tests read were untracked (added); ladder-parity test now skips with a reason without the frame. Result **115 passed,
1 skipped**; GitHub Actions workflow added. (2) `build_claims.py --check` in the clean clone against the stored artefacts:
**1,875/1,875 claims exact**. (3) Dispersion benchmark from raw (4 valley cities: CNEMC archive → station means; GEE SRTM +
VIIRS grids; 6 older cities from stored processed inputs): **0.0 difference** on every per-city value and median. NOT an
independent reproduction. Thesis wording (fourth review): the local fraction is not comparable with the source-
apportionment quarter (no "refutes", no "local action worth more"); C.2 = inter-monitor dispersion diagnostic.

## F.128 — 🟢 new Kandy evidence without new data; dispersion removed from the delivered field (2026-10-11)

EXPLORATORY. (1) **NBRO Kandy daily PM2.5 2021–22 recovered by digitising Nirmani et al. 2025 Fig. 3**
(`scripts/digitize_nirmani_kandy.py`; 258/320 days; digitised annual means +4.0 / −2.0 % vs published). Against the
delivered field at the station cell (`scripts/kandy_nbro_daily_check.py`, 578 days): daily r 0.39; sensors-reporting days
0.60, other days 0.33; calendar-month climatology r 0.77; 2021 monthly r 0.88, **2022 monthly r 0.12** (economic-crisis
months too high, Sep–Dec 2022 island-wide high missed); within-month daily r 0.28. (2) **Leave-one-sensor-out**
(`scripts/kandy_loso_test.py`; 35 shared days only): held-out daily r 0.52 / 0.62 vs prior alone 0.31 / 0.38; diurnal r
0.71 / 0.77. (3) **Level range** (`scripts/kandy_level_range.py`): satellite-level bias across 25 tropical ladder cities
median +8.5 %, IQR −4.8…+26.3 % ⇒ Kandy basin mean 13.5–22.1 (IQR), 12.4–25.7 (p10–p90), ≥2.7× WHO. (4) **Dispersion
removed** (`build_additive_field_v2.PATTERN="undispersed"`): Kandy now ships S_emit×M, the construction the ten-city
scorecard actually scored (xichang_prod `Psm`). G1 Δ 0.000; T-lock worst 0.004. Consequences: NBRO pixel lift 15.6→6.3 %,
NBRO annual diff +0.7/−2.6 → **−7.4/−12.1 %** (records now BRACKET the field); exposure uplift 9→6 %; contrasts ~1.08.
Old dispersed v2/v3 backed up in `decomp/backup_dispersed_2026-10-11/`. Webapp and release repo NOT yet rebuilt. (5) No
fresh dense tropical low-cost network exists (OpenAQ census: all four ≥12-sensor tropical cells already in panels;
Sensor.Community ~50 tropical sensors) — the registered tropical like-for-like test is not feasible on public data.
(6) The NBRO Kandy unit reports CO2 and PM1 (live feed): likely a multi-sensor, not reference, instrument.

## F.129 — 🟢 mean conservation restored; the drift traced to its real cause (2026-10-11)

Fifth external review asked that the conservation explanation be reconciled with the code. The delivered field sat
**0.39–0.56 % above T(t)** for two reasons. (a) `build_decomp_map`: S×M had hourly mean 1 + κ·w·cov(S, c) because the
level surface and the confinement index covary on the valley floor (≈0.01 %, minor). (b) **Dominant:**
`build_overlay_predictions` normalised the dispersion factor A to unit mean on its own, not against the core-high field
it multiplies, so the 4factor field's hourly mean exceeded T; `build_additive_field_v2` then took its anchor from that
field's hourly mean. Verified: per-hour excess vs within-hour CV of A, r 0.98. Fixes: `unit_mean_pattern()` renormalises
S×M per hour; A is rescaled against the field it multiplies; v2 reads T05/T50/T95 **directly** from `T_kandy_hourly`.
`scripts/tests/test_conservation.py` (synthetic + data-backed, annual |Δ| < 1e-4) passes; `gauge.drift_*` now 0.0 %.
Field regenerated 2019–2023; all downstream diagnostics re-run.

## F.130 — 🔴 the CEA Kandy regulatory station: day-to-day supported, level ~24 % HIGH, nights too high (2026-10-11)

EXPLORATORY, post hoc. The CEA AirShare platform (`aq.cea.lk`) serves the Kandy AAQMS (locationId 4, equipment 1;
7.2906 N, 80.6337 E, city centre) through the unauthenticated endpoint its own charts use
(`scripts/pull_cea_kandy_aqms.py`; month window → daily, day window → hourly). 2019–2023: 858 PM2.5 days, 21,525 hours;
station dark 2021-07 → 2022-10. **Hourly stamps are UTC, not local** (ozone peaks at stamps 04–08; +05:30 puts its 3-h
maximum at 12 LT) — gotcha #106. `scripts/kandy_cea_reference_check.py`, delivered field at the station cell:
- **Daily:** r **0.60** (benchmark: station's own monthly climatology 0.37); within-month anomaly r **0.72**; climatology
  r 0.66; monthly r 0.51; sensors-reporting days r 0.54, other days 0.61 (agreement does NOT depend on the anchor
  sensors). Much better day-to-day than NBRO (anomaly 0.28).
- **Level:** model **+24 %** (21.1 vs 17.0); by year +27 / +28 / +10 / −3 (66 high-season days) / +36 %. The dispersed
  field was +36 %, so removing dispersion moved the level the right way.
- **Diurnal (hourly):** timing matches (peaks 07 and 18 LT, midday dip); morning peak/midday station **1.87** vs delivered
  1.91 vs hourly-RH 1.67; **night/midday station 0.71** vs delivered 1.17 vs hourly-RH 0.96 — deep night is the daily
  MINIMUM at the reference. Shape r 0.73 delivered / 0.86 hourly-RH. **Gotcha #54's "night above midday" is refuted at
  the reference station**; the field's nights are too high, by more than either humidity correction explains.
- **Attanayake 2025 site recomputed** (`scripts/kandy_attanayake_pixel.py`, replaces the typed F.65 25.01): model 21.6
  over 2022-11-02 → 2023-12-31 vs published 19.49, **+11 %** (was +28 %).
**Standing picture replaced:** the records no longer "bracket" the field. Regulatory (+24 %) and calibrated LCS (+11 %)
say the model is high; only NBRO (−7/−12 %, undocumented, likely multi-sensor) says low. W11 resolves towards **level too
high at the city centre, size uncertain** (one station, method/siting undocumented). The field was NOT recalibrated to
CEA, so it stays a check. CEA conditions (cite; notify processing; send outputs) to be met via the R&D agreement; the
public values were used, gases and met not used.

## F.131 — 🟢 the level excess is located at the satellite re-anchoring; the sensor calibration is confirmed; 2024–26 checked (2026-10-11)

EXPLORATORY. (1) **Attribution** (`scripts/kandy_cea_attribution.py`): on 126 days with both CEA and FECT Akurana,
CEA 17.1 · corrected Akurana **16.2 (−5 %, daily r 0.89)** · basin T after per-year VanD re-anchoring **20.0 (+17 %)** ·
field at the station 20.8 (+22 %). VanD city pixel vs station annual mean: **+31 / +34 / +23 %** (2019/2020/2023). The
excess enters at the satellite level, not in the LCS calibration (W5 confirmed against a reference) and not in the
pattern. CEA/Hantana ratio 1.93 (n 207) before 2024, 2.04 (n 5) after: no sign the station record shifted.
(2) **Timestamps:** manual upload sets set1–4 are UTC, the live feed (2025-09 →) is LOCAL (CO phase r 0.97 at +6 h);
gotcha #106 corrected. (3) **2024–2026** (`kandy_cea_reference_check.py --extension`, extension tier `_v3_drv`, no
satellite level for those years): 203 matched days, mostly high season: bias **−17 %**, daily r 0.64 vs the station's own
climatology 0.63 (no skill beyond season), monthly r 0.87, within-month 0.40. Station hourly cycle unchanged (peak/midday
1.52, night/midday 0.74); the extension exaggerates the peak (2.90) and keeps nights high (1.29). The sign change of the
level bias between anchored and extension years shows neither level is fixed by Kandy data. **Obvious next step (not
taken): re-anchor the level to CEA/FECT instead of VanD — but then CEA stops being an independent check; a split
(re-anchor on 2019–2021, check on 2022–2026) would keep part of it.**

## F.132 — 🟢 split re-anchoring of the level to the CEA station: β = 0.80, held-out bias −1 % (2026-10-11)

User-directed. **β = 0.801 [0.702, 0.923]** (`scripts/kandy_cea_level_calibration.py`; ratio of means, CEA vs the β=1
field at the station cell, 608 days 2019-01 → 2021-06 = CEA upload set 1 only; 30-month block bootstrap).
`features/vandonkelaar.py` `LEVEL_ANCHOR = "cea_split"` → `L_corrected = β·VanD`; `bias_factor()` raises if the fit is
missing. `predict_T_anchor_v3` applies β **multiplicatively after** the additive shift to the satellite level: the
first attempt (additive to β·VanD) pushed up to 396 hours/yr (4.5 %, 2022) below zero; multiplicative keeps the
original negative counts (2/11/32/41/0). `build_additive_field_v2` B annual now reads `L_corrected` (was raw
`basin_mean`), so B and T move together and **f = 0.483 is unchanged**. Rerun is deterministic: stored vs rerun T
pre-anchor differ only by the sharpening factor (within-(hour,month) spread 4e-16). Chain: T → sharpen → decomp_map →
overlay → v2 (G1 0.000) → v3 (T-lock worst 0.003, PASS) → conservation tests 6/6 → extension (driver tier + fields +
v3_drv) → all diagnostics. Backups: `decomp/backup_satellite_level_2026-10-11/` (v3 field, T_anchor, level csv).
**Results** (`kandy_cea_reference_check.py`, `kandy_cea_level_calibration.py --score`):
- Basin annual means **13.6–16.8** (was 17.0–20.9). β-interval range 11.9–19.3, ≥ **2.4× WHO**.
- Calibration window bias 0.0 % (by construction), r 0.61.
- **Held-out 2022-10 → 2023 (250 days, 11 months): bias −1 % [−21, +20] vs satellite level +24 % [−2, +50]; RMSE
  −21 % [−34, +7].** By year −22 % (2022, 66 high-season days) / +9 % (2023). Direction right; 11 months cannot exclude
  the satellite level.
- **Extension 2024–26: −40 %** (was −17 %): the station reads much higher after 2023 (25.6 vs 17.0); the correction is
  NOT supported beyond 2023. Cause (real rise vs station change) unresolved; Hantana ratio steady on only 5 days.
- Side effects: NBRO annual now **−26 / −30 %** (model further below NBRO than GHAP is: the two Kandy records disagree
  with each other); Attanayake −11 %; interval coverage at FECT 72.5 → **77.3 %** (misses 18.0 below / 4.7 above);
  NBRO 2022 months: too high Jan–Mar only.
- Cost: CEA 2019 → mid-2021 is now an INPUT; only its later record is a check. The cross-city ladder rung (v2.km) is
  unaffected (it uses the satellite level in each city).

**F.132 addendum (2026-10-11): propagated.** Webapp re-exported (QA PASS, worst 0.0009 µg/m³), live-forecast GBMs
retrained on the re-anchored T(t) (2023 holdout RMSE 5.32), attributable deaths removed from the explorer. Release
repo ported; its `regenerate_all.py --from-anchor` reproduces the framework's delivered field exactly (max |Δ| 0.0).

## F.133 — 🟡 the local fraction reconciled: one estimand, recomputed 0.479 (2026-10-11)

Sixth external review found f quoted as 0.483 (headline) and 0.442/0.445 (humidity scenario table). Not two estimands:
every script uses f = 1 − mean(B)/mean(T) per year, averaged over 2019–2023. Two defects: (1) `kandy_rh_scenario.py`,
`kandy_f_sensitivity.py`, `kandy_fmin_sweep.py`, `f_diurnal_amplitude_sweep.py`, `w1_subdaily_origin_check.py` built B
from the raw `basin_mean` while T(t) was re-anchored (F.132) → B too high → f 0.442; (2) the headline
`kandy_partition_v2.json` dated 2026-08-13, predating the dispersion removal (F.128), the conservation fix (F.129) and the
re-anchoring. Both fixed and regenerated: **f = 0.479** (partition report = sweep baseline = humidity production, all
0.4793); cap specifications **0.428–0.489**; 48-h window 0.521; hourly-RH 0.486. Not exactly β-invariant because the
marine background floor is a fixed µg/m³ value. `scripts/tests/test_local_fraction_consistency.py` now fails if the three
disagree. Same review: abstract/conclusions report the 2022 (−22 %) and 2023 (+9 %) held-out biases beside the pooled
−1 %, the RMSE gain as not established, the CEA correction as provisional and conditional on the site-to-cell relation;
title → "evaluation under sparse local monitoring"; WHO multiple 2.7–3.4 (was "three or more"); tag `thesis-a-2026-10-11-r9`.

## F.134 — 🟡 the local fraction measured two ways: a bracket of ~0.36–0.53 at the city centre; model at the top (2026-10-11)

Spec committed before scoring (`docs/local_fraction_study_spec_2026-10-11.md`, `f6a8e3d`); results
`docs/local_fraction_study_results_2026-10-11.md`. New data: AirShare serves IQAir sensors at 11 sites (history from late
2024) and NBRO sensors at 26 (no history); Battaramulla IQAir vs reference AAQMS r 0.954 over 471 days. **E1** urban
increment (Kandy AAQMS − calibrated regional IQAir towns ≤150 km, 230 days): median 0.20 [0.05, 0.32], daily-min 0.36
[0.25, 0.46] — a lower bound (references are towns). **E2** CO-tracer intercept at Kandy 2019–2023: 0.53 [0.48, 0.59]
(0.47–0.53 across tracer/percentile). **E3** 2020 curfew, weather-adjusted 0.40 [0.29, 0.50] — context only. **E4** PMF
identified local primary ≈ 0.29. Model on matched data: station cell 0.49–0.52, basin 0.479–0.489. Pre-specified rule:
model classed **too high vs E1**; E2 agrees with the model. Statement: local share at the city-centre station ≈ 0.36–0.53
by measurement; the model sits at the upper end. Not identifiable exactly without a rural regional reference monitor.

**F.134 addendum (seventh review, 2026-10-11).** The two routes are not an identified interval: 0.36 is a lower-bound
estimate, 0.53 a separate estimate with two-sided biases. E2 shares the CEA PM2.5 record with the level calibration
(2019 → mid-2021); restricted to the held-out record (2022-10 on, 9 months, added after the spec) it gives
**0.505 [0.43, 0.58]** (CO) and 0.495 (NO2), model 0.51 on the same hours. Also found: Figure 3.1(c) drew the
partition file as it stood before F.133's regeneration (bars at the satellite level); every thesis figure was then
regenerated from its builder (8 changed, incl. F11 coverage 72.4 → 77.3 % and the contrast-window figure).

**F.133 addendum (eighth review, 2026-10-11).** 8.95 µg/m³ is the **2023** background (f_2023 = 0.467), not a
five-year mean: the anchored-year mean background is **7.96** (6.83 in 2021 → 8.95 in 2023) and 0.479 is the mean of
the annual fractions (0.465–0.499). Per-year claims `partition.{B,f,T}_{y}` and `partition.B_mean` now carry them.
The continuation design's 38 low-cost units = 12 design + 9 paired (3 triplets) + 5 vertical + 8 receptor + **4
drainage-test sites** outside the five strata; power assumptions (α 0.05, power 0.8, CV 0.35, r_pp 0.5–0.85,
Steiger 1980) are now claims and stated in §4.2.3.

**F.133 addendum (figure audit, 2026-10-11).** A traced rebuild of every thesis figure (`#writing/build/
figure_provenance.py`, report `FIGURE_PROVENANCE.md`) found Figure C.1 stale (its builder failed silently) and, by
static scan, `kandy_field_diagnostics.py` using the June v1 uncapped background. Fixed: uncapped background rebuilt with
the production builder (cap off, anchored level); calendar form now reproduces production (0.478 vs 0.479); claims
corrected — pre-cap excess **32.8 %** (26.7–40.1; midday 44.1 %), F_min sweep **0.472–0.498**, window forms
0.478 / 0.483 / **0.538**. Final audit: 33/33 embedded figures rebuilt, 0 changed, 0 orphans, 0 retired inputs.

## F.135 — 🟡 the ten-city seasonal correlation is inherited from the anchor stations (2026-10-11)

Ninth review asked for a null baseline. `scripts/scorecard_seasonal_baseline.py` scores, on the scorecard's own rows
(withheld stations, years with a delivered field, 12 calendar months), the prior alone (GEOS-CF `c_prior` at the
withheld stations) and the two anchor stations' own monthly climatology. Seasonal r, median over 10 cities: **model
0.984** (0.943–0.996), **prior 0.915** (0.308–0.970; model better in 9/10, median +0.07), **anchor climatology 0.986**
(0.943–0.998; model better in only 4/10, median −0.002). The construction preserves the anchors' seasonal cycle across
the city and improves on the free prior; it adds no seasonal skill beyond the anchors. Thesis reframed (abstract,
conclusion 3, ten-city section, summary, Tables 3.x/4.1). Same round: "+-11" table bug fixed; the three night/midday
values labelled by subset; 17 internal ledger tags removed; panel table (Table 2.2); why the defects were not rebuilt;
limits of self-registration.

**F.135 addendum (tenth review, 2026-10-11).** Diurnal arm added: diurnal r, median over 10 cities — model **0.899**
(−0.33…0.98), prior **0.160** (model better 8/10, median +0.56), two-anchor own cycle **0.901** (model better 6/10,
median +0.008). Both cycles are carried from the anchors; where the model fails (Yichang) the anchors' cycle fails too.
Same round: title "…constrained reconstruction of fine particulate matter…", abstract re-led with the solid results
(CEA day-to-day and timing, held-out level, station value; f demoted to a closing clause), Appendix H (changes during
writing) moved to `CHANGELOG_thesis.md`. Rebuild with hourly RH / local-day cap declined: neither fixes the nights.

## F.136 — 🔴 at the CEA station the hourly interval is TOO NARROW (two-sided), not off-centre; the background's daily signal is the prior's (2026-10-12)

Spec `docs/interval_background_checks_spec_2026-10-12.md`, committed before scoring (`1272bea`). Exploratory.

**Interval** (`scripts/kandy_cea_interval_check.py`): shipped `[q05, q95]` of `additive_v3` at the station cell, hourly,
field hours floored to the station's stamp. Held-out (2021-07 → 2023; 6,142 h): coverage **68.7 %**, below 13.6 / above
17.7 %, median offset **+0.77**, re-centred 69.6 %; half-widths need **×1.86** for 90 %. Calibration years 74.1 %; extension
2024–26 56.1 % (almost all misses above: the extension's level is ~40 % low). Misses follow the cycle: night below 19.9 %,
morning-peak above 32.2 %, midday above 29.0 %; JJA 46.7 %. 3-h means (post hoc) only 71.2 % → not instrument noise.
Daily means (averaged quantiles, optimistic) 84.8 %. **Reading (spec rule): too narrow.** This REVERSES the FECT-only
diagnosis "centring, not width" (F.25, gotcha #75): the one-sided miss belongs to the sensors. Part of the ×1.86 is the
point-vs-cell representativeness term the interval does not carry; not separable here.

**Background** (`scripts/background_regional_check.py`): regional IQAir towns (5 within 150 km outside Colombo,
calibrated at Battaramulla) report from 2024-06 only, so the CONSTRUCTION (class level × GEOS-CF daily modulation,
uncapped) was rebuilt for 2024–25 and scored, not the delivered series. Daily r **0.49 [0.31, 0.65]**, within-month anomaly
r **0.54 [0.39, 0.66]** (383 d), vs the Kandy CEA station's own anomaly r with the towns **0.79**. GEOS-CF alone scores
identically (0.54): the air-mass class adds nothing to the day-to-day sequence. Shipped extension B scores like the
extension T (built as a monthly multiple of T). Level ratio not read (towns are urban).

Thesis: §interval calibration rewritten (new paragraph), point-vs-area section, discussion, conclusion 3, summary,
Tables 3.x / 4.1 rows; new paragraph in §regional background. README interval paragraph corrected (the "standing
prediction ≈40 % high at any point" is refuted: held-out offset +0.8). Claims `ceaiv.*`, `bgr*.*`.

## F.137 — 🟢 daily cycle refitted to the CEA station and interval widened, both on 2019-01 → 2021-06, checked on later hours (2026-10-12)

Spec `docs/diurnal_and_interval_widening_spec_2026-10-12.md`, committed before scoring (`febb94d`). Exploratory.

**Daily cycle** (`kandy_diurnal_cea_scenario.py`): T′ = T × r(h), r fitted by a 3-step fixed point so the field at the
station cell reproduces the station's hour-of-day climatology on calibration hours; B rebuilt (cap); cell reassembled
with the recovered pattern (parity 4e-14). Held-out (6,142 h), FECT-shaped → CEA-shaped: climatology r 0.712 → 0.980,
night/midday 1.12 → 0.79 (station 0.78), morning/midday 1.53 → 1.59 (1.66), hourly r 0.505 → 0.562, RMSE 11.85 → 11.40,
daily r 0.535 → 0.532, unwidened coverage 68.7 → 71.5 %. Rule (a) RMSE lower, (b) night error halved, (c) daily r within
0.02: **all three pass → adopted.** Hour×season variant better hourly (RMSE 10.56) but named a sensitivity in advance:
not adopted. Implemented as `sharpen_T_diurnal.DIURNAL_TARGET = "cea_split"` (factors `decomp/diurnal_cea_r.json`;
refuses without them). Rebuilt delivered anchor, held-out station hours: night/midday **0.77** vs station 0.69 (was
1.17); 07/14 peak 1.80 vs 1.95 (was 1.90 — slightly shallower); shape r 0.98 (was 0.70). Daily skill unchanged (r 0.60,
within-month 0.73, held-out bias −1 %). **f 0.479 → 0.505** (0.490–0.525 by year; cap choices 0.447–0.518; 48-h
0.565): lower nights lower each day's minimum T and therefore the capped B. Model f at the station cell 0.53 = the CO
tracer estimate. ε0 3.068 (was 2.907).

**Interval** (`kandy_interval_widen_fit.py`): T05′ = T50 − k(T50 − T05), T95′ likewise, applied in
`build_additive_field_v2.assemble_v2` and `kandy_extension_fields.py` (refuse without `decomp/interval_widening.json`).
k = **1.55** (smallest with ≥ 90 % on calibration hours; refit after rebuild gives the same k). Held-out: **87.1 %**
(4.5 below / 8.4 above), daily 95.2 %; mean width 26.3 → 38.6 µg/m³. FECT sensors now 88.6 % (7.6 below / 3.8 above,
re-centred 92.5 %). Extension 66.8 % (misses above: level −40 %). Forecast tier keeps its own OOD ×1.35 (not stacked).

**Records kept reproducible:** pre-F.137 products in `decomp/backup_fect_diurnal_2026-10-12/`; `kandy_rh_scenario.py`
and the reference check's `before_f137`/`hourly_rh` arms read that backup; `kandy_cea_interval_check.py --pre-f137`
reproduces F.136 exactly (claims `ceaiv0.*`). Consistency test now: headline f = cap sweep; humidity scenario = backup
partition. Station now fits level, cycle shape and interval width on 2019 → mid-2021; only its later record checks them.
Webapp re-exported (QA 0.0010), forecast boosters retrained (pedigree/evidence restored; retired "f_local~0.25" text
removed at source), release ported (embedded constants, json overrides).

**F.137 addendum (same day): the first rebuild was not the documented chain.** The CEA hour factors were first applied
by re-running `sharpen_T_diurnal.py` on the stored (already sharpened) anchor. That step is not idempotent (per-year
ratios of the current climatology), so the anchor moved by up to 3 % beyond r(h); every gate passed, and the release's
`--from-anchor` rebuild exposed it (max diff 3.4 µg/m³). Fixed: the framework was rebuilt from `predict_T_anchor_v3`
(sharpen once); the delivered anchor now equals the pre-F.137 anchor × r(h) to 1e-15, i.e. exactly the scored scenario;
release parity 0.0 (after embedding r at full precision). Sharpen now marks its output and refuses a second run
(gotcha #109). The numbers above are from the final rebuild; the scenario script reads the backup and reproduces its
record exactly.

## F.138 — 🔬 Paper 1 toward confirmation: fresh-city census, why a same-day station helps, cost per point (2026-10-15, exploratory)

Plan `papers/paper1_information_budget/reports/Paper 1 path to A grade.md`; record `docs/paper1_a_grade_progress_2026-10-15.md`.

**Census (WP1, `paper1_wp1_ledger.py`).** 285 cities analysed, 176 retrieved-only (every CNEMC city: the census computed
its mean). Fresh = not analysed and > 50 km from every analysed city, eligibility by the curve estimator's own rule. Counting
REFERENCE monitors only (OpenAQ location counts are mostly low-cost sensors): **99 fresh cities can test k ≤ 2, 35 can test
k = 5, 7 reach k = 8; 5 are tropical.** Mexico City, Bogotá, Kaohsiung and Jakarta are already used. A powered fresh tropical
arm is not possible.

**Mechanism (WP8a, `paper1_wp8a_mechanism.py`, 86 curve cities).** Oracle prediction from residual coherence ρ₁ ranks the
first-station gain at Spearman **0.90 [0.84, 0.93]**; one station reaches 91 % of the city's common-signal ceiling (ρ 0.86 →
0.91 from k = 1 to 8), which is why returns diminish. Gain unrelated to input-station distance (**0.00 [−0.24, +0.22]**,
median 16 km): the effect is city-wide, not nearby-station leakage. Reference fraction: 0.25 [−0.04, +0.48], undetectable.

**Cost (WP5, `paper1_wp5_cost_per_gain.py`).** Paired marginal gains: +42.1 / +4.5 / +2.6 / +1.6 / +1.0 / +0.9 / +0.5 / +0.5.
Per point removed, station 2 costs 9× station 1, stations 3–8 33×; recalibration-only use 4.9× same-day use. Priced rows are
illustrative (secondary cost sources). Same-day vs recalibration, paired: day2 − cal2 **+20.5 [15.3, 37.5]** (not the 42 of a
difference of medians).

**Registration drafted** (`docs/prereg_station_count_curve_confirmation_DRAFT.md`, not lodged): reference grade, full
networks, H1–H4 with Holm, H3 at k = 5 with r = 0.5 (each of stations 3–5 ≥ 6× the first's cost per point), M1/M2.
Estimator `ladder_v2_curve_confirm.py` passes parity with `review_k_full_percity.csv` (max |diff| 7.1e-15).

**Power (WP2, `paper1_wp2_power.py`; reference grade, ~69 cities / 12 clusters at k ≤ 2, ~24 at k = 5).** H1, H2, H4 ≥ 0.99
in every scenario, incl. 50 % shrinkage and A1-only. H3 is the fragile test: r = 0.2/0.25/0.3 (15×/12×/10×) power 0.44/0.59/
0.63; k = 4, r = 0.3: 0.74; **k = 5, r = 0.5 (6×): 0.89 (s = 1), 0.83 (s = 0.75)** → registered margin, chosen as the
strongest cost claim with ≥ 80 % power, declared as such. Its noise comes from r × first-station gain, which varies 8–71 %
across cities. New-city range (86 cities): first same-day station p10/50/90 = 7.6/42.1/71.0 %.

**F.138 addendum (same day): decisions, panel frozen, dry-run.** Author delegated the design choices: prospective-time
arm included as a secondary (2026-11 → 2027-04, all fits frozen at lodging); reference-grade primary (H3 at 6×) plus a
registered mixed-grade secondary (H3 at 10×). Panel frozen from metadata (`paper1_curve_panel.py`, `panel_freeze.json`):
**93 reference-grade cities at k ≤ 2** (63 CNEMC, 30 OpenAQ, 12 clusters), 30 at k = 5, 3 tropical. Power on the frozen
panel: H1/H2/H4 1.00, **H3 0.86 / 0.76** (s = 1 / 0.75), stated, not re-tuned. Small-network dry-run
(`paper1_curve_dryrun_small.py`): thinned to 8 / 10 stations the estimator returns exactly k ≤ 3 / k ≤ 5 and tracks the
full networks (first station 45.0 / 43.7 vs 42.1; ranking ρ 0.85 / 0.88).

## F.139 — 🟡 on held-out days at the CEA station the field tracks daily PM2.5 about as well as scaled CAMS, and by squared error beats neither CAMS nor climatology (2026-10-20, exploratory)

**Spec committed before scoring** (`docs/spec_cea_baseline_tournament_2026-10-20.md`, `f12f018`); script
`scripts/kandy_cea_baseline_tournament.py` → `decomp/kandy_cea_baseline_tournament.json`. Every arm takes its level from
CEA 2019-01 → 2021-06 only (608 days); held out 2022-10-08 → 2023-08-03 (**250 days**).

| arm (held out) | r | within-month r | RMSE | bias | SD / obs SD |
|---|---|---|---|---|---|
| delivered field | 0.54 | **0.75** | 8.62 | −0.5 % | **1.01** |
| CEA calendar-month climatology | 0.11 | 0.00 | 9.98 | −14 % | 0.52 |
| GEOS-CF, OLS-scaled | 0.44 | 0.35 | 8.87 | −20 % | 0.42 |
| CAMS EAC4, ratio-scaled | **0.57** | 0.53 | **7.61** | −11 % | 0.64 |

Paired squared-error advantage of the field (7-day block bootstrap): vs climatology **+25.4 [−6.1, +73.6]**, vs GEOS-CF
+4.4 [−18.9, +35.9], vs CAMS **−16.3 [−34.4, +1.9]**. **Verdict under the pre-written rule: "no day-to-day skill beyond
season on held-out days"** (no interval excludes zero).

**Why the two readings differ.** The field keeps the station's full day-to-day amplitude (SD ratio 1.01, bias ≈ 0); the
baselines are damped (0.42–0.64). At similar r a damped series always wins on squared error (MSE ≈ 2σ²(1−r) for the field).
On correlation the field is far ahead of climatology (0.54 vs 0.11), level with CAMS on raw daily r (0.54 vs 0.57), and
ahead of every baseline within months (0.75 vs ≤ 0.53). Top-decile days carry 26 % of the field's squared error (mean miss
−9.8) and 38 % of CAMS's (−12.6).

**What may be said.** *"On 250 held-out days at the CEA station the field's daily agreement (r 0.54) is comparable to scaled
CAMS reanalysis (0.57) and better within months (0.75 vs 0.53); by squared error it beats neither CAMS nor a calendar-month
climatology, because it keeps the observed day-to-day amplitude while they are damped."* **Never** say the field "adds
day-to-day skill" over reanalysis at Kandy. Caveats: one station, one 10-month period after a 16-month gap; T(t)'s booster takes
`cams_pm25_raw` as a driver (not among its top eight by gain; GEOS-CF anomaly leads), so CAMS is not independent of the field.

## F.140 — 🟡 the held-out interval fails on episodes and in the south-west monsoon; the assumed spatial pattern adds nothing detectable at the station (2026-10-20, exploratory, post hoc)

**Coverage by pollution level** (`scripts/kandy_cea_interval_by_level.py` → `decomp/kandy_cea_interval_by_level.json`;
held-out CEA hours 2021-07 →, n 6,142, all 0.871). Quintiles of the observed value (edges 9 / 15 / 20 / 28.8 µg/m³):
0.85 / 0.92 / 0.90 / 0.89 / **0.80**; hours above 35 µg/m³ (n 628) **0.77, every miss above the interval**; clean hours miss
below (Q1: 14.6 % below). With the existing splits (`kandy_cea_interval_check.json`): **JJA 0.71** (26.7 % above), midday
0.79, evening 0.95, night 0.85; daily ≈ 0.95. Bins condition on the outcome: a diagnostic of where it fails, not a
coverage claim. **Say:** *the interval is close to nominal on ordinary hours and too narrow on episodes and in the south-west
monsoon, when the station reads above it.*

**Uniform field** (`scripts/kandy_cea_uniform_field.py` → `decomp/kandy_cea_uniform_field.json`). With P ≡ 1 the field is
T(t), the basin mean. The pattern lifts the station cell **3.8 %** above the basin mean. Daily at CEA, station cell vs
uniform: calibration window r 0.605 vs 0.609, held out **r 0.537 vs 0.540, RMSE 8.62 vs 8.48**; paired squared-error
advantage of the pattern **−2.3 [−6.4, +1.1]** held out, −1.7 [−3.5, +0.1] on the window. (β was fitted to the station
cell, so the uniform arm's −3/−4 % bias is not a like-for-like level comparison.) **Say:** *at the one reference station
the assumed spatial pattern changes the estimate by about 4 % and adds no detectable skill.* This is a one-site check of
the pattern's value, not a test of the pattern across the city.

## F.141 — 🟡 the level factor is a multi-year mean; single-year factors at CEA span 0.74–1.03 (2026-10-20, exploratory)

From `decomp/kandy_cea_reference_check.json` (satellite-level arm, per year): the factor that would match each year at
the station, obs/model, is 2019 **0.79** (248 d) · 2020 **0.78** (263) · 2021 **0.91** (97) · 2022 **1.03** (66) · 2023
**0.74** (184); SD 0.12. The fitted β = 0.80 [0.70, 0.92] reproduces the calibration years and the held-out mean (−1 %),
but the delivered field's per-year error at the station is +2 / +4 / −11 / **−22** / +9 %. **Say:** *the level correction
fixes the multi-year mean; any single year's level is uncertain by roughly ±15 % at the station* (one station; the 2021
and 2022 years are partial). Together with the extension tier's −40 % (F.132), this supports reporting 2019–2023 only and
quoting annual means with that range.

## F.142 — 🟡 controlled κ experiment: the station cannot see the confinement strength; the map's night contrast is set by it (2026-10-20, exploratory)

Spec committed before scoring (`docs/spec_controlled_rh_kappa_2026-10-20.md`, `246a89a`); `scripts/exp_kappa_controlled.py`
→ `experiments/rh_kappa_2026-10-20/kappa_results.json`. One factor varied, κ ∈ {0, 0.075, **0.15**, 0.30, 0.45}; every
arm built with the production pattern, v2 split, interval widening and `build_v3_from_v2` (ε0 3.065) in a sandbox.
**Parity:** κ = 0.15 reproduces delivered `additive_v3` q50 to ≤ 6.7e-6 µg/m³ in every year; basin mean 15.267 in every
arm (T-lock).

| κ | annual p90/p10 | night p90/p10 | dynamic exposure uplift | Attanayake vs 19.49 | CEA held-out r / RMSE | paired vs 0.15 |
|---|---|---|---|---|---|---|
| 0 | 1.059 | 1.046 | +5.2 % | −9.7 % | 0.538 / 8.67 | +0.91 [−0.24, +2.16] |
| 0.075 | 1.064 | 1.059 | +5.4 % | −10.2 % | 0.537 / 8.64 | +0.44 [−0.16, +1.08] |
| **0.15** | 1.074 | 1.094 | +5.7 % | −10.7 % | 0.537 / 8.62 | — |
| 0.30 | 1.109 | 1.168 | +6.1 % | −11.8 % | 0.536 / 8.57 | −0.76 [−2.02, +0.40] |
| 0.45 | 1.153 | 1.253 | +6.5 % | −12.8 % | 0.535 / 8.53 | −1.39 [−3.94, +1.02] |

**Reading (pre-written rule).** Every CEA metric is flat across κ and no paired interval excludes zero, so the one
reference station does not constrain κ (confirms the Lever-2 non-identifiability). The CEA cell's lift over the basin
mean *falls* with κ (4.9 → 1.7 %): the station is not in the most confined cells. **Prior-dependent:** the night
contrast (1.05–1.25) and annual contrast (1.06–1.15) — the shape of the map is set by the prior. **Insensitive within
its own size:** the exposure uplift (5.2–6.5 %) and the Attanayake difference (−10 to −13 %). **Say:** *the map's
contrast, especially at night, is a property of the assumed confinement strength, which no available record
constrains; the exposure uplift of about 5–7 % holds across the tested range.*

## F.143 — 🔴 controlled humidity-label experiment: the hourly-RH label makes the anchor WORSE at the CEA station; the production label stays (2026-10-20, exploratory)

Same spec; `scripts/exp_rh_label_controlled.py` → `experiments/rh_kappa_2026-10-20/rh_results.json`. One factor varied:
the Barkjohn humidity term of the FECT label, constant RH 80 % (control) vs hourly ERA5 RH, from the same raw signal
`cf1` (160 of 19,686 labelled hours lack meteorology and keep the constant-RH value in both arms; none is a training row).
Each arm rebuilt from the head of the T(t) chain: three lag-free LightGBM heads (production params, same features —
asserted equal to the stored booster's), satellite re-anchor × β, sharpening to the arm's own label climatologies plus
the fixed CEA hour factors, the coherence-capped background. **Parity: the control reproduces production T_q50 and B
exactly (max |Δ| 0.0, every year).** Scored as the basin anchor, level-matched to CEA on the calibration window by the
same rule for both arms. (A first run crashed because the new label columns were being picked up as features; the
feature list is now taken from the untouched dataset and asserted.)

| arm | f (mean of years) | CEA held-out daily r / within-month r / RMSE | month-climatology r (CEA) | held-out night/midday · 07/midday (station 0.72 · 1.95) |
|---|---|---|---|---|
| constant RH (production) | **0.505** | **0.540** / 0.752 / **8.58** | 0.664 | 0.78 · 1.80 |
| hourly RH | 0.540 | 0.507 / 0.740 / 9.19 | 0.678 | 0.65 · 1.58 |

Paired squared daily error, hourly RH − control, 250 held-out days: **+10.8 [+6.8, +15.1]** — the hourly-RH label is
significantly **worse**. Its label seasonal swing is larger (3.96× vs 3.43×) and its nights lower (0.95 vs 1.16 of
midday). **Decision under the pre-written rule: keep the production label.** The f and diurnal changes are a
sensitivity: f 0.505 → 0.540 (each year +0.03–0.04). Caveat fixed in the spec: the CEA hour factors were held at the
control's values, so the treatment's diurnal ratios are double-corrected and biased against it; the **daily** verdict
does not depend on hour factors. This supersedes the F.126 rescaling scenario (which did not retrain and reported daily
skill unchanged and f +0.007). **Say:** *rebuilt with an hourly humidity correction, the anchor tracks the regulatory
station less well (paired daily error worse, interval excluding zero), so the constant-humidity correction is kept;
the local fraction would rise to about 0.54.*

**F.98 addendum (2026-10-21).** The Fréchet bound on the locally emitted primary share was still computed from the
retired f = 0.4828 (`species_partition_summary.json`, 2026-09-05). Re-run against `partition.f` = 0.505: **11.3–50.5 %**
(was 9.1–48.3 %); the secondary share (0.392) is unchanged. Found by the thesis meaning audit (A2).

## F.144 — 🔴 the box model's ventilation fails at the CEA station: a calm, shallow ERA5 night should be the worst hour and is the cleanest; an inversion index does better (2026-10-22, exploratory)

Spec `f149ea3` (theory tests, ENS4222 enrichment) and `7db1999` (experiment S); `scripts/theory_tests_2026_10_22.py`,
`scripts/exp_physics_2026_10_22.py` → `decomp/theory_tests_2026_10_22.json`, `decomp/exp_physics_2026_10_22.json`.
The urban box (C_excess = Q/(u·H·W)) with ERA5 BLH (night median 147 m, midday 974 m) and 10 m wind (1.3 vs 2.2 m/s)
predicts a night/midday excess ratio of **15.5** at constant emission; the station's excess E = CEA − B shows **0.39**
(raw PM 0.73). Emission timing would have to put night emission at 0.025 of midday (shipped e(t): 0.21). Within the same
hour and month, the elasticity of E to 1/VI is **0.08 [0.03, 0.14]** (night 0.15 [0.08, 0.22], day ≈ 0) against a box
prediction of 1. Experiment S: the 925 hPa inversion index Δθ = t925 − t2m + 0.0098·260 m has a slope **0.126 [0.084,
0.162]** and within-group R² 0.019 vs 0.007 for ventilation — better, but both explain ~2 % of within-hour variance.
**Reading:** ERA5's mixing height is not the layer the valley-floor station sits in; the pattern matches nocturnal
downslope (cleansing) flows and morning fumigation documented in valleys (Panday & Prinn 2009; Banta et al. 1997), a
hypothesis, not tested here. **Say:** *at the regulatory station, nights are cleaner than midday although the
reanalysis mixing layer is seven times shallower; the excess barely responds to reanalysis ventilation, so the box
model's ventilation term does not describe the valley floor, and the night behaviour is consistent with drainage
flows.* Confinement change NOT made (the station cannot score the pattern, F.140/F.142); the inversion index is the
recommended stability measure for any future multi-site test.

## F.145 — 🟢 physical consistency checks of the background (2026-10-22, exploratory)

Same specs. (a) **Odd oxygen:** O3 minimum 06 LT, maximum 12 LT, Ox = O3 + NO2 varies less than O3 (CV 0.25 vs 0.31,
2019–21; titration signature absent in the noisy 2022–23 ozone). Daily r(Ox, B) **0.56** vs r(Ox, E) **0.37**,
difference **+0.19 [0.05, 0.34]**, 840 days: the regional oxidant follows the constructed background more than the
local excess. (b) **Time scales:** the excess decorrelates in 18 h, the background in 3 days; flushing time 15 km/u is
1.8 h by day and 3.2 h at night. (c) **Wet removal:** wet (IMERG ≥ 10 mm) minus dry, relative to the month: CEA
**−21 %** [−30, −11], field −11 % [−19, −5], background −23 % [−33, −17]; washout is carried by the background but not
by the local increment (dry-referenced gap −7 points [−12, −1]; the pre-written wet-only rule did not flag it,
[−7, +1]). Experiment W: an increment washout factor exp(−ΛR) fitted on 2019–mid-2021 gives Λ = 0.009 mm⁻¹ and
reproduces the wet–dry effect (−21 % vs obs −19 %) but its held-out paired squared-error advantage is **+0.58 [−1.63,
+2.95]** → **not adopted.** **Say:** *three physical checks are consistent with the background construction — it
follows the regional oxidant, it varies on the multi-day time scale of particle lifetimes, and it carries the rain
washout; a washout term on the local increment reproduces the station's wet-day drop but does not improve held-out
error.* (Ox is a qualitative check only; it carries no PM mass and gives no estimate of f.)

## F.146 — 🟡 satellite and emission closure: humidity growth visible, no mixing-height signal, local excess ~7× EDGAR primary (2026-10-22, exploratory)

Same spec. (a) **AOD → PM:** on 199 MAIAC days, log(PM/AOD) on log BLH: **−0.12 [−0.77, +0.54]** (theory −1); on
log(1/(1−RH)): **−0.65 [−1.20, −0.14]**, inside the urban lidar range γ ≈ 0.5–0.7 (Granados-Muñoz et al. 2015);
median PM/AOD 61 µg m⁻³. Context for β = 0.80, not an explanation of it. (b) **Box closure:** daytime (10–16 LT)
basin excess × ERA5 VI × 15 km implies **200 g/s (2019), 213 g/s (2022)**; EDGAR v8.1 PM2.5 TOTALS over the domain
**28.7 / 28.5 g/s** (907 / 900 t/yr; residential 57 %, road transport <2 %) → ratio **7.0 / 7.5**, pre-written reading
"excess exceeds primary emissions". Not separable: ERA5 VI overstating a sheltered basin's ventilation (F.144),
secondary mass, inventory gaps. f is neither confirmed nor refuted. (c) **Standards:** annual CEA 16.5 / 15.1 µg/m³
(2019 / 2020, the only gazette-complete years; field 17.0 / 15.9): below the Sri Lankan annual 25, about 3× WHO 5;
days above the SL 24-h 50: 2 per period; days above WHO 15: 40 % (2019–21), 63 % (2022–23). (d) **Gazette rule**
(≥ 18 h per day) vs the CEA-served daily file: held-out r 0.539 vs 0.537, bias +0.1 vs −0.5 % → immaterial. (e) The
CO-tracer f (0.531) is invariant to rescaling CO, so the unknown gas units cannot bias F.134. QA notes: O3 at 04 LT
anomalous in set1 (likely a daily calibration cycle); live-feed PM10 constant 985 (fault).

## F.147 — 🟡 the Barkjohn coefficients in `calibrate_fect.py` differ slightly from the paper; no effect on the delivered field (2026-10-22, found by the study-guide source check)

`src/stage1_satml/data/calibrate_fect.py:107` computes `0.524·cf_1 − 0.0852·RH + 5.72`; Barkjohn et al. (2021, AMT 14,
4617, eq. for the US-wide correction; PDF in `references/library/Barkjohn2021.pdf`) gives **0.524·PA_cf1 − 0.0862·RH +
5.75**. With the production constant RH = 80 % the difference is a uniform **+0.05 µg/m³** on every label hour (+0.08 from
the RH term, −0.03 from the intercept). A constant label offset is absorbed exactly by the per-sensor offset b_FECT and by
the per-year satellite re-anchoring × β, so the delivered field is unaffected; the hourly-RH experiment (F.143) used the
same code, so its comparison is like-for-like. Not changed in production (a code edit would require a rebuild from the
chain head, gotcha #109); fix together with the next scheduled rebuild. **Say:** nothing in results; cite the paper's
coefficients when describing the method.

## F.148 — 🔴 most of the exposure uplift comes from the assumed in-vehicle factor, whose citation reports the opposite direction (2026-10-22, found by the study-guide source check)

`src/stage1_satml/decomp/exposure_weighting.py:18,46` multiplies the commuting term by `K_INVEHICLE = 1.5`, citing Hudda &
Fruin (2013, ES&T 47, 11048, doi 10.1021/es401500c). That paper measures the **in-vehicle / roadway** ratio and finds it
**between ~0 and 1** with windows closed (cabins cleaner than the road), so it cannot support an enhancement of 1.5 over
ambient. Recomputed on the 2019–2023 mean delivered field (`additive_v3`), the dynamic population-weighted uplift is
**5.7 %** with the factor and **1.6 %** with it set to 1: the factor carries about three quarters of the quoted ~6 %
(`exposure.uplift_pct`). A roadway/background ratio above 1 is physically plausible but needs its own source. **Say:**
*population weighting raises exposure by about 2 %; an assumed commuting enhancement raises it to about 6 %.* Thesis and
summary wording citing "+6 % because people concentrate in the core" should be revised; production unchanged pending a
sourced factor.

**Addendum (2026-10-26): a sourced factor exists, and it is mode-dependent.** Apte et al. (2011, Atmos. Environ. 45, 4470,
doi 10.1016/j.atmosenv.2011.05.028): PM2.5 inside New Delhi auto-rickshaws **1.5×** a concurrent rooftop fixed site.
Adikaram & Arambepola (2025, BMC Public Health 25, 2253, doi 10.1186/s12889-025-23480-y), Colombo, 288 trips, NBRO
light-scattering monitors, ambient sampled outside the vehicle at trip ends: in-vehicle/ambient PM2.5 **3.36** three-wheeler,
**2.08** non-AC bus, **0.52** AC car. So 1.5 sits inside the measured range and is conservative for a bus/three-wheeler
commute; it is too high for closed cars (Hudda & Fruin). Kandy's mode shares are not documented (JICA Greater Kandy plan is
the likeliest source). **Decision: keep `K_INVEHICLE = 1.5`, no rebuild; citation corrected; still quote the range
1.6–5.7 %, now as "depends on the unmeasured commuting mode mix", not "unsupported".**

## F.149 — 🟡 documentation corrections found while writing the research guide (2026-10-22)

(a) The deployed anchor's interval is a **Mondrian split-conformal** adjustment on the lag-free leave-one-month-out
residuals (cells: calendar month × five hour bands, ≥ 25 cases, global fallback), not "CV+ Mondrian"; CV+ belonged to the
retired lagged blend (`blend_v3.py`). (b) The hour bands are taken from the **UTC** hour (`predict_T_anchor_v3.py:107,152`),
consistently at fit and prediction, so calibration holds within each cell but a band labelled 06–09 covers 11:30–15:30
local. (c) Most ERA5 surface drivers of T(t) (u10, v10, t2m, d2m, tp, ssr) are **ERA5-Land** (0.1°, Earth Engine); only
BLH and t925 are ERA5 (CDS). (d) ε0 is **3.065** (`additive_v3_eps.json`); 3.69 and 2.573 in older text are stale.
(e) `partition.f_lo/f_hi` (0.49–0.525) are the range **across years**; the cap-choice range is 0.447–0.518 (F.137).
(f) Within-cell representativeness: observed/modelled **10.3× (panel), 66.6× (Kandy)** (`srep.ratio_*`), not 2.6–17×.
No result changes.

## F.150 — 🟡 delivered field vs KOALA 2019: diurnal timing holds, monthly shape weaker than quoted, and the night ordering splits by instrument (2026-10-26)

`scripts/senarathna_vs_delivered_field.py` → `data/processed/decomp/vs_senarathna_delivered_2019.json`, figures
`results/figures/kandy_decomp/2019/vs_senarathna_delivered_*`. Delivered `additive_v3` 2019 at the verified NIFS site
(7.2839 N, 80.6322 E; nearest cell 7.2859/80.6295) against Senarathna et al. 2024 Tables 2–3. **Diurnal r 0.82
[0.61, 0.92]**, both rush peaks at 07 and 18 LT, March maximum. **Monthly r 0.52 [−0.01, 0.87]**, not the 0.83 quoted
since June: that value came from the retired multiplicative v1 field (`decomp_vs_senarathna.py` still reads it, and
places NIFS at 7.2675/80.5985, ~4 km WSW). The gap is in the T anchor itself (pre-anchor r 0.60): the field falls from
26 in March to 11 in May while KOALA stays at 28–34 through May, and its monsoon trough is ~8 against ~20 (seasonal
max/min 3.4× vs 2.0×). **Night/midday at the 00–04 vs 12–14 LT windows: field 0.80, KOALA 1.15, FECT 1.145, CEA
0.69–0.71.** The two low-cost records (Plantower in KOALA, PurpleAir in FECT) put the night above midday; the reference
station puts it below. A hygroscopic over-read at high night-time humidity would do this; consistent with F.126/F.143
(hourly-RH correction lowers the FECT night to 0.95× midday) but **not tested** and confounded with site. Indicative CIs
(24 hours / 12 months resampled). **Say:** "reproduces KOALA's rush-hour timing and March peak (diurnal r 0.82); the
seasonal shape agrees only moderately (monthly r 0.52)". README corrected. KOALA stays a consistency anchor.

## F.151 — 🟢 the deployed temporal anchor now has intervals (2026-10-26)

`scripts/bootstrap_v3_lagfree.py` → `data/processed/stage1_v3/training/bootstrap_lagfree_ci.json`. Cluster bootstrap
over the 53 station-month LOMO folds, B = 2,000 × 3 seeds (intervals agree to ±0.004 across seeds). Lag-free LGBM,
19,388 hours: **R² 0.327 [0.196, 0.422]**, RMSE 9.87 [8.85, 10.97], **daily r 0.69 [0.63, 0.74]** (B = 500),
cov90 pre-conformal 0.717 [0.692, 0.742], **post split-conformal 0.847 [0.826, 0.866]** (15,533 scored hours). The
lagged blend's 0.581 [0.485, 0.644] (August, `bootstrap_v3_r2.py`) belongs to the retired nowcaster.

## F.152 — 🔴 forensic audit: the held-out error is the SEASONAL AMPLITUDE (sharpened to FECT); one damping parameter beats scaled CAMS (2026-10-26, exploratory, post hoc)

`scripts/forensic_{info_source,stack_oos,season_amplitude}_2026_10_26.py` on `kandy_cea_baseline_tournament_daily.csv`
(F.139 rerun first: output bit-identical). Held-out CEA days 2022-10-08 → 2023-08-03 (250). (a) Error split: field MSE
74.2 = month-mean error **45.4** + within-month **28.8**; scaled CAMS 60.3 = 10.8 + **49.5**. The field is better than
CAMS inside months and much worse between them: monthly bias +30…+71 % in Jan–Mar, −25…−66 % in May–Aug; monthly
max/min **3.4–3.8×** vs station **1.8–2.2×** (and 3.4× vs KOALA 2.0×, F.150). Cause: `sharpen_T_diurnal.py` still
sharpens the **seasonal** cycle to the FECT sensors (F.137 moved only the diurnal shape to CEA); FECT sites are less
dominated by steady local emissions, so their relative seasonal swing is larger than at the core (additive logic:
core relative amplitude ≈ background amplitude × (1 − f)). (b) Out of sample, a one-parameter amplitude exponent fitted
on CEA 2019-01 → 2021-06 (a = **0.375**, annual mean kept) gives r **0.64**, RMSE **7.08** (field 0.54 / 8.62, CAMS
0.58 / 7.77); paired advantage vs field **+24.1 [+8.5, +40.1]**, vs scaled CAMS **+10.2 [+2.1, +17.9]**. A 12-factor
monthly recalibration fails (bias −16.5 %, vs field +1.3 [−34.5, +30.2]): the defect is amplitude, not month shape.
(c) A linear stack field+CAMS+season fitted on the input period does not beat scaled CAMS (−7.5 [−25.3, +8.3]); the
in-sample partial r 0.63 of the field beyond reanalysis is optimistic. **Status: post hoc** (the fix was designed after
seeing held-out errors), so it is a hypothesis to register and confirm on data not yet looked at (full CEA record under
the agreement; NBRO), not a result. **Say:** *the field's day-to-day signal is better than reanalysis within months;
its seasonal swing, sharpened to low-cost sensors outside the core, is about twice too large, and that is the main
held-out error.* Do not change production before a registered test.

## F.153 — 🟡 physics-plan tests 1–3: the seasonal-amplitude defect reappears at CEA in new years but not at NBRO; stability classes and humidity growth do not help (2026-10-26, exploratory)

Spec `31342cd` committed before scoring; `scripts/physics_plan_tests_2026_10_26.py` →
`decomp/physics_plan_tests_2026_10_26.json`. Plan `docs/physics_chemistry_plan_2026-10-26.md` items 1–3.
**(1) Seasonal amplitude (confirmation of F.152).** Level-free (each series ÷ its own annual mean). **CEA 2024-01 →
2026-10** (203 days, 14 months, driver tier): monthly max/min observed **2.00**, delivered **3.20**, damping A1 1.77,
background-only season A2 **2.00**; paired advantage A1 **+0.032 [+0.014, +0.058]**, A2 **+0.036 [+0.018, +0.063]** —
the defect and both fixes reproduce on the reference station in years never used. **NBRO 2021–22** (578 digitised days,
24 months): observed max/min **4.48**, delivered 4.03 — NBRO's own seasonal swing is as large as the field's; A1 +0.048
[−0.027, +0.138], A2 +0.041 [−0.020, +0.112], daily r falls 0.40 → 0.31. Pre-written rule (both sets) → **not adopted;
keep production.** Reading: the two records 1 km apart disagree on the seasonal swing (CEA 1.8–2.2× in every period,
NBRO 4.5× in 2021–22, which includes the 2022 fuel crisis that cut traffic from April). Which one is right is the open
question; the delivered field follows the low-cost FECT swing. (2) **Stability-conditioned daily cycle:** S0 − S1
−0.0011 [−0.0034, +0.0013], S0 − S2 +0.0003 [−0.0026, +0.0031] (250 held-out days) → fixed hour factors stay.
Observed night/midday by ERA5 night-inversion tercile: weak 0.67, medium 0.52, strong 0.78 — non-monotonic, so ERA5's
inversion does not organise the floor's daily cycle either (extends F.144). (3) **Humidity growth (κ-Köhler) in FECT
Akurana:** 60 fit / 58 held-out days with both records (FECT and ERA5 stamps floored from :30 to the hour). Ambient-RH
κ fitted **0.02**, paired advantage over the production label **+0.050 [+0.027, +0.076]**, night/midday 1.15 → 0.84
(CEA 0.53); sensor-RH κ 0.95, worse (−0.25 [−0.39, −0.14]). **κ = 0.02 is below the range Petters & Kreidenweis (2007)
give for atmospheric particulate matter (0.1–0.9)**, so by the pre-written rule the humidity mechanism is **not
supported**; the gain is a shape adjustment, not physical growth (ERA5 RH median 90 % at the grid point may also be
biased high). No production change from any of the three. **Say:** *the field's seasonal swing is 1.6–1.9× the
regulatory station's in every period tested, but a second Kandy record swings even more, so the swing is not yet known;
neither reanalysis stability nor humidity growth explains the valley floor's daily cycle.*

## F.154 — 🟢 CEA and NBRO agree on the seasonal contrast on the same days; NBRO's large 2021 swing is the COVID curfew, and the true swing varies by year while the field's is fixed (2026-10-26, exploratory, descriptive)

`scripts/cea_nbro_seasonal_compare_2026_10_26.py` → `decomp/cea_nbro_seasonal_compare_2026_10_26.json`. Question from
F.153: is the CEA/NBRO disagreement the instrument or the year? **Same days** (125 days with both: 2021-01..06, 2022-10..12):
NBRO reads **1.35×** CEA (level), daily r **0.63**; seasonal contrast Jan–Feb ÷ May–Jun 2021 on matched days: NBRO
**1.57 [1.29, 2.02]**, CEA **1.41 [0.84, 2.47]**, ratio 1.11 [0.64, 1.91]; all days Jan–Jun 2021: max/min **2.63 vs
2.66**. → **Not the instrument.** NBRO's 2021 swing (4.48×) comes from **September 2021 = 7.9 µg/m³** (Aug–Nov low),
inside Sri Lanka's island-wide quarantine curfew **20 Aug – 1 Oct 2021** (Ada Derana, 2021-10-01) and inside CEA's data
gap; NBRO 2022 swings 3.1× with a low Jan–Mar and high Sep–Dec. **CEA's own swing changes by year:** 2019 **3.12**,
2020 2.52, 2021 H1 2.66, 2022-10 → 2023-09 **1.84**, 2024–26 **2.00**; the background's monthly swing also varies
(3.4–6.5×). **The field's swing is fixed at 3.3–3.4× in every year** (sharpened to one FECT climatology), so it matches
2019 and overstates the later years. **Reading:** the seasonal defect of F.152/F.153 is a *fixed* seasonal shape where the
true one varies with the year; the physically right fix is to let the season come from time-varying drivers (the
background-only arm A2 is that direction), not a fixed damping. NBRO 2021–22 was a weak confirmation set for a
climatological swing because it is dominated by event months (curfew). The F.153 decision stands (not adopted); this
reframes the next test: a year-varying seasonal amplitude, scored by year at CEA.

## F.155 — 🟢 a seasonal shape carried by the background beats the fixed FECT shape in every year at CEA, and then beats scaled CAMS on the held-out days (2026-10-26, exploratory; candidate for registration)

Spec `1e5a735` committed before scoring; `scripts/year_varying_season_2026_10_26.py` →
`decomp/year_varying_season_2026_10_26.json`. Zero parameters fitted to CEA (every CEA year had been seen, F.152–F.154).
Arms keep the field's annual mean and within-month anomalies and change only the seasonal shape: V0 delivered (FECT
climatology, fixed); V1 CAMS month shape of the same year; V2 GEOS-CF shape; **V3 local increment made aseasonal, so the
season comes from the background B (GEOS-CF daily shape × rural floor, varying by year)**. Level-free daily squared error,
six periods (2019, 2020, 2021 H1, 2022-10 → 2023-08, 2024, 2025-01 → 08), month-block bootstrap.
**V3 pooled +0.069 [+0.042, +0.099], ≥ 0 in 6/6 periods → supported** (V1 +0.060 [+0.017, +0.101], 6/6, also
supported; V2 4/6, not). Monthly max/min, observed vs V0 vs V3: 2019 3.12 / 3.70 / 2.30 · 2020 2.52 / 3.95 / 2.40 ·
2021 H1 2.65 / 2.63 / 1.89 · 2022–23 **1.84 / 3.40 / 1.83** · 2024 1.58 / 1.66 / 1.36 · 2025 1.63 / 2.90 / 1.65. Daily r
V0 → V3: 0.59 → 0.69 (2019), 0.62 → 0.76 (2020), 0.54 → 0.64 (2022–23). By the pre-written preference rule **V3** is
the pick (zero-fit physical arm within 20 % of the best). **Descriptive, beyond the spec:** on the F.139 held-out window
(250 days) V3 r 0.64, RMSE 7.00, bias −7 % vs scaled CAMS 0.58 / 7.77 / −13 %; paired advantage over scaled CAMS **+11.3
[+3.0, +19.2]** (V1: r 0.72, RMSE 6.30, +20.6 [+9.1, +33.8]) — the F.139 verdict ("no day-to-day skill beyond
season") would flip for a field built this way. **Caveats:** exploratory; all years seen; 2024–25 carry only 3 + 2
months; 2019 swing under-shot (2.30 vs 3.12). **Next:** register the V3 construction (season in B; FECT seasonal
sharpening removed) and confirm on the full CEA record received under the R&D agreement; only then rebuild from the
chain head (#109) and propagate (#55). **Loader fix (same day):** `physics_plan_tests_2026_10_26.cell_daily` averaged
each yearly file separately, leaving 1 January as a 6-hour night-only mean (local 1 Jan starts 18:30 UTC 31 Dec, in the
previous file). Fixed (hours pooled first; now equals the tournament field to 7e-15) and F.153 rerun: changes in the
third decimal, decisions unchanged (CEA 2024–26 A2 +0.037 [+0.018, +0.065]).

## F.156 — 🟡 the background's air-mass class only moderately survives HYSPLIT, and it does not matter: B's daily series is unchanged (r 0.997); F.93's chemistry holds with HYSPLIT sectors (2026-10-27, exploratory)

Spec `docs/hysplit_origin_check_spec_2026-10-27.md` committed before any batch output (`fe02e89`); code frozen before
results (`80dafe9`). HYSPLIT v5.4.2 (installed 2026-10-27, `D:\Programs\HYSPLIT`) on NCEP/NCAR reanalysis (2.5°),
72-h back-trajectories from Kandy every 6 h, 2019–2023, 500/1500/3000 m AGL, 3-D and isobaric modes (14,606 runs, 2
failed: 2019-01-01 00 UTC, no Dec 2018 met). `scripts/hysplit_batch.py`, `hysplit_origin_check.py` →
`hysplit/origin_check.json`; `hysplit_origin_q3b.py` → `origin_check_q3b.json`.

- **Q1 (production marine flag, W2 isobaric ERA5 850 hPa vs HYSPLIT 3-D 1500 m; 7,292 arrivals):** agreement 81.7 %,
  **κ 0.591 [0.536, 0.641] → "moderate"** by the spec rule (0.4–0.6); six sectors κ 0.576 [0.540, 0.609]. HYSPLIT calls
  more arrivals marine (**37.8 % vs 28.4 %**). Attribution: W2 vs HYSPLIT isobaric κ 0.598, HYSPLIT isobaric vs 3-D
  **0.845** → the disagreement is mostly the **met data** (ERA5 0.5° vs NCEP 2.5°), not vertical motion. Starting height
  matters: 500 m κ 0.493, 3000 m 0.419.
- **Q2 (F.93 C-H1 with HYSPLIT sectors): holds.** Continental 0.432 (n 97) vs marine 0.358 (n 1,423), p 1.6e-13
  (F.93: 0.410 vs 0.365). By sector: IGP 0.467, Penin 0.416, BoB 0.393, local 0.392, other 0.346, SW 0.327 — the same
  ordering, SW marine again the freshest.
- **Q3 (does origin add day-to-day information beyond GEOS-CF at CEA?): no.** Fit 2019-01 → 2021-06 (608 d), held out
  2022-10 → 2023-08 (250 d): MSE 58.5 → 59.5, paired +0.94 [−3.15, +5.56], r 0.346 → 0.355 → descriptive (as F.136).
- **Q3b (run because Q1 was moderate; descriptive):** B construction (class level × within-class GEOS-CF modulation,
  uncapped) built with each class: **daily B r 0.997 between classes**; held-out CEA anomaly r 0.348 (W2) vs 0.345
  (HYSPLIT), paired squared error +0.18 [−0.19, +0.57].

**Reading.** The class is method-dependent at the 20 % level, but B's day-to-day series is carried by GEOS-CF, and B's
annual mean is locked, so the choice of trajectory model changes neither B's daily skill nor f. The class mainly moves
the split between the marine floor and the continental level. **No model change.** The isobaric W2 sectors stay; the
thesis may cite this as a robustness check ("a standard 3-D model on independent reanalysis reproduces the origin
chemistry; the class agrees at κ 0.59 and B is insensitive to it").

## F.157 — 🟢 a measured weekly cycle at the CEA station: Sunday mornings 21 % cleaner than weekday mornings; the delivered field shows about half of that (2026-10-28, descriptive)

`scripts/webapp_activity_profile.py` → `kandy_webapp/data/static/activity.json` (built for the explorer redesign v2,
`docs/webapp_redesign_v2_plan_2026-10-27.md`). CEA Kandy hourly PM2.5, 2019–2023, local time (gotcha #106): 973 days,
21,525 hours, 38 calendar months with both Sundays and weekdays. Sunday ÷ weekday mean, paired within month; median of
monthly ratios, 95 % bootstrap over months:

| hours (local) | Sunday ÷ weekday |
|---|---|
| morning rush 06–09 | **0.788 [0.724, 0.830]** |
| evening rush 17–20 | 0.888 [0.833, 1.019] |
| midday 11–14 | 0.914 [0.815, 1.006] |
| night 00–04 | 0.917 [0.753, 1.021] |
| whole day | **0.913 [0.768, 0.951]** |

The delivered field (`additive_v3` basin mean, 2019–2023, same pairing, no interval) gives Sunday ÷ weekday 0.918
for the whole day, **0.910 at the morning rush** and 0.931 in the evening: its whole-day weekly cycle matches the
station's, but its Sunday morning drop is under half the measured one (the anchor's training set has day-of-week
harmonics, but not their interaction with the hour, so the rush-hour Sunday effect is not resolved).

**Reading.** An independent measured confirmation of F.23: local activity sets the timing of the peaks, most
strongly at the morning rush. Because about half the air is regional background, a 21 % drop in PM2.5 is a LOWER
BOUND on the drop in local activity. Not a mass statement (F.66 stands: traffic 7.6 % of PM2.5 mass). **Use:** the
explorer thins its traffic movers on Sundays by the per-hour ratio (`sunday_k`) and states the morning figure. **Say:**
"at the station, Sunday mornings are about a fifth cleaner than weekday mornings." **Open:** whether to add a
rush-hour × Sunday term to the sharpening (not a deliverable change now).

## F.158 — 🟡 town-to-town contrast: neighbouring monitors in data-rich valleys differ by ~13 %; the Kandy field shows ~3 % and cannot say which town is higher (2026-10-29, descriptive)

Question (user): not floor vs ridge, but Peradeniya vs Kandy, Halloluwa vs Katugastota. `scripts/valley_station_contrast.py`
→ `decomp/valley_station_contrast.{csv,json}`. Every pair of reference monitors 3–10 km apart in the 11-city panel
(`stage2/{city}_stage3_perstation.parquet`), compared on the hours both report (paired, gotcha #91); ratio of the dirtier
mean to the cleaner; night = 00–05 and midday = 11–15 local solar time. Bootstrap over cities (4,000 draws).

| | median pair ratio | 90th pct | pairs > 1.25 |
|---|---:|---:|---:|
| **11 valley cities, 401 pairs** | **1.13 [1.09, 1.18]** | 1.35 | **20 % [8, 38]** |
| night / midday | 1.15 [1.10, 1.27] / 1.10 [1.08, 1.25] | | |
| Kathmandu (235 pairs, closest analogue) | 1.12 | 1.30 | |
| city medians | 1.03 (Yichang) … 1.24 (Bogotá); median of medians 1.11 | | |
| **Kandy field, 2019–23 cell pairs 3–10 km** | **1.03** | 1.07 | **0 %** (max 1.135) |

Distance barely matters inside 3–10 km (1.11 → 1.14): the contrast is local, not a smooth city-wide gradient. The order of
a pair flips between night and midday in ~25 % of pairs. Model at the four towns (2019–23 means): Kandy 15.85, Peradeniya
15.87 (ratio 1.00), Katugastota 15.78, Halloluwa 15.54 (1.016).

**Reading.** Reference monitors are area-representative and floor-sited, i.e. close to the 1 km support, so 1.13 is the
right yardstick for "two neighbourhoods". The delivered pattern compresses that contrast about four-fold and its town
ordering is inside its own uncertainty (§6a of the redesign plan). Kandy's own surveys agree on direction and support
(F.68–F.71: kerbside 85× → 8-h strata 2.0× → AQI > 50 over < 1 % of the KMC area, the bus-stand core). **Say:** "neighbouring
towns in valleys like Kandy typically differ by about a tenth to a third in their long-run PM2.5; the model cannot tell
which Kandy town is the higher one." **Do not** turn 1.13 into a per-town correction: it is a size, not a direction.
**Webapp use:** the transferred spread may set the width of a town's range around the valley value, labelled as
learned from other valleys. Caveats: no station elevation in the panel files (horizontal mix of floor sites); Bogotá
and Mexico City are high basins rather than Kandy-like valleys (without them the pooled median is unchanged at 1.12).

## F.159 — 🔴 which of two neighbouring places is dirtier does NOT transfer from data-rich cities (coin flip within 10 km); a weak urban–rural order does beyond 10 km (2026-10-29, exploratory, rules fixed before the run)

`scripts/pair_order_transfer.py` (committed `3860986` before running) → `modular/pair_order_transfer.json`,
`pair_order_pairs.csv`. 636 stations in 47 cities (`lur_predictors.csv`), predictors standardised within city, target
the station's log departure from its city mean, models fitted leave-one-CITY-out; score = share of station pairs whose
order the model gets right; city-bootstrap 95 %.

| pairs (held-out cities) | n | ridge, all predictors | 3 a-priori predictors | population 2.4 km |
|---|---:|---|---|---|
| **3–10 km** | 860 | **0.513 [0.467, 0.563]** | 0.541 [0.498, 0.585] | 0.535 [0.487, 0.582] |
| 3–10 km, true contrast > 10 % | 509 | 0.521 [0.461, 0.586] | 0.583 [0.533, 0.634] | 0.576 [0.515, 0.636] |
| 3–10 km, tropical + deep tropical | 479 | 0.524 [0.454, 0.595] | 0.564 [0.507, 0.622] | 0.566 [0.498, 0.640] |
| 0–3 km | 234 | 0.498 | | 0.543 [0.493, 0.599] |
| **10–20 km** | 1,040 | 0.584 | | **0.593 [0.545, 0.644]** |
| 20–60 km | 1,575 | 0.581 | | 0.582 [0.530, 0.625] |

Calibration (ridge, 3–10 km): a larger predicted gap does not raise accuracy (0.48 / 0.53 / 0.53 by tercile).
**Verdict by rule R2: no transferable ordering at the town scale.** The three-predictor pass on > 10 % pairs holds in
one subset only (R3: described, not adopted). Beyond 10 km a weak urban–rural order transfers (~0.58–0.59).

**Reading.** This is the eighth independent route to the same wall (spatial ceiling ρ ≈ 0.2–0.28; learned pattern;
EO embeddings; LUR F.61; dynamic transport; station-count curve F.124; F.158 size-only): what transfers from data-rich
cities is the **size** of neighbourhood differences (F.158) and their **timing** (larger at night), not their
**direction** at 3–10 km. Every pair of Kandy towns lies within 10 km. **Say:** "models learned in 47 other cities pick
the dirtier of two neighbouring towns about half the time, so we do not rank Kandy's towns." **What would change it:**
local paired measurements — the KOALA 2019 multi-site archive, or two to four low-cost sensors run as town pairs after
collocation with the CEA station — combined with the transferred size as a prior.

## F.160 — 🔴 activity layers do not gauge the SIZE of a place's departure either (2026-10-29, exploratory, rules fixed before the run)

User's idea: use roads, buildings, population and activity to gauge spatial variance (how far a place departs from the
average) rather than direction (F.159). `scripts/activity_variance_transfer.py` (committed `c01907f` before running) →
`modular/activity_variance_transfer.json`. Same 636 stations / 47 cities, target |log departure from city mean|,
leave-one-city-out, city bootstrap.

| model | pairwise accuracy (which station departs more) | median within-city Spearman |
|---|---|---|
| ridge on ~60 predictors | **0.503 [0.47, 0.53]** | 0.018 [−0.13, 0.12] |
| activity intensity alone (pop, built-up, night lights, major + minor roads, 1 km) | 0.472 [0.44, 0.50] | −0.022 |

**Verdict V2:** static activity layers predict neither direction (F.159) nor size of a station's departure. Busier
places are not the ones that depart most. Together with F.128 (emissions from road centrality, dispersed over terrain,
lowered agreement in ten cities) this closes the public-layer route for within-city structure at 1 km. **What could
still work** needs data the layers do not contain: time-resolved local activity (traffic counts, bus-stand and market
hours, festivals, household fuel by GN division) as hypotheses, and local measurement (KOALA 2019 archive; NBRO/CEA
passive NO₂ surveys of 2010–11 and 2013–17; paired low-cost sensors) to test them. Activity maps may be shown as
**activity**, labelled, never as pollution.

## F.161 — 🔴 the town-floor vs ridge contrast is NOT a ventilation signal at the one pair Kandy has (2026-10-29, exploratory, rules fixed before the run)

User observation: the Haze view looks nearly even across the valley, against the physics of containment. Kandy's own
pair says the floor really is dirtier: on shared hours the CEA regulatory station (city centre, ~500 m) reads
**1.94×** the FECT Hantana sensor (ridge slope, 738 m), while the delivered field puts the two cells **1.05×** apart.
`scripts/floor_ridge_contrast_test.py` (committed `ae236ae` before running; bug fix only `X.T` → `X["T"]`, gotcha #88)
asks whether that contrast moves with trapping (w = clip((H_ridge − BLH)/H_ridge, 0, 1), the model's own index) and,
if so, fits the confinement strength k (production form, grid 0–0.38) with a free constant for siting.
Fit 2020 (3,048 h); held out 2019, 2021, 2026 (1,789 h); day-block bootstrap.

| | result |
|---|---|
| R1 trapped (w ≥ 0.5) − mixed (w = 0), log ratio, 2020 | **−0.76 [−0.92, −0.61]**: ratio 1.21× trapped vs **2.59× mixed** → **FAIL** |
| hour of day (local), all years | ~1.3–1.5× at 00–03, rising to 2.3–2.6× at 05–06 and 14–16 |
| held-out trapped − mixed | −0.15 (same sign) |
| best k with siting constant | **0.00** (SSE rises monotonically with k); siting ratio 2.11× |
| R2 / R3 | pass / pass, but moot after R1 |

**Verdict (R1): the contrast is not ventilation-linked at this pair; the delivered field is NOT changed.** The contrast
is real and large, but it is largest when the air is well mixed and smallest at night under a shallow layer — the
opposite of cold-air pooling on the floor. Two explanations fit, and this pair cannot separate them: (a) **siting** —
the station sits in town traffic whose daytime emissions the ridge never sees; (b) **instrument** — low-cost sensors
over-read at night in humid air (Kandy nights ~95 % RH), lifting Hantana's nights; this matches the open F.150 split
(low-cost nights above midday, CEA nights below). A ridge sensor above a nocturnal inversion would have made the night
ratio LARGER; it is smaller. **Say:** "Kandy's town station reads about twice the ridge sensor, mostly by day; that is
not the signature of air trapped on the valley floor, so the map's floor-to-ridge contrast is not sharpened."
**What would settle it:** a second reference-grade (or humidity-corrected, collocated) instrument on a ridge, or two
low-cost units collocated at CEA first and then split floor/ridge, with RH logged.

## F.162 — 🟠 the production low-cost label, collocated with a reference BAM in Colombo: level low, seasonal swing ×2.2, nights over-read (2026-10-29, exploratory, rules fixed before the run)

Spec `docs/colombo_collocation_spec_2026-10-29.md` and `scripts/colombo_collocation_check.py` committed `750f494` before
scoring (the later edit to the downloader only adds retries on HTTP 5xx). PurpleAir 29677 "Gregorys_Road" (Colombo,
2022–24, production QC) vs the **US Embassy Colombo BAM** via OpenAQ. **Gate:** reference 7802 is NOT a copy of the
PurpleAir (hourly r 0.93, median |diff| 4.8–7.1). It is, however, an AirNow re-publication of the embassy record 8054
(25,945 common hours: means 18.1 vs 18.1, monthly means equal to 0.1 µg/m³, hourly r 0.961, so likely the same
monitor with different hourly processing or a timestamp offset; not checked further). So there is ONE reference
instrument, and its distance from the PurpleAir is **0 or ~3 km** (AirNow and StateAir give different coordinates).
667 qualifying days, 29 months; month-block bootstrap (1,000, seed 0).

| rule (label = production `barkjohn_clim_rh`) | result | verdict |
|---|---|---|
| daily r | **0.970** | — |
| R1 level ratio | **0.60 [0.51, 0.66]** (11.1 vs 18.6 µg/m³) | biased (low) |
| R2 seasonal swing ratio | **2.25 [1.61, 3.14]**: monthly label/reference ratio 0.70–0.76 in Nov–Mar, **0.29–0.32 in Jun–Sep** | **inflates** |
| R3 night/midday, label − reference | **+0.22 [+0.16, +0.28]** (1.12 vs 0.92) | night over-read confirmed |
| hourly-RH Barkjohn variant | level 0.68, swing 1.80 [1.22, 2.19], night +0.07 [+0.02, +0.10] | same verdicts, smaller |
| paper coefficients (F.147) | level 0.59, swing 2.28, night +0.22 | no material change |

**Reading.** At low concentrations the constant-RH Barkjohn line (≈ 0.52·cf_1 − 1.1) crushes clean SW-monsoon months
toward zero relative to a BAM, so a label built this way **roughly doubles the seasonal max/min ratio**. That is the
same direction and similar size as the delivered field's seasonal defect (field 3.3–3.4× vs CEA 1.8–2.0×, F.152–F.154),
and it gives a **mechanism** for F.155: the season sharpened to FECT inherits an instrument-correction artefact.
R3 supports explanation (b) of F.161 and the F.150 split (low-cost nights above midday, reference nights below).
**Not adopted / no production change.** Limits: one coastal sensor (marine SW-monsoon air), not the FECT units;
R1's −40 % conflicts with corrected Akurana vs CEA −5 % (F.131), so the level verdict does not transfer to Kandy
(CEA's instrument is undocumented; the hardware may differ); R2/R3 are ratios and do not depend on the level.
**Consequence:** strengthens the case for the F.155 confirmation (stop sharpening the season to FECT); a locally fitted
LCS correction (e.g. a Colombo-fitted slope/intercept with RH) is a candidate input to the F.155 rebuild's label
design, to be specified before use. Outputs `data/processed/experiments/colombo_collocation_2026-10-29/`.

## F.163 — 🟠 the label's seasonal distortion appears at Kandy too: FECT/CEA ratio falls in the SW monsoon at both units (2026-10-29, exploratory, rules fixed before the run)

Spec `docs/fect_cea_season_ratio_spec_2026-10-29.md` (committed `c4f7732` before scoring); script
`scripts/fect_cea_season_ratio.py`. Production label (`pm25_observed`, Barkjohn at constant RH 80) vs the CEA AAQMS,
qualifying days ≥ 18 h in both, 2019–23; 90 % intervals from 1,000 year-month block resamples. **Supporting evidence
only: every CEA day had been seen before (F.130–F.155).**

| measure | Akurana (valley, primary) | Hantana (ridge slope) | Colombo BAM (F.162) |
|---|---|---|---|
| days (Jun–Sep / Nov–Mar) | 126 (34 / 64) | 214 (75 / 29) | 667 |
| daily r · level ratio | 0.89 · 0.96 | 0.55 · 0.59 | 0.97 · 0.60 |
| S1 ratio Jun–Sep ÷ Nov–Mar | **0.66 [0.59, 0.83]** | **0.21 [0.16, 0.42]** | 0.39 |
| S2 monthly-ratio profile r vs Colombo (9 months) | 0.82 | 0.90 | — |
| S3 swing ratio (label ÷ CEA) | 1.32 [1.06, 1.58] | 1.95 [1.19, 2.87] | 2.25 [1.61, 3.14] |
| S4 night − midday log ratio | +0.65 | +0.45 | +0.22 |

Verdict by the pre-set rule (upper bound < 0.90): **transfers** at both units. Akurana monthly ratios: Jan 1.08, Feb
1.00, Apr 1.00, May 0.90, Jun 0.85, Aug 0.60, Sep 0.64, Oct 0.80, Dec 0.95.
**Reading:** the label falls relative to the reference station in the SW monsoon at Kandy as in Colombo, and the
month-by-month shape of the fall matches Colombo's. At Akurana, the record the anchor leans on, the label's seasonal
swing is ~1.3× the station's. **Limits:** the FECT units are not at the station, so a real seasonal change in the
site-to-station difference (monsoon mixing; Hantana sits on the ridge, daily r 0.55) cannot be separated from the
instrument effect here; Colombo (F.162) is the only isolation of the instrument. S4 mixes the instrument with the real
valley/ridge-vs-centre night difference and is not read as an instrument night bias (the delivered hour shape is
already fitted to CEA, F.137). Akurana Nov–Mar is 64 days, not the spec's 63 (one day added by the positive-value
filter order); immaterial.
**Consequence:** none for production. It adds a local line to the mechanism behind F.152–F.155 (sharpening the season
to FECT imports an inflated swing) and is consistent with the field's fixed 3.3× against CEA's 1.8–3.1×. Outputs
`data/processed/experiments/fect_cea_season_ratio_2026-10-29/`.


> Numbering note (2026-10-31): F.164 and F.165 were first written as F.162/F.163, which a parallel session had
> already used on 2026-10-29 (Colombo BAM collocation; FECT/CEA season ratio). Commits 76c7403, a8bc4b0 and ac7b12d
> carry the old numbers in their messages.

## F.164 — 🟡 the newer satellite level (V6.GL.03) does not see a post-2023 rise; the station/satellite ratio stepped up when the CEA station restarted in late 2022 (2026-10-31, exploratory, rules fixed before the run)

Question: the 2024–26 extension reads ~40 % low against the CEA station, two thirds of its daily error being level; is
the station's higher post-2023 level a real rise? `scripts/v6gl03_level_check.py` (rules committed `f7b8d48`,
amendment 1 `6ba2254` before any value was read: HTTPS range reads; monthly values from the 0.1° files) read ACAG
V6.GL.03 (1998–2024, recalibrated on newer ground data; `satpmdata` open bucket, us-east-1) for the Kandy window →
`data/processed/v6gl03/`. q = log(CEA monthly mean / V6.GL.03 at the station cell), months with ≥ 10 valid days.

| | result |
|---|---|
| R1: 2024 (Oct–Dec only, 3 months) vs same months 2019–23 | ratio **1.38 [0.56, 2.20]** → V1 by rule, but 3 months cannot decide |
| R2: 2022-10 → 2023-07 (10 months) vs same months 2019–21 | ratio **1.36 [1.06, 1.77]**: the station rose relative to the satellite already after its restart |
| V6.GL.03 basin annual 2019–24 | 19.6 / 19.1 / 19.2 / 20.7 / **16.0** / **19.0** (V6.GL.02.04: 19.7 / 19.0 / 17.0 / 18.7 / 20.9 / –) |
| delivered 2024 extension mean vs β × V6.GL.03 2024 | **15.4 vs 15.2** (the extension's 2024 level already matches the new satellite) |
| monthly r, CEA vs V6.GL.03 (0.1° cell) | 0.09 (the monthly satellite product barely tracks the station) |

**Reading.** Neither satellite version shows a post-2023 rise: V6.GL.03 puts 2024 at an ordinary level (19.0) and
the delivered extension already sits there (15.4 vs β × 19.0 = 15.2). The station/satellite ratio stepped up by ~1.36×
when the station came back from its 2021-07 → 2022-10 shutdown and stays there (2024 point estimate 1.38). So most of
the "−40 %" is the station reading higher after its restart, not the model falling behind a real rise — unless the
rise is local and invisible to the satellite. The two satellite versions also disagree on 2021–23 (+13 %, +11 %,
−24 %), so V6.GL.02.04's apparent 2022–23 rise, which made the F.132 held-out bias −1 %, is version-dependent.
**Decision: no model change.** Adopting V6.GL.03 for 2024 would move it by about −1.6 %; anchoring 2025–26 to the
post-restart station would carry the step into the map. **Ask CEA:** what changed at the October 2022 restart
(instrument, calibration, inlet, siting)? **Say:** "against the newer satellite product, the 2024 level is ordinary;
the CEA station has read about a third higher, relative to the satellite, since it restarted in late 2022."
The remaining post-2023 weakness is day-to-day timing (no skill beyond season), the F.155 track.

## F.165 — 🟢 the island air-quality network gives Kandy's 2024–26 map the day-to-day timing it lacks (2026-10-31, exploratory, rules fixed before the run)

After 2023 the field has the station's season but no day-to-day skill beyond it (F.139, F.164). F.136 had found the
Kandy station's within-month anomaly tracks regional IQAir towns (r 0.79) far better than GEOS-CF (0.54).
`scripts/network_daily_timing_test.py` (committed `9d0e998` before running) → `decomp/network_daily_timing_test.json`.
Scored LEVEL-FREE (within-month daily log anomaly at the CEA Kandy station), so the station's post-2022 step (F.162)
cannot matter. Network index N = median of each town's own within-month anomaly over IQAir towns ≤ 150 km (Akkaraipattu,
Anuradhapura, Chilaw, Ella, Rathnapura; not Kandy, not Colombo), ≥ 3 towns per day; N* = b·N, b fitted on the fit
period. Fit 2024-10 → 2025-09 (25 days), held out 2025-10 → 2026-10 (95 days); 7-day block bootstrap.

| held out | network N* | delivered field |
|---|---|---|
| anomaly r with the station | **0.79** | 0.18 |
| mean squared error | **0.023** | 0.068 |
| paired difference | **−0.045 [−0.081, −0.014]** → R1 ADOPT | |
| by season (r) | DJF 0.93 · MAM 0.73 · JJA 0.66 | 0.77 · 0.15 · 0.30 |

b = 0.49 (Kandy's anomaly is about half the towns' median); with b = 1 the error is 0.040 (still below the field's).
Caveats: 25 fit days; 83 days lost to the ≥ 3-town rule (towns joined the network through 2024–25); one station
scores it. **Reading:** day-to-day PM2.5 in Kandy is mostly regional air that the island network sees in real time;
the extension's driver model does not. **Next (a build step, not done):** re-weight the extension tier's daily
modulation (T and B) to the network anomaly where ≥ 3 towns report (fallback: current drivers), and drive "Now" from the
live network. The network never uses the Kandy station, so the station stays an independent check of the timing.

**F.165 addendum — built (2026-10-31).** `scripts/extension_network_timing.py` (new chain step after the tail
correction and interval widening, before `kandy_extension_fields.py`; marks `net_factor`, refuses a second run) replaces
the extension's within-month daily anomaly with b × N (b 0.49) on network days and renormalises each month, scaling T and
B by the same daily factor (monthly means unchanged to 7e-15; coherence cap holds). Network days: 2024 0 (fewer than 3
towns until mid-2025; 2024 reproduces the backup exactly, max |Δ| 0.0), 2025 198/366, 2026 190/202. Fields rebuilt
(T-lock 0.000), v3 (eps0 3.065 unchanged), webapp re-exported (QA PASS 0.0010). Backup of the pre-network products:
`decomp/backup_pre_network_2026-10-31/`. **At the CEA station (`kandy_cea_reference_check.py --extension`):** all 203
days r 0.639 → **0.729**, RMSE 12.30 → 11.78 (level bias unchanged −39 %, F.164); by year 2024 0.746 (unchanged) ·
2025 0.656 → 0.685 · 2026 0.540 → **0.754**. **Held-out days only (2025-10 →, 104 days):** daily r 0.518 → **0.725**,
within-month anomaly r 0.198 → **0.731**, level-scaled RMSE 9.45 → **7.40** (station's own monthly climatology 8.2).
"Now" tier NOT changed: it would need the public GitHub Action to query CEA's AirShare server hourly — the user decides.

## F.166 — 🟡 plan items 1a, 1b, 1d: three checks, no change (2026-10-31, exploratory, rules fixed before each run)

Plan `docs/improvement_plan_2026-10-31.md`. **1a (interval after F.165):** `kandy_cea_interval_check.py` on the rebuilt
2024–26 field: coverage 0.668 → **0.700**, misses almost all ABOVE the band (0.30), re-centred 0.843 → **0.857**: the
band is centred low (the level step, F.164), not too narrow (gotcha #75); re-centred coverage inside the 0.85–0.92 window
→ no refit. **1b (k per season × model level band, `binned_interval_widening_test.py`, committed before running):**
held-out 2021-07 → 2023 coverage overall 0.871 → 0.859, above 35 µg/m³ 0.771 → **0.755**, JJA 0.711 → 0.795 → **R2,
keep k = 1.55**. Episode misses are not a width problem: on those days the model is low. **1d (field + CAMS blend of
within-month daily anomalies, `cams_stacking_test.py`, committed before running):** coefficients 0.81 / 0.32; held-out
anomaly r 0.718 → 0.733, paired squared error −0.0036 [−0.0089, +0.0016] → **R2, no change**. Described only: adding
GEOS-CF as a third input gives −0.0050 [−0.0101, −0.0001] (r 0.739) — a candidate for a future registered test, not
adopted post hoc.

## F.167 — 🟢 the weekly rhythm of the valley's own pollution, fitted to the CEA station and built in (2026-10-31, exploratory, rules fixed before the run)

F.157 had measured Sunday mornings 21 % cleaner than weekday mornings at the station, with the field showing under half.
`scripts/weekly_cycle_test.py` (committed before running): factors w by day type (workday / Saturday / **rest = Sunday or
a Sri Lankan public holiday incl. the Full Moon Poya days**, `holidays` LK) × local band (night 22–05, morning 06–09,
midday 10–16, evening 17–21), fitted at the station cell 2019-01 → 2021-06, curfews excluded; held out 2021-07 → 2023.

| fitted w | night | morning | midday | evening |
|---|---|---|---|---|
| rest day | 1.097 | **0.873** | 0.912 | 0.944 |
| Saturday | 1.052 | 0.981 | 1.082 | **1.107** |

Held out: RMS log error of the field's day-type × band profile against the station's **0.118 → 0.062 (−47 %)**; paired
daily squared error −0.0017 [−0.0046, +0.0014] (not worse) → **R1 ADOPT**. **Built** by `scripts/weekly_cycle_apply.py`
(new chain step after sharpening and after `extension_network_timing.py`; marked `weekly_factor`, refuses a second run):
T × w with B held fixed, so the change lands on the local increment; each band renormalised to its fit-period mean;
hours with T50 ≤ 0.1 left unscaled; on network days (2025–26) the daily mean is kept as the network set it; the
2024–26 background's coherence cap re-applied. A first implementation pushed the change through the increment with a
factor g = 1 + (w − 1)·mean_T/mean_inc and produced per-hour factors up to 3.4 on small-increment hours; rejected for the
form above (factors 0.90–1.15). Backups `decomp/backup_pre_weekly_2026-10-31/`.
**Result:** annual means change ≤ 0.1 % (2019–23), f 0.5045 → 0.5051, eps0 3.065 → 3.069; T-lock 0.003; QA PASS 0.0010.
Rest-day ÷ workday morning ratio in the delivered field **0.938 → 0.818** (station, Sundays: 0.788). At CEA: all-days
daily r 0.598 → 0.600, held-out 2022–23 0.537 → 0.541, RMSE 8.62 → 8.58. Release port `scripts/weekly_cycle.py`
(embedded factors; T parity with the framework 1e-14). Rest-day nights +10 % and Saturday evenings +11 % are fitted
values, not explained (holiday-eve activity is a guess); quote the morning effect.
**Say:** "Sunday and holiday mornings in the map are now about a fifth cleaner than workday mornings, as at the station."

## F.168 — 🟢 a label correction fitted only on the Colombo BAM removes the low-cost label's seasonal and night distortion (2026-10-31, exploratory, rules fixed before the run)

Plan item 3a (`docs/improvement_plan_2026-10-31.md`). Script `scripts/reference_equivalent_label_test.py`, rules in its
docstring, committed `16afc2c` before the first run. PurpleAir 29677 vs the Colombo BAM (OpenAQ 7802, the F.162 gate's
choice), 17,618 paired hours, 37 months; every month predicted by a fit that never saw it (leave-one-month-out);
1,000 month-block resamples, 95 % intervals. Inputs cf_1 and hourly RH only (no hour-of-day term).

| candidate (out-of-fold daily) | level-free error E | swing ratio R2 | night − midday R3 |
|---|---|---|---|
| C0 production (Barkjohn, RH fixed at 80) | 0.094 [0.063, 0.130] | 2.25 [1.61, 3.14] | +0.22 [+0.16, +0.28] |
| **C1 linear: ref = 15.59 + 0.541 cf_1 − 0.155 RH** | **0.012 [0.009, 0.016]** | **1.06 [0.70, 1.21]** | **+0.03 [+0.00, +0.05]** |
| C2 log-log + RH, RH² | 0.014 [0.012, 0.017] | 1.02 [0.66, 1.17] | +0.01 [−0.02, +0.05] |

**Selected C1 (lowest E) → PASS** (swing not inflating; night interval within ±0.05). Coefficients above are the
all-months fit. Level was not scored (the anchor is re-levelled to β × satellite, F.132).
**Supporting only (CEA days seen before):** applied to the FECT raw records (QC fault mask; RH capped 98.9, missing RH
→ 80), F.163's measures vs the CEA station:

| unit | label | days | S1 Jun–Sep ÷ Nov–Mar | S3 swing ratio |
|---|---|---|---|---|
| Akurana | production | 281 | 0.62 [0.54, 0.69] | 1.36 [1.21, 1.67] |
| Akurana | **C1** | 281 | **0.79 [0.65, 0.89]** | **0.99 [0.88, 1.31]** |
| Hantana | production | 245 | 0.23 [0.16, 0.44] | 1.95 [1.32, 3.02] |
| Hantana | C1 | 245 | 0.36 [0.31, 0.61] | 1.44 [0.85, 1.78] |

(Day counts exceed F.163's because the raw QC'd records are used here, not the training frame's filtered label.)
**Reading.** The production label's distortion is mostly the fixed-RH term: with hourly RH and locally fitted
coefficients the Colombo swing and night biases vanish out of fold, and at Akurana the label's seasonal swing then
matches the reference station's. Hantana keeps part of its seasonal fall (ridge site; real site-to-station difference
cannot be separated, F.163).
**Consequence:** C1 is the candidate label for the registered rebuild (3b); no production change. Limits: one coastal
sensor and one reference. **The RH response is fitted on Colombo sensor RH 49–74 % (5th–95th percentile), while
Akurana's RH channel reads ≥ 99 % in 58 % of hours (saturated) and Hantana's in 13 %**, so at Kandy the RH term is an
extrapolation. Post-hoc sensitivity (descriptive, after the run): Akurana S3 1.00 [0.92, 1.24] with RH capped at 74,
0.97 [0.84, 1.26] with saturated hours dropped (126 days); Hantana S3 1.11 under both. The Kandy swing result does not
depend on the RH treatment, because at Akurana's humidities the correction acts mainly through its intercept
(+0.2 to +4 against the production line's −1.1), lifting clean days, the low-end crush F.162 named. **The 3b label
design must fix an RH rule for saturated channels before use** (candidate: cap at the Colombo fit range, 74).
Outputs `data/processed/experiments/reference_label_2026-10-31/result.json`.
**Say:** "Corrected with a reference monitor in Colombo, the low-cost sensors' seasonal swing matches the Kandy station's."

## F.169 — 🟢 V4 built on seen dates: the anchor retrained on the Colombo-corrected label, with no seasonal sharpening to FECT, matches the station's season and beats production and V3 (2026-10-31, exploratory, decides nothing)

Plan 3b, amendment A of the background-season pre-registration DRAFT. Script `scripts/build_v4_anchor_seen.py`
(choices in its docstring, committed `a63acab` before the run). Label F.168 C1 with the PurpleAir's own RH capped at 74
(19,241 of 19,475 training rows have sensor RH); production features and LightGBM settings; production final hour shape
and weekly factors; no month factor. **Parity gate passed:** the control arm reproduces production T (1e-15) and B
(1e-14) in every year. Scores: daily basin anchor at the CEA station, each series ÷ its window mean (the F.155 H1
metric), 95 % month-block intervals.

| window | days | squared error V0 / V3 / **V4** | V0 − V4 | V3 − V4 | monthly swing obs / V0 / V3 / V4 | daily r V0 / V3 / V4 |
|---|---|---|---|---|---|---|
| 2019-01 → 2021-06 (fit years of β, F.137) | 608 | 0.211 / 0.131 / **0.131** | +0.080 [+0.041, +0.123] | 0.000 [−0.017, +0.018] | 3.45 / 4.10 / 2.73 / **3.22** | 0.61 / 0.72 / **0.73** |
| 2022-10 → 2023-12 (seen, held out from β) | 250 | 0.193 / 0.125 / **0.109** | +0.084 [+0.033, +0.143] | +0.016 [+0.001, +0.030] | 1.84 / 3.50 / 1.90 / **1.95** | 0.54 / 0.64 / **0.69** |

Within-month anomaly r is unchanged (0.67–0.72 in all arms): V4 fixes the season, not the day-to-day. f per year
0.485–0.520 (control 0.491–0.525): the partition does not move.
**Reading.** Correcting the label at its cause gives the station's seasonal swing in both windows (V3 under-shoots it in
the fit years, 2.73 vs 3.45, because it flattens the increment's season by construction) and a lower error than V3 in
2022–23. **Limits:** every CEA day here has been seen (F.130–F.168); the label coefficients come from Colombo, never
from CEA, but the construction was chosen after F.152–F.163 had looked at these days. Only the registered prospective
window can confirm it. **Consequence:** V4 is the arm to freeze in amendment A (user decisions pending: RH rule,
co-primary status). No production change. Outputs `data/processed/experiments/v4_anchor_2026-10-31/`.
**Say:** "On days already examined, the anchor retrained on reference-corrected labels matches the station's seasonal
cycle; the prospective test is registered but not yet run."

## F.170 — 🔴 the shipped 2024–26 extension has lost its tail correction and interval widening (found 2026-10-31 by a parity gate)

Found by `scripts/build_v4_extension_seen.py`, which reruns the documented extension chain (gotcha #53) in a sandbox with
the production scripts. Its control arm reproduces the shipped driver stage exactly (B identical, 0.0) and the shipped
locked 2019–23 T after the weekly step exactly (0.0), but not the shipped 2024–26 T: the shipped files carry **neither
`extension_tail_correction --apply` nor `extension_interval_widening --apply`** (their jsons are dated 2026-08-10 and
2026-08-08; the driver tier has since been rebuilt from the current locked T).

| 2024–26 T | hours > 55 µg/m³ | p99 | mean 90 % interval width |
|---|---|---|---|
| locked 2019–23 (per year) | 29 | 47.4 | 23.3 |
| documented chain (sandbox) | 11–28 | 46–48 | 29–36 |
| **shipped** (2024 / 2025; also the 2026-10-12 backup) | **0** | 39–41 | **17–18** |

This is gotcha #76's defect returning silently: the tail correction and widening rewrite the driver tier's output, so
any later `kandy_driver_tier_build.py` run erases them unless both are re-applied, and nothing marks or checks it.
It was already present on 2026-10-12 (backup `backup_fect_diurnal_2026-10-12`). **Consequences:** the shipped
2024–26 field and webapp under-state episodes and intervals; F.165's and F.166's 2024–26 numbers (network timing,
interval check 1a) were computed on the un-corrected tier and should be re-run after the fix. **Not fixed yet**
(production change; user decision). Fix: rebuild the extension chain from the driver tier, and make the tail and
widening steps mark their output so `kandy_extension_fields.py` refuses an unmarked tier (gotcha #109 pattern).

**F.170 addendum — fixed (2026-11-01, user decision "Fix it now").** The documented chain was rerun in production from the
driver tier: `kandy_driver_tier_build --years 2024 2025 2026` → `extension_tail_correction --apply` →
`extension_interval_widening --apply` → `extension_network_timing` → `weekly_cycle_apply` → `build_additive_field_v2` →
`kandy_extension_fields --years 2024 2025 2026` → `build_additive_field_v3` → `webapp_export` → `webapp_a_static`. The
locked 2019–23 T and B were first restored to their pre-weekly state (`backup_pre_weekly_2026-10-31`), so every step ran
once and in order. **Parity:** locked 2019–23 T, B and v3 field identical to the pre-fix shipped files (max |Δ| 0.0);
2024–26 T (q05/q50/q95) and B identical to the sandbox control arm of F.171 (0.0). **Restored:** hours > 55 µg/m³
0 → 35 / 28 / 36 (2024 / 2025 / 2026-to-July; locked 29/yr), p99 41.1 → 48.8 (2024; locked 47.4), anchor interval width
17.9 → 29.4 (2024); annual means +0.25 µg/m³ (tail validation: corrected/truth mean 1.00, p99 1.01). Coherence cap
holds (0 hours). T-lock 0.000; v3 eps0 3.069; webapp QA **PASS 0.0011**. Backup of the pre-fix products
`decomp/backup_pre_ext_fix_2026-11-01/`. **Guards added (gotcha #118):** the tail step writes `tail_factor` and the
widening step `widen_k`; each refuses a second run; network timing and weekly refuse a tier lacking the earlier marks;
`kandy_extension_fields.py` refuses a T without all four marks (its default `--years` is now 2024–26).
**Re-run of the F.165/F.166 extension checks:** at the CEA station, 2024–26 daily r 0.729 → 0.728, RMSE 11.78 → 11.62,
level bias −39.2 → −38.4 %, within-month anomaly r 0.668 → 0.639; by year r 2024 0.734, 2025 0.687, 2026 0.744 — F.165's
conclusion stands. Interval (F.166 1a): 2024–26 hourly coverage 0.700 → **0.877**, all misses above (0.123), re-centred
0.928; JJA 0.639. **Side effect, recorded and not tuned:** the quantile-indexed tail factor also stretches the daily
cycle at the station, morning-peak/midday 1.84 → **2.14** (station 1.52 on the same 2024–26 hours),
night/midday 0.75 → 0.69 (station 0.74), shape r 0.973. Candidate follow-up: fit the tail factor by (month, hour) or
re-apply the CEA hour shape after it — needs its own spec. Locked 2019–23 numbers unaffected; cams_stacking (1d) and
1b scored only 2021–23 and are unaffected.

## F.171 — 🟡 V4 on the 2024–26 tier (seen dates): matches the station's season and beats the delivered construction, ties V3 (2026-10-31, exploratory, decides nothing)

`scripts/build_v4_extension_seen.py`: the documented extension chain (driver tier → tail → widening → network timing →
weekly) run on the V4 locked anchor (F.169) and on the production one (control), sandboxed. Gates reported, not
refused, after F.170 (deviation recorded in the script; committed `92266c9` and the two follow-up commits before any
V4 extension value was read). Daily basin T at CEA, F.169's metric:

| window | days / months | squared error V0 / V3 / V4 | V0 − V4 | V3 − V4 | swing station / V0 / V3 / V4 |
|---|---|---|---|---|---|
| 2024 | 58 / 3 | 0.065 / 0.067 / 0.073 | −0.008 [−0.056, +0.026] | −0.005 [−0.032, +0.015] | 1.58 / 1.67 / 1.40 / 1.35 |
| 2025-01 → 2026-10 | 145 / 11 | 0.110 / 0.053 / 0.060 | **+0.049 [+0.018, +0.092]** | −0.007 [−0.024, +0.003] | 2.25 / 3.33 / 1.87 / **2.20** |

Annual means V4 vs control: 15.43 / 14.33 / 16.10 vs 15.67 / 14.62 / 16.68 (the level is not scored). Within-month
anomaly r 0.67–0.69. **Reading:** on the extension the season fix holds against the delivered construction (V0) and V4
gives the station's swing most closely, but V3 and V4 are not separable on 145 days. 2024 has 3 months of CEA data and
says nothing. **Consequence for the registration:** the prospective window is scored on this tier, where V3 and V4
look alike; co-primary H1/H1b with Holm costs power on a near-tie. No production change. Outputs
`data/processed/experiments/v4_anchor_2026-10-31/{ext_control, ext_v4, extension_result.json}`.

## F.172 — 🔴 skeptical audit after the defence: the CEA "held-out" test was in-sample for the anchor; three code/data defects (2026-12-15)

Four independent read-only audits (`docs/skeptical_audit_2026-12-15.md`, S1–S9).
- **S1.** 3,763 Akurana training hours on 270 days lay inside the 250-day CEA held-out window. Refit without them, the
  within-month r falls from 0.76 to 0.42–0.45, below scaled CAMS (0.53). **F.139's "within-month better than CAMS" is
  retired.**
- **S2.** The FECT seasonal sharpening (`sharpen_T_diurnal.py:79-83`) took the monthly r at CEA from 0.46 (raw learner)
  to 0.03.
- **S3.** `build_dataset_v3_hourly.py:115` (`qc_flag == 0`) dropped 65 % of Akurana hours on an informational high-RH
  bit; fixed in code.
- **S4.** β, the CEA hour shape, k = 1.55 and the weekly factors were each adopted after their held-out error had been
  seen. No Kandy headline is registered.
- **S5.** The CEA record is internally coherent and its timing agrees with Akurana (r 0.85–0.92). Its level is not
  validated: a 2025 bulk upload, 463 PENDING zeros, and a step of 1.16–1.36 after the restart.
- **S6.** Bud1 = 2 was Kandy's budget, fixed before any result; there is no jump at two (see F.174).
- **S7.** f, B and P are constructions.
- **S9.** Training used the old 1,538/1,698 m sensor elevations; inference used the corrected 460 m.
Root causes: `docs/root_cause_and_v5_results_2026-12-15.md` Part 1.

## F.173 — 🟢 V5 corrected anchor, leave-one-year-out, no CEA in fitting: beats scaled CAMS at CEA over 2019–23, ties after the restart (2026-12-15, spec-first, not blind)

Spec `docs/spec_v5_corrected_rebuild_2026-12-15.md` (sha256 recorded before any score); script
`scripts/v5_corrected_rebuild.py` → `data/processed/experiments/v5_audit_2026-12-15/result.json`.

**Construction.**
- QC fix: 36,568 rows instead of 19,686.
- Label: Colombo-BAM correction with ERA5 RH, `14.07 + 0.542·cf_1 − 0.0986·RH`. At Colombo, leave-one-month-out:
  error 0.013 vs 0.092, swing ratio 1.05 vs 2.30.
- No seasonal, hour or weekly post-processing; one satellite-level constant; leave-one-year-out with a 14-day buffer.

**Results at CEA, 858 days, all out of sample.** r 0.65, within-month 0.63, monthly 0.77, swing 2.30 (observed 1.92).

**Paired level-free error, V5 minus scaled CAMS** (month-block 95 % intervals):
- all days: −0.046 [−0.080, −0.015], V5 better;
- 2019–21H1: −0.085 [−0.121, −0.052], V5 better;
- 2022-10→2023: +0.017 [−0.019, +0.050], tie.

V5 minus production: −0.076 [−0.124, −0.032]. With the production label the same pipeline ties CAMS (+0.046
[−0.010, +0.111]).

**Remaining defects:**
- night/midday 1.07 vs 0.77;
- hourly coverage 0.81 (daily 0.96);
- NBRO daily r 0.30 vs production 0.39;
- level bracket 15.5 (CEA-scaled) to 19.1 (satellite).

KOALA 2019 monthly r 0.87 (production 0.54).

**Not blind:** the audit that motivated the spec had already looked at CEA. Confirmation must be prospective. No
production change yet.

## F.174 — 🟡 station-count curve with the calibration arm fixed and training stations removed: one station −30 %, two −46 % (2026-12-15)

`scripts/ladder_v2_review_k_fix.py` → `modular/ladder_v2/review_kfix_full_*`; original arms reproduced exactly.
- **Recalibration done right:** +11.3 (k = 1) → +14.7 (k = 8). The old flat 11 % was right in size, but flat by
  construction.
- **Same-day reading without the two extra training stations:** k = 1 +29.5 [+18.4, +45.4], k = 2 +45.5, k = 8 +64.8.
- **Paired marginals:** +29.5, +9.2, +3.9, +2.7, +2.1, +1.3, +1.2, +1.5.
- **Supersedes** "one station −42 %", which counted three stations. Same-day ≫ recalibration holds at every k.

## F.175 — 🟡 V5 over three seeds, with intervals; out-of-time test a tie on 83 days; V5 frozen (2026-12-15, spec addendum A1)

- **Three seeds, 2019–23 vs CEA:**
  - V5 minus CAMS −0.048 [−0.081, −0.018]; every seed's interval excludes 0;
  - daily r 0.658 [0.579, 0.727] vs CAMS 0.518 [0.407, 0.606];
  - within-month r difference +0.03 to +0.17.
- **Out-of-time (train < 2023-12-18; CEA 2024-10 → 2025-08, 83 days):**
  - vs CAMS −0.018 [−0.041, +0.003], a tie, underpowered;
  - vs GEOS-CF −0.066 [−0.109, −0.028], better;
  - r 0.82 vs 0.66.
- **Nights remain too high:** 1.07–1.12 vs 0.75–0.77.
- **D1:** stored 2019/2024 grids carried the old 1,538 m elevation; rebuilt; immaterial to V5.
- **Freeze:** `experiments/v5_audit_2026-12-15/frozen/MANIFEST.json`. Draft prospective registration (2027-01 → 06) not
  lodged.
- **Inputs for 2027:**
  - GEOS-CF v1 ended; v2 starts 2025-08-04, so it must be bridged;
  - CAMS EAC4 lags 4–6 months.

## F.176 — 🟢 V5 beats its own prior and a linear MOS on the same labels and features (2026-12-15, addendum A2, spec first)

At CEA 2019–23, all 858 days, out of sample, each baseline levelled the same way:

| arm | daily r | within-month r | paired error, V5 minus arm |
|---|---|---|---|
| B0, prior alone (ρ·GEOS-CF + b) | 0.47 | 0.43 | −0.235 [−0.302, −0.172] |
| B1, ridge MOS | 0.54 | 0.47 | −0.054 [−0.074, −0.035] |
| V5 | 0.66 | 0.63 | — |

- The non-linear learner adds skill over a linear correction of the same inputs.
- The linear correction is about as good as raw CAMS (r 0.52).
- Script `scripts/v5_baselines_a2.py`; output `experiments/v5_audit_2026-12-15/a2/result_a2.json`.

## F.177 — 🟡 nights: hour calibration from the labels removes a third of the gap at no cost; the κ-Köhler label costs skill (2026-12-15, spec V6, written first)

- **Diagnosis (no CEA):**
  - the learner damps its labels' cycle (Akurana out-of-fold night/midday: label 0.92, model 1.00);
  - the linear label over-reads at RH > 90 % (Colombo ×1.06 to ×1.12);
  - all label forms read nights 6–9 % high against the Colombo BAM.

| arm | night/midday (CEA 0.77) | profile r | paired error vs V5 | verdict |
|---|---|---|---|---|
| V5 | 1.07 | 0.63 | — | — |
| **V6-H** (nested hour calibration) | **1.00** | **0.74** | −0.0003 [−0.0006, +0.0001] | passes both rules |
| V6-L (κ-Köhler label, κ = 0.016, implausible) | 0.98 | 0.75 | +0.007 [+0.001, +0.014] | fails skill |
| V6 (both; the registered primary) | 0.90 | 0.83 | +0.007 [+0.000, +0.013] | fails skill |

The gap left (1.00 vs 0.77) matches what the Kandy labels themselves show against the city-centre station: a site
difference. Freezing V6-H instead of V5 is the author's decision. Script `scripts/v6_nights.py`; output
`experiments/v5_audit_2026-12-15/v6/`.

## F.178 — 🔴 outside review: the V5 label reads 1.40× CEA; a trivial blend ties V5 after the restart; the restart step is in an independent sensor too (2026-12-15)

Independent reviewer; each claim recomputed here.
- **(a) Label level vs CEA:**
  - Akurana: V5 label 1.400× CEA on 268 days (old label 0.987×);
  - Hantana: 1.076× (old 0.558×);
  - the 14 µg/m³ Colombo intercept does not transfer, and part of V5's seasonal gain may be ratio compression.
- **(b) Zero-parameter blend:** geometric mean of mean-normalised CAMS and GEOS-CF, r 0.555. V5 minus blend:

  | window | paired error |
  |---|---|
  | all | −0.029 [−0.061, −0.002] |
  | pre-restart | −0.056 [−0.087, −0.029] |
  | post-restart | +0.019 [−0.005, +0.045] |

- **(c) Akurana/CEA is flat across the 2022 restart:** old label 0.951 → 0.996, V5 label 1.408 → 1.398. Only 60 days
  fall before the restart. The step seen against CAMS, GEOS-CF and VanD may be a real rise, not a CEA instrument change.
- **Also:**
  - the scored product is an Akurana emulator (lat/lon/elevation alias sensor_id);
  - `conformal_k` could silently return 0.5 (guard added).
- Review and alternatives: `docs/outside_review_and_alternatives_2026-12-15.md`.

**F.177 addendum (2026-12-15): V6-H frozen at the author's direction.**
- `frozen_v6h/MANIFEST.json`, sha256 `49cb9011…`.
- It reuses the V5 boosters and adds 24 hour factors (0.947 at 03 LT to 1.038 at 18 LT), fitted from the all-years
  out-of-fold FECT predictions with no CEA.
- Conformal k refitted: night 1.96, morning 1.65, day 1.70, evening 1.80.
- Script `scripts/v6h_freeze.py`.
- The prospective registration draft now names V6-H and discloses that it was chosen after scoring.

## F.179 — 🔴 fact-check and hostile review of every foundation (2026-12-15)

Four web fact-checkers and four hostile reviewers; load-bearing claims re-run here. Document
`docs/fact_check_and_hostile_review_2026-12-15.md`.

- **(a) Paper 1.** Using the k-station mean directly gives 22/44/63 % for k = 1/2/5, against 30/46/60. One station
  covers 71 % of days; covered-day gain is 51 % for one station. The free baseline's error is 0.94 of the daily spread.
  So the curve is mostly network representativeness plus coverage.
- **(b) Kandy.** Two thirds of the margin over CAMS is between months. Within months V5 ties the zero-parameter blend
  in every window (all days −0.007 [−0.018, +0.004]). V6-H's skill rule cannot fail.
- **(c) Label.** The Colombo "collocated" pair is ~2.9 km apart: OpenAQ 7802 and 8054 are the same BAM (r 0.961, 89 %
  identical values).
- **(d) Background.** B JJAS/DJF 0.42 vs station 0.82 with flat CO.
- **(e) Literature.**
  - Seneviratne 2017 concludes local biomass burning and resuspended soil dominate, not regional sources; the 14.1 %
    appears to be a cited Jakarta figure.
  - GHAP is not independent: it shares MAIAC, GEOS-CF, ERA5 and OpenAQ.
  - Priyankara 2021 gives KOALA 2019 as 34.48 vs our 24.5.
  - Terra ended 2026-12-01.
- **(f) V6-H freeze.** r1 did not implement the spec. r2 frozen (sha `13557c2f…`, DEVIATIONS D3); V5 dependency-sha
  drift recorded (D2).

## F.180 — 🔴 status fact-check: the CEA Kandy feed is silent, the embassy feed ended in 2025, and one registration is not public (2026-12-15)

Recorded in `docs/status_claims_inventory_2026-12-15.md`.

- **The prospective test's truth source is down.** The CEA Kandy feed has been silent since 2026-11-30, after an
  11-day gap in November.
- **The label's reference has no public data after 2025-02-26.** The US Embassy Colombo publishing stopped in March
  2025.
- **NBRO API:** 16 stations (not 19), none in Kandy. A WAQI-listed NBRO Kandy unit (nea8000041) is a new lead.
- **Satellite continuity:** Aqua is expected to shut down late 2026 / early 2027. VIIRS MAIAC exists (750 m).
- **GEOS-CF:** v2 lags about 2 days.
- **Our own records:**
  - OSF `g6hqb` is not public (401);
  - the Zenodo DOI exists (10.5281/zenodo.21901178);
  - INSAT-3DS has an operational AOD product.

## F.181 — 🟡 the station-count curve is the stations' own representativeness and uptime; the model adds ~0.5 point (2026-12-15, spec-first, exploratory)

Spec `docs/spec_p1_curve_decomposition_2026-12-15.md` (sha `01523074…`, commit 83b9c19, before scoring); script
`scripts/ladder_v2_p1_decomp.py` → `modular/ladder_v2/p1decomp_{percity.csv,summary.json}`. 86 cities, 21 splits, network-cluster bootstrap.

**Main result: the curve is the k-station mean read directly.** The null below uses the k stations' daily mean on
covered days and Bud0 otherwise, with no fitting at all.

| k | null (no fitting) | `raw_k` (F.174 curve) | raw − null | `day_k` (+2 training stations) | day − null |
|---|---|---|---|---|---|
| 1 | +26.8 [16.8, 41.7] | +29.5 | +0.53 [0.06, 1.02] | +42.1 | +7.8 [4.2, 12.7] |
| 2 | +42.3 | +45.5 | +0.58 [0.21, 1.18] | +53.3 | +4.5 [2.6, 6.2] |
| 8 | +64.3 | — | — | +60.9 | −0.65 [−1.22, −0.06] |

**Reading (fixed by the spec).** `day_k` beats the null by 7.8 points at k = 1. That gain comes from fitting on two
more stations, so it is the value of those stations, not of the model.

**Uptime.**
- On the days it reports, one station cuts error by **81 %** [71, 85]; its readings sit within 0.53 SD of the
  network mean.
- It reports on 77 % of days.
- 94 % of `day_1`'s error reduction falls on covered days. That is above the spec's 0.8 threshold, so uptime is not
  called material under the rule.
- The gap between 81 % and 29.5 % is the uncovered days, where nothing changes.

**By network:**

| network | cities | one-station null gain | coverage | r with network mean |
|---|---|---|---|---|
| CNEMC | 12 | 58 % | 0.99 | 0.97 |
| reference-only | 26 | 28 % | — | — |
| mixed | 48 | 19 % | 0.59 | — |

The curve's height is set by network type.

**De-duplication:** no duplicate station pairs in the panel.

**For Paper 1:** report the curve as "what k stations' own daily mean tells you about the network mean, times how
often they report". Do not present it as a model property.

## F.182 — literature errata and the registration redesign (2026-12-15)

**Thesis errata E10–E22** (`docs/thesis_errata_2026-12-15.md`):
- Seneviratne reversed; the 14.1 % figure is from Jakarta;
- the >50 % transboundary figure is not about Sri Lanka;
- "no burning season" is contradicted;
- the 389,000 commuters come from a 2015 survey;
- KOALA 24.5 vs 34.48;
- "collocated" is wrong;
- GHAP is not independent;
- "Lenschow-type";
- the WHO interim targets are 24-h values;
- GraPhy;
- κ is not hygroscopicity;
- night drainage;
- the CEA instrument is undocumented (**wrong, corrected 2026-12-25:** it is an Ecotech Spirant BAM, named in Shelton 2022 and Pushpawela 2023; see E22).

**Prospective registration draft r2:**
- primary endpoint is within-month error against the CAMS × GEOS-CF blend;
- cluster-t intervals over months;
- relative margin of 10 % of the blend's error;
- a 12-month window;
- a confirmatory diurnal endpoint D1 for V6-H, with Holm correction.

Expected values recomputed: V6-H − blend within-month, cluster-t:

| period | months | V6-H − blend |
|---|---|---|
| 2019–21 | 30 | −0.0125 [−0.028, +0.003] |
| post-restart | 11 | +0.0057 [−0.011, +0.022] |

Expected outcome: inconclusive. The author still chooses between (a) V6-H and (b) V5.

## F.183 — V6-H chosen for the 2027 test; scorer frozen (2026-12-16)

**Decision.** The author chose option (a): V6-H is the tested model.

**Scorer.** `scripts/prospective_2027_score.py` (sha `29948ac3…`). It covers truth rules, P1, D1 and Holm. It
refuses to score 2027 until `frozen_v6h/REGISTERED.json` exists.

**Parity on 2019–23** (`v5_audit_2026-12-15/prospective_2027_parity.json`):

| endpoint | 2019–21 | post-restart | 2019–23 |
|---|---|---|---|
| P1 | −0.0131 [−0.029, +0.003], non-inferior | +0.0076 [−0.011, +0.026], inconclusive | −0.0075, non-inferior |
| D1 | −0.0125 [−0.016, −0.009] | −0.0099 [−0.013, −0.007] | — |

D1 is in-sample for the choice of V6-H.

**Data note.** The stuck-reading rule removes 23 of 247 post-restart CEA days. This is a new quality observation on the
station record.

## F.184 — 🔴 hostile audit of the three contributions; scorer timestamp bug fixed; F.183 data note and F.181 uptime wording retracted (2026-12-16)

Reviews: `docs/audit_2026-12-16/` (three reports plus `BRIEFING_audit_and_redo_plan.md`).

**(a) Scorer bug.** The stuck-reading filter in `prospective_2027_score.py` deleted CEA stamps that sit a second off
the hour (1,190 of them). Fixed by flooring stamps to the hour first (sha `902ea637…`).
- There are **no stuck runs** in 2019–23, so the F.183 "23 of 247 stuck days" note is retracted.
- Parity, post-restart: P1 +0.0058 [−0.011, +0.023]; D1 −0.0105 [−0.014, −0.007].

**(b) Paper 1.**
- Bajgain et al. 2026 (ACS ES&T Air) pre-empts the estimand.
- Clusters are mis-labelled (country names and ISO codes mixed); country-weighted, the k = 1 gain is ~23 %.
- 96 near-identical-site pairs were missed by the dedup.
- The F.181 covered-day share is an identity, so its uptime wording is retracted.
- Against raw CAMS (an admissible sensorless baseline), one station gains +24 %.

**(c) Low-cost sensor daily cycle.**
- The "no published hour-split study" claim (I5) is false (Campmier 2023 AMT).
- Colombo sensor/BAM night/midday 1.24 [1.19, 1.28], ~2.9 km apart: mostly a midday deficit.
- CEA has 463 zero (PENDING) values at night; CEA night/midday is 0.73–0.77.

**(d) Kandy.**
- At least 45 variants were scored on the same CEA days, so the 2019–23 CEA record is spent as a confirmatory test.
- The label changes amplitude, not timing.
- The Akurana sensor read directly: daily r 0.83 on its 268 days.
- 21 % of hours are RH-clamped.

## F.185 — the 2027 model stays V6-H after verification (2026-12-17)

**Reviewer's claim, checked.** The reviewer argued for V6 on the grounds that it has the better within-month r. That
is false:

| window | V6 within-month r | V6-H within-month r |
|---|---|---|
| 2019–21 | 0.624 | 0.634 |
| all | 0.584 | 0.591 |

**Trade-off between the two arms.**
- **V6** has the larger night fix: night/midday 0.87 vs V6-H 0.96 (observed 0.77); D1 −0.021 vs −0.012.
- **V6 fails its own day-to-day guard:** upper bound 0.013, against a limit of 0.01.
- **The selection is post-hoc.** The spec has no rule for choosing among arms when V6 fails.

**Decision.** V6-H stays primary. The post-hoc selection is disclosed in the registration, and the 2027 prospective
data are the test. Details: `docs/audit_2026-12-16/BRIEFING_audit_and_redo_plan.md`.

## F.186 — Paper 1 redesigned after three hostile reviews (2026-12-17)

**The old estimand is retired:** k stations vs the held-out network mean, against Bud0.
- Bajgain et al. 2026 pre-empts it.
- Its target is circular.
- Its comparator is weak.
- Most headlines were produced by how the rungs were built: H4/H5 about 100 %; the "−42 %" used three stations.

**Verified by the lead:**
- All 12 CNEMC "fresh" cities of `ueyfr` had been ladder-scored in the 2026-08-18 pilot (`validation_ladder.csv`).
  Without them, the background-over-first-two margin halves, 24.6 → 11.5.
- Bud1 = 2 was Kandy's sensor count, fixed before any result. The data never showed a step at k = 2; the step there
  is smaller than the mean of its neighbours, −6.0 [−9.0, −3.3].
- The local data support only about 33 reference cities, or about 6–8 effective networks.

**New question:** what one reference monitor adds over the best free estimate (leave-one-network-out), for a city's
population-weighted daily PM2.5. The unit is the network, and confirmation is on held-out networks plus 2027.

The unlodged curve registration is withdrawn. Decision record: `docs/p1v2_DECISION_2026-12-17.md`; reviews in
`docs/audit_2026-12-16/p1_review_*.md`.

## F.187 — V6-H pre-lodging review: two fatal defects fixed (2026-12-17)

Review: `docs/audit_2026-12-16/review_v6h_2027_model.md`.

- **F1 (rounded hour factors in the manifest):** fixed by manifest r3, which reproduces the reference predictions
  exactly.
- **F2 (no "not scorable" outcome):** fixed by a scorer gate. Scorer sha 7f83d528; parity unchanged.
- **Majors M1–M8** remain open before lodging. M2, the GEOS-CF v1→v2 level shift, can flip D1 on its own.

### F.187 addendum — the remaining V6-H review defects fixed before lodging (r4, 2026-12-18)

All eight majors and the minors are fixed. The change log is `docs/audit_2026-12-16/v6h_prelodging_fixes_r4.md`, and
the prereg carries an "r4" section. No model component changed.

- **M2 — the GEOS-CF switch.** v2 is `NASA/GEOS-CF/v2/ana/tavg1hr`, band `PM25_RH35`. Its daily cycle is much flatter
  than v1's: night/midday 2.2 against 3.5.
  - A bridge was chosen by a cross-validation rule fixed before fitting: log v1 = a_h + 0.730 log v2, frozen sha
    8a4dcd3d.
  - On emulated v2 inputs, D1 is supported in 3 of 3 seeds with the bridge and 0 of 3 without it.
- **M1 — the minimum-data rule.** The rule is unchanged. The scorer now returns PENDING and NOT SCORABLE outcomes. If
  2027 coverage looks like 2024-10 → 2026-10, the probability of meeting the rule is about 0.35 by 2027-12 and about
  0.9 by 2028-06.
- **M3 — ended satellite streams** become NaN.
- **M4 — combined 2027 inputs:** D1 is supported in 3 of 3 seeds.
- **M8 — the phase check** excludes 47 live rows from 2025-09-03/04.
- **Parity.** The verdicts are unchanged. The m3 matched-hours fix moves P1: pre −0.0109, post +0.0055, all −0.0061.
- **Shas:** scorer e3527da2, predictor 66df8fe3, CEA pull script ceaa358d.

## F.188 — Paper 1 v2: three pre-freeze reviews adopted (2026-12-18)

Adopted before any PM2.5 was scored, as Amendment 3 (`docs/p1v2_plan/14_AMENDMENT_2026-12-18.md`).

The simulation found:
- the H2 sign test over-rejects at 0.06–0.11, so H2 is now tested against the SESOI;
- V_c is about 2× too large, so 30-day blocks are used;
- H4 power is 0.25 / 0.45 / 0.80 at 8 / 12 / 20 networks, so H4 is confirmatory only with ≥ 20;
- the H3 test runs 2–4× over size, so a cluster-t is used;
- moderator selection in Branch B gives 23–26 % false confirmations, so moderators are tested only on unseen networks.

On spent frames, the free-estimate review found:
- same-date leakage worth +3.4 % [0.7, 6.0] MSE, so F1 is trained time-blocked;
- a CAMS step of −0.41 [−0.51, −0.28] at 49R1 in China, now handled by the cycle rule;
- a silent failure on a missing input, now caught by the coverage assertion;
- a log target that beats linear by −0.187 [−0.304, −0.082], so it joins the F\* candidate set;
- F1 against raw CAMS at −0.06 [−0.24, +0.14], a coin flip.

The code review found:
- OpenAQ stamps mark the hour end, which shifted every local day by an hour;
- DST and +05:30 days were cut wrongly;
- mixed networks inside a city.

Under the plan's rules the panel is 59 cities in 19 networks, and India and Mexico drop out.

## F.189 — 🔴 the ConvCNP was worse than the plain mean of its own input stations (2026-12-25)

Post hoc check from the full audit (`docs/full_audit_2026-12-25.md`, script `scripts/audit_2026_12_25/convcnp.py`).
Nothing was retrained. In the leave-one-city-out test, 30 % of the held-out city's stations were given to the network as
same-hour input. Its stored predictions were compared with the mean of those same stations on the same rows.

| | v14, 3 cities | v15, 10 cities |
|---|---|---|
| r, network | 0.599 | 0.554 |
| r, mean of the input stations | **0.824** | **0.846** |
| RMSE, network | 17.2 | 23.9 |
| RMSE, mean of the input stations | **10.8** | **15.1** |
| r between stations in the same hour, network | 0.07 | 0.09 |

- **Where the network lost.** The mean has the higher r in 10 of 10 cities and the lower RMSE in 9 of 10. The exception
  is Chandigarh, 42.7 against 42.1, which had one input station.
- **What it did learn.** It beat its own reanalysis prior (r 0.45 in v15).
- **Spatial skill.** It had almost none, and that was its purpose.
- **Effect on earlier entries.** The v11 to v14 gains (mean r 0.43 to 0.60) are gains over a weak reference. Retiring the
  ConvCNP was right, for a stronger reason than the one recorded at the time (over-smoothing).
- **Limit.** The split into input and scored stations was recovered by matching values. The number of input stations agrees
  with the code's 30 % rule in every city.

## F.190 — 🔴 the Kandy ConvCNP maps were conditioned on placeholder observations (2026-12-25)

Read in the code, not measured. `scripts/kandy_zero_shot_inference.py` lines 275–276 (and the `_v15` script) set the PM2.5
residual to 0.0 at every grid point, and the same table is then passed to the network as **context**. The network was
therefore told, every hour, that every cell had been observed to equal the scaled GEOS-CF prior.

- The cross-city scores used real stations as context, so they never described the Kandy maps.
- The May comparison of the v15 and v16a Kandy patterns (road r −0.41 against +0.24) is not sound evidence about the
  choice of source cities.
- How much the maps would change is not known. They were never part of the delivered product.

## F.191 — 🔴 the PINN transfer result (R² 0.932 and 0.765) is not a validation (2026-12-25)

Read in the training code and logs of the April Medellín to Chiang Mai experiment.

- **Medellín, 0.932.** The "11-station holdout" is the same 11 stations and dates used in the training loss.
- **Chiang Mai, 0.765.** The score uses 3 stations. Their individual values are kept out of the pixel loss, but their daily
  mean is in the boundary loss.
- **Selection.** Both values belong to the best of 49 evaluations. Training ended at 0.22 and 0.49.
- **Size.** R² is computed on long-term station means, so it rests on 11 points and 3 points.

Consequence: "a positive result" and "transfer in the absence of target-city ground truth" are withdrawn. The values may be
quoted only as training diagnostics. Affected text: `README.md`, model reference X.1.1, Thesis B appendix (E23). Thesis A,
the submitted thesis, does not state them.

## F.192 — 🟡 V5 at the CEA station reproduced with separate code; the Akurana sensor read directly tracks it better day to day, gain in error not established (2026-12-25, corrected the same day)

`scripts/audit_2026_12_25/kandy.py`, from the raw CEA file and the stored series. Errors are level-free daily errors;
brackets are 95 % intervals. Exploratory: these days have been scored many times (at least 45 variants, counted from the project records).

| period | days | V5 r | V5 within-month r | CAMS r | V5 minus CAMS | V5 minus CAMS × GEOS-CF blend |
|---|---|---|---|---|---|---|
| 2019–2023 | 858 | 0.658 | 0.625 | 0.518 | −0.048 [−0.083, −0.018] | |
| to mid-2021 | 608 | 0.734 | 0.675 | 0.479 | −0.086 [−0.123, −0.055] | −0.055 [−0.086, −0.027] |
| from October 2022 | 250 | 0.537 | 0.534 | 0.569 | +0.015 [−0.020, +0.045] | +0.020 [−0.005, +0.050] |

- **The arithmetic of F.173, F.175 and F.178 holds.** Replacing the arithmetic mean by the geometric mean in the error changes no
  verdict.
- **The skill is not stable.** V5 beats the blend before mid-2021 and not after the restart. Whether the model or the
  station changed is unknown (F.164).
- **Direct sensor.** On the 258 days with every series, the Akurana sensor has r **0.84** with CEA, V5 0.51, CAMS 0.55 and
  the blend 0.54. On Hantana's 228 days the sensor has 0.53, V5 0.66 and CAMS 0.47.
- **Correction (2026-12-25, later the same day): the first text went too far.** It concluded that a Kandy product should read
  a good sensor directly. Intervals were not computed then. With a month bootstrap on the same stored series
  (`scripts/audit_2026_12_25/direct_ci.py`; exploratory, no new model):

  | sensor minus V5 | days, months | difference in daily r | difference in level-free daily error (negative = sensor better) |
  |---|---|---|---|
  | Akurana | 258, 15 | +0.33 [+0.22, +0.41] | −0.035 [−0.084, +0.027] |
  | Hantana | 228, 14 | −0.12 [−0.37, +0.05] | +0.334 [+0.171, +0.578] |

  Akurana follows the station better from day to day; a smaller error is **not established**, against V5, CAMS or the blend.
  Hantana is clearly worse in error. Two sensors are a case, not a rule, and 146 of the 258 Akurana days are from 2023.
  **Say:** *"one valley sensor followed the station more closely than the model trained on it; a second, on higher ground,
  did not."*
- **NBRO** (578 digitised days): V5 0.31, CAMS 0.38.
- **Night to midday,** with the audit's hour bands: V5 1.07, V6-H 1.00, station 0.80 (0.77 with the F.177 bands).

## F.193 — 🟡 one station against yesterday's network mean: about 10 %, not 30 % (2026-12-25)

`scripts/audit_2026_12_25/persist.py`. The stored per-city results reproduce F.174 (29.5, 45.5 and 64.8 % at 1, 2 and 8
stations against Bud0). A separate test on 67 OpenAQ cities used yesterday's mean of the withheld stations as the baseline,
and as the fallback on days when the station has no data.

- One station lowers RMSE by **10.0 % [3.6, 13.7]**, two by **18.1 % [9.2, 24.5]** (median over cities, city bootstrap).
- One station does worse than yesterday's mean in 19 of 67 cities.
- This baseline needs a network, so a city without monitors cannot use it. It shows how weak Bud0 was as a reference. It is
  not the comparator of Paper 1 version 2, which uses the best free estimate.

**Rule adopted from F.189 and F.193.** No method gets a second version until it has been scored, on the same rows, against
yesterday's value, the mean of its own inputs and the best free product.
