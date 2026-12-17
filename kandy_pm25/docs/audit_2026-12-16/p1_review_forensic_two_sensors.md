# Forensic review: the "two sensors" coincidence and the statistics of the ladder programme (2026-12-17)

Hostile, read-only review. It covers where "two" came from and when, whether the design produced the published jumps,
the statistics across the whole ladder programme, what a redo must do, and how the OSF record constrains a redo.
It does not repeat `audit_1_station_worth.md` (comparators, prior art, collocation, region-sized "cities"). Where that
audit already settled a point, I cite it.

**Scripts** (not in the repo): `C:\Users\levi08\AppData\Local\Temp\claude\s\247379704668\scratchpad\p1_forensic\`
- `curve.py`: k-curve shape, kink test, training-station contamination, station-count dependence;
- `conf_fresh.py`: confirmation verdicts with and without the 12 non-fresh CNEMC cities;
- `fresh.py`: freshness scan.

**Inputs:** stored outputs under `data/processed/modular/{ladder_v2,fullnet,paper1_wp1,paper1_curve}/` and
`modular/validation_ladder.csv`.

**Evidence on timing:**
- git history (sparse: `docs/` is gitignored, and most ladder code first entered git in bulk commits on 2026-08-23,
  2026-09-06 and 2026-10-06);
- file modification times;
- `memory/SESLOG.md`;
- OSF timestamps quoted in the registration documents.

**Strength of the evidence:**
- Where only file times support a date, I say so. File times are weak evidence: anyone can change them. I found no sign
  they were changed.
- The first *verifiable* public timestamp of the rung sizes is OSF `g6hqb`, 2026-08-23 04:21 UTC.

---

## 0. Verdict in five lines

1. **"Two" was Kandy's number, fixed in advance, not chosen from results.** It traces to the June transfer
   pre-registration (two anchor stations in FECT's roles), the 2026-07-26 "two-sensor tier" decision and the
   2026-08-18 specification. The first ladder results that came after it did **not** favour two.
2. **There is no jump at two in any version of the data.** The "big jump" is the step from zero stations to *any*
   station. It appears at Bud1 only because Bud1 was defined as two. On 86 cities, the step at k = 2 is significantly
   *smaller* than the average of the steps at k = 1 and k = 3, in every arm (§2.1). The coincidence is a labelling
   artefact. It is not fabrication and not selection.
3. **But the headlines built on the ladder were largely produced by construction:**
   - H4/H5 ("background outranks the first two") are ~100 % construction;
   - "two same-day stations −59 %" used six stations;
   - "one station −42 %" used three;
   - H1–H3 were close to guaranteed by the rung definitions.
4. **The confirmation was less fresh than registered.**
   - All 12 CNEMC "fresh" confirmation cities (12/72) had already been **ladder-scored**, city by city, in the
     2026-08-18 pilot.
   - 14 of the 63 CNEMC cities in the *frozen* Paper 1 curve panel were too.
   - The used-city ledger (`paper1_wp1`) missed both because it never read `validation_ladder.csv`. **New finding.**
5. **What survives:**
   - same-day reading ≫ recalibration;
   - steeply diminishing returns in k;
   - coverage moderates the gain.

   Almost nothing about "background vs local", "first two" or a specific count survives.

---

## 1. Where "two" came from, and when

### 1.1 Dated timeline

Abbreviations in the table:
- **Evidence column:** "OSF" = verifiable public timestamp; "git" = commit timestamp; "mtime" = file modification time
  only; "log" = session-log narrative.
- **Before results?** Whether the definition preceded any result that could have motivated it.

| date (local +05:30 unless UTC) | event | evidence | before results? | Kandy the reason? | privileges two? |
|---|---|---|---|---|---|
| 2026-06-10 | Ten-city transfer pre-registration: "2 anchor stations per draw … serve exactly the FECT roles" (`transfer_validation_prereg_2026-06-10.md` §2) | doc only: not on OSF, not in git | yes (no ladder existed) | **yes**, explicitly | n/a |
| 2026-07-26 | A4 resolved as "Option 3 (two-sensor tier)". The assistant proposed a "tier ladder quantifying what two sensors buy". | log (SESLOG l.2495–2498) | yes | **yes** | the framing begins here |
| 2026-08-18 17:22 | `model_formulation_2026-08-18.md`: "`B1` two-sensor, + 2 elevation-gradient sensors" | mtime (never modified after) | yes | **yes** (Kandy's FECT pair) | n/a |
| 2026-08-18 ~18:08–18:44 | `src/modular/budgets.py`: `SENSOR_PAIR … # <= 2 local low-cost sensors (the Kandy budget)`; `BUD1` note "the deployed Kandy budget". Prereg v1 (`prereg_modular_validation_2026-08-18.md`) table: Bud1 + 2, Bud2 + 6; prior "Bud0→Bud1 largest". | mtime; the pilot script imports `budgets`. budgets.py first in git **2026-08-23** (c18951a); prereg v1 first in git 2026-08-22 (c4bb839); **never on OSF** ("OSF status: not registered") | yes, by mtime | **yes** | n/a |
| 2026-08-18 20:07 | **CNEMC pilot**: `modular_validation.py` (never committed), `roles = {"bud1": pool[:2], "bud2": pool[:6], …}`; 39 cities → `validation_ladder.csv` (F.50) | mtime | first results | — | **no**: Bud1 +2.9 %, Bud2 0.0 %, background 43.6 %. The prior that Bud1 would dominate was refuted. |
| 2026-08-19 | 47-city OpenAQ+CNEMC ladder (F.51): "+2 stations 16–38 %" | log, ledger | — | — | the headline wording "first two" is born |
| 2026-08-23 04:21 UTC | **OSF `g6hqb`** (re-validation): Bud1 "+2 local stations", Bud2 "+6 more local stations" | **OSF** | **after** F.50/F.51 (results already seen) | inherited | Spec–code mismatch: the code adds **4**, not 6 (`pool[:6]` includes the first two) |
| 2026-08-23 | F.84/F.85: Bud0 under-powered; first-two gain 25.6 → 17.9 % | ledger | — | — | "first two buy 17.8 %" enters the thesis |
| 2026-09-06 09:52 | **F.102** (commit `a3ffa94`): the user asks; "two was Kandy's number … saturation at ONE". "Three to eight" corrected to "three to six" in 9 places. | git | post hoc | disclosed for the first time | the sweep shows **no** advantage of 2 (17.02 → 17.85, +0.01 pp paired) |
| 2026-09-25/27 | F.115/F.116 ladder v2. Rung slices **kept** at `pool[:2]`/`pool[:6]` for v1 parity; frozen `ba0da66`. H5 (exceedance ordering) added *after* the discovery secondaries showed it. | git, ledger | rungs: before v2 scoring; H5: after discovery | inherited | registered H1 "first one or two"; H4/H5 compare "background" with "first two" |
| 2026-09-28 04:24 UTC | **OSF `ueyfr`** confirmation: H1–H5, M1, no multiplicity correction | **OSF** | before confirmation PM2.5 (OpenAQ). CNEMC was on disk: see §3.1. | — | H4 "background − first two" +24.6 → "background outranks the first two stations" |
| 2026-09-28 → 10-04 | `b379r`, `jea58`, `mhgna` on the **same** 72 confirmation cities | OSF | — | — | all repeat the first-two framing |
| 2026-10-06 | **F.124** (exploratory): like for like, background − first two −0.22 [−0.60, +0.04]. "Two same-day stations of any kind ~58 %". Station curve "one station +42.1 %". | git `99d1513`, `ca27722` | post hoc | — | the 58.8 % arm uses **2 read + 4 fitting stations**. The k-curve uses **k read + 2 fitting stations**. |
| 2026-10-15 | **F.138**: curve registration DRAFT on the `day_k` estimator (H1 +42.1; **H2 = "a second station adds"**; H4 = day2 − cal2). Panel frozen. | git `c84e5bf` | before fresh scoring, after discovery | — | **yes**: two of four primary endpoints are k = 2-specific |
| 2026-10-21 | Thesis frozen with "one station −42.1 %, two −53.3 %, recalibration 11.0 % flat" | thesis | — | — | later erratum E5 |
| 2026-12 (defence) | Examiner flags the coincidence | — | — | — | — |
| 2026-12-15 | **F.174**: `cal_k` regressed `pool[-2:]`, so it was flat by construction. `day_k` counted k + 2 stations. Corrected: one −29.5 %, two −45.5 %. Paper draft gains the Kandy disclosure (`f1bc6f3`). | git | post hoc | disclosed in the paper | no step at two |
| 2026-12-15/16 | F.181 (spec-first, exploratory) decomposition; F.184 hostile audit | git | spec before scoring | — | — |

