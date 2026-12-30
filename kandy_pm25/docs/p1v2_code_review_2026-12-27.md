# Independent code review of Paper 1 v2 (gate of plan 12.3), 2026-12-27

**Reviewed:** commit `2c51f66`, against the frozen plan, Amendments 1 to 9, `p1v2_spec.yaml` and the ledger.
**Reviewers:** four fresh agent sessions without the project conversation, one per part. Not yet done: the labmate's review.
**Limits kept:** no repository file changed, no panel built, no statistic of observed PM2.5 computed; made-up data only.
**Result on 2026-12-27: the gate stays OPEN.** The core arithmetic is right, but 9 findings are high and must be closed
before the code freeze. The tables below are as written that day. **What was done about each finding: "Status on 2026-12-28"
at the end.**

"Checked by": **run** = reproduced by the session lead with their own run; **code** = the lead read the code and plan and
agrees; **reviewer** = shown by the reviewer only.

## High

| # | finding | where | checked by | fix |
|---|---|---|---|---|
| H1 | Roadside stations in Japan enter the background truth. The official station types are on disk but never used. Of 195 roadside sites matched (all Japanese candidate sites), the derived class calls 129 background; among possible panel cities it is 27 of 45. Korea has the same gap. | `p1v2_panel.py` `openaq_sites`, `p1v2_siting.py` | run | join the official lists before the class is set; correct ledger section 8, which says Japan publishes no class |
| H2 | The rule of 180 scored days does not look at the actual truth stations. A made-up city passed with 1,000 scored days while its truth set had 0 valid days. | `p1v2_panel.py:scored_days` | run | count valid truth days per partition, from completeness only (D2) |
| H3 | The free estimate reads the wrong fireworks list, not the frozen one. The lists differ in 17 of 38 countries. | `p1v2_drivers.py:355` | run (4 countries) | read the frozen list through `p1v2_calendar.py`; test it |
| H4 | A test that returns no p-value makes the other tests easier to pass. | `p1v2_meta.py:holm` | run | count it as p = 1 and report it |
| H5 | The discovery and confirmation runs have no script. The choice of arm, side and margin is written separately in the gate and in the power step. | `p1v2_synth.py`, `p1v2_power.py` | code | one function that builds all tests, used by gate, power and the real run |
| H6 | The synthetic gate cannot see a wrong margin, a biased scorer or missing p-values. It adds the engine's own margin, centres on its own mean, and counts a missing p-value as "not rejected". | `p1v2_synth.py:replicate_jobs`, `pop` | code | fixed expected margins, an independent scorer, a limit on missing p-values, planted effects |
| H7 | The choice of the weight lambda has no guard. One planted confirmation city moved it from 0.2 to 0.6. | `p1v2_meta.py:choose_lambda` | run | refuse cities outside discovery (D8) |
| H8 | The trained free-estimate models are not saved, and their hash covers only city names and row count. The 2027 test would have no frozen model to apply. | `p1v2_free.py:free_estimates` | code | save the models; hash data, settings and models |
| H9 | Planned arms have no code: F1-ACAG, F1+, F1 by region, the time-block comparison of Amendment 3, the operator curve beyond k = 1, nearest outside station, and others. | `p1v2_free.py`, `p1v2_arms.py` | code | write the registered ones, drop the rest by amendment (D4) |

## Medium

