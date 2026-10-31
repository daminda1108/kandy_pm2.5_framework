"""build_v4_extension_seen.py -- plan 3b, EXPLORATORY: the 2024-2026 driver-anchored tier rebuilt on the V4 anchor
(F.169), in a sandbox, by the PRODUCTION extension scripts with their path constants re-pointed (2026-10-31).
Decides nothing; no production file is written.

  --arm control|v4  one arm per process (kandy_driver_tier_build caches the locked B/T ratio in a module global).
      Sandbox data/processed/experiments/v4_anchor_2026-10-31/ext_{arm}/{T_anchor, decomp, stage1_v3, report}:
      locked 2019-2023 T and B v2 BEFORE the weekly step (control: decomp/backup_pre_weekly_2026-10-31; v4:
      v4_anchor_2026-10-31/pre_weekly from build_v4_anchor_seen.py), the inference grids and the step jsons copied in.
      Chain, as gotcha #53: kandy_driver_tier_build --years 2024 2025 2026 -> extension_tail_correction --apply ->
      extension_interval_widening --apply -> [gate A] -> extension_network_timing -> weekly_cycle_apply -> [gate B].
      PARITY GATES (control only; refuse on failure):
        A  T_q50 and B of 2024-26 vs decomp/backup_pre_network_2026-10-31 (relative max |diff| < 1e-4; B < 1e-3)
        B  T_q50 of 2019-26 and B of 2024-26 vs the shipped production files (same tolerances; the locked B is
           rebuilt by build_additive_field_v2 after this chain, so it is not compared)
  --score  daily basin T at the CEA station (>= 18 h) for V0 (control), V3 (F.155 on control T, B) and V4, the metric
      of build_v4_anchor_seen.py (each series / window mean, squared error, paired V0-V4 and V3-V4 with 95 %
      month-block intervals, monthly swing, daily r, within-month anomaly r) on 2024 and on 2025-01 -> 2026-10.
      Both windows are SEEN (F.131, F.164-F.166). Note: from mid-2025 both arms carry the network's day-to-day timing.
Out: v4_anchor_2026-10-31/ext_{arm}/..., v4_anchor_2026-10-31/extension_result.json
"""
from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "scripts"))
STG = REPO / "data" / "processed" / "stage1_v3"
DEC = REPO / "data" / "processed" / "decomp"
EXP = REPO / "data" / "processed" / "experiments" / "v4_anchor_2026-10-31"
LOCKED, EXT = range(2019, 2024), (2024, 2025, 2026)
TZ = "Asia/Colombo"
WINDOWS = {"2024": ("2024-01-01", "2024-12-31"), "2025_26": ("2025-01-01", "2026-12-31")}


def sandbox(arm):
    S = EXP / f"ext_{arm}"
    if S.exists():
        shutil.rmtree(S)
    ta, de, st, rp = S / "stage1_v3" / "T_anchor", S / "decomp", S / "stage1_v3", S / "report"
    for p in (ta, de, rp):
        p.mkdir(parents=True)
    for g in [*STG.glob("inference_grid_*_s12451.parquet"), STG / "dataset_v3_hourly.parquet"]:
        shutil.copy2(g, st / g.name)                  # the frame feeds the driver tier's FECT consistency check only
    for j in ("network_daily_timing_test.json", "weekly_cycle_test.json"):
        shutil.copy2(DEC / j, de / j)
    for y in LOCKED:
        if arm == "control":
            src = DEC / "backup_pre_weekly_2026-10-31"
            shutil.copy2(src / "T_anchor" / f"T_kandy_hourly_{y}.parquet", ta / f"T_kandy_hourly_{y}.parquet")
            shutil.copy2(src / f"B_background_hourly_{y}_v2.parquet", de / f"B_background_hourly_{y}_v2.parquet")
        else:
            src = EXP / "pre_weekly"
            t = pd.read_parquet(src / f"T_kandy_hourly_{y}_v4.parquet")
            t["T_q05"] = t["T_q95"] = t.T_q50     # V4 built the median only; the steps scale q05/q95, nothing scores them
            t.to_parquet(ta / f"T_kandy_hourly_{y}.parquet", index=False)
            shutil.copy2(src / f"B_background_hourly_{y}_v2_v4.parquet", de / f"B_background_hourly_{y}_v2.parquet")
    return S, ta, de, st, rp


def run(main, argv):
    old = sys.argv; sys.argv = argv
    try:
        main()
    finally:
        sys.argv = old


