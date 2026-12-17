"""v6h_predict.py -- the frozen OPERATIONAL predictor for the 2027 V6-H test (pre-lodging amendment r4, 2026-12-17).

Review defects addressed (docs/audit_2026-12-16/review_v6h_2027_model.md): M2 (GEOS-CF v1->v2 bridge in the input
builder), M3 (declared rules for ended satellite streams), M6 (both comparator series built here, not by hand), m4
(the per-UTC-year rescale needs whole UTC years).

What it does, in order (nothing here is fitted; every constant is read from a frozen file whose sha256 is pinned):
  1. Inputs. `build_operational_grid(year)` runs the training builder
     (`build_dataset_v3_hourly.build(inference_grid=...)`) with ONE substitution: the GEOS-CF loader reads v1
     (`data/raw/geos_cf/kandy_geos_cf_*.csv`, PM25_RH35_GCC) up to the last v1 hour and, after it, v2
     (`data/raw/geos_cf_v2/kandy_geos_cf_v2_*.csv`, PM25_RH35 from NASA/GEOS-CF/v2/ana/tavg1hr) passed through the
     frozen bridge (`frozen_v6h/geoscf_bridge_r4.json`). c_prior and the three derivative features are computed from
     the spliced series exactly as in training (ffill <= 3 h, diff 1/3 h, anomaly vs 24-h rolling mean).
  2. Ended satellite streams (M3). For MAIAC (`aod_maiac`, `hours_since_aod_overpass`) and TROPOMI
     (`tropomi_no2_mol_m2`, `hours_since_no2_overpass`, `no2_blh_ratio`): if the product's Earth Engine collection
     has ended (`ENDED` below, filled in at scoring time from the collection's last image date and reported), every
     hour from the day after its last image has value, counter and ratio = NaN. LightGBM sends a NaN counter to 0
     (the counters had no missing values in training) and a NaN value along the learned missing branch. Chosen on
     2023-01 -> 2025-08 (no CEA data) as the rule that changes the daily within-month anomalies least
     (RMS 0.053 MAIAC, 0.064 TROPOMI, 0.086 both; capping the counter at its training maximum 0.088 / 0.149 / 0.145;
     the value-NaN median counter 0.062 / 0.070 / 0.092). A stream that still reports is handled as in training,
     including counters beyond their training maxima (a tree treats them as the maximum).
  3. Prediction. Per seed (1, 2, 3): frozen V5 boosters q05/q50/q95; base + sorted residual quantiles; mean over
     seeds. V6-H: x full-precision hour factor (manifest `hour_factors_local_full`), mean-preserving rescale within
     each UTC calendar year, x C8, conformal interval. V5 (D1 comparator): the same without the hour factor.
  4. Blend comparator inputs: hourly CAMS and the (bridged) GEOS-CF of the same grid, written beside the predictions;
     the frozen scorer forms the blend from them on the hours the truth has (m3).
  5. Reference check: before any new prediction, the stored 2019-2025 grids must reproduce
     `reference_predictions_2019_2025.parquet` (V6-H) and `reference_predictions_v5_2019_2025.parquet` (V5) to
     max |diff| < 1e-9, or nothing is predicted.
Whole UTC years (m4): every UTC-year group in the prediction grid must be complete, except the last one, which must
start at its 1 January 00:00 UTC; the 2027 run therefore predicts 2026-01-01 00:00 UTC onwards, so that local
2027-01-01 00:00-05:30 (UTC 2026) is rescaled with a whole year.

CLI
  --write-v5-reference   once: store the V5 reference predictions (refuses to overwrite).
  --check                the reference check only.
  --predict GRID ...     check, then write <out>/v6h_hourly.parquet, v5_hourly.parquet, comparator_hourly.parquet
                         (CAMS and bridged GEOS-CF, hourly; the scorer builds the blend from it on matched hours) and
                         run.json (input sha256s) under --out. Every `t` written is UTC (stored tz-naive).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "scripts"))
import v5_corrected_rebuild as V  # noqa: E402
import v6h_geoscf_bridge as BR  # noqa: E402

F5 = V.EXP / "frozen"
FZ = V.EXP / "frozen_v6h"
REF_V6H = FZ / "reference_predictions_2019_2025.parquet"
REF_V5 = FZ / "reference_predictions_v5_2019_2025.parquet"
REF_V5_SHA = "d8e8de3229fd65a2eff65b77e6f490415e354a6e52667d1869e9f056e2f2fc0c"     # written 2026-12-17 (r4)
MANIFEST_SHA = "eb00307345d3c86f0aee83ad90282d2dde6e05099371b9d2cbc5caca9f67ef33"   # r3
BRIDGE_SHA = "8a4dcd3d175b17c4ab8d85209bc584e73fab1bca6647bb5f34f95039bf9f0f09"     # r4
V2_RAW = REPO / "data" / "raw" / "geos_cf_v2"
SEEDS = (1, 2, 3)
TOL = 1e-9
STREAMS = {"maiac": {"collection": "MODIS/061/MCD19A2_GRANULES",
                     "value": ["aod_maiac"], "counter": "hours_since_aod_overpass"},
           "tropomi": {"collection": "COPERNICUS/S5P/OFFL/L3_NO2",
                       "value": ["tropomi_no2_mol_m2", "no2_blh_ratio"], "counter": "hours_since_no2_overpass"}}
GEOS_COLS = ["geos_cf_pm25_raw", "hours_since_geos_obs", "c_prior_scaled", "geos_cf_dt_1h", "geos_cf_dt_3h",
             "geos_cf_anom_24h", "c_prior_anchored"]


def sha256(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def manifest() -> dict:
    p = FZ / "MANIFEST.json"
    if sha256(p) != MANIFEST_SHA:
        raise SystemExit(f"V6-H manifest sha {sha256(p)} != {MANIFEST_SHA}")
    return json.loads(p.read_text())


def boosters():
    m5 = json.loads((F5 / "MANIFEST.json").read_text())
    for n, h in m5["boosters_sha256"].items():
        if sha256(F5 / n) != h:
            raise SystemExit(f"booster {n} does not match the V5 manifest")
    return [{q: lgb.Booster(model_file=str(F5 / f"booster_q{int(q * 100):02d}_seed{s}.txt")) for q in V.QUANTILES}
            for s in SEEDS]


# ---------- 1. GEOS-CF (M2) ----------
def geoscf_features(raw: pd.Series) -> pd.DataFrame:
    """training-identical GEOS-CF columns from an hourly UTC series (load_geos_cf_hourly, without the file read)."""
    from config import KANDY_GEOS_CF_RATIO
    s = raw.sort_index(); s = s[~s.index.duplicated()]
    idx = pd.date_range(s.index.min(), s.index.max(), freq="1h", tz="UTC")
    df = pd.DataFrame({"geos_cf_pm25_raw": s.reindex(idx)})
    obs = df.geos_cf_pm25_raw.notna()
    df["hours_since_geos_obs"] = (~obs).astype(int).groupby(obs.cumsum()).cumsum()
    df["geos_cf_pm25_raw"] = df.geos_cf_pm25_raw.ffill(limit=3)
    df["c_prior_scaled"] = df.geos_cf_pm25_raw * KANDY_GEOS_CF_RATIO
    df["geos_cf_dt_1h"] = df.geos_cf_pm25_raw.diff(1)
    df["geos_cf_dt_3h"] = df.geos_cf_pm25_raw.diff(3)
    df["geos_cf_anom_24h"] = df.geos_cf_pm25_raw - df.geos_cf_pm25_raw.rolling(24, min_periods=12).mean()
    return df.rename_axis("datetime_utc").reset_index()


def spliced_geoscf(v1: pd.Series, v2: pd.Series, bridge: dict | None = None) -> pd.Series:
    """v1 up to its last hour, bridged v2 after it (both hourly, UTC)."""
    bridge = bridge or BR.load_frozen(BRIDGE_SHA)
    cut = pd.Timestamp(bridge["v1"]["last_hour_utc"], tz="UTC")
    v1 = _utc(v1); v2 = _utc(v2)
    return pd.concat([v1[v1.index <= cut], BR.apply(v2[v2.index > cut], bridge)]).sort_index()


def _utc(s: pd.Series) -> pd.Series:
    s = s.copy(); idx = pd.DatetimeIndex(s.index)
    s.index = idx.tz_localize("UTC") if idx.tz is None else idx.tz_convert("UTC")
    return s


def read_geoscf_raw() -> tuple[pd.Series, pd.Series]:
    v1 = pd.concat([pd.read_csv(p) for p in sorted((REPO / "data/raw/geos_cf").glob("kandy_geos_cf_*.csv"))])
    v1 = pd.Series(v1.PM25_RH35_GCC.to_numpy(), index=pd.to_datetime(v1.datetime, utc=True))
    fs = sorted(V2_RAW.glob("kandy_geos_cf_v2_*.csv"))
    v2 = pd.concat([pd.read_csv(p) for p in fs]) if fs else pd.DataFrame({"datetime": [], "PM25_RH35": []})
    v2 = pd.Series(v2.PM25_RH35.to_numpy(float), index=pd.to_datetime(v2.datetime, utc=True))
    return v1[~v1.index.duplicated()], v2[~v2.index.duplicated()]


def replace_geoscf(G: pd.DataFrame, geo: pd.DataFrame) -> pd.DataFrame:
    """swap a grid's GEOS-CF block for `geo` (from geoscf_features) and recompute c_prior_anchored."""
    G = G.copy(); G["datetime_utc"] = pd.to_datetime(G.datetime_utc, utc=True)
    keep = [c for c in G.columns if c not in GEOS_COLS]
    out = G[keep].merge(geo, on="datetime_utc", how="left")
    out["c_prior_anchored"] = out.c_prior_scaled + out.b_FECT
    return out[[c for c in G.columns]]


