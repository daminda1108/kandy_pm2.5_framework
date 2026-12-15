"""v6h_freeze.py -- freeze V6-H = frozen V5 boosters + nested-hour calibration (spec_v6_nights, arm V6-H; F.177).
Deployed hour factors: from the all-years LOYO out-of-fold FECT predictions (A1 seed mean) against the V5 labels,
normalised to mean 1 over the 24 local hours (equivalent to the per-year mean rescale on a full hourly grid).
Conformal k refitted on the factor-applied out-of-fold predictions. No CEA. Refuses to overwrite.
Out: data/processed/experiments/v5_audit_2026-12-15/frozen_v6h/MANIFEST.json
"""
import hashlib, json, sys
from datetime import datetime
from pathlib import Path
import pandas as pd
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "scripts"))
import v5_corrected_rebuild as V, v5_seeds_forward as A, v6_nights as N  # noqa: E402

FZ = V.EXP / "frozen_v6h"; base = V.EXP / "frozen" / "MANIFEST.json"
if (FZ / "MANIFEST.json").exists():
    sys.exit("frozen_v6h/MANIFEST.json exists: the freeze is done once")
FZ.mkdir(parents=True, exist_ok=True)
fo = A.mean_frames([pd.read_parquet(V.EXP / "a1" / f"fectoof_seed{s}.parquet") for s in A.SEEDS])
fo["t"] = pd.to_datetime(fo.t, utc=True)
F = N.hour_factor(fo); m = sum(F.values()) / 24; F = {int(h): F[h] / m for h in range(24)}
fa = N.apply_factor(fo, F); ks = V.conformal_k(fa)
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
man = {"frozen_at": datetime.now().astimezone().isoformat(), "model": "V6-H: frozen V5 boosters (unchanged) x hour factor F(local hour)",
       "base_manifest": str(base.relative_to(REPO)), "base_manifest_sha256": sha(base),
       "hour_factors_local": {str(h): round(v, 6) for h, v in F.items()},
       "conformal_k": ks, "hour_bands_local": json.loads(base.read_text())["hour_bands_local"],
       "level_constant_C8": json.loads(base.read_text())["level_constant_C8"],
       "prediction": "V5 seed-mean lo/mid/hi (before C8) x F(local hour of the stamp); then x C8; interval mid -/+ k_band*(mid-lo, hi-mid), lower clipped at 0",
       "spec_sha256": sha(REPO / "docs/spec_v6_nights_2026-12-15.md"),
       "dependencies_sha256": {p: sha(REPO / p) for p in ("scripts/v6h_freeze.py", "scripts/v6_nights.py", "scripts/v5_corrected_rebuild.py", "scripts/v5_seeds_forward.py")}}
(FZ / "MANIFEST.json").write_text(json.dumps(man, indent=1))
print(json.dumps({k: man[k] for k in ("hour_factors_local", "conformal_k")}))
print("manifest sha256", sha(FZ / "MANIFEST.json"))
