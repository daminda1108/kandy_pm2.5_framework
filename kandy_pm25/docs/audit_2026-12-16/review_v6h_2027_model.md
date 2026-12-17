# Hostile review of the V6-H model and its 2027 prospective test (2026-12-17)

Read-only review of the model and scorer before lodging. Nothing frozen was modified.
- Scope: prereg draft r2, audit 3, the briefing (Decision 1), ledger F.172–F.185, and the specs for V5 and V6.
- Code: `v5_corrected_rebuild.py`, `v6_nights.py`, `v6h_freeze.py` and `prospective_2027_score.py` (sha `902ea637…`, matches).
- Scratch scripts are in `C:\Users\levi08\AppData\Local\Temp\claude\s\247379704668\scratchpad\kandy_v6h_review\`: `stress_model.py`, `stress_scorer.py`, `par3.py`, `cea*.py`, `d1sign.py`.

**Verdict.** The model's construction is sound for what it claims. The registration is **not ready to lodge**, for two reasons:
- **The bug rule cannot be met from the frozen manifest** (F1).
- **The scorer cannot say "not scorable"** (F2). On the CEA feed's recent record that is the most likely outcome.

Most of the 2027 risk is in the inputs, not the boosters:
- the GEOS-CF v1→v2 bridge;
- the dead-satellite staleness counters;
- CAMS.

Any of these can flip D1 by itself.

## What was verified as correct
- **Parity.** The scorer's functions recompute `prospective_2027_parity.json`: P1 within 3e-5 and D1 within 5e-5 in all three windows (rounding). Manifest, reference-prediction and booster hashes all match.
- **Seeds and quantiles.**
  - Seeds are deterministic: repeat and single-thread predictions are bit-identical.
  - Quantile crossing is handled: values are sorted per seed, and the mean of sorted values stays sorted.
  - No time-trend feature exists, so a 2027 calendar date is not extrapolated (doy and dow are cyclic).
- **LOYO with a 14-day buffer** is implemented as specified. The transductive b_FECT and ρ are already known (audit 3, D12); they have no effect on level-free endpoints.
- **The flooring fix works.**
  - The live feed has no two rows in the same floored hour.
  - 2019–23 has 6 stuck hours; 2024–26 has none.
  - PM2.5 and CO phases agree across set1–4 and the live feed (PM peak 07–08 LT, CO max 18 LT), so `t_local` is consistent on the existing record.
- **P1 is invariant** to the truth level (×1.36), to integer rounding, and to ±1 h stamp shifts.

## FATAL (fix before lodging)

**F1. The bug rule (max |Δ| < 1e-9 on 2019–2025) cannot be met from the frozen manifest.**
- The manifest stores the 24 hour factors rounded to 6 decimals. The reference predictions used the full-precision factors.
- Rebuilding from the manifest gives max |Δ| = **3.0e-5** in every year (`par3.py`). Under §2 as written, any 2027 run is therefore "failed to run".
- Recomputing the factors from `a1/fectoof_seed{1,2,3}.parquet` with `v6_nights.hour_factor` reproduces the reference exactly (0.0), and also reproduces k. Those three files are not hashed anywhere frozen:
  - `6aedd1f5048cce346ea5715c3c583ab861c09273c6f49fe3a0d33f1973632ba0`
  - `ee8be8656e47240ccb5b3d0ac7b70bb9e4ee6e7e161b79f91bbbf80b7a0d3e82`
  - `1b5966c3142c56856b71ecbefe4969d0a343de28d917cf0de938d44012b609e0`

**F2. An empty or short truth record yields a verdict, not "not scorable".**
- Feed silent, or only 2 months: estimates are NaN, yet P1 reads `inconclusive`, D1 reads `not supported`, and both Holm p values are 1.
- 70 % of days removed (G = 2 months): verdicts are still issued.
- The registered rule (≥ 120 valid days in ≥ 8 counting months, extended month by month to 2028-06-30) is **not implemented**, and `WINDOW_2027` is hard-coded.
- The feed has been silent since 2026-11-30, so this is the probable path.

## MAJOR

**M1. The minimum-data rule is likely to fail.**
- On the most recent 12 months of the feed (2025-11 → 2026-10), the frozen truth rules give **150 counting days in only 7 counting months**, which fails the 8-month rule.
- Calendar 2025 gave 49 days in 4 months.
- State this expectation in §3 and §7. The likely outcome is the extension, not "inconclusive".

**M2. The GEOS-CF v1→v2 bridge decides D1, and it is not frozen.**
- With GEOS-CF ×0.75 (v1 is reported 20–50 % high) and no bridge, V5's own night/midday falls from 0.96 to **0.82**, because b_FECT is additive and negative. D1 then becomes **not supported** (−0.0024 [−0.0063, +0.0014]). With ×1.3 the effect reverses.
- The Earth Engine catalogue lists v2 as `NASA/GEOS-CF/v2/ana|fcst/tavg1hr` ([catalogue](https://developers.google.com/earth-engine/datasets/catalog/NASA_GEOS-CF_v2_ana_tavg1hr)). It says v2 "dramatically improves" surface PM2.5 and that v1 and v2 should be treated separately.
- I could not confirm the v2 PM2.5 band name (the v1 band is `PM25_RH35_GCC`), or which v2 collection carries chemistry.
- The prereg names neither, and lets the map be fitted after lodging. It also gives no rule for values beyond the Aug–Dec overlap range, although the March peak lies outside it. And it does not say whether the blend uses bridged or raw v2.

**M3. The dead-satellite rule is underspecified.** Terra has ended and Aqua is ending, and the staleness counters are features.

| scenario | mean | within-month RMS change vs base | night/midday |
|---|---|---|---|
| MAIAC NaN, including `hours_since_aod_overpass` | 19.21 | 0.047 | 0.976 |
| MAIAC value NaN, counter left running | 20.06 | 0.063 | 0.942 |
| TROPOMI ended, counter running past the training maximum of 383 h | 19.26 → **15.20 (−21 %)** | 0.142 | — |

"MAIAC features enter as NaN" must name the counter too, and the same rule is needed for TROPOMI.

**M4. A 2027-like input set changes the model materially.** Combined case: v2 ×0.75, MAIAC and NO2 dead, CAMS absent.
- Mean 19.3 → 14.9.
- Night/midday 0.96 → 0.73.
- P1 interval about doubles.
- D1 becomes **not supported**.

The test is therefore of V6-H under 2027 input availability. Before lodging, the "expected" section needs a 2024-10 → 2025-08 replay under the registered 2027 input rules (`stress_model.py` pattern).

**M5. The decision rule is ambiguous.** Verdicts come from unadjusted 95 % intervals, and the Holm p values are printed "beside". No family α is stated, and nothing says which of the two governs. The P1 "better" test (hi < 0) is also a second hypothesis that the text does not order.

**M6. The 2027 comparators are built outside frozen code.**
- `--blend` accepts any daily parquet:
  - a tz-aware index raises a TypeError;
  - an index of UTC dates silently misaligns the days.
- The V5 2027 series is also user-supplied, and no frozen V5 reference predictions exist for checking it.
- No frozen operational predictor exists. Its logic is inline in `v6h_freeze.main()`, which refuses to rerun.

**M7. Truth pull (`pull_cea_kandy_aqms.py`).**
- Per-day raw JSON is cached forever. A day fetched while the feed is silent or partly filled is never fetched again.
- `--hourly` rewrites the CSV with only `--start..--end`, and the defaults are 2019–2023. A monthly pull with defaults deletes the live record. The parity also depends on this mutable CSV.
- If a later manual upload overlaps the live feed, the two are averaged per hour, with no rule for which source takes precedence.

**M8. A time-zone error flips D1 and nothing guards against it.**
- Truth +5:30 gives D1 +0.0055 (not supported); −5:30 gives +0.0165. ±1 h stays supported.
- The live `hh:59:59` block (2025-09/10) is ambiguous by 1 h.
- Gotcha #106 depends on an identifier convention that CEA can change.
- Note: the live feed's O3 cycle peaks at 02 LT, and its NO2 max/min ratio is 196. Do not use either gas as a phase check. Use PM2.5 and CO.

## MINOR
- **m1. D1 is a weak test.** V6-H beats V5 in **37 of 37** months of 2019–23, and five months suffice. D1 is supported whenever CEA nights stay below V5's. State this prior.
- **m2. The stuck filter is evaded by a single missing hour.** 755 copied hours survived an injected run with one gap. Also add the retention assert proposed in audit 3.
- **m3. Daily means use different hours.** The model's daily mean uses all 24 h; the truth uses ≥ 18. The dropped hours are mostly night (PENDING zeros fall 73 % at 22–05). Score on matched hours.
- **m4. The per-UTC-year rescale shortens the first day.** Local 2027-01-01 00–05 lies in UTC 2026, so a UTC-2027 grid has only 19 h that day. A Jan–Feb-only run differs from a full-year run by 0.08 % (level only).
- **m5. The margin is treated as fixed.** Δ is estimated on the same data, but the p-value treats it as fixed.
- **m6. Minor code facts.**
  - The D1 docstring says "≥ 5 valid days", but the code effectively requires 8.
  - The reference predictions have 15 hours with mid ≤ 0 (min −4.7). These are harmless to the endpoints.
- **m7. CAMS sensitivity.** CAMS absent gives mean +14 %, so the near-real-time variant (forecast analysis instead of EAC4) is a real distribution shift. Check that EAC4 continues to be extended before relying on mid-2028 scoring; I did not verify this.

## Proposed amendment (apply before lodging; the scorer gets a new sha, and parity is rerun)

**A. Prereg §2, add after the reference-predictions sentence:**
```diff
+ The hour factors used are the full-precision values recomputed by `v6_nights.hour_factor` from
+ `a1/fectoof_seed{1,2,3}.parquet` (sha256 6aedd1f5…, ee8be865…, 1b5966c3…), stored as
+ `frozen_v6h/hour_factors_full.json` (sha256 recorded here). The manifest's 6-decimal values are descriptive.
+ The operational predictor is `scripts/v6h_predict.py` (sha recorded here). It must reproduce
+ `reference_predictions_2019_2025.parquet` to max |Δ| < 1e-9 before any 2027 prediction is made.
+ V5 reference predictions 2019–2025 are stored likewise for the D1 comparator.
```

**B. Prereg §4, replace the MAIAC and GEOS-CF bullets:**
```diff
- If MAIAC is unavailable for 2027 its features enter as missing (NaN)…
+ For any satellite stream with no retrieval in the window (MAIAC, TROPOMI): value, staleness counter and derived
+ ratio are all NaN (`aod_maiac`, `hours_since_aod_overpass`; `tropomi_no2_mol_m2`, `hours_since_no2_overpass`,
+ `no2_blh_ratio`). Where a stream still reports, counters are capped at their training maxima (9812 h, 383 h).
- Bridge rule: a variance-preserving quantile mapping … fitted on … 2025-08-04 → the last v1 hour…
+ GEOS-CF v2: collection <ID>, band <NAME> (verified before lodging). Quantile map v2→v1 fitted on
+ 2025-08-04 → 2026-01-01 hourly, 1 % steps; beyond the fitted range, the ratio at the 1st/99th percentile is applied.
+ Fitted BEFORE lodging and stored with its sha256. The derived features (dt_1h, dt_3h, anom_24h) and c_prior are
+ recomputed from the bridged series. The blend uses the bridged v2. Its effect on the 2025-08 → 2025-12 predictions
+ (night/midday, D1 vs CEA where available) is reported in §5 now.
```

**C. Prereg §5, decision rule:**
```diff
+ Family-wise α = 0.05, one-sided. P1 (non-inferiority, then superiority in fixed sequence) and D1 are judged by
+ Holm-adjusted one-sided p < 0.05; the intervals are descriptive. "not scorable" overrides every verdict when §3's
+ sufficiency rule fails. D1's prior: 37/37 months negative in 2019–23 (in-sample).
+ Expected values under the §4 input rules (2024-10 → 2025-08 replay): <table>.
```

**D. Prereg §3, truth protocol:**
```diff
+ Each pull refetches the last 35 days (cache deleted for them), rebuilds the CSV over 2019-01-01 → today, and records
+ its sha256. The live feed takes precedence over any later manual upload for the same hour, which is reported
+ separately. Phase guard: on the pooled window, the PM2.5 morning maximum falls in 06–09 LT and the CO evening maximum
+ in 17–20 LT; otherwise scoring stops and the stamp convention is resolved with CEA before anything is scored.
```

**E. Scorer diffs** (`prospective_2027_score.py`):
```diff
@@ def score(v6h_h, v5_h, blend_d, oh_raw, win, stuck=True) -> dict:
     od = counting_days(daily(oh))
