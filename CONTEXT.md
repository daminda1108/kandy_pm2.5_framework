# CONTEXT — the load-bearing facts

**Read this first.** One page of what is true, what is refuted, and what is open.
Distilled from `CLAUDE.md`, `PROJECT.md`, the epistemic ledger
(`kandy_pm25/docs/model_reference/F_epistemic_ledger.md`) and `memory/SESLOG.md` — those stay
authoritative. **Keep this file under 250 lines.** Last updated **2026-12-25** (full audit, F.189–F.193).

> 🔴 **2026-12-15 audit (F.172–F.179) supersedes parts of this file; §2 is in-sample and retired.** Corrected anchor V5
> (no CEA input, LOYO, 3 seeds) at CEA 2019–23: daily r 0.66, within-month 0.63; beats CAMS −0.048 [−0.081, −0.018],
> mostly seasonal; **within months it ties a zero-parameter CAMS×GEOS-CF blend in every window**. Level bracket
> 15.5–19.1 (label reads 1.40× CEA; Colombo pair ~2.9 km apart). Nights 1.07 → 1.00 with V6-H (CEA 0.77); V6-H frozen
> (`frozen_v6h/`, r2) for a prospective 2027 test (draft `kandy_pm25/docs/prereg_v5_prospective_DRAFT_2026-12-15.md`).
> Station curve −30/−46 % (mostly representativeness). Terra MODIS ended 2026-12-01; GEOS-CF v1 ended.
> Read `kandy_pm25/docs/fact_check_and_hostile_review_2026-12-15.md` and the errata before quoting any Kandy number.
>
> 🔴 **2026-12-25 full audit (`kandy_pm25/docs/full_audit_2026-12-25.md`).** V5 reproduced with separate code; it beats the
> blend before mid-2021 (−0.055 [−0.086, −0.027]) and not after October 2022 (+0.020 [−0.005, +0.050]). **On days it works, the
> Akurana sensor read directly (r 0.84) beats V5 (0.51) and CAMS (0.55).** The ConvCNP lost to the mean of its own input
> stations in 10 of 10 cities; the PINN R² 0.932/0.765 is not a validation.

---

## 1. What the model is

An **information-tiered grey-box decomposition** for urban PM2.5 in data-scarce cities.
Hourly, single production target: **Kandy, Sri Lanka**, 2019–2023. **The independent information is basin-scale and
hourly; the 1 km structure is a stated prior** (improvement plan A1, 2026-10-20).

```
PM(x,y,t) = B(t)  +  max(T(t)−B(t), 0)·P_local(x,y,t)  +  min(T(t)−B(t), 0)  +  ε(t)·(P−1)
            ↑                ↑                                  ↑                  ↑
        regional      local accumulation              uniform ventilation    ventilated-hour
        background    structured by emissions         (never re-inverts       pattern floor
        (daily)                                        the core)              (mean-zero)
```

- **T(t)** — lag-free LightGBM on exogenous drivers (incl. GEOS-CF anomaly, CAMS raw), trained on the two FECT sensors,
  re-anchored per year to van Donkelaar, level scaled by **β = 0.80** fitted to CEA (F.132), seasonal swing sharpened to
  FECT, hour-of-day shape to CEA (F.137).
- **B(t)** — regional background: rural-VanD floor × GEOS-CF daily shape, coherence-capped.
- **P_local** — unit-mean `S_emit · M` (dispersion removed F.128; `A_transport` = scenario only). **Assumed, untested.**
- **ε(t)** — bounded mean-zero floor so ventilated hours are not perfectly flat.

**Two guarantees (P1 T-lock, P3 exact nesting), one enforced mechanism (P2 monotone skill), one discharged obligation
(P4 identifiability).** Never write "four guaranteed properties".
**Budgets:** `Bud0` sensorless → `Bud1` (2 stations) → `Bud2` (stations **3–6**) → `Bud3` (+background) → `Bud4`
(spatial network, **a design assumption, tested and not supported**). Package `kandy_pm25/src/modular/`.

---

## 2. The Kandy field against the CEA reference station — 🔴 IN-SAMPLE, retired 2026-12-15 (record only; quote §8 replacements)

