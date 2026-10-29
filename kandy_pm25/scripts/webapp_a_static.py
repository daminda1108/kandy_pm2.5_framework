"""webapp_a_static.py -- small static files for the explorer rebuild "A / The Valley"
(docs/webapp_A_build_plan_2026-10-29.md). Reads only the SHIPPED payload and the pattern inputs; touches no model output.

Writes into kandy_webapp/data/static/:
  daily.json          per day 2019-2026: valley mean, max hour, tier -- drawn by the year ribbon, so the app no longer
                      fetches every year's hourly file at start (the 13 MB first load found in phase F)
  pattern_parts.json  the two ingredients of the within-valley pattern P = S_emit x M, M = 1 + k.w(BLH).c
                      (S_emit, confinement c, H_ridge) on the 16x16 payload grid, rows south -> north, plus the
                      plausible-map envelope (k in {0, 0.15, 0.30, 0.45} x {satellite, terrain only}; F.142) and the
                      production k; the browser builds the plausible maps for any hour from these and the hour's B, T,
                      BLH, with the same increment split and eps-floor as the delivered field
Usage: python scripts/webapp_a_static.py
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
WEB = Path(r"D:/ProjectCD/kandy_webapp/data")
DEC = REPO / "data" / "processed" / "decomp"
LT = 5.5 * 3600


def write(p: Path, obj) -> None:
    tmp = p.with_suffix(".tmp"); tmp.write_text(json.dumps(obj, separators=(",", ":")), encoding="utf-8")
    os.replace(tmp, p); print(f"  {p.name}: {p.stat().st_size / 1e3:.0f} kB")


def main() -> int:
    meta = json.loads((WEB / "meta.json").read_text(encoding="utf-8"))
    tiers = meta.get("tiers", {})
    # a local day can straddle two yearly files (UTC 18:30 on 31 Dec is already 1 Jan in Kandy): pool by local day,
    # tier from the file holding most of its hours
    acc = {}
    for y in meta["years"]:
        s = json.loads((WEB / f"scalars_{y}.json").read_text(encoding="utf-8"))
        t = np.array(s["hours_utc"], float) + LT
        v = np.maximum(np.array(s["basin"], float), 0)
        key = (t // 86400).astype(int)
        tier = "extension" if y in tiers.get("extension", []) else "anchored"
        for k in np.unique(key):
            a = acc.setdefault(int(k), {"v": [], "tier": {}})
            vals = v[key == k]; a["v"].extend(vals.tolist()); a["tier"][tier] = a["tier"].get(tier, 0) + len(vals)
    days = [[k * 86400 - int(LT), round(float(np.mean(a["v"])), 1), round(float(np.max(a["v"])), 1),
             max(a["tier"], key=a["tier"].get)] for k, a in sorted(acc.items())]
    write(WEB / "static" / "daily.json", {"fields": ["day_utc_start", "mean", "max", "tier"], "days": days})

    S = np.load(DEC / "S_emit_kandy.npz"); M = np.load(DEC / "M_confinement_kandy.npz")
    s, c, la = S["S_emit"].astype(float), M["c"].astype(float), S["lats"]
    if la[0] > la[-1]:
        s, c, la = s[::-1], c[::-1], la[::-1]
    g = meta["grid"]
    assert np.allclose(la, g["lats"], atol=1e-3), "pattern grid does not match the payload grid"
    write(WEB / "static" / "pattern_parts.json", {
        "S": [round(float(x), 5) for x in (s / s.mean()).ravel()],
        "c": [round(float(x), 5) for x in c.ravel()],
        "H_ridge_m": float(M["H_ridge_m"]), "kappa_production": float(M["kappa"]),
        "kappas": [0.0, 0.15, 0.30, 0.45], "eps_floor": meta.get("eps_floor", 0),
        "source": "S_emit_kandy.npz, M_confinement_kandy.npz; envelope from F.142; scripts/webapp_a_static.py"})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
