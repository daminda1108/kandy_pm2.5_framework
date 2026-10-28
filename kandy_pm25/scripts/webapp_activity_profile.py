"""webapp_activity_profile.py -- the activity layer of the explorer redesign v2
(docs/webapp_redesign_v2_plan_2026-10-27.md §3-§4, ledger F.157). Does not touch the model or its payload.

Writes kandy_webapp/data/static/activity.json:
  traffic   typical road-traffic timing by local hour (EDGAR road-transport profile, Crippa et al. 2020, Sci. Data,
            with the evening lobe fitted to Kandy's holiday experiment, F.23/F.29) -- the timing the model itself uses
            (src/stage1_satml/decomp/emission_profile.py). Typical, not a Kandy traffic count.
  station   MEASURED PM2.5 at the CEA Kandy station 2019-2023 (local time, gotcha #106): mean daily shape on weekdays,
            Saturdays and Sundays (each normalised to the weekday mean), and the Sunday/weekday ratio per hour band,
            paired within calendar month (median of monthly ratios, bootstrap 95 % over months).
  sunday_k  per-hour Sunday/weekday ratio of the station's PM (paired by month, smoothed over 3 h, capped at 1): the
            explorer thins the traffic trails on Sundays by this factor. A drop in PM is a LOWER BOUND on the drop
            in local activity, since half of the air comes from outside.
Usage: python scripts/webapp_activity_profile.py
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from src.stage1_satml.decomp.emission_profile import E_TRAFFIC, _correct_evening  # noqa: E402

CEA = REPO / "data" / "external" / "cea" / "kandy_aqms_hourly.csv"
OUT = Path(r"D:/ProjectCD/kandy_webapp/data/static/activity.json")
BANDS = {"morning rush 06-09": range(6, 10), "midday 11-14": range(11, 15),
         "evening rush 17-20": range(17, 21), "night 00-04": range(0, 5), "whole day": range(24)}


def boot_median(x, n=4000, seed=0):
    rng = np.random.default_rng(seed)
    b = np.median(rng.choice(x, (n, len(x))), axis=1)
    return float(np.median(x)), float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))


def main():
    d = pd.read_csv(CEA, usecols=["pm2_5", "t_local"])
    d["t"] = pd.to_datetime(d.t_local)
    d["pm"] = pd.to_numeric(d.pm2_5, errors="coerce")
    d = d.dropna(subset=["pm"])
    d = d[(d.t.dt.year >= 2019) & (d.t.dt.year <= 2023)].copy()
    d["h"] = d.t.dt.hour
    d["ym"] = d.t.dt.to_period("M")
    dow = d.t.dt.dayofweek
    d["kind"] = np.where(dow == 6, "sun", np.where(dow == 5, "sat", "wkd"))

    prof = d.groupby(["kind", "h"]).pm.mean().unstack(0)
    ref = prof["wkd"].mean()
    station = {k: [round(float(v), 3) for v in prof[k] / ref] for k in ("wkd", "sat", "sun")}

    ratios = {}
    for name, hrs in BANDS.items():
        x = d[d.h.isin(hrs)].groupby(["ym", "kind"]).pm.mean().unstack()
        r = (x["sun"] / x["wkd"]).dropna().values
        m, lo, hi = boot_median(r)
        ratios[name] = {"ratio": round(m, 3), "lo": round(lo, 3), "hi": round(hi, 3), "months": int(len(r))}

    per_h = d.groupby(["ym", "kind", "h"]).pm.mean().unstack(1)
    rh = (per_h["sun"] / per_h["wkd"]).dropna().groupby(level="h").median().reindex(range(24))
    sm = np.convolve(np.r_[rh.values[-1], rh.values, rh.values[0]], np.ones(3) / 3, mode="valid")
    sunday_k = [round(float(min(1.0, v)), 3) for v in sm]

    traffic = _correct_evening(E_TRAFFIC)
    traffic = traffic / traffic.max()

    out = {
        "traffic": [round(float(v), 3) for v in traffic],
        "traffic_source": "Typical road-traffic timing: EDGAR road-transport hourly profile (Crippa et al. 2020, "
                          "Sci. Data), evening rush fitted to Kandy's holiday experiment. Not a traffic count.",
        "station": station,
        "station_ratios": ratios,
        "sunday_k": sunday_k,
        "station_source": "Measured PM2.5, Central Environmental Authority Kandy station, 2019-2023 "
                          f"({d.t.dt.date.nunique()} days, {len(d):,} hours), local time. Sunday vs weekday paired "
                          "within each month; median of monthly ratios, 95 % bootstrap interval over months.",
    }
    tmp = OUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
    os.replace(tmp, OUT)
    print(json.dumps(ratios, indent=1))
    print("sunday_k", sunday_k)
    print(f"wrote {OUT} ({OUT.stat().st_size} B)")


if __name__ == "__main__":
    main()
