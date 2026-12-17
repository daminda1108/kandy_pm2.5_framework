# V6-H 2027 registration: pre-lodging fixes r4 (2026-12-17/18)

Answers `review_v6h_2027_model.md` (M1–M8, minors). F1/F2 were fixed in r3 and not redone. Nothing about the model was
changed: boosters, C8, hour factors, conformal k and the reference predictions are untouched. Not committed. The
registration text is in `docs/prereg_v5_prospective_DRAFT_2026-12-15.md` (§3–§5, §7 and "Pre-lodging amendment r4").

## Files

| file | status | sha256 |
|---|---|---|
| `scripts/prospective_2027_score.py` | rewritten (r4) | `e3527da27aafa082db74af28366397b629868b0db89519e2c524d624e6ed94ff` |
| `scripts/v6h_predict.py` | new: operational builder + predictor | `66df8fe386b672dbeca145951f498df29549734f9beaded4b93693fd1a7f43b2` |
| `scripts/v6h_geoscf_bridge.py` | new: bridge fit/apply | `2e35e30afcb991c3df0d8433dac50fd55c79356028b56ca6305f3785ee80d7f9` |
| `scripts/v6h_geoscf_bridge_pull.py` | new: GEE pull of the overlap | `da9770c808a8c45bc588d697f6a23cfeae6d07462b7281b185e46d015ecfc45b` |
| `scripts/pull_cea_kandy_aqms.py` | hardened | `ceaa358d31996a9e7693ccce0471a4d8bf66aa6df9f6be0447b8f41a91ec257b` |
| `scripts/v6h_r4_sensitivity.py` | new: M2/M4 sensitivity (descriptive) | `faa8508c…` |
| `scripts/tests/test_prospective_2027.py` | new: 27 tests (1 slow) | — |
| `frozen_v6h/geoscf_bridge_r4.json` | new, frozen once | `8a4dcd3d175b17c4ab8d85209bc584e73fab1bca6647bb5f34f95039bf9f0f09` |
| `frozen_v6h/phase_reference_r4.json` | new, frozen once | `26c60758b42503c8cadfd433971eadeb1476757709ed20183c908c208f584fea` |
| `frozen_v6h/reference_predictions_v5_2019_2025.parquet` | new, written once | `d8e8de3229fd65a2eff65b77e6f490415e354a6e52667d1869e9f056e2f2fc0c` |
| `frozen_v6h/MANIFEST.json` | unchanged (r3) | `eb00307345d3c86f0aee83ad90282d2dde6e05099371b9d2cbc5caca9f67ef33` |
| `data/external/geos_cf_bridge/{v1,v2}_kandy_hourly.csv` | new (pulled 2026-12-17) | `f1952259…`, `cf75c6ef…` |
| `v5_audit_2026-12-15/r4_sensitivity.json`, `prospective_2027_parity.json` | regenerated | parity `ec89aa30…` |

`frozen_v6h/` is `kandy_pm25/data/processed/experiments/v5_audit_2026-12-15/frozen_v6h/`. All writes are temp file +
`os.replace`; the three frozen files refuse to be overwritten.

## Per defect

- **M1.** Stored CEA record 2024-10 → 2026-10: 14/25 months count; last 12 months 150 days in 7 months (fails). The
  rule was not loosened. Scorer: `choose_end` tries 2027-12-31 then each month end to 2028-06-30; an end must be covered
  by the `--asof` pull date and by the CAMS of the inputs; first end meeting ≥ 120 days / ≥ 8 months is scored;
  otherwise PENDING (ends still to come) or NOT SCORABLE. Prereg header's "≥ 60 days, to 2027-12-31" removed.
  Expected: P ≈ 0.33–0.38 of meeting the rule by 2027-12-31, ≈ 0.89–0.92 by 2028-06-30 (binomial with the observed
  56–58 % month rate); NOT SCORABLE if the silence since 2026-11-30 persists.
- **M2.** Earth Engine: `NASA/GEOS-CF/v2/ana/tavg1hr`, band `PM25_RH35` (203 bands; `v2/fcst` is per forecast cycle;
  `v2/rpl` absent); v1 `rpl` ends 2026-01-02 11:00 UTC. Fresh v1 pull equals the stored 2025 CSV exactly. Overlap
  3,624 h: v2/v1 mean 0.92, hourly r 0.75, v2 daily cycle much flatter (night/midday 2.2 vs 3.5). Candidates Q / H /
  QH declared before fitting; 2-fold alternating-ISO-week CV on log RMSE chose H (0.369; Q 0.456, QH 0.434, raw 0.427):
  log v1 = a_h + 0.730 log v2. Wired into `build_operational_grid` (v1 to its last hour, bridged v2 after; derivative
  features recomputed as in training; test shows the feature code equals the builder's to < 1e-6). D1 flip removed
  under emulated v2 (3/3 seeds supported vs 0/3 raw); on real v2 (3 months) the bridged D1 equals v1's (−0.0054 vs
  −0.0056; raw −0.0009). Residual risk: an unseen level shift (×0.75) is only partly absorbed.