CEA AAQMS, Bogambara (7.2906 N, 80.6337 E), public `aq.cea.lk` endpoint, 858 days / 21,525 h 2019–23. Manual-upload sets
are **UTC**, live feed (2025-09 →) is local (gotcha #106). **CEA 2019-01 → 2021-06 is now an INPUT** (β, daily cycle,
interval width); **only 2022-10-08 → 2023-08-03 (250 days) is an independent check.** Academic-use conditions (cite,
notify processing, send outputs) still need the signed R&D agreement: **results from CEA data are provisional.**

| check | result | ledger |
|---|---|---|
| where the level excess entered | sensors right (corrected Akurana −5 %, r 0.89); **satellite level +23…+34 % high** | F.131 |
| level after β, held out | **−1 % [−21, +20]**; per year the field is +2 / +4 / −11 / −22 / +9 %; single-year factors 0.74–1.03 | F.132, F.141 |
| level 2024–26 (extension tier) | **−40 %** — not supported; report 2019–2023 only | F.132 |
| daily agreement, held out | **r 0.54**, within-month **0.75**, RMSE 8.62, SD ratio 1.01 | F.139 |
| vs baselines, held out (same calibration data) | climatology r 0.11 / RMSE 9.98; scaled GEOS-CF 0.44 / 8.87; **scaled CAMS 0.57 / 7.61** | F.139 |
| paired squared error, field advantage | vs climatology +25.4 [−6.1, +73.6]; vs CAMS **−16.3 [−34.4, +1.9]** → **no day-to-day skill beyond season by the pre-written rule** | F.139 |
| diurnal | timing + morning peak match; night/midday held out **0.77** vs station 0.69 (was 1.17) | F.130, F.137 |
| 90 % interval, held out hourly | **87.1 %** (×1.55 widening); **0.77 above 35 µg/m³**, **0.71 in JJA**, 0.79 midday; daily ≈ 0.95 | F.136, F.137, F.140 |
| assumed spatial pattern at the station | lifts the cell **3.8 %** over the basin mean; paired advantage **−2.3 [−6.4, +1.1]** → adds nothing detectable | F.140 |
| confinement κ ∈ [0, 0.45], controlled | CEA metrics flat, no paired effect; **night contrast 1.05–1.25, annual 1.06–1.15 (prior-dependent)**; exposure uplift 5.2–6.5 % | F.142 |
| hourly-RH label, controlled rebuild | **worse** at CEA: daily r 0.51 vs 0.54, paired error **+10.8 [+6.8, +15.1]** → production label kept; f would be 0.540 | F.143 |
| box-model ventilation (ERA5 BLH·u) at CEA | predicts night/midday excess **15.5**, station **0.39**; within-hour elasticity **0.08** (box: 1); inversion index better (R² 0.019 vs 0.007) → **reanalysis ventilation does not describe the valley floor** (drainage-flow hypothesis) | F.144 |
| background physics checks | Ox tracks B > E (+0.19 [0.05, 0.34]); E forgets in 18 h, B in 3 d; rain: CEA −21 %, field −11 %, B −23 % (washout in B, not the increment); washout term Λ 0.009/mm **not adopted** (+0.58 [−1.63, +2.95]) | F.145 |
| satellite + emission closure | PM/AOD: no BLH signal (−0.12 [−0.77, +0.54]), humidity γ **0.65** (lidar range 0.5–0.7); box-implied local emission **200 g/s ≈ 7× EDGAR v8.1** (28.7 g/s) — open; SL standard 25/50 met, ~3× WHO 5 | F.146 |

**Say (2026-12-15):** *out of sample, the corrected anchor tracks the station's day-to-day variation (daily r 0.66,
within-month 0.63), but within months it is no better than a zero-parameter CAMS × GEOS-CF blend (F.179).*

