# Paper 1 reference draft: meaning-level audit (2026-10-21)

Scope: every file in `ai_reference_draft/` (front, 1.x, 2.1–2.12, 3.1–3.7, 4.1–4.5, 5, S1–S3, evidence map) and
`figures/CAPTIONS.md`. Read-only; nothing in the draft, code or data was changed.

**Verification status.** I checked each finding against `CONTEXT.md` (§4–§8), the ledger (F.115–F.124, F.138) or the
draft's own evidence map. I did **not** re-open the result JSONs under `modular/ladder_v2/` and `paper1_*`, because
the session's usage limit was reached first. Findings marked **[file-check pending]** need a look at the named file
before anyone acts on them. The rest rest on the ledger or CONTEXT text, quoted in the evidence column.

Severity: **S1** = a retired claim, or a wrong meaning in the abstract, conclusions or headline · **S2** = a wrong
meaning or an inconsistency in the body · **S3** = minor, or a cross-reference.

---

## S1 — fix before anyone reads the draft

**1. The abstract contrasts two unpaired medians, "53 vs 11", which the project has ruled out.**
`00_front/title_abstract.md`: "two by 53 % and five by 58 %, against about 11 % for any number used only as a calibration".
Also in 4.2 ("one station read daily reduced error by 42 %, two by 53 %…") and in the graphical-abstract caption.
Evidence: F.138 and CONTEXT §5 say: "Paired same-day − recalibration (k = 2) **+20.5 [15.3, 37.5]**, never '53 vs 11'."
Replacement: "Read daily, two stations reduced error by 20.5 points more than the same two stations used as a
calibration (paired within city, [15.3, 37.5])." The curve levels can stay as description, labelled as medians.

**2. The abstract gives two different numbers for "two stations read on the same day": 59 % and 53 %.**
`title_abstract.md`: "two stations read on the same day reduced error by 59 % [45, 69]" and, later, "two by 53 %".
Evidence: they come from two different estimators. The first is `L2s`: n = 100, fitted against stations 3–6 (§2.3.6).
The second is the k-curve: n = 86, full networks, fitted against the last two pool stations (§3.2.1, Fig. S1).
Replacement: keep one number in the abstract. Where both appear, say which estimator and panel each comes from.

**3. Retired spatial-curve claims are still stated as current.**
- §3.6 intro: "the smallest effect it can resolve is 0.28".
- §3.6.3: "which lowered the detection limit from 0.28 to 0.24".
- §3.6.2: "**Cities split** (X2, held): in 11 of 18 cities…".
- S2 footnote: "Detection limits … registered 0.28 … full records 0.24".
- Fig. 8 caption: "can resolve differences of about 0.28".
- Fig. 7(b) caption: plots the first-pass crossing k.

Evidence: CONTEXT §8 retires "15/23 cities cross", "limits 0.24/0.28" and "cities split". F.124(2) gives 3/23 (full
records) and 3/18 (registered) after Holm, and detection limits 0.35/0.51. The draft's own evidence map lists all of
these as RETIRED.
Replacement: lead with 0.51/0.35 and 3/18 / 3/23. Give the registered values only as "the registered rule gave …;
re-analysed, …". Change the S2 generator (`build_supplement_tables.py`) so the table and its footnote carry both. Fig.
7(b) should show the Holm-corrected crossings, or carry a caption warning.

**4. "Background outranks the first stations" is still written without "as constructed".**
- §3.1.5: "The background still outranked the first two stations, by 21.7 …".
- §3.1.7: "With full networks the background is, if anything, worth more."
- §3.1.6: "the ranking for guideline exceedances does not [depend on the learner]".
- Fig. 5 caption: "On the confirmation panel the background leads on both losses."
- Fig. 3 caption: titled "What each observation is worth" over H4/H5.

Evidence: CONTEXT §8 retires "background outranks the first two stations". F.124(1): "never say a background is worth
more than local stations; quote H1–H5 'as constructed'."
Replacement: "As constructed (calibration-only first stations against a same-day background), the background rung's
lead was 21.7 …". Do the same in every caption that shows H4/H5.

**5. Saturation "after one or two stations" is still stated without its qualifier in the methods and supplement.**
- §2.9.3: "Almost all of the value of a local network is in its first station; the second adds about a point and a denser network little more."
- S3.4: "the second station is worth about one point".

Evidence: F.124: "F.116's 'saturation after one or two stations' is a property of the recalibration". Read daily, the
second station adds **+4.48 [2.51, 5.91]**. §3.2.1 already says this; §2.9.3 and S3.4 contradict it.
Replacement: "Used as a recalibration, … +0.93; read on the day, the second station adds +4.5 [2.5, 5.9]."

