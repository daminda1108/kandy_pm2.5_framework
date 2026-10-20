"""kandy_cea_uniform_field.py -- does the assumed spatial pattern help at the one reference station? (2026-10-20,
improvement plan item F2). EXPLORATORY, post hoc.

With P == 1 the additive form collapses exactly to T(t): B + max(T-B,0) + min(T-B,0) = T, so the "uniform field" is the
basin mean of the delivered field (the T-lock makes the two identical, F.129). Compared at the CEA station: the delivered
station cell vs that basin mean, daily, on the calibration window and the held-out days, paired squared error with the
same 7-day block bootstrap as kandy_cea_baseline_tournament.py. Also the exposure consequence of the pattern.
Out: data/processed/decomp/kandy_cea_uniform_field.json
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

import kandy_cea_baseline_tournament as bt

REPO = Path(__file__).resolve().parents[1]
DEC = REPO / "data" / "processed" / "decomp"
TZ = "Asia/Colombo"


def basin_daily():
    parts = []
    for y in range(2019, 2024):
        f = pd.read_parquet(DEC / f"kandy_decomp_predictions_{y}_additive_v3.parquet", columns=["time", "pm25_q50"])
        m = f.groupby("time").pm25_q50.mean()
        t = pd.to_datetime(m.index, utc=True).tz_convert(TZ).tz_localize(None)
        m.index = t
        parts.append(m)
    h = pd.concat(parts)  # local days straddle the yearly files: average hours only after joining them
    h = h.groupby(level=0).mean()
    return h.groupby(h.index.floor("D")).mean()


def main():
    J = pd.read_csv(DEC / "kandy_cea_reference_check_daily.csv", parse_dates=["day"]).set_index("day")
    J = J[["obs", "delivered"]].rename(columns={"delivered": "station_cell"})
    J["uniform"] = basin_daily()
    J = J.dropna()
    rng = np.random.default_rng(bt.SEED)
    out = {"lift_station_over_basin": float(J.station_cell.mean() / J.uniform.mean())}
    for name, sub in (("calibration_window", J[J.index <= bt.CAL_END]), ("held_out", J[J.index > bt.CAL_END])):
        d = (sub.uniform - sub.obs) ** 2 - (sub.station_cell - sub.obs) ** 2
        b = bt.block_boot_mean(d.values, rng)
        out[name] = {"station_cell": bt.stats(sub.obs, sub.station_cell), "uniform": bt.stats(sub.obs, sub.uniform),
                     "sq_err_advantage_of_pattern": float(d.mean()),
                     "ci95": [float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))]}
    p = DEC / "kandy_cea_uniform_field.json"
    tmp = p.with_suffix(".tmp.json"); tmp.write_text(json.dumps(out, indent=1), encoding="utf-8"); os.replace(tmp, p)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