### 1.2 Answers

**Set before or after results?**
- The *number* two was set before any ladder result: transfer prereg June; tier decision 2026-07-26; specification and
  code 2026-08-18 before the pilot ran that evening.
- The only verifiable public timestamp (`g6hqb`) comes *after* F.50/F.51 had been seen.
- Those results argued *against* two being special. Bud1 was a small step, and the registered prior that it would
  dominate was refuted. Nothing suggests two was picked because it looked good.
- The draft's sentence "fixed in code (`budgets.py`) before any panel result was computed" is supported only by file
  times and the session log, not by git or OSF. It should say so.

**Was Kandy's configuration the reason?** Yes, in so many words (`budgets.py:29`, `:232`). The disclosure was late:
- thesis Appendix A after F.102 (2026-09-06);
- Paper 1 only on 2026-12-15.

From 2026-08-19 to 2026-09-06 the thesis described "the first two sensors buy 17.8 %" as though two were measured.

**Did results or narrative privilege two over other k?**
- **The data never did.** F.102, the F.116 addendum, F.124/`review_k`, F.174 and §2.1 below all show a concave curve
  with no step at two.
- **The narrative did, systematically:**
  - H1 "first two" and H4/H5 "background vs first two" in four OSF registrations;
  - F.124 matched its like-for-like arms to *two* stations to mirror the registered rung;
  - the draft curve registration made two of four primary endpoints k = 2-specific (H2, H4);
  - the abstract (`00_front/title_abstract.md:17–22`) leads with "the first two local stations" and "two stations read
    on the same day".

  This is what made the coincidence look like a finding.