def build_operational_grid(year: int, sensor_id: int = 12451) -> pd.DataFrame:
    """the training builder with the spliced/bridged GEOS-CF loader (M2)."""
    from src.stage1_satml.features import build_dataset_v3_hourly as B
    v1, v2 = read_geoscf_raw()
    geo = geoscf_features(spliced_geoscf(v1, v2))
    orig = B.load_geos_cf_hourly
    B.load_geos_cf_hourly = lambda: geo.copy()
    try:
        return B.build(dry_run=True, inference_grid={"year": year, "sensor_id": sensor_id})
    finally:
        B.load_geos_cf_hourly = orig


# ---------- 2. ended satellite streams (M3) ----------
def apply_satellite_rules(G: pd.DataFrame, ended: dict) -> pd.DataFrame:
    """ended = {"maiac": "YYYY-MM-DD" (last image date) or None, "tropomi": ...}."""
    G = G.copy(); t = pd.to_datetime(G.datetime_utc, utc=True)
    for k, last in ended.items():
        if last is None:
            continue
        cut = pd.Timestamp(last, tz="UTC").normalize() + pd.Timedelta(days=1)
        m = (t >= cut).to_numpy()
        for c in STREAMS[k]["value"] + [STREAMS[k]["counter"]]:
            G.loc[m, c] = np.nan
    return G