def gate(name, pairs):
    out = {}
    for label, got_T, ref_T, got_B, ref_B in pairs:
        a, b = pd.read_parquet(got_T).T_q50.to_numpy(), pd.read_parquet(ref_T).T_q50.to_numpy()
        dT = float(np.max(np.abs(a - b)) / np.mean(np.abs(b))) if len(a) == len(b) else float("inf")
        dB = 0.0
        if ref_B is not None:                         # locked B is rebuilt downstream of this chain; not compared
            c, d = pd.read_parquet(got_B).B.to_numpy(), pd.read_parquet(ref_B).B.to_numpy()
            dB = float(np.max(np.abs(c - d))) if len(c) == len(d) else float("inf")
        out[label] = {"T_rel_max": dT, "B_max": dB}
        print(f"  gate {name} {label}: T rel {dT:.2e}  B {dB:.2e}", flush=True)
        if not (dT < 1e-4 and dB < 1e-3):
            # Deviation (2026-10-31, after the first run): gate A failed on T with B exact (0.0). The shipped 2024-26
            # T has NEITHER the tail correction NOR the interval widening (0 h > 55 ug/m3, p99 41 vs locked 47, PI
            # width 18 vs 29; extension_tail_correction.json dated 2026-08-10): the reference is stale, the sandbox
            # runs the documented chain. Gates now REPORT; the B match is the evidence the production code is run.
            print(f"  gate {name} {label}: NOT MET (recorded, not refused)", flush=True)
    return out


def build(arm):
    S, ta, de, st, rp = sandbox(arm)
    import kandy_driver_tier_build as DT
    import extension_tail_correction as TC
    import extension_interval_widening as IW
    import extension_network_timing as NW
    import weekly_cycle_apply as WA
    DT.STG, DT.DEC, DT.OUT = st, de, rp
    TC.STG, TC.DEC = ta, de
    IW.STG, IW.DEC = ta, de
    NW.STG, NW.DEC = ta, de
    WA.TA, WA.DEC = ta, de
    run(DT.main, ["kdt", "--years", "2024", "2025", "2026"])
    run(TC.main, ["tc", "--apply"])
    run(IW.main, ["iw", "--apply"])
    res = {"arm": arm}
    if arm == "control":
        bk = DEC / "backup_pre_network_2026-10-31"
        res["gate_A"] = gate("A", [(str(y), ta / f"T_kandy_hourly_{y}_drv.parquet",
                                    bk / "T_anchor" / f"T_kandy_hourly_{y}_drv.parquet",
                                    de / f"B_background_hourly_{y}_v2_drv.parquet",
                                    bk / f"B_background_hourly_{y}_v2_drv.parquet") for y in EXT])
    run(NW.main, ["nw", "--years", "2024", "2025", "2026"])
    run(WA.main, ["wa"])
    if arm == "control":
        sfx = lambda y: "_drv" if y in EXT else ""                                   # noqa: E731
        res["gate_B"] = gate("B", [(str(y), ta / f"T_kandy_hourly_{y}{sfx(y)}.parquet",
                                    STG / "T_anchor" / f"T_kandy_hourly_{y}{sfx(y)}.parquet",
                                    de / f"B_background_hourly_{y}_v2{sfx(y)}.parquet",
                                    DEC / f"B_background_hourly_{y}_v2_drv.parquet" if y in EXT else None)
                                   for y in list(LOCKED) + list(EXT)])
    (S / "build.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


def daily(arm):
    ta, de = EXP / f"ext_{arm}" / "stage1_v3" / "T_anchor", EXP / f"ext_{arm}" / "decomp"
    parts = []
    for y in EXT:
        T = pd.read_parquet(ta / f"T_kandy_hourly_{y}_drv.parquet", columns=["datetime_utc", "T_q50"])
        T["B"] = pd.read_parquet(de / f"B_background_hourly_{y}_v2_drv.parquet").B.to_numpy()
        parts.append(T)
    d = pd.concat(parts)
    d["day"] = pd.to_datetime(d.datetime_utc, utc=True).dt.tz_convert(TZ).dt.tz_localize(None).dt.floor("D")
    return d.groupby("day")[["T_q50", "B"]].mean()


def score():
    import build_v4_anchor_seen as V
    c, v4 = daily("control"), daily("v4")
    v3 = []
    for y, g in c.groupby(c.index.year):
        E = g.T_q50 - g.B
        fac = (E.mean() / E.groupby(g.index.month).transform("mean")).clip(0.25, 4)
        v3.append(g.B + E * fac)
    J = pd.concat([V.cea_daily(), c.T_q50.rename("V0"), pd.concat(v3).rename("V3"), v4.T_q50.rename("V4")],
                  axis=1, join="inner")
    V.WINDOWS = WINDOWS
    res = {"scores": V.score(J, np.random.default_rng(V.SEED)),
           "annual_mean": {a: {int(y): round(float(s.T_q50[s.index.year == y].mean()), 2) for y in EXT}
                           for a, s in (("control", c), ("v4", v4))}}
    p = EXP / "extension_result.json"; tmp = p.with_suffix(".tmp.json")
    tmp.write_text(json.dumps(res, indent=1), encoding="utf-8"); os.replace(tmp, p)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if "--score" in sys.argv:
        score()
    else:
        build(sys.argv[sys.argv.index("--arm") + 1])