| # | finding | checked by |
|---|---|---|
| M1 | Quality rules of plan 11.2 without code: malfunction screen, step detection, station-relative high rule, site-break split. The instrument method is not read, so three listed H1 checks cannot run (D3). | code |
| M2 | The 60 km limit uses the larger of the station spread and the city outline; the older plan text says stations only. London fails, so the UK network is lost (D1). | code; London by reviewer |
| M3 | The tail check exists only for arm M and has no variance, so the engine would drop it. | code |
| M4 | Two versions of the F* rule and of the family rule exist and disagree. | code |
| M5 | The error is averaged over days within a partition and then over partitions; plan 7 has the other order. Up to 0.108 apart in made-up cities (D5). | code; size by reviewer |
| M6 | The gate tests Branch A only; Branch B is expected. | code |
| M7 | The curve model does not fit the project's own made-up curves: the only noise is day-to-day noise, so its ranges would be far too narrow (D7). Secondary results only. | reviewer |
| M8 | The choice of curve form stops with an error if one fit is unhealthy. | code |
| M9 | Planned curve outputs without code: balanced P3 and P5 fits, k50, corrected versions, prior predictive check. The calibration covers one form, without covariates, at larger noise than expected. | code; noise by reviewer |
| M10 | The guard "truth is the same for every k" can never fire. | code |
| M11 | The free estimate's seeds differ from the spec, and the spec test does not look. | code |
| M12 | The time-block rule works, but no test would notice if it were removed. | reviewer |
| M13 | The guard against PM2.5-derived inputs looks at names only. | code |
| M14 | Repeated city-days in training are accepted if the panel step is bypassed. | reviewer |
| M15 | All 33 Rio stations of the direct feed share one coordinate and would be merged into one. Rio does not qualify today. | run (coordinates) |
| M16 | The assignment does not check that the freshness ledger and the truth split are current. | reviewer |

## Low

India stays out only because its records are too short, not by rule · bad stations are screened after a merge, not before ·
the repeated-high rule for China counts per month, not over the whole record · readable proxy tables of possible confirmation cities stay on disk ·
`REGISTERED.json` accepts any text as a hash · cities with the role "excluded" count as confirmation · the cap of 10
training cities is applied before checking for a label · the plumbing check skips the join step · the Amendment 6
sensitivity does not reach the training label · wild-bootstrap refits lack the second optimiser · cities leaving a test
are not counted · the scorer never calls `check_fit_uses_past` · bootstrap seed not from the spec · no script writes the
power inputs, and the year is not checked · coarse integration grid in the curve comparison · Branch B power with redrawn
networks slightly optimistic · a missing coastal correction would pass silently · the direct-feed caches must be remade
before the build.

## Decisions for the author

| # | question | recommendation |
|---|---|---|
| D1 | Does the 60 km limit apply to the stations or to the city outline? | stations, as in the older plan text the frozen plan carries over |
| D2 | What if a truth set has fewer than 180 valid days? | draw another set within the same 200 attempts; if none works, the city leaves |
| D3 | Missing quality rules | write the malfunction screen, step detection and site-break split |
| D4 | Missing arms | write the registered ones, drop the exploratory ones |
| D5 | Order of averaging | keep the code's order and record it |
| D6 | City coverage in the gate is 0.845 against a floor of 0.85. Accepted on 2026-12-20, but no amendment says so. | record it |
| D7 | Curve model misfit | add one extra noise term per point |
| D8 | One lambda for all networks, or one per network that leaves it out? | per network, as plan 12.5 requires |

## Planted-leak cases of plan 12.5

| case | state |
|---|---|
| truth site in the pool; day t used in recalibration; same network or within 300 km; sealed read | real tests |
| station outside the k | tests the helper only |
| confirmation row in training | real test for the free estimate, none for lambda (H7) |
| same urban centre, other provider | no real test; the code excluded a planted row |
| UTC days | clocks tested, but not at the join |
| truth changing with k | guard cannot fire (M10) |
| PM2.5-derived input | names only (M13) |

## Found correct

- No path was found by which PM2.5 of the target city, its network, a city within 300 km, a confirmation city or the day
  itself reaches the free estimate.
- The scorer agrees with an independent rewrite to 6 decimals; the test engine agrees with independent REML, CR2 and
  Satterthwaite code on 60 made-up sets, also after the optimiser fix.
- Clocks, units, flags, local days and duplicate feeds; truth draws, weights and cap; assignment counts, balance, branches.
- Daily weather, CAMS, fire and emission inputs, recomputed from raw files for sample cities.
- The Stan model equals plan 10.2, derived independently. H4 power equals the exact answer.

## Not checked

The real panel (not built); the final input tables (files still arriving); Korean site types; H1 to H3 power against an
exact answer; the two slow wild-bootstrap tests (passed earlier the same day, before the review).

## Status on 2026-12-28

The author accepted D1 to D8 (Amendment 10) and asked for the findings to be fixed. "Test" names the test that fails if the
fault comes back.

### High

