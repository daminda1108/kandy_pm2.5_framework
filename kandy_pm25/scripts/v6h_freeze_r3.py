"""V6-H freeze revision r3 (2026-12-17, before lodging): fix review defect F1 (review_v6h_2027_model.md).

r2 stored the hour factors rounded to 6 decimals, so a rebuild from the manifest missed the reference predictions by
~3e-5, against the 1e-9 bug rule. r3 adds, without changing any model output:
  * hour_factors_local_full: repr() floats, exactly the factors the reference predictions were built with;
  * fectoof_sha256: hashes of the three out-of-fold files the factors come from;
  * a reproduction check: the reference predictions rebuilt from the MANIFEST factors (not recomputed ones) must match
    the stored parquet to 1e-9, or nothing is written.
The r2 manifest is kept as MANIFEST_r2.json. The scorer's MANIFEST sha must be updated to the r3 manifest.
"""
import json
import os
import sys
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import v6h_freeze as Z  # noqa: E402

V, A, N, FZ, F5, sha = Z.V, Z.A, Z.N, Z.FZ, Z.F5, Z.sha


def main():
    man_p = FZ / "MANIFEST.json"
    man = json.loads(man_p.read_text())
    if man.get("revision", "").startswith("r3"):
        sys.exit("already r3")
    fo = A.mean_frames([pd.read_parquet(V.EXP / "a1" / f"fectoof_seed{s}.parquet") for s in A.SEEDS])
    fo["t"] = pd.to_datetime(fo.t, utc=True)
    F = {int(h): float(v) for h, v in N.hour_factor(fo).items()}
    for h in range(24):
        assert round(F[h], 6) == man["hour_factors_local"][str(h)], f"hour {h}: recomputed factor differs from r2"
    full = {str(h): repr(F[h]) for h in range(24)}
    Ff = {int(h): float(v) for h, v in full.items()}          # what a 2027 run will read from the manifest
    yrs = man["reference_predictions"]["years"]
    G = pd.concat([pd.read_parquet(V.GRIDS / f"inference_grid_{y}_s12451.parquet") for y in yrs], ignore_index=True)
    seeds = []
    for s in A.SEEDS:
        mods = {q: lgb.Booster(model_file=str(F5 / f"booster_q{int(q * 100):02d}_seed{s}.txt")) for q in V.QUANTILES}
        seeds.append(pd.DataFrame(dict(zip(("lo", "mid", "hi"), V.predict(mods, G)))))
    S = pd.DataFrame({c: np.mean([x[c].to_numpy() for x in seeds], axis=0) for c in ("lo", "mid", "hi")})
    S.insert(0, "t", pd.to_datetime(G.datetime_utc, utc=True).values)
    S = Z.apply_rule(S, Ff)
    S[["lo", "mid", "hi"]] *= man["level_constant_C8"]
    ks = man["conformal_k"]
    band = pd.to_datetime(S.t, utc=True).dt.tz_convert(V.TZ).dt.hour.map(V.BANDS).map(ks).to_numpy()
    S["lo90"] = np.clip(S.mid - band * (S.mid - S.lo), 0, None)
    S["hi90"] = S.mid + band * (S.hi - S.mid)
    R = pd.read_parquet(FZ / man["reference_predictions"]["file"])
    d = max(float(np.abs(S[c].to_numpy() - R[c].to_numpy()).max()) for c in ("lo", "mid", "hi", "lo90", "hi90"))
    print("max |rebuild from manifest factors - reference| =", d)
    if d > 1e-9:
        sys.exit("reproduction from full-precision manifest factors fails the 1e-9 rule: nothing written")
    (FZ / "MANIFEST_r2.json").write_text(man_p.read_text())
    man["revision"] = "r3 (r2 kept as MANIFEST_r2.json; adds full-precision factors + fectoof hashes, review F1)"
    man["hour_factors_local_full"] = full
    man["hour_factors_note"] = "use hour_factors_local_full (float(repr)); hour_factors_local is rounded, display only"
    man["fectoof_sha256"] = {f"a1/fectoof_seed{s}.parquet": sha(V.EXP / "a1" / f"fectoof_seed{s}.parquet")
                             for s in A.SEEDS}
    man["r3_reproduction_max_abs_diff"] = d
    man["dependencies_sha256"]["scripts/v6h_freeze_r3.py"] = sha(Path(__file__))
    tmp = man_p.with_suffix(".tmp")
    tmp.write_text(json.dumps(man, indent=1))
    os.replace(tmp, man_p)
    print("r3 manifest sha256", sha(man_p))


if __name__ == "__main__":
    main()