**The shift to "one station −42 %" and then −30 %:**
- Both were post hoc and exploratory.
- −42 % (`review_k`, 2026-10-06) was not a selection of k. It was an estimator defect: two training stations
  (`pool[-2:]`) entered every arm.
- It propagated into:
  - the frozen thesis;
  - the draft registration's expected values and its power calculation (`paper1_wp2`);
  - its parity gate (`ladder_v2_curve_confirm.py --parity` *requires* the `day_k` values).
- −30 % (`kfix`, 2026-12-15) removes them.

**A second Kandy-shaped choice in the same family (S6 of `skeptical_audit_2026-12-15.md`):**
- the ten-city scorecard's anchor pair is the elevation extremes, not the five registered random draws;
- the panel grew 4 → 10 after locking.

This is not part of Paper 1 but belongs to the same pattern: designs shaped around Kandy's two sensors.

---

## 2. Did the design create the jump?

### 2.1 The k-curve: is there anything at two?

`curve.py`, 86 full-network cities (`review_kfix_full_percity.csv`), paired within city, city bootstrap.
Arms:
- `raw` = k stations read on the day, with no extra stations;
- `rcal` = recalibration on the k stations;
- `cal` = old recalibration on `pool[-2:]`;
- `day` = k read + 2 fitting stations.

