"""extension_tail_correction.py — restore the episode regime the driver tier cannot
produce (2026-08-07, fixes F.37).

THE DEFECT
----------
The 2024-2026 driver-anchored tier reproduces the mean, the seasonal cycle and the diurnal
cycle well, and destroys the tail: hours above 55 ug/m3 fall from 85/yr in the locked years
to 0.5/yr, and the anchor has a hard ceiling at 56.5 ug/m3 (the 99.2nd percentile of the
locked distribution). Cause: a quantile GBM predicts leaf averages, cannot extrapolate past
its training targets, and `sharpen_to_locked()` corrects only the (hour-of-day) and (month)
CLIMATOLOGIES -- its own docstring says "synoptic variability are untouched".

THE FIX
-------
Quantile mapping of the *bias*, learned on the overlap period. NOT a naive remap of the
extension distribution onto the locked one: that would erase genuine year-to-year
differences (if 2025 really was cleaner, it should stay cleaner). Instead:

  1. leave-one-year-out over the locked years gives OUT-OF-SAMPLE driver-GBM predictions
     for 2019-2023 -- the same estimator the extension uses, on years where truth is known;
  2. per month, compare the quantiles of those predictions with the quantiles of the true
     locked T, giving a multiplicative correction factor as a function of QUANTILE;
  3. that factor -- the estimator's own damping signature -- is applied to the extension
     years by the quantile each hour occupies in its own month.

Because the correction is indexed by quantile rather than by value, and is applied within
the extension's own distribution, the ranking of hours is untouched and real interannual
differences survive. What changes is the spread.

WHAT THIS DOES AND DOES NOT FIX
-------------------------------
Fixes the marginal DISTRIBUTION -- how often an episode of a given size occurs. It does NOT
establish that the corrected episodes occur on the RIGHT HOURS; that is the GBM's ranking,
which the leave-one-year-out check reports separately (hourly r) and which this cannot
improve. Stated in the output so the distinction is never lost.

VALIDATION
----------
Leave-one-year-out: fit the correction on four locked years, apply to the fifth, compare the
corrected tail against that year's truth. Reported per year, before and after.

Run:  .venv/Scripts/python.exe scripts/extension_tail_correction.py [--apply]
Out:  data/processed/decomp/extension_tail_correction.json
      (with --apply) T_kandy_hourly_{2024,2025,2026}_drv.parquet rewritten
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "scripts"))
import kandy_driver_tier_build as B                       # noqa: E402

STG = REPO / "data" / "processed" / "stage1_v3" / "T_anchor"
DEC = REPO / "data" / "processed" / "decomp"
LOCKED = (2019, 2020, 2021, 2022, 2023)
EXT = (2024, 2025, 2026)
QGRID = np.concatenate([np.linspace(0.005, 0.95, 40), np.linspace(0.955, 0.999, 20)])
FMAX = 3.0          # never let the correction inflate an hour by more than this


def loo_predictions(g: pd.DataFrame) -> pd.DataFrame:
    """Out-of-sample driver-GBM predictions for every locked year."""
    out = []
    for y in LOCKED:
        tr, te = g[g.valid.dt.year != y], g[g.valid.dt.year == y]
        if len(te) < 500:
            continue
        m = B.fit_quantiles(tr)
        out.append(pd.DataFrame({"valid": te.valid.to_numpy(),
                                 "truth": te.pm25.to_numpy(),
                                 "pred": m[0.5].predict(te[B.FEATURES])}))
        print(f"    {y}: {len(te):,} h out-of-sample")
    return pd.concat(out, ignore_index=True)


def fit_factor(df: pd.DataFrame) -> dict:
    """Per-month multiplicative factor as a function of quantile."""
    fac = {}
    for m, gm in df.groupby(df.valid.dt.month):
        qp = np.quantile(gm.pred, QGRID)
        qt = np.quantile(gm.truth, QGRID)
        f = np.where(qp > 0.1, qt / np.maximum(qp, 0.1), 1.0)
        # monotone-ish smoothing: the damping should grow with quantile, not wobble
        f = pd.Series(f).rolling(7, center=True, min_periods=1).mean().to_numpy()
        fac[int(m)] = np.clip(f, 1.0 / FMAX, FMAX)
    return fac


def apply_factor(vals: np.ndarray, months: np.ndarray, fac: dict) -> np.ndarray:
    """Map each hour by the quantile it occupies within its own month."""
    out = vals.astype(float).copy()
    for m in np.unique(months):
        sel = months == m
        v = vals[sel]
        if len(v) < 24 or m not in fac:
            continue
        q = pd.Series(v).rank(pct=True).to_numpy()
        out[sel] = v * np.interp(q, QGRID, fac[int(m)])
    return out


def tail_stats(x: np.ndarray) -> dict:
    return {"mean": float(np.mean(x)), "p95": float(np.quantile(x, .95)),
            "p99": float(np.quantile(x, .99)), "max": float(np.max(x)),
            "h_gt45": int((x > 45).sum()), "h_gt55": int((x > 55).sum())}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true",
                    help="rewrite the extension T parquets (default: validate only)")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    print("=== extension tail correction (fixes F.37) ===\n")
    g = B.load_area_target().dropna(subset=B.FEATURES + ["pm25"])
    print(f"  locked target: {len(g):,} h, mean {g.pm25.mean():.2f}\n")
    print("  leave-one-year-out driver predictions:")
    loo = loo_predictions(g)

    # ── validation: fit on 4 years, correct the 5th ──────────────────────────
    print("\n" + "=" * 78)
    print("  VALIDATION — fit on four locked years, correct the fifth")
    print("=" * 78)
    print("  year          p99                 max              h>55           hourly r")
    print("              raw  corr  truth    raw  corr truth   raw corr truth   (unchanged)")
    val = {}
    for y in LOCKED:
        fit = loo[loo.valid.dt.year != y]
        tst = loo[loo.valid.dt.year == y]
        if len(tst) < 500:
            continue
        fac = fit_factor(fit)
        corr = apply_factor(tst.pred.to_numpy(), tst.valid.dt.month.to_numpy(), fac)
        r0, r1, t0 = (tail_stats(tst.pred.to_numpy()), tail_stats(corr),
                      tail_stats(tst.truth.to_numpy()))
        hr = float(np.corrcoef(tst.pred, tst.truth)[0, 1])
        val[y] = {"raw": r0, "corrected": r1, "truth": t0, "hourly_r": round(hr, 3)}
        print(f"  {y}  {r0['p99']:6.1f}{r1['p99']:6.1f}{t0['p99']:6.1f}  "
              f"{r0['max']:6.1f}{r1['max']:6.1f}{t0['max']:6.1f}  "
              f"{r0['h_gt55']:5d}{r1['h_gt55']:5d}{t0['h_gt55']:5d}   {hr:.3f}")

    def agg(k, f):
        return float(np.mean([val[y][k][f] for y in val]))
    imp = {f: (agg("raw", f), agg("corrected", f), agg("truth", f))
           for f in ("mean", "p99", "max", "h_gt55")}
    print("\n  pooled:            raw     corrected   truth    (corrected/truth)")
    for f, (r, c, t) in imp.items():
        print(f"    {f:<8} {r:10.2f}{c:12.2f}{t:9.2f}      {c / max(t, 1e-9):.2f}")

    ok_tail = abs(imp["p99"][1] / imp["p99"][2] - 1) < 0.10
    ok_mean = abs(imp["mean"][1] / imp["mean"][2] - 1) < 0.05
    print(f"\n  GATE tail  p99 within 10% of truth : {'PASS' if ok_tail else 'FAIL'}")
    print(f"  GATE level mean within  5% of truth : {'PASS' if ok_mean else 'FAIL'}")
    print("  NOTE the hourly correlation is UNCHANGED by construction — this corrects the")
    print("       DISTRIBUTION of episodes, not which hours they land on.")

    res = {"validation": val, "pooled": {k: {"raw": round(v[0], 3),
                                             "corrected": round(v[1], 3),
                                             "truth": round(v[2], 3)}
                                         for k, v in imp.items()},
           "gates": {"tail_p99_within_10pct": bool(ok_tail),
                     "level_within_5pct": bool(ok_mean)},
           "limitation": ("Corrects the marginal distribution of episodes, NOT their "
                          "timing. Hourly correlation with truth is unchanged; the "
                          "estimator's ranking of which hours are dirty is untouched.")}

    # ── apply to the extension years ─────────────────────────────────────────
    if a.apply and ok_tail and ok_mean:
        print("\n" + "=" * 78 + "\n  APPLYING to 2024-2026\n" + "=" * 78)
        fac = fit_factor(loo)                       # all five locked years
        res["applied"] = {}
        for y in EXT:
            p = STG / f"T_kandy_hourly_{y}_drv.parquet"
            if not p.exists():
                continue
            d = pd.read_parquet(p)
            if "tail_factor" in d.columns:            # gotcha #118: marked, so a rebuild cannot silently skip it
                raise SystemExit(f"{y}: already carries tail_factor; rebuild the driver tier first")
            mo = pd.to_datetime(d.datetime_utc, utc=True).dt.tz_convert(B.TZ).dt.month.to_numpy()
            before = tail_stats(d.T_q50.to_numpy())
            base = d.T_q50.to_numpy()
            newmid = apply_factor(base, mo, fac)
            scale = np.where(base > 0.1, newmid / np.maximum(base, 0.1), 1.0)
            for c in ("T_q05", "T_q50", "T_q95"):
                d[c] = d[c].to_numpy() * scale       # interval scales with the level
            d["tail_factor"] = scale
            d.to_parquet(p, index=False)
            after = tail_stats(d.T_q50.to_numpy())
            res["applied"][y] = {"before": before, "after": after}
            print(f"  {y}: mean {before['mean']:.2f}->{after['mean']:.2f}  "
                  f"p99 {before['p99']:.1f}->{after['p99']:.1f}  "
                  f"max {before['max']:.1f}->{after['max']:.1f}  "
                  f"h>55 {before['h_gt55']}->{after['h_gt55']}")
        print("\n  NEXT: rebuild the extension fields and re-export —")
        print("    kandy_extension_fields.py -> build_additive_field_v2/_v3 -> webapp_export.py")
    elif a.apply:
        print("\n  NOT APPLIED — a validation gate failed. Fix before applying.")

    (DEC / "extension_tail_correction.json").write_text(
        json.dumps(res, indent=1, default=float), encoding="utf-8")
    print("\nwrote extension_tail_correction.json")


if __name__ == "__main__":
    main()