# ---------- 3. prediction ----------
def check_utc_years(G: pd.DataFrame):
    t = pd.to_datetime(G.datetime_utc, utc=True)
    yrs = sorted(t.dt.year.unique())
    for y in yrs:
        ty = t[t.dt.year == y]
        if ty.min() != pd.Timestamp(f"{y}-01-01", tz="UTC"):
            raise SystemExit(f"UTC year {y} does not start at 01-01 00:00 (m4: whole UTC years only)")
        full = len(pd.date_range(f"{y}-01-01", f"{y + 1}-01-01", freq="h", tz="UTC", inclusive="left"))
        if y != yrs[-1] and ty.nunique() != full:
            raise SystemExit(f"UTC year {y} is incomplete ({ty.nunique()} of {full} h); only the last year may be partial")


def seed_mean(G: pd.DataFrame, mods) -> pd.DataFrame:
    seeds = [pd.DataFrame(dict(zip(("lo", "mid", "hi"), V.predict(m, G)))) for m in mods]
    S = pd.DataFrame({c: np.mean([x[c].to_numpy() for x in seeds], axis=0) for c in ("lo", "mid", "hi")})
    S.insert(0, "t", pd.to_datetime(G.datetime_utc, utc=True).values)
    return S


def finish(S: pd.DataFrame, man: dict, hour_rule: bool) -> pd.DataFrame:
    import v6h_freeze as Z
    S = S.copy()
    if hour_rule:
        F = {int(h): float(v) for h, v in man["hour_factors_local_full"].items()}
        S = Z.apply_rule(S, F)
    S[["lo", "mid", "hi"]] *= man["level_constant_C8"]
    band = pd.to_datetime(S.t, utc=True).dt.tz_convert(V.TZ).dt.hour.map(V.BANDS).map(man["conformal_k"]).to_numpy()
    S["lo90"] = np.clip(S.mid - band * (S.mid - S.lo), 0, None)
    S["hi90"] = S.mid + band * (S.hi - S.mid)
    return S


