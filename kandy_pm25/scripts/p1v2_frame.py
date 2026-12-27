"""p1v2_frame.py -- joins the input tables to the panel (frozen plan 5.1, 3.3, 7).

  frame()        one row per city and local day: the F1 inputs of every panel city, and the training label of discovery cities
  city_input()   everything p1v2_score.score_city needs for one city

PM2.5 is read only through p1v2_io.load_pm, so a sealed city stops the run. The inputs of a confirmation city need no PM2.5:
its free estimate can be made, its score cannot.

Readings where the plan is silent (docs/p1v2_loaders_ledger_2026-12-23.md section 13):
  * a day without a raw CAMS value is left out for every method (author, 2026-12-27, for the faulty week of February 2024);
  * labels stop at the end of the primary window, so the estimate never learns from the out-of-era days;
  * a site's monthly means use the whole data window, as in the synthetic gate;
  * Taiwan has no World Bank GDP: it takes the median of the high-income economies;
  * low and high ventilation: terciles of log(mixing height x wind speed) minus its city x calendar-month median.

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


# ── the city table ────────────────────────────────────────────────────────────────────────────
def city_table(M: pd.DataFrame, C: pd.DataFrame, A: dict, S: pd.DataFrame) -> pd.DataFrame:
    """M membership, C cities.csv, A assignment, S static table -> one row per panel city, position = population centroid."""
    T = M.merge(C[["city", "network"]].rename(columns={"network": "net_c"}), on="city", how="left", validate="1:1")
    if (T.network != T.net_c).any():
        raise ValueError(f"cities.csv and membership.csv disagree on the network of {T.city[T.network != T.net_c].tolist()[:5]}")
    T = T.drop(columns="net_c").merge(S[["city", "iso", "lat_popw", "lon_popw"]], on="city", how="left", validate="1:1")
    if T.lat_popw.isna().any():
        raise ValueError(f"no static inputs for {T.city[T.lat_popw.isna()].tolist()[:5]}")
    T["role"] = T.city.map(A["cities"])
    if T.role.isna().any():
        raise ValueError(f"cities without a role: {T.city[T.role.isna()].tolist()[:5]}")
    T["is_d"], T["is_cn"] = T.role == "D", T.role != "D"
    return T.rename(columns={"lat_popw": "lat", "lon_popw": "lon"})


# ── inputs ────────────────────────────────────────────────────────────────────────────────────
def fill_gdp(S: pd.DataFrame, gdp: dict, income: pd.Series) -> pd.DataFrame:
    hi = float(np.median([v for i, v in gdp.items() if income.get(i) == "High income" and np.isfinite(v)]))
    m = S.gdp_pc_ppp.isna()
    if not set(S.iso[m]) <= set(st.KNOWN_GAPS["gdp_pc_ppp"]):
        raise ValueError(f"no GDP for {sorted(set(S.iso[m]))}")
    return S.assign(gdp_pc_ppp=S.gdp_pc_ppp.where(~m, hi))


def features(T: pd.DataFrame, D: pd.DataFrame, S: pd.DataFrame, allow: dict | None = None) -> pd.DataFrame:
    """Daily and static inputs of the cities in T. A day without a raw CAMS value has no row."""
    lost = sorted(set(T.city) - set(D.city))
    if lost:
        raise ValueError(f"no daily inputs for {len(lost)} panel cities: {lost[:5]}")
    F = D[D.city.isin(T.city)]
    if F.duplicated(["city", "date"]).any() or (F.groupby("city").date.nunique() != len(DATES)).any():
        raise ValueError("the daily table does not hold every day of the window once per city")
    F = F[F.cams_pm25.notna()].merge(S[["city", *st.COLS]], on="city", how="left", validate="m:1")
    feats = fr.require_covers(F.columns, allow)
    fr.assert_admissible(feats)
    return F[["city", "date", *feats]].sort_values(["city", "date"], ignore_index=True)


# ── truth side ────────────────────────────────────────────────────────────────────────────────
def site_matrix(d: pd.DataFrame, ids: list, drop_filled: bool = False) -> np.ndarray:
    """(days, sites) of complete site-days. drop_filled: without the days that use the second Chinese copy (Amendment 6)."""
    d = d[d.complete.astype(bool)]
    if drop_filled:
        d = d[d.n_fill == 0]
    if not set(d.site_id) <= set(ids):
        raise ValueError("a site in the daily file is not in city_sites.csv")
    d = d.assign(date=pd.to_datetime(d.date))
    if d.duplicated(["date", "site_id"]).any():
        raise ValueError("a site has two values on one day")
    return d.pivot(index="date", columns="site_id", values="pm25").reindex(index=DATES, columns=ids).to_numpy(float)


def label(Y: np.ndarray, sx, sy, truth_ok, grid) -> np.ndarray:
    """R13: the scoring composite over ALL truth-eligible sites; NaN outside the window, on invalid days, below 3 sites."""
    e = [int(i) for i in np.flatnonzero(truth_ok) if np.isfinite(Y[:, i]).any()]
    if len(e) < MIN_LABEL_SITES:
        return np.full(len(DATES), np.nan)
    w = tr.cap_weights(tr.voronoi_pop(np.asarray(sx)[e], np.asarray(sy)[e], *grid))
    T, valid, _ = ps.composite(Y, w, e, DATES, np.ones(len(DATES), bool))
    return np.where(valid & (DATES <= W["primary_scored"][1]), T, np.nan)


def ventilation(F: pd.DataFrame, scored: np.ndarray) -> tuple:
    """(low, high) day masks: the plan's within-city terciles over the scored days. F indexed by DATES."""
    v = np.log(F.era5_blh_mean * F.era5_ws10)
    a = (v - v.groupby(DATES.month).transform("median")).to_numpy()
    q = np.nanquantile(a[scored], [1 / 3, 2 / 3])
    return scored & (a <= q[0]), scored & (a > q[1])