**Basin annual means (β-scaled field):** 2019 **15.76** · 2020 **15.24** · 2021 **13.62** · 2022 **14.95** · 2023 **16.77**
µg/m³ (≥2.4× WHO across β's interval); each year ±~15 % (F.141). Pre-β values 19.75 … 21.04 are retired.

---

## 3. Local fraction f

Decomposition value **0.505** (0.447–0.518 cap choices; 0.565 at 48 h; F.137; **0.540 under the hourly-RH label**, F.143). **Measured at the station 0.36–0.53**
(0.36 urban excess over the cleanest regional IQAir town, a lower bound; 0.53 CO-tracer intercept; F.134). **Quote f as
"consistent with the measured 0.36–0.53, at the upper end".** A decomposition property, never a CI, never source
apportionment; local increment ≠ locally emitted primary material. Background day-to-day vs regional towns: anomaly r
0.54 (station 0.79), all of it from GEOS-CF (F.136).

---

## 4. 🔴 External review 2026-10-06 (F.124; retired as a paper result by F.186) — the ladder ordering is a construction artefact

The registered rungs were not like for like: first two / six stations enter only as an intercept+slope recalibration of
Bud0, the background with its **same-day** reading. On equal terms (`ladder_v2_review.py`, parity 2.8e-14): first two
same-day **+58.8 % [44.9, 69.0]**, background +57.7, background − first two **−0.22 [−0.60, +0.04]** (n 100). **Never
say a background is worth more than local stations**; quote H1–H5 "as constructed". Robust result: **same-day observation
≈ +58 % vs calibration-only ≈ +9–14 %**; kind does not matter. Spatial curve: only **3/23** cities cross after Holm;
tropical − other −0.22 [−0.45, +0.02]; detection limit 0.35/0.51 — **no resolvable effect at these sample sizes**.
Station-count curve read daily (86 cities, corrected F.174): 1/2/5/8 stations **−30/−46/−60/−65 %**; recalibration
11 → 15 %. The k stations' own mean, no fitting, gives 27/42/64 %; the model adds ~0.5 point (F.181): the curve is representativeness × uptime. Full networks: a ~10-station background adds **+2.5 [1.1, 3.7]** over two same-day stations (a
count effect). Leave-one-network-out Bud0 moves the registered first-two gain 8.5 → **13.3**; like for like unchanged.

## 5. Paper 1 version 2 (F.184–F.188; design only, nothing scored)

*For a city without monitoring, how much does one reference monitor reduce the error of the city's daily PM2.5, against
the best free estimate?* Networks are the unit: 59 cities in 19 networks planned; H2 is confirmatory only with ≥ 19. Main test
on 2027 data. Decision `kandy_pm25/docs/p1v2_DECISION_2026-12-17.md`, plan and five amendments `p1v2_plan/`. **The old
question, H1–H5 as headlines and the station-count registration are retired; that draft is never to be lodged.** Of the old
72 "fresh" cities, the 12 Chinese ones had been scored before (F.186). Against **yesterday's network mean**, one station gains
**10.0 % [3.6, 13.7]**, two 18.1 % [9.2, 24.5] (67 cities, F.193): the 30 % depends on a weak reference.

## 6. The ladder confirmation (OSF `ueyfr`, F.117) — ordering superseded by F.124

Frozen `e6b744b`; 72 fresh cities scored once. First two **+8.5 % [3.1, 25.1]**; stations 3–6 +0.22; same-network
background +41.1 %; latitude slope undetectable. Robust to baseline (`b379r`, F.118), learner (`jea58`, F.120) and
station cap (`mhgna`, F.122). The background rung is the daily 10th percentile of the same network's other stations —
never call it rural or regional. Scope: 50/72 temperate, 63/76 reference-dominated; deep-tropical inversion exploratory.

**Programme register** (`kandy_pm25/docs/programme_test_register.md`, generated by `build_test_register.py`):
**17 registrations, 110 predictions: 66 held, 23 refuted, 6 not tested, 15 two-sided/descriptive; most ledger
entries cite no registration (exploratory).** Never type these counts; regenerate.

---

## 7. Numbers you may quote (beyond §2)

