# Paper 1 — pre-lodging audit of the station-count curve registration (2026-10-21)

Audit of `docs/prereg_station_count_curve_confirmation_DRAFT.md` against the frozen code, done before the author's
review and lodging. Nothing was lodged, no fresh PM2.5 was read, and no frozen file was edited.

## Verdict

**Not ready to lodge yet, for one practical reason and four wording fixes.** The estimator is sound and matches the
registration on every substantive point; the code freeze is intact; parity and the discovery dry run reproduce. The
blocker is that the **predictor files are not built**: 5 of 111 cities, so the data freeze (open item 1) cannot be
made. The pull was restarted on 2026-10-21 and needs about 15 more nights.

## 1. What was checked and passed

| check | result |
|---|---|
| Code freeze (`docs/paper1_curve_code_freeze_manifest.json`, commit `4271db5`) | **21 / 21 files unchanged** (sha256) |
| Parity gate (`ladder_v2_curve_confirm.py --parity`, re-run 2026-10-21) | **passed**: 86 / 86 discovery cities, max \|diff\| **7.1e-15**, 0 NaN mismatches |
| Dry-run score (`--dry-run-score`, re-run) | H1 **42.14** [31.8, 54.9]; H2 **4.48** [2.55, 5.91]; H3 **−14.94** [−21.9, −8.1]; H4 **20.46** [15.1, 34.6]; M1 [0.83, 0.93]; M2 [−0.24, +0.22]; all "supported" on discovery, as expected |
| Eligibility arithmetic | matches §2: hold-out max(3, ⌊n/3⌋), k ≤ pool − 2 ⇒ n ≥ 7 for k ≤ 2, n ≥ 10 for k = 5 |
| Bud0 | leave-one-city-out (`fit_loco`), median of 5 learner seeds, over the union of cities, as §4 says |
| Clusters | CNEMC network = one cluster, otherwise country (`paper1_curve_ingest.py:188`), as §4 says |
| Minimum scored days | `len(fr) < 120` ⇒ city-split dropped, as §2 says |
| Members | 832 frozen reference-grade members, all `is_monitor = True`, 7–16 per city |

### Which data each arm sees, and when (the F.124 check, gotcha #104)

| arm | fitted on | sees on the scored day | target it is fitted to |
|---|---|---|---|
| Bud0 | other cities' PM2.5 (leave-one-city-out) + free drivers | free drivers only | — |
| `cal_k` | days where Bud0, the k input stations and the 2 target stations all exist | Bud0 only | mean of the last 2 pool stations |
| `day_k` | the **same days** as `cal_k` | Bud0 **+ the same-day mean of the k input stations** (falls back to an affine of Bud0 when they are missing) | the same 2 target stations |
| shrinkage weight | every *other* city's own optimum (the target city is dropped) | — | held-out stations of the other cities |
| score | — | — | the **held-out** stations' daily mean (never used in any fit for that city) |

`cal_k` and `day_k` therefore differ **only** in the same-day term, the factor under test. This is the like-for-like
property the registered ladder lacked (F.124), and it holds here.

Two properties to state rather than fix. (a) Both arms fit their coefficients over the whole period, including the
scored days (the target is other stations, not the held-out ones), so this is the **reconstruction** arm, as §5's
heading says. (b) On days the k input stations are missing, `day_k` falls back to an affine fitted on all target
days, while `cal_k` keeps its own coefficients, so on those days the two arms are not identical. The registration's
wording ("affine fallback on days they are missing") already covers this; the effect is small.

## 2. Blocker: predictors not built (open item 1)

- `predictors_night.log`: night 1 (2026-10-16) did **5 of 111 cities** in 6.7 h. Each city takes **about 60 min**,
  almost all of it OpenStreetMap road tiles (Overpass), and it moved about **0.56 GB per city** (2.79 GB that night).
- Night 2 never started: the log stops at "waiting until 2026-10-17", so the runner died with the session or the
  machine was off. **The data-freeze manifest (`docs/paper1_curve_data_freeze_manifest.json`) does not exist.**
- **Restarted 2026-10-21** with `MAX_NIGHTS=20` (`night_window.sh … paper1_curve_predictors.py`). At about 6–7 cities
  a night the remaining 106 need **about 15–16 nights**, so the predictors finish **around 2026-11-06** if the
  computer stays on and connected every night. Daytime running is not an option: about 60 GB in total would
  exhaust the 80 GB anytime quota.
