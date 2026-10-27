"""kandy_live_pack_build.py — Phase 5.3: freeze the Kandy live-forecast model.

Exports the artefacts the scheduled runner needs, mirroring the Medellin live pack
(which is ground-truth-validated: F-M2 backtest beat 24 h persistence by +0.22 and
the live scoreboard has been self-checking since 2026-07). The Kandy port differs in
exactly one respect, and it is the honest one:

  * Medellin trains on its 24-station network mean (area-representative) and can
    therefore SELF-CHECK against those stations as observations land.
  * Kandy has no public in-basin station (verified again 2026-07-20: WAQI returns
    Nuwara Eliya / Kegalle / Kurunegala, all OUTSIDE the basin box). So the Kandy
    model targets the locked AREA-anchored T(t) — the same quantity the explorer and
    the 2024-2026 extension tier show — and the live panel carries the Medellin
    validation pedigree WITHOUT a local self-check. The three regional stations are
    logged as REGIONAL CONTEXT only: they sample the transboundary background that
    makes up about half of Kandy's PM2.5 (f_local ~0.5), so they are a fair check on
    B(t), never on the Kandy field.

Out: medellin-style pack in kandy_webapp/live/model/
     anchor_gbm.txt (q50), anchor_gbm_q05.txt, anchor_gbm_q95.txt, pack.json
"""
from __future__ import annotations
import json
import os
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))
from kandy_driver_tier_build import (FEATURES, LGBM, load_area_target,  # noqa: E402
                                     fit_quantiles)

OUT = Path(r"d:/ProjectCD/kandy_webapp/live/model")
# GEOS-CF 0.25 deg cells covering the Kandy basin (7.223-7.358 N, 80.566-80.701 E)
CELLS = [(7.25, 80.5), (7.25, 80.75)]
# regional WAQI stations (context only — all OUTSIDE the basin box)
REGIONAL = [
    {"name": "Nuwara Eliya", "lat": 6.968, "lon": 80.772, "km": 40},
    {"name": "Kegalle", "lat": 7.253, "lon": 80.349, "km": 25},
    {"name": "Kurunegala", "lat": 7.494, "lon": 80.368, "km": 40},
]


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    OUT.mkdir(parents=True, exist_ok=True)
    g = load_area_target().dropna(subset=FEATURES + ["pm25"])
    print(f"training rows: {len(g):,} ({g.valid.min().date()} -> {g.valid.max().date()})"
          f" | target mean {g.pm25.mean():.2f} ug/m3 (locked area-anchored T(t))")

    # honesty check: temporal holdout before freezing the production fit
    tr, te = g[g.valid.dt.year <= 2022], g[g.valid.dt.year == 2023]
    m = fit_quantiles(tr)
    p = m[0.5].predict(te[FEATURES])
    rmse = float(np.sqrt(np.mean((p - te.pm25) ** 2)))
    bias = float(100 * (p.mean() - te.pm25.mean()) / te.pm25.mean())
    print(f"2023 holdout: RMSE {rmse:.2f} | level {bias:+.1f}%")

    prod = fit_quantiles(g)
    prod[0.5].booster_.save_model(str(OUT / "anchor_gbm.txt"))
    prod[0.05].booster_.save_model(str(OUT / "anchor_gbm_q05.txt"))
    prod[0.95].booster_.save_model(str(OUT / "anchor_gbm_q95.txt"))

    pack = {
        "city": "kandy",
        "target": "locked area-anchored T(t) (basin area mean, ug/m3)",
        "features": FEATURES,
        "cells": CELLS,
        "regional_stations": REGIONAL,
        "self_check": False,
        "trained_rows": int(len(g)),
        "trained_span": [str(g.valid.min().date()), str(g.valid.max().date())],
        "holdout_2023": {"rmse": round(rmse, 2), "level_bias_pct": round(bias, 1)},
        # The clean temporal-split backtest (trained <= 2022, scored on 2023). Never the leaky +0.22 (gotcha #68).
        "pedigree": ("Recipe validated at Medellín against 15 withheld stations (F-M2 backtest, clean temporal "
                     "split trained <=2022, scored on 2023: forecast RMSE 5.71 vs 24h-persistence 6.49, skill "
                     "+0.120). Kandy's one in-basin station (CEA) is used under an academic-use agreement still "
                     "being arranged, so this forecast is a DEMONSTRATION shown with that borrowed pedigree and "
                     "NO local self-check yet."),
        "regional_note": ("The three Sri Lankan stations logged alongside are 25-40 km "
                          "outside the basin. They sample the regional/transboundary "
                          "background (about half of Kandy PM2.5; local fraction ~0.5), so they are "
                          "context for B(t) — not a check on the Kandy field."),
        "driver_note": ("Drivers from the NASA GMAO CFAPI forecast (keyless): chm v1 "
                        "PM25 -> c_prior, met x1 U/V/T/ZPBL; mean of the two 0.25 deg "
                        "cells covering the basin."),
    }
    # Update only the keys this script computes. Later steps (kandy_forecast_pack_update.py,
    # kandy_forecast_ood_widening.py, the exporter) add evidence, ood_widen, bt_ratio_*, wind_* and eps_floor;
    # rebuilding the pack from scratch used to drop or overwrite them with stale text (2026-10-11).
    dst = OUT / "pack.json"
    old = json.loads(dst.read_text(encoding="utf-8")) if dst.exists() else {}
    kept = sorted(set(old) - set(pack))
    pack = {**old, **pack}
    tmp = dst.with_suffix(".tmp.json")
    tmp.write_text(json.dumps(pack, indent=1), encoding="utf-8")
    os.replace(tmp, dst)
    print(f"kept keys from the existing pack: {kept}")
    print(f"wrote pack + 3 boosters -> {OUT}")


if __name__ == "__main__":
    main()
