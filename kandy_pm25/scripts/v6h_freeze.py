"""v6h_freeze.py -- freeze V6-H = frozen V5 boosters + nested-hour calibration (spec_v6_nights, arm V6-H; F.177).

Revision r2 (2026-12-15). r1 normalised F to mean 1 over 24 h with no rescale, which is NOT the spec's rule (integrity
audit H1); r1 moved to frozen_v6h_superseded_r1/ unused. r2 implements the spec exactly:
  pred = V5 seed-mean lo/mid/hi (before C8) x F(local hour); rescale within each calendar year of the predicted series so
  that year's mean mid equals the V5 mean mid; then x C8; interval mid -/+ k_band*(mid-lo, hi-mid), lower clipped at 0.
F: hour_factor() of the all-years LOYO out-of-fold FECT predictions (A1 seed mean) vs the V5 labels (no CEA).
k: refitted on the out-of-fold predictions after the same rule.
Also scores the frozen object on the 2019-2025 grids and stores those predictions + sha256 as the reference for the
registration's bug rule. Refuses to overwrite.
"""
import hashlib, json, sys
from pathlib import Path
import lightgbm as lgb
import numpy as np
import pandas as pd
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "scripts"))
import v5_corrected_rebuild as V, v5_seeds_forward as A, v6_nights as N  # noqa: E402

FZ = V.EXP / "frozen_v6h"; F5 = V.EXP / "frozen"
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def apply_rule(S, F):
    """Spec V6-H rule: x F(local hour), then rescale per calendar year (UTC year of the stamp) to keep the mean mid."""
    S = S.copy(); t = pd.to_datetime(S.t, utc=True); f = t.dt.tz_convert(V.TZ).dt.hour.map(F).to_numpy()
    m0 = S.mid.groupby(t.dt.year.values).transform("mean").to_numpy()
    S[["lo", "mid", "hi"]] = S[["lo", "mid", "hi"]].mul(f, axis=0)
    m1 = S.mid.groupby(t.dt.year.values).transform("mean").to_numpy()
    S[["lo", "mid", "hi"]] = S[["lo", "mid", "hi"]].mul(m0 / m1, axis=0)
    return S


def main():
    if (FZ / "MANIFEST.json").exists():
        sys.exit("frozen_v6h/MANIFEST.json exists: the freeze is done once")
    FZ.mkdir(parents=True, exist_ok=True)
    m5 = json.loads((F5 / "MANIFEST.json").read_text())
    for n, h in m5["boosters_sha256"].items():
        assert sha(F5 / n) == h, f"booster {n} does not match the V5 manifest"
    fo = A.mean_frames([pd.read_parquet(V.EXP / "a1" / f"fectoof_seed{s}.parquet") for s in A.SEEDS])
    fo["t"] = pd.to_datetime(fo.t, utc=True)
    F = {int(h): float(v) for h, v in N.hour_factor(fo).items()}
    ks = V.conformal_k(apply_rule(fo, F))
    # reference predictions of the frozen object, 2019-2025
    yrs = sorted(int(p.stem.split("_")[2]) for p in V.GRIDS.glob("inference_grid_*_s12451.parquet"))
    G = pd.concat([pd.read_parquet(V.GRIDS / f"inference_grid_{y}_s12451.parquet") for y in yrs], ignore_index=True)
    seeds = []
    for s in A.SEEDS:
        mods = {q: lgb.Booster(model_file=str(F5 / f"booster_q{int(q * 100):02d}_seed{s}.txt")) for q in V.QUANTILES}
        seeds.append(pd.DataFrame(dict(zip(("lo", "mid", "hi"), V.predict(mods, G)))))
    S = pd.DataFrame({c: np.mean([x[c].to_numpy() for x in seeds], axis=0) for c in ("lo", "mid", "hi")})
    S.insert(0, "t", pd.to_datetime(G.datetime_utc, utc=True).values)
    S = apply_rule(S, F); c8 = m5["level_constant_C8"]; S[["lo", "mid", "hi"]] *= c8
    band = pd.to_datetime(S.t, utc=True).dt.tz_convert(V.TZ).dt.hour.map(V.BANDS).map(ks).to_numpy()
    S["lo90"] = np.clip(S.mid - band * (S.mid - S.lo), 0, None); S["hi90"] = S.mid + band * (S.hi - S.mid)
    ref = FZ / "reference_predictions_2019_2025.parquet"; S.to_parquet(ref)
    man = {"frozen_at": pd.Timestamp.now(tz="Asia/Colombo").isoformat(), "revision": "r2 (r1 superseded, see DEVIATIONS D3)",
           "model": "V6-H: frozen V5 boosters (unchanged) x hour factor F(local hour), per-year mean-preserving rescale",
           "base_manifest": "data/processed/experiments/v5_audit_2026-12-15/frozen/MANIFEST.json",
           "base_manifest_sha256": sha(F5 / "MANIFEST.json"), "level_constant_C8": c8,
           "hour_factors_local": {str(h): round(F[h], 6) for h in range(24)}, "conformal_k": ks,
           "hour_bands_local": m5["hour_bands_local"],
           "prediction": "per seed: base + quantile residuals (sorted, median clipped into [q05,q95]); mean over seeds; "
                         "x F(local hour); rescale within each calendar year so the year's mean mid is unchanged; x C8; "
                         "interval mid -/+ k_band*(mid-lo, hi-mid), lower clipped at 0",
           "reference_predictions": {"file": ref.name, "sha256": sha(ref), "years": yrs, "rows": int(len(S)),
                                     "mean_mid": round(float(S.mid.mean()), 6)},
           "spec_sha256": sha(REPO / "docs/spec_v6_nights_2026-12-15.md"),
           "dependencies_sha256": {p: sha(REPO / p) for p in ("scripts/v6h_freeze.py", "scripts/v6_nights.py",
                                   "scripts/v5_corrected_rebuild.py", "scripts/v5_seeds_forward.py")}}
    (FZ / "MANIFEST.json").write_text(json.dumps(man, indent=1))
    print(json.dumps({k: man[k] for k in ("conformal_k", "reference_predictions")}))
    print("manifest sha256", sha(FZ / "MANIFEST.json"))


if __name__ == "__main__":
    main()
