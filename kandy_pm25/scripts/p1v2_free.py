"""Paper 1 v2 free estimate, k = 0 (frozen plan §5.1, §5.4; Amendment 3 A1-A5, A7).

Arms:
    F0       raw CAMS NRT PM2.5, population-weighted over the urban centre (a driver column, passed through)
    F1       LightGBM, frozen hyper-parameters, monotone +1 on CAMS PM2.5 and its 3-day mean, L2 on the linear scale,
             5 seeds averaged, n_jobs = 1, deterministic
    F1log    the same on log(label) with Duan smearing per training set (A2)
    F1lin    ridge (alpha 1) on standardised features, training-median imputation (the pre-declared fallback)
    others   the sensitivity arms of Amendment 10 M4 (VARIANTS): exclusion radius, region, no time block, extra inputs, F0c
    F*       chosen on D by the A2 rule (p1v2_spec.choose_fstar)

Training (R2, R3, A1):
    * discovery (D) networks only; a Cn row in training raises LeakError;
    * for a target city of network n: training cities are D cities of another network AND > RADIUS_KM from every
      city of n (§5.1; 100 and 600 km are sensitivities);
    * at most 10 cities per network, drawn among those that have a label; city weight 1 (rows weighted 1 / city row count);
    * time-blocked (A1): one fit per calendar quarter of target days, dropping every training row dated within that
      quarter +/- 14 days. `timeblock=False` is the standard-LONO sensitivity.

Guards (§5.1 coverage assertion, A3, A7):
    * require_covers: every frozen feature present, or declared in allow={col: reason};
    * no column on the inadmissible list or carrying a site/PM-derived name;
    * check_by_value: no feature follows the label like a copy of it, whatever its name;
    * prediction refuses a NaN in a feature that had no NaN in training, and an unknown CAMS cycle.

Every fitted model is kept (Model.text) and hashed, with the hash of its training table and of the settings. A model fitted
without the time block ('all') is what the 2027 year uses: apply_models.

The label (R13) is each training city's composite built with the scoring-truth rules over all its truth-eligible
sites; it is built upstream (p1v2_truth) and arrives here as the column `label`.
"""
from __future__ import annotations

import dataclasses
import hashlib
import json
from typing import Optional, Sequence

import numpy as np
import pandas as pd

RADIUS_KM = 300.0
MAX_CITIES_PER_NET = 10
TB_BUFFER_DAYS = 14
SEEDS = (1, 2, 3, 4, 5)            # spec free_estimate.lightgbm.seeds
N_SEEDS = len(SEEDS)
SEED0 = 20261218                   # draws the 10 training cities of a large network
COPY_R = 0.95                      # check_by_value: a rank correlation this high with the label is a copy, not a predictor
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
# arm -> how it departs from F1. `extra` columns are inadmissible for F* and allowed only in the arm named here.
VARIANTS = {
    "F1": {}, "F1log": {"kind": "F1log"}, "F1lin": {"kind": "F1lin"},
    "F1r100": {"radius": 100.0}, "F1r600": {"radius": 600.0}, "F1region": {"region": True}, "F1std": {"timeblock": False},
    "F1acag": {"extra": ("acag_pm25_2019_2023",)}, "F1plus": {"extra": ("maiac_aod", "geoscf_pm25")},
}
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