- **Waste in the guard.** `paper1_curve_predictors.py` calls `night_guard.check(margin_s=900)` (its comment assumes
  about 10 minutes per city). A city takes about 60, so every night the last city is started, killed by the backstop,
  and redone the next night: about 45 minutes lost per night (about 2 nights in total). Raising the margin to 3,900 s
  changes no predictor value, but the file is in the code freeze, so it would need a re-freeze. **Author's call.**
- Until the files exist, the frozen-panel attrition (93 → ~65 cities at k ≤ 2) and the power re-run (§10) stay
  estimates.

## 3. Registration text: fixes before lodging

**Status 2026-10-21: fixes 1–6 applied to the draft** (values now from the frozen code's dry run; fix 3 resolved by changing the text to match the code). Fix 7 (monitor-flag check) needs the network and stays open; its recipe is now in the draft §9.

| # | where | issue | proposed fix |
|---|---|---|---|
| 1 | §2, line "k = 8 is not tested: only **7** fresh reference-grade cities reach it" vs "**5** reach k = 8" two paragraphs later | two counts for one quantity. 7 is the census estimate, 5 the frozen panel | say "5 in the frozen panel (7 in the census)" or keep only 5 |
| 2 | §5 decision rule "supported if **Holm-adjusted lower bound > 0**" | the code (`endpoints()`) decides on the **Holm-adjusted one-sided p ≤ 0.05**, p = share of bootstrap medians on the wrong side of 0 (as §4 defines it). The reported 95 % interval is **not** Holm-adjusted | "supported if the Holm-adjusted one-sided p ≤ 0.05" (and for H3, the same with direction < 0) |
| 3 | §5 secondary test "H3-mixed … supported if the **cluster upper bound < 0**", "outside the Holm family" | `--score mixed` calls the same `endpoints()`, which applies Holm over H1–H4 and judges H3 by the Holm-adjusted p | either change the text to match the code (Holm within the mixed panel), or add a mixed-specific rule to the code **before** the freeze is finalised. Text change is simpler |
| 4 | §5 discovery value for H4 "+20.5 [15.3, **37.5**]" | the frozen code's dry run gives **+20.46 [15.1, 34.6]**; the quoted interval came from a different script (`paper1_wp5`) | quote the dry-run values from `curve_dryrun_score_summary.json` for every hypothesis, so the registration and the code agree |
| 5 | §6 prospective window "after the lodging date (**2026-11-01** → 2027-04-30)" | lodging will now be after the predictors finish (~2026-11-06) and after the author's exams | set the window start to the actual lodging date (or the first day of the month after it) and move the end date to keep six months |
| 6 | §6 prospective arm | `ladder_v2_curve_confirm.py` has **no** prospective mode (no fit-before-lodging, score-after path) | add one sentence: "the prospective scoring code is written after lodging and frozen before the first scoring date; it may fit only on data dated before lodging". Blinding is unaffected, because the scored data do not exist yet |
| 7 | §9 item 3 "confirm the monitor flags … from the archive metadata" | not yet done; the frozen members carry `is_monitor = True` from the WP1 metadata only | before lodging: for each OpenAQ member, check the provider in the S3 archive's location metadata (reference providers such as AirNow, Air4Thai, EEA; never PurpleAir/AirGradient). Metadata only, no PM values |

## 4. Order of steps for the author (after exams)

1. Let the night pulls finish (~2026-11-06); check `predictors_night.log` ends with `=== DONE`.
2. Decide on the guard margin (re-freeze or not).
3. Run the data freeze (`freeze_manifest.py`, writing `docs/paper1_curve_data_freeze_manifest.json`).
4. Re-run the §10 power on the realised panel (the attrition is then known), and state it.
5. Apply fixes 1–7 above; read the registration end to end.
6. Lodge on OSF with the secondary-data template; verify exactly one registration exists on the node (gotchas #89/#100).
7. Write `paper1_curve/REGISTERED.json`, then `paper1_curve_ingest.py --plan` → `night_window.sh … --fetch` → `--build`
   → `ladder_v2_curve_confirm.py --score ref` and `--score mixed`.

Logs of this audit: `data/processed/modular/paper1_curve/{parity_audit,dryrun_audit}_2026-10-21.log`.