| arm | median curve k = 1…8 (%) | paired step k−1 → k | step₂ − mean(step₁, step₃) |
|---|---|---|---|
| raw (correct) | 29.5 45.5 52.1 57.0 59.8 62.7 62.9 64.8 | +29.5 +9.2 +3.9 +2.7 +2.2 +1.3 +1.2 +1.5 | **−6.0 [−9.0, −3.3]** |
| rcal (correct) | 11.3 11.1 13.9 14.3 13.2 14.8 15.1 14.7 | +11.3 +0.7 +0.7 +0.2 … | −6.6 [−9.5, −3.4] |
| cal (defective) | 10.7 11.0 11.5 11.2 11.5 11.4 11.5 11.5 | +10.7 +0.1 0 0 … | −5.6 [−9.8, −3.2] |
| day (defective, k + 2) | 42.1 53.3 55.8 56.9 58.4 59.3 60.2 60.9 | +42.1 +4.5 +2.6 … | −18.0 [−21.8, −12.9] |

- In 79 % of cities the second station adds less than the first (raw).
- No arm has a positive kink at two. The curve is the familiar averaging curve, gain ≈ 1 − c_k(1 − ρ_k²)
  (F.181; audit 1 D3).
- Under the registered calibration construction the curve is flat for k ≥ 1. So *any* Bud1 size would have shown the
  same ~11 % "jump", and *any* Bud2 size the same ~0 % "step".

**The examiner's "jump at two" is the jump from 0 to ≥ 1 station, labelled with Kandy's count.**

### 2.2 How much of each published headline is construction

| headline (where it appeared) | what was actually computed | construction-free comparator | share produced by construction |
|---|---|---|---|
| **H4: background − first two +24.6 [4.1, 47.8]** (ueyfr, paper §3.1, thesis) | first two used only to fit `a + b·Bud0`; "background" = same-day P10 of **all remaining** stations (`pool[6:]`, 1 to ~21 stations) | same use, same count: −0.22 [−0.60, +0.04] (union); confirmation-only −0.15 | **≈ 100 %** (24.6 → −0.2). Full networks, all-outer vs two: +2.48 [1.14, 3.72], i.e. ≈ 90 % construction, ≈ 10 % count (F.124 L2). |
| **H5: same, exceedance +59.3** | same asymmetry | −0.11 [−2.49, 0.00] | ≈ 100 % |
| **H1: first two +8.5 % [3.1, 25.1]** | affine recalibration of a leave-one-city-out model to the city's own level/scale | cal1 10.7 ≈ cal2 11.0 ≈ cal8 11.5; rcal1 11.3 | Effect is real, but it is "Bud0 is mis-levelled per city", **independent of two**. ~0 % of it is attributable to the second station. A cross-fitted affine recalibration alone gives +10.6 % (audit 1). |
| **H2: stations 3–6 add < 1 point, +0.22** | a two-parameter map already pinned by two stations | — | **close to guaranteed** (F.124 says so). v1's 0.0 % was additionally floored by in-sample shrinkage with w ∈ [0, 1] (w_Bud2 median 0.05, zero in 17/39 pilot cities). |
| **H3: background > 0, +41.1** | same-day reading of ≥ 1 station vs no same-day reading | any same-day pair ≈ +57–59 % | guaranteed in sign (any same-day information helps). Magnitude is "same-day use", not "background". |
| **"Two stations read on the same day −59 % [45, 69]"** (abstract l.21–22, F.124) | 2 stations read + 4 fitting stations (`pool[2:6]`) over the scored period | raw2 (no fitting stations) 45.5 [32.9, 59.6] on the 86 full-network cities | ≈ 13 points (≈ 22 %) from the four extra stations, with a frame difference (100 registered-union vs 86 full cities). Paired on the same cities, two fitting stations alone add +2.5 [0.8, 4.3] at k = 2. |
| **"One station −42.1 %"** (thesis, draft registration H1, power, parity) | 1 read + 2 fitting stations | raw1 29.5 [18.4, 45.4] | paired +8.1 [5.3, 11.6]; difference of medians 12.6 points (**≈ 30 %**) |
| **"Recalibration ≈ 11 % flat for every k"** | `cal_k` regressed `pool[-2:]`; the k stations only chose days | rcal 11.3 → 14.7 | flat **by construction**; the true curve rises ~3 points |
| **"Saturation at ONE station"** (F.102, v1) | shrinkage weight chosen on the scoring target, truncated at 0 | crossfit: second station +0.93 (F.116), raw +9.2 | retired correctly; it was in-sample truncation |
| **F.181 "representativeness × uptime"** | covered-day share = 1.000 by construction | — | identity (audit 1 D3; retracted F.184) |
| **raw_k vs the k stations' own mean (null)** | — | raw1 − null1 +0.53 [0.06, 1.02] | the model contributes ~0.5 point. The "station-count curve" is the stations' coherence with their own network. |