| # | what was done | test |
|---|---|---|
| H1 | The official Japanese and Korean lists are joined before the class is set; ledger section 8 corrected | `screens::test_station_class`, `test_official_lists` |
| H2 | Every truth set needs 180 valid days, counted from completeness only | `truth_assign` (180 days, completeness-only read) |
| H3 | The drivers read the frozen fireworks list and refuse any other | `drivers::test_calendar` |
| H4 | A missing p-value counts as p = 1; the family size does not change | `score::test_a_missing_p_value_counts_as_one`, `tests::test_decide_keeps_the_family_that_was_fixed` |
| H5 | One module, `p1v2_tests.py`, builds every test; the gate, the power step and the real run use it. The run is `p1v2_run.py` | `test_p1v2_tests.py`, `test_p1v2_run.py` |
| H6 | The gate states its own margins, checks the scorer against an independent one, plants effects and fails on missing p-values | the gate itself (result below) |
| H7 | Lambda stops at any city outside discovery and at the target's own zone | `score::test_choose_lambda_minimises_network_mean`, `tests::test_a_zone_with_the_targets_own_city_stops` |
| H8 | Models are saved; the hash covers data, settings and model; the 2027 step loads them and fits nothing | `score::test_saved_models_predict_the_same_and_cannot_be_edited`, `run::test_the_2027_year_uses_saved_models_and_frozen_cuts` |
| H9 | Registered arms written, exploratory ones dropped (Amendment 10, M4). F1-ACAG has code but no data yet, see below | `run::test_robustness_and_factor_tables` |

### Medium

| # | what was done |
|---|---|
| M1 | The four rules are written and tested, also through the whole builder (`test_p1v2_build.py`). Three method checks remain, see below |
| M2 | 60 km between stations |
| M3 | The tail check covers every arm and has a variance |
| M4 | One F* rule and one family rule, in `p1v2_spec.py` |
| M5 | Order recorded, unchanged |
| M6 | The gate tests both branches |
| M7 | Extra noise term per point; the integral behind the form comparison now uses a grid that narrows on the peak |
| M8 | An unhealthy fit is tried once more, then reported; the comparison goes on |
| M9 | Balanced and corrected fits, k50 and the prior check are written; the calibration covers both forms, a covariate and the expected noise |
| M10 | The guard compares the truth and the days that each k really used |
| M11 | Seeds and monotone inputs equal the spec, and a test compares them |
| M12 | A test moves the labels of one quarter; it fails without the rule |
| M13 | Any input that copies the label, scaled, logged or shifted by a day, stops the fit, whatever its name |
| M14 | Repeated city-days stop the fit |
| M15 | Stations without a position of their own leave before the merge |
| M16 | The assignment stops when the ledger or the truth split is older than the panel |

### Low

Closed: India by rule · screens before the merge · China's repeated highs over the whole record · registration record checked
against OSF id, commit and choice file · excluded cities are neither discovery nor confirmation · the cap of 10 counts cities
with a label · the plumbing check runs the real join and the real run · the Amendment 6 check reaches the labels · second
optimiser in the bootstrap refits · cities that leave a test are counted · the scorer calls `check_fit_uses_past` · bootstrap
seed from the spec · the run writes the power inputs and the year is checked · finer integration · a missing coastal
correction stops the build.
Kept and stated: Branch B power with redrawn networks is slightly optimistic; now it takes the spread from one-year scores.
Two steps wait for the build itself: the direct-feed caches must be made again, and readable trial panels must be moved first
(the assignment refuses to run while they exist).

### Planted leaks

Each case of plan 12.5 now has a test on the real path: station outside the k and truth changing with k in the scorer,
confirmation rows in the lambda step, the same urban centre under another provider in the free estimate, UTC days at the
join, a copied label under any name.

### Found while fixing

- The new check of the recalibration inside the scorer first treated two missing values as different. It would have stopped the
  real run at the faulty CAMS week. Fixed before use.
- A station record merged from two instruments ignored a method change of the second one. It now opens a new period.
- Choosing the moderators started the 4,999-draw bootstrap for each candidate, although only the fitted slope is used. Now it
  fits only. The rule of choice is unchanged.