class Panel:
    """The panel's metadata, with PM2.5 behind the guarded loader."""

    def __init__(self, root: Path = P1 / "panel", static: pd.DataFrame | None = None, grids: dict | None = None):
        self.root = Path(root)

        def js(n):
            return json.loads((self.root / n).read_text(encoding="utf-8"))
        self.A, self.parts = js("assignment.json"), js("partitions.json")
        self.sites = si.classify(pd.read_csv(self.root / "city_sites.csv")).sort_values(["city", "site_id"])
        self.S = pd.read_csv(st.OUT, keep_default_na=False, na_values=[""]) if static is None else static
        self.T = city_table(pd.read_csv(self.root / "membership.csv"), pd.read_csv(self.root / "cities.csv"), self.A, self.S)
        self.grids = tr.grids() if grids is None else grids
        self.mode = self.parts["mode"]

    def geometry(self, city: str):
        g = self.sites[self.sites.city == city]
        la, lo, pop = tr.load_grid(*self.grids[city])
        lat0, lon0 = st.centroid(la, lo, pop)
        return g, tr.to_km(g.lat, g.lon, lat0, lon0), (*tr.to_km(la, lo, lat0, lon0), pop), st.peaks(la, lo, pop)

    def labels(self, city: str) -> np.ndarray:
        g, (sx, sy), grid, _ = self.geometry(city)
        ok, _ = tr.allowed(g["class"], self.mode)
        return label(site_matrix(pio.load_pm(city, self.root), g.site_id.tolist()), sx, sy, ok, grid)

    def city_input(self, city: str, feat: pd.DataFrame, free: pd.DataFrame, m_t: int = tr.M_T, scored=None,
                   drop_filled: bool = False) -> ps.CityInput:
        """feat: rows of frame(); free: output of p1v2_free.free_estimates. scored: other days than the primary window."""
        g, (sx, sy), _, pk = self.geometry(city)
        ids = g.site_id.tolist()
        z = self.parts["sets"][f"{city}|{self.mode}|mT{m_t}"]
        P = [dict(truth=tuple(ids.index(i) for i in p["truth"]), pool=tuple(ids.index(i) for i in p["pool"]),
                  w=np.array(p["w"]), seed=p["seed"]) for p in z["partitions"]]
        X = feat[feat.city == city].set_index("date").reindex(DATES)
        F = free[free.city == city].set_index("date").reindex(DATES).drop(columns="city")
        day = (PRIMARY if scored is None else np.asarray(scored, bool)) & X.cams_pm25.notna().to_numpy()
        if not np.isfinite(F.to_numpy(float)[day]).all():
            raise ValueError(f"{city}: a scored day has no free estimate")
        k8 = self.A["contingencies"]["k8"] != "dropped"
        return ps.CityInput(
            city=city, network=self.T.set_index("city").network[city], dates=DATES, window=np.ones(len(DATES), bool), scored=day,
            Y=site_matrix(pio.load_pm(city, self.root), ids, drop_filled), sx=np.asarray(sx), sy=np.asarray(sy),
            is_traffic=(g["class"] == "traffic").to_numpy(), F={c: F[c].to_numpy(float) for c in F}, partitions=P,
            ks=tuple(k for k in ps.K_GRID if k <= z["k_city"] and (k < 8 or k8)), centre=pk[0] if len(pk) > 1 else (0.0, 0.0),
            strata={"via": ventilation(X, day)}, seed=int(hashlib.sha256(city.encode()).hexdigest()[:8], 16))


def frame(P: Panel, daily: pd.DataFrame, allow: dict | None = None) -> pd.DataFrame:
    """Inputs of every city, label of the discovery cities. Goes straight into p1v2_free.free_estimates."""
    F = features(P.T, daily, P.S, allow)
    L = [pd.DataFrame(dict(city=c, date=DATES, label=P.labels(c))) for c in P.T.city[P.T.is_d]]
    return F.merge(pd.concat(L), on=["city", "date"], how="left", validate="1:1")


def meta(P: Panel) -> fr.CityMeta:
    return fr.CityMeta(P.T[["city", "network", "lat", "lon", "is_d", "is_cn"]])


def main() -> int:
    import p1v2_assign as asg
    import p1v2_drivers as dr
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build"])
    ap.add_argument("--panel", type=Path, default=P1 / "panel")
    a = ap.parse_args()
    if not (a.panel / "assignment.json").exists():
        raise SystemExit(f"no assignment in {a.panel}: the panel is built after the author approves the freeze")
    S = pd.read_csv(st.OUT, keep_default_na=False, na_values=[""])
    P = Panel(a.panel, fill_gdp(S, st.gdp_2023(), asg.world_bank().income))
    F = frame(P, pd.read_parquet(dr.OUT))
    for n, w in (("f1_frame.parquet", lambda t: F.to_parquet(t, index=False)), ("f1_cities.csv", lambda t: P.T.to_csv(t, index=False))):
        t = a.panel / (n + ".tmp")
        w(t)
        os.replace(t, a.panel / n)
    print(f"{F.city.nunique()} cities, {len(F)} city-days, {F.label.notna().sum()} labelled days in {F[F.label.notna()].city.nunique()} cities")
    return 0


if __name__ == "__main__":
    sys.exit(main())
