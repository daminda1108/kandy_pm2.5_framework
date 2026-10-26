"""year_varying_season_2026_10_26.py -- docs/spec_year_varying_season_2026-10-26.md (spec 1e5a735, committed before this
ran). Does a seasonal shape from time-varying drivers (CAMS, GEOS-CF, the background) fit CEA better than the field's fixed
FECT-sharpened shape, year by year? Zero parameters fitted to CEA. Writes decomp/year_varying_season_2026_10_26.json.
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
import physics_plan_tests_2026_10_26 as P          # verified loaders: cell_daily, cea_hourly, block_ci

OUT = ROOT / "data" / "processed" / "decomp" / "year_varying_season_2026_10_26.json"
PERIODS = {"P1_2019": ("2019-01-01", "2019-12-31"), "P2_2020": ("2020-01-01", "2020-12-31"),
           "P3_2021H1": ("2021-01-01", "2021-06-30"), "P4_2022-10_2023-08": ("2022-10-01", "2023-08-31"),
           "P5_2024": ("2024-01-01", "2024-12-31"), "P6_2025-01_08": ("2025-01-01", "2025-08-31")}
ARMS = ("V0", "V1", "V2", "V3")


def cams_daily():
    s = [pd.read_csv(ROOT / "data/raw/cams" / f"cams_pm25_daily_{y}.csv", parse_dates=["date"]).set_index("date").cams_pm25
         for y in range(2019, 2026)]
    return pd.concat(s).rename("cams")


def geoscf_daily():
    parts = []
    for y in range(2019, 2026):
        g = pd.read_csv(ROOT / "data/raw/geos_cf" / f"kandy_geos_cf_{y}.csv", parse_dates=["datetime"])
        t = g.datetime.dt.tz_localize("UTC").dt.tz_convert(P.TZ).dt.tz_localize(None)
        parts.append(g.assign(day=t.dt.floor("D")).groupby("day").PM25_RH35_GCC.mean())
    s = pd.concat(parts)
    return s.groupby(level=0).mean().rename("geoscf")


def build():
    f = pd.concat([P.cell_daily(P.CEA_LL, [2019, 2020, 2021, 2022, 2023]),
                   P.cell_daily(P.CEA_LL, [2024, 2025], drv=True)])
    f = f[~f.index.duplicated(keep="first")]       # 2024-01-01 is complete only in the drv span (2023 span drops it)
    d = f.join(cams_daily(), how="left").join(geoscf_daily(), how="left")
    out = []
    for y, g in d.groupby(d.index.year):
        g = g.copy()
        g["V0"] = g.field
        for arm, drv in (("V1", "cams"), ("V2", "geoscf")):
            gg = g.dropna(subset=[drv])
            R = gg.groupby(gg.index.month)[drv].mean() / gg[drv].mean()
            F = gg.groupby(gg.index.month).field.mean() / gg.field.mean()
            k = (R / F)
            g[arm] = g.field * g.index.month.map(k).values           # NaN where the driver has no month
        E = g.field - g.B
        fac = (E.mean() / E.groupby(g.index.month).transform("mean")).clip(0.25, 4)
        g["V3"] = g.B + E * fac
        out.append(g)
    return pd.concat(out)


def main():
    rng = np.random.default_rng(P.SEED)
    d = build()
    h = P.cea_hourly()
    cea = h.groupby("day").pm2_5.mean().rename("obs")
    d = d.join(cea, how="inner").dropna(subset=["obs", *ARMS])
    res = {"spec": "docs/spec_year_varying_season_2026-10-26.md (1e5a735)", "periods": {}}
    pooled = []
    for name, (a, b) in PERIODS.items():
        p = d.loc[a:b].copy()
        if len(p) < 20:
            res["periods"][name] = dict(days=int(len(p)), note="too few days"); continue
        for c in ("obs", *ARMS):
            p[c + "_n"] = p[c] / p[c].mean()
        se = {k: (p[k + "_n"] - p.obs_n) ** 2 for k in ARMS}
        blocks = (p.index.year * 100 + p.index.month).values
        mo = p.groupby([p.index.year, p.index.month])[[c + "_n" for c in ("obs", *ARMS)]].mean()
        r = dict(days=int(len(p)), months=int(len(np.unique(blocks))),
                 monthly_maxmin={c: round(float(mo[c + "_n"].max() / mo[c + "_n"].min()), 3) for c in ("obs", *ARMS)},
                 r_daily={k: round(float(np.corrcoef(p.obs, p[k])[0, 1]), 3) for k in ARMS},
                 mse_norm={k: round(float(se[k].mean()), 4) for k in ARMS})
        for k in ("V1", "V2", "V3"):
            r[f"V0_minus_{k}"] = P.block_ci(se["V0"] - se[k], blocks, rng)
        res["periods"][name] = r
        pooled.append(pd.DataFrame({**{f"d_{k}": se["V0"] - se[k] for k in ("V1", "V2", "V3")},
                                    "block": [f"{name}_{b}" for b in blocks]}, index=p.index))
    pl = pd.concat(pooled)
    res["pooled"] = {k: P.block_ci(pl[f"d_{k}"], pl.block.values, rng) for k in ("V1", "V2", "V3")}
    scored = [v for v in res["periods"].values() if "mse_norm" in v]
    supported = {}
    for k in ("V1", "V2", "V3"):
        wins = sum(v[f"V0_minus_{k}"]["mean"] >= 0 for v in scored)
        ok = res["pooled"][k]["ci95"][0] > 0 and wins >= 5
        supported[k] = dict(supported=bool(ok), periods_nonnegative=f"{wins}/{len(scored)}")
    res["support"] = supported
    sup = [k for k in ("V1", "V2", "V3") if supported[k]["supported"]]
    if not sup:
        res["decision"] = "no arm supported: F.152-F.154 stand as a located, unresolved defect"
    else:
        best = max(sup, key=lambda k: res["pooled"][k]["mean"])
        pick = "V3" if ("V3" in sup and res["pooled"]["V3"]["mean"] >= 0.8 * res["pooled"][best]["mean"]) else best
        res["decision"] = f"{pick} supported (candidate for registered confirmation + rebuild)"
    tmp = OUT.with_suffix(".tmp.json"); tmp.write_text(json.dumps(res, indent=2), encoding="utf-8"); os.replace(tmp, OUT)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
