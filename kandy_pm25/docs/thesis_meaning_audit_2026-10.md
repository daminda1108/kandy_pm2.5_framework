# Thesis A: an audit of meaning (October 2026)

**What this is.** A hostile, meaning-level read of the assembled thesis `#writing/build/a/thesis.md` (build of 2026-10-21)
and the summary `#writing/summary/summary.md`. The number gates already check that every value is current. This audit
looks for the error class those gates cannot see (F.108): a correct number attached to the wrong claim, a stale
sentence, or a comparison in the wrong direction. **Nothing in the thesis, pool, src, build or summary was edited.**
Each finding was checked against `CONTEXT.md`, the ledger (F.124–F.143), `kandy_pm25/data/processed/modular/claims.json`
or the underlying data files before it was listed. Section numbers follow the assembled document. Source paths are
relative to `#writing/`.

Severity labels: **error** (the sentence is false as written) · **misleading** (the number is right and the reading is
wrong, or two passages contradict each other) · **over-claim** (the wording is stronger than the evidence) · **gap**
(an examiner will ask, and the thesis has the data to answer).

---

## A. Errors

**Status 2026-10-21: all twelve corrected** (A2 by re-running `species_partition_kandy.py` against the current local fraction; the rest in the source files named). Build 0 errors, 2,828 claims reproduce. Sections B–D are for the author's read.

### A1. The within-cell spread (1.27 against 1.05) comes from the model, but it is described as a measurement on dense networks
- **Where:** §3.5 Discussion (`theses/a/discussion.md`): *"Measured on cities with dense networks, the spread inside a single cell is 1.27 against 1.05 between cells"*. Summary, Limitations (`summary/summary.md`): *"on densely monitored cities the spread inside a cell (1.27) exceeds the spread between cells (1.05)"*. §3.3.5 (`theses/a/spatial_bridge.md`): *"At Kandy and in the panel cities, the spread … within a typical one-kilometre cell is larger"*. §3.3.6 lists the same result as **"Established"** (`pool/ch08_where_it_stops/08-s-spatial-results-support.md`).
- **The problem:** the claims `s2.within_pixel_p90p10` = 1.27 and `s2.between_pixel_p90p10` = 1.05 come from `s2_within_pixel_distribution.py`. That script computes them over the **256 Kandy model cells, at midday only**, by redistributing each cell's increment with weights *"from the dispersed 94 m field of S1"*. The cell mean is conserved to 5e-15. So the number is a property of the model, not a measurement in any city. It is also built from the **dispersion step that the thesis removed** because it misplaces contrast (§3.3.4: rank 0.371 → 0.274; contrast already too wide, 5.77 against an observed 1.27). The only *observed* 1.27 in the thesis is a different quantity: `r2b.contrast_obs`, the p90/p10 spread of station means across ten cities. That is probably where the conflation came from. §B.3 itself describes the number correctly ("by the model's own structure").
- **Proposed wording (discussion and summary):** *"In the model's own sub-kilometre construction, the spread inside a typical cell (1.27 at midday) exceeds the spread between cells (1.05); the measured evidence for sub-cell variation is the roadside pair of Section 3.3.2 and the co-located instruments of Section C.2."* In §3.3.6, move the within-cell versus between-cell statement out of "Established". Keep the paired-site and refinement result there.

### A2. The bound on the locally emitted primary share (9.1 to 48.3 per cent) is still computed from the retired local fraction 0.483
- **Where:** §C.1.3 (`pool/ch06_the_model/06b-s-partition-detail.md`), §D.1.1 (`pool/ch07_making_sure/10-s-independent-chemical-check.md`), §4.2.4 (`theses/a/future_condensed.md`) and `pool/ch09_what_next/02-s-measurement-would-settle-most.md`: *"between 9.1 and 48.3 per cent of concentration … The upper figure equals the whole local increment."*
- **The problem:** `decomp/species_partition_summary.json` (dated 2026-09-05) has `f_production: 0.4828` and `intervention_hi: 0.4828`. That is the **retired f** (CONTEXT §8). The text says the upper end *equals* the local fraction, yet the thesis quotes that fraction as 0.505 everywhere else. With f = 0.505 and the stored secondary share 0.392, the bounds become **11.3 % and 50.5 %** (lower = f − secondary share, which reproduces 9.07 from 0.4828 − 0.3921). The gate passes because the claim reproduces exactly from its stale source file, which is the gotcha #70/#86 pattern.
- **Proposed fix:** re-run the species-partition script against the current partition file, then let the tokens regenerate. Expected values are about 11.3 and 50.5. Until then the bound is internally inconsistent with the f the same sentence names.

### A3. 0.696 described as "close to" 88.6 per cent
- **Where:** §3.2.6 (`theses/a/kandy_model_rung.md`): *"covers a fraction 0.696 of withheld daily means in reconstruction, close to its coverage of 88.6 per cent at the Kandy sensors, so the under-coverage found at Kandy … is not peculiar to the Kandy sensors"*.
- **The problem:** 69.6 % is not close to 88.6 %. The sentence was written when sensor coverage was about 72 % (pre-F.137; F.134 addendum: 72.4 → 77.3; F.137: now 88.6 after the ×1.55 widening). The comparison that supports the point is with the regulatory station *before* widening, at 68.7 % (`ceaiv0`/`dcs.fect.held.cov90`).
- **Proposed wording:** *"…covers a fraction 0.696 of withheld daily means in reconstruction, close to the 68.7 per cent of held-out hours the interval contained at the Kandy regulatory station before it was widened (Section 3.2.7); the under-coverage is not peculiar to Kandy."*

