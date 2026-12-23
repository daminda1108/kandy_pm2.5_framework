"""p1v2_add_centres.py -- cities the direct feeds add to the download list (set 'add13' of p1v2_fetch2.py).

candidate_centres.csv came from the OpenAQ census, so cities that qualify only through AQS, EEA, NSW, RMCAB or the UCDB
city unit have no drivers. This lists every UCDB city that could reach >= 5 sites (coordinates and HOURS on record; no
PM2.5 value is summarised) and has no polygon in the main set, and writes
  data/processed/p1v2/candidate_centres_add13.csv   cand_id (= uc_<UCDB id>), lat, lon, iso, n_sites, network
  data/processed/p1v2/census_pool_add13.csv         their sites (used for the 1 km OSM discs)
The main lists are not touched: their weather files hold all cities per time block, and finished blocks would silently
lack a city added later. The files are frozen once written (--force to rebuild).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p1v2_loaders as pl  # noqa: E402
import p1v2_panel as pp  # noqa: E402

NAME = "add13"


def possible_sites() -> pd.DataFrame:
    """Confirmed reference sites with hours for at least half the eligibility window (India excluded)."""
    half = 0.5 * 24 * ((pp.ELIG_W1 - pp.ELIG_W0).days + 1)
    O = pp.openaq_sites()
    O = pp.label_sites(O[O.cached_years.map(len) > 0].reset_index(drop=True))

    def clip(c):
        return pd.to_datetime(O[c], errors="coerce", utc=True).dt.tz_localize(None).clip(pp.ELIG_W0, pp.ELIG_W1)
    O = O[((clip("dt_last") - clip("dt_first")).dt.days * 24 >= half) & ~pl.replaced_by_direct(O, pp.DIRECT)]
    D = pd.concat([pl.cached_sites(s) for s in pp.DIRECT])
    D = pp.label_sites(D[D.hours >= half].reset_index(drop=True))
    C = pd.read_parquet(pp.CNEMC_RAW / "2025-06.parquet", columns=["station_id", "lat", "lon"])
    C = C.groupby("station_id").median().dropna().reset_index().assign(src="cnemc", provider="CNEMC", iso="CN")
    C["site_id"] = "cnemc:" + C.station_id.astype(str)
    X = pd.concat([O, D, pp.label_sites(C)], ignore_index=True)
    return X[(X.grade == "confirmed") & (X.iso != "IN") & X.lat.notna()].reset_index(drop=True)


def possible_cities(X: pd.DataFrame):
    X = X.copy()
    X["city"], T = pp.ucdb_cities(X)
    K = X.dropna(subset=["city"])
    K = K.assign(cell=K.lat.round(3).astype(str) + K.lon.round(3).astype(str)).drop_duplicates(["city", "cell"])
    g = K.groupby(["city", "network"]).agg(n_sites=("site_id", "size"), iso=("iso", "first")).reset_index()
    g = g.sort_values(["n_sites", "network"], ascending=[False, True]).drop_duplicates("city")
    g = g[g.n_sites >= pp.MIN_SITES].merge(T, on="city")
    g = g[g.diameter_km <= pp.MAX_DIAM_KM]
    return g.join(K.groupby("city")[["lat", "lon"]].mean(), on="city"), K


def main() -> int:
    out, pool = pp.P1 / f"candidate_centres_{NAME}.csv", pp.P1 / f"census_pool_{NAME}.csv"
    if out.exists() and "--force" not in sys.argv:
        print(f"{out.name} exists ({len(pd.read_csv(out))} cities); --force to rebuild")
        return 0
    g, K = possible_cities(possible_sites())
    fc = json.loads((pp.P1 / "static" / "uc_polygons.geojson").read_text(encoding="utf-8"))
    have = {"uc_" + str(f["properties"]["uc_id"]).split(".")[0] for f in fc["features"]}
    a = g[~g.city.isin(have)].sort_values("city")
    # the centre must lie in its own urban centre (downloads match the polygon by point): use the member site nearest
    # to the mean position
    rows, sites = [], []
    for r in a.itertuples():
        k = K[K.city == r.city]
        d = pp.hav_km(r.lat, r.lon, k.lat.to_numpy(float), k.lon.to_numpy(float))
        c = k.iloc[int(d.argmin())]
        rows.append(dict(cand_id=r.city, lat=c.lat, lon=c.lon, iso=r.iso, n_sites=r.n_sites, network=r.network))
        sites.append(k.assign(cand=r.city)[["site_id", "src", "provider", "iso", "lat", "lon", "network", "cand"]])
    pp._atomic_csv(pd.concat(sites), pool)
    pp._atomic_csv(pd.DataFrame(rows), out)
    print(pd.DataFrame(rows).to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