| quantity | value | source |
|---|---|---|
| deployed T(t) skill (FECT) | hourly LOMO R² **0.33**, daily r 0.69, monthly r 0.89 | review 2026-10-07 |
| ε-floor `eps0` | **3.065** (3.69 and 2.573 are stale) | F.149 |
| T-lock | field = T(t) exactly (`test_conservation.py`) | F.129 |
| pop-weighted exposure uplift | **+1.6–5.7 %** (5.7 % with the sourced, mode-mix-dependent in-vehicle factor 1.5; an assumed-pattern quantity) | F.148 |
| spatial ceiling | pooled **ρ ≈ 0.2–0.28** | F.56–F.61 |
| town-to-town contrast, monitors 3–10 km apart (11 valley cities) | **1.13 [1.09, 1.18]** (p90 1.35; 20 % of pairs > 1.25) vs Kandy field **1.03**: a size, never a direction — towns cannot be ranked | F.158 |
| ordering / size of within-city departures from public layers (47 cities) | 3–10 km pair order **0.51 [0.47, 0.56]**; size of departure **0.50 [0.47, 0.53]**: coin flips | F.159, F.160 |
| CEA town station vs Hantana ridge sensor | **1.94×** (field 1.05×) but **1.21× trapped vs 2.59× mixed**: not ventilation (siting or LCS night over-read); field unchanged | F.161 |
| post-2023 level vs CEA (−40 %): V6.GL.03 (1998–2024) | 2024 level ordinary (19.0; extension already at β × it, 15.4 vs 15.2); station/satellite ratio stepped up **1.36× [1.06, 1.77]** after the station's late-2022 restart → mostly a station step, pending CEA; no model change | F.164 |
| 2024–26 day-to-day timing: island IQAir network (5 towns ≤ 150 km) vs delivered field, held out | anomaly r **0.79 vs 0.18**; squared error 0.023 vs 0.068 (−0.045 [−0.081, −0.014]) → **built 2026-10-31**: held-out daily r 0.52 → 0.73 at CEA, level-scaled RMSE 9.45 → 7.40 | F.165 |
| weekly rhythm (rest days incl. Poya, Saturdays × time band), fitted at CEA 2019–21 | held-out day-type profile error −47 %; field rest-day/workday morning **0.94 → 0.82** (station 0.79); built | F.167 |
| label correction fitted only on the Colombo BAM (C1: 15.59 + 0.541 cf_1 − 0.155 RH), out of fold | swing **2.25 → 1.06**, night +0.22 → +0.03; Akurana swing vs CEA 1.36 → **0.99** (seen data); RH extrapolated at Kandy → candidate label for the registered rebuild, not built | F.168 |
| 🟢 shipped 2024–26 extension: tail correction + interval widening restored 2026-11-01 (chain rerun, parity 0.0, QA 0.0011) | h > 55: 0 → 28–36/yr (locked 29); interval width 18 → 29; CEA 2024–26 daily r 0.728, coverage 0.700 → 0.877; side effect: morning/midday 2.14 vs station 1.52 | F.170 |
| production LCS label vs US Embassy BAM, Colombo (collocated, 667 days) | daily r 0.97; level **0.60**; seasonal swing **×2.25 [1.61, 3.14]** (clean SW-monsoon months crushed); night/midday +0.22 → a mechanism for the seasonal defect; one coastal sensor, not FECT; no production change | F.162 |
| production LCS label vs CEA AAQMS, Kandy (FECT units, seen days) | label/station ratio Jun–Sep ÷ Nov–Mar **0.66 [0.59, 0.83]** Akurana, 0.21 Hantana; monthly profile r 0.82/0.90 vs Colombo; Akurana swing ×1.32 → F.162's distortion appears at Kandy (sites not collocated; supporting only); no production change | F.163 |
| KOALA | *"about 24.5"*, a valley-FLOOR 2019 point, never the basin mean | Senarathna 2024 |
| Kandy population | **98,828** MC residents (2012 census); **~389,000** weekday commuters (World Bank 2020); 422,314 = WorldPop 15 km domain | 2026-09-19 |
| WHO 2021 24 h | IT-1 **75**, IT-2 **50**, AQG **15** | — |
| NBRO (digitised Nirmani 2025) | daily r 0.39; month-climatology r 0.77; annual now −26/−30 % vs β-field | F.128, F.132 |

## 8. Numbers that are RETIRED — never quote these

