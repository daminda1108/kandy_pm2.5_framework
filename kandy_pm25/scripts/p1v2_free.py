"""Paper 1 v2 free estimate, k = 0 (frozen plan §5.1, §5.4; Amendment 3 A1-A5, A7).

Arms:
    F0       raw CAMS NRT PM2.5, population-weighted over the urban centre (a driver column, passed through)
    F1       LightGBM, frozen hyper-parameters, monotone +1 on CAMS PM2.5 and its 3-day mean, L2 on the linear scale,
             5 seeds averaged, n_jobs = 1, deterministic
    F1log    the same on log(label) with Duan smearing per training set (A2)
    F1lin    ridge (alpha 1) on standardised features, training-median imputation (the pre-declared fallback)
    F*       chosen on D by the A2 rule (p1v2_meta.choose_fstar)

Training (R2, R3, A1):
    * discovery (D) networks only; a Cn row in training raises LeakError;
    * for a target city of network n: training cities are D cities of another network AND > RADIUS_KM from every
      city of n (§5.1; 100 and 600 km are sensitivities);
    * at most 10 cities per network, city weight 1 (rows weighted 1 / city row count);
    * time-blocked (A1): one fit per calendar quarter of target days, dropping every training row dated within that
      quarter +/- 14 days. `timeblock=False` is the standard-LONO sensitivity.

Guards (§5.1 coverage assertion, A3, A7):
    * require_covers: every frozen feature present, or declared in allow={col: reason};
    * no column on the inadmissible list or carrying a site/PM-derived name;
    * prediction refuses a NaN in a feature that had no NaN in training, and an unknown CAMS cycle.

The label (R13) is each training city's composite built with the scoring-truth rules over all its truth-eligible
sites; it is built upstream (p1v2_truth) and arrives here as the column `label`.
"""
from __future__ import annotations

import dataclasses
import hashlib
from typing import Optional, Sequence

import numpy as np
import pandas as pd

RADIUS_KM = 300.0
MAX_CITIES_PER_NET = 10
TB_BUFFER_DAYS = 14
N_SEEDS = 5
SEED0 = 20261218
LGB_PARAMS = dict(n_estimators=500, learning_rate=0.03, num_leaves=15, min_child_samples=200,
                  colsample_bytree=0.8, subsample=0.8, subsample_freq=1, objective="regression",
                  n_jobs=1, deterministic=True, force_col_wise=True, verbose=-1)
MONOTONE_UP = ("cams_pm25", "cams_pm25_3d")

# Frozen F1 feature list (§5.1 table). Canonical column names; the driver builders must emit exactly these.
FEATURES = (
    # CAMS, population-weighted UC, local day
    "cams_pm25", "cams_pm25_max", "cams_pm25_3d", "cams_pm25_r30", "cams_pm10",
    "cams_aod", "cams_aod_dust", "cams_aod_om", "cams_aod_bc", "cams_aod_su",
    "cams_cycle",
    # ERA5, population-weighted
    "era5_blh_mean", "era5_blh_min_night", "era5_t2m", "era5_rh", "era5_ws10", "era5_u10", "era5_v10",
    "era5_tp", "era5_ssrd", "era5_msl", "era5_dt2m_24h",
    # fire
    "gfas_pm25_100km_d0", "gfas_pm25_100km_d1", "gfas_pm25_300km_d0", "gfas_pm25_300km_d1",
    "gfas_version",
    # calendar
    "doy_sin", "doy_cos", "dow", "weekend", "holiday", "fireworks",
    # emissions (static)
    "edgar_pm25_density", "edgar_share_rco", "edgar_share_tro", "edgar_share_ene", "edgar_share_ind",
    "edgar_share_awb", "edgar_local_share",
    # form (static)
    "uc_log_pop", "uc_area", "uc_built_share", "uc_built_per_inhab", "uc_polycentric", "pop_25km", "vnl_popw",
    "road_density_major",
    # geography (static)
    "relief_p95_p5", "closure", "dist_coast", "abs_lat", "koppen_main",
    # economy (static)
    "wb_income", "gdp_pc_ppp",
)
OPTIONAL = {"cams_aod_ni": "nitrate AOD550 (GEE var98-0-210-250; confirmed 2026-12-23)",
            "cams_aod_am": "ammonium AOD550 (GEE var98-0-210-251; confirmed 2026-12-23)"}