### A4. The delivered pattern is described as built from the road network
- **Where:** §2.2.5 (`pool/ch06_the_model/01e-s-decomposition-assumptions.md`): *"The surface combines an emission proxy built from the road network [@Ntziachristos2000] with a confinement term"*.
- **The problem:** §2.2.4 and F.128 say the delivered P = S_emit × M, where S_emit is the van Donkelaar satellite surface. The road-traffic surface (centrality × COPERT) belonged only to the transport step, which has been removed. The sentence also cites the COPERT emission-factor source for the delivered pattern.
- **Proposed wording:** *"The surface combines the satellite-derived annual concentration surface, normalised to unit mean, with a confinement term built from the digital elevation model."*

### A5. §2.3.2 still describes the field before it was re-anchored
- **Where:** §2.3.2 (`pool/ch06_the_model/02-s-comparing-areal-model-point.md`): *"The second reading is supported by the independent Kandy records of Section 3.2.1, three of which also sit below the model, and opposed by the national record … which sits above it."* Also: *"At Kandy they are not estimated, because estimating them requires a reference monitor and Kandy has none."*
- **The problem:** after F.132, Table 3.2 shows **no** independent record below the model. The regulatory station is held out at −1 %. The national record sits above the model (model −26/−30 %), and so does the calibrated low-cost record (model −11 %). So the evidence now points *against* an upward bias at independent points. And Kandy does have a reference-class monitor, the CEA AAQMS of §3.2.3. It is simply not co-located with the sensors.
- **Proposed wording:** *"…The independent records of Section 3.2.1 no longer support the second reading after the level was re-anchored: the regulatory station's held-out record agrees with the field (−1 per cent) and the national and calibrated low-cost records sit above it."* And: *"At Kandy they are not estimated, because that requires a reference monitor co-located with the instruments being compared, and the city's one regulatory station is not co-located with the low-cost sensors."*

### A6. The increment-split defect is said to concentrate at midday, but midday is now slightly below the all-hour rate
- **Where:** §2.2.6 (`pool/ch06_the_model/05-s-two-correction-terms.md`): *"it occurs in 34.2 per cent of Kandy hours and, because ventilation peaks when the boundary layer is deepest, in 33.3 per cent of midday hours. The defect therefore concentrates in exactly the hours a daytime user would look at."*
- **The problem:** `field.precap_excess_mean` = 34.2 and `field.precap_excess_midday` = 33.3. Midday is *below* the all-hour rate. The causal clause and "concentrates" date from earlier builds (the claim note says 38.2; the F.133 addendum gives midday 44.1 against 32.8 overall). The F.137 lower nights moved the minima to night-time.
- **Proposed wording:** *"…it occurs in 34.2 per cent of Kandy hours, and at a similar rate (33.3 per cent) at midday, the hours a daytime user is most likely to look at."*

### A7. "Only the last has an undocumented instrument" points to the wrong record
- **Where:** §3.2.1 (`pool/ch07_making_sure/08-s-checks-kandy-carry-weight.md`): *"…the calibrated low-cost record differs from it by −11 per cent. Only the last has an undocumented instrument, and only the first is a regulatory monitor."*
- **The problem:** the records named in order are the regulatory station, the national organisation and the calibrated low-cost record. The undocumented instrument is the **national** record (Table 3.2: "instrument unknown"), not the last one. The regulatory station's *method* is also undocumented (§3.2.3).
- **Proposed wording:** *"Only the national record comes from an instrument of unknown type, and only the regulatory station is a regulatory monitor, though its method and siting are also undocumented."*

### A8. "Match" is used for a difference whose interval excludes zero
- **Where:** §A.9 (`pool/ch07_making_sure/15-s-like-for-like.md`): *"Two outer stations, as a percentile or as a mean, match the first two stations (−0.843 points [−1.43, −0.291] and 0.0701 [−0.376, 0.222])."*
- **The problem:** claim `v2.review.full_loco.reco.BG2mL2s_rmse`: −0.843 [−1.43, −0.291]. The interval excludes zero, so the two-station percentile is resolvably (if slightly) worse than the first two stations. The next sentence, *"the kind of station adds nothing resolvable"*, is then not true for this arm as stated.
- **Proposed wording:** *"Two outer stations summarised as a mean match the first two stations (0.0701 [−0.376, 0.222]); summarised as a tenth percentile they fall slightly short (−0.843 [−1.43, −0.291] points), a difference of summary statistic rather than of station kind."*

