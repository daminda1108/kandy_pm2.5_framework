"""systems_part_numbers_2026_10_26.py -- numbers for the study guide's Part "Environmental systems science".
Descriptive (no hypothesis is tested). Writes data/processed/decomp/systems_part_2026_10_26.json; build_claims.py turns
it into claims sys.*; the guide's figure figsys2 reads the same file.

1. Memory of the hourly local excess E = CEA - B (month x hour means removed): least-squares fit of
   rho(s) = w exp(-s/t1) + (1-w) exp(-s/t2) over lags 0-96 h (grid), and the single flushing box exp(-s/tau).
2. Stocks and times of the Kandy basin box: volume at the ERA5 midday / night mixing heights (claims thy.t1.*), PM2.5
   mass at the 2019-2023 basin mean, the midday local-excess mass (thy.t2.excess_2019), the outflow that the flushing
   time implies, and the refill time at the EDGAR v8.1 emission (thy.t2.edgar_2019).
3. Dry deposition lifetimes H / v_d for v_d = 0.01 and 0.1 cm/s (the range for 0.1-1 um particles, Seinfeld & Pandis 2016).
4. Response of a first-order box to periodic forcing: amplitude 1/sqrt(1+(w tau)^2) and lag arctan(w tau)/w.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
OUT = ROOT / "data" / "processed" / "decomp" / "systems_part_2026_10_26.json"
CLAIMS = ROOT / "data" / "processed" / "modular" / "claims.json"
SIDE = 15_000.0          # m, the 15 km x 15 km domain


def cv(c, k):
    return float(c[k]["value"])


def main():
    import theory_tests_2026_10_22 as tt
    c = json.load(open(CLAIMS, encoding="utf-8"))["claims"]
    J, _, _ = tt.load()
    full = pd.date_range(J.index.min(), J.index.max(), freq="h")
    E = J.E.reindex(full)
    an = (E - E.groupby([E.index.month, E.index.hour]).transform("mean")).values
    an = an - np.nanmean(an); v = np.nanmean(an * an)
    L = np.arange(0, 97)
    obs = np.array([1.0] + [np.nanmean(an[k:] * an[:-k]) / v for k in L[1:]])
    best = None
    for t1 in np.arange(1, 8.01, 0.25):
        for w in np.arange(0.05, 0.96, 0.01):
            for t2 in np.arange(12, 400, 2.0):
                e = np.mean((w * np.exp(-L / t1) + (1 - w) * np.exp(-L / t2) - obs) ** 2)
                if best is None or e < best[0]:
                    best = (e, t1, w, t2)
    tau = 0.5 * (cv(c, "thy.t7.flush_day") + cv(c, "thy.t7.flush_night"))
    one_box_rmse = float(np.sqrt(np.mean((np.exp(-L / tau) - obs) ** 2)))
    out = {"memory": dict(t1_h=float(best[1]), w_fast=float(best[2]), t2_h=float(best[3]), t2_d=float(best[3] / 24),
                          rmse=float(np.sqrt(best[0])), one_box_tau_h=tau, one_box_rmse=one_box_rmse,
                          obs_acf_6h=float(obs[6]), one_box_acf_6h=float(np.exp(-6 / tau)),
                          obs_acf_24h=float(obs[24]), lags_fitted="0-96 h")}
    Tm = np.mean([cv(c, f"partition.T_{y}") for y in range(2019, 2024)])
    Hm, Hn = cv(c, "thy.t1.blh_midday"), cv(c, "thy.t1.blh_night")
    Vm, Vn = SIDE * SIDE * Hm, SIDE * SIDE * Hn
    ex = cv(c, "thy.t2.excess_2019"); edgar = cv(c, "thy.t2.edgar_2019"); fl = cv(c, "thy.t7.flush_day")
    mex = Vm * ex * 1e-6                                    # g
    out["stocks"] = dict(T_mean=Tm, V_mid_m3=Vm, V_night_m3=Vn, mass_mid_t=Vm * Tm * 1e-6 / 1e6,
                         mass_night_t=Vn * Tm * 1e-6 / 1e6, excess_mass_mid_t=mex / 1e6,
                         outflow_gs=mex / (fl * 3600), refill_h=mex / edgar / 3600,
                         edgar_t_per_day=edgar * 86400 / 1e6)
    out["deposition"] = {f"vd_{vd}": dict(mid_d=Hm / (vd / 100) / 86400, night_d=Hn / (vd / 100) / 86400) for vd in (0.01, 0.1)}
    resp = {}
    for name, th in (("city_day", cv(c, "thy.t7.flush_day")), ("city_night", cv(c, "thy.t7.flush_night")),
                     ("regional", 24 * cv(c, "thy.t7.B_efold_d"))):
        for per_name, per in (("daily", 24.0), ("seasonal", 8766.0)):
            om = 2 * np.pi / per
            resp[f"{name}_{per_name}"] = dict(amp=float(1 / np.sqrt(1 + (om * th) ** 2)), lag_h=float(np.arctan(om * th) / om))
    out["response"] = resp
    tmp = OUT.with_suffix(".tmp.json"); tmp.write_text(json.dumps(out, indent=2), encoding="utf-8"); os.replace(tmp, OUT)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
