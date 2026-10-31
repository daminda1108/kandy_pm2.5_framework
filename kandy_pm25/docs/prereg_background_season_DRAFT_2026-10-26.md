# Pre-registration DRAFT — the seasonal cycle of Kandy PM2.5 carried by the regional background

**Status: DRAFT, 2026-10-26. Not lodged.** Lodging waits for the author's own reading (standing rule) and for the CEA R&D
agreement to permit this use of the data (the agreement asks for written notice of any processing). Bracketed items are
filled at lodging. *2026-10-29: §1 gains background paragraphs on F.162 and F.163 and §8 their files; no hypothesis,
construction or rule changed.*

## 1. Background and what is already known

The delivered Kandy field (additive background-plus-increment, ledger F.1–F.151) takes its month-to-month shape from
one fixed climatology: `sharpen_T_diurnal.py` rescales the temporal anchor so that its monthly profile equals the FECT
low-cost sensors' 2019–2023 profile in every year. Its monthly max/min is therefore 3.3–3.4× in every year. The CEA
regulatory station's swing varies by year: 3.12× (2019), 2.52× (2020), 1.84× (Oct 2022 – Sep 2023), 2.00× (2024–26)
(F.154). CEA and NBRO agree on the seasonal contrast on days they share (F.154).

In an exploratory test whose specification was committed before scoring (F.155, spec `1e5a735`), a construction with
**no parameters fitted to CEA** — the local increment made aseasonal so that the seasonal cycle comes only from the
regional background B, which varies from year to year — beat the delivered field in 6 of 6 periods, 2019–2025
(pooled level-free advantage +0.069 [+0.042, +0.099]). **Every CEA year used there had been looked at before the test
was designed (F.152–F.154).** This registration asks whether the result holds on CEA data nobody has seen.

**A candidate mechanism (F.162, added 2026-10-29; background only).** The FECT profile the delivered field is
sharpened to is built from the production low-cost label (Barkjohn correction at a constant RH of 80 %). That same
label was collocated with a reference beta-attenuation monitor (US Embassy Colombo) for 667 days in 2022–24, with
rules fixed before scoring. Daily r was 0.97, but the label/reference ratio fell from 0.70–0.76 in November–March to
0.29–0.32 in June–September, so the label's seasonal max/min was **2.25× [1.61, 3.14]** the reference's. If the FECT
units behave alike, sharpening to their profile imports an instrument artefact into the season. That would explain why
a season taken from B, which uses no low-cost data, does better. Caveats: one coastal sensor in marine monsoon air, not
the FECT units; its level bias (0.60) does not transfer to Kandy (F.131).

**At Kandy (F.163, added 2026-10-29; background only).** Against the CEA station, with rules fixed before scoring, the
same label's ratio to the station in June–September is 0.66 [0.59, 0.83] of its November–March value at Akurana and
0.21 [0.16, 0.42] at Hantana; the month-by-month pattern correlates 0.82 and 0.90 with Colombo's, and Akurana's
seasonal swing is 1.32× the station's. The FECT units are not at the station, so a real seasonal change in the
site-to-station difference cannot be ruled out, and every CEA day used had been seen before. **F.162 and F.163 change
nothing below.** The
hypotheses, constructions, data, power and decision rules are as written on 2026-10-26. A re-corrected low-cost label is
not part of either construction; if one is ever used, it needs its own specification.

## 2. Hypotheses

- **H1 (primary).** In the confirmation window, the background-carried season (V3) has lower level-free daily squared
  error at the CEA station than the delivered construction (V0). Test: paired difference V0 − V3 per day, mean over the
  window; one-sided 95 % lower bound from resampling calendar months > 0.
- **H2 (secondary).** V3's monthly max/min is closer to the station's than V0's (|log(V3/obs)| < |log(V0/obs)|).
- **H3 (secondary).** V3's level-free daily squared error is lower than that of CAMS scaled to CEA (frozen as F.139:
  linear fit on CEA 2019-01-01 → 2021-06-30). **Stated prior:** on already-seen data (Oct 2022 – Aug 2023) this
  comparison was +0.013 [−0.018, …], i.e. not supported; V3's earlier absolute advantage over scaled CAMS was mostly level.

## 3. Constructions (frozen)

For each calendar year, at the CEA cell (7.2906 N, 80.6337 E), daily means (Asia/Colombo days; hours pooled across
yearly files before averaging):
- **V0** delivered field: `pm25_q50` of `kandy_decomp_predictions_{y}_additive_v3[_drv].parquet`.
- **V3** = B + E × clip(Ē_year / Ē_month, 0.25, 4), with E = V0 − B, B the delivered background
  (`B_background_hourly_{y}_v2[_drv].parquet`), Ē_month and Ē_year the increment's means over that calendar month and
  year. No parameter is fitted to any observation.
Both are computed by `scripts/confirm_background_season.py` at commit **[hash at lodging]**, which reproduces the F.155
value for Oct 2022 – Aug 2023 exactly (`--parity`: +0.0698).

## 4. Confirmation data (not yet seen)