| retired | use instead |
|---|---|
| "background outranks the first two stations" (H4 +24.6, H5 +59.3) | like for like −0.22 [−0.60, +0.04] (F.124) |
| "15/23 cities cross the raster", X5 [0.00, 0.00], limits 0.24/0.28 | **3/23** after Holm; limits 0.35/0.51 |
| T(t) "R² 0.581" (lagged nowcaster blend) | lag-free **R² 0.33** |
| f = 0.244 / 0.4828 / 0.479 / 0.483 | **0.505**, quoted as within measured 0.36–0.53 |
| basin means 17.0–21.0 (satellite level) | β-scaled 13.6–16.8 (§2) |
| "the field adds day-to-day skill" at Kandy | comparable to scaled CAMS (F.139) |
| 2024–26 as a delivered result | not supported (−40 %) |
| "Kandy ~90 % vehicular" | traffic dominates local **timing**, a minority of **mass** (F.66) |
| "deep night is not the minimum" (FECT) | at CEA the night **is** the minimum (0.69 of midday) |
| "do not recalibrate to CEA" / "CEA kept as an independent check" | CEA 2019→mid-2021 is an input since F.132 |
| burden 431/yr, 300 avoidable | **withdrawn** — method only, no number |
| Spatial CV R² 0.911 | never report |
| Chandigarh −0.80 | NaN, report "—" |
| Colombo as background donor; donor benchmark 0.923 | r 0.604 vs 0.846 pooled / 0.822 matched |
| "4.2×" deep-tropical inversion | exploratory, direction only |
| "monitors three to eight" | stations **three to six** (`pool[:6]`) |
| "saturation at one/two stations" | second station +0.93 [0.37, 1.50] paired (F.116) |
| "deliberate siting beats convenience" | paired −0.044 [−0.095, +0.118] (F.103) |
| dispersion as a working component | lowers rank 0.371 → 0.274; removed (F.128) |
| FECT coverage 77 % as "centring, width right" | in-sample; at CEA the width was too narrow (F.136) |
| interval "covers 90 %" | 87.1 % held out, fails on episodes and JJA (F.140) |
| "11 registrations, 13/38 refuted"; any typed registry count | generated register (§6) |
| all §2 "held-out" CEA results (−1 %, r 0.54/0.75, 0.77, 87.1 %) | V5: r 0.66, within-month 0.63, coverage 0.80, level bracket 15.5–19.1 (F.172–F.175) |
| "beats CAMS" as skill; "tracks as well as reanalysis" | within months ties a zero-parameter blend (F.179) |
| "one station −42 %"; recalibration flat −11 % | −30 % / −46 %; recalibration 11–15 % (F.174) |
| ConvCNP mean r 0.55–0.60 as skill | below the mean of its own inputs, 0.82–0.85 (F.189); its Kandy maps used placeholder observations (F.190) |
| PINN R² 0.932 / 0.765 as transfer | training stations; 3 stations; best of 49 evaluations (F.191) |
| GHAP as independent corroboration; Colombo pair "collocated"; Seneviratne "regional-dominated" | shared inputs; ~2.9 km apart; local biomass + soil (F.179) |

---

## 9. Evidence state, by axis

| axis | status |
|---|---|
| **level (cross-city, daily)** | the estimator runs and reproduces; its gains were against a weak reference (F.124, F.186, F.193); new test in §5 |
| **level (Kandy)** | one reference station; multi-year mean right after β; single years ±~15 %; 2024–26 wrong |
| **day-to-day (Kandy)** | **V5: r 0.66, within-month 0.63 (CAMS 0.52); real before mid-2021, a tie with the free blend after October 2022; the Akurana sensor read directly tracks day to day better (r +0.33 [0.22, 0.41]), smaller error not established, Hantana worse (F.192, corrected).** October field (in-sample, record only): **within months better than CAMS, seasonal swing ~2× too large (sharpened to FECT); one damping parameter beats CAMS out of sample — post hoc (F.152); **reproduced at CEA 2024–26 (swing 3.2 vs 2.0), not at NBRO 2021–22 → not adopted (F.153); **same days CEA≈NBRO (2.66 vs 2.63); NBRO's 4.5× is the Aug–Sep 2021 curfew; CEA swing varies 3.1 (2019) → 1.8–2.0 (2022–26) while the field's is fixed 3.3–3.4× (F.154)**; **season carried by B (zero-fit) beats the fixed shape in 6/6 periods (+0.069 [+0.042, +0.099]) and then beats scaled CAMS on held-out days (+11.3 [+3.0, +19.2]); exploratory, all years seen → register and confirm on the full CEA record (F.155)** |
| **sub-daily shape** | timing right at CEA; night refitted to CEA (F.137); transfers only in the deep tropics (F.55) |
| **spatial pattern** | **assumed**; ceiling measured (ρ ≈ 0.2–0.28); adds nothing at the station (F.140); 300 m transect 110 → 4 µg/m³ means a 1 km cell averages the signal away (F.68) |
| **uncertainty** | near-nominal on ordinary hours; too narrow on episodes and JJA; spatial term unquantified |

## 10. Open questions