### A9. A "tenfold" refinement that is 6.4-fold
- **Where:** §3.3.3, §3.3.6, §B.3.1 and §B.6 (`pool/ch08_where_it_stops/03-s-resolution-tested-refuted.md`, `06-s-reason-change-support.md`, `08-s-spatial-results-support.md`, `pool/ch09_what_next/04-s-implications-radius-result.md`), and the Figure 3.7 caption (`build/visuals.py`, "ten times finer in area").
- **The problem:** the comparison table is 238 m (production solve) against 94 m (fine). (238/94)² = **6.4** in area, or 2.5 in linear resolution. Neither is ten.
- **Proposed wording:** *"a refinement from 238 to 94 metres (about six times finer in area)"*.

### A10. The thesis repeatedly says Kandy has only low-cost sensors, no reference monitor and no continuous record
- **Where:**
  - Summary, "The problem" (`summary/summary.md`): *"It has no reference-grade PM2.5 monitor in operation"*; the summary heading *"Validation without local ground truth"*.
  - §1.5 (`theses/a/scope.md`): *"whereas Kandy is tropical and has only low-cost sensors"*.
  - §2.1 (`pool/ch04_what_there_was/00-ch-available-data-deliberate-constraint.md`): *"Section 1.3 established that Kandy has no continuous measurement record"*.
  - §1.3.1 (`pool/ch03_what_is_known/01-s-two-decades-measurement.md`): *"More recent studies provide the only independent data against which the model can be evaluated at Kandy"*.
  - §1.3.2: *"No record supports statements about a particular hour"*.
  - §3.5 (`theses/a/discussion.md`): *"Kandy is tropical and low-cost"*.
  - §2.3.5 / §A.6.3 / §A.13 / §A.15 (`pool/ch07_making_sure/01-s-borrowed-ground-truth.md`, `13-s-registered-confirmation.md`, `06-s-three-confounds-pooled-numbers.md`, `12-s-summary-established-results.md`): *"Kandy is deep-tropical and monitored only by low-cost sensors"*.
- **The problem:** §3.2.3 reports an operating regulatory station with an hourly record from 2019 (858 days, 21,525 hours). The abstract says "one regulatory monitor". The summary's statement is factually wrong (the station operates; it had a 2021–22 gap). The other passages contradict the thesis's own Table 2.2. The ones in §1.3 can be kept as "at the start of the study" only if they say so, as §1.2.2 does.
- **Proposed wording:** use *"one regulatory station, whose public record covers 858 days of 2019–2023 with a 15-month gap, and two low-cost sensors"* in the summary. Use *"monitored by one regulatory station and two low-cost sensors"* in §1.5, §3.5 and Appendix A. In §2.1 write *"Section 1.3 established that, apart from the regulatory station found during the work, Kandy has no continuous published record"*. Rename the summary heading to *"Validation under sparse local monitoring"*, which matches the thesis title.

### A11. The extension years are described two incompatible ways
- **Where:** §2.2.2 (`pool/ch06_the_model/01b-s-temporal-anchor.md`): *"Years after the last published surface use the last surface as their level, and are labelled as an extension."*
- **The problem:** §1.5 (*"a level taken from the drivers alone"*), Appendix F (*"driver-anchored level"*) and `kandy_driver_tier_build.py` (*"DRIVER-ANCHORED throughout"*, trained on the locked T) all say the extension is a driver-anchored tier, not the last satellite surface carried forward.
- **Proposed wording:** *"Years after the last published surface (2024 to 2026) come from a separate driver-anchored tier trained on the anchored years; it is labelled as an extension and is not part of the evidence (Section 3.2.3)."*

### A12. Precipitation is called a "satellite precipitation radar"
- **Where:** Table 2.1 (`src/t_tables.py`, line ~307) and §2.1.2 (`pool/ch04_what_there_was/02-s-data-streams-their-uses.md`).
- **The problem:** IMERG [@Huffman2020] is a multi-satellite merged product. It combines passive-microwave and infrared retrievals, intercalibrated using the GPM radar and adjusted to gauges. It is not a radar product, and a reader would infer the wrong error characteristics.
- **Proposed wording:** *"a multi-satellite merged precipitation product (IMERG)"*.

---

## B. Misleading

**Status 2026-10-21: a ready-to-apply patch set covers every item in B–D** (`#writing/build/audit_patchset_2026-10.py`: 24 items, 59 edits, all matching their sources exactly once; `--show B4` prints one item, `--apply B1,B4` or `--apply all` applies). A trial of `--apply all` built with 0 errors, abstract 348 words, summary 2 pages, then was reverted. Nothing is applied: the author decides per item.

### B1. "53.3 against 11.0" is a difference of medians, and the thesis's own rule forbids reporting it as an effect
- **Where:**
  - Abstract (`theses/a/front.md`): *"Two stations read daily cut error by 53.3 per cent, against 11.0 when they only calibrate the estimate."*
  - Table 4.1, value-of-daily-observations row (`src/t_tables.py`).
  - §3.4.1 and Table 3.9 (`pool/ch09_what_next/01-s-measurement-priority-ordering.md`, `src/t_tables.py` T9_1).
  - §3.5 (`theses/a/discussion.md`).
  - Conclusion 5 (`theses/a/conclusions.md`): *"worth several times what the same station is worth as a one-off calibration"*.
  - §A.9 / §A.15 (`pool/ch07_making_sure/15-s-like-for-like.md`, `12-s-summary-established-results.md`): *"more than half … about a tenth"*.
  - Appendix A lead (`theses/a/appendices.md`): *"worth several times more"*.
  - Summary.
