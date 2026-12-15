# Thesis errata found after submission (skeptical audit, 2026-12-15)

The thesis (S/20/005, submitted) is frozen. This list records which of its statements the 2026-12-15 audit
(`docs/skeptical_audit_2026-12-15.md`, ledger F.172–F.174) shows to be wrong or to need a caveat, with the
corrected value where one exists. Line numbers refer to the plain-text export of the submitted .docx.

| # | thesis statement (where) | problem | corrected / honest statement |
|---|---|---|---|
| E1 | Held-out CEA: daily r 0.54, within-month r 0.75 (abstract l.59; Table l.698; §3 l.789, l.986) | **Not held out.** Akurana trained on 270 of the CEA "held-out" days (3,763 rows) and tracks CEA at r 0.85–0.92 (S1). | Refit without the window: within-month r 0.42–0.45 vs scaled CAMS 0.53. The corrected anchor V5 (no CEA input): within-month r 0.63 vs CAMS 0.53, daily r 0.65 (all 858 days). |
| E2 | Pooled level bias −1 % [−21, +21] on held-out days (l.59, l.959, l.982) | The level factor β 0.80 was fitted to CEA 2019→mid-2021 and chosen within an hour of first looking at CEA (S4); the post-restart station level stepped up ×1.36 (S5). | The level is not identified: 15.5 µg/m³ if scaled to CEA, 19.1 at the satellite level, 2019–23 basin mean. |
| E3 | Night/midday ratio 0.77 vs station 0.69; interval coverage 87.1 % held-out (l.59, l.815) | Both the CEA hour factors and the ×1.55 widening were fitted to CEA (F.137) and then scored on CEA days that the anchor had also seen (E1). | V5 with no CEA input: night/midday 1.07 vs 0.77 observed (nights too high, open); hourly coverage 0.81, daily 0.96. |
| E4 | Seasonal cycle and its uncertainty (Table l.700: field swing 3.40 vs CEA 1.84) | Correctly reported as a defect; the cause is now known: the FECT seasonal sharpening and a label correction that distorts the season (Colombo swing ratio 2.30). | Removing the sharpening and correcting the label on the Colombo reference: V5 swing 2.30 vs CEA 1.92, monthly r 0.77 (was 0.57). |
| E5 | One station read on the day −42.1 % [31.8, 54.9], two −53.3 %, recalibration 11.0 % (abstract l.59, §7 l.929) | The "day" arms also fitted on two further stations; the recalibration arm was fitted on the same two stations for every k, so it was flat by construction (S6, F.174). | k stations alone: one −29.5 % [18.4, 45.4], two −45.5 %, five −59.8 %, eight −64.8 %; marginals +29.5, +9.2, +3.9 … points, no step at two. Recalibration on the k stations: 11.3 → 14.7 %. The qualitative conclusion (daily reading ≫ recalibration) stands. |
| E6 | Bud1 = two stations (ladder design) | Not disclosed that two is Kandy's sensor count, fixed in code before any result (`budgets.py`). Asked at the defence. | Disclose; the curve shows no jump at two (E5). |
| E7 | Ten-city transfer scorecard as evidence for the model | The scores are reproduced by the two anchor stations alone (seasonal 0.987 vs 0.984, diurnal 0.881 vs 0.899); the anchor pair (elevation extremes) deviates from the pre-registration (S6). | Report with an anchors-only baseline; it shows that the machinery transfers, not that the spatial pattern adds skill. |
| E8 | Local fraction f ≈ 0.505 as a finding (l.1851–1867) | f, B and P are constructions: the coherence cap binds on 66–80 % of hours, B tracks daily-minimum T (r 0.93–0.96), seven different f values exist (S7); and f was computed on the retired anchor. | State f as a constructed partition under stated assumptions (range 0.45–0.52 under the cap choices), not as a measurement. Not yet recomputed on V5. |
| E9 | Training data (FECT, 2019–2025) | A quality-flag mismatch dropped 65 % of Akurana hours (high-humidity bit treated as a fault, S3); the model was trained with the old wrong elevations (1,538/1,698 m) and run with the corrected ones in 2020–23 (S9). | Fixed in `build_dataset_v3_hourly.py` (QC) and in the rebuilt V5 grids; 36,568 training hours instead of 19,686. |

What the thesis gets right and the audit confirms: CEA timing is sound (peaks 07 and 18 LT); the seasonal
and day-to-day signal is carried mostly by the regional background; within-city spatial structure is not
identifiable from two sensors; a station's value lies in its daily reading.