### 2.3 Other design levers

**Held-out third as the target.**
- The target is the mean of ⌊n/3⌋ random stations *of the same network*. The k stations come from that same network.
- The estimand is therefore network self-consistency (r 0.925 with the target), not the city's true exposure.
- Collocated twins (96 pairs < 100 m) can straddle predictor and target (audit 1 D2, D5).
- This inflates every same-day arm. It inflates the calibration arms much less.
- So it also widens the same-day vs calibration gap.

**15+ station requirement.**
- `review_k`/`kfix` need `pool ≥ KMAX + 2 = 10` after holding out max(3, ⌊n/3⌋). That means n ≥ 15; the manifest gives
  14–40 stations after cleaning, median 24.
- The registered ladder needs ≥ 10.
- I find no dependence of the gain on network size: Spearman raw1 vs stations +0.08 (n = 74), raw2 +0.10, day1 −0.03.
  So the threshold did not bias the magnitude in this range.
- But it makes every estimate conditional on a dense network. Kandy has one regulatory station and two low-cost
  sensors, so the curve cannot be transferred to it (audit 1 D7).
- KMAX = 8 was an arbitrary choice, and it alone set the threshold.

**Shrinkage weights.**
- v1 (pilot, F.51, F.85, g6hqb, F.102) chose w by cross-validation *on the held-out target* with w ∈ [0, 1].
- This guarantees P2 monotonicity and floors every rung at ≈ 0, biasing step gains upward when the true effect is ≤ 0.
- v2 cross-fits w from other cities (no target leakage; verified in audit 1 D9).

**Fitting over the scored period.**
- In the reconstruction arm, coefficients are fitted over the scored days: in-sample in time, out of sample in
  stations.
- Prospective numbers are smaller (first two 6.5 vs 8.5 in ueyfr; F.125 prospective +4.8 [−2.8, +25.8]).

---

## 3. Statistics across the programme

### 3.1 How fresh were the "fresh" cities? (new findings)

**Confirmation (`ueyfr`, 72 scored).**
- **All 12 CNEMC confirmation cities were ladder-scored on 2026-08-18** (`validation_ladder.csv`: city051, 073, 074,
  088, 091, 155, 158, 186, 265, 286, 309, 327). That scoring computed Bud0→Bud3 RMSE per city on held-out stations.
- The registration's disclosure says only that their hourly data were "on disk … as part of a 199-city archive
  census". The rule "CNEMC cities not in discovery" defined discovery as the 47-city panel and silently excluded the
  39-city pilot.
- These 12 carry the most extreme effects: H4 +63.9 [60.4, 67.7], background +68.8.

Effect of dropping them (`conf_fresh.py`, two-level cluster bootstrap):

| endpoint | 72 cities | 60 cities, truly fresh |
|---|---|---|
| H1 | +8.5 [3.0, 25.1] | +12.3 [2.9, 27.2] |
| H2 | +0.22 [0.12, 0.50] | +0.32 [0.17, 0.53] |
| H3 | +41.1 [25.1, 62.8] | +37.4 [24.4, 44.7] |
| H4 | +24.6 [3.9, 44.5] | +11.5 [1.4, 31.0] |
| H5 | +59.3 [34.7, 67.6] | +56.7 [29.7, 67.6] |

The verdicts survive in sign. H4's size halves, and H4 is a construction artefact anyway (§2.2).

**Paper 1 curve panel (frozen 2026-10-15, `paper1_curve/fresh_panel_ref.csv`, 93 reference-grade cities).**
- **14 of its 63 CNEMC cities were ladder-scored in the same pilot**: city019, 030, **038** (the named V1 violation of
  F.50), 047, 058, 067, 084, 132, 172, 194, 202, 328, 329, 344.