def check_by_value(frame: pd.DataFrame, feats: Sequence[str], limit: float = COPY_R, max_cities: int = 40) -> None:
    """Refuses a feature whose days rank like the label's (same day, or one day off) in the median city."""
    d = frame[frame.label.notna()]
    cities = sorted(d.city.unique())[:max_cities]
    r = {f: [] for f in feats}
    for c in cities:
        g = d[d.city == c].sort_values("date") if "date" in d else d[d.city == c]
        X = g[list(feats)].select_dtypes("number").rank()
        for lag in (-1, 0, 1):
            with np.errstate(all="ignore"):
                z = X.corrwith(g.label.shift(lag).rank()).abs()
            for f, v in z.items():
                r[f].append((lag, v))
    bad = {}
    for f, v in r.items():
        for lag in (-1, 0, 1):
            x = [b for a, b in v if a == lag and np.isfinite(b)]
            if x and np.median(x) > limit:
                bad[f] = round(float(np.median(x)), 3)
    if bad:
        raise LeakError(f"feature(s) that copy the label: {bad}")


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

    def zone(self, target_network: str, radius_km: float = RADIUS_KM, region: bool = False) -> list:
        """Discovery cities of other networks, farther than radius_km from every city of the target network. region=True also
        leaves out every city of the target's own UN M49 subregions (column `subregion`)."""
        t = self.table
        tgt = t[t.network == target_network]
        if tgt.empty:
            raise ValueError(f"unknown network {target_network}")
        cand = t[t.is_d & (t.network != target_network)]
        if region:
            if "subregion" not in t or t.subregion.isna().any():
                raise ValueError("the region arm needs the subregion of every city")
            cand = cand[~cand.subregion.isin(tgt.subregion)]
        if len(cand):
            d = haversine_km(cand.lat.to_numpy()[:, None], cand.lon.to_numpy()[:, None],
                             tgt.lat.to_numpy()[None], tgt.lon.to_numpy()[None])
            cand = cand[(d > radius_km).all(1)]
        return sorted(cand.city)

    def training_cities(self, target_network: str, radius_km: float = RADIUS_KM, seed: int = SEED0, labelled=None,
                        region: bool = False) -> list:
        cand = self.table[self.table.city.isin(self.zone(target_network, radius_km, region))]
        if labelled is not None:
            cand = cand[cand.city.isin(labelled)]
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
        if (~tr.is_d).any():
            raise LeakError("a city outside discovery is in F1/lambda training")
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


@dataclasses.dataclass
class Model:
    """One fitted free estimate as plain text, so that what is saved is what predicts."""
    kind: str
    feats: list
    seeds: list
    boosters: list = dataclasses.field(default_factory=list)
    smear: list = dataclasses.field(default_factory=list)
    ridge: dict = dataclasses.field(default_factory=dict)

    def text(self) -> str:
        return json.dumps(dataclasses.asdict(self), sort_keys=True)

    @staticmethod
    def load(s: str) -> "Model":
        return Model(**json.loads(s))

    def sha(self) -> str:
        return hashlib.sha256(self.text().encode()).hexdigest()

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        X = X[self.feats]
        if self.kind == "F1lin":
            r = self.ridge
            Z = (X.astype(float).fillna(dict(zip(self.feats, r["median"]))).to_numpy() - np.array(r["mean"])) / np.array(r["sd"])
            return Z @ np.array(r["coef"]) + r["intercept"]
        import lightgbm as lgb
        p = [lgb.Booster(model_str=b).predict(X.to_numpy(float), num_threads=1) for b in self.boosters]
        if self.kind == "F1log":
            p = [np.exp(a) * s for a, s in zip(p, self.smear)]
        return np.mean(p, 0)


def fit(train: pd.DataFrame, feats: Sequence[str], kind: str = "F1", seeds: Sequence[int] = SEEDS) -> Model:
    feats = list(feats)
    if "date" in train and train.duplicated(["city", "date"]).any():
        raise LeakError("a city-day is in the training table twice")
    X, y, w = train[feats], train["label"].to_numpy(float), _weights(train["city"])
    if kind == "F1lin":
        from sklearn.linear_model import Ridge
        med = X.median()
        A = X.astype(float).fillna(med)
        mu, sd = A.mean(), A.std().replace(0, 1.0)
        m = Ridge(alpha=1.0).fit(((A - mu) / sd).to_numpy(), y, sample_weight=w)
        return Model(kind, feats, [], ridge=dict(median=med.tolist(), mean=mu.tolist(), sd=sd.tolist(), coef=m.coef_.tolist(),
                                                 intercept=float(m.intercept_)))
    import lightgbm as lgb
    mono = [1 if f in MONOTONE_UP else 0 for f in feats]
    yt = np.log(np.maximum(y, 1.0)) if kind == "F1log" else y
    M = Model(kind, feats, [int(s) for s in seeds])
    for s in seeds:
        m = lgb.LGBMRegressor(**LGB_PARAMS, random_state=int(s), monotone_constraints=mono)
        m.fit(X.to_numpy(float), yt, sample_weight=w)
        b = m.booster_.model_to_string()
        M.boosters.append(b)
        if kind == "F1log":
            p = lgb.Booster(model_str=b).predict(X.to_numpy(float), num_threads=1)
            M.smear.append(float(np.average(np.exp(yt - p), weights=w)))              # Duan, per training set
    return M


