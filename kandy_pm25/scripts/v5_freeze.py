"""v5_freeze.py -- freeze the deployed V5 anchor for the prospective test (2026-12-15).

Trains V5 on ALL V5 labels (2019 -> 2025) with LightGBM random_state 1, 2, 3 (spec addendum A1), saves the nine
boosters, and writes a manifest with every constant the prediction needs and the sha256 of every file it depends on:
  level constant C8 (van Donkelaar 2019-23 mean / seed-mean prediction 2019-23 on the rebuilt grids),
  conformal k per local-hour band (A1 seed-mean, FECT out-of-fold), the Colombo label fit, the feature list.
Out: data/processed/experiments/v5_audit_2026-12-15/frozen/{booster_q*_seed*.txt, MANIFEST.json}
Refuses to overwrite an existing manifest.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "scripts"))
import v5_corrected_rebuild as V                                             # noqa: E402
import v5_seeds_forward as A                                                 # noqa: E402

FZ = V.EXP / "frozen"
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    FZ.mkdir(exist_ok=True)
    if (FZ / "MANIFEST.json").exists():
        sys.exit("frozen/MANIFEST.json exists: the freeze is done once")
    fit = V.colombo_fit(); d = V.kandy_frame(fit)
    grids = {y: pd.read_parquet(V.GRIDS / f"inference_grid_{y}_s12451.parquet") for y in V.YEARS}
    preds, files = [], {}
    for s in A.SEEDS:
        m = A.train(d, "label_v5", s)
        for q, b in m.items():
            p = FZ / f"booster_q{int(q * 100):02d}_seed{s}.txt"; b.booster_.save_model(str(p)); files[p.name] = sha(p)
        preds.append(pd.concat([pd.DataFrame(dict(zip(("lo", "mid", "hi"), V.predict(m, grids[y])))) for y in V.YEARS]))
    mid = np.mean([p.mid.to_numpy() for p in preds], axis=0)
    c8 = float(V.vand().loc[V.YEARS, "basin_mean"].mean() / mid.mean())
    a1 = json.loads((V.EXP / "a1" / "result_a1.json").read_text())
    deps = ["scripts/v5_corrected_rebuild.py", "scripts/v5_seeds_forward.py", "scripts/v5_freeze.py",
            "src/stage1_satml/features/build_dataset_v3_hourly.py", "src/stage1_satml/data/calibrate_fect.py",
            "src/stage1_satml/models/predict_T_anchor_v3.py", "results/models/stage1_v3/lgbm_lagfree_features.json",
            "data/processed/stage1_v3/v3_station_constants.json", "data/processed/stage1_v3/vandonkelaar_kandy_annual.csv",
            "docs/spec_v5_corrected_rebuild_2026-12-15.md", "docs/spec_v5_addendum_seeds_forward_2026-12-15.md",
            "data/processed/experiments/v5_audit_2026-12-15/dataset_v5_hourly.parquet"]
    man = {"frozen_at": pd.Timestamp.now(tz="Asia/Colombo").isoformat(),
           "model": "V5 lag-free LightGBM quantile anchor, residual on c_prior_anchored, seed mean of random_state 1,2,3",
           "training_rows": int(len(d)), "training_span_utc": [str(d.datetime_utc.min()), str(d.datetime_utc.max())],
           "lgbm_params": V.LGBM_PARAMS, "quantiles": list(V.QUANTILES), "features": V.FEATS,
           "reference_location": {"sensor_id": 12451, "lat": 7.366, "lon": 80.618, "elevation_m": 460.0},
           "colombo_label_fit": {"beta": fit["beta"], "rh_clip": fit["rh_clip"]},
           "level_constant_C8": round(c8, 6), "conformal_k": a1["A1a"]["seed_mean"]["conformal_k"],
           "hour_bands_local": {"night": "00-05", "morning": "06-09", "day": "10-16", "evening": "17-23"},
           "prediction": "for each seed: base + quantile residuals (sorted, median clipped into [q05, q95]); mean over seeds; "
                         "x C8; interval mid -/+ k_band * (mid - lo, hi - mid), lower clipped at 0",
           "boosters_sha256": files, "dependencies_sha256": {p: sha(REPO / p) for p in deps}}
    (FZ / "MANIFEST.json").write_text(json.dumps(man, indent=1))
    print(json.dumps({k: man[k] for k in ("frozen_at", "training_rows", "level_constant_C8", "conformal_k")}))


if __name__ == "__main__":
    main()