- **Primary window (prospective):** the 12 calendar months starting on the first day of the month after lodging
  **[e.g. 2026-12-01 → 2027-11-30]**. CEA Kandy AAQMS daily means (≥ 18 hourly values), from the record supplied under the
  R&D agreement where available, otherwise the public `aq.cea.lk` feed (live feed stamps are local time, gotcha #106).
  The field for these dates is the driver-anchored tier, built by the builders frozen at the lodging commit
  (`kandy_driver_tier_build.py` → `kandy_extension_fields.py` → `build_additive_field_v3.py`). Its level is known to be
  off (F.132); all three hypotheses are level-free for that reason.
- **Secondary set (retrospective, unseen):** days present in the agreement record but absent from the public pull used
  so far (pulled to 2026-10-10), if there are at least 60 of them. Scored the same way and reported separately.
- **Not confirmatory:** agreement-record values for days already seen (reported only as a sensitivity check).
- Nobody inspects CEA data in the primary window before it closes and the analysis is run; the field is built before
  the CEA data are joined.

## 5. Power

Resampling the 46 monthly blocks of F.155 (assuming the effect size seen there), the probability that the one-sided
lower bound exceeds zero is **0.67 (6 months), 0.81 (9), 0.88 (12), 0.97 (18)**. Effects found after looking at data
usually shrink, so these are upper estimates.

## 6. Decision rules (written now)

- **H1 supported** → the construction is adopted: seasonal sharpening to FECT removed from `sharpen_T_diurnal.py`
  (the CEA hour-of-day shape is kept) and the increment made aseasonal in the field builders, by one rebuild from the
  chain head (gotcha #109), checked by parity against `confirm_background_season.py`, then propagated to the release,
  webapp and reports (gotcha #55).
- **H1 not supported** → production unchanged; F.152–F.155 reported as a located defect whose fix did not confirm.
- **Too little data:** if the window has fewer than 9 months with ≥ 10 valid CEA days, it is extended month by month
  up to 18 months; no other change.
- H2 and H3 never decide adoption; they are reported whatever they show.

## 6a. DRAFT amendment A (2026-10-31) — a second arm with reference-equivalent labels (plan 3a/3b; for the user's read)

**Why.** F.162/F.163 trace the season defect to the low-cost label itself; F.168 shows a correction fitted only on
the Colombo BAM removes it out of fold (swing 2.25 → 1.06) and brings Akurana's swing to the Kandy station's (1.36 →
0.99, seen data). V3 repairs the season downstream; V4 repairs it at its cause.

**V4 construction (to be frozen in a script with a parity check before lodging, built and inspected only on dates
before the confirmation window):**
1. Label: `ref_eq = 15.59 + 0.541·cf_1 − 0.155·RH` (F.168 all-months fit, coefficients frozen), PurpleAir QC as in
   `calibrate_fect.py`; **RH rule [user decision]:** proposed cap at 74 % (the Colombo 95th percentile); hours with no
   RH dropped.
2. T(t): the same lag-free LightGBM (features, hyper-parameters, conformal wrap unchanged) retrained on `ref_eq`.
3. Sharpening: the CEA hour-of-day shape (F.137) and the weekly factors (F.167) kept; **seasonal sharpening to FECT
   removed**. Level: β refitted by the F.132 rule (CEA 2019-01 → 2021-06) on the V4 anchor.
4. Field: the frozen builders, unchanged.

**Hypothesis H1b (co-primary [user decision]).** As H1, with V4 in place of V3. If co-primary, H1 and H1b are tested
with Holm's correction at one-sided 0.05.
**Decision.** H1b supported → V4 adopted (it fixes the cause); otherwise H1 decides as in §6. Both supported → V4.
**Power.** Not yet computed for V4; the F.155 resampling will be repeated on V4 (seen data) before lodging.
**Built on seen dates (2026-10-31, F.169):** `scripts/build_v4_anchor_seen.py` (`a63acab`), control arm parity 1e-15.
On 2022-10 → 2023-12 (seen): squared error V0 0.193 / V3 0.125 / V4 0.109; swing station 1.84, V4 1.95. Before
lodging, a frozen confirmation version must compute V4 for the prospective window from the driver-anchored tier (the
2024+ chain retrained on the corrected label), which does not exist yet.

## 7. Deviations

Any change after lodging is written as a dated amendment before the confirmation data are analysed. Bugs found after
analysis are fixed, and both the registered and corrected results are reported.

## 8. Files

Spec of the exploratory test: `docs/spec_year_varying_season_2026-10-26.md`; exploratory scripts
`scripts/year_varying_season_2026_10_26.py`, `scripts/physics_plan_tests_2026_10_26.py`; confirmation script
`scripts/confirm_background_season.py`; ledger F.152–F.155. Mechanism evidence (§1): ledger F.162, spec
`docs/colombo_collocation_spec_2026-10-29.md`, script `scripts/colombo_collocation_check.py` (committed `750f494`
before scoring); ledger F.163, spec `docs/fect_cea_season_ratio_spec_2026-10-29.md` (committed `c4f7732` before
scoring), script `scripts/fect_cea_season_ratio.py`.
