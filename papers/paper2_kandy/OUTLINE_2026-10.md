# Paper 2 — Kandy reconstruction: outline (reference material, 2026-10-21)

> **Errata 2026-12-15:** literature and fact corrections E10–E22 in `kandy_pm25/docs/thesis_errata_2026-12-15.md` apply here (Seneviratne, 389,000, KOALA 24.5 vs 34.48, "collocated", GHAP, Lenschow, WHO 24-h targets).

> **Status:** reference outline written by Claude for the author. The author writes all prose. Nothing here is
> submission text. Every number carries a claim key (`kandy_pm25/data/processed/modular/claims.json`, generated
> 2026-10-21, 2,828 keys) or a ledger entry (`kandy_pm25/docs/model_reference/F_epistemic_ledger.md`); in the
> manuscript use `{{claim:key}}` tokens, never typed numbers.
> **Blocked:** cannot be submitted before the signed CEA R&D agreement (§5). Paper 1 goes first.
> **Note:** an empty skeleton `papers/paper2_kandy_field/` (manuscript/, references/) already exists from
> `papers/WORKFLOW.md`. This outline sits in `papers/paper2_kandy/` as instructed; the author may merge the two.

---

## 1. Candidate titles and target journals

**Titles (the evaluation leads; the map does not):**

1. *An hourly reconstruction of fine particulate matter in Kandy, Sri Lanka, 2019–2023, from free global data and
   two low-cost sensors, evaluated against the city's regulatory station*
2. *How far can free data take an hourly PM2.5 record for an unmonitored tropical valley city? A constrained
   background-plus-increment reconstruction for Kandy, Sri Lanka*
3. *Measurement report: Regional background and local increment of PM2.5 in Kandy, Sri Lanka, 2019–2023* (ACP
   format; only if the data-availability condition below can be met)

**Journals:**