| | question | state |
|---|---|---|
| 🟠 **W11** | Kandy level — now set by one regulatory station via β; NBRO −26/−30 %, FECT −5 %; CEA instrument and position now known from print (Spirant BAM, E22), siting quality not | **narrowed, one station** |
| 🟡 **W6** | source mix by geography: core `vehic ≈ 0.5–0.6`, `burn ≈ 0.3–0.4` (F.71) | narrowed |
| 🟡 generality | Colombo: level and season right, no day-to-day skill (F.86/F.87) | located deficiency |
| ⚪ | `A_transport` unscored; ten-city panel all valley/basin, none coastal, does not bracket Kandy | by design |

---

## 11. Data situation

| route | state |
|---|---|
| 🔴 **CEA Kandy AQMS** | public endpoint used; **formal letter + R&D agreement still needed** (letterhead → DG, copy DDG EP; dg@ / chedus@ / randd@ / AQ@cea.lk); full record hourly 2019 → 2026-05 with met; gap 2021-07 → 2022-10. Disclose uses already made. |
| ⚫ Peradeniya islandwide microsensor network | **does not exist** (checked by the author 2026-10-26; CEA's remark was mistaken) |
| 🟠 **KOALA multi-site archive** (QUT/NIFS/UoP, Bowatte & Senarathna) | 8 Kandy units in 2019, 3 sited in 2020 (Senarathna 2021 IJEPR); never specifically requested; **the only existing route to a spatial test of P**. Draft in `kandy_pm25/docs/outreach_drafts_2026-10-26.md` |
| ⚠ **NBRO** | API still at `aq.nbro.gov.lk`, 16 stations, none in Kandy; WAQI lists an NBRO Kandy unit nea8000041 (lead, F.180) |
| 🟡 CEA Kandy live feed | silent 2026-11-30 → 12-17, **reporting again since 2026-12-18** (checked 2026-12-24, pull request 5); not confirmed with CEA for 2027 |
| ⚫ US Embassy Colombo BAM | public feed ended Feb 2025 (label reference has no data after) |
| ⚠ CEA passive NO₂ | will not fix `P_local`; value is f and activity tracing |
| In hand | FECT (2 LCS, 2018–2026) · KOALA/NIFS 2019 · OpenAQ + CNEMC · GEE stack · IMERG · CEA public record |

## 12. Hard rules, short list

- **Verify, never guess.** **No degraded substitutes** — acquire the right thing or say why not.
- **Pair within unit**; a difference of medians is not an effect (#91); report per metric (#74).
- **For every arm, write which data it sees and when** before registering (#104).
- **Read a tier's size out of the code** (#92). **A descriptor must exist with no local observations** (#73);
  **a model calibrated on a record cannot be scored against it** (#68) — CEA 2019→mid-2021 is now such a record.
- **A fix to a derived artefact belongs in the code that derives it** (#70); a build that consumes it regenerates it
  (#90); rebuild from the chain head (#109); never clip a parquet at 0 (#65).
- **Verify outward-facing actions landed** (#77); an HTTP error is not evidence nothing happened (#89).
- **Anchor framing:** KOALA/Senarathna/MAIAC are consistency anchors, never validation; NBRO and RF-CNN are checks.
- **Simplest baseline first** (#120): yesterday's value, the mean of the inputs and the best free product, on the same rows.
- **PINN inference always on Kaggle.**

## 13. Where to go for more

| you want | read |
|---|---|
| session instructions, gotchas, current state | `CLAUDE.md` |
| how it is built | `PROJECT_ARCHITECTURE.md` · `kandy_pm25/docs/MODEL_SPECIFICATION.md` |
| what came out | `PROJECT.md` |
| every finding | ledger **F.1–F.193**; errata E1–E25 `kandy_pm25/docs/thesis_errata_2026-12-15.md` |
| the honest overview | `kandy_pm25/docs/full_audit_2026-12-25.md` (full report in `reports/full_audit_2026-12-25/`) |
| test register | `kandy_pm25/docs/programme_test_register.md` |
| the thesis | `#writing/pool/` (edit there, never `build/`); build `#writing/build/build_docx.py --thesis a` |

**Publication view (2026-12-15):** the **Kandy paper first**, submitted by March 2027: city average, V5 with the blend and the
direct sensor beside it, no map as a result. Paper 1 version 2 follows with 2027 data.