INADMISSIBLE_TOKENS = ("acag", "ghap", "vandonkelaar", "vand", "cams_regional", "cams_ensemble", "maiac", "geoscf",
                       "n_stations", "station", "site_", "pm25_obs", "label", "truth", "sensor", "monitor")
# A3: frozen CAMS cycle table (dates verified in the plan header; 50R1 starts 2026-05-12)
CAMS_CYCLES = (("48R1", None, "2024-11-11", 0), ("49R1", "2024-11-12", "2026-05-11", 1),
               ("50R1", "2026-05-12", None, 2))
# Amendment 4: the ADS fire archive changes version (MODIS -> MODIS + VIIRS) inside the scoring window
GFAS_VERSIONS = (("1.2", None, "2025-12-31", 0), ("1.4.2", "2026-01-01", None, 1))
# Amendment 4: false Aqua fire detections, "high latitudes over the eastern Arctic" (ADS notice; no box given). Read as
# north of the Arctic Circle, eastern hemisphere.
GFAS_BLANK = dict(days=("2024-08-09", "2024-08-14"), lat_min=66.5, lon=(0.0, 180.0))

# Found 2026-12-27: every CAMS run from 2024-02-17 00 UTC to 2024-02-23 12 UTC is all but free of particles worldwide (median
# city PM2.5 13.8 -> 0.9 -> 9.2 ug/m3 at the edges; AOD 0.14 -> 0.01 -> 0.17); GEOS-CF, MERRA-2 and MAIAC show no such fall.
# Valid times [from, to) are missing, not low.
CAMS_BLANK = ("2024-02-17 00:00", "2024-02-24 00:00")


class LeakError(AssertionError):
    pass


def cams_cycle(dates: pd.Series, freeze_at: Optional[str] = None) -> np.ndarray:
    """Cycle code per date from the frozen table. freeze_at='49R1' maps every later date to 49R1 (2027 rule, A4)."""
    out = _version_code(dates, CAMS_CYCLES)
    if freeze_at is not None:
        cap = [c for n, _, _, c in CAMS_CYCLES if n == freeze_at][0]
        out = np.minimum(out, cap)
    return out


def gfas_version(dates: pd.Series) -> np.ndarray:
    """Fire-archive version code per date. No freeze for 2027: version 1.4.2 is already in the training window."""
    return _version_code(dates, GFAS_VERSIONS)


def gfas_blank(flux: np.ndarray, day, lat: np.ndarray, lon: np.ndarray) -> np.ndarray:
    """One day's fire flux (lat x lon) with the known false detections set to NaN. Sum a city's circle with np.sum, not
    np.nansum, so that a circle touching a blanked cell is missing rather than too low."""
    lo, hi = (pd.Timestamp(x) for x in GFAS_BLANK["days"])
    if not lo <= pd.Timestamp(day).normalize() <= hi:
        return flux
    lon = (np.asarray(lon) + 180.0) % 360.0 - 180.0
    bad = np.outer(np.asarray(lat) >= GFAS_BLANK["lat_min"], (lon >= GFAS_BLANK["lon"][0]) & (lon <= GFAS_BLANK["lon"][1]))
    return np.where(bad, np.nan, flux)


def _version_code(dates, table) -> np.ndarray:
    d = pd.to_datetime(pd.Series(dates)).dt.normalize()
    out = np.full(len(d), -1)
    for name, lo, hi, code in table:
        m = np.ones(len(d), bool)
        if lo is not None:
            m &= (d >= pd.Timestamp(lo)).to_numpy()
        if hi is not None:
            m &= (d <= pd.Timestamp(hi)).to_numpy()
        out[m] = code
    if (out < 0).any():
        raise ValueError("date outside the frozen version table")
    return out