- **M3.** Satellite features: MAIAC `aod_maiac`, `hours_since_aod_overpass`; TROPOMI `tropomi_no2_mol_m2`,
  `hours_since_no2_overpass`, `no2_blh_ratio`. Counters had no NaN in training (LightGBM missing_type None → NaN
  becomes 0); values had (missing_type NaN). Candidates for an ended stream scored on 2023-01 → 2025-08 without CEA,
  by within-month RMS change: NaN 0.053/0.064/0.086 (MAIAC/TROPOMI/both), cap 0.088/0.149/0.145, median counter
  0.062/0.070/0.092 → NaN rule. "Ended" = the GEE collection's last image; reporting streams handled as training.
  GEOS-CF, CAMS and ERA5 features unaffected; CAMS EAC4 assimilates MODIS AOD (indirect).
- **M4.** Combined 2027-like replay (bridged pseudo-v2, both satellites ended, EAC4 present): D1 supported 3/3 seeds,
  P1 −0.020/−0.007/+0.014, intervals 1.1–1.7× wider, level +1 to +8 %, V6-H night/midday 1.11–1.15. No CAMS: +18–25 %.
  (The review's combined case — unbridged ×0.75, MAIAC counter running, CAMS absent — made D1 unsupported.)
- **M5.** One-sided family α 0.05; Holm-adjusted p values govern {P1-NI, D1}; superiority fixed-sequence after NI;
  intervals descriptive. Parity: p and interval verdicts agree in all windows.
- **M6.** `v6h_predict.py` builds V6-H, V5 and the comparator inputs; refuses unless it reproduces both reference files
  to < 1e-9 (0.0 / 0.0); the scorer refuses unless the predictor sha, the bridge sha, the reference check and the output
  hashes match, and forms the blend itself. tz guard: tz-aware converted, naive refused unless declared UTC.
- **M7.** Pull: rebuild from the whole cache (never from `--start..--end`; `--end` defaults to today), 35-day re-fetch,
  cached silent live-era days re-fetched, cache replaced only after a successful response, append-only guard
  (`--allow-revision` archives and logs), previous CSV archived by sha, `pull_log.jsonl`, live over manual with the
  manual value written to `kandy_aqms_hourly_manual_overlap.csv`. Rebuild from the current cache = stored CSV, 30,934
  rows, 0 differences. The pull itself was not run (no download needed; night-window rule).
- **M8.** Phase guard (pooled lag ≥ 2 h or a quarter ≥ 3 h refuses; quarter 2 h flagged) against a frozen 2019–2025
  PM2.5 profile; ±5–6 h shifts refuse, +1 h passes (test). Lags 0 in every 2019–23 quarter. Identifier check: the live
  `identifier` is the hour's UTC epoch, so created_at − epoch should be 5.5 h; 4,564 rows agree, **47 rows of
  2025-09-03/04 do not** (offset ≈ 0.1–0.7 h, i.e. stamped near UTC) and are excluded (1.0 % < 5 % limit). This may be
  the "hh:59:59 ambiguous block" of the review; it should be raised with the CEA.
- **m1** prior stated. **m2** stuck rule bridges ≤ 2 h gaps + retention assert (2019–23 stuck hours 6 either way).
  **m3** matched hours (moves P1 parity −0.0131→−0.0109, +0.0058→+0.0055, −0.0076→−0.0061; verdicts unchanged).
  **m4** whole UTC years from 2026-01-01 enforced. **m5** kept, justified (Δ's sampling error ≈ ±0.001 vs half-width
  0.016). **m6** docstring fixed; non-positive model hours documented. **m7** not verifiable now; fallback exists.

## Parity (scorer r4)
pre −0.0109 non-inferior (p_NI 0.004), D1 −0.0125 supported · post +0.0055 inconclusive (p_NI 0.19), D1 −0.0105
supported · all −0.0061 non-inferior (p_NI 0.003), D1 −0.0120 supported. Phase lag 0. Truth loader identical to
`V.cea_hourly` on 2019–23.

## Not done / for the author
- The prereg §5 "expected" bullets other than P1/D1 (old level-free numbers) were left as they were.
- The CEA silence and the 47 off-convention rows need the CEA; the author lodges after reading §3–§5.
- `CLAUDE.md`/ledger not updated (no commits requested).
