"""extension_network_timing.py -- give the 2024-2026 extension tier the day-to-day timing of the island network
(2026-10-31, adopts F.165).

F.165: on held-out days the within-month daily anomaly of the CEA IQAir towns within 150 km of Kandy (median of each
town's own anomaly; >= 3 towns) tracks the Kandy station's anomaly at r 0.79, against 0.18 for the extension field;
fitted slope b = 0.49 (network_daily_timing_test.json). This step replaces the extension's within-month DAILY anomaly
with b x N on days the network covers. Everything else is kept:
  - the monthly mean of T is unchanged exactly (per-month renormalisation), so the level and the season stay what the
    driver tier, the tail correction and the interval widening made them;
  - each local day's T quantiles and B are scaled by the SAME factor, so the hour-of-day shape, the increment split, the
    B/T partition and the coherence cap (B <= 0.98 x daily min T) are preserved;
  - days the network does not cover keep the driver tier's day-to-day variation (scaled by the month's renormalisation).
It runs AFTER extension_tail_correction --apply and extension_interval_widening --apply and BEFORE
kandy_extension_fields.py (chain, gotcha #53). It marks its output (column `net_factor` in both files) and refuses a
second run on marked files (gotcha #109); --force first divides the old factor out.
The Kandy station is never an input, so it remains an independent check of the timing.

Run: .venv/Scripts/python.exe scripts/extension_network_timing.py [--years 2024 2025 2026] [--force]
Out: T_kandy_hourly_{y}_drv.parquet, B_background_hourly_{y}_v2_drv.parquet (rewritten, marked);
     data/processed/decomp/extension_network_timing.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
import network_daily_timing_test as NT                      # noqa: E402  (the tested network index)

STG = REPO / "data" / "processed" / "stage1_v3" / "T_anchor"
DEC = REPO / "data" / "processed" / "decomp"
TZ = "Asia/Colombo"
TCOLS, BCOLS = ("T_q05", "T_q50", "T_q95"), ("B", "B_lo", "B_hi")


def write(df: pd.DataFrame, p: Path) -> None:
    tmp = p.with_suffix(".tmp.parquet"); df.to_parquet(tmp, index=False); os.replace(tmp, p)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--years", nargs="+", type=int, default=[2024, 2025, 2026])
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    test = json.loads((DEC / "network_daily_timing_test.json").read_text(encoding="utf-8"))
    if not test["R1_held_sqerr_Nstar_minus_F"]["adopt"]:
        raise SystemExit("F.165 rule did not adopt the network driver; refusing.")
    b = float(test["b_fit"])
    N, towns = NT.network_index()
    N = N.dropna(); N.index = pd.DatetimeIndex(N.index).normalize()
    rep = {"b": b, "towns": towns, "years": {}}
    for y in a.years:
        tp, bp = STG / f"T_kandy_hourly_{y}_drv.parquet", DEC / f"B_background_hourly_{y}_v2_drv.parquet"
        T, B = pd.read_parquet(tp), pd.read_parquet(bp)
        assert (pd.to_datetime(T.datetime_utc) == pd.to_datetime(B.datetime_utc)).all(), f"{y}: T/B clocks differ"
        missing = [c for c in ("tail_factor", "widen_k") if c not in T.columns]
        if missing:                                   # gotcha #118: the tail and widening steps must have run
            raise SystemExit(f"{y}: T lacks {missing}; run the chain from kandy_driver_tier_build (gotcha #53)")
        if "net_factor" in T.columns or "net_factor" in B.columns:
            if not a.force:
                raise SystemExit(f"{y}: already carries net_factor; rerun the chain from its head or pass --force")
            for c in TCOLS: T[c] = T[c] / T.net_factor
            for c in BCOLS: B[c] = B[c] / B.net_factor
            T, B = T.drop(columns="net_factor"), B.drop(columns="net_factor")
        t_loc = pd.to_datetime(T.datetime_utc, utc=True).dt.tz_convert(TZ)
        day = t_loc.dt.tz_localize(None).dt.normalize()
        mon = day.dt.to_period("M")
        dm = T.T_q50.groupby(day.to_numpy()).mean()
        dm = dm[dm > 0]
        lg = np.log(dm)
        aF = lg - lg.groupby(dm.index.to_period("M")).transform("mean")          # field's within-month anomaly
        n = N.reindex(dm.index)
        cov = n.notna()
        # target anomaly on covered days: b x (network anomaly re-centred over the covered days of the month), shifted so
        # the covered days keep the mean anomaly they had (the month's level is renormalised below anyway)
        per = dm.index.to_period("M")
        nc = n - n.groupby(per).transform("mean")
        aF_cov_mean = aF.where(cov).groupby(per).transform("mean")
        a_new = (b * nc + aF_cov_mean).where(cov, aF)
        fac_d = np.exp(a_new - aF)
        f_h = day.map(fac_d).fillna(1.0).to_numpy()
        newT = T.T_q50.to_numpy() * f_h
        # renormalise each month so the monthly mean of T_q50 is unchanged exactly
        k_m = pd.Series(T.T_q50.to_numpy()).groupby(mon.to_numpy()).sum() / pd.Series(newT).groupby(mon.to_numpy()).sum()
        f_h = f_h * mon.map(k_m).to_numpy()
        for c in TCOLS: T[c] = T[c].to_numpy() * f_h
        for c in BCOLS: B[c] = B[c].to_numpy() * f_h
        T["net_factor"] = f_h; B["net_factor"] = f_h
        # checks: monthly mean preserved; coherence cap preserved; anomaly on covered days now b x N
        worst = float((T.T_q50.groupby(mon.to_numpy()).mean()
                       - (T.T_q50 / T.net_factor).groupby(mon.to_numpy()).mean()).abs().max())
        cap_ok = bool((B.B.to_numpy() <= 0.98 * T.T_q50.groupby(day.to_numpy()).transform("min").to_numpy() + 1e-6).all())
        write(T, tp); write(B, bp)
        rep["years"][y] = {"days": int(len(dm)), "network_days": int(cov.sum()),
                           "factor_range": [round(float(f_h.min()), 3), round(float(f_h.max()), 3)],
                           "monthly_mean_max_change": round(worst, 6), "coherence_cap_holds": cap_ok}
        print(f"  {y}: {int(cov.sum())}/{len(dm)} days from the network | daily factors "
              f"{f_h.min():.2f}-{f_h.max():.2f} | monthly mean max change {worst:.2e} | cap {'OK' if cap_ok else 'BROKEN'}")
    p = DEC / "extension_network_timing.json"; tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(rep, indent=1), encoding="utf-8"); os.replace(tmp, p)
    print("NEXT: kandy_extension_fields.py --years 2024 2025 2026 -> build_additive_field_v3.py -> webapp_export.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
