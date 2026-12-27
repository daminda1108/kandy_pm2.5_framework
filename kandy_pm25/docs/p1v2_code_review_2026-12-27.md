# Independent code review of Paper 1 v2 (gate of plan 12.3), 2026-12-27

**Reviewed:** commit `2c51f66`, against the frozen plan, Amendments 1 to 9, `p1v2_spec.yaml` and the ledger.
**Reviewers:** four fresh agent sessions without the project conversation, one per part. Not yet done: the labmate's review.
**Limits kept:** no repository file changed, no panel built, no statistic of observed PM2.5 computed; made-up data only.
**Result: the gate stays OPEN.** The core arithmetic is right, but 9 findings are high and must be closed before the code freeze.
Nothing has been fixed yet.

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