+    nd, nm = len(od), od.index.to_period("M").nunique()
+    if nd < 120 or nm < 8:
+        return {"window": list(win), "valid_days": int(nd), "months": int(nm), "status": "not scorable"}
@@ def truth_hourly
-        h = full[~bad].dropna()
+        h2 = full[~bad].dropna()
+        if bad.sum() == 0: assert len(h2) == len(h)
+        h = h2
@@ def main
-    ap.add_argument("--v6h"); ap.add_argument("--v5"); ap.add_argument("--blend")
+    ap.add_argument("--v6h"); ap.add_argument("--v5"); ap.add_argument("--grid", nargs="+")
+    ap.add_argument("--end", default="2027-12-31")   # month-by-month extension, at most 2028-06-30
@@ score mode
-        bl = pd.read_parquet(a.blend).iloc[:, 0]; bl.index = pd.to_datetime(bl.index)
-        out = score(load_series(Path(a.v6h)), load_series(Path(a.v5)), bl, oh, WINDOW_2027)
+        assert a.end <= "2028-06-30"
+        G = pd.concat([pd.read_parquet(p)[["datetime_utc","cams_pm25_raw","geos_cf_pm25_raw"]] for p in a.grid])
+        G = G.rename(columns={"datetime_utc": "t"}); G["t"] = pd.to_datetime(G.t, utc=True)
+        c, g = daily(V.to_local(G, "cams_pm25_raw")), daily(V.to_local(G, "geos_cf_pm25_raw"))
+        bl = np.sqrt((c / c.mean()) * (g / g.mean()))
+        out = score(load_series(Path(a.v6h)), load_series(Path(a.v5)), bl, oh, (WINDOW_2027[0], a.end))
+        out["phase_check"] = phase_check(oh)          # refuses on failure
```
Optional, but recommended for m3: compute the model's daily means only over the hours the truth has (pass `oh.index` to `daily`).
