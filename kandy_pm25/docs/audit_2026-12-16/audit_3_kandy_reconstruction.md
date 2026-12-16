# Audit 3: "An audited minimal-data reconstruction" of hourly PM2.5 in Kandy (V5 / V6-H)

Referee report (hostile, strict, honest). Written 2026-12-16. Scope: contribution 3 only. Repo `D:\ProjectCD\kandy_pm25`.
Every number below was recomputed from stored files unless it is marked as quoted. Scratch scripts (read-only):
`C:\Users\levi08\AppData\Local\Temp\claude\s\247379704668\scratchpad\audit_kandy\` (`sha_check.py`, `recompute.py`,
`fect_cea.py`, `stuck.py`, `secs.py`, `live.py`, `par.py`, `ts.py`, `cea.py`).

---

## 1. Verdict

**Major revision. As framed ("a minimal-data reconstruction that beats CAMS"), reject.**

The December audit fixed real problems, and it did so honestly. The parameter-level leak is gone: no CEA value enters
any fitted parameter of V5. The headline numbers reproduce exactly from the stored parquets:
- r 0.658 and within-month r 0.625;
- E1 (V5 − CAMS) −0.0484 [−0.0815, −0.0179].

Three problems remain, however.

1. **The evaluation is parameter-blind but not design-blind.** At least 45 model, label or post-processing variants
   were scored on the same 858 CEA days between F.130 and F.183. V5's label form, the decision not to sharpen, and the
   level rule were all chosen after earlier CEA scores. V6-H was chosen on CEA.
2. **The surviving skill is narrow.**
   - V5 beats raw CAMS only in 2019-01 → 2021-06.
   - It ties CAMS after the restart and out of time.
   - It ties a zero-parameter CAMS×GEOS-CF blend within months.
   - It loses to CAMS at the only other independent Kandy record (NBRO).
   - It is far worse than simply reading the Akurana sensor that it was trained on: daily r 0.83 and within-month r
     0.84 for the sensor, against 0.66 and 0.63 for V5.
3. **The registered 2027 instrument has a truth-handling bug I found (D1 below).** It produced a false "stuck
   readings" data-quality finding (F.183, prereg §5). It can also silently discard most or all of a live-feed year.

The defensible contribution is methodological: a documented case study of how a data-poor-city PM2.5 product leaked,
and what survives a leak-free re-evaluation. It is not a better PM2.5 product.

---

## 2. Defects

Severity scale: **C** = critical (invalidates a claim or the registered test), **M** = major, **m** = minor.

### D1 (C, new). The registered truth rule's "stuck-reading" filter is a timestamp artefact. It deletes good data and can delete a whole year.

**Code.** `scripts/prospective_2027_score.py:46-54`. `truth_hourly()` builds `full = h.asfreq("h")`, and the hourly
grid is anchored on the **first timestamp**. Any CEA stamp that is not exactly on that grid becomes NaN, and the
subsequent `full[~bad].dropna()` then drops it.

**Off-grid stamps in the record.** The CEA record has stamps at hh:00:01, hh:00:02 and hh:00:03 from 2023-05-09
onward (set2: 542 hours). The live feed has stamps at hh:29:59 and hh:59:59 (661 hours in 2025-09 → 12).

**Recomputed.**
- Post-restart 2022-10 → 2023-12:
  - the filter removes 529 hours and 23 of 247 days;
  - **true runs of ≥ 6 identical values: 0**;
  - in all of 2019–23 there are only 6 genuinely stuck hours.
- Live feed 2025-09 → 2026-10:
  - the frozen rule keeps **47 of 4,610 hours** and **0 of 174 valid days**, because the first stamp is 12:29:59;
  - with the stamps floored, it keeps all 174 days.

**Consequences.**
- The "data note" in F.183 is false: *"The stuck-reading rule removes 23 of 247 post-restart CEA days. This is a new
  quality observation on the station record"* (ledger line 7834). The same statement in prereg §5 l.109 is also false.
- The 2027 test can become unscorable, or be scored on an arbitrary subset, depending on the first stamp of the year.
- Hourly endpoints also join model and truth on exact timestamps (`V.coverage`, `V.diurnal`, `P.profile_err`). Every
  off-grid hour silently falls out of D1, the diurnal metrics and coverage. 2019–23 has 529 such hours.

**Remedy.**
- Floor the CEA stamps to the hour (`t_local.dt.floor("h")`, de-duplicated with a declared rule) **before** any
  filtering.
- Detect runs on the floored series.
- Assert that the hours retained after the stuck rule are ≥ 99 % of the hours before it, unless runs are found.
- Retract the F.183 data note.
- Re-run the parity.
- Fix this **before lodging**, because the bug rule (max |Δ| < 1e-9 on predictions) does not cover the scorer.

### D2 (M). Forking paths: the CEA days are a heavily reused test set. V5 is not "out of sample" in the sense a reader assumes.

**Count.** From ledger F.130–F.183, CEA 2019–23 days were used to score, select or tune at least the following (≈ 28
analyses, ≥ 45 variants):
- the delivered field;
- β (F.132);
- hour factors and widening (F.137);
- the baseline tournament (F.139);
- the uniform field (F.140);
- per-year factors (F.141);
- κ arms (F.142);
- the hourly-RH label (F.143);
- the box model (F.144);
- the damping parameter (F.152);
- tests 1–3 (F.153);
- V3 season (F.155);
- weekly factors fitted to CEA (F.157/F.167);
- label distortion at CEA (F.163);
- C0/C1 labels at CEA (F.168);
- V0/V3/V4 (F.169, F.171);
- the auditor refits (F.172);
- V5, S-a…S-d, deployed and production (F.173);
- 3 seeds (F.175);
- B0/B1 (F.176);
- V5/V6/V6-L/V6-H (F.177);
- the blend (F.178);
- parity (F.183).

**Design choices that followed earlier CEA scores.**
- **The label form.** F.168 scored C1 against CEA; F.169 showed V4, with the C1 label, beating production at CEA.
  V5's label is C1 with ERA5 RH.
- **"No seasonal sharpening"** was motivated by the auditor's CEA monthly r (root-cause doc, Part 4).
- **The single level constant.** S-c shows that it is better for CEA post-restart monthly r.

The V5 spec (`spec_v5_corrected_rebuild_2026-12-15.md`) concedes "not a blind test". The headline prose (CONTEXT.md
l.8–11, "no CEA input") nonetheless reads as a clean hold-out.

**Effective multiplicity.**
- The SE of E1 is about 0.016 (cluster-t, 41 months).
- The best of about 10 loosely correlated design paths has an expected optimism of roughly 1.5–2 SE, i.e. ≈ 0.025–0.03.
- The **2019–21 margin over raw CAMS** (−0.085, ≈ 5 SE) survives this.
- The all-window margin over the blend (−0.029 [−0.061, −0.002]) **does not**.
- Nor does any within-month claim.

**Remedy.**
- Call V5 "parameter-blind, design-informed".
- Report the multiplicity table in the paper.
- Treat only the 2027 window, or a genuinely untouched record, as confirmatory.

**Additional transparency gap.** "Spec written before score" is evidenced only by file mtimes and a self-written
`SPEC_SHA256.txt`.
- The spec was first committed to git at 12:38, after `result.json` (12:22) and `a1/result_a1.json` (12:31).
- `pre_gridfix/result.json` is time-stamped 08:37, five minutes after the spec (08:32).

This is plausible, but not externally verifiable. Use a git commit or an OSF timestamp next time.

### D3 (M). V6-H was selected on CEA, after the registered primary arm failed a skill rule that measured the wrong thing.

The registered primary arm of `spec_v6_nights` was **V6**.
- It narrowed the night gap the most: night/midday 0.903 vs CEA 0.774, profile r 0.825.
- It had the **highest within-month r** of all arms: 0.635 vs V5 0.625.
- It failed only the rule "paired lf_err upper bound < +0.01", by 0.0034 (+0.0067 [+0.0004, +0.0134]). The lf_err
  metric is sensitive to log-amplitude, which changes with the κ label.

V6-H then passed the same rule trivially. F.179(b) already notes that "V6-H's skill rule cannot fail", because its
factors are near 1:
- they range from 0.945 to 1.035;
- night/midday moves only 1.07 → 1.00 against the station's 0.77.

**D1 in the parity is in-sample for this choice.** The prereg says so; the ledger table F.183 shows D1 "supported"
without that flag beside it.

**Remedy.** Either register **V6**, the pre-specified arm, or register V5 and V6 as co-primaries. State that V6-H fixes
about a quarter of the night gap, at a magnitude the 2027 D1 can detect only because the comparison is V6-H vs V5,
which are near-identical.

### D4 (M). The label: transferring a 14 µg/m³ intercept from a non-collocated coastal pair.

The label is `ref = 14.07 + 0.542·cf1 − 0.0986·RH_ERA5`.

**The pair is not collocated.** PurpleAir 29677 and the BAM are ~2.9 km apart (K12; OpenAQ 7802 = 8054 = the embassy
BAM).

**Timestamp alignment is ambiguous.** I recomputed:
- the reference series carries half its stamps at hh:30 and half at hh:00 (2023: 6,641 vs 6,631, i.e. duplicates in
  two conventions);
- the join keeps only the hh:00 rows;
- hourly r is 0.934 at lag 0 and 0.932 at lag −1 h.

Daily metrics are unaffected; hourly, the night/midday diagnostics are uncertain by ±30–60 min.

**The intercept carries site offset, not physics.** At Kandy the intercept plus RH term contributes 5.8 µg/m³ of a
mean label of ~22. It does not transfer:
- the V5 label reads **1.40× CEA** at Akurana (268 days; recomputed 1.400);
- it reads 1.08× at Hantana.

**What the label does and does not change.** Recomputed at Akurana on CEA days:

| label | daily r vs CEA | within-month r | swing (CEA 1.91) | lf_err |
|---|---|---|---|---|
| production | 0.836 | 0.848 | 2.61 | 0.115 |
| V5 | 0.834 | 0.844 | 1.99 | 0.057 |

The new label changes **only amplitude**, i.e. ratio compression by the intercept. It does not change timing. Its gain
at CEA is therefore a log-amplitude/season effect, not new information.

**RH is extrapolated at Kandy.**
- The RH fit range is [51.4, 94.4] %.
- 21 % of all Kandy hours, and about 47 % of night hours, exceed it and are clamped.
- Kandy night ERA5 RH averages 92.2 %.
- This is exactly the regime where Plantower over-reading is strongly nonlinear. The linear additive RH term cannot
  represent it, and the night excess (model 1.07 vs CEA 0.77) is its signature.

**Kandy is not Colombo.**
- Elevation is 460–740 m against a coastal 5 m.
- Valley fog is present at Kandy.
- The sensor RH channel saturates for 58–97 % of hours. That suggests condensation in the housing, which also
  contaminates the PM channel. Keeping those hours (the C1 QC fix) adds hours whose PM is fog-affected.
- The Dhaka collocation literature (PurpleAir vs BAM-1020 over two seasons) found U.S. corrections inadequate and
  season-specific fits necessary.

**Remedy.** See the redo in §4. Do not quote the label as a "reference-equivalent" correction.

### D5 (M). The obvious "minimal-data" baseline is missing: the two sensors themselves.

The deployed product discards the most informative input it has: the concurrent sensor readings. The figures below
compare against CEA.

| series | daily r | within-month r | days |
|---|---|---|---|
| Akurana, V5 label, read directly (recomputed) | 0.834 | 0.844 | 268 |
| V5 LOYO anchor | 0.658 | 0.625 | 858 |
| V5 deployed in-sample (trained on the concurrent FECT days) | 0.772 | 0.752 | — |
| V5 in-sample, post window | 0.79 | — | — |

In other words, essentially all within-month skill comes from **concurrent** Akurana data. The frozen 2027 anchor will
not have it.

A reader of "a reconstruction from two sensors" will ask:
- What does the model add when the sensors are online? Answer: nothing; the sensor is better.
- What does it add when they are off? This is the only valid use case, and it is untested as such.

Hantana alone gives daily r 0.54 against CEA. The two units are not interchangeable, and site representativeness
dominates.

**Remedy.** Recast the anchor as a **gap-filler and back-caster**. Evaluate it against:
1. the corrected sensor read directly;
2. the sensor's monthly climatology;
3. a sensor + CAMS MOS;

all scored on days when the sensor is artificially withheld. Report the value of the model as the increment over (2)
and (3) on sensor-off days.

### D6 (M). The surviving skill is narrow and partly episodic.

**By window.** E1 vs raw CAMS:

| window | E1 (CI) | reading |
|---|---|---|
| pre-restart | −0.085 [−0.12, −0.05] | V5 better |
| post-restart | +0.015 [−0.020, +0.046] | tie |
| out of time | −0.018 [−0.041, +0.003] | tie |

**Within months**, V5 vs the blend is −0.007 [−0.018, +0.004]: a tie. Within-month log r is 0.59 for V5 and 0.544 for
the blend.

**In the post window, log-r is worse than CAMS**: V5 0.482, CAMS 0.521, blend 0.520.

**The pre-window advantage is concentrated.** Five months carry 60 % of the cumulative paired advantage. The two
largest are **2021-05 and 2020-04, both COVID lockdown months**, together 27 %.
- In those months CAMS (business-as-usual emissions) cannot respond.
- The FECT-trained booster can partly recall a lockdown dip from the other lockdown year through day-of-year features.
- Excluding 2020-03-15 → 05-31 still leaves −0.043 (upper bound −0.011), so the result survives. But the headline is
  carried by atypical months.

**NBRO.** At NBRO 2021–22, the only other independent Kandy record, V5 is worse than CAMS:
- daily r 0.30 vs 0.38;
- lf_err 0.309 vs 0.253.

This is reported in the root-cause doc but absent from CONTEXT.md's headline sentence.

**Remedy.** Headline: "beats raw CAMS in 2019–21 only, partly through lockdown months; ties CAMS and a
zero-parameter blend otherwise; worse than CAMS at NBRO."

### D7 (M). The level "bracket" 15.5–19.1 is not a bracket.

- The lower end is the CEA 2019–21 scaling (β 0.815).
- The upper end is van Donkelaar.
- Post-restart, CEA reads V5 × 1/0.969, i.e. about 19.7.
- In 2024–25 it reads V5 × 1/0.808. The model is 19 % low (level ratio 0.808, out-of-time, A1-b).

F.178(c) shows the Akurana/CEA ratio is flat across the restart. That makes it at least as plausible that the
**pre-2021** CEA level is the anomaly as that the post-2022 level is.

**Remedy.** Report the level as "not identified, 15.5–~23.5 µg/m³ across defensible anchors", and give the WHO multiple
at each end. Do not quote any single level in health framing.

### D8 (M). The out-of-time test carries almost no information.

- It covers 83 days in **5 months**: 2024 has 3 month-blocks and 2025 has 2.
- A month-block bootstrap over 5 (or 2) blocks is not a valid interval; 2025 shows monthly r = 1.000 for all series.
- CEA set4 delivers only 614 hours in 8 months.

**Remedy.** Report it descriptively. Never call it a "tie" with an interval.

### D9 (M). Prospective design risks (partly known).

The known risks:
- the truth source has been silent since 2026-11-30 (F.180);
- CAMS EAC4 lags 4–6 months, so 2027 is scorable in mid to late 2028;
- GEOS-CF v1 → v2 is bridged by a 2025-only marginal quantile map, which does not preserve dynamics;
  `c_prior_anchored` and three GEOS-CF features are derived from it;
- Terra ended on 2026-12-01 and Aqua is expected to end around early 2027, so MAIAC will be NaN;
- the non-inferiority margin (10 % of the blend's error) is small relative to the expected half-width (≈ 0.016);
- the prereg itself predicts "inconclusive".

The design has a further flaw: **the D1 comparator is V5, not an independent product.** "Supported" means only that
V6-H's hour factors move the profile towards a station whose night ratio is already known to be 0.77.

**Remedy.** See §4.

### D10 (m). Truth handling at the low end.

- **Zeros.** 463 hours of 2019–23 CEA values are exactly 0. All are status `PENDING`, and 73 % fall between 22 and 05
  LT. They are dropped as ≤ 0. If any are real low readings rather than missing-value codes, dropping them biases the
  observed night mean **upward**. The model's night excess would then be understated.
- **Resolution.** CEA PM2.5 is integer-valued (100 % of values). At night (25 % of hours ≤ 9 µg/m³) this quantises log
  ratios by 10–20 %.
- **Status field ignored.** `pm2_5_status` is never used in `cea_hourly()`.
- **Undocumented instrument.** The instrument is not publicly documented (E22). Neither is the restart.

**Remedy.**
- Ask CEA what 0 and PENDING mean, and run the analysis both ways.
- Use only `ACTIVE`.
- Report the night ratio with the zeros imputed at 0.5.

### D11 (m). Interval calibration.

- The quantile boosters under-disperse by about 2×: conformal k is 1.65–2.04.
- Hourly coverage at CEA is 0.80 against a nominal 0.90; daily coverage is 0.95, i.e. over-covered.
- The conformal set is FECT out-of-fold residuals against the sensor's own label. It is fitted at a different point and
  instrument, at an assumed level, so coverage at CEA is level-dependent.

**Remedy.** Report coverage only at a stated level, and use a shift-aware (weighted or online) conformal method.

### D12 (m). Transductive constants and the residual frame.

- **Constants fitted on all years.** `b_FECT_all` (−9.105, −13.749) and ρ = 0.536 (KOALA 2019) are computed on all
  years, including each LOYO test year. This is noted as B10.
- **Effect.** The effect at CEA is nil for level-free metrics. In principle, b_FECT should be refit in each fold.

### D13 (m). Reproducibility.

Every frozen artefact matches its manifest:
- all 9 V5 boosters;
- the spec hashes;
- the V6-H manifest (`13557c2f…`);
- the reference-prediction parquet;
- the scorer (`29948ac3…`).

**One exception.** `scripts/v5_corrected_rebuild.py` differs from the V5 manifest (`adf5167…` vs `74cde38…`). This is
the declared DEVIATIONS D2 (an added assert). The headline reproduces from stored series: r 0.658, within-month r 0.625,
E1 −0.0484 [−0.0815, −0.0179]; cluster-t gives −0.047 [−0.079, −0.016].

**Docstring mismatch.** The scorer's docstring says `--parity` uses "V6-H r2 reference predictions". It actually loads
the LOYO series `v6/T_V6-H.parquet`, which is the right choice for an expectation. The two series differ (hourly r 0.889),
and the frozen object scored in-sample gives P1 −0.033 "better", not −0.0075. Fix the docstring so that nobody quotes
the in-sample value.

### D14 (m). Spec deviations not listed in DEVIATIONS.md.

- **S-d hour sharpening.** The spec says S-d is computed "from training folds only". The code (`v5_corrected_rebuild.py`
  l.265–270) uses all labels and calls this a "declared approximation". The approximation is declared only in a code
  comment.
- **Seed rule in the headline.** The A1 spec says nothing about which seed set drives the headline. CONTEXT quotes the
  seed mean (−0.048), while the level bracket (15.5–19.1) comes from the single-seed run.

Both are small. Both should be in DEVIATIONS.md.

---

## 3. What survives

1. **No CEA value enters any V5 parameter.** Verified in the code:
   - the label is fitted at Colombo;
   - C8 comes from van Donkelaar;
   - k comes from FECT out-of-fold residuals;
   - hyperparameters and features date from 2026-05, before the CEA data arrived.
   Leave-one-year-out with a 14-day buffer is adequate against FECT autocorrelation, which decays over a few days.
2. **CEA timing.** Model and station agree on a 07 LT morning peak and an evening peak.
3. **Comparison with raw CAMS.** V5 beats raw scaled CAMS on 2019-01 → 2021-06 (−0.085, ≈ 5 SE). This survives the
   multiplicity estimate, and survives the removal of the 2020 lockdown.
4. **Correction of the earlier claims.** The earlier "held-out" claims were in-sample. The production construction was
   worse than its own raw learner. Both errata are correct and should stand.
5. **Within months, no model beats a free product.** This is a real negative result.
6. **Hour-of-day.** At the reference station, nights are cleaner than midday. The low-cost labels (FECT and Colombo) read
   nights too high; at Colombo they do so even against the BAM, by 6–9 %.
7. **Frozen artefacts.** They are hash-consistent and reproducible.

---

## 4. Concrete redo design

### 4.1 Label
1. **Collocated pairs only.** In descending priority:
   - a 30–60-day collocation of the FECT units, or identical PA-II units, **at the CEA Bogambara inlet**, in
     the NE monsoon and again in the SW monsoon;
   - published South-Asian collocations with released coefficients: Dhaka (PurpleAir vs BAM-1020, wet + dry season),
     plus Indian CPCB collocations;
   - never a pair more than 100 m apart.
2. **Humidity.**
   - Use the **sensor-independent** RH nearest the sensor: the CEA station's own met, or DoM Katugastota. Reserve
     ERA5 for gap-filling only, after a bias check of ERA5 RH against that station at 460 m.
   - Discard sensor hours where the on-board RH channel saturates **and** the A/B channels diverge (fog/condensation).
3. **Form.**
   - Fit the physically motivated multiplicative form: dry mass / (1 + κ·aw/(1 − aw)) with κ ∈ [0.1, 0.4] prior.
   - Also fit a piecewise-linear RH term.
   - Choose between them by leave-one-month-out error **on the collocation only**, with the extrapolation test above
     RH 90 % (as in spec V6), before any Kandy score.
4. **Deliverables.**
   - Report level, swing and night/midday ratio on the collocation, with intervals.
   - Do not transfer an intercept: fit the slope with a zero intercept or a site-free offset, and let the level be
     carried separately (§4.5).

### 4.2 Training
- **Inputs.** Drop lat, lon, elevation and sensor_id (aliases) and learn a pooled site effect. Alternatively, train per
  site and report both.
- **Folds.** Refit ρ and b_FECT inside each fold. Use leave-one-year-out with a 14-day buffer, plus a
  **leave-one-sensor-out** arm, the only test of spatial transfer available.
- **Hour-of-day.** Fit the hour-of-day behaviour explicitly, e.g. a monotone-constrained daily-cycle term or a
  hierarchical hour × season effect, so it is not damped. Calibrate on the labels, nested, as in spec V6.
- **Seeds.** Three seeds, seed-mean prediction, and report the spread.

### 4.3 Truth
- Floor stamps to the hour first (D1). Use only `ACTIVE` values. State the zeros rule and run it both ways.
- Stuck runs detected on the floored series, with an accounting table of hours in and out.
- **The restart.** Treat it as a declared break.
  - Score timing within each regime.
  - Never pool level-free errors across it: B6 showed that the window mean leaks the step.
  - Request the instrument and the restart log from CEA before any level statement.
- **Robustness to a bad CEA record.** Re-score every endpoint:
  - against NBRO;
  - against the KOALA archive (if obtained);
  - against the corrected Akurana record itself.
  A claim that holds only at CEA is flagged as such.

### 4.4 Baselines (all must be in every table)
1. Raw CAMS, raw GEOS-CF, and the zero-parameter CAMS×GEOS-CF blend.
2. **CAMS MOS trained on the same labels and folds.** A log-linear regression on CAMS, GEOS-CF, BLH, RH, rain and
   hour × month gives the fair "ML adds what" test; A2's ridge is weak.
3. Month-hour climatology from the sensor labels.
4. **The corrected sensor read directly**, and the other sensor read directly.
5. Persistence-free and persistence-included versions. A lagged-sensor nowcaster bounds what a live system can do.

### 4.5 Endpoints (one primary each, registered)
- **P-timing (primary).** Within-month log anomaly error vs the blend **on days when both sensors are withheld**. This
  is the gap-filling use case. Cluster-t over months.
- **P-season (secondary).** Monthly-mean log error, within regime.
- **P-night.** Night/midday ratio error vs the station, with V6 as the pre-specified arm.
- **Level.** Not an endpoint. Report it per year with every anchor (VanD, GHAP, CEA pre/post, collocation).

### 4.6 Forking-path control
- **Blind the remaining truth.** Freeze one analysis and register it publicly (git tag + OSF timestamp, so that
  mtimes are not the evidence). Do this before touching any of:
  - CEA data from 2024 onward;
  - NBRO raw;
  - KOALA multi-site;
  - the 2027 data.
- One model, one primary per question, Holm across questions. Every other arm is labelled exploratory in the paper.
- Retroactively publish the multiplicity ledger (D2) as a supplementary table.
- Have a second person run the frozen scorer on the 2027 data, given only the frozen artefacts.

### 4.7 What the paper should claim
"In a city with two low-cost sensors and one regulatory monitor, a satellite/reanalysis-driven ML anchor:
- reproduces the station's daily timing out of sample;
- does not beat a free CAMS×GEOS-CF blend within months;
- is outperformed by the sensor it was trained on whenever that sensor reports.

We document how four leakage and selection mechanisms inflated earlier claims, with:
- in-sample hold-out;
- post-processing tuned to the test record;
- silent QC loss;
- label transfer from a non-collocated pair.

We give a reusable leak-audit protocol for data-poor-city PM2.5 products."

This is a **case-study / methods-audit paper**, suitable for GMD or AMT as a technical note, or as a validation
section inside the Kandy paper. It is **not** a product paper competing with AirQo/Kampala satellite–sensor fusion
(1 km daily, 10+ stations), with Attanayake et al. 2025 (RF-CNN, Sri Lanka) or with EGU26-9786 (1 km daily
Sri Lanka hybrid). Those products have more ground data or wider scope. The novelty that a referee would accept is
the **audit and its quantified inflation**, not the reconstruction.

---

## 5. Consistency check of quoted numbers

| quoted (where) | recomputed | status |
|---|---|---|
| daily r 0.66, within-month 0.63 (CONTEXT l.9) | 0.658 / 0.625 (A1 seed mean) | ✔ |
| E1 −0.048 [−0.081, −0.018] (CONTEXT, prereg) | −0.0484 [−0.0815, −0.0179] | ✔ |
| post-restart +0.015 [−0.020, +0.046] | +0.0147 [−0.0197, +0.0457] | ✔ |
| level 15.5–19.1 | S-b 15.53, V5 19.05 (single seed) | ✔ arithmetic; ✘ as a bracket (D7) |
| label 1.40× CEA | 1.400 (268 days) | ✔ |
| within-month V5 vs blend −0.007 [−0.018, +0.004] (F.179) | wm error 0.1037 vs 0.1106 → −0.0069 | ✔ |
| night/midday 1.07 → 1.00 (V6-H), CEA 0.77 | 1.069 / 1.002 / 0.774 | ✔ (LOYO); frozen object 1.02 |
| hourly coverage 0.80 | 0.799 | ✔ |
| "stuck rule removes 23 of 247 days" (F.183, prereg) | 23 days removed, **0 stuck runs** | ✘ timestamp artefact (D1) |
| out-of-time "tie on 83 days" | 83 days, 5 month-blocks | ✔ number; ✘ interval meaningless (D8) |
| Akurana ~8 km N of CEA | 8.5 km (Hantana 3.0 km) | ✔ (the review brief's "12–20 km" is wrong) |

Sources (literature context):
- AirQo ML calibration and East-African satellite fusion: https://arxiv.org/pdf/1911.12868, https://pmc.ncbi.nlm.nih.gov/articles/PMC12424180, https://link.springer.com/article/10.1007/s13762-025-06674-0
- EGU26-9786 (Sri Lanka 1 km daily hybrid PM2.5): https://meetingorganizer.copernicus.org/EGU26/EGU26-9786.html
- Dhaka PurpleAir–BAM collocation: https://arxiv.org/pdf/2504.06615
- Barkjohn et al. 2021: https://amt.copernicus.org/articles/14/4617/2021/