- `paper1_wp1_ledger.py` reads `panel_census.csv` only as metadata and never scans `validation_ladder.csv`. It
  classes them A2 ("retrieved only") and reports `nearest_used_km` 82–866 km.
- In addition, all 63 had their PM2.5 mean, P90 and a between-station "spatial_signal" computed in the census. The last
  is a direct correlate of representativeness, the quantity the curve measures.
- **The freshness rule failed for 15 % of the frozen panel.** The panel must be rebuilt before any lodging.

**Reuse after confirmation.** `b379r`, `jea58` and `mhgna` re-scored the same 72 cities after `ueyfr` had been
scored. The "Bud0 → union LOCO" training also used them. These analyses are robustness checks on one sample, not
independent replications. Their 4 + 5 + 14 "held" verdicts must not be added to `ueyfr`'s as separate evidence.
F.124, F.174 and F.181 re-used the union (86–118 cities). After 2026-09-28 there was **no unanalysed dense-network
city in the programme's own data**, other than the frozen panel, which is itself partly contaminated.

### 3.2 Registrations, multiplicity, forking paths

**Registrations:**
- 17 OSF registrations (`#writing/registrations.json`); 8 bear on the ladder: nxqgb, g6hqb, bkpyr, z89kt, ueyfr,
  b379r, jea58, mhgna.
- None applies a multiplicity correction: "no multiplicity correction is applied" — ueyfr (5 + M1), b379r (7),
  jea58 (18).
- The draft curve registration is the first to use Holm.

**Scored variants on overlapping cities:**
- ≥ 41 distinct ladder output families in `ladder_v2/`;
- ~30 ladder-type outputs at `modular/` top level (GHAP/MAIAC, BLH/no-BLH, 4 learners, 3 losses, order variants,
  precipitation, Colombo donor, independent background, pair order, seeds, splits);
- most on the 47 discovery cities, which F.116 itself calls "analysed many times".

**Hypotheses formed from data:**
- H5 was added after the discovery secondaries showed it. That is legitimate for a confirmation, but it is a forking
  path on the discovery side.
- The discovery verdicts are uninterpretable as tests. Of the "13 / 38 refuted" (retired) and "26 held / 17 refuted"
  tallies, only `ueyfr` endpoints are confirmatory, and three of those are near-guaranteed (§2.2).

### 3.3 Units of inference and intervals

**Splits and seeds.**
- v1 numbers were one station split and one learner seed. The deep-tropical inversion was one lucky split (F.115).
- v2's 21 splits and 5 seeds fix the point estimate, but the bootstrap resamples cities with the per-city median held
  fixed. Within-city split variance is not propagated. That is acceptable for medians, but say so.

**Unit.**
- The unit is a city. In practice it is an archive "cluster", sometimes a 100–190 km region (audit 1 D6).
- The independent unit is the network: CNEMC is one network covering 12 cities in each panel.

**Bootstrap cluster labels.**
- The labels are consistent (ISO, 30 clusters) in the registered `ueyfr` summary, because it scores confirmation
  cities only.
- In every union/full-frame analysis they mix ISO codes with country names:
  - F.124 union: **50 labels**, including TH/Thailand, IN/India, US/United States, GB/United Kingdom, JP/Japan,
    AU/Australia, PK/Pakistan;
  - `kfix`/`p1decomp`: 51 labels for ~45 countries.
- The intervals move little (audit 1 D4), but every F.124/F.174/F.181 interval was computed on broken clusters.

**Leave-one-city-out Bud0** flattered Bud0 slightly versus leave-one-network-out (F.124 L3).

### 3.4 Spec-to-code mismatches (known, plus new)