- A network could be left without any discovery city that has three inputs, and the run would have stopped there. It now takes
  its lambda for k = 1, and the choice file lists it (Amendment 10, reading 14).
- The free estimate's cities and the panel could have used different clocks without notice. The join now compares them.

### Checks run on 2026-12-28

| check | result |
|---|---|
| Plumbing: made-up panel of 24 networks through discovery, close and confirmation, with the real engine, twice | passes; both runs identical |
| Engine against exact answers and against `wildmeta`, with the slow bootstrap tests | 10 of 10 |
| Curve model on known curves | 4 of 4 |
| Curve calibration, 200 fits | passes: no parameter departs from uniform ranks (chi-square, limit 0.01 shared over the parameters) |
| Synthetic gate, both branches, 8, 12, 19 and 28 networks, 1,000 repeats each | 6 of 7 criteria pass; city coverage does not, accepted by the author on 2026-12-30 (below) |

The engine step of the gate (56,000 jobs) ran on Kaggle with the same engine file (`p1v2_gate_kaggle.py`). R, `metafor` and
`clubSandwich` had the versions of the author's machine; `Matrix` was 1.7-4 instead of 1.7-3. Fourteen reference jobs gave
the same numbers to 8 decimals before each part started. Two of the four parts reached the time limit, so 8,451 jobs were
finished on the author's machine. 406 jobs without a bootstrap and one with it were run on both and agree. No job failed; 60
needed the wild bootstrap.

### Result of the synthetic gate (finished 2026-12-29)

- **False positives:** H1, H4, H-M1 and H5 are at or below 3.8 % at every size. H2 is at or below 4.9 % with 19 and 28 networks,
  where it may be tested. With 8 networks it reaches 7.5 % and with 12 it reaches 5.7 % (branch A), which is why it is barred
  below 19 networks. The chance of any false finding is at most 4.9 %.
- **Planted effects:** found in 95 to 100 % of the repeats with 12 or more networks. No opposite effect was found.
- **Bias, missing p-values, independent scorer:** pass.
- **City coverage: fails.** The 90 % intervals of single cities hold the true value in 84.3 % (one station, M), 85.1 % (X, lambda
  0.8) and 84.7 % (X, lambda 0.5) of 523 synthetic cities. The floor is 85 %. The estimates are those of 21 December; only the
  bootstrap draws differ, and the Monte Carlo error is 1.6 points. Intervals not judged by the gate are worse: 78 % for H5 and
  81 % for H4 with arm X. The December tests of block length showed the main cause: a bootstrap
  variance from about 1,000 days per city is a little too small. Blocks of 45 days gain about one point, longer ones no more.
- **What it touches:** intervals printed for single cities, and H3. The confirmatory tests take their error from the spread between
  cities and networks, and their false-positive rates above hold with the short intervals in place.
- **Decision of the author, 2026-12-30:** accepted for this run and disclosed in the paper; no rule changes (Amendment 10, M6).

### Still open

| what | why | proposal |
|---|---|---|
| F1-ACAG | the ACAG files on disk cover Asia only; the global years 2019 to 2023 are not downloaded | code and tests written on 2026-12-30 (`p1v2_acag.py`); download set for the night of 30 December; until then the arm is skipped and listed as skipped |
| Method check: validated data only | no code. *Corrected 2026-12-30:* it can be built. Europe marks validated data, and its validated files run to the end of 2025, 30 of the 36 months | **written and tested 2026-12-30** (Amendment 10, M9 and reading 16) |
| Method check: without T640 | no code. *Corrected 2026-12-30:* it can be built for the US network, where about 550 of 946 hourly stations use a T640 | **written and tested 2026-12-30** (same) |
| Method check: cross-method truth | the US hourly file holds no filter (FRM) stations; the US daily file, not downloaded, would have them. One network only. Europe names a method for about 6 in 10 monitors, without dates | **dropped** (Amendment 10, M9) |
| Loaders for the 2027 year | the data do not exist yet | **written and tested on made-up data, 2026-12-30** (`p1v2_year.py`; readings 17 to 28 in Amendment 11, accepted by the author on 2026-12-30) |
| Labmate review | needs a person | author |
