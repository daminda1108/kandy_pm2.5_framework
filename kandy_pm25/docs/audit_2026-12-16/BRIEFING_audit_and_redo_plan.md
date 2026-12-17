# Audit of the three contributions, and the redo plan (2026-12-16)

Three independent hostile reviews, one per contribution, are in this folder (`audit_1_*`, `audit_2_*`, `audit_3_*`).
Their key findings were re-checked here, as marked **[verified]**. Where a reviewer over-reached, it is marked
**[adjudicated]**. Nothing has been re-run as a study yet; this document is for the author's decision.

## Verdicts

| contribution | reviewer verdict | after adjudication |
|---|---|---|
| 1. What a monitoring station is worth | major revision, close to reject | **major revision**. The arithmetic holds. The novelty is largely pre-empted, and the panel needs rebuilding. |
| 2. Low-cost sensors distort the daily cycle | the gap is not real; the project's evidence is not collocated | **reject as framed.** A narrower study is still possible. |
| 3. Audited Kandy reconstruction | major revision; as a "product beats CAMS", reject | **major revision.** It is publishable only as a leak-audit case study with a clean, registered re-analysis. |

## 1. What a monitoring station is worth

**What holds:**
- Reproduction is exact (null1 to 7e-15).
- No leakage.
- Reading a station on the day beats using it only for recalibration, against every comparator.
- Returns diminish steeply with more stations.

**Defects:**
1. **Novelty is pre-empted [verified].** Bajgain et al. 2026, *ACS ES&T Air* 3(10):2513, "How many PM2.5 sensors are
   needed to estimate daily and annual deployed-network mean concentrations…", poses the same estimand. EPA network
   redundancy work is also prior art. None of it is cited.
2. **Baseline [adjudicated].**
   - Bud0's daily error is 0.94 × the city's own day-to-day SD, and it is worse than the city's mean in 38/86 cities.
   - The reviewer's "stronger baselines" all use the city's observations: per-city scaled CAMS +12.5 %, climatology
     +19.5 %, yesterday's network mean +9.3 %. None of these is available to a city with no monitor, so they answer a
     different question ("a station vs. a city that already has data").
   - Against raw CAMS, which is admissible, one station gains +24.0 %, against Bud0's +22.2 % (one split) [verified].
   - Verdict: the headline survives as "relative to what a city with no monitor can know". It must be reported beside
     the observation-based baselines, which show how much of the gain is already available from yesterday's data
     (+9 %, and +3 % for reference networks).
3. **The uptime decomposition is largely an identity.** The covered-day share is 1.0 by construction. Coverage is the
   real moderator (Spearman 0.76 with gain), driven by the 18-hour completeness rule and low-cost-sensor gaps. F.181's
   uptime wording is retracted.
4. **Clusters are broken.**
   - Country names and ISO codes are mixed: 51 labels for 45 countries.
   - CNEMC is one cluster, so "CNEMC 58 %" is one network.
   - Country-weighted, the one-station gain is ~23 %.
5. **De-duplication was too strict.**
   - 96 station pairs lie within 100 m of each other, mostly at identical coordinates, in 23 cities.
   - 299 pairs have daily r ≥ 0.99.
   - The full-frame runs used uncleaned CNEMC.
6. **Some "cities" are regions**, with median station spacing up to 188 km.
7. **Design limit.** It requires at least 15 stations per city, so it is silent on Kandy-like cities. That is acceptable,
   but it must be stated.

**Redo design (proposed):**
- **Panel:** reference monitors only; sites inside GHSL urban-centre polygons; collocated and identical-coordinate
  sites merged; ISO-harmonised networks; at most N cities per network.
- **Estimand, stated against prior art:** a same-day station's value to a city with no monitoring. Bajgain asks how many
  sensors a network needs; we ask what the first station is worth against free sensorless estimates, and how that
  depends on climate, network type and coverage.
- **Baselines:**
  - Primary: the best admissible sensorless estimate (Bud0, raw CAMS, or their blend, chosen on discovery cities).
  - Secondary, reported: observation-based baselines (persistence, climatology).