| # | mismatch | status |
|---|---|---|
| F.84 | Bud0 used 1 of its 3 admitted streams | fixed (`require_covers`) |
| #85 | MAIAC coverage inherited from the GHAP pull (median 0 % of days) | fixed |
| #92 / F.102 | `b2 = pool[:6]` described as "three to eight" | fixed in prose; claim keys `stn3to8` still carry the wrong name |
| #104 / F.124 | registered H4/H5 compare calibration-use with same-day-use | registered results stand "as constructed" |
| **new** | `g6hqb` registers Bud2 as "+6 more local stations"; the code adds 4 | undisclosed |
| **new** | Spec Bud1 = "2 *elevation-gradient* sensors" constraining "diurnal + seasonal shape"; the ladder uses 2 *random* stations on a *daily* target. Spec Bud2 = "a continuous **reference** monitor"; code = 4 more random stations of any class. Spec Bud3 = "rural/regional network"; code = P10 of the same network's leftover stations (renamed only in E7). | none of the rungs tests what the spec says it does |
| **new** | F.124 "first two same-day" uses 6 stations; `review_k` "k stations" uses k + 2 | F.174 fixed the curve; the abstract still prints 59 % with a parenthesis |
| **new** | The draft curve registration, its power analysis and its frozen parity gate are built on the defective `day_k`/`cal_k` | not lodged; must be rebuilt |
| **new** | `paper1_wp1` freshness ledger blind to `validation_ladder.csv` | §3.1 |
| **new** | Paper draft says the Bud1 size was "fixed in code before any panel result". Git and OSF cannot show this; only file times can. | reword |

The recurring pattern behind these mismatches: every gate checks that a number is current. None checks that an arm
uses the data its label says it uses.

### 3.5 Honest count of what survives

Of the ladder programme's quotable claims, I count roughly **3 of ~20** that survive substantively.
- **Survive:**
  - (a) same-day reading ≫ recalibration-only use, at every k and against every comparator;
  - (b) steeply diminishing returns in k with no special count;
  - (c) cheap sensorless products leave much daily variance unexplained, and coverage moderates a station's value.
- **Survive only as caveated or "as constructed":**
  - H1 (a recalibration effect, not "two");
  - H2 and H3 (near-guaranteed);
  - b379r/jea58/mhgna robustness (same sample);
  - the independent-background recovery ~71 % (F.54/F.115, under the old asymmetric construction).
- **Do not survive:**
  - "background outranks local stations" (H4/H5);
  - "first two stations buy X %" as a property of two;
  - −59 % for two;
  - −42 % for one;
  - flat recalibration;
  - saturation at one;
  - "representativeness × uptime";
  - "fresh" confirmation for CNEMC;
  - all latitude and deep-tropical claims (already demoted);
  - the 30 % magnitude as a station property (it is relative to a weak Bud0; audit 1 D1).

Nothing here is fabricated. The pattern is design asymmetry, then a narrative fitted to the design's labels.

---

## 4. What a redo must do to be immune

1. **No privileged k.**
   - Pre-commit the grid k ∈ {1, 2, 3, 5, 8}.
   - Make the primary estimand the whole curve: a monotone, concave fit with per-k paired marginals.
   - Remove "Bud1 = 2" and every k-specific endpoint (draft H2, H4).
   - Kandy enters only as a post-hoc reading of the curve at k = 1–3, labelled as such.
   - The rung names "Bud1/Bud2/Bud3" should not appear in the station-count paper.
2. **Symmetric use by design.**
   - Every arm reads its stations the same way: same-day, with no fitting stations.
   - Calibration-only arms are a separate, declared contrast on the *same* k stations.
   - Assert in code that arm X touches exactly the station set its label states. Use a `require_stations(arm, ids)`
     check in the spirit of `require_covers`, and add a unit test that fails if `pool[-2:]` or `pool[2:6]` enters an
     arm labelled k.
3. **Target independent of predictors.**
   - Truth = de-duplicated reference sites inside the GHSL urban centre, merged within 100 m.
   - Optional spatial block of ≥ 2 km from the predictor sites (audit 1 §4).
   - Predictor and truth sets are disjoint by *site*, not by instrument ID.