**6. A data defect that affects the registered results is reported only for the post-hoc arm.**
§3.1.8 *Data quality*: CNEMC timestamps were stored as UTC but are China Standard Time, and about a third of CNEMC rows
are duplicated. The corrected run is given only for the like-for-like comparison.
Evidence: F.124 data-QA (2026-10-07) found both problems. The confirmation contains 12 CNEMC cities. §3.1.4 quotes
CNEMC-alone H4 at +63.9. §2.11 lists "Two data defects" and leaves this one out. A referee will ask whether H1–H5,
the k-curve and Fig. S1 were rerun on cleaned data.
Replacement: add the defect to §2.11 and §4.4. Either report the registered endpoints rerun with `--clean` as an
exploratory sensitivity, or say plainly that they were not rerun. **[file-checked 2026-10-21:** `--clean` exists only in `ladder_v2_review.py`; `ladder_v2_review_k.py` (the k-curve) and the registered scoring have no clean path, so the curve, H1–H5 and Fig. S1 were **not** rerun on cleaned CNEMC data. The draft must say so.**]**

**7. The registration counts disagree with the generated register.**
§2.10.1, S1 and the evidence map say "105 predictions … 66 held, 23 refuted, 6 not tested, 10 two-sided".
Evidence: CONTEXT §6, from the generated `docs/programme_test_register.md` (2026-10-20), says "17 registrations,
**110** predictions: 66 held, 23 refuted, 6 not tested, **15** two-sided/descriptive".
Replacement: regenerate S1 from the source of record (gotcha #94), so the two agree. Decide which file is authoritative.

## S2 — wrong meaning or inconsistency in the body

**8. The background–first-two exceedance difference is not "within one point".**
§3.1.8: "Every paired difference between the same-day arms lies within one point, on the ordinary day, for
exceedances, and prospectively". §4.2 repeats it, and so does the abstract ("stayed within one point").
Evidence: the draft's own table puts the exceedance difference on the confirmation panel at **−1.38 [−2.81, +0.23]**,
and the union interval reaches −2.49. The BG2/M2 − L2s differences are not shown at all.
Replacement: "within about one point on the ordinary day; within 1.4 points (intervals to −2.8) for exceedances."
Also tabulate every paired difference.

**9. Full networks: "ten or more stations", and "match" for an interval that excludes zero.**
- Abstract: "a background summarising ten or more stations".
- §3.1.8: "Two outer stations … match the first two stations (−0.84 [−1.43, −0.29] …)".

Evidence: F.124 says "outer set ~10 stations". It is a median, not a minimum. The −0.84 interval excludes zero.
Replacement: "about ten (median)". For −0.84: "within one point (−0.84, interval excluding zero)".

**10. The like-for-like comparison mixes populations with the confirmation headline.**
The abstract, §4.2 and §5 set 8.5 % / 41 % (confirmation, 72 cities) against 59 % (a union of 100 cities that
includes discovery). §3.1.8 also says that +13.7/+40.8/+22.6 "reproduce the confirmation", but those values are the
union's.
Evidence: F.124 gives the union at n = 100 and the confirmation alone as −0.15 [−0.82, +0.23], n = 61.
Replacement: in the abstract, quote the confirmation-only same-day values (+58.7, n = 61). Change "reproducing the
confirmation" to "reproducing the registered per-city effects (parity 2.8e-14)".

**11. The tropical spatial difference is misread.**
§3.6.5: "the point estimate favours the raster in the tropics".
Evidence: −0.22 [−0.45, +0.02] is a *difference of advantages*: tropical kriging−raster minus non-tropical. It does
not say the raster beats kriging in the tropics. §3.6.3 states that station estimators beat the raster at k = 3 in
all 7 scorable tropical cities. F.124(2c) uses the same loose wording.
Replacement: "kriging's advantage over the raster is smaller in the tropics by 0.22 [−0.45, +0.02]; not resolved."
**[file-checked 2026-10-21:** `reanalysis.json` S6 k = 3: `dz_kriging_minus_raster_diff` −0.220 [−0.446, +0.019], n 7 vs 21 — confirms it is a difference of advantages. **But** `reanalysis_city.csv` (d = z(E3) − z(E1), kriging − raster) at k = 3 is negative in **6 of the 7** tropical/deep-tropical cities (clusters 23, 48, 66, 100, 107, 123; positive only in cluster 5). §3.6.3's "station estimators beat the raster at k = 3 in all 7 scorable tropical cities" is therefore wrong for kriging; check which estimator §3.6.3 means before keeping it.**]**

**12. Table 3.4 ("pooled comparisons point the wrong way") overstates its own content.**
"Four times … pointed in opposite directions."
Evidence: rows 3 (+12.91 vs +0.14) and 4 (+13.5 vs +2.3) have the *same* sign. Only rows 1–2 reverse. Row 3 is also
labelled "stations 3–8", a retired range (CONTEXT §8; gotcha #92). Row 4 compares the as-constructed rungs (F.124).
Replacement: "Twice the paired comparison reversed the sign, and twice it shrank the effect by a factor of 6 to 90."
Check F.102 for the correct range in row 3. Mark row 4 "as constructed".

**13. A difference of medians is presented as an effect (the oracle arm).**
§3.7: "did worse than the admissible benchmark: median ρ of 0.048, 0.073 and 0.190" (against 0.301).
Evidence: the project rule (§2.5.1, gotcha #91) forbids this. No paired value is given.
Replacement: report the paired oracle − benchmark from F.105, or call these levels descriptive.

**14. "Adds nothing" is claimed from an interval that admits +9 %.**
§3.1.6: "a deep model reading two weeks of history adds nothing a tree model does not already extract".
Evidence: the GRU interval is +1.8 [−4.3, +8.9] (F.120). The draft's own rule (§2.5.4) is "undetectable, not absent".
Replacement: "no detectable gain (interval −4.3 to +8.9)."

**15. The GHAP-tilt contribution rests on a comparison now known to be produced by the rungs' construction.**
Contribution 3 and §3.4.2 say GHAP tilts the ranking, "which is the comparison a monitorless city most needs to get right".
Evidence: the tilt (−5.53) was measured on the as-constructed background − first-two difference (F.117 addendum).
F.124 shows that difference is produced by use, not by information.
Replacement: either measure the GHAP tilt like for like, or demote it from a contribution to an exploratory note on the
registered rungs.

**16. The draft disagrees with itself on the freeze commit.**
§2.11: "frozen at commit `ba0da66`". §2.6.2: "finally at `e6b744b`". §2.3 header: `ba0da66`.
Evidence: F.117 says frozen `e6b744b`.
Replacement: `e6b744b` throughout. `ba0da66` can be named once, as the first freeze.

**17. "Reach about 1 km" is over-read.**
§3.6.2: "**One station informs about 1 km** (X7)".
Evidence: F.124(2f) says "Reach ~1 km is the first distance bin's resolution". §3.6.4 already says so.
Replacement: "the reach is below the first distance bin (1 km), an upper bound on resolution."

**18. Discovery numbers disagree.**
- First-two gain on discovery: 21.8 % in Tables 3.1 and 4.1, but §3.1.7 says "from 22.4 % to 15.2 %".
- City-days: 30,327 in §2.1.1, but 28,930 in §2.5.2.
- §2.5.3 says "47 scored cities form 28 clusters", while ladder results cover 46.

**[file-checked 2026-10-21:** 22.4 % is `fullnet_discovery_original_summary.json` (reconstruction first2 median 22.43, the full-network code path on the original mirror); 21.8 % is the registered discovery summary `maiac_s21_b5_crossfit_c18_grid_dv2` (21.81). Both legitimate, different paths: §3.1.7 must name its source. Scored results are **46 cities in 27 clusters** (config `scored` 47; one dropped by the stream filter), so §2.5.3's "47 … 28 clusters" is wrong. The city-day counts (30,327 vs 28,930) were not traced — still pending.**]**

**19. The discovery H1 interval may contain band medians, not interval limits.**
Table 3.1 gives discovery H1 as +21.8 [**10.5, 52.9**]. §3.2.3 and §4.1 give the band medians as 52.9 % (deep tropics)
and "10.5 to 18.1 %" (other bands). Two coincidences at once are unlikely.
**[file-checked 2026-10-21: no error.** The pooled cluster-bootstrap interval is [10.48, 52.85] and the deep-tropical median is 52.85: a percentile of bootstrap medians lands on an individual city's value, so the coincidence is real. Keep the interval; a footnote saying so would pre-empt the referee.**]**

**20. X10 is described differently from its rule.**
§3.6.2: "TabPFN given coordinates was worse, not better, than without them (X10)". S2 quotes the rule as "E9 beats E8"
(adding the kriging feature).
Replacement: check `rqn4y`/`26hp8` and use the registered meaning.

**21. The narrowing quoted in §3.1.5 does not match a reader's arithmetic.**
§3.1.5: "Its lead narrowed by 2.8 and 6.4 points". From Table 3.2, a reader computes 24.6 − 21.7 = 2.9 and
59.3 − 45.4 = 13.9. The values in the text are presumably paired.
Replacement: say "paired change …" explicitly. **[file-checked 2026-10-21:** the results file gives paired changes H4 −2.83 [−6.34, +3.92] and H5 −6.43 [−13.05, +3.92] (rich − base), both intervals including 0; the draft should say "paired change, interval including zero".**]**

**22. The recalibration rung is described wrongly.**
§3.3: "carries no daily information at all … it cannot tell one day from the next".
Evidence: a + b·ŷ₀ still varies daily through ŷ₀. What it lacks is a same-day *observation*.
Replacement: "adds no same-day observation; its daily variation is the free estimate's."

## S3 — minor

23. The section order is 3.6.3 → **3.6.5 → 3.6.4**. §2.7 cites deviation D-8 as "Section 2.9"; it is in 2.10.
    Placeholders "Section 3.x" (§2.3.3 ×2), "Section 4.x", "Section 2.x" and "Table 3.x" remain.
24. §2.7's STATUS line says "Results for this design do not exist yet". They do (F.119/F.123).
25. S3.4 says "Three defects" and then lists four.
26. §3.7 compares published land-use regression R² (0.43–0.83) with transfer Spearman ρ ≈ 0.3. These are different
    metrics and different designs. The comparison needs a caveat, or should be dropped.
27. §3.7: "no admissible method improves … by more than about 0.1 to 0.2", but the upper bound of E3's interval is
    0.355. Scope the sentence to the advantage tests.
28. The README lists `06_statements.md`, `07_figures_tables.md` and `91_references_needed.md`. None exists, so the
    AI-disclosure and data-availability statements are missing.

## Gaps a referee will raise first

- **The competitor is not cited.** §1.2 says "nobody has measured …", but EGU26-9786 is not cited (CLAUDE.md Pending
  0.5). It must be cited and positioned before submission.
- **The title is not the current one.** The draft is titled "Declared information budgets: …". The current direction
  (F.138) is "What each additional air-quality station adds to daily PM2.5 estimates from free data". The headline
  result is the post-hoc station-count curve, while the registered part is the ladder.
- **The draft confirmation registration is never mentioned.** The paper's strongest claims (42/53/58 %, same-day vs
  calibration) are post hoc. The draft does not say that a confirmation is drafted for them (93 reference-grade
  cities, power H3 0.86/0.76). Nor does it give the mechanism (residual coherence ranks the first-station gain at
  Spearman 0.90) or the cost per point (station 2 costs 9× station 1).
- **The low-cost/reference mix behind the 58 % is not separated.** The CNEMC level is 70.8 % against 52.4 % for other
  networks (F.124), so gains should be reported by network. The abstract gives one pooled number.
- **Cost is declared "not modelled" in §4.4,** but F.138 WP5 has an illustrative cost-per-point analysis.
- **The background is internal (same network).** This is stated in the limitations, but the abstract says only
  "same-network background series" and never what that means for a city that buys a regional monitor.

## Counts

S1: 7 · S2: 15 · S3: 6 · referee gaps: 6. Of the 28 numbered findings, 6 depend on a result-file check that was
not done.

## Checks that found nothing wrong

- H1–H5 and M1 confirmation values and verdicts (Table 3.1) match F.117.
- The like-for-like table (§3.1.8) matches F.124 (+58.8/57.7/57.2/59.0; −0.22; −0.11; +0.03).
- Leave-one-network-out values (+13.3/42.5/25.9; −0.21) match F.124.
- Robustness tables 3.2 (b379r, jea58, mhgna) match F.118, F.120 and F.122. H4 under TabPFN is correctly shown as unresolved.
- The bounded spatial nulls (Table 3.5) and X5 erratum values match F.111, F.124 and the evidence map.
- The deep-tropical inversion (4.2×) and the GHAP "halving" are correctly reported as retired.
- No "R² 0.581", f values or Kandy-field numbers leak into Paper 1.
- "Stations three to six" is used correctly everywhere except Table 3.4 row 3.
- No claim says the tropics or Kandy are confirmed. §4.2 and §4.5 keep them as hypotheses.
- No causal over-claim was found. "Reference-grade" is not misapplied; the ladder correctly says low-cost sensors were used uncalibrated.