def fit_predict(train: pd.DataFrame, target: pd.DataFrame, feats: Sequence[str], kind: str = "F1",
                n_seeds: int = N_SEEDS) -> np.ndarray:
    """One training set -> predictions for `target` rows. kind in {F1, F1log, F1lin}."""
    assert_prediction_coverage(train[list(feats)], target[list(feats)])
    return fit(train, feats, kind, SEEDS[:n_seeds]).predict(target)


def settings_sha() -> str:
    s = dict(params=LGB_PARAMS, monotone=MONOTONE_UP, buffer=TB_BUFFER_DAYS, cap=MAX_CITIES_PER_NET, seed0=SEED0, variants=VARIANTS)
    return hashlib.sha256(json.dumps(s, sort_keys=True).encode()).hexdigest()


def table_sha(d: pd.DataFrame) -> str:
    """Hash of the content of a table, whatever its row order."""
    d = d.sort_values(["city", "date"], ignore_index=True)
    h = hashlib.sha256(",".join(d.columns).encode())
    h.update(pd.util.hash_pandas_object(d, index=False).to_numpy().tobytes())
    return h.hexdigest()


def free_estimates(frame: pd.DataFrame, meta: CityMeta, target_cities: Sequence[str], allow: Optional[dict] = None,
                   kinds: Sequence[str] = ("F1", "F1log", "F1lin"), n_seeds: int = N_SEEDS, final: bool = False,
                   radius_km: float = RADIUS_KM, timeblock: bool = True) -> pd.DataFrame:
    """F0 and the trained free estimates for every row of `target_cities`.

    frame: one row per (city, date) with `city`, `date` (local day), `label` (NaN where no valid truth day) and the
    feature columns. Training rows with a NaN label are dropped; labels of target rows are never read.
    kinds: names in VARIANTS. final=True also fits each arm once without the time block, for the 2027 year.
    Returns (city, date, F0, [F0c,] kinds...) with attributes 'fits' (one row per use of a model: its hash, the hash of its
    training table and of the settings) and 'models' ({hash: Model}).
    """
    if frame.duplicated(["city", "date"]).any():
        raise LeakError("a city-day is in the table twice")
    base = require_covers(list(frame.columns), allow)
    assert_admissible(base)
    if "cams_pm25" not in frame:
        raise LeakError("F0 needs cams_pm25")
    extra = {k: list(VARIANTS[k].get("extra", ())) for k in kinds}
    lost = {k: [c for c in v if c not in frame] for k, v in extra.items() if any(c not in frame for c in v)}
    if lost:
        raise LeakError(f"arms without their extra inputs: {lost}")
    check_by_value(frame, base)
    frame = frame.assign(date=pd.to_datetime(frame.date))
    has = frame.label.notna()
    labelled = set(frame.city[has])
    tmeta = meta.table.set_index("city")
    out, fits, models, done, S = [], [], {}, {}, settings_sha()

    def use(train, feats, kind, key):
        """The same training table is fitted once, whichever network asks for it."""
        if key not in done:
            m = fit(train, feats, kind, SEEDS[:n_seeds])
            done[key] = (m.sha(), table_sha(train[["city", "date", "label", *feats]]))
            models[done[key][0]] = m
        return done[key]

    for net in sorted(tmeta.loc[list(target_cities), "network"].unique()):
        tcities = [c for c in target_cities if tmeta.loc[c, "network"] == net]
        target = frame[frame.city.isin(tcities)].copy()
        target["F0"] = target["cams_pm25"].to_numpy()
        cols = ["F0"]
        if "cams_pm25_centroid" in frame:
            target["F0c"] = target["cams_pm25_centroid"].to_numpy()
            cols.append("F0c")
        for name in kinds:
            v = VARIANTS[name]
            kind, rad = v.get("kind", "F1"), v.get("radius", radius_km)
            feats = base + extra[name]
            train_c = meta.training_cities(net, rad, labelled=labelled, region=v.get("region", False))
            if not train_c:
                raise LeakError(f"{net}: no training city left for {name}")
            meta.check_training(train_c, net, rad)
            train = frame[frame.city.isin(train_c) & has]
            block = v.get("timeblock", timeblock)
            quarters = pd.PeriodIndex(target.date, freq="Q") if block else None
            pred = np.full(len(target), np.nan)
            for Q in (sorted(set(quarters)) if block else ["all"]) + (["all"] if final and block else []):
                if isinstance(Q, str):
                    trq, msk = train, np.ones(len(target), bool)
                else:
                    trq, msk = outside_quarter(train, Q), quarters == Q
                sha, data = use(trq, feats, kind, (tuple(train_c), str(Q), kind, tuple(feats)))
                assert_prediction_coverage(trq[feats], target.loc[msk, feats])
                if not (isinstance(Q, str) and block):
                    pred[msk] = models[sha].predict(target[msk])
                fits.append(dict(network=net, arm=name, quarter=str(Q), n_train=len(trq), n_cities=len(train_c), model_sha=sha,
                                 data_sha=data, settings_sha=S, last_day=str(trq.date.max().date())))
            target[name] = pred
            cols.append(name)
        out.append(target[["city", "date", *cols]])
    res = pd.concat(out, ignore_index=True)
    res.attrs.update(fits=pd.DataFrame(fits), models=models, features=base, allow=dict(allow or {}))
    return res


