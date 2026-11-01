"""weekly_cycle_apply.py -- give the valley's increment its measured weekly rhythm (2026-10-31; adopts the 1c test,
data/processed/decomp/weekly_cycle_test.json, ledger entry written alongside).

Day type (workday / Saturday / rest = Sunday or a Sri Lankan public holiday incl. Poya) x time band (night 22-05,
morning 06-09, midday 10-16, evening 17-21) factors w, fitted on the CEA station 2019-01 -> 2021-06 (curfews excluded),
move the TOTAL by w while changing only the local increment: T50' = w x T50 with B held fixed, so the change lands on
T50 - B; then each band is renormalised so its fit-period mean of T50 is unchanged. All three quantiles are scaled by r = T50'/T50 (the interval moves with the level).
2024-2026 (driver tier): on days the island network covers (F.165) the daily mean is kept as the network set it (the
factors only reshape the hours within the day); the background's coherence cap (B <= 0.98 x daily min T) is re-applied.
Runs AFTER sharpen_T_diurnal (locked years) and AFTER extension_network_timing (2024-26), BEFORE the field builders.
Marks its output (`weekly_factor`) and refuses a second run (gotcha #109); --force divides the old factor out first.
Run: .venv/Scripts/python.exe scripts/weekly_cycle_apply.py [--force]
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
import weekly_cycle_test as WT                    # noqa: E402  (day types, bands, curfews: the tested definitions)
import network_daily_timing_test as NT            # noqa: E402

TA = REPO / "data" / "processed" / "stage1_v3" / "T_anchor"
DEC = REPO / "data" / "processed" / "decomp"
TZ = "Asia/Colombo"
LOCKED, EXT = range(2019, 2024), range(2024, 2027)
CAL_END = pd.Timestamp("2021-07-01")


def write(df, p):
    tmp = p.with_suffix(".tmp.parquet"); df.to_parquet(tmp, index=False); os.replace(tmp, p)


def load(y):
    ext = y in EXT
    tp = TA / f"T_kandy_hourly_{y}{'_drv' if ext else ''}.parquet"
    bp = DEC / f"B_background_hourly_{y}_v2{'_drv' if ext else ''}.parquet"
    return tp, bp, pd.read_parquet(tp), pd.read_parquet(bp)


def main() -> int:
    force = "--force" in sys.argv
    test = json.loads((DEC / "weekly_cycle_test.json").read_text(encoding="utf-8"))
    if not test["verdict"].startswith("R1"):
        raise SystemExit("the weekly-cycle test did not adopt; refusing")
    w = {tuple(k.split("|")): v for k, v in test["w"].items()}
    frames = {}
    for y in list(LOCKED) + list(EXT):
        tp, bp, T, B = load(y)
        if y in EXT:                                  # gotcha #118: the extension steps must already be in the file
            missing = [c for c in ("tail_factor", "widen_k", "net_factor") if c not in T.columns]
            if missing:
                raise SystemExit(f"{y}: T lacks {missing}; run the chain from kandy_driver_tier_build (gotcha #53)")
        if "weekly_factor" in T.columns:
            if not force:
                raise SystemExit(f"{y}: already carries weekly_factor; rerun the chain or pass --force")
            for c in ("T_q05", "T_q50", "T_q95"): T[c] = T[c] / T.weekly_factor
            T = T.drop(columns="weekly_factor")
        t = pd.to_datetime(T.datetime_utc, utc=True).dt.tz_convert(TZ).dt.tz_localize(None)
        T["_t"], T["_B"] = t.to_numpy(), B.B.to_numpy()
        T["_type"], T["_band"] = WT.day_type(t), WT.band_of(t)
        frames[y] = (tp, bp, T, B)
    # basin-level fit means over the calibration hours (curfews excluded), from the locked years
    F = pd.concat([frames[y][2] for y in LOCKED])
    keep = (F._t < CAL_END)
    for a, b in WT.CURFEW:
        keep &= ~((F._t >= a) & (F._t < pd.Timestamp(b) + pd.Timedelta(days=1)))
    F = F[keep]
    F["_inc"] = (F.T_q50 - F._B).clip(lower=0)
    mq = F.groupby(["_type", "_band"]).T_q50.mean(); mi = F.groupby(["_type", "_band"])._inc.mean()
    g = {k: 1 + (w[k] - 1) * mq[k] / max(mi[k], 1e-6) for k in w}

    # The total is multiplied by w and B is held fixed, so the whole change lands on the local increment (T*w - B).
    # (Pushing it through the increment with the factor g instead inflated the increment several-fold on hours where
    # the basin increment is small -- per-hour factors up to 3.4 -- while matching only the means; rejected.)
    def newT(T):
        return T.T_q50 * np.array([w[(a, b)] for a, b in zip(T._type, T._band)])
    Fn = newT(F)
    k_band = {b: float(F.T_q50[F._band == b].mean() / Fn[F._band == b].mean()) for b, _ in WT.BANDS}
    N, _ = NT.network_index()
    netdays = set(pd.DatetimeIndex(N.dropna().index).normalize())
    rep = {"g": {f"{a}|{b}": round(v, 4) for (a, b), v in g.items()}, "band_renorm": k_band, "years": {}}
    for y, (tp, bp, T, B) in frames.items():
        new = newT(T) * T._band.map(k_band).to_numpy()
        r = np.where(T.T_q50 > 0.1, new / np.maximum(T.T_q50, 0.1), 1.0)
        day = pd.DatetimeIndex(T._t).normalize()
        if y in EXT:                                  # network days: keep the network's daily mean
            on = np.array([d in netdays for d in day])
            dm_old = T.T_q50.groupby(day).transform("mean").to_numpy()
            dm_new = pd.Series(T.T_q50.to_numpy() * r).groupby(day).transform("mean").to_numpy()
            r = np.where(on, r * dm_old / np.maximum(dm_new, 1e-6), r)
        out = T.drop(columns=["_t", "_B", "_type", "_band"]).copy()
        for c in ("T_q05", "T_q50", "T_q95"): out[c] = out[c].to_numpy() * r
        out["weekly_factor"] = r
        write(out, tp)
        msg = ""
        if y in EXT:                                  # re-apply the driver tier's coherence cap with the new T
            cap = 0.98 * out.T_q50.groupby(day).transform("min").to_numpy()
            n = int((B.B.to_numpy() > cap).sum())
            for c, f in (("B", 1.0), ("B_lo", 0.70), ("B_hi", 1.25)):
                B[c] = np.minimum(B.B.to_numpy(), cap) * f
            write(B, bp); msg = f" | cap re-applied to {n} h"
        rep["years"][y] = {"factor_range": [round(float(r.min()), 3), round(float(r.max()), 3)],
                           "annual_mean_change_pct": round(float(100 * (out.T_q50.mean() / T.T_q50.mean() - 1)), 3)}
        print(f"  {y}: factors {r.min():.2f}-{r.max():.2f} | annual mean {rep['years'][y]['annual_mean_change_pct']:+.3f} %{msg}")
    p = DEC / "weekly_cycle_apply.json"; tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(rep, indent=1), encoding="utf-8"); os.replace(tmp, p)
    print("NEXT: build_additive_field_v2.py -> kandy_extension_fields.py --years 2024 2025 2026 -> build_additive_field_v3.py -> webapp_export.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