- **The problem:** §A.5.4 states that *"a difference of medians may be shown to describe the data and is never reported as an effect."* CONTEXT §5 and F.138 say: paired day2 − cal2 = **+20.5 [15.3, 37.5]**, *"never '53 vs 11'"*. Recomputed here from `ladder_v2/review_k_full_percity.csv` (86 cities): the paired median difference is **20.46 points**; the per-city ratio day2/cal2 has a median of **1.84**, not "several times"; and in 3 cities recalibration beats the same-day reading. The two medians are individually correct, but the implied effect, a gap of about 42 points, is twice the paired one.
- **Proposed wording:** *"Read daily, two stations cut daily error by 53.3 per cent; paired within city, that is 20.5 points (15.3 to 37.5) more than the same two stations used only to recalibrate."* Replace "several times" with *"roughly twice as much (median per-city ratio 1.8)"*, or drop the ratio. Add the paired value as a claim token (it is not in `claims.json`).

### B2. Two different night-to-midday definitions are quoted side by side
- **Where:** §3.2.3 (`theses/a/cea_reference.md`), "Correcting the daily cycle": *"the night-to-midday ratio moves from 1.12 to 0.79 against the station's 0.78"*, and then *"The delivered anchor … runs 0.77 times midday at night on the station's held-out hours, against 0.69 at the station"*. Table 3.8 adds a third station value, 0.72, and §3.1.2 gives 0.805.
- **The problem:** these use different windows. `kandy_diurnal_cea_scenario.py` uses night 00–05 against midday 11–15 (station 0.78). `kandy_cea_reference_check.py` uses 00–04 against hour 14 (station 0.69). The 0.72 is the second definition after screening, on matched hours. The 0.805 is a 2023 basin mean on the figure's windows. For "the station's held-out hours", the reader sees 0.78 and 0.69 two paragraphs apart with no explanation. The morning-peak values (1.66 against 1.95) differ for the same reason.
- **Proposed fix:** name the window on first use in each paragraph, for example *"(night 00–05 h over 11–15 h)"* and *"(00–04 h over 14 h)"*, or report only one definition in §3.2.3 and keep the rule-check numbers in the spec reference.

### B3. "The seasonal cycle is the best-supported property", but at the one reference station it is the weakest-supported timescale
- **Where:** Conclusion 3 (`theses/a/conclusions.md`): *"The seasonal cycle is the best-supported property"*. Summary: *"The seasonal cycle is the best-supported property"*. §3.5 (`theses/a/discussion.md`): *"strongest for the seasonal cycle, weaker for the daily cycle, and weakest for individual days"*.
- **The problem:** at the CEA station (§3.2.3), calendar-month climatology r = **0.66** (`cea.del.climatology_r`) and individual-month r = **0.49** (`cea.del.monthly_r`). The within-month daily r is **0.73**, or 0.75 held out. So at Kandy's only reference record the ordering is reversed: day-to-day within the month is better supported than the seasonal cycle. The "best supported" claim rests on the ten cities, where the seasonal cycle is inherited from the anchors (F.135), on the in-sample sensors and on NBRO (0.77). The station's month coverage is uneven because of the 2021–22 gap, which is a legitimate caveat, but the thesis does not mention the 0.66 in any of these summaries.
- **Proposed wording (conclusion 3):** *"The seasonal cycle is carried from the anchor stations: …no better than the anchors' own climatology. At the Kandy regulatory station it is matched less well (calendar-month correlation 0.66, on unevenly sampled months) than the day-to-day sequence within the month (0.73)."* Drop "best-supported" in the summary.

### B4. "Credible on days the sensors reported", although the reference station shows the opposite
- **Where:** Conclusion 3 (`theses/a/conclusions.md`): *"the daily sequence is credible on days the sensors reported and much less so on the many days they did not."* Table 4.1 (`src/t_tables.py`): *"better supported on days the sensors reported; weak on other days"*. §3.5: *"best supported on the days its sensors reported"*. §3.2.2 (`theses/a/kandy_daily_record.md`): the NBRO split *"reproduces, at Kandy, the pattern found on the ladder"*.
- **The problem:** §3.2.3 and F.130 report daily r **0.54 on the 308 days the sensors reported against 0.61 on the 550 days they did not** (`cea.del.sensors_reported.r`, `cea.del.sensors_absent.r`), and conclude *"Agreement with this record therefore does not depend on the anchor sensors being present."* The NBRO split (0.608 on 92 days against 0.334) points the other way, and the thesis never reconciles the two. The reference instrument should carry more weight than a digitised record from an unknown instrument.
- **Proposed wording:** *"On the ladder the deployed anchor is much stronger where its stations observed the period; at Kandy the evidence is mixed: the national record agrees better on days the sensors reported (0.61 against 0.33), the regulatory station does not (0.54 against 0.61)."*