def outside_quarter(train: pd.DataFrame, Q: pd.Period) -> pd.DataFrame:
    """A1: training rows more than TB_BUFFER_DAYS away from the target quarter."""
    lo, hi = Q.start_time - pd.Timedelta(days=TB_BUFFER_DAYS), Q.end_time + pd.Timedelta(days=TB_BUFFER_DAYS)
    d = pd.to_datetime(train.date)
    return train[(d < lo) | (d > hi)]


def apply_models(frame: pd.DataFrame, fits: pd.DataFrame, models: dict, meta: CityMeta, target_cities: Sequence[str],
                 train_reference: Optional[pd.DataFrame] = None) -> pd.DataFrame:
    """The 2027 year: saved models fitted without the time block, applied to new days. Nothing is fitted."""
    tmeta, out = meta.table.set_index("city"), []
    for net in sorted(tmeta.loc[list(target_cities), "network"].unique()):
        t = frame[frame.city.isin([c for c in target_cities if tmeta.loc[c, "network"] == net])].copy()
        t["F0"], cols = t["cams_pm25"].to_numpy(), ["F0"]
        for r in fits[(fits.network == net) & (fits.quarter == "all")].itertuples():
            m = models[r.model_sha]
            if m.sha() != r.model_sha:
                raise LeakError(f"{net} {r.arm}: the saved model is not the one that was registered")
            if (pd.to_datetime(t.date) <= pd.Timestamp(r.last_day)).any():
                raise LeakError(f"{net}: a day to predict is not after the training days")
            if train_reference is not None:
                assert_prediction_coverage(train_reference[m.feats], t[m.feats])
            t[r.arm] = m.predict(t)
            cols.append(r.arm)
        if len(cols) == 1:
            raise LeakError(f"{net}: no saved model")
        out.append(t[["city", "date", *cols]])
    return pd.concat(out, ignore_index=True)


def save_models(models: dict, folder) -> None:
    from pathlib import Path
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for sha, m in models.items():
        (folder / f"{sha}.json").write_bytes(m.text().encode())


def load_models(folder, shas) -> dict:
    from pathlib import Path
    out = {}
    for s in sorted(set(shas)):
        m = Model.load((Path(folder) / f"{s}.json").read_bytes().decode())
        if m.sha() != s:
            raise LeakError(f"model file {s[:12]} was changed after it was saved")
        out[s] = m
    return out
