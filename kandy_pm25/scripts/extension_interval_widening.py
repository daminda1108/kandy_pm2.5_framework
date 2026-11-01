"""extension_interval_widening.py — make the extension tier's intervals honest
(2026-08-07, fixes the second defect in F.37).

THE DEFECT
----------
The 2024-2026 tier carries a mean 90% interval of 27.5 ug/m3 against 29.4 in the locked
years -- NARROWER on the tier that is more uncertain. The locked years are pinned to a
satellite level anchor; the extension years are extrapolated from drivers with no anchor at
all, so their intervals should be wider, not tighter. Two causes: the quantile heads are
produced by the same damped GBM as the median, and the `infl` factor was tuned on a single
in-sample-ish 2023 holdout.

THE FIX
-------
Measure the coverage the extension estimator ACTUALLY achieves, out of sample, and inflate
to nominal. Leave-one-year-out over the locked years gives q05/q50/q95 for years where truth
is known, using the identical pipeline the extension uses (same features, same sharpening,
same tail correction). The inflation factor is then the smallest k for which

    truth in [q50 - k(q50-q05), q50 + k(q95-q50)]

covers 90% of out-of-sample hours. Rounded UP, so the shipped interval is never narrower
than the measurement supports -- the same convention as the forecast tier's k = 1.35.

Run:  .venv/Scripts/python.exe scripts/extension_interval_widening.py [--apply]
Out:  data/processed/decomp/extension_interval_widening.json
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
import extension_tail_correction as TC                    # noqa: E402

STG = REPO / "data" / "processed" / "stage1_v3" / "T_anchor"
DEC = REPO / "data" / "processed" / "decomp"
LOCKED = (2019, 2020, 2021, 2022, 2023)
EXT = (2024, 2025, 2026)
NOMINAL = 0.90


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print("=== extension interval widening (2nd defect of F.37) ===\n")

    g = B.load_area_target().dropna(subset=B.FEATURES + ["pm25"])
    rows = []
    for y in LOCKED:
        tr, te = g[g.valid.dt.year != y], g[g.valid.dt.year == y]
        if len(te) < 500:
            continue
        m = B.fit_quantiles(tr)
        rows.append(pd.DataFrame({
            "valid": te.valid.to_numpy(), "truth": te.pm25.to_numpy(),
            "q05": m[0.05].predict(te[B.FEATURES]),
            "q50": m[0.5].predict(te[B.FEATURES]),
            "q95": m[0.95].predict(te[B.FEATURES])}))
        print(f"  {y}: {len(te):,} h out-of-sample")
    L = pd.concat(rows, ignore_index=True)

    # apply the SAME tail correction the shipped tier now carries, so the coverage
    # measured here is the coverage of what actually ships
    fac = TC.fit_factor(L.rename(columns={"q50": "pred"})[["valid", "truth", "pred"]]
                        .assign(pred=L.q50))
    mo = L.valid.dt.month.to_numpy()
    newmid = TC.apply_factor(L.q50.to_numpy(), mo, fac)
    scale = np.where(L.q50 > 0.1, newmid / np.maximum(L.q50, 0.1), 1.0)
    for c in ("q05", "q50", "q95"):
        L[c] = L[c].to_numpy() * scale

    def cov(k):
        lo = L.q50 - k * (L.q50 - L.q05)
        hi = L.q50 + k * (L.q95 - L.q50)
        return float(((L.truth >= lo) & (L.truth <= hi)).mean())

    c1 = cov(1.0)
    print(f"\n  out-of-sample coverage at k=1.00 : {100 * c1:.1f}%  (nominal 90%)")
    ks = np.arange(1.0, 3.01, 0.01)
    hit = next((k for k in ks if cov(k) >= NOMINAL), 3.0)
    k = float(np.ceil(hit * 100) / 100)
    print(f"  smallest k reaching 90%          : {hit:.2f}  -> shipping k = {k:.2f} "
          f"(rounded up, never narrower than measured)")
    print(f"  coverage at the shipped k        : {100 * cov(k):.1f}%")

    per_year = {}
    for y, gy in L.groupby(L.valid.dt.year):
        lo = gy.q50 - k * (gy.q50 - gy.q05); hi = gy.q50 + k * (gy.q95 - gy.q50)
        per_year[int(y)] = round(float(((gy.truth >= lo) & (gy.truth <= hi)).mean()), 4)
    print(f"  per-year coverage at k={k:.2f}: {per_year}")

    res = {"coverage_k1": round(c1, 4), "k_needed": round(float(hit), 3),
           "k_shipped": k, "coverage_at_k": round(cov(k), 4),
           "per_year_coverage": per_year, "nominal": NOMINAL,
           "rationale": ("Measured out-of-sample on leave-one-year-out locked years through "
                         "the identical pipeline the extension ships, including the tail "
                         "correction. Rounded up so the shipped interval is never narrower "
                         "than the measurement supports (same convention as the forecast "
                         "tier's k=1.35).")}

    if a.apply:
        print("\n  APPLYING to 2024-2026")
        res["applied"] = {}
        for y in EXT:
            p = STG / f"T_kandy_hourly_{y}_drv.parquet"
            if not p.exists():
                continue
            d = pd.read_parquet(p)
            if "tail_factor" not in d.columns:        # gotcha #118
                raise SystemExit(f"{y}: no tail_factor; run extension_tail_correction.py --apply first")
            if "widen_k" in d.columns:
                raise SystemExit(f"{y}: already carries widen_k; rebuild the driver tier first")
            w0 = float((d.T_q95 - d.T_q05).mean())
            d["T_q05"] = np.clip(d.T_q50 - k * (d.T_q50 - d.T_q05), 0, None)
            d["T_q95"] = d.T_q50 + k * (d.T_q95 - d.T_q50)
            d["widen_k"] = k
            d.to_parquet(p, index=False)
            w1 = float((d.T_q95 - d.T_q05).mean())
            res["applied"][y] = {"width_before": round(w0, 2), "width_after": round(w1, 2)}
            print(f"    {y}: mean anchor interval {w0:.2f} -> {w1:.2f} ug/m3")
        print("\n  NEXT: kandy_extension_fields.py --years 2024 2025 2026 -> "
              "build_additive_field_v2/_v3 -> webapp_export.py")

    (DEC / "extension_interval_widening.json").write_text(
        json.dumps(res, indent=1, default=float), encoding="utf-8")
    print("\nwrote extension_interval_widening.json")


if __name__ == "__main__":
    main()
