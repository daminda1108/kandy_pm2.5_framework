"""kandy_cea_baseline_tournament.py -- the delivered field against no-model baselines at the CEA Kandy station, on
days the level calibration never saw (2026-10-20, improvement plan item C1). EXPLORATORY.

Spec, committed before this script was run: docs/spec_cea_baseline_tournament_2026-10-20.md (f12f018).

Every arm may use the calibration-window CEA days (2019-01-01 .. 2021-06-30) for its level and nothing after it.
Arms: the delivered field at the station cell; calendar-month CEA climatology; GEOS-CF and CAMS EAC4 daily, each
ratio-scaled and OLS-scaled to CEA on the window. Effect = paired daily squared-error difference (baseline - field),
moving-block bootstrap (7-day blocks). Positive = the field is better.

In:  data/processed/decomp/kandy_cea_reference_check_daily.csv (obs + delivered field, written by
     kandy_cea_reference_check.py) · data/raw/geos_cf/kandy_geos_cf_{y}.csv (hourly, UTC) ·
     data/raw/cams/cams_pm25_daily_{y}.csv
Out: data/processed/decomp/kandy_cea_baseline_tournament.json (+ _daily.csv)
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
DEC = REPO / "data" / "processed" / "decomp"
TZ = "Asia/Colombo"
CAL_END = pd.Timestamp("2021-06-30")
BLOCK, NBOOT, SEED = 7, 5000, 20261020


def geoscf_daily():
    parts = []
    for y in range(2019, 2024):
        g = pd.read_csv(REPO / "data" / "raw" / "geos_cf" / f"kandy_geos_cf_{y}.csv", parse_dates=["datetime"])
        t = g.datetime.dt.tz_localize("UTC").dt.tz_convert(TZ).dt.tz_localize(None)
        parts.append(g.assign(day=t.dt.floor("D")).groupby("day").PM25_RH35_GCC.mean())
    s = pd.concat(parts)
    return s.groupby(level=0).mean()


def cams_daily():
    parts = [pd.read_csv(REPO / "data" / "raw" / "cams" / f"cams_pm25_daily_{y}.csv", parse_dates=["date"])
             .set_index("date").cams_pm25 for y in range(2019, 2024)]
    return pd.concat(parts)


def stats(o, m):
    o, m = np.asarray(o, float), np.asarray(m, float)
    return dict(n=int(len(o)), r=float(np.corrcoef(o, m)[0, 1]), rmse=float(np.sqrt(np.mean((m - o) ** 2))),
                bias_pct=float(100 * (m.mean() - o.mean()) / o.mean()))


def anomaly_r(df, col):
    a = df.groupby(df.index.to_period("M"))[["obs", col]].transform(lambda x: x - x.mean())
    return float(a.obs.corr(a[col]))


def block_boot_mean(d, rng):
    """Moving-block bootstrap of the mean of a daily series ordered in time (gaps ignored: blocks are runs of rows)."""
    d = np.asarray(d, float)
    n = len(d)
    nb = int(np.ceil(n / BLOCK))
    starts = rng.integers(0, n - BLOCK + 1, size=(NBOOT, nb))
    idx = (starts[:, :, None] + np.arange(BLOCK)[None, None, :]).reshape(NBOOT, -1)[:, :n]
    return d[idx].mean(axis=1)


def main():
    J = pd.read_csv(DEC / "kandy_cea_reference_check_daily.csv", parse_dates=["day"]).set_index("day")
    J = J[["obs", "delivered"]].rename(columns={"delivered": "field"})
    J["geoscf"] = geoscf_daily()
    J["cams"] = cams_daily()
    J = J.dropna()
    cal, ho = J[J.index <= CAL_END], J[J.index > CAL_END]

    clim = cal.groupby(cal.index.month).obs.mean()
    J["clim_month"] = J.index.month.map(clim).astype(float)
    for src in ("geoscf", "cams"):
        J[f"{src}_ratio"] = J[src] * cal.obs.mean() / cal[src].mean()
        b, a = np.polyfit(cal[src], cal.obs, 1)
        J[f"{src}_lin"] = a + b * J[src]
    arms = ["field", "clim_month", "geoscf_ratio", "geoscf_lin", "cams_ratio", "cams_lin"]
    ho = J[J.index > CAL_END]
    assert ho.clim_month.notna().all(), "a held-out month has no calibration-window climatology"

    out = {"spec": "docs/spec_cea_baseline_tournament_2026-10-20.md (f12f018)",
           "n_calibration_days": int(len(cal)), "n_held_out_days": int(len(ho)),
           "held_out_span": [str(ho.index.min().date()), str(ho.index.max().date())], "arms": {}, "paired": {}}
    for a in arms:
        out["arms"][a] = {"held_out": stats(ho.obs, ho[a]) | {"anomaly_r": anomaly_r(ho, a)},
                          "calibration_window": stats(cal.obs, J.loc[cal.index, a])}
    rng = np.random.default_rng(SEED)
    se_f = (ho.field - ho.obs) ** 2
    for a in arms[1:]:
        d = (ho[a] - ho.obs) ** 2 - se_f
        bt = block_boot_mean(d.values, rng)
        out["paired"][a] = {"mean_sq_err_advantage_of_field": float(d.mean()),
                            "ci95": [float(np.percentile(bt, 2.5)), float(np.percentile(bt, 97.5))],
                            "field_better_days_pct": float(100 * (d > 0).mean())}
    rean = ["geoscf_ratio", "geoscf_lin", "cams_ratio", "cams_lin"]
    best = min(rean, key=lambda a: out["arms"][a]["held_out"]["rmse"])
    beats = lambda a: out["paired"][a]["ci95"][0] > 0
    if beats("clim_month") and beats(best):
        verdict = "field adds day-to-day skill (beats climatology and the best scaled reanalysis)"
    elif beats("clim_month"):
        verdict = "field beats climatology but is comparable to a scaled reanalysis on held-out days"
    else:
        verdict = "field adds no day-to-day skill beyond season on held-out days"
    out["best_reanalysis_arm"] = best
    out["verdict"] = verdict

    J.to_csv(DEC / "kandy_cea_baseline_tournament_daily.csv")
    p = DEC / "kandy_cea_baseline_tournament.json"
    tmp = p.with_suffix(".tmp.json")
    tmp.write_text(json.dumps(out, indent=2), encoding="utf-8")
    os.replace(tmp, p)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
