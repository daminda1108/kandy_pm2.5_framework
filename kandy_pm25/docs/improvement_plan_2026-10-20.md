# Raising the score of every module, ordered from easiest; and how the project should have started

*2026-10-20. Follows the external-panel review given in session (16 modules, overall 5.6/10 as a Kandy spatial
model, 7.5/10 as a methods contribution). Analysis plan only: no model change made, no number below is new except where
marked "read from file today".*

---

## 0. Two corrections to the review, from files read today

The review said two analyses were missing. Both partly exist.

| review claim | what is on disk (`data/processed/decomp/kandy_cea_reference_check.json`) | consequence |
|---|---|---|
| "No result shows the field beats climatology at CEA" | A **monthly-climatology benchmark** exists: r **0.37**, RMSE **8.02** (all 858 days, fitted in-sample on the observations). Delivered field: r **0.60**, RMSE **7.72** (all days); held-out 2022–23 r **0.54**, RMSE **8.62** (n 250). | The field clearly beats climatology on **correlation** but only marginally on **RMSE**, and the held-out RMSE (8.62) is *worse* than the all-days climatology RMSE (8.02), though on different samples. The test exists; it is **not paired, not held-out, and covers one baseline**. Item C1 below finishes it. |
| "Report β by year" | Per-year bias already computed. Delivered: 2019 **+2 %**, 2020 **+4 %**, 2021 **−11 %**, 2022 **−22 %** (n 66), 2023 **+9 %**. Satellite level: +27 / +28 / +10 / −3 / +36 %. | The satellite's own year-to-year error swings by about ±20 %. One β fixes the **mean** level, not the **annual** level. Per-year annual means should carry this as stated uncertainty (item D2). |

---

## 1. Plan, from easiest to hardest

Effort tiers: **T0** under 2 h, no compute · **T1** under a day, local · **T2** 2–5 days · **T3** weeks, or needs data or
other people. Within each tier, items are ordered by score gain per hour. "Done" says what makes the item finished.

### T0 — documentation, framing, governance (≈ 1–2 days in total)

| # | module | action | why the score rises | done when |
|---|---|---|---|---|
| P1 | Governance | **AI-use statement** drafted with the supervisor: what was AI-assisted (code, analysis, reference drafts), what the author did (design decisions, rewriting, verification). Check the University of Peradeniya and target-journal policies first. | Removes the largest integrity risk; most journals now require it. | Paragraph in the thesis front matter + a sentence in Paper 1's methods, approved by a supervisor. |
| P2 | Governance / Data | **CEA letter now**, on letterhead, to the DG, copying the DDG (Environmental Protection), listing the uses already made: level β, daily-cycle factors, interval width, public-repo derived files. Ask the R&D unit whether routine QA counts as "manipulation". | Turns a compliance exposure into documented good faith. | Scans sent to dg@ / chedus@ / randd@ / AQ@cea.lk; reply filed. |
| P3 | Governance | Until CEA authorises: mark CEA-calibrated results **"provisional, pending CEA authorisation"** in the thesis; move CEA-derived files out of the public repos (or push nothing new that contains them). | Same exposure, handled on the publication side. | grep of the three public repos finds no CEA-derived data file. |
| P4 | Documentation | Update `CONTEXT.md` to the post-F.137 state: delete "do not recalibrate to CEA", replace the 19.75… basin means with 13.6–16.8, remove the burden row, add F.137/F.138, bring it under 250 lines. | Removes the self-contradiction a reviewer finds in five minutes. | `wc -l` < 250; no statement contradicts the newest Current State block. |
| A1 | Scope | Reframe the deliverable everywhere (title, abstract, summary, README): *"a basin-scale hourly reconstruction, distributed onto a 1 km grid by a stated physical prior"*. Keep 1 km as the grid, not as the information content. | The single biggest over-claim, removed for free. | Abstract and summary say it; no sentence implies the 1 km structure is measured. |
| F1 | Spatial | Every map caption: *"spatial pattern assumed (emission × confinement prior), not tested"*. `A_transport`/WindNinja appears only under "scenarios". | Stops figures carrying unearned weight. | Caption lint: every map caption contains the phrase. |
| H1 | Validation | **Independence table** for every Kandy check: record, period, n, and status (independent / partly fitted / in-sample). CEA 2019–mid-2021 = fitted (β, daily cycle, k); CEA 2022-10→2023 = independent; FECT = in-sample; NBRO = independent but digitised; Attanayake = independent, LCS. | Answers the examiner's first question before it is asked; makes "three lines of evidence" honest. | Table in §3.2; the abstract says "one independent reference period" or equivalent. |
| E1 | Partition | Quote f as **"consistent with the measured 0.36–0.53"**; drop 0.505 from the abstract (keep it in the body as the decomposition value). | Removes false precision. | Abstract has no three-figure f. |
| I1 | Transfer | Demote the ten-city scorecard to "the method runs elsewhere"; say in one sentence why it cannot validate Kandy (valley/basin only, mostly China, no coastal, does not bracket Kandy). | Stops it being read as a third validation of Kandy. | Wording in §3.2 and the abstract. |
| K1 | Spatial curve | Wording: "no resolvable effect at these sample sizes (detection limits 0.35/0.51)", never "a handful of stations suffices". | Correct reading of an underpowered null. | grep for "handful" returns only the corrected sentence. |
| L1 | Web app | Banner: *"Level calibrated to one regulatory station; spatial pattern assumed; 2024–26 not supported by the station record."* Fix or document the `pack.json` provenance overwrite. | Public product says what the thesis says. | Banner live; QA gate re-run. |
| J1 | Paper 1 | Put the F.124 like-for-like correction in the abstract-level framing (the confirmed H4/H5 ordering was a construction artefact), not just in the supplement. | Disclosed prominently, the correction builds credibility; buried, it destroys it. | Abstract/intro sentence. |
| O1 | Thesis | **Freeze rule**: after T1 below, no new analysis enters the thesis unless it fixes an error. | Stops the 10-round churn. | Rule written in the thesis change log. |