### B5. Exceeding a lower bound is read as "the model may be high"
- **Where:** §2.2.7 (`pool/ch06_the_model/06-s-partition-constraint-rather-than.md`): *"…may be high against the urban increment"*. §3.2.4 (`theses/a/local_fraction_measured.md`): *"the urban-increment comparison indicates that it may be high"*. Conclusion 2: *"indicates that it may be high"*. Table 4.1 and the summary: *"the model may be high"*.
- **The problem:** 0.36 [0.25, 0.46] is described in the same sentences as a **lower bound**, because every regional town has its own local emissions. A model value of 0.53–0.56 above a lower bound is what a correct model would show, so the comparison carries no evidence that the model is high. The pre-registered rule's label "high" can be reported as a label, and §3.2.4 does add the right caveat, but conclusion 2, Table 4.1 and the summary drop it. A related gap: the thesis calls 0.505 "a bound set by the constraint" (§1.2.3, §2.2.7, §3.5, §C.1.2) without saying in which direction. B ≤ (1−F_min)·min T gives a lower bound on f for a given T, and §C.1.1 adds that the noisy single-hour minimum biases it upwards. Stating the direction would make the comparison with 0.36 readable.
- **Proposed wording:** *"The model (0.53 at that cell) agrees with the tracer estimate and lies above the urban-increment lower bound, as it must if correct; the rule fixed in advance labels that comparison 'high', but a lower bound cannot show that the model is too high."*

### B6. The Hantana sensor is "not on the ridge" in one section and "the ridge sensor" in two others
- **Where:** §2.1.2 (`pool/ch04_what_there_was/02-s-data-streams-their-uses.md`): *"Both sit on or near the valley floor, not on the ridge"*. §2.2.8 (`pool/ch06_the_model/07-s-excluded-processes-known-limits.md`): *"it pools a valley sensor with a ridge sensor"*. §3.2.3 (`theses/a/cea_reference.md`): *"the ratio of the station to the ridge sensor at Hantana"*.
- **The problem:** these contradict each other. Gotcha #49 (Hantana ≈ 738 m on the lower southern slope; the range itself rises to 1,297 m) supports §2.1.2.
- **Proposed wording:** *"a valley-floor sensor with a slope sensor about 240 metres higher"* and *"the Hantana slope sensor"*.

### B7. "Four published records qualify … three records from low-cost sensors", but Table 3.2 has one
- **Where:** §2.3.1 (`theses/a/validation_design.md`): *"Four published records qualify … and three records from low-cost sensors, each carrying its own calibration"*. §2.3 (same file): *"Kandy has three local PM2.5 records"*.
- **The problem:** Table 3.2 lists one independent low-cost record (Attanayake). The Dhammapala record is marked *"an input to the model (one of its two anchor sensors)"*. The Senarathna/KOALA record is, by the hard rules, a consistency anchor and not independent. Table 2.2 lists more than three local records.
- **Proposed wording:** *"Three records qualify, alongside the later record of the regulatory station: the national research organisation's monitor for two years and one calibrated low-cost record; a third published low-cost record comes from one of the model's own anchor sensors and is shown for completeness only."*

### B8. "The hourly figure is the smaller", when both are printed as 1.07
- **Where:** §3.1.1 (`pool/kandy/field.md`): *"Averaged over a month the corresponding between-cell ratio is 1.07, and within a single hour it is 1.07. The hourly figure is the smaller because…"*. §B.4 (`pool/ch08_where_it_stops/07-s-matched-support-model-close.md`): *"lowest at the hourly window and rises slowly"*.
- **The problem:** `decomp/kandy_contrast_by_window.csv` gives 1.0701 (hourly), 1.0717 (monthly) and 1.0726 (annual). The difference is 0.002, invisible at two decimals and too small to need a physical explanation. As printed, the sentence contradicts its own numbers.
- **Proposed wording:** *"…and within a single hour it is also 1.07: the field's contrast barely depends on the averaging window, unlike the station networks of Section B.4, whose contrast falls as the window lengthens."*

### B9. The closing paragraph of the discussion carries a pre-refit diagnosis
- **Where:** §3.5, last paragraph (`theses/a/discussion.md`): *"the field is a well-founded account of when Kandy's air is worse … with nights that run too high relative to midday"*.
- **The problem:** after the F.137 refit, §3.1.2 says *"In the delivered field the night is the daily minimum"*. The held-out night/midday is 0.77 against 0.69, still slightly high but no longer the 1.17 that "too high" described. "Well-founded account of when" also sits uneasily with F.139: on held-out days there is no day-to-day skill beyond season by squared error.
- **Proposed wording:** *"…the field is a defensible account of the seasonal and daily timing of Kandy's air, tracking the regulatory station day to day about as well as scaled reanalysis, on a level anchored to one regulatory station, with nights still slightly above the station's…"*

### B10. "Orderings of information sources confirmed across many cities"
- **Where:** §2.3.5 (`theses/a/validation_design.md`): *"What transfers to Kandy is therefore a procedure … and orderings of information sources confirmed across many cities"*.
- **The problem:** F.124 / CONTEXT §8: the registered ordering is a construction artefact; *"no ordering of station types was established"* (summary, §3.4.1, §A.15). What was confirmed is how a reading is *used* (same-day against calibration), not an ordering of sources.
- **Proposed wording:** *"…and the finding that a reading used on the day is worth far more than the same reading used as a calibration, which held across many cities; no ordering of station types is transferred."*