| journal | fit | length rules | exploratory evaluation papers? | verified? |
|---|---|---|---|---|
| **Atmospheric Chemistry and Physics** (Copernicus, via EGUsphere; project's existing route for papers) | research article, or "Measurement report" | **no text length limit**; abstract **≤ 250 words**; 500-character short summary; figures ≤ 30 MB total | yes — research articles report "substantial new results"; evaluation of a reconstruction against a reference fits. A *Measurement report* requires the data to be **openly accessible with a DOI** — CEA data cannot be redistributed without the agreement, so title 3 needs CEA's explicit consent | **verified 2026-10-21** (acp submission + manuscript-types pages) |
| **Atmospheric Environment** (Elsevier) | regional PM2.5 assessment, model–observation evaluation | historically "nominally ~20 double-spaced pages incl. figures"; abstract ~250 words; Highlights + graphical abstract expected | yes, routinely publishes city-scale evaluations | **UNVERIFIED** — Elsevier guide returned 403; figures from secondary sources only. Check `elsevier.com/journals/atmospheric-environment/1352-2310/guide-for-authors` |
| **Air Quality, Atmosphere & Health** (Springer) | exposure/health framing; South-Asian city studies common | unknown | likely yes | **UNVERIFIED** — guidelines page sits behind a Springer login redirect |

**Recommendation:** ACP research article (no length pressure, open review suits an honest "about as good as
reanalysis" result, consistent with the project's existing EGUsphere route), with Atmospheric Environment as the
fallback. Draft to ~7,000 words regardless so either works.

---

## 2. The single claim

> *With only free global data and two low-cost sensors, plus a one-parameter level calibration to the city's
> regulatory station, a mass-conserving background-plus-increment decomposition gives Kandy an hourly PM2.5 record
> for 2019–2023 that matches the station's multi-year level, seasonal cycle and diurnal timing on held-out days.
> Day to day it does about as well as scaled reanalysis and adds no skill beyond the seasonal cycle. Its
> regional/local split falls inside the range measured at the station. Its interval is near-nominal on ordinary
> hours and too narrow in episodes and the south-west monsoon. Its 1 km pattern is a stated prior that the one
> station cannot test.*

Why this survives the four results:

- **F.139** — the claim says "about as well as scaled reanalysis" and "no skill beyond season", never "adds
  day-to-day skill". Within-month agreement (`ceabase.field.anom_r` 0.75 vs CAMS `ceabase.cams.anom_r` 0.53) may
  be reported as a descriptive difference. It is **not** the pre-written decision metric. The decision metric is
  the paired squared error `ceabase.vs_cams.*`.
- **F.140** — the interval failure (episodes, JJA) is part of the claim. So is "pattern adds nothing at the station".
- **F.142** — κ is not claimed as estimated. The night contrast of the map is reported as prior-dependent.
- **F.143** — the humidity label is a tested and rejected alternative. It is a robustness result, not an open
  weakness.

What the paper must **not** claim: a validated 1 km map; day-to-day skill over reanalysis; source apportionment (f
is a decomposition property); anything for 2024–26; a health burden number; "background is worth more than
stations" (F.124, Paper 1's ground).

---

## 3. Section-by-section plan (target ~7,000 words + supplement)

Thesis section numbers refer to `#writing/build/a/thesis.md` (frozen 2026-10-21). "Reuse" means the material and
its numbers carry over; the prose is rewritten by the author.

### 1. Introduction (~900 words)

**Purpose:** narrow from the global monitoring gap to one unmonitored-in-practice tropical valley city. State
what an hourly record is needed for, and what a reconstruction without a dense network can and cannot deliver.

Carries:
- The monitoring gap by latitude (context only; thesis Fig 1.1/1.3). Use a sentence and a citation, not a figure.
- Kandy setting: relief `kandy.relief_m` (850 m); population 98,828 MC residents and ~389,000 weekday commuters
  (CONTEXT §7, 2026-09-19 verification).
- The prior Kandy record and its limits: KOALA "about 24.5", a valley-floor point in 2019 only; NBRO; FECT; the
  Attanayake roadside survey. Thesis Table 1.1 (`T3_1`) is a supplement candidate.
- The gap: no published hourly multi-year Kandy record, and no method that separates regional background from
  local increment at that resolution with free data.
- **Must cite and position:** EGU26-9786 (competitor), Nirmani 2025, Attanayake 2025, Senarathna 2024.

Reuse: thesis §1.2.1–1.2.2, §1.3.1–1.3.2 (condensed). **Cut:** §1.1 (general argument; Paper 1 owns it),
§1.2.4 and the "monitoring priorities" framing (Paper 1), §1.3.3 ML survey (one paragraph at most).

### 2. Data (~700 words)

**Purpose:** list every stream and state, for each, whether it **builds** the field or **checks** it, and over
which dates. This is the referee's first question, so it is answered in a table up front.

Carries:
- Free streams: GEOS-CF, CAMS, ERA5/BLH, IMERG, van Donkelaar V6.GL02.04, VIIRS night lights, SRTM.
- FECT low-cost sensors (Akurana ~460 m, Hantana ~738 m; gotcha #49 — never "highland"). Correction to reference
  confirmed against CEA: −5 %, r 0.89 (F.131).
- CEA AAQMS Bogambara: `cea.days` 858 days, 2019–2023. **Calibration window 2019-01 → 2021-06**
  (`ceabeta.days` 608) feeds β, the daily cycle and the interval width. **Held-out window 2022-10-08 → 2023-08-03**
  (`ceasplit.days` 250 days, `ceasplit.months` 11). Gap 2021-07 → 2022-10. Timestamp convention: gotcha #106.
- Independent records: NBRO (digitised from Nirmani 2025, `nbrod.days` 578); the Attanayake survey.

Reuse: thesis Table 2.1 (`T4_1`) merged with Table 2.2 (`T2_indep`) → **Table 1**. §2.1.1–2.1.2.
**Cut:** §2.1.1's "deliberate constraint" argument beyond one sentence (it belongs to Paper 1's budget idea).

### 3. Method (~1,600 words)

**Purpose:** the decomposition, what it conserves, and which parts are fitted, fixed or assumed.

Carries:
- The equation `PM = B + max(T−B,0)·P + min(T−B,0) + ε(P−1)` and the T-lock: the basin mean equals T(t) exactly
  (F.129, `test_conservation.py`). Two guarantees and one enforced mechanism — never "four guaranteed properties".
- **T(t):** lag-free LightGBM on exogenous drivers, trained on FECT. Skill on FECT: hourly LOMO R² 0.33, daily r
  0.69, monthly r 0.89 (CONTEXT §7). Never 0.581. Re-anchored per year to van Donkelaar and scaled by
  **β = `ceabeta.beta` 0.80 [`ceabeta.lo` 0.70, `ceabeta.hi` 0.92]** (F.132). Seasonal swing sharpened to FECT;
  hour-of-day shape to CEA (F.137).
- **B(t):** rural-VanD floor × GEOS-CF daily shape, coherence-capped. The cap parameter `partition.f_min_parameter`
  (0.02) was chosen before f was known (F.43). Residual B > T hours `partition.residual_b_gt_t_pct` 0.19 %.
- **P = S_emit × M**, unit mean. Dispersion removed (F.128). `A_transport` is out of scope. κ =
  `config.kappa` 0.15 is a prior (F.142).
- The increment split (gotcha #57) and the ε floor. **Do not print an eps0 value** until it is reconciled:
  CONTEXT says 3.69, `decomp/additive_v3_eps.json` holds 3.065, and the webapp pack holds 2.907 (sibling viva-pack
  note).
- **Interval:** conformal quantiles widened ×`iw.k` 1.55, fitted on the calibration window (F.137).
- The comparison of an areal cell with a point instrument (thesis Fig 2.3 logic) — needed to read the level checks.

Reuse: thesis §2.2.1–2.2.7, §2.3.2; diagrams D2 (decomposition) and D1 (pipeline, with the ladder references
removed). **Supplement:** §2.2.5 assumptions, §2.2.8 excluded processes, model detail (thesis App. C).
**Cut:** §2.3.3–2.3.5 (budget-matched transfer and ladder → Paper 1), App. A in full.

### 4. Evaluation design (~500 words)

**Purpose:** say before any result which comparisons decide what, so the referee sees that the CEA held-out rule
was written first.

Carries:
- Pre-written tournament rule and spec commit `f12f018` (F.139). Baselines use the same calibration data:
  climatology, scaled GEOS-CF, scaled CAMS. Paired daily squared error, bootstrap over days.
- Controlled experiments, with the spec committed before scoring (`246a89a`): κ sweep (F.142) and humidity label
  (F.143).
- Which results are exploratory: F.139–F.143 are all exploratory (ledger flags). Say so.
- Areal-vs-point offset expectations (thesis §2.3.2).

Reuse: `theses/a/validation_design.md`, thesis §2.3.1.

### 5. Results I — the reconstructed field (~900 words)

**Purpose:** describe what the product is before testing it.

Carries:
- Basin annual means 2019–2023: **`kandy.mean_min` 13.6 – `kandy.mean_max` 16.8 µg/m³** (per year 15.76 / 15.24 /
  13.62 / 14.95 / 16.77, CONTEXT §2; per-year keys `partition.T_{y}`). At least 2.4× the WHO annual guideline
  across β's interval (`ceabeta.who_lo`). Each year carries roughly ±15 % (F.141).
- Seasonal cycle (`kandy.season_djf/mam/jja/son` 24.3/19.7/9.3/13.9) and diurnal phase (`kandy.phase_*`).
  ⚠ Regenerate `figdata/F_spatiotemporal.json` and confirm these are post-F.137 before use. The key
  `kandy.night_over_midday` (0.805) carries a **stale note** ("night above midday"); use the CEA-side keys instead.
- Partition: **f = `partition.f` 0.505** (cap choices 0.447–0.518; 48-h form `field.f_form_roll48` 0.565).
  Background 5-yr mean `partition.B_mean` 7.57. Quote f as "consistent with the measured 0.36–0.53, at the upper
  end".
- An episode (December 2022, `kandy.episode_mean` 41.3, `kandy.episode_peak` 66.3) — supplement only. Its interval
  behaviour is the weak case (F.140), so it should not headline.
- Exposure uplift +6 % (`exposure.uplift_pct`) only as an assumed-pattern quantity, or cut. κ range 5.2–6.5 %
  (`kap.k0.expo_uplift`, `kap.k45.expo_uplift`).

Reuse: thesis §3.1.1–3.1.4; Fig 3.1 (`F_field`), Fig 3.2 (`F_spatiotemporal`). **Cut:** health burden (withdrawn).

### 6. Results II — the regulatory station (~1,500 words; the core of the paper)

**Purpose:** every check against CEA, calibration window and held-out window always shown separately.

Carries:
1. **Where the level excess entered (F.131):** sensors right after correction; the satellite level was
   +23…+34 % high. Before β, held-out bias was `ceasplit.bias_sat` +24 % [−2, +50]. After β it is
   **`ceasplit.bias_re` −1 % [`.lo` −21, `.hi` +21]**. ⚠ CONTEXT §2 prints the upper bound as +20; the claims
   file says 21. Use the token. Single-year factors span `ceayear.factor_min` 0.74 – `ceayear.factor_max` 1.03
   (F.141).
2. **Daily agreement, held out (F.139):** r `ceabase.field.r` 0.54, within-month `ceabase.field.anom_r` 0.75, RMSE
   `ceabase.field.rmse` 8.62. Baselines: climatology 0.11 / 9.98; scaled GEOS-CF 0.44 / 8.87; **scaled CAMS 0.57 /
   7.61**. Paired squared error vs CAMS **`ceabase.vs_cams.mean` −16.3 [−34.4, +1.9]**; vs climatology +25.4
   [−6.1, +73.6] → by the pre-written rule, **no day-to-day skill beyond season**.
3. **Diurnal (F.130/F.137):** timing and morning peak match. Held-out night/midday is
   `cea.hourlyho.production.night_over_midday` 0.77 against the station's `cea.hourlyho.station.night_over_midday`
   0.69. Before F.137 it was `cea.hourlyho.before_f137.night_over_midday` 1.17. Say plainly that the daily cycle
   was refitted on the calibration window.
4. **Interval (F.136/F.137/F.140):** held-out hourly coverage `ceaiv.held.coverage` 87.1 % (below 4.5 / above
   8.4, two-sided). Above 35 µg/m³ it is `ceaiv.held.above35.coverage` 77.1 (n 628). JJA `ceaiv.held.JJA.coverage`
   71.1; midday `ceaiv.held.midday.coverage` 78.6; daily `ceaiv.held.daily.coverage` 95.2 (overstates, per the
   key note). Width: `ceaiv.held.width` 38.6 vs `iw.widened.held.width` 38.7 — pick one key.
5. **The assumed pattern at the station (F.140):** the cell sits `ceauni.lift_pct` 3.8 % above the basin mean.
   Paired advantage over a uniform field is `ceauni.held.adv.mean` −2.3 [−6.4, +1.1] → nothing detectable.
6. **Other Kandy records (supporting, brief):** NBRO daily r `nbrod.all.model_cell.r` 0.40 with month-climatology r
   `nbrod.climatology_r` 0.77, and annual `nbro.diff_pct_2021/2022` −26/−30 % (F.65/F.128). Leave-one-sensor-out
   daily r `loso.akurana.daily.pred.r` 0.52 / `loso.hantana.daily.pred.r` 0.62 (F.128). Attanayake
   `attan.diff_pct` −11 %.

Reuse: thesis §3.2.3 (`cea_reference.md`) and Tables 3.4 (`T3_cea`) and 3.5 (`T3_base`) → **Table 2**; §3.2.7
rewritten around CEA. Thesis Fig 3.6 is FECT in-sample and **must be replaced**. §3.2.2 (NBRO, LOSO) moves to
the supplement apart from one paragraph. **Cut:** Fig 3.4 (FECT cycles, in-sample; gotcha #68). Supplement only
if labelled in-sample.

### 7. Results III — the local fraction against measurements (~600 words)

**Purpose:** the decomposition's one physical quantity, checked two independent ways.

Carries (F.134):
- Urban excess over the cleanest regional IQAir town: **`lfs.e1min.f` 0.36 [0.25, 0.46]**, a lower bound. The
  median town gives `lfs.e1med.f` 0.20.
- CO-tracer intercept: **`lfs.e2.co_p5.f` 0.53 [0.48, 0.59]**; held out `lfs.e2.co_p5_heldout.f` 0.51.
- Model at the station cell: `lfs.model.e2_cell` 0.53. Decomposition f `partition.f` 0.505.
- Sensitivity: the humidity label would move f to `rhx.hourly.f` 0.540, and that label is rejected (F.143).
- Background day-to-day vs regional towns: anomaly r 0.54, all of it from GEOS-CF (F.136; ledger only, no key
  found — check before use).
- Chemistry consistency check (thesis App. D, Fig D.1) → supplement, labelled model-based.

Reuse: thesis §3.2.4, Table 3.6 (`T3_lf`) → **Table 3**; Fig C.1 (`F6_partition`, built by
`#writing/src/f_chapters.py`) → supplement.

### 8. Results IV — controlled experiments (~500 words)

**Purpose:** show the two obvious "why didn't you…" alternatives were run and what they did.

Carries:
- **κ (F.142):** κ ∈ [0, 0.45] leaves CEA r at `kap.k0.cea_r` = `kap.k45.cea_r` 0.54. Paired effect at κ 0 is
  `kap.k0.paired.mean` +0.9 [−0.2, +2.2]. The map's night contrast moves `kap.k0.night_contrast` 1.05 →
  `kap.k45.night_contrast` 1.25. The station cannot identify κ, so the map's contrast is a prior.
- **Hourly-RH label (F.143):** daily r `rhx.hourly.daily_r` 0.51 vs `rhx.const.daily_r` 0.54. Paired error
  `rhx.paired.mean` +10.8 [+6.8, +15.1] worse → production label kept.

Reuse: thesis §3.2.8 (`rh_scenario.md`), Table 3.8 (`T3_rh`) → supplement table; κ table new or supplement.

### 9. Discussion (~900 words)

**Purpose:** what the record is good for and where it stops.

- What it is: a basin-scale hourly record with a defensible multi-year level, correct seasonal and diurnal timing,
  and a measured-consistent split. Usable for climatology, diurnal exposure timing and regional-vs-local framing.
  Thesis Table 4.1 (use-by-part) is a good skeleton.
- What it is not: a day-to-day improvement over scaled CAMS; a tested 1 km map. The spatial ceiling across cities
  (ρ ≈ 0.2–0.28, F.56–F.61) and the 300 m transect (F.68) are mentioned in **one paragraph** with a citation to
  Paper 1/thesis, not re-argued.
- Why β costs the CEA check its independence for 2019–2021, and why 2022–23 still tests it. Only one station, with
  undocumented siting (W11).
- Ten-city transfer scorecard (F.9/F.55/F.56: seasonal r 0.943–0.996; diurnal regime-dependent) as context for
  generality → supplement figure (`F7_scorecard`). Kandy itself is not in the panel's regime bracket (CONTEXT §10).
- Comparison with EGU26-9786 and with reanalysis-only practice.

Reuse: thesis §3.5 (heavily cut), §3.2.5. **Cut:** §3.3 (spatial-limit chapter → Paper 1 / thesis only), §3.4
measurement priorities.

### 10. Conclusions and next tests (~400 words)

- Three or four numbered conclusions, mirroring §2's claim.
- The continuation programme as the falsification route: CEA full record; collocation over two monsoons; a
  distributed network; a rural background site (thesis §4.2, Table 4.2 `T5_cont`; proposal
  `kandy_pm25/docs/continuation_research_proposal_2026-10.md`). One paragraph, no power numbers.

**Supplement** (no length limit): data-stream detail; model detail (App. C); NBRO and LOSO; episode; chemistry;
f along its three axes; κ and RH tables; ten-city scorecard; Attanayake transect; reproducibility
(`THESIS_REPRODUCTION.md`, release repo, tests).

Word budget: 900 + 700 + 1,600 + 500 + 900 + 1,500 + 600 + 500 + 900 + 400 ≈ **8,500** — trim Method and
Discussion by ~1,500 to reach ~7,000.

---

## 4. Main figures and tables (8 items)

| # | item | content | source / builder | status |
|---|---|---|---|---|
| Fig 1 | Setting + decomposition | DEM domain, CEA/FECT/NBRO sites; schematic of B + increment | `#writing/thesis/diagrams/D11_valley.png`, `D2_decomposition.png` (`#writing/src/d_schematics.py`) | **adapt**: add the CEA site; combine panels |
| Fig 2 | The reconstructed field | 2023 annual mean, local increment, season × time-of-day panels | `F_field.png`, `F_spatiotemporal.png` ← `kandy_pm25/scripts/paper2026_figures_d.py` | reuse; regenerate post-F.137 and check figdata |
| Fig 3 | Field vs CEA, held out | (a) daily series with calibration and held-out windows shaded; (b) diurnal shape, station vs field vs pre-F.137 | **NEW** — from `kandy_cea_reference_check.json` outputs (`pull_cea_kandy_aqms.py` data); no CEA figure exists yet | new builder |
| Fig 4 | Baseline tournament | paired squared-error differences field − {climatology, GEOS-CF, CAMS} with bootstrap CIs; r and within-month r | **NEW** — from `kandy_cea_baseline_tournament.json` (`kandy_cea_baseline_tournament.py`) | new builder |
| Fig 5 | Interval by condition | held-out coverage by time of day, season, level (> 35), daily; below/above split | **NEW** — `kandy_cea_interval_check.json` + `kandy_cea_interval_by_level.json`; replaces FECT `F11_uncertainty.png` | new builder |
| Table 1 | Data streams and their role | stream · provenance · builds / checks · dates used | `t_tables.py` `T4_1` + `T2_indep` | merge |
| Table 2 | CEA results | level (pre/post β), daily r / within-month r / RMSE for field and three baselines, paired differences, diurnal ratios | `t_tables.py` `T3_cea` + `T3_base` | merge |
| Table 3 | Local fraction by route | E1 min/median, E2 CO/NO₂, model cell, decomposition f | `t_tables.py` `T3_lf` | reuse |

Supplement candidates: `F_episode`, `F_cycles` (labelled in-sample), `F7_scorecard`, `F6_chemistry`,
`F6_partition`, `F3_2_transect`, `T3_nbro`, `T3_rh`, `T3_2` (point records), κ table (new), `T3_1` literature.

---

## 5. Before submission

**Hard prerequisites**
1. **Signed CEA R&D agreement.** Letter on university letterhead to the DG (draft in
   `kandy_pm25/docs/governance_drafts_2026-10-20.md`). Disclose the uses already made: β, the daily cycle and the
   interval width. Clarify the "manipulation" clause. Cite CEA, and send outputs. Ask whether CEA consents to
   data-availability wording or a DOI'd derived dataset; ACP requires a data-availability statement.
2. **Paper 1 first** (CONTEXT, last line). Paper 2 cites it for the value-of-information and spatial-ceiling
   arguments rather than repeating them.
3. **FECT data permission** for publication (the follow-up of the letter sent 2026-08-12).
4. **Code/data availability:** the release repo `daminda1108/kandy_pm25_model` with a Zenodo DOI. Zenodo had not
   indexed at last check (CLAUDE.md deferred table).

**Gaps a referee will press, and what answers them**
- *"Why not just use scaled CAMS?"* — The tournament is **daily**. Add an **hourly** baseline (scaled CAMS +
  climatological diurnal shape from the same calibration window) to show what the hourly product adds, or concede
  it. Not yet run.
- *Only 250 held-out days at one station.* — The full CEA record under agreement gives more held-out months
  (2023-08 → 2023-12, if present). Pre-write the scoring before pulling it.
- *Does the interval include β's uncertainty?* — **check**. It is not clear from the claims whether the [0.70, 0.92]
  interval propagates. If it does not, say so or add it.
- *Station siting* — CEA site metadata (W11) is undocumented. Request it with the agreement.
- *Public endpoint vs official record* — confirm that the `aq.cea.lk` data match CEA's delivered files once
  received.
- *Housekeeping before tokenising:* reconcile eps0 (3.69 / 3.065 / 2.907); confirm `ceasplit.bias_re.hi` (21) vs
  CONTEXT (20); pick one interval-width key; regenerate `figdata/F_spatiotemporal.json`; fix the stale note on
  `kandy.night_over_midday`; find or add a claim key for the F.136 background anomaly r 0.54.
- Literature: EGU26-9786, Nirmani 2025, Attanayake 2025 (CLAUDE.md pending 0.5).

**Deliberately left out**
The information ladder and station-count curve (Paper 1). The spatial-null programme and spatial learning curve.
The sensor-campaign design. The forecast tier and webapp. The 2024–26 extension (−40 %, `ceasplit.ext_bias`).
Dispersion/`A_transport`. PINN, ConvCNP and v1/v3 history. Health burden (withdrawn). Registry counts. All
retired numbers in CONTEXT §8.

---

## 6. Structured abstract skeleton (placeholders only; ACP ≤ 250 words)

**Background:** [one sentence: hourly PM2.5 is unmeasured in most tropical cities; Kandy as a valley city with one
regulatory station] · **Methods:** [decomposition PM = B + increment; inputs: free global data + 2 low-cost
sensors; level scaled by β {{claim:ceabeta.beta}} fitted on CEA {{2019-01 → 2021-06}}; evaluation on
{{claim:ceasplit.days}} held-out days against climatology / GEOS-CF / CAMS, rule written first] · **Results:**
[basin means {{claim:kandy.mean_min}}–{{claim:kandy.mean_max}}; held-out level {{claim:ceasplit.bias_re}} %;
daily r {{claim:ceabase.field.r}} vs CAMS {{claim:ceabase.cams.r}}, paired error {{claim:ceabase.vs_cams.mean}} →
no skill beyond season; diurnal timing matches, night/midday {{claim:cea.hourlyho.production.night_over_midday}}
vs {{claim:cea.hourlyho.station.night_over_midday}}; f {{claim:partition.f}} within measured
{{claim:lfs.e1min.f}}–{{claim:lfs.e2.co_p5.f}}; interval {{claim:ceaiv.held.coverage}} % overall,
{{claim:ceaiv.held.above35.coverage}} % above 35, {{claim:ceaiv.held.JJA.coverage}} % in JJA; pattern adds
nothing at the station] · **Conclusions:** [what the record supports (level, cycles, split) and does not
(day-to-day over reanalysis, 1 km structure); the measurement that would test the map].
