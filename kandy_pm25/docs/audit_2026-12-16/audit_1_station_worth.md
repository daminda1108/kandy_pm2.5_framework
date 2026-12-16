# Audit 1 — "What a monitoring station is worth" (hostile referee, 2026-12-16)

Scope: contribution 1 of Paper 1. Claim: across 86 cities, one same-day station cuts the daily error of the sensorless
city-mean estimate (Bud0) by ~30 %, two by ~46 %; almost all of it is representativeness × uptime; CNEMC 58 %, mixed
19 % at k = 1 (F.174, F.181; draft `00_front/title_abstract.md:26`, `03_results/3.2_redundancy_and_saturation.md:18-35`).

Everything below was recomputed read-only from the stored frame (`ladder_v2_confirm.union` on `fullnet/mirror_full`)
and `review_bud0_full_loco_b5.parquet`. Audit scripts and outputs (not in the repo):
`C:\Users\levi08\AppData\Local\Temp\claude\s\247379704668\scratchpad\audit_p1\` (`baselines.py`, `stats2.py`,
`coloc.py`, `uptime.py`, `meta.py`; CSVs `baselines_percity.csv`, `percity_audit.csv`, `coloc_percity.csv`,
`coloc_pairs.csv`). **Parity:** my re-implementation reproduces `p1decomp_percity.csv` `null1` to 7.1e-15 and `cov1`
to 1.1e-16 on all 86 cities, so the numbers below are on exactly the published frame, splits and Bud0.

## 1. Verdict

**Major revision, close to reject in its current form.** The arithmetic is correct and reproducible, and the numbers in
the ledger, the JSON outputs and the draft agree. But the headline percentage is a statement about how weak the
comparator is, not about what a station is worth. Bud0's daily RMSE is 0.94 of the city's own day-to-day standard
deviation (median). It is worse than a constant equal to the city's true mean in 38 of 86 cities. Against comparators any
monitoring agency would actually use, the one-station gain is roughly a third of the headline:
- against yesterday's network mean, +9 % (+3 % for reference-only networks);
- against per-city scaled CAMS, +12.5 %;
- against a cross-fitted monthly climatology, +19 %.

The estimand is network self-consistency: a random station predicting the mean of other random stations in the same
archive "cluster". Bajgain et al. (2026) already published this estimand, and it is the core of EPA/Defra redundancy
assessment. The "representativeness × uptime" decomposition is largely an identity. The panel is effectively ~45
countries, with 12 CNEMC cities forming one network. The cluster labels split five countries in two, 96 station pairs
are collocated, and some "cities" are 190 km regional networks. The direction of the result, that same-day reading
beats calibration-only use, survives. The magnitudes, the novelty claim and the generalisation to a sparse city like
Kandy do not.

## 2. Defects

**D1 (fatal for the headline number). Bud0 is a strawman comparator; the % gain is mostly Bud0's weakness.**
- Evidence: median RMSE(Bud0) 13.2 vs median SD of the held-out network mean 10.15; ratio median **0.94**.
- RMSE(Bud0) > SD(obs) in **38/86** cities, so Bud0 is worse there than the oracle constant city mean.
- Bud0 uses met + static geography + AOD only (`ladder_v2_confirm.union`; frame columns). It has no chemistry-transport
  product, no precipitation and no persistence.
- Recomputed on the common day set, all two-fold time-cross-fitted where fitted (`baselines.py`). Median over cities,
  network-cluster bootstrap 95 %:

| comparator (instead of Bud0) | comparator vs Bud0 | **one station vs comparator** | two stations vs comparator |
|---|---|---|---|
| Bud0 (as published) | — | +27.6 (null1 +26.8 [17.2, 41.7]) | +41.6 |
| Bud0 affine-recalibrated per city (cross-fitted) | +10.6 | **+14.8 [8.8, 29.7]** | +28.7 |
| CAMS NRT scaled per city (cross-fitted) | +14.5 | **+12.5 [7.1, 29.3]** | +28.0 |
| monthly climatology of the network (cross-fitted) | — | **+19.5 [10.8, 29.2]** | +35.6 |
| yesterday's network mean (persistence) | **+28.0** [17.3, 43.5] | **+9.3 [1.3, 21.4]** | +19.0 |

- Yesterday's network mean alone beats Bud0 by as much as one same-day station does (+28.0 vs +27.6).
- By family, against persistence: CNEMC +53.5, reference-only **+3.0**, mixed +6.7. Excluding CNEMC: +5.4 vs
  persistence and +10.2 vs scaled CAMS.
- The headline "30 %" is therefore not a property of the station; the scale-free reading is "a station explains X % of
  the variance left by comparator C", which depends on C.
- Redo: report the curve against a ladder of comparators (D-design §4). Make the primary comparator the best
  operational sensorless one (scaled CAMS, or CAMS + met MOS trained LONO). Report persistence as the
  "network already exists" reference.

**D2 (major). The estimand is network self-consistency, and it is not new.**
- Target = mean of a random third of the archive cluster's stations. Predictor = another random station of the same
  cluster. Median r = 0.925 (`p1decomp_summary.json` `repr_r1`).
- This is what averaging correlated stations must give: covered-day gain 81 %, i.e. 1 − (0.53)² ≈ 0.72–0.81 from
  `repr_ratio1` 0.53.
- It measures how homogeneous a network is, not accuracy against the true city exposure. Sites are not population- or
  area-weighted, and the target inherits every siting bias of the network (traffic-heavy networks, `oaq_AM_14`
  stations 3.8 km apart vs `oaq_KR_1` 188 km apart).
- Bajgain et al. 2026 (ACS ES&T Air 3(10):2513–2525, doi 10.1021/acsestair.6c00035) do exactly this: random
  sub-network means vs the full deployed-network mean for daily and annual averages, in Dhaka, Lucknow and Chicago.
  Martuzevicius et al. 2005 (Cincinnati; 13 → 8 sites, 9 % precision loss) and the 40 CFR 58 App. D / §58.10
  five-year network assessments (redundancy by inter-site correlation) are the regulatory form of the same question.
  Kriging/fusion literature (e.g. Berrocal-type downscalers) gives the model-based version through prediction
  variance.
- The draft cites none of these as the prior art for the curve.
- Redo: position the contribution as the *cross-network comparison against a sensorless comparator*, which is the
  part not in Bajgain. Cite and differentiate Bajgain 2026, the Cincinnati work, the EPA assessment guidance and
  kriging-variance network design.

**D3 (major). "Representativeness × uptime" is largely an identity, and the ledger contradicts itself.**
- `raw1_covshare` = 1.000 [1.000, 1.000] by construction. In `ladder_v2_review_k_fix.preds`, `raw{k}` falls back to
  Bud0 on uncovered days and `combine(Bud0, Bud0, w)` = Bud0, so ΔSSE there is exactly 0.
- `raw − null` +0.53 only says the cross-fitted weight is close to 1.
- So the decomposition shows by definition that the gain is the station's reading on covered days. The decomposition
  is not an empirical finding.
- F.181 states that 94 % of `day_1`'s reduction is on covered days, and that uptime is therefore "not material"
  under the spec rule (spec line "if the covered-day share of ΔSSE is < 0.8 … uptime is material"). The same entry,
  and the briefing, then say the curve is "representativeness × uptime" and that "the gap between 81 % and 29.5 % is
  the uncovered days". Both cannot be the reading fixed by the spec. The covered-day share metric cannot detect
  uptime at all.
- The real uptime evidence is the across-city Spearman null1 ~ cov1 = **0.76**: coverage is the main moderator.
- "Uptime" is also not instrument downtime. For the k = 1 station, missing scored days are mostly within its record
  span (median 8.6 % of days; mixed networks 14.8 %), not outside it (median 0 %). Most gaps come from the ≥ 18-hour
  completeness rule (E5) and from low-cost-sensor gaps. A 12-hour LCS day is discarded rather than used.
- The fallback choice drives the number. Carrying the station's last value forward ≤ 3 days gives +25.9 vs +26.8,
  about the same. Any comparator other than Bud0 on gap days changes the totals (table above).
- Redo: drop the covshare metric. Report the gain conditional on covered days (the representativeness term) and the
  coverage separately. Model the total explicitly as MSE ratio ≈ 1 − c·(1 − ρ_C). Report the coverage distribution
  under several completeness rules (≥ 18 h, ≥ 12 h, ≥ 75 % of hours).

**D4 (major). Effective N, and broken clusters.**
- The 86 cities: 12 CNEMC (one network, one bootstrap cluster) and 74 OpenAQ.
- In `p1decomp`/`review_kfix`, `meta.cluster` mixes full country names (discovery, from `city_meta`) and ISO codes
  (confirmation, `ladder_v2_confirm.confirmation_frame`). The result is **51 clusters, which are 45 countries
  after harmonising**: India/IN, Japan/JP, United States/US, United Kingdom/GB, Pakistan/PK, Australia/AU are each
  split, and two CN cities are labelled "CN" vs "China" outside the CNEMC cluster logic.
- The intervals barely move with harmonised clusters (null1 [17.2, 42.1] vs [17.2, 41.7]). The fault is in the code
  path (`ladder_v2_confirm.py:131` vs `src/modular/city_meta.py`), and any F-entry that relied on country clustering
  across the union is affected.
- With a median of country medians (each country weighted once), null1 is **23.2** [17.2, 30.1] and null2 33.7. The
  86-city median over-weights CNEMC: excluding it, null1 is 22.8 and null2 37.5.
- The "CNEMC 58 %" figure has **one** cluster behind it, so no between-network uncertainty is estimable. It is one
  network's internal coherence (r = 0.97, coverage 0.99), not a family effect.
- Redo: harmonise cluster IDs and assert it, by ISO-3166 code. Use network (provider) as the top cluster level.
  Report network-weighted estimates. Never quote a family figure from a single cluster as a family effect.

**D5 (major). Duplicates and collocation: the de-dup rule was too strict.**
- `ladder_v2_p1_decomp.dup_pairs` requires r ≥ 0.99 **and** ≥ 80 % values identical to 0.1 µg/m³, so it found 0 pairs.
- With station coordinates (OpenAQ, 74 cities): **96 station pairs < 100 m apart in 23 cities**, most at identical
  coordinates (median distance 0.000 km). 55 of them have daily r ≥ 0.9, and 5 are reference-vs-LCS pairs.
- Elsewhere, **299 pairs** have daily r ≥ 0.99 in 34 cities. Example: `oaq_AM_14` has 13 collocated pairs among 40
  stations; `oaq_ES_40` 11.
- A collocated twin can be the k station while its partner is in the held-out set, which inflates representativeness.
- CNEMC raw files carry 34.7 % duplicate station-hours and CST stored as UTC (F.124). The duplicates barely change the
  ≥ 18-h pass rate (98.8 % vs 97.7 %), but the full-frame runs (`review_kfix`, `p1decomp`) use the *uncleaned*
  `stations_cnemc`. The timezone shift misaligns CNEMC days with the UTC-day drivers and so degrades Bud0 for exactly
  the family with the largest gain.
- Redo: deduplicate by site: same coordinates or < 100 m merge to one site, averaging instruments, or keep the
  reference instrument. Use r ≥ 0.98 with |bias| < 5 % as a secondary rule. Apply the CNEMC `--clean` path in the
  primary run.

**D6 (major). "City" is an archive cluster, sometimes a region.**
- Median inter-station distance is 17 km, but `oaq_KR_1` 188 km, `oaq_JP_0` 187 km, `oaq_JP_3` 161 km, `oaq_TW_8`
  140 km and `2328` (US) 111 km.
- In those, the "city mean" is a regional mean and a random station's representativeness is a synoptic-scale quantity.
- The k-station-to-held distance has no association with gain (Spearman −0.03). With random draws the spatial design
  is not tested at all; the held stations are often nearby (median nearest-held distance 5.0 km).
- Redo: define the city by an urban-centre polygon (GHSL UCDB) and use only stations inside it. Report the network
  diameter as a covariate. Add a spatial-blocking arm where held stations are ≥ d km from the k stations.

**D7 (major). Generalisability to Kandy is not supported.**
- `preds()` requires a pool ≥ 10 after holding out a third, so **every city has ≥ 15 stations**; the per-city range is
  14–40 in the OpenAQ subset with coordinates.
- Kandy has one regulatory station and two low-cost sensors. Its "network mean" is not defined, and Bud0 there is not
  trained on comparable climates: deep-tropical cities number 12, mostly LCS, with null1 13.8 %.
- A dense-network property is being transferred to a city with no network.
- Redo: state the estimand as conditional on a dense network. For sparse cities, use an external truth (a reference
  station vs a held-out reference station only) or drop the Kandy implication.

**D8 (major). Low-cost vs reference mixing and confounding.**
- "Mixed" (48 cities) mixes LCS and reference stations without per-sensor calibration in this frame. Family is
  confounded with country, climate band, network diameter and coverage: mixed coverage 0.59 vs CNEMC 0.99.
- The family contrast (58 / 28 / 19) is mostly a coverage contrast (r with the network mean is 0.93 for mixed, close
  to CNEMC's 0.97).
- Redo: a reference-only primary analysis. Treat LCS as a separate, calibrated arm (EPA US-wide / Barkjohn-type
  correction, or OpenAQ per-sensor). Fit a moderator model with coverage, diameter, ρ and instrument class jointly,
  at network level.

**D9 (minor). The statistics are mostly sound but under-described.**
- Median over 21 splits, then over cities, is fine (gotcha #97). Shrinkage weights are cross-fitted across cities
  (`W.drop(index=c)`), with no target leakage found.
- Bud0 is leave-one-city-out. Leave-one-network-out is the right unit (F.124 L3: modest change). Static geography
  comes from the urban-centre grid (`--geo grid`), so it does not touch the stations.
- The % gain on RMSE is a ratio of medians-of-ratios. It is scale-free per city but dominated by RMSE(Bud0); report
  absolute RMSE too.
- Eight k values × three losses × families, with no multiplicity statement. Everything here is exploratory and
  unregistered: F.174 and F.181 were post hoc. The DRAFT registration is not lodged, so none of it can be called
  confirmed.
- The two-level bootstrap with one-city clusters (35 of 45 countries have one city) is effectively a city bootstrap.

**D10 (minor). Consistency.**
- Draft, ledger and outputs agree: raw1 29.50 [18.45, 45.38], raw2 45.47, raw3 52.06, raw5 59.77, raw8 64.77;
  marginal +9.15, +3.90; "second station > first" 18/86; rcal 11.3 → 14.7.
- "CNEMC 58 %, mixed 19 %" is `null1` by family (57.7 / 19.0), not `raw1` (59.3 / 19.6), so label which.
- The draft abstract also keeps "two stations read on the same day reduced error by 59 %" (four fitting stations) next
  to "30 %", two estimands in one paragraph.
- F.181's uptime reading contradicts its own fixed rule (D3).

## 3. What survives

- Used only for recalibration, stations buy little (rcal 11–15 %, the same as a cross-fitted affine recalibration of
  Bud0, +10.6 %). Reading a station on the day buys more, against every comparator tested, including persistence.
  The **ordering** "daily reading > calibration" is robust.
- Diminishing returns in k: the paired marginals fall steeply. Bajgain report the same, which supports rather than
  undermines the claim.
- The station reading's value scales with coverage (ρ_s = 0.76). That is a useful, operational message: uptime and
  completeness rules matter as much as count.
- Cheap free products (Bud0, scaled CAMS) explain little of the daily variance in many cities. That is a negative
  result worth stating.
- No leakage found in Bud0, the weight cross-fitting or the held-out target.

## 4. Redo design

**Estimand.** For city c with stations S, a reference "truth" T_c(t) = the area-weighted mean of de-duplicated
*reference* sites inside the GHSL urban centre (sites within 100 m merged). Predictor arms use k sites disjoint from T's
sites, with an optional spatial block of ≥ 2 km from every T site. Primary metric: ratio of daily MSE to comparator C,
reported both overall and conditional on covered days. Report coverage c_k and its identity
MSE ratio ≈ 1 − c_k(1 − ρ²_C).

**Panel.**
- Reference-grade only for the primary analysis. CNEMC cleaned (Asia/Shanghai, duplicates dropped). OpenAQ reference
  providers, AirNow, EEA, AirKorea, Japan, India CPCB.
- Cities = urban-centre polygons with ≥ 8 merged reference sites (so k = 1..3 with ≥ 3 truth sites).
- Cap the network diameter at 50 km. Report network diameter as a covariate.
- Report per-network counts. Pre-specify a network-weighted primary, with each network (CNEMC, EEA, AirNow, …)
  weighted once. Target ≥ 10 networks, ≥ 3 cities each where possible.
- LCS as a secondary arm, calibrated per sensor against a collocated reference.

**Baselines, all built leave-one-NETWORK-out or time-cross-fitted:**
1. Bud0 (as now);
2. CAMS (forecast, and reanalysis) scaled per city on a past year;
3. a CAMS + met MOS (LONO);
4. a monthly climatology of T from a past year;
5. persistence of T (yesterday), the "existing network" reference;
6. the trivial blend (geometric mean of normalised CAMS and GEOS-CF).

Primary comparator: the best of 2–3, chosen on a *prior* year, not on the scoring year.

**Arms.**
- raw_k with comparator fallback.
- raw_k with ≥ 12-h completeness (sensitivity).
- Recalibration-only.
- k stations chosen by the operator rule "longest record, most central", not only at random, since that is what an
  agency would install.

**Statistics.**
- Per city: median over ≥ 21 splits.
- Across cities: a hierarchical model (network → country → city) for the log MSE ratio, or a network-level cluster
  bootstrap with harmonised ISO clusters (asserted). Cluster-t / wild bootstrap when there are < 15 networks.
- Report absolute RMSE beside the %.
- Holm across k × comparator for any claim of "> 0". Smallest effect of interest: 5 % MSE reduction vs the primary
  comparator.

**De-dup rules (pre-registered).**
- Same coordinates or < 100 m → one site.
- Daily r ≥ 0.98, |mean bias| < 5 % and ≥ 60 shared days → duplicate feed; keep the reference or the longer record.
- Report counts per city.

**Registration.**
- Lodge before touching any new network. Freeze the panel builder and the comparators, using a parity hash as in
  `ladder_v2_curve_confirm.py`.
- Confirmation on networks not used in discovery: hold out whole networks, e.g. EEA countries not yet used, AirKorea,
  CPCB.

**Compute split.**
- Locally (4-core box): panel build, de-dup, comparators 2–5, raw/recal arms, bootstrap. Everything here is numpy on
  daily series; this audit ran 86 cities × 21 splits in < 10 min.
- Kaggle: only the LONO Bud0 / MOS refits (5 seeds × N networks × LightGBM/HGB), and any hierarchical Bayesian fit
  if NumPyro is used at scale.
- Downloads (CAMS history, new networks) in the night window.

## Sources consulted
- Bajgain et al. 2026, *How many PM2.5 sensors are needed to estimate daily and annual deployed-network mean
  concentrations…*, ACS ES&T Air 3(10):2513–2525 — https://scholars.duke.edu/publication/1920275
- Martuzevicius et al. 2005, *Evaluation and optimization of an urban PM2.5 monitoring network* —
  https://pubs.rsc.org/en/content/articlehtml/2005/em/b409163a
- 40 CFR Part 58 App. D, network design criteria — https://www.law.cornell.edu/cfr/text/40/appendix-D_to_part_58
- Defra UK-AIR PM2.5 monitoring requirements — https://uk-air.defra.gov.uk/pm25targets/overview/monitoring_requirements
- Population-health representativeness metric (Hong Kong) — https://pmc.ncbi.nlm.nih.gov/articles/PMC8162681
