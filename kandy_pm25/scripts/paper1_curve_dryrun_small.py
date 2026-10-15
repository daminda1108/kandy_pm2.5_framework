"""Dry-run of ladder_v2_curve_confirm.py on SMALL networks (discovery cities only, no fresh data).

The parity gate exercises only cities with >= 14 stations. The fresh panel is mostly 7-13 stations, so this thins
each discovery city to n stations (seeded) and runs the generalised estimator, checking that
  (a) every thinned city returns the arms its pool supports (k <= n - max(3, n//3) - 2) and nothing beyond,
  (b) the thinned day1 / day2 - day1 / day2 - cal2 medians stay close to the full-network values (same cities).
Out: data/processed/modular/paper1_curve/dryrun_small_{n}.csv + dryrun_small_summary.json
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "scripts"))
import ladder_v2 as L                                        # noqa: E402
from ladder_v2_curve_confirm import run, OUT                  # noqa: E402
from paper1_wp8a_mechanism import station_coords             # noqa: E402

NS = (8, 10)


def main():
    import ladder_v2_fullnet as lf
    lf._point(REPO / "data" / "processed" / "modular" / "fullnet" / "mirror_full")
    import ladder_v2_confirm as lvc
    frame, meta, _, _ = lvc.union("maiac")
    st = frame[0]
    b0 = pd.read_parquet(L.OUTD / "review_bud0_full_loco_b5.parquet"); b0["date"] = pd.to_datetime(b0.date)
    ref = pd.read_csv(L.OUTD / "review_k_full_percity.csv", dtype={"city": str}).set_index("city")
    xy = station_coords()
    res = {}
    for n in NS:
        rng = np.random.default_rng(1000 + n)
        thin = {}
        for c in ref.index:
            ids = np.array(sorted(st[c].station_id.unique()))
            keep = rng.choice(ids, size=min(n, len(ids)), replace=False)
            thin[c] = st[c][st[c].station_id.isin(keep)]
        C = run(list(ref.index), thin, b0, 21, xy)
        C.to_csv(OUT / f"dryrun_small_{n}.csv")
        kmax = int(np.clip(n - max(3, n // 3) - 2, 0, 8))
        present = [k for k in range(1, 9) if f"day{k}_rmse" in C and C[f"day{k}_rmse"].notna().any()]
        common = C.index.intersection(ref.index)
        d1 = C.loc[common, "day1_rmse"]; r1 = ref.loc[common, "day1_rmse"]
        res[f"n={n}"] = dict(
            cities=int(len(C)), expected_kmax=kmax, arms_present=present,
            arms_ok=bool(max(present) == kmax) if present else False,
            day1_median_thin=float(d1.median()), day1_median_full=float(r1.median()),
            day1_spearman_thin_vs_full=float(d1.corr(r1, method="spearman")),
            m2_median_thin=float((C.loc[common, "day2_rmse"] - d1).median()) if kmax >= 2 else None,
            h4_median_thin=float((C.loc[common, "day2_rmse"] - C.loc[common, "cal2_rmse"]).median()) if kmax >= 2 else None)
        print(n, res[f"n={n}"], flush=True)
    p = OUT / "dryrun_small_summary.json"
    tmp = p.with_suffix(".json.tmp"); tmp.write_text(json.dumps(res, indent=2), encoding="utf-8"); os.replace(tmp, p)


if __name__ == "__main__":
    main()