def haversine_km(lat1, lon1, lat2, lon2):
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dl = np.radians(np.asarray(lon2) - np.asarray(lon1))
    a = np.sin((p2 - p1) / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return 2 * 6371.0088 * np.arcsin(np.sqrt(a))


# ------------------------------------------------------------------------------------------------ guards
def require_covers(cols: Sequence[str], allow: Optional[dict] = None, features: Sequence[str] = FEATURES):
    """Every frozen feature present, or declared absent with a reason. Returns the feature list to use."""
    allow = dict(allow or {})
    missing = [f for f in features if f not in cols and f not in allow]
    if missing:
        raise LeakError(f"frozen features missing without allow= reason: {missing}")
    for f in allow:
        if not isinstance(allow[f], str) or not allow[f].strip():
            raise LeakError(f"allow[{f!r}] needs a reason")
    return [f for f in features if f in cols] + [f for f in OPTIONAL if f in cols]


def assert_admissible(feats: Sequence[str]):
    bad = [f for f in feats if any(tok in f.lower() for tok in INADMISSIBLE_TOKENS)]
    if bad:
        raise LeakError(f"inadmissible (site- or PM-derived, or a non-free product) feature(s): {bad}")


def assert_prediction_coverage(Xtr: pd.DataFrame, Xte: pd.DataFrame):
    for c in Xte.columns:
        if Xtr[c].notna().all() and Xte[c].isna().any():
            raise LeakError(f"feature {c} is NaN at prediction time but was complete in training (A3)")
    if "cams_cycle" in Xte and not set(np.unique(Xte["cams_cycle"].dropna())) <= {c for *_, c in CAMS_CYCLES}:
        raise LeakError("unknown CAMS cycle code at prediction time")
    if "gfas_version" in Xte and not set(np.unique(Xte["gfas_version"].dropna())) <= {c for *_, c in GFAS_VERSIONS}:
        raise LeakError("unknown fire-archive version code at prediction time")


# ------------------------------------------------------------------------------------------------ training sets
@dataclasses.dataclass
class CityMeta:
    """One row per city: city, network, lat, lon, is_d (discovery), is_cn (confirmation)."""
    table: pd.DataFrame

    def __post_init__(self):
        t = self.table
        need = {"city", "network", "lat", "lon", "is_d", "is_cn"}
        if not need <= set(t.columns):
            raise ValueError(f"CityMeta needs {need}")
        if (t.is_d & t.is_cn).any():
            raise LeakError("a city is in both D and Cn")
        if t.city.duplicated().any():
            raise ValueError("duplicate city ids")

    def training_cities(self, target_network: str, radius_km: float = RADIUS_KM, seed: int = SEED0) -> list:
        t = self.table
        tgt = t[t.network == target_network]
        if tgt.empty:
            raise ValueError(f"unknown network {target_network}")
        cand = t[t.is_d & (t.network != target_network)].copy()
        if len(cand):
            d = haversine_km(cand.lat.to_numpy()[:, None], cand.lon.to_numpy()[:, None],
                             tgt.lat.to_numpy()[None], tgt.lon.to_numpy()[None])
            cand = cand[(d > radius_km).all(1)]
        out = []
        for net, g in cand.groupby("network", sort=True):
            ids = sorted(g.city)
            if len(ids) > MAX_CITIES_PER_NET:
                rng = np.random.default_rng([seed, int(hashlib.sha256(net.encode()).hexdigest()[:8], 16)])
                ids = sorted(rng.choice(ids, MAX_CITIES_PER_NET, replace=False))
            out += list(ids)
        return out

    def check_training(self, train_cities: Sequence[str], target_network: str, radius_km: float = RADIUS_KM):
        """InfoSet-style guard on a training set (§12.5)."""
        t = self.table.set_index("city")
        tr = t.loc[list(train_cities)]
        if tr.is_cn.any():
            raise LeakError("a Cn city is in F1/lambda training")
        if (tr.network == target_network).any():
            raise LeakError("a target-network city is in training")
        tgt = t[t.network == target_network]
        d = haversine_km(tr.lat.to_numpy()[:, None], tr.lon.to_numpy()[:, None],
                         tgt.lat.to_numpy()[None], tgt.lon.to_numpy()[None])
        if (d <= radius_km).any():
            raise LeakError(f"a training city lies within {radius_km} km of the target network")


# ------------------------------------------------------------------------------------------------ fits
def _weights(city: pd.Series) -> np.ndarray:
    n = city.map(city.value_counts())
    return (1.0 / n).to_numpy()


def fit_predict(train: pd.DataFrame, target: pd.DataFrame, feats: Sequence[str], kind: str = "F1",
                n_seeds: int = N_SEEDS, seed0: int = SEED0) -> np.ndarray:
    """One training set -> predictions for `target` rows. kind in {F1, F1log, F1lin}."""
    Xtr, Xte = train[list(feats)], target[list(feats)]
    assert_prediction_coverage(Xtr, Xte)
    y = train["label"].to_numpy(float)
    w = _weights(train["city"])
    if kind == "F1lin":
        from sklearn.linear_model import Ridge
        med = Xtr.median()
        A, Bm = Xtr.fillna(med), Xte.fillna(med)
        mu, sd = A.mean(), A.std().replace(0, 1.0)
        m = Ridge(alpha=1.0).fit((A - mu) / sd, y, sample_weight=w)
        return m.predict((Bm - mu) / sd)
    import lightgbm as lgb
    mono = [1 if f in MONOTONE_UP else 0 for f in feats]
    yt = np.log(np.maximum(y, 1.0)) if kind == "F1log" else y
    preds = []
    for s in range(n_seeds):
        m = lgb.LGBMRegressor(**LGB_PARAMS, random_state=seed0 + s, monotone_constraints=mono)
        m.fit(Xtr, yt, sample_weight=w)
        p = m.predict(Xte)
        if kind == "F1log":
            smear = np.average(np.exp(yt - m.predict(Xtr)), weights=w)      # Duan, per training set
            p = np.exp(p) * smear
        preds.append(p)
    return np.mean(preds, 0)


def free_estimates(frame: pd.DataFrame, meta: CityMeta, target_cities: Sequence[str], allow: Optional[dict] = None,
                   kinds: Sequence[str] = ("F1", "F1log", "F1lin"), radius_km: float = RADIUS_KM,
                   timeblock: bool = True, n_seeds: int = N_SEEDS) -> pd.DataFrame:
    """F0 and the trained free estimates for every row of `target_cities`.

    frame: one row per (city, date) with `city`, `date` (local day), `label` (NaN where no valid truth day) and the
    feature columns. Training rows with a NaN label are dropped; labels of target rows are never read.
    Returns (city, date, F0, F1, F1log, F1lin) and an attribute 'fits' with the hash of each training set.
    """
    feats = require_covers(list(frame.columns), allow)
    assert_admissible(feats)
    if "cams_pm25" not in frame:
        raise LeakError("F0 needs cams_pm25")
    tmeta = meta.table.set_index("city")
    out, fits = [], []
    for net in sorted(tmeta.loc[list(target_cities), "network"].unique()):
        tcities = [c for c in target_cities if tmeta.loc[c, "network"] == net]
        train_c = meta.training_cities(net, radius_km)
        meta.check_training(train_c, net, radius_km)
        train = frame[frame.city.isin(train_c) & frame.label.notna()]
        target = frame[frame.city.isin(tcities)].copy()
        target["F0"] = target["cams_pm25"].to_numpy()
        quarters = pd.PeriodIndex(pd.to_datetime(target.date), freq="Q") if timeblock else None
        for kind in kinds:
            pred = np.full(len(target), np.nan)
            groups = sorted(set(quarters)) if timeblock else [None]
            for Q in groups:
                if Q is None:
                    trq, msk = train, np.ones(len(target), bool)
                else:
                    lo = Q.start_time - pd.Timedelta(days=TB_BUFFER_DAYS)
                    hi = Q.end_time + pd.Timedelta(days=TB_BUFFER_DAYS)
                    dtr = pd.to_datetime(train.date)
                    trq = train[(dtr < lo) | (dtr > hi)]
                    msk = (quarters == Q)
                pred[msk] = fit_predict(trq, target[msk], feats, kind, n_seeds=n_seeds)
                fits.append(dict(network=net, kind=kind, quarter=str(Q), n_train=len(trq),
                                 train_hash=hashlib.sha256(",".join(sorted(trq.city.unique())).encode()
                                                           + str(len(trq)).encode()).hexdigest()[:16]))
            target[kind] = pred
        out.append(target[["city", "date", "F0", *kinds]])
    res = pd.concat(out, ignore_index=True)
    res.attrs["fits"] = pd.DataFrame(fits)
    res.attrs["features"] = feats
    res.attrs["allow"] = dict(allow or {})
    return res