### B11. The interval is "conservative for a cell mean" in §3.2.7 and Table 4.1, but §C.2 says the opposite
- **Where:** §3.2.7 (`pool/ch07_making_sure/09-s-interval-calibration.md`): *"the interval is now sized for a point like the station and is conservative for the mean of a cell"*. Table 4.1 (`src/t_tables.py`): *"conservative for a cell mean"*. Against that, §C.2 (`pool/ch07_making_sure/09b-s-external-representativeness.md`): *"The delivered interval is unaffected, because its width comes from the temporal anchor's conformal quantiles … The delivered interval describes an areal quantity, and it understates point-level uncertainty."*
- **The problem:** §C.2 predates the F.137 widening, and the two passages now contradict each other. "Conservative for a cell mean" is also an inference that no observation tests: there is no cell-mean truth, and the episode and south-west monsoon misses (0.77 and 0.71) are level errors that a cell mean would share.
- **Proposed wording:** in §C.2, *"The delivered interval's width now includes a widening fitted on the regulatory station (Section 3.2.7), which absorbs part of the point-to-cell error at that one site…"*. In §3.2.7 and Table 4.1, replace "conservative for a cell mean" with *"probably wider than needed for a cell mean on ordinary hours; untested for a cell mean, and too narrow on episodes even at the point"*.