4. **Blind, automated design choices.**
   - Panel, de-dup, completeness rule, comparators and k grid are fixed by a script that reads metadata only.
   - Before lodging, rebuild the freshness ledger by scanning **every** file under `data/processed/` for city IDs in
     every scheme, including `validation_ladder.csv`, `panel_census.csv` and the `cnemc_panel/` covariates.
   - Exclude any city whose PM2.5 summary was ever computed, or report it as a separate non-fresh stratum.
   - Drop CNEMC from the confirmatory panel, or use only CNEMC cities never census-summarised. None exist, so it goes
     to a secondary stratum.
5. **Who must not see what.**
   - The person who writes the estimator does not see the confirmation PM2.5.
   - The scorer refuses until `REGISTERED.json` holds the OSF id and the code-freeze sha.
   - Dry runs use synthetic or permuted data (shuffled city labels), not discovery cities relabelled.
   - The assistant writing the analysis code should not run summary statistics on the fresh panel; the census
     summaries did exactly this.
6. **Freeze, then review, then lodge.**
   - git-tag the code freeze and record per-file sha256 in the manifest.
   - An independent code review against the registration text, arm by arm, checking the station sets actually used,
     before lodging.
   - Lodge on OSF.
   - Run the scorer **once**, logging stdout to a hashed file.
   - Commit the manifest and the registration text to git *before* lodging, so git and OSF corroborate each other (the
     pilot code was never committed).
7. **Statistics.**
   - Network as the top-level cluster, with harmonised ISO codes and an asserted cluster table.
   - Network-weighted primary.
   - Holm over the pre-declared family.
   - A smallest effect of interest.
   - Prospective-time arm as co-primary, or as the primary for any "value to a city" claim.
   - Comparators fixed on prior data (audit 1 §4).
   - Report absolute RMSE beside %.
8. **Decide the denominator in advance.** State that the estimand is conditional on a dense network (n ≥ 8 merged
   reference sites). No Kandy-transfer sentence in the confirmatory claims.

---

## 5. Does any OSF registration constrain the redo?

**Completed registrations** (`g6hqb`, `ueyfr`, `b379r`, `jea58`, `mhgna`; plus nxqgb, bkpyr, z89kt):
- Each was run once, and its results are reported.
- They do not constrain a new study: a registration binds only the analysis it describes.
- They cannot be "declared superseded" by editing them. OSF registrations are frozen.
- The only removal route is **withdrawal**. It is irreversible and leaves a public stub with title, contributors, DOI
  and an optional justification ([OSF help](https://help.osf.io/article/152-withdraw-a-registration)).
- Withdrawal is **not** recommended. The results were real as constructed, and withdrawing them would hide the
  history of the error.

**The station-count curve registration** (`prereg_station_count_curve_confirmation_DRAFT.md`) was never lodged, so it
imposes no constraint. It must be rewritten, not amended, for three reasons:
- it encodes the defective `day_k`/`cal_k` estimator;
- its endpoints are k = 2-specific;
- its frozen panel is 15 % non-fresh.

Its code and data freeze manifests are internal and can be discarded, with the reason recorded.

**How the new registration should reference the old ones.** Add a "relation to prior registrations" section that:
1. lists every prior OSF id in the programme with its status;
2. states that `ueyfr` H4/H5 are retained as registered but are construction artefacts (F.124), and that the new study
   does not test background vs local;
3. discloses the 12 non-fresh `ueyfr` CNEMC cities and the 14 non-fresh panel cities, and states the new freshness
   rule;
4. discloses that Bud1 = 2 was Kandy's budget and that the new design has no privileged k;
5. lists every analysis already run on any city in the new panel (ideally none).

On each old OSF project, add a public **comment or linked component** (not a withdrawal) pointing to the new
registration and to errata F.124/F.174/F.184.

OSF has announced changes to projects in 2027. Its notice says registrations and preprints continue to be supported
([COS: OSF changes](https://www.cos.io/osf-changes)). Check this before lodging.

---

## Sources

- [OSF Help: Withdraw a Registration](https://help.osf.io/article/152-withdraw-a-registration)
- [COS: OSF is changing](https://www.cos.io/osf-changes)
- Repo files cited inline; audit 1 for comparators, prior art (Bajgain et al. 2026), collocation and network
  diameter.