### T1 — one-script analyses on data in hand (≈ 3–5 days in total)

| # | module | action | why | done when |
|---|---|---|---|---|
| C1 | Temporal | **Paired baseline tournament at CEA, held-out days only (2022-10→2023, n ≈ 250)**. Baselines: (a) day-of-year climatology fitted on 2019→mid-2021 CEA; (b) GEOS-CF scaled by β-equivalent fitted on the same window; (c) CAMS EAC4 scaled likewise; (d) FECT-Akurana daily where it reported (an upper reference); (e) the delivered field. Metrics per metric (never averaged, #74): r, RMSE, bias, and **paired daily squared-error difference vs each baseline, block-bootstrapped by week**. Repeat on monthly-anomaly (within-month) r. | Settles whether T(t) adds day-to-day skill beyond season and beyond a raw reanalysis. **This is the claim the whole temporal axis rests on.** | Table + one figure; outcome stated even if the field loses to (b) or (c). Pre-write the decision rule before running: "field must beat (a) and (b) on paired RMSE with the interval excluding zero, else the abstract says *comparable to a scaled reanalysis*". |
| D1 | Level | Remove 2024–26 from the scientific deliverable (keep it in the web app, labelled). | −40 % at CEA; the correction is not supported there. | Thesis and Paper 2 cover 2019–2023 only. |
| D2 | Level | Carry the per-year level error into the annual means: report each year's basin mean with the **spread of the satellite's annual error at CEA** (±20 %) as a stated range, and say β is a multi-year mean factor. Also: leave-one-year-out β (fit on four calibration-window years where data allow) to show β's own stability. | Per-year numbers stop looking more certain than they are. | Table of annual means with ranges. |
| G1 | UQ | Held-out CEA coverage **by season, by pollution decile, by hour block**. Add the sentence: "the interval is validated at the station cell only; away from it the spatial-prior error is unquantified." | Shows where the 87 % hides failure (probably episodes). | Table; the episode decile coverage stated plainly. |
| G2 | UQ | Spatial-prior sensitivity as an uncertainty term: rebuild the station-cell value and the basin exposure under κ ∈ {0, 0.15, 0.30} and a uniform P. Report the spread. | Puts a number on the part of uncertainty that is currently zero by construction. | Range quoted beside exposure. |
| F2 | Spatial | **Uniform-field comparison**: exposure, station-cell value and every headline number recomputed with P ≡ 1. Show how little changes. | Makes the honest point quantitatively: the pattern changes exposure by +6–9 % and nothing validated depends on it. | One table; the maps shown beside the uniform version once. |
| E2 | Background | Report the background's day-to-day skill vs regional towns **against GEOS-CF alone** (r 0.54 vs ?). If the construction adds nothing beyond GEOS-CF, say so and simplify the description. | Removes a component's implied contribution if it has none. | Paired comparison stated. |
| B1 | Data | **Hourly-RH Barkjohn rebuild for FECT** (the deferred K-f item): the CEA data now exists, so the deferral condition is met. Run once from the chain head (#109), report what moves (night ratio, f, diurnal). | The training label's humidity correction is the last unexamined data-quality choice. | Rebuild + parity diff; decision recorded either way. Only if it fixes an error does it enter the frozen thesis (O1). |
| M1 | Statistics | **Programme-level test register**: every test (registered/exploratory), outcome, date, and the count. State that only registered-and-confirmed results are claims. | Answers the forking-paths objection with the full denominator. | Generated table from `registrations.json` + an exploratory list. |

### T2 — needs another person, or several days (≈ 2–3 weeks elapsed, mostly waiting)

| # | module | action | why | done when |
|---|---|---|---|---|
| N1 | Reproducibility | A labmate or supervisor runs `THESIS_REPRODUCTION.md` on a clean machine, unassisted; log every failure. | Converts "author rerun" into independent reproduction. | Their log + fixes committed. |
| O2 | Thesis | **One end-to-end human read** by the author, then by one supervisor. Fix meaning errors only. | No gate checks meaning (F.108). | Read logged; change list closed. |
| J2 | Paper 1 | Author reads the curve registration, then lodges it; then runs the frozen pipeline once. | Moves the station-count curve from post hoc to confirmatory. | OSF id; scored once. |
| J3 | Paper 1 | Tropical arm: state as descriptive (5 fresh tropical cities, no power) and add the power calculation showing how many tropical reference cities would be needed. | Turns a weakness into a stated design requirement. | One paragraph + number. |
| B2 | Data | ⚫ **CLOSED 2026-10-26: the network does not exist (checked by the author).** ~~Internal request for the Peradeniya islandwide microsensor network~~ (same university; via the supervisors). Ask for Kandy-area node metadata and records 2019–2026. | The only free route to a second Kandy site and to any spatial check at all. | Request sent; data or a refusal on file. |
| H2 | Validation | If B2 delivers ≥ 3 Kandy nodes: collocate one with CEA (calibration), then score the **assumed pattern** at the rest — the first test of P ever. Pre-register the scoring rule first (write which data each arm sees and when, #104). | The only path to raising module F above "assumption". | Registration, then a single scored result. |

### T3 — needs new data, money or months (continuation programme)

| # | module | action | why |
|---|---|---|---|
| H3 | Validation | Signed CEA agreement → full 2019→2026-05 hourly record with met; re-split so a full calendar year is held out. | Restores an independent reference period of useful length. |
| F3 | Spatial | 3–5 low-cost sensors collocated with CEA for 30 days (EPA minimum), then placed along the floor–ridge gradient and across the core. Hypothesis-locked (the thesis continuation programme). | The test that can confirm or refute the map. Cheapest version: 3 PurpleAir-class units ≈ 1,000 USD before duty. |
| E3 | Partition | One rural/upwind background site (NBRO, or a sensor at a ridge-top school). | Measures B directly instead of constructing it. |
| K2 | Spatial curve | Revisit only if a tropical dense network becomes public. | Underpowered otherwise. |

---

## 2. Expected score trajectory (panel scale, /10)

| module | now | after T0 | after T1 | after T2 | after T3 | ceiling reason |
|---|---|---|---|---|---|---|
| A scope | 6 | 8 | 8 | 8 | 8 | detours already spent |
| B data | 5 | 6 | 6.5 | 7 | 8 | two LCS remain the training data |
| C temporal | 6 | 6 | 7–8 *or* 5 | 7–8 | 8 | depends on C1's outcome |
| D level | 6 | 6 | 7 | 7 | 8 | one station |
| E background, f | 6 | 6.5 | 7 | 7 | 8 | B constructed until E3 |
| F spatial | 3 | 5 | 6 | 6 (7 if H2) | 7–8 | needs measurements |
| G UQ | 5 | 5 | 7 | 7 | 8 | spatial term only after F3 |
| H validation | 5 | 6.5 | 7 | 7 (8 if H2) | 8 | one reference station |
| I transfer | 5 | 6 | 6 | 6 | 6 | panel cannot bracket Kandy |
| J ladder | 8 | 8.5 | 8.5 | 9 | 9 | tropical power |
| K spatial curve | 4 | 5 | 5 | 5 | 6 | data |
| L side products | 4 | 6 | 6 | 6 | 6 | demonstrations by design |
| M statistics | 7 | 7 | 8 | 8.5 | 8.5 | — |
| N reproducibility | 8 | 8 | 8 | 9 | 9 | — |
| O thesis | 6 | 7 | 7 | 8 | 8 | — |
| P governance | 5 | 8 | 8 | 8 | 9 | CEA agreement |
| **overall (Kandy model)** | **5.6** | **6.6** | **7.1** | **7.4** | **7.9** | |

T0 alone moves the overall score by a full point. Almost all of that is wording, disclosure and governance, not science.
**C1 is the one item whose outcome can lower a score**; run it with the decision rule written first.

---

## 3. In hindsight: how this project should have started (January 2026)

The objective was a within-city spatiotemporal PM2.5 model for Kandy. Knowing what we know now, the first six
weeks would have looked like this, before any model was built.

**Week 1–2: a feasibility audit, written down.**
1. **Data census for the target, not for the method.** Every PM2.5 record that has ever existed in Kandy: CEA AQMS
   (whose public `aq.cea.lk` endpoint existed all along), NBRO, FECT, KOALA/NIFS, Torrington BAM, published LCS
   studies, the university's own network. Instrument type, siting, period, access route. **Letters to CEA, NBRO and
   the Peradeniya network go out in week 1**, because access is the critical path and takes months.
2. **Identifiability before architecture.** Three numbers decide what is possible: the within-city spatial signal at
   the target resolution (literature: ±10 % at 1 km; the 300 m transect shows the signal is sub-grid); the number of
   independent sites (2); and the information needed to learn a spatial field (the spatial curve later measured this).
   Two sites cannot identify a spatial pattern. That conclusion took until June; it was available in January.
3. **Baselines first.** At whatever reference exists, score day-of-year climatology, raw CAMS/GEOS-CF scaled, and the
   van Donkelaar level. Every later model must beat these, paired and held-out. This would have caught the satellite
   level being 24 % high in February, not October.

**Week 3–4: split the objective into what the data can and cannot answer, and say so in the proposal.**
- **Aim 1 (answerable):** an hourly basin-scale reconstruction with calibrated uncertainty, validated against a
  held-out reference period.
- **Aim 2 (answerable, transferable):** what each additional observation is worth, measured across public dense
  networks — the value-of-information study, which became the strongest result, as a *planned* aim rather than a
  late discovery.
- **Aim 3 (a hypothesis, not a deliverable):** the within-city pattern, stated as a physically motivated prior with a
  pre-specified field test, and a costed sensor plan to run it.

**Week 5–6: design rules adopted on day one rather than learned as gotchas.**
- Pre-register each confirmatory test, and for every arm write **which data it sees and when** (the F.124 lesson).
- Pair within unit; cluster-bootstrap; multiple splits and seeds (#91, #97).
- One script owns each derived file; every build regenerates what it reads (#70, #90, #109).
- An AI-use log from the first session.
- A scope fence: no web app, forecast or second paper until Aim 1 and Aim 2 are validated.

**Then the build order:** simplest defensible model for Aim 1 (anchor + background; spatial pattern as a prior from the
start), validate against the baselines; run Aim 2 on public networks in parallel (it needs no Kandy data, so it fills
the months spent waiting for data access); deploy a small collocated sensor pilot for Aim 3 as soon as any money exists.

**What this would have saved:** the PINN arc (March–May), the ConvCNP cross-city arc (May), most of the five
background rebuilds, and the late level correction — roughly four to five months. **What it would not have changed:**
the final answer. The data could support a basin-scale reconstruction and a value-of-information study, and could not
support a measured within-city map. The project reached the right answer; it reached it by elimination instead of by
audit.
