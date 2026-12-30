"""p1v2_panel.py -- panel builder for Paper 1 v2 (what one reference monitor adds over the best free estimate).

Design: docs/p1v2_DECISION_2026-12-17.md; rules from docs/audit_2026-12-16/p1_review_data_panel.md §9 (with the
decision's changes: city >= 5 merged sites, diameter <= 60 km, >= 180 scored days in 2023-07-01 .. 2026-06-30 (amendment 1),
at most 6 cities per network) and p1_review_design_alternatives.md §4.2-4.4.

RULE CASCADE (each step is counted in rules_cascade.csv)
  R0  sites on disk with data in the window (CNEMC local archive, OpenAQ unit cache, AQS / EEA once fetched)
  R1  reference grade by PROVIDER allow-list (grade "confirmed"); network = family x ISO-3166, asserted
  R2  inside the city unit: GHS-UCDB R2024A urban centre (polygon + 2 km) or, with --proxy,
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
  python scripts/p1v2_panel.py build                 # the real panel: only after the p1v2-spec freeze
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

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p1v2_screens as sc
import p1v2_loaders as pl  # noqa: E402

warnings.filterwarnings("ignore", category=FutureWarning)
REPO = Path(__file__).resolve().parents[1]
P1 = REPO / "data" / "processed" / "p1v2"
CNEMC_RAW = REPO / "data" / "processed" / "cnemc_panel" / "raw"
CNEMC_GAP = REPO / "data" / "processed" / "p1v2" / "raw" / "cnemc_quotsoft"   # second copy of the same platform
CENSUS = REPO / "data" / "processed" / "cnemc_panel" / "openaq_census" / "locations_flat.csv"
UNITS = REPO / "data" / "processed" / "modular" / "openaq_archive" / "units"
GHSL = P1 / "ghsl_ucdb.geojson"
CACHE = P1 / "cache"

MARKS = ("prelim", "t640")                          # per site-day: not validated; from a T640 (p1v2_loaders; plan 9.3)
RULES_VERSION = "p1v2-panel-2026-12-28-r23"      # r22 = code review 22 (frozen plan v2 §11.2 / v1 §2.2 QC)
W0, W1 = pd.Timestamp("2023-07-01"), pd.Timestamp("2026-06-30")      # amendment 1 (2026-12-17)
MIN_HOURS = 18                       # legacy name: 75 % of a 24-h day (DAY_SHARE drives the rule)
DAY_SHARE = 0.75                     # site-day valid if >= 75 % of the local day's hours (18/24, 18/23, 19/25)
MERGE_M = 100.0
DUP = dict(r=0.98, bias=0.05, days=60, km=1.0)
MIN_SITES = 5                        # CLI --min-sites; effective minimum = max(MIN_SITES, K_MAX + TRUTH_MIN)
K_MAX = 1                            # CLI --k-max: most input stations a city must supply beside its truth set
MAX_DIAM_KM = 60.0
MIN_SCORED_DAYS = 180
MIN_SITE_DAYS = 0                    # optional extra floor (CLI); the plan's rule is SITE_SHARE below
SITE_SHARE = 0.5                     # site eligible if >= 50 % valid days in ELIG_W0 .. ELIG_W1 (plan v1 §2.2)
ELIG_W0, ELIG_W1 = pd.Timestamp("2023-07-01"), pd.Timestamp("2026-05-11")
TRUTH_MIN = 3
BLOCK_KM = 2.0
CAP = 6
SEED = 20261217
PROXY_DIAM_KM = 30.0
LOW, HIGH = -5.0, 1000.0             # value < LOW or >= HIGH -> NaN (plan D20: keep small negatives/zeros)
SENTINELS = (-9999.0, -999.0, 9999.0, 999.9)
REPEAT_HIGH, REPEAT_SHARE = 500.0, 0.005   # a value >= 500 repeated in > 0.5 % of a site's hours is a placeholder
DAY_MEAN_MIN = -1.0                  # a day whose mean is < -1 is dropped
ZERO_CLIP_SHARE = 0.01               # flag: share(=0) > 1 % and no negatives, in a network that reports negatives
FLAT_RUN_H = 8                       # decimal-resolution series
FLAT_RUN_H_INT = 24                  # integer-resolution series (rules §9; they were skipped before r22)
LONG_RUN_H = 72
LONG_RUN_SHARE = 0.01
INT_SHARE = 0.98
LEVEL_BAND = (1 / 5, 5.0)            # plan v2 §11.2 (R7) replaces [1/3, 3]
O3_PEAK_LOCAL = (11, 17)
CITY_BUFFER_KM = 2.0                 # plan: UC polygon + 2 km
GHSL_REGION_KM = 75.0                # p1v2_fetch.GHSL_REGION_M: polygons reaching this far from the candidate are clipped
# Stamp conventions. OpenAQ archive stamps are period END (every year file runs 01:00 -> next 00:00 local,
# checked on 21 providers 2026-12-17), so 1 s is taken off before flooring. CNEMC stamps are period END too: the
# platform's notes give 16:00 = mean of 15:00-16:00 (checked 2026-12-25; loaders ledger, section 9).
HOUR_ENDING = {"openaq": True, "cnemc": True}
# Station-hours with no record in our CNEMC archive are read from CNEMC_GAP and counted per site-day in `n_fill`
# (author decision 2026-12-27, Amendment 6). Days with n_fill > 0 are left out in the sensitivity check.
CNEMC_FILL = True

# Direct feeds read through p1v2_loaders. SIMAT is off by default: its clock is open by one hour (see p1v2_loaders).
DIRECT = tuple(s for s in pl.SOURCES if s != "simat")
DEFAULT_SOURCES = ",".join(("cnemc", "openaq") + DIRECT)

# Amendment 10 (2026-12-28): India is out by rule; screens run before the merge; 60 km is measured between stations.
EXCLUDED_ISO = {"IN": "excluded_country"}

# Rule set. "r22" = the frozen plan (v2 §11.2 + v1 §2.2), the default. "legacy" = the rules as coded before review 22,
# kept ONLY as a parity check: `build --rules legacy` must reproduce the pre-review cascade row for row.
RULES = "r22"
_R22 = dict(LOW=-5.0, SENTINELS=(-9999.0, -999.0, 9999.0, 999.9), LEVEL_BAND=(1 / 5, 5.0), SITE_SHARE=0.5,
            HOUR_ENDING={"openaq": True, "cnemc": True}, CNEMC_FILL=True)
_LEGACY = dict(LOW=0.0, SENTINELS=(), LEVEL_BAND=(1 / 3, 3.0), SITE_SHARE=0.0, MIN_SITE_DAYS=180,
               HOUR_ENDING={"openaq": False, "cnemc": False}, CNEMC_FILL=False)


def set_rules(name: str) -> None:
    global RULES
    if name not in ("r22", "legacy"):
        raise ValueError(name)
    RULES = name
    for k, v in (_LEGACY if name == "legacy" else _R22).items():
        globals()[k] = v
    if name == "r22":
        globals()["MIN_SITE_DAYS"] = 0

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
    "SIMAT": ("MX-SIMAT", "confirmed"),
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
    """Hourly bounds: sentinels (-9999, -999, 9999, 999.9) and values < -5 or >= 1000 -> NaN. Small negatives and
    zeros of reference monitors are KEPT (plan D20: zeroing them biases clean sites high)."""
    v = pd.to_numeric(pd.Series(v), errors="coerce").to_numpy(float)
    bad = ((v <= LOW) if RULES == "legacy" else (v < LOW)) | (v >= HIGH)
    for x in SENTINELS:
        bad |= np.isclose(v, x, rtol=0, atol=1e-6)
    return np.where(bad, np.nan, v)


def repeated_high_mask(h: pd.DataFrame) -> np.ndarray:
    """True where a value >= REPEAT_HIGH recurs (same value) in > REPEAT_SHARE of the site's valid hours."""
    v = h.value.to_numpy(float)
    out = np.zeros(len(h), bool)
    hi = np.isfinite(v) & (v >= REPEAT_HIGH)
    if RULES == "legacy" or not hi.any():
        return out
    nvalid = h.groupby("site_id").value.transform("count").to_numpy(float)
    key = pd.Series(np.round(v, 3)).where(hi)
    cnt = key.groupby([h.site_id.to_numpy(), key.to_numpy()]).transform("size").to_numpy(float)
    out[hi] = (cnt[hi] / np.maximum(nvalid[hi], 1)) > REPEAT_SHARE
    return out


