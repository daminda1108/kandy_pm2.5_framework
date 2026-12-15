# Spec V6 — removing the night excess (2026-12-15)

Written before any V6 score; sha256 appended to `experiments/v5_audit_2026-12-15/SPEC_SHA256.txt`. Parent: the V5 spec
and addendum A1. Everything not named here is unchanged from V5 (features, learner, LOYO with a 14-day buffer, seeds 1–3,
level constant C8, conformal rule, scoring code).

## Diagnosis (no CEA data used)
Night/midday below is the ratio of the 00–04 to the 12–15 local hours, on daily-normalised series.
1. **The learner damps the daily cycle.** Night/midday on FECT out-of-fold days:

   | sensor | label | V5 model |
   |---|---|---|
   | Akurana | 0.971 | 1.035 |
   | Hantana | 0.935 | 0.983 |

2. **The label under-corrects humidity at night.**
   - At Colombo the V5 label over-reads the BAM by 6 % at RH 90–94 and by 12 % above 94.4, which is the top of the fit.
   - Its night/midday is 1.080 against the reference's 1.022.
   - Kandy ERA5 RH is 93–95 % at night, and 47 % of Kandy night hours exceed the Colombo maximum, where the V5 label
     clamps RH.
   - V5's RH term is additive, which is not the physical form: hygroscopic growth multiplies the dry mass.
3. **A residual site difference cannot be removed by the model.** The Kandy labels have night/midday 0.88–0.94; CEA
   (city centre) has 0.77.

## C-L Label form, chosen on Colombo only
Candidates, all fitted on PurpleAir 29677 against BAM 7802 with ERA5 RH:
- **L0** (V5): a + b·cf1 + c·RH, with RH clipped to the Colombo 1–99 % range.
- **L1** (κ-Köhler): (a + b·cf1) / (1 + κ·w/(1 − w)), w = min(RH, 98)/100, κ ≥ 0. Nonlinear least squares.
- **L2** (interaction): a + b·cf1 + c·RH + d·cf1·RH, RH clipped as L0.

**Selection rule:**
1. Extrapolation test, which mimics Kandy nights: fit on hours with RH ≤ 90 and score on hours with RH > 90. The
   score is the mean of (log label − log ref)² over those hours, with ref > 2.
2. The form with the lowest extrapolation score is chosen, unless its leave-one-month-out hourly RMSE is more than 5 %
   worse than L0's. In that case the next form is taken.
3. All scores are reported.

## C-H Hour calibration from the labels, nested
- For outer year y, inner models are trained (seed 1) on the years other than y and z, for each z ≠ y. They predict the
  FECT hours of year z.
- The factor F_y(h) is the mean daily-normalised label at local hour h divided by the mean daily-normalised inner
  prediction at h. Both sensors are pooled; a day counts if it has ≥ 18 hours.
- The outer prediction for year y (seed mean, all three quantiles) is multiplied by F_y(h), then rescaled so that its
  mean over year y is unchanged.
- The deployed model uses factors from LOYO on all years. CEA data are not used anywhere.

## Arms (all reported)
- **V6** = C-L + C-H.
- **V6-L** = C-L only.
- **V6-H** = the V5 label + C-H.

## Endpoints, scored once on CEA 2019–2023 (all 858 days)
- **Primary (the night fix):** |log(model night/midday ÷ CEA night/midday)|, profile hours, smaller than V5's (V5:
  1.066 vs 0.774). **And** the paired level-free daily error V6 − V5 has a 95 % upper bound < +0.01, so the day-to-day
  skill is not lost.
- **Secondary:**
  - E1 vs CAMS in each window;
  - profile r;
  - hourly and daily coverage;
  - FECT out-of-fold night/midday against the labels;
  - KOALA 2019 diurnal r.
- Night/midday at CEA is the quantity targeted, so this is not a blind score. The remaining gap to CEA that the Kandy
  labels themselves carry (point 3 above) is reported, not fitted.