def predict(G: pd.DataFrame, mods=None, man=None) -> tuple[pd.DataFrame, pd.DataFrame]:
    check_utc_years(G)
    man = man or manifest(); mods = mods or boosters()
    S = seed_mean(G, mods)
    return finish(S, man, True), finish(S, man, False)


def stored_grids() -> pd.DataFrame:
    yrs = range(2019, 2026)
    return pd.concat([pd.read_parquet(V.GRIDS / f"inference_grid_{y}_s12451.parquet") for y in yrs], ignore_index=True)


def max_diff(S: pd.DataFrame, R: pd.DataFrame) -> float:
    return max(float(np.abs(S[c].to_numpy() - R[c].to_numpy()).max()) for c in ("lo", "mid", "hi", "lo90", "hi90"))


def reference_check(mods=None, man=None) -> dict:
    man = man or manifest(); mods = mods or boosters()
    if sha256(REF_V6H) != man["reference_predictions"]["sha256"]:
        raise SystemExit("V6-H reference predictions do not match the manifest")
    s6, s5 = predict(stored_grids(), mods, man)
    out = {"v6h_max_abs_diff": max_diff(s6, pd.read_parquet(REF_V6H))}
    if REF_V5.exists():
        if sha256(REF_V5) != REF_V5_SHA:
            raise SystemExit("V5 reference predictions do not match the frozen sha")
        out["v5_max_abs_diff"] = max_diff(s5, pd.read_parquet(REF_V5))
    bad = [k for k, v in out.items() if not v < TOL]
    if bad or "v5_max_abs_diff" not in out:
        raise SystemExit(f"reference check failed: {out}")
    return out


def write_v5_reference():
    if REF_V5.exists():
        raise SystemExit(f"{REF_V5.name} exists: written once")
    man = manifest(); mods = boosters()
    s6, s5 = predict(stored_grids(), mods, man)
    d = max_diff(s6, pd.read_parquet(REF_V6H))
    if d >= TOL:
        raise SystemExit(f"V6-H reference not reproduced ({d}); V5 reference not written")
    t = REF_V5.with_name(REF_V5.name + ".tmp"); s5.to_parquet(t); os.replace(t, REF_V5)
    print("V5 reference sha256", sha256(REF_V5), "V6-H reproduction", d)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write-v5-reference", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--predict", nargs="+", help="grid parquets (built by build_operational_grid), whole UTC years")
    ap.add_argument("--ended", default="{}", help='JSON, e.g. {"maiac": "2027-03-14"} (last image dates)')
    ap.add_argument("--out", default=str(V.EXP / "prospective_2027_inputs"))
    a = ap.parse_args()
    if a.write_v5_reference:
        write_v5_reference(); return
    man, mods = manifest(), boosters()
    chk = reference_check(mods, man); print("reference check", chk)
    if not a.predict:
        return
    G = pd.concat([pd.read_parquet(p) for p in a.predict], ignore_index=True)
    ended = json.loads(a.ended)
    G = apply_satellite_rules(G, ended)
    s6, s5 = predict(G, mods, man)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    comp = pd.DataFrame({"t": pd.to_datetime(G.datetime_utc, utc=True).values,
                         "cams_pm25_raw": G.cams_pm25_raw.to_numpy(), "geos_cf_pm25_raw": G.geos_cf_pm25_raw.to_numpy()})
    for nm, df in (("v6h_hourly", s6), ("v5_hourly", s5), ("comparator_hourly", comp)):
        p = out / f"{nm}.parquet"; t = p.with_name(p.name + ".tmp"); df.to_parquet(t); os.replace(t, p)
    run = {"time": pd.Timestamp.now(tz="Asia/Colombo").isoformat(), "reference_check": chk, "ended": ended,
           "grids_sha256": {str(p): sha256(p) for p in a.predict}, "predictor_sha256": sha256(Path(__file__)),
           "bridge_sha256": sha256(BR.FROZEN_JSON),
           "outputs_sha256": {p.name: sha256(p) for p in out.glob("*.parquet")}}
    p = out / "run.json"; t = p.with_name(p.name + ".tmp"); t.write_text(json.dumps(run, indent=1)); os.replace(t, p)
    print(json.dumps(run, indent=1))


if __name__ == "__main__":
    main()