def integer_share(v) -> float:
    v = np.asarray(v, float)
    v = v[np.isfinite(v)]
    return float(np.mean(v == np.round(v))) if len(v) else np.nan


def to_local_hourly(df: pd.DataFrame, tz: str, hour_ending: bool = False) -> pd.DataFrame:
    """df: site_id, t_utc (tz-aware), value -> site_id, t_hour (UTC instant of the LOCAL hour's start), t_local
    (naive local hour beginning), value (mean of the records inside that local hour).
    Hours are cut in LOCAL time (correct for +05:30 / +05:45 zones) but keyed by their UTC start, so the repeated
    hour of a DST fall-back day stays two hours. hour_ending=True: stamps mark the END of the averaging period, so
    1 s is taken off before flooring (01:00 -> the 00-01 hour)."""
    d = df.dropna(subset=["t_utc"]).copy()
    t = d.t_utc - pd.Timedelta(seconds=1) if hour_ending else d.t_utc
    ln = t.dt.tz_convert(tz).dt.tz_localize(None)
    fl = ln.dt.floor("h")
    d["t_hour"] = (t - (ln - fl)).dt.floor("s")
    d["t_local"] = fl
    if RULES == "legacy":                              # pre-r22: naive local hours (a DST repeat hour merged)
        g = d.groupby(["site_id", "t_local"], as_index=False, sort=True).agg(value=("value", "mean"),
                                                                            t_hour=("t_hour", "first"))
        return g[["site_id", "t_hour", "t_local", "value"]]
    return d.groupby(["site_id", "t_hour", "t_local"], as_index=False, sort=True)["value"].mean()


def flat_run_mask(h: pd.DataFrame, min_run: int) -> np.ndarray:
    """True for hours inside runs of >= min_run identical consecutive (contiguous) values, per site.
    h must be sorted by site_id, t_hour (t_local is used when t_hour is absent)."""
    v = np.round(h.value.to_numpy(float), 3)
    tc = "t_hour" if ("t_hour" in h and RULES != "legacy") else "t_local"
    tt = h[tc]
    if getattr(tt.dt, "tz", None) is not None:
        tt = tt.dt.tz_convert("UTC").dt.tz_localize(None)
    t = tt.to_numpy("datetime64[h]").astype(np.int64)
    s = h.site_id.to_numpy()
    same = np.zeros(len(h), bool)
    if len(h) > 1:
        same[1:] = (v[1:] == v[:-1]) & (np.diff(t) == 1) & (s[1:] == s[:-1]) & np.isfinite(v[1:])
    rid = np.cumsum(~same)
    ln = np.bincount(rid)[rid]
    return (ln >= min_run) & np.isfinite(v)


def day_hours(dates: pd.Series, tz: str | None) -> pd.Series:
    """Length in hours of each local calendar day (23 / 24 / 25 on DST days; midnight transitions handled)."""
    u = pd.DatetimeIndex(pd.unique(pd.to_datetime(dates)))
    if tz is None or tz == "UTC" or len(u) == 0:
        return pd.Series(24.0, index=dates.index)
    a = u.tz_localize(tz, nonexistent="shift_forward", ambiguous=np.ones(len(u), bool))
    b = (u + pd.Timedelta(days=1)).tz_localize(tz, nonexistent="shift_forward", ambiguous=np.ones(len(u), bool))
    L = pd.Series((b - a) / pd.Timedelta(hours=1), index=u)
    return pd.to_datetime(dates).map(L).astype(float)


def daily_from_hourly(h: pd.DataFrame, tz: str | None = None, day_share: float = DAY_SHARE) -> pd.DataFrame:
    """Local-day means from local hourly values: site_id, date, pm25, n_hours, complete. A day is complete with
    >= day_share of its local hours (ceil: 18/24, 18/23, 19/25); a day whose mean is < DAY_MEAN_MIN is dropped."""
    d = h.dropna(subset=["value"]).copy()
    d["date"] = d.t_local.dt.normalize()
    g = d.groupby(["site_id", "date"]).value.agg(pm25="mean", n_hours="count").reset_index()
    if RULES == "legacy":
        g["complete"] = g.n_hours >= MIN_HOURS
        return g
    need = np.ceil(day_share * day_hours(g.date, tz) - 1e-9)
    g["complete"] = g.n_hours >= need
    return g[~(g.pm25 < DAY_MEAN_MIN)].reset_index(drop=True)


def hourly_to_daily(df: pd.DataFrame, tz: str, integer_network: bool, hour_ending: bool = False, repeated: bool = True):
    """Full per-site chain: QC -> local hourly -> repeated-high placeholders -> flat runs (>= 8 h decimal,
    >= 24 h integer series) -> local day. Returns (daily, stats); stats per site: n_valid_hours, long_run_share
    (share of valid hours in runs >= 72 h), zero_share, neg_share. repeated=False: the caller already took out the
    repeated-high values (China, whose record comes month by month)."""
    d = df.copy()
    d["value"] = qc_values(d.value)
    h = to_local_hourly(d, tz, hour_ending).sort_values(["site_id", "t_hour"]).reset_index(drop=True)
    if repeated:
        h.loc[repeated_high_mask(h), "value"] = np.nan
    if len(h):
        long_ = flat_run_mask(h, LONG_RUN_H)
        flat = flat_run_mask(h, FLAT_RUN_H_INT if integer_network else FLAT_RUN_H)
        v = h.value.to_numpy(float)
        ok = np.isfinite(v)
        if RULES == "legacy":                          # pre-r22: integer nets unchecked; share over all hour rows
            if integer_network:
                flat = np.zeros(len(h), bool)
                long_ = np.zeros(len(h), bool)
            ok = np.ones(len(h), bool)
        g = pd.DataFrame(dict(site_id=h.site_id, ok=ok, lng=long_ & ok, zero=ok & (v == 0), neg=ok & (v < 0)))
        agg = g.groupby("site_id")[["ok", "lng", "zero", "neg"]].sum()
        den = agg.ok.clip(lower=1)
        stats = pd.DataFrame(dict(n_qc_hours=agg.ok, n_valid_hours=agg.ok, long_run_share=agg.lng / den,
                                  zero_share=agg.zero / den, neg_share=agg.neg / den))
        h.loc[flat, "value"] = np.nan
        stats["n_valid_hours"] = h.dropna(subset=["value"]).groupby("site_id").size().reindex(stats.index).fillna(0)
    else:
        stats = pd.DataFrame(columns=["n_qc_hours", "n_valid_hours", "long_run_share", "zero_share", "neg_share"])
    return daily_from_hourly(h, tz), stats


