"""p1v2_panel.py -- panel builder for Paper 1 v2 (what one reference monitor adds over the best free estimate).

Design: docs/p1v2_DECISION_2026-12-17.md; rules from docs/audit_2026-12-16/p1_review_data_panel.md §9 (with the
decision's changes: city >= 5 merged sites, diameter <= 60 km, >= 180 scored days in 2023-07-01 .. 2026-06-30 (amendment 1),
at most 6 cities per network) and p1_review_design_alternatives.md §4.2-4.4.

RULE CASCADE (each step is counted in rules_cascade.csv)
  R0  sites on disk with data in the window (CNEMC local archive, OpenAQ unit cache, AQS / EEA once fetched)
  R1  reference grade by PROVIDER allow-list (grade "confirmed"); network = family x ISO-3166, asserted
  R2  inside the city unit: GHSL urban centre (GHS-SMOD class 30, epoch 2020; polygon + 1 km) or, with --proxy,
      complete-linkage clusters of the R1 sites within one ISO (never single linkage)
  R3  site merge: < 100 m or identical coordinates -> one site (complete linkage, so no chaining);
      duplicate feed: r >= 0.98 AND |bias| < 5 % AND >= 60 shared days AND <= 1 km (every pair of a group)
  R4  QC: hourly values <= 0 or >= 1000 (Korea 9999, -9999 sentinels) -> NaN; flat runs >= 8 h dropped only for
      DECIMAL-reporting networks (integer networks skip the flat-line check); station excluded if > 1 % of hours
      sit in runs >= 72 h (decimal networks), or its mean is outside [1/3, 3] x the city median; network excluded if
      its ozone phase (where O3 exists) puts the daily O3 maximum outside 11-17 local
  R5  completeness: a site-day needs >= 18 valid local hours; a site counts if it has >= MIN_SITE_DAYS complete days
  R6  city >= 5 merged sites
  R7  diameter <= 60 km
  R8  >= 180 scored days (a day with an input site and >= 3 other valid sites >= 2 km from it)
  R9  <= 6 cities per network in the primary set, by a seeded hash draw; the rest kept, flagged cap_excess

Days are LOCAL calendar days (time zone per city from timezonefinder at the city centroid; CN forced to
Asia/Shanghai). CNEMC stamps are China Standard Time stored as UTC: they are converted (stored wall clock ->
Asia/Shanghai -> UTC) and exact duplicate rows are dropped.

OUTPUTS (data/processed/p1v2/panel/, or panel_proxy/ with --proxy), every file written atomically:
  sites.csv  cities.csv  networks.csv  rules_cascade.csv  daily/<city>.parquet  manifest.json (sha256 of each)

Usage:
  python scripts/p1v2_panel.py candidates            # candidate centres + census pool (metadata only)
  python scripts/p1v2_panel.py build --proxy         # dry run on local data, proxy city unit
  python scripts/p1v2_panel.py build                 # needs data/processed/p1v2/ghsl_ucdb.geojson
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore", category=FutureWarning)
REPO = Path(__file__).resolve().parents[1]
P1 = REPO / "data" / "processed" / "p1v2"
CNEMC_RAW = REPO / "data" / "processed" / "cnemc_panel" / "raw"
CENSUS = REPO / "data" / "processed" / "cnemc_panel" / "openaq_census" / "locations_flat.csv"
UNITS = REPO / "data" / "processed" / "modular" / "openaq_archive" / "units"
GHSL = P1 / "ghsl_ucdb.geojson"
AQS_DIR = P1 / "raw" / "aqs"
EEA_DIR = P1 / "raw" / "eea"
CACHE = P1 / "cache"

RULES_VERSION = "p1v2-panel-2026-12-17"
W0, W1 = pd.Timestamp("2023-07-01"), pd.Timestamp("2026-06-30")      # amendment 1 (2026-12-17)
MIN_HOURS = 18
MERGE_M = 100.0
DUP = dict(r=0.98, bias=0.05, days=60, km=1.0)
MIN_SITES = 5                        # CLI --min-sites; effective minimum = max(MIN_SITES, K_MAX + TRUTH_MIN)
K_MAX = 1                            # CLI --k-max: most input stations a city must supply beside its truth set
MAX_DIAM_KM = 60.0
MIN_SCORED_DAYS = 180
MIN_SITE_DAYS = 180
TRUTH_MIN = 3
BLOCK_KM = 2.0
CAP = 6
SEED = 20261217
PROXY_DIAM_KM = 30.0
LOW, HIGH = 0.0, 1000.0              # value <= LOW or >= HIGH -> NaN
FLAT_RUN_H = 8
LONG_RUN_H = 72
LONG_RUN_SHARE = 0.01
INT_SHARE = 0.98
LEVEL_BAND = (1 / 3, 3.0)
O3_PEAK_LOCAL = (11, 17)

# ── provider allow-list ───────────────────────────────────────────────────────────────────────
# provider -> (family, grade). grade "confirmed" = regulatory/reference network, enters the primary panel;
# "review" = probably reference but not confirmed (kept out of the primary); anything absent = excluded.
_EEA_NAT = ["GIOS", "Poland", "Netherlands", "Norway", "Stockholm", "Slovenian Environment Agency",
            "Arpae Emilia-Romagna", "ARPA Lazio", "Catalonia Medi Ambient I Sostenibilitat",
            "Hungary National Meteorological Service", "Umhverfisstofnun", "Kosovo", "Montenegro",
            "Serbian National Network of Automatic Stations for Air Quality Monitoring"]
ALLOW: dict[str, tuple[str, str]] = {
    **{p: ("EEA", "confirmed") for p in _EEA_NAT},
    "Bosnia Tuzlanski": ("EEA", "review"),
    "DEFRA": ("UK", "confirmed"), "london stationary": ("UK", "confirmed"),
    "London Air Quality Network": ("UK", "confirmed"),
    "Ministry of the Environment Air Pollutant Wide Area Monitoring System": ("JP-MoE", "confirmed"),
    "Korea Air Ministry of Environment": ("KR-MoE", "confirmed"),
    "CPCB": ("CPCB", "confirmed"), "caaqm": ("CPCB", "confirmed"),
    "Air4Thai": ("Air4Thai", "confirmed"),
    "Türkiye": ("TR-national", "confirmed"),
    "Sinaica Mexico": ("SINAICA", "confirmed"),
    "South Africa": ("ZA-SAAQIS", "confirmed"),
    "Chile - SINCA": ("SINCA", "confirmed"),
    "Taiwan": ("TW-EPA", "confirmed"),
    "Hong Kong": ("HK-EPD", "confirmed"),
    # Brazil (amendment 1): network = operating state/municipal agency x BR, never "MonitorAr"
    "Rio City Hall": ("BR-SMAC-Rio", "confirmed"),
    "Sao Paulo CETESB": ("BR-CETESB", "confirmed"), "Sao Paulo": ("BR-CETESB", "confirmed"),
    "Medellin": ("CO-SIATA", "confirmed"), "Bogota": ("CO-RMCAB", "confirmed"),
    "Quito REMMAQ": ("EC-REMMAQ", "confirmed"),
    "Environment Canterbury": ("NZ-regional", "confirmed"), "Waikato Regional Council": ("NZ-regional", "confirmed"),
    "South Australia EPA": ("AU-states", "confirmed"),
    "Hanoi Air Quality Monitoring Network": ("VN-Hanoi", "review"),
    "Ho Chi Minh City": ("VN-HCMC", "review"),
    "Peru Organismo de Evaluación y Fiscalización Ambiental": ("PE-OEFA", "review"),
    "Senamhi": ("PE-Senamhi", "review"), "Peru Clima": ("PE-Senamhi", "review"),
    "Agaar.mn": ("MN-national", "review"),
    "Trinidad and Tobago": ("TT-EMA", "review"),
    "Rwanda REMA": ("RW-REMA", "review"),
    "Autoridad de Cuenca Matanza Riachuelo (ACUMAR)": ("AR-ACUMAR", "review"),
    "Republic of Cyprus Department of Labor Inspection": ("CY-DLI", "review"),
    # local / downloaded sources
    "CNEMC": ("CNEMC", "confirmed"),
    "AQS": ("AQS", "confirmed"),
}
# never reference grade, whatever is_monitor says
LCS_PROVIDERS = {"AirGradient", "Clarity", "PurpleAir", "Sensor.Community", "Sensor Community", "AirQo", "Data354",
                 "senstate", "IQAir", "Hawanama", "Miri Africa", "Aurassure", "HabitatMap", "CMU",
                 "Love My Air Denver", "Smart Sense", "airqoon", "Aernode", "Breathe2Change", "richmond beaco2n",
                 "Clean Air Catalyst"}
AIRNOW_DOMESTIC = {"US", "CA", "PR", "GU", "VI", "AS", "MP"}


def provider_family(provider: str, iso: str) -> tuple[str | None, str]:
    """(family, grade) of a provider; (None, reason) when it is not reference grade."""
    p = str(provider).strip()
    if p in LCS_PROVIDERS:
        return None, "low_cost_provider"
    if p == "AirNow" and iso == "SG":
        return None, "regional_aggregate_not_site"          # NEA publishes 5 regional values, not stations
    if p == "AirNow":
        return ("AirNow", "confirmed") if iso in AIRNOW_DOMESTIC else ("StateAir", "confirmed")
    if (p == "EEA" or p.startswith("EEA ")) and iso == "GB":
        return "UK", "confirmed"                              # EEA's GB copy = the UK national network (one network)
    if p.startswith("StateAir") or p in ("Beijing US Embassy", "AirNow Kenya"):
        return "StateAir", "confirmed"
    if p == "EEA" or p.startswith("EEA "):
        return "EEA", "confirmed"
    if p.startswith("Australia - "):
        return "AU-states", "confirmed"
    if p in ALLOW:
        return ALLOW[p]
    return None, "not_in_allow_list"


ISO_RX = re.compile(r"^[A-Z]{2}$")
_BAD_ISO = {"AQ", "-99", "XX", "ZZ"}


def network_label(family: str, iso: str) -> str:
    if not isinstance(iso, str) or not ISO_RX.match(iso) or iso in _BAD_ISO:
        raise ValueError(f"not an ISO-3166-1 alpha-2 code: {iso!r}")
    return f"{family}|{iso}"


def assert_network_labels(sites: pd.DataFrame) -> None:
    """Every network label is family|ISO2, one ISO per city, one network label per (family, iso)."""
    bad = sites[~sites.iso.astype(str).str.match(ISO_RX.pattern) | sites.iso.isin(_BAD_ISO)]
    if len(bad):
        raise AssertionError(f"{len(bad)} sites carry a non-ISO country label: {sorted(bad.iso.astype(str).unique())[:8]}")
    exp = sites.family.astype(str) + "|" + sites.iso.astype(str)
    if (exp != sites.network).any():
        raise AssertionError("network label is not family|ISO for some sites")
    if "city" in sites and sites.city.notna().any():
        n = sites.dropna(subset=["city"]).groupby("city").iso.nunique()
        if (n > 1).any():
            raise AssertionError(f"cities spanning two ISO codes: {list(n[n > 1].index[:5])}")


# ── geometry ──────────────────────────────────────────────────────────────────────────────────
def hav_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    h = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 6371.0088 * 2 * np.arcsin(np.sqrt(np.clip(h, 0, 1)))


def dist_matrix(lat, lon) -> np.ndarray:
    lat, lon = np.asarray(lat, float), np.asarray(lon, float)
    return hav_km(lat[:, None], lon[:, None], lat[None, :], lon[None, :])


def diameter_km(lat, lon) -> float:
    return float(dist_matrix(lat, lon).max()) if len(lat) > 1 else 0.0


def complete_link(lat, lon, thr_km: float) -> np.ndarray:
    """Complete-linkage labels: every pair inside a group is <= thr_km apart (no chaining)."""
    n = len(lat)
    if n == 0:
        return np.zeros(0, int)
    if n == 1:
        return np.array([1])
    from scipy.cluster.hierarchy import fcluster, linkage
    from scipy.spatial.distance import squareform
    D = dist_matrix(lat, lon)
    np.fill_diagonal(D, 0.0)
    return fcluster(linkage(squareform(D, checks=False), "complete"), thr_km, "distance")


# ── time ──────────────────────────────────────────────────────────────────────────────────────
_TF = None


def city_tz(lat: float, lon: float, iso: str | None = None) -> str:
    """IANA zone at the city centroid. China keeps one civil time (Beijing), whatever the longitude."""
    if iso == "CN":
        return "Asia/Shanghai"
    global _TF
    if _TF is None:
        from timezonefinder import TimezoneFinder
        _TF = TimezoneFinder()
    tz = _TF.timezone_at(lat=float(lat), lng=float(lon))
    if not tz:
        raise ValueError(f"no time zone at {lat},{lon}")
    return tz


def cnemc_stored_to_utc(stored: pd.Series) -> pd.Series:
    """CNEMC writes China Standard Time but labels it UTC. Take the stored wall clock, localise it to
    Asia/Shanghai (UTC+8, no DST) and convert to the true UTC instant."""
    s = pd.to_datetime(stored)
    if getattr(s.dt, "tz", None) is not None:
        s = s.dt.tz_localize(None)
    return s.dt.tz_localize("Asia/Shanghai").dt.tz_convert("UTC")


def parse_utc(s: pd.Series) -> pd.Series:
    """ISO-8601 strings with offsets (or tz-aware stamps) -> UTC instants (gotcha #46: one explicit format)."""
    if pd.api.types.is_datetime64_any_dtype(s):
        return s.dt.tz_convert("UTC") if s.dt.tz is not None else s.dt.tz_localize("UTC")
    return pd.to_datetime(s.astype(str), utc=True, format="ISO8601", errors="coerce")


def qc_values(v) -> np.ndarray:
    """Values <= 0 and sentinels/placeholders (>= 1000: Korea 9999, -9999 caught by <= 0) -> NaN."""
    v = pd.to_numeric(pd.Series(v), errors="coerce").to_numpy(float)
    return np.where((v <= LOW) | (v >= HIGH), np.nan, v)


def integer_share(v) -> float:
    v = np.asarray(v, float)
    v = v[np.isfinite(v)]
    return float(np.mean(v == np.round(v))) if len(v) else np.nan


def to_local_hourly(df: pd.DataFrame, tz: str) -> pd.DataFrame:
    """df: site_id, t_utc (tz-aware), value. -> site_id, t_local (naive, hour beginning), value (mean of
    sub-hourly records inside the local hour)."""
    d = df.dropna(subset=["t_utc"]).copy()
    d["t_local"] = d.t_utc.dt.tz_convert(tz).dt.tz_localize(None).dt.floor("h")
    return d.groupby(["site_id", "t_local"], as_index=False, sort=True)["value"].mean()


def flat_run_mask(h: pd.DataFrame, min_run: int) -> np.ndarray:
    """True for hours inside runs of >= min_run identical consecutive (contiguous) values, per site.
    h must be sorted by site_id, t_local."""
    v = np.round(h.value.to_numpy(float), 3)
    t = h.t_local.to_numpy("datetime64[h]").astype(np.int64)
    s = h.site_id.to_numpy()
    same = np.zeros(len(h), bool)
    if len(h) > 1:
        same[1:] = (v[1:] == v[:-1]) & (np.diff(t) == 1) & (s[1:] == s[:-1]) & np.isfinite(v[1:])
    rid = np.cumsum(~same)
    ln = np.bincount(rid)[rid]
    return ln >= min_run


def daily_from_hourly(h: pd.DataFrame, min_hours: int = MIN_HOURS) -> pd.DataFrame:
    """Local-day means from local hourly values: site_id, date, pm25, n_hours, complete."""
    d = h.dropna(subset=["value"]).copy()
    d["date"] = d.t_local.dt.normalize()
    g = d.groupby(["site_id", "date"]).value.agg(pm25="mean", n_hours="count").reset_index()
    g["complete"] = g.n_hours >= min_hours
    return g


def hourly_to_daily(df: pd.DataFrame, tz: str, integer_network: bool, min_hours: int = MIN_HOURS):
    """Full per-site chain: QC -> local hourly -> (flat-line drop for decimal networks) -> local-day.
    Returns (daily, stats) where stats has per-site long-run share and hour counts."""
    d = df.copy()
    d["value"] = qc_values(d.value)
    h = to_local_hourly(d, tz).sort_values(["site_id", "t_local"]).reset_index(drop=True)
    st = []
    if not integer_network and len(h):
        flat = flat_run_mask(h, FLAT_RUN_H)
        long_ = flat_run_mask(h, LONG_RUN_H)
        h["_long"] = long_
        st = h.groupby("site_id")._long.mean().rename("long_run_share")
        h.loc[flat, "value"] = np.nan
        h = h.drop(columns="_long")
    stats = pd.DataFrame({"n_valid_hours": h.dropna(subset=["value"]).groupby("site_id").size()})
    stats["long_run_share"] = st if len(st) else 0.0
    stats = stats.fillna({"long_run_share": 0.0})
    return daily_from_hourly(h, min_hours), stats


# ── merging ───────────────────────────────────────────────────────────────────────────────────
def _pivot(daily: pd.DataFrame) -> pd.DataFrame:
    c = daily[daily.complete] if "complete" in daily else daily
    return c.pivot_table(index="date", columns="site_id", values="pm25")


def pair_stats(daily: pd.DataFrame, a: str, b: str) -> tuple[float, float, int]:
    X = _pivot(daily)
    if a not in X or b not in X:
        return np.nan, np.nan, 0
    ab = X[[a, b]].dropna()
    n = len(ab)
    if n < 3:
        return np.nan, np.nan, n
    r = float(np.corrcoef(ab[a], ab[b])[0, 1])
    bias = float(ab[a].mean() / ab[b].mean() - 1.0)
    return r, bias, n


def _complete_groups(ids: list[str], ok: np.ndarray, order: list[int]) -> np.ndarray:
    """Greedy complete-linkage grouping on a boolean 'may merge' matrix: a site joins a group only if it may
    merge with EVERY member (no chaining). `order` = priority (first = group keeper)."""
    lab = -np.ones(len(ids), int)
    nxt = 0
    for i in order:
        if lab[i] >= 0:
            continue
        lab[i] = nxt
        for j in order:
            if lab[j] >= 0:
                continue
            mem = np.where(lab == nxt)[0]
            if all(ok[j, m] for m in mem):
                lab[j] = nxt
        nxt += 1
    return lab


def merge_sites(sites: pd.DataFrame, daily: pd.DataFrame, merge_m: float = MERGE_M, dup: dict = DUP):
    """Within ONE city. Step 1: sites < merge_m apart or at identical coordinates -> one site. Step 2: duplicate
    feeds (r >= dup.r, |bias| < dup.bias, >= dup.days shared complete days, <= dup.km apart). Both steps use
    complete linkage (all pairs must qualify). Keeper = most complete days; the merged site's record is the
    keeper's, gaps filled day by day from the other members in priority order.
    Returns (sites with merged_into/merge_reason, merged daily keyed by keeper id)."""
    s = sites.reset_index(drop=True).copy()
    s["merged_into"] = s.site_id
    s["merge_reason"] = ""
    if len(s) <= 1:
        return s, daily.copy()
    ids = list(s.site_id)
    ncomp = daily[daily.complete].groupby("site_id").size().reindex(ids).fillna(0).to_numpy()
    order = list(np.argsort(-ncomp, kind="stable"))
    D = dist_matrix(s.lat, s.lon)
    same_xy = (np.abs(s.lat.to_numpy()[:, None] - s.lat.to_numpy()[None, :]) < 1e-9) & \
              (np.abs(s.lon.to_numpy()[:, None] - s.lon.to_numpy()[None, :]) < 1e-9)
    ok1 = (D < merge_m / 1000.0) | same_xy
    lab = _complete_groups(ids, ok1, order)
    keep = {}
    for g in np.unique(lab):
        mem = [i for i in order if lab[i] == g]
        for i in mem[1:]:
            s.loc[i, "merged_into"] = ids[mem[0]]
            s.loc[i, "merge_reason"] = "within_100m"
        keep[ids[mem[0]]] = [ids[i] for i in mem]
    # step 2 on the step-1 keepers, using the gap-filled records
    md = _fill(daily, keep)
    kid = list(keep)
    ks = s.set_index("site_id").loc[kid]
    Dk = dist_matrix(ks.lat, ks.lon)
    X = _pivot(md)
    ok2 = np.zeros((len(kid), len(kid)), bool)
    for i in range(len(kid)):
        for j in range(i + 1, len(kid)):
            if Dk[i, j] > dup["km"] or kid[i] not in X or kid[j] not in X:
                continue
            ab = X[[kid[i], kid[j]]].dropna()
            if len(ab) < dup["days"]:
                continue
            r = np.corrcoef(ab.iloc[:, 0], ab.iloc[:, 1])[0, 1]
            bias = ab.iloc[:, 0].mean() / ab.iloc[:, 1].mean() - 1.0
            if r >= dup["r"] and abs(bias) < dup["bias"]:
                ok2[i, j] = ok2[j, i] = True
    nk = md[md.complete].groupby("site_id").size().reindex(kid).fillna(0).to_numpy()
    lab2 = _complete_groups(kid, ok2 | np.eye(len(kid), dtype=bool), list(np.argsort(-nk, kind="stable")))
    keep2 = {}
    for g in np.unique(lab2):
        mem = [kid[i] for i in np.argsort(-nk, kind="stable") if lab2[i] == g]
        k0 = mem[0]
        keep2[k0] = []
        for k in mem:
            keep2[k0] += keep[k]
            if k != k0:
                s.loc[s.merged_into == k, "merge_reason"] = s.loc[s.merged_into == k, "merge_reason"].replace(
                    "", "duplicate_feed")
                s.loc[s.merged_into == k, "merged_into"] = k0
    return s, _fill(daily, keep2)


def _fill(daily: pd.DataFrame, groups: dict[str, list[str]]) -> pd.DataFrame:
    """Merged record per group: keeper's day if present, else the first member that has it (complete days win)."""
    out = []
    for k, mem in groups.items():
        d = daily[daily.site_id.isin(mem)].copy()
        if d.empty:
            continue
        pr = {m: i for i, m in enumerate(mem)}
        d["_p"] = d.site_id.map(pr) - 1000 * d.complete.astype(int)
        d = d.sort_values(["date", "_p"]).drop_duplicates("date").drop(columns="_p")
        d["site_id"] = k
        out.append(d)
    return pd.concat(out, ignore_index=True) if out else daily.iloc[0:0].copy()


# ── city-level rules ──────────────────────────────────────────────────────────────────────────
def scored_days(daily: pd.DataFrame, sites: pd.DataFrame, truth_min: int = TRUTH_MIN,
                block_km: float = BLOCK_KM) -> pd.DatetimeIndex:
    """Days on which some site can serve as the input with >= truth_min other complete sites >= block_km away."""
    X = _pivot(daily)
    if X.empty:
        return pd.DatetimeIndex([])
    s = sites.set_index("site_id").loc[list(X.columns)]
    far = (dist_matrix(s.lat, s.lon) >= block_km).astype(float)
    V = X.notna().to_numpy(float)
    cnt = V @ far
    ok = ((V > 0) & (cnt >= truth_min)).any(axis=1)
    return X.index[ok]


def ozone_peak_hour(o3_by_hour: pd.Series) -> int:
    return int(o3_by_hour.idxmax())


def ozone_phase_ok(o3_by_local_hour: pd.Series, window=O3_PEAK_LOCAL) -> bool:
    if o3_by_local_hour is None or o3_by_local_hour.dropna().empty:
        return True
    h = ozone_peak_hour(o3_by_local_hour.dropna())
    return window[0] <= h <= window[1]


def network_cap(cities: pd.DataFrame, cap: int = CAP, seed: int = SEED) -> pd.Series:
    """Seeded, size-blind draw: within each network order cities by sha256(seed|city) and keep the first `cap`."""
    key = cities.city.astype(str).map(lambda c: hashlib.sha256(f"{seed}|{c}".encode()).hexdigest())
    rank = key.groupby(cities.network).rank(method="first")
    return rank <= cap


def proxy_cities(sites: pd.DataFrame, diam_km: float = PROXY_DIAM_KM) -> pd.Series:
    """PROXY city unit (not GHSL): complete-linkage clusters within one ISO, every pair <= diam_km."""
    out = pd.Series(index=sites.index, dtype=object)
    for iso, g in sites.groupby("iso"):
        lab = complete_link(g.lat.to_numpy(), g.lon.to_numpy(), diam_km)
        for L in np.unique(lab):
            idx = g.index[lab == L]
            la, lo = g.loc[idx, "lat"].mean(), g.loc[idx, "lon"].mean()
            out.loc[idx] = f"px_{iso}_{la:+07.2f}_{lo:+08.2f}"
    return out


def ghsl_cities(sites: pd.DataFrame, path: Path = GHSL, buffer_km: float = 1.0):
    """Assign sites to GHSL urban-centre polygons (+ buffer). Polygons repeated for several candidate centres are
    one city. Returns (city per site, polygon table with city, diameter_km, area_km2)."""
    from shapely.geometry import Point, shape
    from shapely.strtree import STRtree
    gj = json.loads(Path(path).read_text(encoding="utf-8"))
    polys, rows, seen = [], [], {}
    for f in gj["features"]:
        if not f.get("geometry"):
            continue
        g = shape(f["geometry"])
        if g.is_empty:
            continue
        key = hashlib.sha256(g.wkb).hexdigest()[:12]
        if key in seen:
            continue
        seen[key] = len(polys)
        c = g.centroid
        cid = f"uc_{c.y:+07.2f}_{c.x:+08.2f}"
        k = np.cos(np.radians(c.y))
        xy = np.asarray(g.convex_hull.exterior.coords) if g.geom_type != "Point" else np.array([[c.x, c.y]])
        rows.append(dict(city=cid, lat=c.y, lon=c.x, diameter_km=diameter_km(xy[:, 1], xy[:, 0]),
                         **{p: f["properties"].get(p) for p in ("cand_id", "area_km2", "d_km") if p in f["properties"]}))
        polys.append(g.buffer(buffer_km / 111.32 / max(k, 0.2)))
    tree = STRtree(polys)
    out = pd.Series(index=sites.index, dtype=object)
    for i, r in sites.iterrows():
        p = Point(r.lon, r.lat)
        hit = [j for j in tree.query(p) if polys[j].contains(p)]
        if hit:
            out.loc[i] = rows[hit[0]]["city"]
    return out, pd.DataFrame(rows)


# ── sources ───────────────────────────────────────────────────────────────────────────────────
def openaq_sites() -> pd.DataFrame:
    """Census locations (metadata) with the cached years in the window; China excluded (CNEMC is local)."""
    f = pd.read_csv(CENSUS, low_memory=False).drop_duplicates("loc_id")
    f = f[~f.is_mobile.fillna(False).astype(bool)]
    f = f.dropna(subset=["lat", "lon"])
    f = f[f.iso.astype(str) != "CN"]
    yrs = list(range(W0.year, W1.year + 1))
    have = {}
    if UNITS.exists():
        for d in UNITS.iterdir():
            ys = [y for y in yrs if (d / f"{y}.parquet").exists()]
            if ys:
                have[d.name] = ys
    f["site_id"] = "oaq:" + f.loc_id.astype(int).astype(str)
    f["cached_years"] = f.loc_id.astype(int).astype(str).map(lambda x: have.get(x, []))
    return pd.DataFrame(dict(site_id=f.site_id, src="openaq", src_id=f.loc_id.astype(int).astype(str),
                             provider=f.provider.astype(str), iso=f.iso.astype(str), lat=f.lat.astype(float),
                             lon=f.lon.astype(float), is_monitor=f.is_monitor.astype(bool),
                             dt_first=f.dt_first, dt_last=f.dt_last, cached_years=f.cached_years))


def openaq_load(loc: str, years: list[int]) -> pd.DataFrame:
    parts = []
    for y in years:
        u = UNITS / str(loc) / f"{y}.parquet"
        if u.exists():
            d = pd.read_parquet(u)                                      # empty units carry no columns
            if len(d) and {"datetime", "value", "units"} <= set(d.columns):
                parts.append(d)
    if not parts:
        return pd.DataFrame(columns=["t_utc", "value"])
    d = pd.concat(parts, ignore_index=True)
    d = d[d.units.astype(str).str.contains("g/m", regex=False)]          # µg/m³ only (mojibake-tolerant)
    return pd.DataFrame({"t_utc": parse_utc(d.datetime), "value": pd.to_numeric(d.value, errors="coerce")})


def cnemc_pass(months: list[str] | None = None, force: bool = False) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """One pass over the local CNEMC archive (window months; stored month = CST month). Returns
    (stations, daily, o3_by_local_hour). Cached under data/processed/p1v2/cache/."""
    CACHE.mkdir(parents=True, exist_ok=True)
    fs, fd, fo = CACHE / "cnemc_stations.parquet", CACHE / "cnemc_daily.parquet", CACHE / "cnemc_o3hour.parquet"
    if not force and fs.exists() and fd.exists() and fo.exists():
        return pd.read_parquet(fs), pd.read_parquet(fd), pd.read_parquet(fo)
    months = months or [p.strftime("%Y-%m") for p in pd.period_range(W0, W1, freq="M")]
    st, dl, o3, dup_rows, n_rows = [], [], [], 0, 0
    for mth in months:
        f = CNEMC_RAW / f"{mth}.parquet"
        if not f.exists():
            print(f"  cnemc {mth}: missing", flush=True)
            continue
        d = pd.read_parquet(f, columns=["station_id", "lat", "lon", "pm25", "o3", "datetime_utc"])
        n_rows += len(d)
        n0 = len(d)
        d = d.drop_duplicates()                                    # exact duplicate rows (~35 %)
        dup_rows += n0 - len(d)
        d["t_utc"] = cnemc_stored_to_utc(d.datetime_utc)
        d["site_id"] = "cnemc:" + d.station_id.astype(str)
        st.append(d.groupby("site_id").agg(lat=("lat", "median"), lon=("lon", "median"),
                                           n=("pm25", "count"), nint=("pm25", lambda v: int((v == v.round()).sum()))))
        h = to_local_hourly(d[["site_id", "t_utc"]].assign(value=qc_values(d.pm25)), "Asia/Shanghai")
        dl.append(h.dropna(subset=["value"]).assign(date=lambda x: x.t_local.dt.normalize())
                  .groupby(["site_id", "date"]).value.agg(s="sum", n="count").reset_index())
        oo = d.dropna(subset=["o3"])
        oo = oo.assign(hl=oo.t_utc.dt.tz_convert("Asia/Shanghai").dt.hour)
        o3.append(oo.groupby("hl").o3.agg(["sum", "count"]))
        print(f"  cnemc {mth}: {n0:,} rows, {n0 - len(d):,} exact duplicates", flush=True)
    S = pd.concat(st).groupby(level=0).agg(lat=("lat", "median"), lon=("lon", "median"), n=("n", "sum"),
                                           nint=("nint", "sum")).reset_index()
    S["int_share"] = S.nint / S.n.clip(lower=1)
    S.attrs = {}
    D = pd.concat(dl).groupby(["site_id", "date"])[["s", "n"]].sum().reset_index()
    D["pm25"] = D.s / D.n
    D = D.rename(columns={"n": "n_hours"}).drop(columns="s")
    D["complete"] = D.n_hours >= MIN_HOURS
    O = pd.concat(o3).groupby(level=0).sum()
    O = pd.DataFrame({"hour_local": O.index, "o3_mean": O["sum"] / O["count"]})
    meta = dict(rows=n_rows, exact_duplicate_rows=dup_rows)
    S["dup_rows_share_archive"] = dup_rows / max(n_rows, 1)
    for x, p in ((S, fs), (D, fd), (O, fo)):
        _atomic_parquet(x, p)
    print(f"  cnemc: {meta}", flush=True)
    return S, D, O


# ── io ────────────────────────────────────────────────────────────────────────────────────────
def _atomic_parquet(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    df.to_parquet(tmp, index=False)
    os.replace(tmp, path)


def _atomic_text(text: str, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def _atomic_csv(df: pd.DataFrame, path: Path) -> None:
    _atomic_text(df.to_csv(index=False), path)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


# ── candidates (metadata only) ────────────────────────────────────────────────────────────────
def label_sites(S: pd.DataFrame) -> pd.DataFrame:
    """family/grade/network for every site; invalid ISO -> excluded (reason), never silently relabelled."""
    S = S.copy()
    fam = [provider_family(p, i) for p, i in zip(S.provider, S.iso)]
    S["family"] = [f[0] for f in fam]
    S["grade"] = [f[1] for f in fam]
    S["network"] = None
    for i in S.index:
        if S.at[i, "family"] is None:
            continue
        try:
            S.at[i, "network"] = network_label(S.at[i, "family"], S.at[i, "iso"])
        except ValueError:
            S.at[i, "grade"] = "invalid_iso"
    return S


def candidates(diam_km: float = PROXY_DIAM_KM, min_sites: int = MIN_SITES) -> pd.DataFrame:
    """Candidate centres for the GHSL export and the OpenAQ plan: complete-linkage clusters of confirmed reference
    sites active >= 365 days in the window (census metadata; CNEMC station coordinates from the local archive)."""
    O = label_sites(openaq_sites())
    a = pd.to_datetime(O.dt_first, errors="coerce", utc=True).dt.tz_localize(None).clip(lower=W0)
    b = pd.to_datetime(O.dt_last, errors="coerce", utc=True).dt.tz_localize(None).clip(upper=W1)
    O = O[(O.grade == "confirmed") & ((b - a).dt.days >= 365)]
    cs = []
    for mth in ("2023-08", "2025-06"):
        f = CNEMC_RAW / f"{mth}.parquet"
        if f.exists():
            c = pd.read_parquet(f, columns=["station_id", "lat", "lon"]).groupby("station_id")[["lat", "lon"]].median()
            cs.append(c)
    C = pd.concat(cs).groupby(level=0).median().reset_index() if cs else pd.DataFrame(columns=["station_id", "lat", "lon"])
    C = pd.DataFrame(dict(site_id="cnemc:" + C.station_id.astype(str), src="cnemc", provider="CNEMC", iso="CN",
                          lat=C.lat, lon=C.lon, family="CNEMC", grade="confirmed", network="CNEMC|CN"))
    P = pd.concat([O[C.columns.intersection(O.columns)], C], ignore_index=True).dropna(subset=["lat", "lon"])
    P["cand"] = proxy_cities(P, diam_km)
    g = P.groupby("cand").agg(lat=("lat", "mean"), lon=("lon", "mean"), iso=("iso", "first"),
                              n_sites=("site_id", "size"), network=("network", lambda s: s.mode().iloc[0]),
                              n_networks=("network", "nunique")).reset_index()
    g = g[g.n_sites >= min_sites].rename(columns={"cand": "cand_id"})
    P = P[P.cand.isin(g.cand_id)]
    _atomic_csv(g, P1 / "candidate_centres.csv")
    _atomic_csv(P, P1 / "census_pool.csv")
    print(f"candidates: {len(g)} centres, {len(P):,} pool sites, {g.network.nunique()} networks "
          f"(-> {P1 / 'candidate_centres.csv'})")
    return g


# ── build ─────────────────────────────────────────────────────────────────────────────────────
def build(proxy: bool, out: Path, diam_proxy: float = PROXY_DIAM_KM, min_site_days: int = MIN_SITE_DAYS,
          limit_sources: str = "cnemc,openaq,aqs,eea", force_cnemc: bool = False) -> pd.DataFrame:
    t0 = time.time()
    srcs = set(limit_sources.split(","))
    casc = []

    def step(code, rule, S_, cities=None, nets=None):
        casc.append(dict(step=code, rule=rule, sites=int(len(S_)),
                         cities=int(cities) if cities is not None else np.nan,
                         networks=int(nets) if nets is not None else np.nan))
        print(f"  {code:<3} {rule:<62} sites {len(S_):>6,}  cities {cities if cities is not None else '-':>5}"
              f"  networks {nets if nets is not None else '-':>4}", flush=True)

    # R0: everything on disk in the window
    parts = []
    if "cnemc" in srcs:
        CS, CD, CO = cnemc_pass(force=force_cnemc)
        CS = CS.assign(src="cnemc", provider="CNEMC", iso="CN", src_id=CS.site_id.str[6:])
        parts.append(CS[["site_id", "src", "src_id", "provider", "iso", "lat", "lon", "int_share"]])
    else:
        CD, CO = pd.DataFrame(), None
    if "openaq" in srcs:
        O = openaq_sites()
        O = O[O.cached_years.map(len) > 0]
        parts.append(O[["site_id", "src", "src_id", "provider", "iso", "lat", "lon", "cached_years"]])
    for s in ("aqs", "eea"):
        if s in srcs:
            print(f"  {s}: loader not wired until its raw files exist and the format is verified "
                  f"(see docs/p1v2_data_stage_README.md)", flush=True)
    S = pd.concat(parts, ignore_index=True)
    S["status"], S["reason"] = "kept", ""
    S["siting_class"] = np.nan
    S = label_sites(S)
    step("R0", "sites on disk with data in the window", S)

    def drop(mask, reason):
        S.loc[mask & (S.status == "kept"), ["status", "reason"]] = ["dropped", reason]

    # R1 reference allow-list + asserted labels
    drop(S.family.isna(), "not_reference:" + "")
    S.loc[S.reason == "not_reference:", "reason"] = "not_reference"
    drop(S.grade == "invalid_iso", "invalid_iso")
    drop(S.grade == "review", "grade_review")
    K = S[S.status == "kept"]
    assert_network_labels(K)
    step("R1", "reference allow-list (confirmed grade), ISO-3166 network labels", K, nets=K.network.nunique())

    # R2 city unit
    if proxy:
        S.loc[K.index, "city"] = proxy_cities(K, diam_proxy)
        unit_note = f"PROXY: complete-linkage <= {diam_proxy:g} km within ISO"
        polys = None
    else:
        if not GHSL.exists():
            raise SystemExit(f"{GHSL} missing: run `p1v2_fetch.py ghsl` or use --proxy")
        S.loc[K.index, "city"], polys = ghsl_cities(K)
        unit_note = "GHSL urban centre (class 30, 2020) + 1 km"
        drop(S.city.isna(), "outside_urban_centre")
    # one ISO per city: minority-ISO sites dropped, never relabelled
    K = S[S.status == "kept"]
    maj = K.groupby("city").iso.agg(lambda s: s.mode().iloc[0])
    drop(S.city.notna() & (S.iso != S.city.map(maj)), "iso_mismatch_in_city")
    K = S[S.status == "kept"]
    assert_network_labels(K)
    step("R2", f"inside city unit [{unit_note}]", K, K.city.nunique(), K.network.nunique())

    # per-city tz and data
    K = S[S.status == "kept"]
    cen = K.groupby("city").agg(lat=("lat", "mean"), lon=("lon", "mean"), iso=("iso", "first"))
    cen["tz"] = [city_tz(r.lat, r.lon, r.iso) for r in cen.itertuples()]
    # network integer resolution
    net_int = {}
    if "cnemc" in srcs:
        net_int["CNEMC|CN"] = bool(np.nanmedian(CS.int_share) >= INT_SHARE)
    oq = K[K.src == "openaq"]
    ishare = {}
    for r in oq.itertuples():
        y = max(r.cached_years)
        u = pd.read_parquet(UNITS / r.src_id / f"{y}.parquet")
        v = u["value"] if "value" in u else pd.Series(dtype=float)
        ishare[r.site_id] = integer_share(qc_values(v))
    S["int_share"] = S.site_id.map(ishare).fillna(S.get("int_share"))
    for n, g in S[S.status == "kept"].groupby("network"):
        if n not in net_int:
            net_int[n] = bool(np.nanmedian(g.int_share) >= INT_SHARE) if g.int_share.notna().any() else False
    # ozone phase per network (only where O3 exists locally: CNEMC)
    o3_ok, o3_peak = {}, {}
    if CO is not None and len(CO):
        ser = CO.set_index("hour_local").o3_mean
        o3_peak["CNEMC|CN"] = ozone_peak_hour(ser)
        o3_ok["CNEMC|CN"] = ozone_phase_ok(ser)

    daily_parts, stat_parts = [], []
    for city, g in S[S.status == "kept"].groupby("city"):
        tz = cen.at[city, "tz"]
        for r in g.itertuples():
            if r.src == "cnemc":
                continue
            raw = openaq_load(r.src_id, list(r.cached_years))
            if raw.empty:
                continue
            dd, stt = hourly_to_daily(raw.assign(site_id=r.site_id), tz, net_int.get(r.network, False))
            daily_parts.append(dd)
            stat_parts.append(stt)
    if len(CD):
        cn_ids = set(S[(S.status == "kept") & (S.src == "cnemc")].site_id)
        daily_parts.append(CD[CD.site_id.isin(cn_ids)])
    DAILY = pd.concat(daily_parts, ignore_index=True)
    DAILY = DAILY[(DAILY.date >= W0) & (DAILY.date <= W1)]
    STATS = pd.concat(stat_parts) if stat_parts else pd.DataFrame(columns=["long_run_share"])
    S["long_run_share"] = S.site_id.map(STATS.long_run_share).fillna(0.0)
    drop(~S.site_id.isin(DAILY.site_id.unique()) & S.city.notna(), "no_data_in_window")

    # R3 merge, per city
    S["merged_into"], S["merge_reason"] = S.site_id, ""
    merged_daily = []
    for city, g in S[S.status == "kept"].groupby("city"):
        m, md = merge_sites(g[["site_id", "lat", "lon"]], DAILY[DAILY.site_id.isin(g.site_id)])
        S.loc[g.index, "merged_into"] = m.merged_into.to_numpy()
        S.loc[g.index, "merge_reason"] = m.merge_reason.to_numpy()
        merged_daily.append(md)
    MD = pd.concat(merged_daily, ignore_index=True)
    drop(S.merged_into != S.site_id, "merged")
    K = S[S.status == "kept"]
    step("R3", "merge < 100 m / identical coords; duplicate feed (<= 1 km)", K, K.city.nunique(), K.network.nunique())

    # R4 QC
    long_ex = S.long_run_share > LONG_RUN_SHARE
    long_ex &= ~S.network.map(net_int).fillna(False).astype(bool)
    drop(long_ex, "flat_runs_ge72h")
    mean_ = MD[MD.complete].groupby("site_id").pm25.mean()
    S["mean_pm25"] = S.site_id.map(mean_)
    cm = S[S.status == "kept"].groupby("city").mean_pm25.median()
    ratio = S.mean_pm25 / S.city.map(cm)
    drop(S.city.notna() & ~ratio.between(*LEVEL_BAND), "level_outside_third_to_3x")
    drop(S.network.map(lambda n: not o3_ok.get(n, True)), "network_ozone_phase")
    K = S[S.status == "kept"]
    step("R4", "QC (sentinels, flat runs for decimal nets, level band, O3 phase)", K, K.city.nunique(),
         K.network.nunique())

    # R5 completeness
    nc = MD[MD.complete].groupby("site_id").size()
    S["complete_days"] = S.site_id.map(nc).fillna(0).astype(int)
    drop(S.complete_days < min_site_days, f"lt_{min_site_days}_complete_days")
    K = S[S.status == "kept"]
    step("R5", f">= {MIN_HOURS} h/day; site >= {min_site_days} complete days", K, K.city.nunique(), K.network.nunique())

    # city table
    rows = []
    for city, g in K.groupby("city"):
        net = g.network.value_counts()
        diam = diameter_km(g.lat.to_numpy(), g.lon.to_numpy())
        if polys is not None:
            pr = polys.set_index("city")
            diam = max(diam, float(pr.at[city, "diameter_km"])) if city in pr.index else diam
        d = MD[MD.site_id.isin(g.site_id)]
        sd = scored_days(d, g, TRUTH_MIN, BLOCK_KM)
        rows.append(dict(city=city, iso=g.iso.iloc[0], network=net.index[0], n_networks=len(net),
                         network_share=float(net.iloc[0] / len(g)), n_sites=len(g), diameter_km=round(diam, 2),
                         scored_days=len(sd), lat=g.lat.mean(), lon=g.lon.mean(), tz=cen.at[city, "tz"],
                         integer_network=net_int.get(net.index[0]), unit=("proxy" if proxy else "ghsl")))
    CT = pd.DataFrame(rows)
    CT["fail"] = ""
    nmin = max(MIN_SITES, K_MAX + TRUTH_MIN)
    CT.loc[CT.n_sites < nmin, "fail"] = f"lt_{nmin}_sites"

    def cstep(code, rule):
        ok = CT[CT.fail == ""]
        ks = K[K.city.isin(ok.city)]
        step(code, rule, ks, len(ok), ok.network.nunique())
    cstep("R6", f"city >= {nmin} merged sites (max(min_sites, k_max + truth_min))")
    CT.loc[(CT.fail == "") & (CT.diameter_km > MAX_DIAM_KM), "fail"] = f"diameter_gt_{MAX_DIAM_KM:g}km"
    cstep("R7", f"diameter <= {MAX_DIAM_KM:g} km")
    CT.loc[(CT.fail == "") & (CT.scored_days < MIN_SCORED_DAYS), "fail"] = f"lt_{MIN_SCORED_DAYS}_scored_days"
    cstep("R8", f">= {MIN_SCORED_DAYS} scored days (input + >= {TRUTH_MIN} truth sites >= {BLOCK_KM:g} km)")
    ok = CT.fail == ""
    CT["primary"] = False
    CT.loc[ok, "primary"] = network_cap(CT[ok], CAP, SEED).to_numpy()
    CT.loc[ok & ~CT.primary, "fail"] = "cap_excess"
    pr = CT[CT.primary]
    step("R9", f"cap {CAP} cities per network (seed {SEED}) -> PRIMARY", K[K.city.isin(pr.city)], len(pr),
         pr.network.nunique())

    S.loc[(S.status == "kept") & ~S.city.isin(CT[CT.fail.isin(["", "cap_excess"])].city), "status"] = "kept_city_failed"
    S.loc[S.status == "kept", "status"] = "panel"
    assert_network_labels(S[S.status == "panel"])

    # networks table
    NT = CT[CT.fail.isin(["", "cap_excess"])].groupby("network").agg(
        cities_eligible=("city", "size"), cities_primary=("primary", "sum"), sites=("n_sites", "sum"),
        iso=("iso", "first")).reset_index()
    NT["family"] = NT.network.str.split("|").str[0]
    NT["integer_network"] = NT.network.map(net_int)
    NT["o3_peak_local_hour"] = NT.network.map(o3_peak)
    NT["o3_phase"] = NT.network.map(lambda n: ("ok" if o3_ok[n] else "FAIL") if n in o3_ok else "no_o3")
    w = NT.cities_primary.to_numpy(float)
    kish = float(w.sum() ** 2 / (w ** 2).sum()) if w.sum() else 0.0

    # outputs
    out.mkdir(parents=True, exist_ok=True)
    (out / "daily").mkdir(exist_ok=True)
    keep_c = CT[CT.fail.isin(["", "cap_excess"])].city
    written = []
    for c in keep_c:
        ids = S[(S.city == c) & (S.status == "panel")].site_id
        d = MD[MD.site_id.isin(ids)].sort_values(["site_id", "date"]).assign(city=c)
        p = out / "daily" / f"{re.sub(r'[^A-Za-z0-9_+.-]', '_', c)}.parquet"
        _atomic_parquet(d[["city", "site_id", "date", "pm25", "n_hours", "complete"]], p)
        written.append(p)
    scols = ["site_id", "src", "src_id", "provider", "family", "grade", "iso", "network", "lat", "lon", "city",
             "status", "reason", "merged_into", "merge_reason", "int_share", "long_run_share", "mean_pm25",
             "complete_days"]
    S2 = S.reindex(columns=scols + ["siting_class"])
    _atomic_csv(S2, out / "sites.csv")
    # per-city site list of the panel: coordinates + siting class where the provider gives one
    # (EEA station type/area and AQS location setting once those loaders are wired; OpenAQ and CNEMC give none)
    CSI = S2[(S2.status == "panel") & S2.city.isin(keep_c)][["city", "site_id", "network", "lat", "lon",
                                                           "siting_class", "complete_days", "mean_pm25"]]
    _atomic_csv(CSI.sort_values(["city", "site_id"]), out / "city_sites.csv")
    _atomic_csv(CT, out / "cities.csv")
    _atomic_csv(NT, out / "networks.csv")
    CC = pd.DataFrame(casc)
    _atomic_csv(CC, out / "rules_cascade.csv")
    files = [out / f for f in ("sites.csv", "city_sites.csv", "cities.csv", "networks.csv", "rules_cascade.csv")] + written
    man = dict(rules_version=RULES_VERSION, built_utc=pd.Timestamp.now("UTC").isoformat(), unit=unit_note,
               window=[str(W0.date()), str(W1.date())],
               params=dict(min_hours=MIN_HOURS, merge_m=MERGE_M, dup=DUP, min_sites=MIN_SITES, k_max=K_MAX,
                           max_diam_km=MAX_DIAM_KM, min_scored_days=MIN_SCORED_DAYS, min_site_days=min_site_days,
                           truth_min=TRUTH_MIN, block_km=BLOCK_KM, cap=CAP, seed=SEED, qc_low=LOW, qc_high=HIGH,
                           flat_run_h=FLAT_RUN_H, long_run_h=LONG_RUN_H, int_share=INT_SHARE,
                           proxy_diam_km=diam_proxy if proxy else None),
               sources=sorted(srcs), primary_cities=int(CT.primary.sum()),
               primary_networks=int(pr.network.nunique()), kish_effective_networks=round(kish, 2),
               sha256={str(f.relative_to(out)).replace("\\", "/"): sha256(f) for f in files})
    _atomic_text(json.dumps(man, indent=1), out / "manifest.json")
    print(f"done in {(time.time() - t0) / 60:.1f} min: primary {int(CT.primary.sum())} cities, "
          f"{pr.network.nunique()} networks, Kish {kish:.2f}; eligible incl. cap excess "
          f"{int(ok.sum())} -> {out}", flush=True)
    return CC


def main() -> int:
    global MIN_SITES, K_MAX, TRUTH_MIN, BLOCK_KM, CAP, MAX_DIAM_KM, MIN_SCORED_DAYS
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("candidates")
    c.add_argument("--diam-km", type=float, default=PROXY_DIAM_KM)
    b = sub.add_parser("build")
    b.add_argument("--proxy", action="store_true", help="proxy city unit (complete linkage), NOT the GHSL unit")
    b.add_argument("--proxy-diam-km", type=float, default=PROXY_DIAM_KM)
    b.add_argument("--min-site-days", type=int, default=MIN_SITE_DAYS)
    b.add_argument("--sources", default="cnemc,openaq,aqs,eea")
    b.add_argument("--out", default="")
    b.add_argument("--force-cnemc", action="store_true")
    b.add_argument("--min-sites", type=int, default=MIN_SITES)
    b.add_argument("--k-max", type=int, default=K_MAX, help="largest station count k the curve needs per city")
    b.add_argument("--truth-min", type=int, default=TRUTH_MIN)
    b.add_argument("--block-km", type=float, default=BLOCK_KM)
    b.add_argument("--cap", type=int, default=CAP, help="max cities per network in the primary set")
    b.add_argument("--max-diam-km", type=float, default=MAX_DIAM_KM)
    b.add_argument("--min-scored-days", type=int, default=MIN_SCORED_DAYS)
    a = ap.parse_args()
    if a.cmd == "candidates":
        candidates(a.diam_km)
        return 0
    MIN_SITES, K_MAX, TRUTH_MIN, BLOCK_KM = a.min_sites, a.k_max, a.truth_min, a.block_km
    CAP, MAX_DIAM_KM, MIN_SCORED_DAYS = a.cap, a.max_diam_km, a.min_scored_days
    out = Path(a.out) if a.out else P1 / ("panel_proxy" if a.proxy else "panel")
    build(a.proxy, out, a.proxy_diam_km, a.min_site_days, a.sources, a.force_cnemc)
    return 0


if __name__ == "__main__":
    sys.exit(main())