- **Statistics:** network-weighted medians; cluster = network; Holm correction; a smallest effect of interest; coverage
  as a declared moderator.
- **Registration:** discovery on half the networks, then lodge, then confirm on networks held out whole.
- **Compute:** local, except the leave-one-network-out Bud0 refits, which go to Kaggle.

## 2. Low-cost sensors distort the daily cycle

**The gap is not real [verified].**
- Campmier et al. 2023 (*AMT* 16:4357) reports that calibration "substantially reduced seasonal and diurnal biases" of
  PurpleAir against BAM in India.
- Barkjohn et al. 2025 (*Sensors* 25:1265) shows hour-dependent residual bias after correction (the reviewer's citation;
  check before citing).
- Fact-check row I5 ("no published hour-split study") is **retracted**.

**The project's evidence:**
- **Colombo.** The pair is ~2.9 km apart (near-site, not collocated). The night/midday ratio of sensor to BAM is
  1.24 [1.19, 1.28] and is robust. It is mostly a midday deficit plus a dawn spike, not a night over-read. The hour
  effect is ~10 % of the mean in a regression with an intercept. Humidity was never tested where it matters (the
  sensor's own RH never exceeds 85 %). The OpenAQ series carries every hour twice, 30 minutes apart (small effect).
- **Kandy.** FECT sensors are not collocated with CEA (Akurana is 8.5 km away; Hantana is a ridge site), so sensor and
  site cannot be separated. Timestamps are not the cause (ozone phase OK).
- **CEA [verified].** 463 zero PM2.5 values, all flagged PENDING, 285 of them at 00–04 h. Our pipeline drops values ≤ 0,
  which is correct. The station's night/midday is 0.73–0.77, not the 0.69–0.71 quoted in older docs.

**A narrower study that is still worth doing (optional):** does the hour-of-day bias survive the standard corrections
(EPA US-wide, humidity-based) in humid climates, by reference type (BAM vs optical FEM), using truly collocated pairs
(US monitoring sites with PurpleAir on site; Taiwan AirBox at EPA stations; CPCB India)? This is incremental. It is
worth it only if a humid collocated dataset with an independent RH measurement is obtainable. It is otherwise a short
note, not a headline.

## 3. Audited minimal-data reconstruction

**What holds [verified by reproduction]:**
- r 0.658, within-month 0.625.
- V5 − CAMS −0.048 [−0.082, −0.018] (cluster-t −0.047 [−0.079, −0.016]).
- Every booster, spec and manifest sha matches.
- No CEA value enters any V5 parameter.

**Critical defect, fixed today [verified]:**
- The frozen scorer's stuck-reading filter deleted every CEA stamp that is a second off the hour: 1,190 stamps; the live
  feed kept 47 of 4,610 hours. With stamps floored to the hour there are **no stuck runs at all**.
- The F.183 data note ("23 of 247 stuck days") is **retracted**.
- Scorer fixed (sha `902ea637…`). Parity: post-restart P1 +0.0058 [−0.011, +0.023], inconclusive; D1 supported in every
  window. The prereg draft is updated.

**Major defects:**
1. **Forking paths.**
   - At least 45 variants were scored on the same 858 CEA days (F.130–F.183).
   - V5's label form, the no-sharpening choice and the level rule followed earlier CEA scores.
   - Spec-before-result rests on file times: the spec was first committed after `result.json`.
   - The CEA 2019–23 record is therefore **spent** as a confirmatory test. Only new data (2027) can confirm.
2. **V6-H choice.** It was picked on CEA after the registered arm V6 failed an amplitude-sensitive rule by 0.003, and
   V6 had the better within-month r and nights. Choosing V6-H, the post-hoc arm, is the weaker scientific position.
3. **The label changes amplitude, not timing.** Akurana daily r vs CEA is 0.834 with the new label and 0.836 with the
   old one.
4. **Humidity clamping.** 21 % of Kandy hours (47 % of nights) lie above the Colombo RH range and are clamped.
5. **The sensor beats the model.** The Akurana sensor read directly gives daily r 0.83 and within-month r 0.84 (268
   days), against V5's 0.66 / 0.63 (858 days; different day sets). The model's role is gap filling and periods without
   sensors, and that role was never scored on its own.
6. **Narrow margin.** Five months carry 60 % of the margin over CAMS, two of them COVID lockdowns (27 %). At NBRO, V5
   loses to CAMS.
7. **The level "bracket" 15.5–19.1 is not a bracket.** In 2024–25 the station reads 24 % above the model, so ~23.5 is
   also defensible. Report the level as not identified, giving the range of defensible anchors.
8. **The out-of-time test** (83 days, 5 months) is too short for a valid interval.

**Redo design (proposed):**
- **Label:**
  - refit on a genuine collocation (published collocated coefficients from Dhaka/CPCB, or a CEA-inlet collocation if
    ever possible);
  - a humidity form that is multiplicative and physically bounded;
  - an RH source not clamped to the Colombo range.
- **Truth:** stamps floored; the 2022 restart treated as a declared break; zero/PENDING values excluded and counted.
- **Arms:**
  - the sensor read directly;
  - CAMS MOS on the same labels;
  - the CAMS × GEOS-CF blend;
  - the model scored separately on (a) days with sensors withheld and (b) days with no sensor at all.
- **Endpoints:** within-month error; P1 as registered.
- **Night arm:** pre-specified, not chosen on CEA.
- **Forking paths:** the 2019–23 CEA record is used only descriptively from now on. Confirmation comes from the 2027
  prospective test and from any new independent Kandy record (NBRO Kandy unit, KOALA archive).
- **Contribution:** "what goes wrong when a data-poor city's only reference is reused for development and validation:
  a leak audit, the honest skill against free products, and a registered prospective test". The reconstruction is
  the case, not the claim.

## Decisions for the author before any redo

1. **The 2027 registration.** The registration lodges either V6-H, as you chose on 2026-12-16, or **V6**, the
   pre-specified night arm.
   - The reviewer argues V6 is the cleaner choice: it was registered before scoring, and it has the better within-month
     r and nights.
   - Recommendation: **lodge V6 as primary and V6-H as a declared secondary**. Both are frozen-able today. Changing to
     V6 needs a V6 freeze (minutes).
2. **Paper 1.** Rebuild the panel and re-register as above (2–3 weeks, partly on Kaggle)? Or reposition the existing
   result as a short comparison with Bajgain 2026?
3. **Contribution 2.** Drop it as a headline. Pursue the narrow collocated study only if a humid collocated dataset is
   found. Recommendation: **drop for now**; keep the Colombo result as a supporting figure in the Kandy paper.
4. **Kandy paper.** Accept the reframing as a leak-audit case study with a prospective test?

Sources: Bajgain et al. 2026, *ACS ES&T Air* 3(10):2513, doi 10.1021/acsestair.6c00035; Campmier et al. 2023, *AMT*
16:4357; Barkjohn et al. 2021, *AMT* 14:4617.

## Decision 1 resolved (2026-12-17): the 2027 model stays V6-H

Verified with the frozen scorer's functions, CEA 2019–2023:

| arm | within-month r (pre / all) | night/midday (obs 0.77) | P1 vs blend, post-restart | D1 vs V5, all | day-to-day guard (spec) |
|---|---|---|---|---|---|
| V6 (pre-specified) | 0.624 / 0.584 | 0.87 | +0.0117 [−0.007, +0.030] | −0.021 [−0.027, −0.015] | **fails** (+0.007, upper 0.013 > 0.01) |
| V6-H (chosen after scoring) | 0.634 / 0.591 | 0.96 | +0.0058 [−0.011, +0.023] | −0.012 [−0.015, −0.010] | passes |

The reviewer's claim that V6 has the better within-month r is **false**. The night spec contains no rule for choosing
among arms when V6 fails, so V6-H is a post-hoc choice. The registration discloses this. A prospective test on new data
is the correct way to confirm a post-hoc choice. V6-H keeps day-to-day skill, while V6 trades some of it for a larger
night fix. **V6-H stays primary.** V6 is not carried forward: it would need its own frozen boosters on the L1 label, and
it failed its own guard.