### B12. The marine "fixed clean floor" of 6.5 is not what the delivered background carries
- **Where:** §2.2.3 (`pool/ch06_the_model/01c-s-regional-background.md`): *"Marine arrivals … take a fixed clean floor (Appendix F lists the value)"*. Appendix F (`pool/ch11_appendices/00-app-constants-configuration.md`): *"marine background floor | 6.5 … background on six-hourly arrivals classed as marine"*.
- **The problem:** recomputed from `B_background_hourly_{y}_v2.parquet` with the production class assignment (sub-daily origin), the delivered background on marine hours averages **4.9 / 4.5 / 4.1 / 3.8 / 5.5 µg/m³ (2019–2023)**. That is below the stated "floor" every year, because the GEOS-CF modulation and the coherence cap act after it. The 6.5 is the pre-cap class level, not a floor on what is delivered. (§2.2.2's statement that β moves f "only through the fixed marine floor" is right about the mechanism.)
- **Proposed wording:** *"Marine arrivals take a fixed clean level (6.5 µg/m³ before the daily modulation and the cap; the delivered marine-hour background averages 3.8 to 5.5)"*. In Appendix F, change "floor" to "class level".

### B13. The abstract presents "measured 0.36 to 0.53" as a range
- **Where:** abstract (`theses/a/front.md`): *"the local increment (0.505 of the total; measured 0.36 to 0.53)"*.
- **The problem:** §3.2.4 says *"The two routes are not the ends of an identified interval"*. One is a lower bound and the other a separate two-sided estimate (F.134 addendum). The abstract's "0.36 to 0.53" reads as a measured bracket. CONTEXT §3 uses the same phrase and should be corrected at the same time.
- **Proposed wording:** *"(0.505 of the total; at the city-centre station a measured lower bound of 0.36 and a tracer estimate of 0.53)"*.

### B14. The interval on the change in daily error "includes no improvement"
- **Where:** §3.2.3 (`theses/a/cea_reference.md`): *"…and the interval on the change in daily error includes no improvement."*
- **The problem:** the interval is −21 % [−33, +7]. It includes zero, so improvement is *not established*. As written, the sentence reads as "contains no improvement", the opposite meaning.
- **Proposed wording:** *"…and the interval on the change in daily error (−33 to +7 per cent) includes zero, so no improvement is established."*

### B15. Cross-references that point to the wrong section
- **Where and what:**
  - §3.2.1 (`pool/ch07_making_sure/08-s-checks-kandy-carry-weight.md`): the tropical satellite-level spread *"8.5 … 26.3 per cent … (Section 3.1.1)"*. §3.1.1 contains neither number; they appear nowhere else in the thesis.
  - §3.2.5 (`pool/ch07_making_sure/07-s-model-across-ten-cities.md`): *"The spread down the diurnal column … Section 3.2.1 returns to it"*. §3.2.1 does not discuss it.
  - §D.1.1 (`pool/ch07_making_sure/10-s-independent-chemical-check.md`): *"a result since retracted (Section A.5)"*. The retraction is in §A.12.
  - §4.2.6 (`theses/a/future_condensed.md`): *"the variation lives inside the cell (Section B.6)"*. The within-cell result is in §B.3; §B.6 is the radius result.
- **Proposed fix:** point the `{{ref:}}` targets to `s-kandy-model-rung` or the level-range source, `s-interval-calibration`/§3.2.2, `s-recommendation-inverts-tropics`, and `s-reason-change-support` respectively.

---

## C. Over-claims

### C1. "The opposite is measured"
- **Where:** §B.3.1 (`pool/ch08_where_it_stops/06-s-reason-change-support.md`): *"Section 1.3.1 establishes that it is fine and the variation is large, because a single instrument on a single protocol recorded a factor of 27.5 over three hundred metres … nothing in it should be read as claiming that Kandy's air is uniform below a kilometre. The opposite is measured."*
- **The problem:** §3.3.2 caveats the same pair: different days, PM10 not PM2.5, *"it does not isolate location as its only cause, and it does not validate any modelled PM2.5 contrast"*. §B.3.1 drops those caveats.
- **Proposed wording:** *"Section 1.3.1 gives evidence that it can be large: a single instrument recorded PM10 a factor of 27.5 apart at two sites three hundred metres apart, though on different days."*

### C2. "No product built from the available covariates would be" correct
- **Where:** §A.15 (`pool/ch07_making_sure/12-s-summary-established-results.md`): *"Section 3.3 gives the measurement showing that it is not, together with the reason no product built from the available covariates would be."* Conclusion 4 (`theses/a/conclusions.md`): *"no model built from freely available covariates recovers it"*.
- **The problem:** §3.3.6 puts this under **"Not established"**: *"The evidence does not exclude a better construction; it bounds how much better a learned one was able to be"*. §B.1 adds that the benchmark *"is not a mathematical upper bound"*.
- **Proposed wording:** *"…and bounds, on the covariates assembled, how much any tested model family could improve on it (0.13 in rank correlation)."*

### C3. "Any health statement should use the weighted figure"
- **Where:** §3.1.4 (`pool/ch07_making_sure/11-s-exposure-weighting.md`).
- **The problem:** the +6 % uplift depends entirely on the assumed spatial pattern (CONTEXT §7: *"an assumed-pattern quantity"*). F.140 finds the pattern adds nothing detectable at the station, and F.142 finds the uplift is 5.2–6.5 % across κ. The sentence makes a pattern-dependent figure the mandatory basis for health statements. Conclusion 2 does caveat it, but §3.1.4 does not.
- **Proposed wording:** *"…an uplift of about 6 per cent over the area mean (5 to 7 per cent across the tested confinement strengths), which rests on the assumed spatial pattern; a health statement should report both."*

### C4. "A gate that refuses to build when prose and data disagree"
- **Where:** summary, final section (`summary/summary.md`).
- **The problem:** the gates check that token values match their sources. They do not check what a sentence says about the value. Findings A3, A6 and B8 in this audit pass every gate with all numbers current. E.1 in the thesis describes the gate correctly; the summary overstates it.
- **Proposed wording:** *"Every value is regenerated from source at each build, and the build refuses to proceed if any stored value has drifted from its source."*

### C5. The summary's interval sentence omits where the interval fails
- **Where:** summary: *"The interval … was widened on the same early years and now contains 87.1 per cent."*
- **The problem:** CONTEXT §8 retires bare coverage statements. F.140: 0.77 above 35 µg/m³ and 0.71 in the south-west monsoon. Conclusion 3 and §3.2.7 carry this; the summary does not.
- **Proposed wording:** append *"…close to nominal on ordinary hours, but too narrow on pollution episodes (77 per cent) and in the south-west monsoon (71 per cent)."*

### C6. "Far better than by the free composition prior" covers both cycles
- **Where:** abstract (`theses/a/front.md`): *"the seasonal and daily cycles are reproduced … far better than by the free composition prior"*.
- **The problem:** this is true for the daily cycle (0.899 against 0.160, F.135 addendum). For the seasonal cycle it is +0.07 (0.984 against 0.915).
- **Proposed wording:** *"…the daily cycle far better and the seasonal cycle somewhat better than by the free composition prior"*.

---

## D. Gaps an examiner would raise

### D1. The December 2022 episode is not checked against the regulatory station, although it falls in the held-out window
- **Where:** §3.1.3 (`pool/kandy/field.md`).
- **The problem:** the station reported on the episode days (`decomp/kandy_cea_reference_check_daily.csv`). On 7 December 2022 it read **66.9** against the field's **48.6** at its cell (−27 %). It has no rows for 8–9 December. On 10–11 December it read **44.0 / 34.6** against **19.8 / 20.6**. These are held-out days (October 2022 onward). The section discusses the episode at length using only the model, while the one reference record shows the field under-predicting it. That is consistent with F.140 (all misses above 35 µg/m³ lie above the interval).
- **Proposed addition:** *"The regulatory station, held out for these days, read 66.9 µg/m³ on 7 December against the field's 48.6 at its cell, and about twice the field on 10–11 December: the field recognises the episode but under-states it, as the interval check of Section 3.2.7 leads one to expect."*

### D2. The recommendation to make one station "reference grade" ignores the reference station Kandy already has
- **Where:** §3.4.1 (`pool/ch09_what_next/01-s-measurement-priority-ordering.md`): *"Make at least one of them reference grade"*. Table 3.9 (`src/t_tables.py`). §3.5: *"A reference-grade instrument among the stations would add what no low-cost sensor can"*. Conclusion 5. Summary: *"with one of reference grade to settle the level and the humidity correction"*.
- **The problem:** the CEA AAQMS is a regulatory automated station already operating in the city centre, and it already sets the level. What the evidence actually calls for is (a) its documented method, siting and QA record, (b) co-location of the low-cost sensors with it (§4.2.1–4.2.2 says exactly this), and possibly (c) a second, rural reference for the background. As written, the recommendation reads as if Kandy has no reference instrument.
- **Proposed wording:** *"Bring the existing regulatory station's record into the estimate daily, document its method and siting, and co-locate the low-cost sensors with it; a second reference-grade site, upwind and rural, would settle the background."*

### D3. Table 4.1's day-to-day row leaves out the held-out baseline verdict
- **Where:** Table 4.1, "Day-to-day sequence" (`src/t_tables.py`, line ~546).
- **The problem:** the row quotes r 0.60 / 0.73 at the station and the ladder correlations, but not F.139: on held-out days there is no squared-error skill beyond season and the field is comparable to scaled CAMS. Conclusion 3 does carry this. Table 4.1 is "what each part can be used for", so it is the place a reader would look.
- **Proposed addition to the evidential-status cell:** *"…; on 250 held-out days comparable to scaled CAMS (0.54 against 0.57) and no better than climatology by squared error"*.

---

## E. Summary of counts

| severity | count | IDs |
|---|---|---|
| error | 12 | A1–A12 |
| misleading | 15 | B1–B15 |
| over-claim | 6 | C1–C6 |
| gap | 3 | D1–D3 |
| **total** | **36** | (A10, B1, B5 and B15 each cover several passages) |

**Highest-priority fixes, before the author's read:** A1 (a model quantity presented as a measurement, in the discussion and the summary), A2 (a bound computed from the retired f), B1 (the 53-against-11 effect, against the thesis's own pairing rule), A3/A6 (sentences whose numbers moved under them), A10/D2 (the thesis forgetting its own regulatory station), and B3/B4 (the reference station contradicting two headline gradings). A2 needs a rerun (species-partition summary) followed by a claims rebuild. Everything else is a prose edit, except B1 (one new claim token for the paired value) and D1 (one sentence from an existing file).

