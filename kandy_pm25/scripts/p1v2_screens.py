"""p1v2_screens.py -- quality rules of plan 11.2 that need more than one station or a station's metadata (Amendment 10, M3).

  station_class()   official station type of the Japanese and Korean sites, which OpenAQ does not carry
  relative_high()   an hour above max(500, 20 x the station's median) is removed unless >= 2 other stations of the city are
                    above 5 x their own median in the same hour
  malfunction()     a station that agrees neither with the other stations nor with the city's CAMS series
  steps()           a station whose ratio to the others shifts by more than a factor of 2 and stays there
  break_segments()  documented changes of one station (method, move of more than 100 m) as numbered periods

Every function takes tables in memory, except station_class, which reads the two official lists.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd

RAW = Path(__file__).resolve().parents[1] / "data" / "processed" / "p1v2" / "raw"
JP_TOL_M = 50.0
JP_CLASS = {"一般局": "background", "自排局": "traffic"}
KR_CLASS = {"roadside": "traffic", "port": "industrial", "urban": "background", "suburban": "background",
            "national_background": "background"}
KR_PROVIDER, JP_PROVIDER = "Korea Air Ministry of Environment", "Ministry of the Environment Air"
HIGH_ABS, HIGH_REL, OTHER_REL, OTHER_N = 500.0, 20.0, 5.0, 2
R_OTHERS, R_CAMS, R_DAYS = 0.3, 0.2, 60
STEP, STEP_DAYS, STEP_MONTHS, STEP_OTHERS = math.log(2), 10, 3, 2
MOVE_M = 100.0
TWIN_KM = 0.1                    # two records of one place are not "other" stations of each other


# ── station types ─────────────────────────────────────────────────────────────────────────────
def japan_list() -> pd.DataFrame:
    fs = sorted((RAW / "japan_sites").glob("kyoku_*.csv"))
    if not fs:
        raise FileNotFoundError("the Japanese station lists are missing (raw/japan_sites)")
    d = pd.concat([pd.read_csv(f, usecols=["緯度", "経度", "測定局種別"]) for f in fs]).drop_duplicates()
    d.columns = ["lat", "lon", "type"]
    return d.dropna().assign(cls=lambda x: x.type.map(JP_CLASS))


def korea_list() -> pd.Series:
    d = pd.read_csv(RAW / "korea_sites" / "stations.csv")
    if not set(d.site_class) <= set(KR_CLASS):
        raise ValueError(f"unknown Korean station types {set(d.site_class) - set(KR_CLASS)}")
    d = d.assign(key=_bare(d["name"]), cls=d.site_class.map(KR_CLASS))
    one = d.groupby("key").cls.nunique() == 1                              # a name used for two types says nothing
    return d[d.key.map(one)].drop_duplicates("key").set_index("key").cls


def _bare(s: pd.Series) -> pd.Series:
    return s.astype(str).str.replace(r"\s+", "", regex=True)


def station_class(S: pd.DataFrame, japan: pd.DataFrame | None = None, korea: pd.Series | None = None) -> pd.Series:
    """S: provider, name, lat, lon -> traffic / industrial / background, or NaN where the official list has no match."""
    out = pd.Series(np.nan, index=S.index, dtype=object)
    p = S.provider.astype(str)
    j, k = p.str.startswith(JP_PROVIDER), p == KR_PROVIDER
    if j.any():
        J = (japan_list() if japan is None else japan).reset_index(drop=True)
        for i, la, lo in zip(S.index[j], S.lat[j], S.lon[j]):
            d = np.hypot((J.lat - la) * 111320, (J.lon - lo) * 111320 * math.cos(math.radians(la)))
            if d.min() <= JP_TOL_M:
                out[i] = J.cls[d.idxmin()]
    if k.any():
        out[k] = _bare(S["name"][k]).map(korea_list() if korea is None else korea)
    return out


# ── one hour far above everything ─────────────────────────────────────────────────────────────
def relative_high(h: pd.DataFrame, medians: pd.Series | None = None) -> np.ndarray:
    """h: site_id, hour (UTC hour, any type), value; one city. True for the hours to remove. medians: per station, if they
    were taken over a longer record than h."""
    v = h.value.to_numpy(float)
    m = (h.groupby("site_id").value.median() if medians is None else medians).reindex(h.site_id).to_numpy(float)
    with np.errstate(invalid="ignore"):
        bad = v > np.maximum(HIGH_ABS, HIGH_REL * m)
        up = v > OTHER_REL * m
    if not bad.any():
        return bad
    n = pd.Series(np.where(up, h.site_id.to_numpy(), None)).groupby(h.hour.to_numpy()).nunique()     # the site itself is one
    return bad & (h.hour.map(n).to_numpy() - 1 < OTHER_N)


# ── screens on daily values ───────────────────────────────────────────────────────────────────
def _log_matrix(daily: pd.DataFrame, ids: list) -> pd.DataFrame:
    d = daily[daily.complete.astype(bool) & daily.site_id.isin(ids)]
    X = d.pivot_table(index="date", columns="site_id", values="pm25").reindex(columns=ids).sort_index()
    X.index = pd.DatetimeIndex(X.index)
    return np.log(X.clip(lower=1.0))


def malfunction(daily: pd.DataFrame, ids: list, D: np.ndarray, cams: pd.Series | None) -> pd.DataFrame:
    """One city. ids and D: stations and their distances (km). cams: daily CAMS PM2.5 of the city by date; None = not known,
    then nothing is dropped. Per station: r_others (median over the others), r_cams, drop."""
    X = _log_matrix(daily, ids)
    R = X.corr(min_periods=R_DAYS).to_numpy()
    R = np.where(np.asarray(D) < TWIN_KM, np.nan, R)
    ro = np.array([np.nanmedian(r) if np.isfinite(r).any() else np.nan for r in R])
    rc = np.full(len(ids), np.nan)
    if cams is not None:
        c = np.log(cams.clip(lower=1.0)).reindex(X.index)
        rc = X.corrwith(c).where((X.notna() & c.notna().to_numpy()[:, None]).sum() >= R_DAYS).to_numpy(float)
    return pd.DataFrame(dict(site_id=ids, r_others=ro, r_cams=rc, drop=(ro < R_OTHERS) & (rc < R_CAMS)))


def steps(daily: pd.DataFrame, ids: list, D: np.ndarray) -> pd.DataFrame:
    """One city. Per station: the largest shift of log(station / median of the others) between the days before and after a
    month start, compared within calendar months, so that a season is not read as a step."""
    X, rows = _log_matrix(daily, ids), []
    D = np.asarray(D)
    for i, s in enumerate(ids):
        o = X.loc[:, D[i] >= TWIN_KM]
        z = (X[s] - o.median(axis=1).where(o.notna().sum(axis=1) >= STEP_OTHERS)).dropna()
        best, at = 0.0, None
        if len(z):
            for b in pd.date_range(z.index[0], z.index[-1], freq="MS"):
                a = [z[side].groupby(z.index[side].month).agg(["median", "size"]) for side in (z.index < b, z.index >= b)]
                m = a[0].join(a[1], lsuffix="0", rsuffix="1", how="inner")
                m = m[(m.size0 >= STEP_DAYS) & (m.size1 >= STEP_DAYS)]
                if len(m) >= STEP_MONTHS and abs(sh := float((m.median1 - m.median0).median())) > abs(best):
                    best, at = sh, b
        rows.append(dict(site_id=s, shift=best, at=at, drop=abs(best) > STEP))
    return pd.DataFrame(rows)


# ── documented station changes ────────────────────────────────────────────────────────────────
def break_segments(seg: pd.DataFrame) -> pd.DataFrame:
    """seg: site_id, method, lat, lon, first (UTC time) with one row per combination seen -> site_id, t of every change."""
    out = []
    for s, g in seg.groupby(["site_id", "method", "lat", "lon"], as_index=False)["first"].min().groupby("site_id"):
        g = g.sort_values("first")
        p = g.shift()
        d = np.hypot((g.lat - p.lat) * 111320, (g.lon - p.lon) * 111320 * np.cos(np.radians(g.lat)))
        out += [dict(site_id=s, t=t) for t in g["first"][p.method.notna() & ((g.method != p.method) | (d > MOVE_M))]]
    return pd.DataFrame(out, columns=["site_id", "t"])


def period_of(dates: pd.Series, breaks) -> np.ndarray:
    """Number of the period a local day belongs to; the day of the change opens the new one."""
    b = np.sort(pd.DatetimeIndex(breaks).normalize().values) if len(breaks) else np.array([], "datetime64[ns]")
    return np.searchsorted(b, pd.DatetimeIndex(dates).values, side="right").astype(int)