def day_marks(raw: pd.DataFrame, tz: str, hour_ending: bool) -> pd.DataFrame:
    """date, prelim, t640 (0 or 1): does any hour of the local day carry the mark (p1v2_loaders.PRELIM, T640)?"""
    r = raw[raw.value.notna() & (raw["flag"] != 0)] if "flag" in raw else raw.iloc[:0].assign(flag=0)
    t = r.t_utc - pd.Timedelta(seconds=1) if hour_ending else r.t_utc
    d = pd.DataFrame(dict(date=t.dt.tz_convert(tz).dt.tz_localize(None).dt.normalize(), prelim=(r["flag"] & pl.PRELIM) > 0, t640=(r["flag"] & pl.T640) > 0))
    return d.groupby("date", as_index=False).any()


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


def merge_sites(sites: pd.DataFrame, daily: pd.DataFrame, merge_m: float = MERGE_M, dup: dict = DUP,
                priority=None):
    """Within ONE city. Step 1: sites < merge_m apart or at identical coordinates -> one site. Step 2: duplicate
    feeds (r >= dup.r, |bias| < dup.bias, >= dup.days shared complete days, <= dup.km apart). Both steps use
    complete linkage (all pairs must qualify). Keeper = most complete days; the merged site's record is the
    keeper's, gaps filled day by day from the other members in priority order.
    `priority` (optional, per site, higher first) ranks keepers before completeness: the city's majority network
    keeps the merged site, so a minority-provider duplicate never displaces it (one network per city).
    Returns (sites with merged_into/merge_reason, merged daily keyed by keeper id)."""
    s = sites.reset_index(drop=True).copy()
    s["merged_into"] = s.site_id
    s["merge_reason"] = ""
    if len(s) <= 1:
        return s, daily.copy()
    ids = list(s.site_id)
    ncomp = daily[daily.complete].groupby("site_id").size().reindex(ids).fillna(0).to_numpy()
    pri = np.zeros(len(ids)) if priority is None else np.asarray(priority, float)
    order = list(np.lexsort((-ncomp, -pri)))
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
    pk = pd.Series(pri, index=ids).reindex(kid).to_numpy()
    o2 = list(np.lexsort((-nk, -pk)))
    lab2 = _complete_groups(kid, ok2 | np.eye(len(kid), dtype=bool), o2)
    keep2 = {}
    for g in np.unique(lab2):
        mem = [kid[i] for i in o2 if lab2[i] == g]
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


def ghsl_cities(sites: pd.DataFrame, path: Path = GHSL, buffer_km: float = CITY_BUFFER_KM,
                centres: Path | None = None):
    """Assign sites to GHSL urban-centre polygons (+ buffer). The export vectorises around each candidate centre, so
    one urban centre can arrive several times, clipped differently: overlapping polygons are UNIONED into one city
    (r22; a wkb hash only caught byte-identical copies). A polygon reaching GHSL_REGION_KM - 2 from its candidate
    was clipped by the export region: its city's diameter is set to inf (fails R7). Returns (city per site, polygon
    table with city, diameter_km, clipped, n_parts)."""
    from shapely.geometry import Point, shape
    from shapely.ops import unary_union
    from shapely.strtree import STRtree
    gj = json.loads(Path(path).read_text(encoding="utf-8"))
    cpath = centres if centres is not None else P1 / "candidate_centres.csv"
    cxy = {}
    if Path(cpath).exists():
        cc = pd.read_csv(cpath)
        cxy = {str(r.cand_id): (float(r.lat), float(r.lon)) for r in cc.itertuples()}
    raw, clipped = [], []
    for f in gj["features"]:
        if not f.get("geometry"):
            continue
        g = shape(f["geometry"])
        if g.is_empty or g.geom_type not in ("Polygon", "MultiPolygon"):
            continue
        raw.append(g)
        c = cxy.get(str((f.get("properties") or {}).get("cand_id")))
        cl = False
        if c is not None:
            hull = np.asarray(g.convex_hull.exterior.coords)
            cl = float(hav_km(c[0], c[1], hull[:, 1], hull[:, 0]).max()) >= GHSL_REGION_KM - 2.0
        clipped.append(cl)
    merged = unary_union(raw) if raw else None
    parts = [] if merged is None else (list(merged.geoms) if hasattr(merged, "geoms") else [merged])
    rows, polys = [], []
    for g in parts:
        c = g.centroid
        cid = f"uc_{c.y:+07.2f}_{c.x:+08.2f}"
        hull = np.asarray(g.convex_hull.exterior.coords)
        src = [k for k, r in enumerate(raw) if r.intersects(g)]
        cl = any(clipped[k] for k in src)
        rows.append(dict(city=cid, lat=c.y, lon=c.x, n_parts=len(src), clipped=cl,
                         diameter_km=float("inf") if cl else diameter_km(hull[:, 1], hull[:, 0])))
        k = np.cos(np.radians(c.y))
        polys.append(g.buffer(buffer_km / 111.32 / max(k, 0.2)))
    out = pd.Series(index=sites.index, dtype=object)
    if not polys:
        return out, pd.DataFrame(rows, columns=["city", "lat", "lon", "n_parts", "clipped", "diameter_km"])
    tree = STRtree(polys)
    for i, r in sites.iterrows():
        p = Point(r.lon, r.lat)
        hit = [j for j in tree.query(p) if polys[j].contains(p)]
        if hit:                                          # buffers of two centres can overlap: nearest polygon wins
            j = min(hit, key=lambda j: parts[j].distance(p))
            out.loc[i] = rows[j]["city"]
    return out, pd.DataFrame(rows)


# ── sources ───────────────────────────────────────────────────────────────────────────────────
def ucdb_cities(sites: pd.DataFrame, path: Path | None = None, buffer_km: float = CITY_BUFFER_KM):
    """The frozen city unit: GHS-UCDB R2024A urban centre + 2 km. A site inside two buffers goes to the nearer
    polygon. Returns (city per site, table with city, diameter_km of the unbuffered polygon)."""
    import geopandas as gpd
    import pyogrio
    from shapely.geometry import Point
    if path is None:
        path = next(iter(sorted((P1 / "raw" / "ucdb").glob("**/*.gpkg"))), None)
    if path is None or not Path(path).exists():
        raise SystemExit("GHS-UCDB R2024A missing: run `p1v2_fetch2.py ucdb` or use --proxy")
    lay = next((n for n, t in pyogrio.list_layers(path) if t and "Polygon" in str(t)), None)
    U = gpd.read_file(path, layer=lay)
    U = U.to_crs(4326)
    idc = next(c for c in U.columns if re.match(r"ID_UC_G0|ID_HDC_G0|ID_UC", c, re.I))
    out = pd.Series(index=sites.index, dtype=object)
    rows = {}
    tree = U.sindex
    for i, r in sites.iterrows():
        kx, ky = 111.32 * np.cos(np.radians(r.lat)), 111.32
        b = (r.lon - buffer_km / kx, r.lat - buffer_km / ky, r.lon + buffer_km / kx, r.lat + buffer_km / ky)
        best = None
        for j in tree.query(_box(*b)):
            g = U.geometry.iloc[j]
            q = _nearest(g, Point(r.lon, r.lat), kx, ky)
            if q <= buffer_km and (best is None or q < best[0]):
                best = (q, j)
        if best is not None:
            j = best[1]
            cid = f"uc_{int(float(U[idc].iloc[j]))}"
            out.loc[i] = cid
            if cid not in rows:
                hull = np.asarray(U.geometry.iloc[j].convex_hull.exterior.coords)
                rows[cid] = dict(city=cid, diameter_km=diameter_km(hull[:, 1], hull[:, 0]))
    return out, pd.DataFrame(list(rows.values()), columns=["city", "diameter_km"])


