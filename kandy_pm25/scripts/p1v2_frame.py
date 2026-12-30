"""p1v2_frame.py -- joins the input tables to the panel (frozen plan 5.1, 3.3, 7).

  frame()        one row per city and local day: the F1 inputs of every panel city, and the training label of discovery cities
  city_input()   everything p1v2_score.score_city needs for one city

PM2.5 is read only through p1v2_io.load_pm, so a sealed city stops the run. The inputs of a confirmation city need no PM2.5:
its free estimate can be made, its score cannot.

Readings where the plan is silent (accepted by the author 2026-12-27: Amendment 8):
  * a day without a raw CAMS value is left out for every method (February 2024 week, 29 and 30 June 2025);
  * labels stop at the end of the primary window, so the estimate never learns from the out-of-era days;
  * a site's monthly means use the whole data window, as in the synthetic gate;
  * Taiwan has no World Bank GDP: it takes the median of the high-income economies;
  * low and high ventilation: terciles of log(mixing height x wind speed) minus its city x calendar-month median. For the 2027
    year the medians and the cut points are those of the primary window (vent_cuts), so nothing is refitted.

  python scripts/p1v2_frame.py build [--panel DIR]      after p1v2_assign.py seal; writes f1_frame.parquet, f1_cities.csv
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p1v2_free as fr                                                 # noqa: E402
import p1v2_io as pio                                                  # noqa: E402
import p1v2_score as ps                                                # noqa: E402
import p1v2_siting as si                                               # noqa: E402
import p1v2_spec as sp                                                 # noqa: E402
import p1v2_static as st                                               # noqa: E402
import p1v2_truth as tr                                                # noqa: E402

P1 = Path(__file__).resolve().parents[1] / "data" / "processed" / "p1v2"
W = sp.load_spec()["window"]
DATES = pd.date_range(*W["data"])
PRIMARY = (DATES >= W["primary_scored"][0]) & (DATES <= W["primary_scored"][1])
MIN_LABEL_SITES = 3
# UN M49 subregions of the countries that can enter the panel, for the arm that leaves out the target's whole region.
SUBREGION = {i: r for r, s in {
    "Eastern Asia": "CN HK MO JP KR KP MN TW", "South-eastern Asia": "TH VN MY SG ID PH KH LA MM BN TL", "Southern Asia": "IN LK BD NP PK IR AF BT MV",
    "Central Asia": "KZ KG TJ TM UZ", "Western Asia": "TR CY IL GE AM AZ SA AE QA KW BH OM JO LB IQ SY YE PS",
    "Northern Europe": "GB IE NO SE FI DK IS EE LV LT", "Western Europe": "FR DE NL BE LU AT CH LI MC",
    "Southern Europe": "IT ES PT GR MT SI HR BA RS ME MK AL XK AD SM", "Eastern Europe": "PL CZ SK HU RO BG UA BY MD RU",
    "Northern America": "US CA BM GL", "Central America": "MX GT SV HN NI CR PA BZ", "Caribbean": "PR VI CU DO HT JM TT BB BS",
    "South America": "BR AR CL PE CO EC BO PY UY VE GY SR", "Northern Africa": "EG MA DZ TN LY SD", "Sub-Saharan Africa":
    "ZA NA BW ZW MZ KE UG TZ RW BI ET ER DJ SO SS GH NG SN CI BF ML NE TD CM GA CG CD AO ZM MW MG MU RE BJ TG LR SL GN GW GM MR CV CF GQ ST LS SZ KM SC",
    "Australia and New Zealand": "AU NZ", "Oceania": "GU FJ PG NC PF AS MP WS TO VU SB"}.items() for i in s.split()}


# ── the city table ────────────────────────────────────────────────────────────────────────────
def city_table(M: pd.DataFrame, C: pd.DataFrame, A: dict, S: pd.DataFrame) -> pd.DataFrame:
    """M membership, C cities.csv, A assignment, S static table -> one row per panel city, position = population centroid."""
    T = M.merge(C[["city", "network"]].rename(columns={"network": "net_c"}), on="city", how="left", validate="1:1")
    if (T.network != T.net_c).any():
        raise ValueError(f"cities.csv and membership.csv disagree on the network of {T.city[T.network != T.net_c].tolist()[:5]}")
    if "tz" in C:
        T = T.merge(C[["city", "tz"]], on="city", how="left", validate="1:1")
    T = T.drop(columns="net_c").merge(S[["city", "iso", "lat_popw", "lon_popw"]], on="city", how="left", validate="1:1")
    if T.lat_popw.isna().any():
        raise ValueError(f"no static inputs for {T.city[T.lat_popw.isna()].tolist()[:5]}")
    T["role"] = T.city.map(A["cities"])
    if T.role.isna().any():
        raise ValueError(f"cities without a role: {T.city[T.role.isna()].tolist()[:5]}")
    if not set(T.role) <= {"D", "Cn", "excluded"}:
        raise ValueError(f"unknown roles {set(T.role)}")
    T["is_d"], T["is_cn"] = T.role == "D", T.role == "Cn"                # an excluded city is in neither set
    T["subregion"] = T.iso.map(SUBREGION)
    return T.rename(columns={"lat_popw": "lat", "lon_popw": "lon"})


# ── inputs ────────────────────────────────────────────────────────────────────────────────────
def fill_gdp(S: pd.DataFrame, gdp: dict, income: pd.Series) -> pd.DataFrame:
    hi = float(np.median([v for i, v in gdp.items() if income.get(i) == "High income" and np.isfinite(v)]))
    m = S.gdp_pc_ppp.isna()
    if not set(S.iso[m]) <= set(st.KNOWN_GAPS["gdp_pc_ppp"]):
        raise ValueError(f"no GDP for {sorted(set(S.iso[m]))}")
    return S.assign(gdp_pc_ppp=S.gdp_pc_ppp.where(~m, hi))


def features(T: pd.DataFrame, D: pd.DataFrame, S: pd.DataFrame, allow: dict | None = None, dates=DATES, extra: pd.DataFrame | None = None) -> pd.DataFrame:
    """Daily and static inputs of the cities in T. A day without a raw CAMS value has no row. extra: inputs of the sensitivity
    arms (p1v2_drivers.extras), joined under their own names; the main arms never see them."""
    lost = sorted(set(T.city) - set(D.city))
    if lost:
        raise ValueError(f"no daily inputs for {len(lost)} panel cities: {lost[:5]}")
    F = D[D.city.isin(T.city)]
    if F.duplicated(["city", "date"]).any() or (F.groupby("city").date.nunique() != len(dates)).any():
        raise ValueError("the daily table does not hold every day of the window once per city")
    F = F[F.cams_pm25.notna()].merge(S[["city", *st.COLS]], on="city", how="left", validate="m:1")
    feats = fr.require_covers(F.columns, allow)
    fr.assert_admissible(feats)
    if "tz" in T:                                                        # both sides must mean the same local day by "date"
        if "tz" not in D:
            raise ValueError("the daily inputs do not say which clock their days follow")
        z = D.drop_duplicates("city").set_index("city").tz.reindex(T.city).to_numpy()
        if (z != T.tz.to_numpy()).any():
            raise ValueError(f"the daily inputs and the panel use different clocks: {T.city[z != T.tz.to_numpy()].tolist()[:5]}")
    add = []
    if extra is not None:
        add = [c for c in extra.columns if c not in ("city", "date")]
        F = F.merge(extra, on=["city", "date"], how="left", validate="1:1")
    return F[["city", "date", *feats, *add]].sort_values(["city", "date"], ignore_index=True)


# ── truth side ────────────────────────────────────────────────────────────────────────────────
def period_matrix(d: pd.DataFrame, ids: list, dates=DATES) -> np.ndarray | None:
    """(days, sites) number of the period between documented changes of a station; None if no station has one."""
    if "period" not in d or not d.period.any():
        return None
    d = d.assign(date=pd.to_datetime(d.date))
    return d.pivot(index="date", columns="site_id", values="period").reindex(index=dates, columns=ids).ffill().bfill().fillna(0).to_numpy(int)


def site_matrix(d: pd.DataFrame, ids: list, drop: str = "", dates=DATES) -> np.ndarray:
    """(days, sites) of complete site-days. drop: a column of the daily file; days where it is not 0 are left out. n_fill: the second
    Chinese copy (Amendment 6); prelim: not validated; t640: from a T640."""
    d = d[d.complete.astype(bool)]
    if drop:
        if drop not in d:
            raise ValueError(f"the daily file has no column {drop}")
        d = d[d[drop] == 0]
    if not set(d.site_id) <= set(ids):
        raise ValueError("a site in the daily file is not in city_sites.csv")
    d = d.assign(date=pd.to_datetime(d.date))
    if d.duplicated(["date", "site_id"]).any():
        raise ValueError("a site has two values on one day")
    return d.pivot(index="date", columns="site_id", values="pm25").reindex(index=dates, columns=ids).to_numpy(float)


def label(Y: np.ndarray, sx, sy, truth_ok, grid, period=None) -> np.ndarray:
    """R13: the scoring composite over ALL truth-eligible sites; NaN outside the window, on invalid days, below 3 sites."""
    e = [int(i) for i in np.flatnonzero(truth_ok) if np.isfinite(Y[:, i]).any()]
    if len(e) < MIN_LABEL_SITES:
        return np.full(len(DATES), np.nan)
    w = tr.cap_weights(tr.voronoi_pop(np.asarray(sx)[e], np.asarray(sy)[e], *grid))
    T, valid, _ = ps.composite(Y, w, e, DATES, np.ones(len(DATES), bool), period)
    return np.where(valid & (DATES <= W["primary_scored"][1]), T, np.nan)


def confounders(F: pd.DataFrame) -> np.ndarray:
    """Plan 8.2, H-M1 confound check: heating and cooling degree days (Eurostat), holiday, fireworks, smoke within 300 km."""
    t = F.era5_t2m.to_numpy(float)
    return np.column_stack([np.where(t <= 15, 18 - t, 0.0), np.where(t >= 24, t - 21, 0.0), F.holiday, F.fireworks, np.log1p(F.gfas_pm25_300km_d1.clip(lower=0))]).astype(float)


def vent_cuts(F: pd.DataFrame, scored: np.ndarray) -> dict:
    """Calendar-month medians of log(mixing height x wind speed) and the tercile cuts of the scored days. F indexed by day.
    beta, cuts_res: the same after taking out what the confounders explain."""
    v = np.log(F.era5_blh_mean * F.era5_ws10)
    m = v.groupby(F.index.month).median()
    a = (v - F.index.month.map(m)).to_numpy()
    C = confounders(F)
    ok = scored & np.isfinite(a) & np.isfinite(C).all(1)
    beta = np.linalg.lstsq(np.column_stack([np.ones(ok.sum()), C[ok]]), a[ok], rcond=None)[0][1:]
    q = lambda x: [float(v) for v in np.nanquantile(x[scored], [1 / 3, 2 / 3])]                                          # noqa: E731
    return dict(median={int(k): float(x) for k, x in m.items()}, cuts=q(a), beta=[float(b) for b in beta], cuts_res=q(a - C @ beta))


def ventilation(F: pd.DataFrame, scored: np.ndarray, cuts: dict | None = None, residual: bool = False) -> tuple:
    """(low, high) day masks: the plan's within-city terciles over the scored days. cuts: frozen vent_cuts() of an earlier window.
    residual: terciles of what the confounders leave."""
    c = vent_cuts(F, scored) if cuts is None else cuts
    med = {int(k): v for k, v in c["median"].items()}
    a = np.log(F.era5_blh_mean * F.era5_ws10).to_numpy() - np.array([med[m] for m in F.index.month])
    if residual:
        a = a - confounders(F) @ np.array(c["beta"])
    lo, hi = c["cuts_res" if residual else "cuts"]
    return scored & (a <= lo), scored & (a > hi)


class Panel:
    """The panel's metadata, with PM2.5 behind the guarded loader. dates, primary: another year than the data window (2027);
    cuts: {city: vent_cuts()} frozen earlier; registered: the registration record load_pm asks for."""

    def __init__(self, root: Path = P1 / "panel", static: pd.DataFrame | None = None, grids: dict | None = None, dates=DATES, primary=PRIMARY,
                 cuts: dict | None = None, registered: Path = pio.REGISTERED, today=None, pm_root: Path | None = None, views: dict | None = None):
        """pm_root: where the PM2.5 tables lie, if not beside the metadata (the 2027 year). views: {name: mask over dates} of extra day
        subsets to score (the CAMS cycles of 2027)."""
        self.root, self.dates, self.primary, self.cuts = Path(root), dates, np.asarray(primary, bool), cuts
        self.registered, self.today, self.pm_root = registered, today, Path(root) if pm_root is None else Path(pm_root)
        self.views = views or {}

        def js(n):
            return json.loads((self.root / n).read_text(encoding="utf-8"))
        self.A, self.parts = js("assignment.json"), js("partitions.json")
        self.sites = si.classify(pd.read_csv(self.root / "city_sites.csv")).sort_values(["city", "site_id"])
        self.S = pd.read_csv(st.OUT, keep_default_na=False, na_values=[""]) if static is None else static
        self.T = city_table(pd.read_csv(self.root / "membership.csv"), pd.read_csv(self.root / "cities.csv"), self.A, self.S)
        self.grids = tr.grids() if grids is None else grids
        self.mode = self.parts["mode"]
        self.load_grid = tr.load_grid                                    # kept here so that worker processes use the same reader

    def geometry(self, city: str):
        g = self.sites[self.sites.city == city]
        la, lo, pop = self.load_grid(*self.grids[city])
        lat0, lon0 = st.centroid(la, lo, pop)
        return g, tr.to_km(g.lat, g.lon, lat0, lon0), (*tr.to_km(la, lo, lat0, lon0), pop), st.peaks(la, lo, pop)

    def pm(self, city: str) -> pd.DataFrame:
        return pio.load_pm(city, self.pm_root, self.registered, self.today, self.root)

    def labels(self, city: str, drop: str = "") -> np.ndarray:
        g, (sx, sy), grid, _ = self.geometry(city)
        ok, _ = tr.allowed(g["class"], self.mode)
        d, ids = self.pm(city), g.site_id.tolist()
        return label(site_matrix(d, ids, drop), sx, sy, ok, grid, period_matrix(d, ids))

    def city_input(self, city: str, feat: pd.DataFrame, free: pd.DataFrame, m_t: int = tr.M_T, scored=None,
                   drop: str = "", equal_weights: bool = False, wide_block: bool = False) -> ps.CityInput:
        """feat: rows of frame(); free: output of p1v2_free.free_estimates. scored: other days than the primary window.
        equal_weights: every truth site counts the same. wide_block: the set with >= 5 km between stations.
        drop: see site_matrix; prelim and t640 have a set of their own, and a city where that set loses its truth is a KeyError."""
        g, (sx, sy), grid, pk = self.geometry(city)
        n = len(self.dates)
        ids = g.site_id.tolist()
        z = self.parts["sets"][f"{city}|{self.mode}|" + ("b5" if wide_block else f"no_{drop}" if drop in tr.WITHOUT else f"mT{m_t}")]
        P = [dict(truth=tuple(ids.index(i) for i in p["truth"]), pool=tuple(ids.index(i) for i in p["pool"]),
                  w=np.full(len(p["w"]), 1 / len(p["w"])) if equal_weights else np.array(p["w"]), seed=p["seed"]) for p in z["partitions"]]
        X = feat[feat.city == city].set_index("date").reindex(self.dates)
        F = free[free.city == city].set_index("date").reindex(self.dates).drop(columns="city")
        d = self.pm(city)
        day = (self.primary if scored is None else np.asarray(scored, bool)) & X.cams_pm25.notna().to_numpy()
        if not np.isfinite(F.to_numpy(float)[day]).all():
            raise ValueError(f"{city}: a scored day has no free estimate")
        Y = site_matrix(d, ids, drop, self.dates)
        period = period_matrix(d, ids, self.dates)
        if (drop in tr.WITHOUT or self.pm_root != self.root) and any((ps.composite(Y, p["w"], p["truth"], self.dates, np.ones(n, bool), period)[1] & day).sum() < tr.MIN_TRUTH_DAYS for p in P):
            raise KeyError(f"{city}: too few days" + (f" without {drop}" if drop else ""))      # 2027: the sets were drawn on the data window
        k8 = self.A["contingencies"]["k8"] != "dropped"
        return ps.CityInput(
            city=city, network=self.T.set_index("city").network[city], dates=self.dates, window=np.ones(n, bool), scored=day,
            Y=Y, sx=np.asarray(sx), sy=np.asarray(sy),
            is_traffic=(g["class"] == "traffic").to_numpy(), F={c: F[c].to_numpy(float) for c in F}, partitions=P,
            ks=tuple(k for k in ps.K_GRID if k <= z["k_city"] and (k < 8 or k8)), centre=pk[0] if len(pk) > 1 else (0.0, 0.0),
            strata={n: ventilation(X, day, None if self.cuts is None else self.cuts[city], r) for n, r in (("via", False), ("via_res", True))}, grid=grid,
            period=period, fireworks=X.fireworks.fillna(0).to_numpy() > 0, views=dict(self.views), seed=int(hashlib.sha256(city.encode()).hexdigest()[:8], 16))


def frame(P: Panel, daily: pd.DataFrame, allow: dict | None = None, extra: pd.DataFrame | None = None, drop: str = "") -> pd.DataFrame:
    """Inputs of every city, label of the discovery cities. Goes straight into p1v2_free.free_estimates. drop: neither
    the label nor (city_input) the score uses these days (site_matrix)."""
    F = features(P.T, daily, P.S, allow, extra=extra)
    L = [pd.DataFrame(dict(city=c, date=DATES, label=P.labels(c, drop))) for c in P.T.city[P.T.is_d]]
    return F.merge(pd.concat(L), on=["city", "date"], how="left", validate="1:1")


def meta(P: Panel) -> fr.CityMeta:
    return fr.CityMeta(P.T[["city", "network", "lat", "lon", "is_d", "is_cn", "subregion"]])


def open_panel(root: Path, **kw) -> Panel:
    """Panel with the static table from disk, its declared income gaps filled."""
    import p1v2_assign as asg
    S = pd.read_csv(st.OUT, keep_default_na=False, na_values=[""])
    return Panel(root, fill_gdp(S, st.gdp_2023(), asg.world_bank().income), **kw)


def main() -> int:
    import p1v2_drivers as dr
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build"])
    ap.add_argument("--panel", type=Path, default=P1 / "panel")
    a = ap.parse_args()
    if not (a.panel / "assignment.json").exists():
        raise SystemExit(f"no assignment in {a.panel}: the panel is built after the author approves the freeze")
    P = open_panel(a.panel)
    x = dr.OUT.with_name("f1_extra.parquet")
    F = frame(P, pd.read_parquet(dr.OUT), extra=pd.read_parquet(x) if x.exists() else None)
    for n, w in (("f1_frame.parquet", lambda t: F.to_parquet(t, index=False)), ("f1_cities.csv", lambda t: P.T.to_csv(t, index=False))):
        t = a.panel / (n + ".tmp")
        w(t)
        os.replace(t, a.panel / n)
    print(f"{F.city.nunique()} cities, {len(F)} city-days, {F.label.notna().sum()} labelled days in {F[F.label.notna()].city.nunique()} cities")
    return 0


if __name__ == "__main__":
    sys.exit(main())