## F. Checks that found nothing wrong

- **Retired numbers (CONTEXT §8):** no "R² 0.581" presented as T(t)'s skill (§2.2.8 frames it correctly as a nowcaster); no f = 0.244/0.479/0.483 in prose (only inside A2's stale bound); no basin means 17–21; no "~90 % vehicular" (§1.3.1 withdraws it); no burden number; no Spatial CV 0.911; Chandigarh is "—"; "stations three to six" used throughout; registry counts appear only in Table G.1 (and match the register: 17 registrations, 110 predictions, 23 refuted); H4/H5 always quoted "as constructed"; "15/23" appears only as the registered first-pass reading, followed in the same section by the Holm-corrected 3/23.
- **CEA calibration and independence:** the 2019 → mid-2021 window is consistently described as fitted (Table 2.2, §2.2.2, §2.3, §3.2.1, §3.2.3, Table 3.4 note, conclusion 3). The 250 held-out days, the −1 % [−21, +20] level, the per-year −22/+9 % and the β interval all match F.132/F.141.
- **Abstract r 0.60 / 0.73 (all 858 days, calibration window included):** not an in-sample inflation. Correlation is invariant to the scalar β, and the daily-cycle refit left daily r unchanged (0.535 → 0.532, F.137). The held-out 0.54 is quoted alongside.
- **F.139 / F.140 / F.142 / F.143 wording** in §3.2.3, §3.2.7 and §3.2.8 follows the ledger's "say" sentences, including the CAMS non-independence caveat and the double-correction caveat on Table 3.8's hourly rows.
- **Ten-city spatial median 0.392:** recomputed from `results/figures/multicity/validation_scorecard.csv`. The median of the nine estimable cities is 0.392, which happens to be Kathmandu's value. That is not an error, and §C.3 already explains the single-source choice.
- **"Only two cities individually distinguishable" against "3 of 23 after Holm" (§B.5):** consistent. `reanalysis.json` gives 2 per density and 3 across densities.
- **Exceedance multiples** (2.7–3.4×; ≥ 2.4× across β), the basin-mean range 13.6–16.8, the background 7.57 (6.48–8.49), per-year f 0.490–0.525, the cap range 0.447–0.518 and the 48-h value 0.565: all consistent with CONTEXT §2/§3 and with each other (for example, 1 − 8.49/16.77 = 0.494).
- **The "two Kandy records disagree with each other by more than either disagrees with the model" sentence (§3.2.1):** checked on the 125 days both CEA and NBRO reported (NBRO 27.9, CEA 20.6, model at the CEA cell 16.7). It holds against the regulatory station and roughly holds against the annual NBRO comparison. Not listed.
- **Appendix G arithmetic** (14 scored registrations, 105 predictions, 4 with no refutations): it adds up.
- **Abeyratne seasonal corroboration (§1.3.1):** a weak "independent corroboration" (gases, different years, and the field's seasonal cycle is the sensors'), but defensible as worded. Not listed.

*Audit performed 2026-10-21 on the frozen build; no thesis file modified.*