def _box(x0, y0, x1, y1):
    from shapely.geometry import box
    return box(x0, y0, x1, y1)


def _nearest(g, p, kx: float, ky: float) -> float:
    """Distance (km) of a point to a lon/lat polygon in the local equirectangular frame; 0 inside."""
    from shapely.affinity import affine_transform
    m = [kx, 0, 0, ky, -kx * p.x, -ky * p.y]
    return affine_transform(g, m).distance(affine_transform(p, m))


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
    return pd.DataFrame(dict(site_id=f.site_id, src="openaq", name=f["name"], src_id=f.loc_id.astype(int).astype(str),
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
    u = d.units.astype(str)
    d = d[u.str.contains("g/m", regex=False) & ~u.str.lower().str.contains("mg/m", regex=False)]   # µg/m³ only
    return pd.DataFrame({"t_utc": parse_utc(d.datetime), "value": pd.to_numeric(d.value, errors="coerce")})


def _cnemc_key() -> dict:
    k = dict(rules=RULES_VERSION, ruleset=RULES, low=LOW, high=HIGH, sentinels=list(SENTINELS), repeat=REPEAT_HIGH,
                       day_share=DAY_SHARE, day_mean_min=DAY_MEAN_MIN, flat_int=FLAT_RUN_H_INT, flat_dec=FLAT_RUN_H,
                long=LONG_RUN_H, hour_ending=HOUR_ENDING["cnemc"])
    if CNEMC_FILL:                                             # the legacy key stays as it was
        k["fill"] = {f.name: sha256(f) for f in sorted(CNEMC_GAP.glob("china_sites_*.csv"))}
    return k


CNEMC_COLS = ["station_id", "lat", "lon", "pm25", "o3", "datetime_utc"]


def _cnemc_month(mth: str) -> pd.DataFrame:
    """One stored CST month, duplicates kept. With hour-ending stamps the 1st 00:00 is the last hour of the month
    before, so it is moved there: dropped here, and the next file's 1st 00:00 is appended. With CNEMC_FILL the
    station-hours absent from the archive are added from the second copy, marked fill=True."""
    f = CNEMC_RAW / f"{mth}.parquet"
    d = pd.read_parquet(f, columns=CNEMC_COLS) if f.exists() else _cnemc_empty()
    if not HOUR_ENDING["cnemc"]:
        return d

    def wall(x):
        w = pd.to_datetime(x.datetime_utc)
        return w.dt.tz_localize(None) if w.dt.tz is not None else w
    p = pd.Period(mth, "M")
    d = d[wall(d) > p.start_time]
    nxt = CNEMC_RAW / f"{(p + 1).strftime('%Y-%m')}.parquet"
    if nxt.exists():
        e = pd.read_parquet(nxt, columns=CNEMC_COLS)
        d = pd.concat([d, e[wall(e) == (p + 1).start_time]], ignore_index=True)
    if CNEMC_FILL:
        x = _cnemc_fill(p, d.assign(t=wall(d)))
        if len(x):
            d = pd.concat([d.assign(fill=False), x], ignore_index=True)
    return d


def _cnemc_empty() -> pd.DataFrame:
    return pd.DataFrame(dict(station_id=pd.Series(dtype=object), lat=pd.Series(dtype=float), lon=pd.Series(dtype=float),
                             pm25=pd.Series(dtype=float), o3=pd.Series(dtype=float),
                             datetime_utc=pd.Series(dtype="datetime64[ns, UTC]")))


def _cnemc_fill(p: pd.Period, d: pd.DataFrame) -> pd.DataFrame:
    """PM2.5 of the second copy (CNEMC_GAP, same platform, same stamps) for the station-hours of month p with no
    record in `d`. A record of ours always wins, also when it is blank: a blank is what the platform published.
    Coordinates come from our own archive (this month, else the month before); a station we have never held is left
    out, because the second copy gives no position. Ozone is not taken."""
    days = pd.date_range(p.start_time, (p + 1).start_time)                       # last one only for its 00:00
    fs = [CNEMC_GAP / f"china_sites_{t:%Y%m%d}.csv" for t in days]
    fs = [f for f in fs if f.exists()]
    if not fs:
        return pd.DataFrame()
    parts = []
    for f in fs:
        x = pd.read_csv(f, encoding="utf-8-sig")
        x = x[x.type == "PM2.5"].drop(columns="type").melt(["date", "hour"], var_name="station_id", value_name="pm25")
        parts.append(x.dropna(subset=["pm25"]))
    x = pd.concat(parts, ignore_index=True)
    x["t"] = pd.to_datetime(x.date.astype(str), format="%Y%m%d") + pd.to_timedelta(x.hour.astype(int), unit="h")
    x = x[(x.t > p.start_time) & (x.t <= (p + 1).start_time)]
    if x.duplicated(["station_id", "t"]).any():
        raise AssertionError(f"cnemc fill {p}: a station-hour appears twice in the second copy")
    have = pd.MultiIndex.from_frame(d[["station_id", "t"]].astype({"t": "datetime64[ns]"}))
    x = x[~pd.MultiIndex.from_frame(x[["station_id", "t"]].astype({"t": "datetime64[ns]"})).isin(have)]
    pos = [d[["station_id", "lat", "lon"]]]
    prev = CNEMC_RAW / f"{(p - 1).strftime('%Y-%m')}.parquet"
    if prev.exists():
        pos.append(pd.read_parquet(prev, columns=["station_id", "lat", "lon"]))
    pos = [q.dropna().groupby("station_id")[["lat", "lon"]].median() for q in pos]
    xy = pos[0] if len(pos) == 1 else pos[0].combine_first(pos[1])
    x = x[x.station_id.isin(xy.index)]
    return pd.DataFrame(dict(station_id=x.station_id, lat=x.station_id.map(xy.lat), lon=x.station_id.map(xy.lon),
                             pm25=x.pm25.astype(float), o3=np.nan, datetime_utc=x.t.dt.tz_localize("UTC"),
                             fill=True)).reset_index(drop=True)


def _fill_hours(d: pd.DataFrame) -> pd.DataFrame:
    """Hours per site and local day that came from the second copy (hour-ending stamps, China Standard Time)."""
    x = d[d.fill.astype(bool) & np.isfinite(qc_values(d.pm25))]
    day = (x.t_utc - pd.Timedelta(seconds=1)).dt.tz_convert("Asia/Shanghai").dt.tz_localize(None).dt.floor("D")
    return x.assign(date=day).groupby(["site_id", "date"]).size().rename("n_fill").reset_index()


def _cnemc_scan(months: list[str]):
    """First reading of the archive: per station its position, its median over the whole record, and the values >= 500 that fill
    more than 0.5 % of all its hours (placeholders)."""
    cnt, pos = [], []
    for mth in months:
        d = _cnemc_month(mth)[["station_id", "lat", "lon", "pm25", "datetime_utc"]].drop_duplicates()
        if d.empty:
            continue
        v = pd.Series(np.round(qc_values(d.pm25), 3))
        cnt.append(v.groupby([d.station_id.astype(str).to_numpy(), v.to_numpy()]).size())
        pos.append(d.groupby(d.station_id.astype(str))[["lat", "lon"]].median())
    c = pd.concat(cnt).groupby(level=[0, 1]).sum().rename_axis(["s", "v"]).rename("n").reset_index()
    tot = c.groupby("s").n.transform("sum")
    med = c[c.groupby("s").n.cumsum() >= tot / 2].groupby("s").v.first()
    rep = c[(c.v >= REPEAT_HIGH) & (c.n > REPEAT_SHARE * tot)][["s", "v"]]
    return pd.concat(pos).groupby(level=0).median(), med, pd.MultiIndex.from_frame(rep)


def _cnemc_mask(d: pd.DataFrame, med: pd.Series, rep: pd.MultiIndex, city: pd.Series | None) -> np.ndarray:
    """Hours of one month to remove: placeholders, and hours far above the station's median that no neighbour shares."""
    v, s = np.round(qc_values(d.pm25), 3), d.station_id.astype(str)
    out = np.asarray(pd.MultiIndex.from_arrays([s, v]).isin(rep))
    if city is None:
        return out
    h = pd.DataFrame(dict(site_id=s.to_numpy(), value=np.where(out, np.nan, v), hour=(d.t_utc - pd.Timedelta(seconds=1)).dt.floor("h").to_numpy(),
                          city=s.map(city).to_numpy()))
    hot = h.value > np.maximum(sc.HIGH_ABS, sc.HIGH_REL * h.site_id.map(med))
    for (c, _), g in h[h.city.isin(h.city[hot].dropna()) & h.hour.isin(h.hour[hot])].groupby(["city", "hour"]):
        out[g.index.to_numpy()] |= sc.relative_high(g, med)
    return out


def cnemc_pass(months: list[str] | None = None, force: bool = False, city_of=None, unit: str = "") -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """One pass over the local CNEMC archive (window months; stored month = CST month). Returns
    (stations, daily, o3_by_local_hour). Each month runs the SAME QC chain as the other sources (hourly_to_daily:
    bounds, sentinels, repeated highs, flat runs, day rule); the network is integer-resolution unless the month's
    median station integer share is < INT_SHARE. Runs crossing a month boundary are counted per month (a 72-h run
    split at the boundary may be under-counted). Cached under data/processed/p1v2/cache/ with the QC parameters;
    a cache built under other parameters is rebuilt, never reused (gotcha #109). city_of(stations) -> city per station, for
    the rule that compares a station with its neighbours; unit names it in the cache key."""
    CACHE.mkdir(parents=True, exist_ok=True)
    fs, fd, fo = CACHE / "cnemc_stations.parquet", CACHE / "cnemc_daily.parquet", CACHE / "cnemc_o3hour.parquet"
    fk = CACHE / f"cnemc_cache_key{'_legacy' if RULES == 'legacy' else ''}.json"
    if RULES == "legacy":
        fs, fd, fo = (x.with_name(x.stem + "_legacy.parquet") for x in (fs, fd, fo))
    key = _cnemc_key() if RULES == "legacy" else {**_cnemc_key(), "neighbours": unit if city_of else None}
    key_ok = fk.exists() and json.loads(fk.read_text(encoding="utf-8")) == json.loads(json.dumps(key))
    if not force and key_ok and fs.exists() and fd.exists() and fo.exists():
        return pd.read_parquet(fs), pd.read_parquet(fd), pd.read_parquet(fo)
    if not key_ok and fs.exists():
        print("  cnemc: cache built under other QC parameters -> rebuilding", flush=True)
    months = months or [p.strftime("%Y-%m") for p in pd.period_range(W0, W1, freq="M")]
    st, dl, o3, stats, dup_rows, n_rows = [], [], [], [], 0, 0
    if RULES != "legacy":
        have = [m for m in months if (CNEMC_RAW / f"{m}.parquet").exists() or CNEMC_FILL]
        pos, med, rep = _cnemc_scan(have)
        city = None if city_of is None else city_of(pos.reset_index(names="station_id").assign(iso="CN")).set_axis(pos.index)
    for mth in months:
        f = CNEMC_RAW / f"{mth}.parquet"
        d = _cnemc_month(mth) if f.exists() or CNEMC_FILL else pd.DataFrame()
        if d.empty:
            print(f"  cnemc {mth}: missing", flush=True)
            continue
        n_rows += len(d)
        n0 = len(d)
        d = d.drop_duplicates()                                    # exact duplicate rows (~35 %)
        dup_rows += n0 - len(d)
        d["t_utc"] = cnemc_stored_to_utc(d.datetime_utc)
        if RULES != "legacy":
            d = d.reset_index(drop=True)
            d.loc[_cnemc_mask(d, med, rep, city), "pm25"] = np.nan
        d["site_id"] = "cnemc:" + d.station_id.astype(str)
        st.append(d.groupby("site_id").agg(lat=("lat", "median"), lon=("lon", "median"),
                                           n=("pm25", "count"), nint=("pm25", lambda v: int((v == v.round()).sum()))))
        ish = (st[-1].nint / st[-1].n.clip(lower=1)).median()
        dd, stt = hourly_to_daily(d[["site_id", "t_utc"]].assign(value=d.pm25.to_numpy()), "Asia/Shanghai",
                                  integer_network=bool(ish >= INT_SHARE), hour_ending=HOUR_ENDING["cnemc"], repeated=RULES == "legacy")
        if CNEMC_FILL:
            if "fill" in d:
                dd = dd.merge(_fill_hours(d), on=["site_id", "date"], how="left")
            dd["n_fill"] = dd.n_fill.fillna(0).astype(int) if "n_fill" in dd else 0
        dl.append(dd)
        stats.append(stt.assign(n_lng=stt.long_run_share * stt.n_qc_hours, n_zero=stt.zero_share * stt.n_qc_hours,
                                n_neg=stt.neg_share * stt.n_qc_hours))
        oo = d.dropna(subset=["o3"])
        tb = oo.t_utc - pd.Timedelta(seconds=1) if HOUR_ENDING["cnemc"] else oo.t_utc
        oo = oo.assign(hl=tb.dt.tz_convert("Asia/Shanghai").dt.hour)               # hour beginning
        o3.append(oo.groupby("hl").o3.agg(["sum", "count"]))
        print(f"  cnemc {mth}: {n0:,} rows, {n0 - len(d):,} exact duplicates"
              + (f", {int(d.fill.sum()):,} hours from the second copy" if "fill" in d else ""), flush=True)
    S = pd.concat(st).groupby(level=0).agg(lat=("lat", "median"), lon=("lon", "median"), n=("n", "sum"),
                                           nint=("nint", "sum")).reset_index()
    S["int_share"] = S.nint / S.n.clip(lower=1)
    T = pd.concat(stats).groupby(level=0)[["n_qc_hours", "n_lng", "n_zero", "n_neg"]].sum()
    den = T.n_qc_hours.clip(lower=1)
    for c, n in (("long_run_share", "n_lng"), ("zero_share", "n_zero"), ("neg_share", "n_neg")):
        S[c] = S.site_id.map(T[n] / den).fillna(0.0)
    S.attrs = {}
    D = pd.concat(dl, ignore_index=True)
    ndup = int(D.duplicated(["site_id", "date"]).sum())
    if ndup:                                                    # a local day split across two stored months
        raise AssertionError(f"cnemc: {ndup} site-days split across month files; merge them before scoring")
    O = pd.concat(o3).groupby(level=0).sum()
    O = pd.DataFrame({"hour_local": O.index, "o3_mean": O["sum"] / O["count"]})
    meta = dict(rows=n_rows, exact_duplicate_rows=dup_rows)
    S["dup_rows_share_archive"] = dup_rows / max(n_rows, 1)
    for x, p_ in ((S, fs), (D, fd), (O, fo)):
        _atomic_parquet(x, p_)
    _atomic_text(json.dumps(key), fk)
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


# ── screens ───────────────────────────────────────────────────────────────────────────────────
def city_cams() -> dict:
    """City -> daily CAMS PM2.5 (raw, model values), for the malfunction screen."""
    import p1v2_drivers as dr
    if not dr.OUT.exists():
        raise SystemExit(f"{dr.OUT} is missing: the malfunction screen needs the daily CAMS table (p1v2_drivers.py build)")
    d = pd.read_parquet(dr.OUT, columns=["city", "date", "cams_pm25"])
    return {c: g.set_index("date").cams_pm25 for c, g in d.groupby("city")}


def drop_high(raws: dict, ending: pd.Series) -> None:
    """Station-relative high rule on the hourly records of one city, in place."""
    h = pd.concat([pd.DataFrame(dict(site_id=s, value=qc_values(r.value),
                                     hour=(r.t_utc - pd.Timedelta(seconds=int(ending[s]))).dt.floor("h"))) for s, r in raws.items()],
                  ignore_index=True)
    bad, i = sc.relative_high(h), 0
    for s, r in raws.items():
        m = bad[i:i + len(r)]
        i += len(r)
        if m.any():
            raws[s] = r.assign(value=np.where(m, np.nan, r.value))


def screen_city(g: pd.DataFrame, daily: pd.DataFrame, cams: pd.Series | None, malfunction: bool = True) -> pd.Series:
    """site_id -> 'malfunction', 'step' or ''. The correlations are not kept: they would be PM2.5 statistics of a network that
    may still be unscored."""
    ids = g.site_id.tolist()
    D = dist_matrix(g.lat, g.lon)
    out = pd.Series("", index=ids)
    s = sc.steps(daily, ids, D)
    out[s.site_id[s["drop"]]] = "step"
    if malfunction:
        m = sc.malfunction(daily, ids, D, cams)
        out[m.site_id[m["drop"]]] = "malfunction"
    return out


# ── build ─────────────────────────────────────────────────────────────────────────────────────
def build(proxy: bool, out: Path, diam_proxy: float = PROXY_DIAM_KM, min_site_days: int = MIN_SITE_DAYS,
          limit_sources: str = DEFAULT_SOURCES, force_cnemc: bool = False, malfunction: bool = True) -> pd.DataFrame:
    if (Path(out) / "assignment.json").exists():
        raise SystemExit(f"{out} is already assigned and sealed: build a new panel in another folder")
    t0 = time.time()
    cams = city_cams() if malfunction and not proxy and RULES != "legacy" else None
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
        CS, CD, CO = cnemc_pass(force=force_cnemc, city_of=(lambda s: proxy_cities(s, diam_proxy)) if proxy else (lambda s: ucdb_cities(s)[0]),
                                unit=f"proxy {diam_proxy:g} km" if proxy else "ucdb")
        CS = CS.assign(src="cnemc", provider="CNEMC", iso="CN", src_id=CS.site_id.str[6:])
        parts.append(CS[["site_id", "src", "src_id", "provider", "iso", "lat", "lon", "int_share",
                         "long_run_share", "zero_share", "neg_share"]])
    else:
        CD, CO = pd.DataFrame(), None
    if "openaq" in srcs:
        O = openaq_sites()
        O = O[O.cached_years.map(len) > 0]
        rep = pl.replaced_by_direct(label_sites(O.reset_index(drop=True)), srcs).to_numpy()
        if rep.any():
            print(f"  openaq: {int(rep.sum()):,} sites left out, their network is read from its own feed", flush=True)
        parts.append(O[~rep][["site_id", "src", "src_id", "provider", "name", "iso", "lat", "lon", "cached_years"]])
    for s in pl.SOURCES:
        if s in srcs:
            parts.append(pl.cached_sites(s)[pl.SITE_COLS + ["file"]])
    S = pd.concat(parts, ignore_index=True)
    S["status"], S["reason"] = "kept", ""
    S["siting_class"] = S.siting_class.astype(object) if "siting_class" in S else np.nan
    if RULES != "legacy" and "name" in S:                 # Japan and Korea publish the type; OpenAQ does not carry it
        S["siting_class"] = S.siting_class.fillna(sc.station_class(S))
    S = label_sites(S)
    step("R0", "sites on disk with data in the window", S)

    def drop(mask, reason):
        S.loc[mask & (S.status == "kept"), ["status", "reason"]] = ["dropped", reason]

    # R1 reference allow-list + asserted labels
    drop(S.family.isna(), "not_reference:" + "")
    S.loc[S.reason == "not_reference:", "reason"] = "not_reference"
    drop(S.grade == "invalid_iso", "invalid_iso")
    drop(S.grade == "review", "grade_review")
    if RULES != "legacy":
        for iso, why in EXCLUDED_ISO.items():
            drop(S.iso == iso, why)
        # MonitorAr gives all stations of Rio one point: without a position of its own a station cannot be used or merged
        drop((S.src == "monitorar") & (S.groupby(["src", "lat", "lon"]).site_id.transform("size") >= 3), "no_own_position")
    K = S[S.status == "kept"]
    assert_network_labels(K)
    step("R1", "reference allow-list (confirmed grade), ISO-3166 network labels", K, nets=K.network.nunique())

    # R2 city unit
    if proxy:
        S.loc[K.index, "city"] = proxy_cities(K, diam_proxy)
        unit_note = f"PROXY: complete-linkage <= {diam_proxy:g} km within ISO"
        polys = None
    else:
        S.loc[K.index, "city"], polys = ucdb_cities(K)
        unit_note = f"GHS-UCDB R2024A urban centre + {CITY_BUFFER_KM:g} km"
        drop(S.city.isna(), "outside_urban_centre")
    # one ISO per city: minority-ISO sites dropped, never relabelled
    K = S[S.status == "kept"]
    maj = K.groupby("city").iso.agg(lambda s: s.mode().iloc[0])
    drop(S.city.notna() & (S.iso != S.city.map(maj)), "iso_mismatch_in_city")
    K = S[S.status == "kept"]
    assert_network_labels(K)
    # one network per city (decision: one network = one cluster): the majority network by site count (ties: the
    # label first in sort order) keeps the city; other networks' sites go into the merge with lower keeper
    # priority (a duplicate is absorbed, listed) and any left after the merge are dropped (R3).
    def _maj(x):
        vc = x.value_counts()
        return sorted(vc.index[vc == vc.max()])[0]
    city_net = K.groupby("city").network.agg(_maj)
    S["city_network"] = S.city.map(city_net)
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
    for r in K[K.src.isin(pl.SOURCES)].itertuples():
        ishare[r.site_id] = integer_share(qc_values(pl.cached_hourly(r.src, r.file).value))
    old = pd.to_numeric(S["int_share"]) if "int_share" in S else pd.Series(np.nan, index=S.index)
    S["int_share"] = S.site_id.map(ishare).astype(float).fillna(old)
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
        raws = {}
        for r in g[g.src != "cnemc"].itertuples():
            raw = (pl.cached_hourly(r.src, r.file) if r.src in pl.SOURCES
                   else openaq_load(r.src_id, list(r.cached_years)))
            if len(raw):
                raws[r.site_id] = raw
        if RULES != "legacy" and raws:
            drop_high(raws, g.set_index("site_id").src.map({**pl.HOUR_ENDING, **HOUR_ENDING}))
        for r in g[g.site_id.isin(list(raws))].itertuples():
            raw = raws[r.site_id]
            ending = {**pl.HOUR_ENDING, **HOUR_ENDING}[r.src]
            dd, stt = hourly_to_daily(raw.assign(site_id=r.site_id), tz, net_int.get(r.network, False), hour_ending=ending)
            dm = day_marks(raw, tz, ending).set_index("date")
            daily_parts.append(dd.assign(**{c: dd.date.map(dm[c]).eq(True).astype(int) for c in MARKS}))
            stat_parts.append(stt)
    if len(CD):
        cn_ids = set(S[(S.status == "kept") & (S.src == "cnemc")].site_id)
        daily_parts.append(CD[CD.site_id.isin(cn_ids)])
    DAILY = pd.concat(daily_parts, ignore_index=True)
    DAILY = DAILY[(DAILY.date >= W0) & (DAILY.date <= W1)]
    STATS = (pd.concat(stat_parts) if stat_parts
             else pd.DataFrame(columns=["long_run_share", "zero_share", "neg_share"]))
    for c in ("long_run_share", "zero_share", "neg_share"):
        old = S[c] if c in S else pd.Series(np.nan, index=S.index)
        S[c] = S.site_id.map(STATS[c]).fillna(old).fillna(0.0)
    drop(~S.site_id.isin(DAILY.site_id.unique()) & S.city.notna(), "no_data_in_window")

    if RULES != "legacy":                                 # before the merge, so that no bad record becomes part of a good one
        mean_ = DAILY[DAILY.complete].groupby("site_id").pm25.mean()
        drop(S.long_run_share > LONG_RUN_SHARE, "flat_runs_ge72h")
        cm = S[S.status == "kept"].assign(m=S.site_id.map(mean_)).groupby("city").m.median()
        ratio = S.site_id.map(mean_) / S.city.map(cm)
        drop(S.city.notna() & ratio.notna() & ~ratio.between(*LEVEL_BAND), "level_outside_fifth_to_5x")
        why = pd.concat([screen_city(g, DAILY[DAILY.site_id.isin(g.site_id)], None if cams is None else cams.get(city), malfunction)
                         for city, g in S[S.status == "kept"].groupby("city")])
        for reason in ("malfunction", "step"):
            drop(S.site_id.isin(why.index[why == reason]), reason)
        K = S[S.status == "kept"]
        step("R3", f"QC before the merge: flat runs, level [{LEVEL_BAND[0]:.3g}, {LEVEL_BAND[1]:g}], malfunction, step", K,
             K.city.nunique(), K.network.nunique())

    # merge, per city
    S["merged_into"], S["merge_reason"] = S.site_id, ""
    merged_daily = []
    for city, g in S[S.status == "kept"].groupby("city"):
        m, md = merge_sites(g[["site_id", "lat", "lon"]], DAILY[DAILY.site_id.isin(g.site_id)],
                            priority=None if RULES == "legacy"
                            else (g.network == g.city_network).astype(int).to_numpy())
        S.loc[g.index, "merged_into"] = m.merged_into.to_numpy()
        S.loc[g.index, "merge_reason"] = m.merge_reason.to_numpy()
        merged_daily.append(md)
    MD = pd.concat(merged_daily, ignore_index=True)
    drop(S.merged_into != S.site_id, "merged")
    if RULES != "legacy":
        drop(S.city.notna() & (S.network != S.city_network), "minority_network_in_city")
    K = S[S.status == "kept"]
    step("R3" if RULES == "legacy" else "R4", "merge < 100 m / identical coords; duplicate feed (<= 1 km)"
         + ("" if RULES == "legacy" else "; one network per city"), K,
         K.city.nunique(), K.network.nunique())

    # R4 QC (legacy), zero-clip flag and ozone phase
    long_ex = S.long_run_share > LONG_RUN_SHARE                        # every network (rules §9; r22)
    if RULES == "legacy":
        long_ex &= ~S.network.map(net_int).fillna(False).astype(bool)
    drop(long_ex, "flat_runs_ge72h")
    if RULES == "legacy":                       # pre-r22: a site with no complete day fell here (mislabelled)
        mean_ = MD[MD.complete].groupby("site_id").pm25.mean()
        S["mean_pm25"] = S.site_id.map(mean_)
        cm = S[S.status == "kept"].groupby("city").mean_pm25.median()
        ratio = S.mean_pm25 / S.city.map(cm)
        drop(S.city.notna() & ~ratio.between(*LEVEL_BAND), "level_outside_third_to_3x")
    neg_net = S[S.status == "kept"].groupby("network").neg_share.max() > 0        # network reports negatives
    S["zero_clip"] = (S.zero_share > ZERO_CLIP_SHARE) & (S.neg_share == 0) & S.network.map(neg_net).fillna(False).astype(bool)
    drop(S.network.map(lambda n: not o3_ok.get(n, True)), "network_ozone_phase")
    K = S[S.status == "kept"]
    step("R4" if RULES == "legacy" else "R4b", f"QC (flat runs >= 72 h, level band [{LEVEL_BAND[0]:.3g}, {LEVEL_BAND[1]:g}], O3 phase)"
         if RULES == "legacy" else "ozone phase of the network", K,
         K.city.nunique(),
         K.network.nunique())

    # R5 completeness
    nc = MD[MD.complete].groupby("site_id").size()
    S["complete_days"] = S.site_id.map(nc).fillna(0).astype(int)
    ne = MD[MD.complete & (MD.date >= ELIG_W0) & (MD.date <= ELIG_W1)].groupby("site_id").size()
    n_elig = (ELIG_W1 - ELIG_W0).days + 1
    S["elig_share"] = S.site_id.map(ne).fillna(0) / n_elig
    if SITE_SHARE > 0:
        drop(S.elig_share < SITE_SHARE, f"lt_{SITE_SHARE:g}_valid_day_share")
    if min_site_days:
        drop(S.complete_days < min_site_days, f"lt_{min_site_days}_complete_days")
    K = S[S.status == "kept"]
    step("R5", (f">= {MIN_HOURS} h/day; site >= {min_site_days} complete days" if RULES == "legacy" else
                f">= {DAY_SHARE:.0%} of local-day hours; site >= {SITE_SHARE:.0%} valid days "
                f"{ELIG_W0.date()}..{ELIG_W1.date()}"), K, K.city.nunique(), K.network.nunique())

    # city table
    rows = []
    for city, g in K.groupby("city"):
        net = g.network.value_counts()
        diam = diameter_km(g.lat.to_numpy(), g.lon.to_numpy())              # between stations (Amendment 10, M1)
        outline = np.nan
        if polys is not None and city in set(polys.city):
            outline = float(polys.set_index("city").at[city, "diameter_km"])
            if RULES == "legacy":
                diam = max(diam, outline)
        d = MD[MD.site_id.isin(g.site_id)]
        sd = scored_days(d, g, TRUTH_MIN, BLOCK_KM)
        rows.append(dict(city=city, iso=g.iso.iloc[0], network=net.index[0], n_networks=len(net),
                         network_share=float(net.iloc[0] / len(g)), n_sites=len(g), diameter_km=round(diam, 2), outline_diameter_km=round(outline, 2),
                         scored_days=len(sd), lat=g.lat.mean(), lon=g.lon.mean(), tz=cen.at[city, "tz"],
                         integer_network=net_int.get(net.index[0]), unit=("proxy" if proxy else "ucdb"),
                         n_zero_clip=int(g.zero_clip.sum())))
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
    BR = pd.concat([pl.cached_breaks(s) for s in pl.SOURCES if s in srcs] or [pd.DataFrame(columns=["site_id", "t"])])
    BR = BR.assign(site_id=BR.site_id.map(S.set_index("site_id").merged_into).fillna(BR.site_id))      # a merged record changes with any of its parts
    written = []
    for c in keep_c:
        ids = S[(S.city == c) & (S.status == "panel")].site_id
        d = MD[MD.site_id.isin(ids)].sort_values(["site_id", "date"]).assign(city=c)
        p = out / "daily" / f"{re.sub(r'[^A-Za-z0-9_+.-]', '_', c)}.parquet"
        if RULES != "legacy":                               # hours from the second CNEMC copy; 0 for every other source
            d["n_fill"] = d["n_fill"].fillna(0).astype(int) if "n_fill" in d else 0
            for m in MARKS:                                 # a merged station's day carries the marks of the record it came from
                d[m] = d[m].fillna(0).astype(int) if m in d else 0
            d["period"] = 0                                 # periods between documented changes of a station (plan 3.3)
            for s_, b_ in BR[BR.site_id.isin(ids)].groupby("site_id"):
                m_ = d.site_id == s_
                d.loc[m_, "period"] = sc.period_of(d.date[m_], b_.t.dt.tz_convert(cen.at[c, "tz"]).dt.tz_localize(None))
        _atomic_parquet(d[["city", "site_id", "date", "pm25", "n_hours", "complete"]
                          + (["n_fill", *MARKS, "period"] if RULES != "legacy" else [])], p)
        written.append(p)
    # a daily file left by an earlier build (a city that no longer qualifies) would sit beside the new panel,
    # outside the manifest, and be read by anything that globs daily/ (found in review 22: px_SG_+001.36_+0103.82)
    for f in (out / "daily").glob("*.parquet"):
        if f not in written:
            f.unlink()
            print(f"  removed stale daily file {f.name}", flush=True)
    scols = ["site_id", "src", "src_id", "provider", "family", "grade", "iso", "network", "lat", "lon", "city",
             "city_network", "status", "reason", "merged_into", "merge_reason", "int_share", "long_run_share",
             "zero_share", "neg_share", "zero_clip", "complete_days", "elig_share"]
    S2 = S.reindex(columns=scols + ["siting_class"])
    _atomic_csv(S2, out / "sites.csv")
    # per-city site list of the panel: coordinates + the declared siting class (EEA, AQS; the others give none).
    # The level screen's site means stay in memory: a stored mean would mark an untouched network as scored (12.1).
    CSI = S2[(S2.status == "panel") & S2.city.isin(keep_c)][["city", "site_id", "network", "lat", "lon",
                                                           "siting_class", "complete_days"]]
    _atomic_csv(CSI.sort_values(["city", "site_id"]), out / "city_sites.csv")
    _atomic_csv(CT, out / "cities.csv")
    _atomic_csv(NT, out / "networks.csv")
    CC = pd.DataFrame(casc)
    _atomic_csv(CC, out / "rules_cascade.csv")
    files = [out / f for f in ("sites.csv", "city_sites.csv", "cities.csv", "networks.csv", "rules_cascade.csv")] + written
    man = dict(rules_version=RULES_VERSION, rules=RULES, built_utc=pd.Timestamp.now("UTC").isoformat(), unit=unit_note,
               window=[str(W0.date()), str(W1.date())],
               params=dict(day_share=DAY_SHARE, site_share=SITE_SHARE,
                           elig_window=[str(ELIG_W0.date()), str(ELIG_W1.date())], sentinels=list(SENTINELS),
                           repeat_high=REPEAT_HIGH, repeat_share=REPEAT_SHARE, day_mean_min=DAY_MEAN_MIN,
                           flat_run_h_int=FLAT_RUN_H_INT, level_band=list(LEVEL_BAND), city_buffer_km=CITY_BUFFER_KM,
                           hour_ending=HOUR_ENDING, cnemc_fill=CNEMC_FILL,
                           malfunction_screen=cams is not None, excluded_iso=sorted(EXCLUDED_ISO), zero_clip_share=ZERO_CLIP_SHARE,
                           min_hours=MIN_HOURS, merge_m=MERGE_M, dup=DUP, min_sites=MIN_SITES, k_max=K_MAX,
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
    global MIN_SITES, K_MAX, TRUTH_MIN, BLOCK_KM, CAP, MAX_DIAM_KM, MIN_SCORED_DAYS, SITE_SHARE
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("candidates")
    c.add_argument("--diam-km", type=float, default=PROXY_DIAM_KM)
    b = sub.add_parser("build")
    b.add_argument("--proxy", action="store_true", help="proxy city unit (complete linkage), NOT the GHSL unit")
    b.add_argument("--proxy-diam-km", type=float, default=PROXY_DIAM_KM)
    b.add_argument("--min-site-days", type=int, default=None,
                   help="optional extra floor; the plan's rule is >= 50 %% valid days (--site-share)")
    b.add_argument("--site-share", type=float, default=None)
    b.add_argument("--rules", choices=["r22", "legacy"], default="r22",
                   help="r22 = frozen plan (default); legacy = pre-review rules, a parity check only")
    b.add_argument("--sources", default=DEFAULT_SOURCES)
    b.add_argument("--out", default="")
    b.add_argument("--force-cnemc", action="store_true")
    b.add_argument("--no-malfunction-screen", action="store_true", help="robustness check only; needs its own --out")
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
    set_rules(a.rules)
    if a.site_share is not None:
        SITE_SHARE = a.site_share
    msd = a.min_site_days if a.min_site_days is not None else MIN_SITE_DAYS
    out = Path(a.out) if a.out else P1 / ("panel_proxy" if a.proxy else "panel")
    if a.rules == "legacy" and not a.out:
        out = out.with_name(out.name + "_legacy")
    if a.no_malfunction_screen and not a.out:
        raise SystemExit("--no-malfunction-screen is a robustness check: give it its own --out")
    build(a.proxy, out, a.proxy_diam_km, msd, a.sources, a.force_cnemc, not a.no_malfunction_screen)
    return 0


if __name__ == "__main__":
    sys.exit(main())
