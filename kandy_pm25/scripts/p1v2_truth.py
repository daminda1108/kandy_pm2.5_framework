"""p1v2_truth.py -- truth partitions, weights and panel membership (frozen plan 3.1-3.4, 4). Metadata, maps and the column
that says whether a station-day is complete: no PM2.5 value is read here. The composite itself is p1v2_score.composite.

For each city: R = 5 seeded partitions of m_T = 3 held-out truth sites, one per population tercile of the sites' Voronoi
cells in turn (plain draw where a tercile has no candidate), >= 2 km apart; pool = non-industrial sites > 2 km from all of
them. k_city = first of 8, 5, 3, 1 for which <= 200 attempts give 5 partitions with a pool of >= k_city + 1, so
P1 >= P3 >= P5 >= P8 and the truth never depends on k. A second set with m_T = 5 is for the P5/P8 and H5 checks, a third with
stations >= 5 km apart for the block-distance check, and two without days that are not validated and without T640 instruments.
A truth set needs >= 180 valid days in the primary window (Amendment 10, M2); a set with fewer uses up one of the 200 attempts.

Readings where the plan is silent (docs/p1v2_loaders_ledger_2026-12-23.md section 10):
  * terciles: cells of ALL the city's sites, cut at the terciles of the truth-eligible ones (as in the synthetic gate);
  * the same truth set may be drawn twice in a small city; `distinct_truths` counts them;
  * m_T = 5 goes through the terciles in turn: 1, 2, 3, 1, 2, and has its own k_city;
  * the "UC polygon" is the downloaded one, GHS-UCDB + 2 km, so that every panel site can lie inside it.

  python scripts/p1v2_truth.py build [--panel DIR]     after p1v2_panel.py build; writes partitions.json, membership.csv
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
import p1v2_siting as si                                                        # noqa: E402

P1 = Path(__file__).resolve().parents[1] / "data" / "processed" / "p1v2"
POP = P1 / "static" / "ghs_pop_2025"
M_T, M_T_SENS = 3, 5
PARTS, ATTEMPTS = 5, 200
BLOCK_KM, WEIGHT_CAP = 2.0, 0.50
COVER_KM, COVER_MIN = 5.0, 0.5
K_TRY = (8, 5, 3, 1)
MIN_TRUTH_DAYS, VALID_WEIGHT = 180, 0.80
OPEN_DAYS = 60                                                         # Amendment 11, reading 29
BLOCK_SENS_KM = 5.0
SEED = 20261218
# robustness checks that leave station-days out (plan 9.3): {mark: is one marked day enough to leave the whole station out?}
WITHOUT = {"prelim": False, "t640": True}


# ── geometry ──────────────────────────────────────────────────────────────────────────────────
def voronoi_pop(px, py, gx, gy, pop) -> np.ndarray:
    """Population of the grid cells nearest to each point (Voronoi cells clipped to the grid's cells)."""
    from scipy.spatial import cKDTree
    _, j = cKDTree(np.column_stack([px, py])).query(np.column_stack([gx, gy]))
    return np.bincount(j, weights=pop, minlength=len(px))


def cap_weights(w, cap: float = WEIGHT_CAP) -> np.ndarray:
    """Shares of w with an iterative cap; the excess goes to the uncapped sites in proportion to their weight, or
    equally where those have no population."""
    w = np.asarray(w, float)
    if w.sum() <= 0:
        raise ValueError("no population in any truth cell")
    if cap * len(w) < 1 - 1e-12:
        raise ValueError("the cap cannot be met")
    w = w / w.sum()
    fixed = np.zeros(len(w), bool)
    while (w > cap + 1e-12).any():
        fixed |= w > cap + 1e-12
        w[fixed] = cap
        rest = 1 - cap * fixed.sum()
        s = w[~fixed].sum()
        w[~fixed] = rest * w[~fixed] / s if s > 0 else rest / (~fixed).sum()
    return w


def to_km(lat, lon, lat0: float, lon0: float):
    """City-local east and north, km."""
    return (np.asarray(lon) - lon0) * 111.32 * np.cos(np.radians(lat0)), (np.asarray(lat) - lat0) * 111.32


# ── partitions ────────────────────────────────────────────────────────────────────────────────
def draw(sx, sy, truth_ok, pool_ok, grid, rng, m_t: int = M_T, k_try=K_TRY, n: int = PARTS, attempts: int = ATTEMPTS,
         present=None, block_km: float = BLOCK_KM):
    """(k_city, partitions) or None. truth_ok / pool_ok: which sites may be truth / inputs. grid = (gx, gy, pop), km.
    present: bool (days of the primary window, sites), the complete station-days; None = every day (synthetic gate)."""
    sx, sy = np.asarray(sx, float), np.asarray(sy, float)
    elig = [int(i) for i in np.flatnonzero(truth_ok)]
    if len(elig) < m_t:
        return None
    cell = voronoi_pop(sx, sy, *grid)
    terc = np.digitize(cell, np.quantile(cell[elig], [1 / 3, 2 / 3]))
    D = np.hypot(sx[:, None] - sx[None], sy[:, None] - sy[None])
    for kc in k_try:
        parts = []
        for _ in range(attempts):
            chosen: list[int] = []
            while len(chosen) < m_t:
                far = [i for i in elig if i not in chosen and (D[i, chosen] >= block_km).all()]
                cand = [i for i in far if terc[i] == len(chosen) % 3] or far
                if not cand:
                    break
                chosen.append(int(rng.choice(cand)))
            if len(chosen) < m_t:
                continue
            clear = (D[:, chosen] > block_km).all(axis=1)
            pool = [int(i) for i in np.flatnonzero(clear & np.asarray(pool_ok))]
            if len(pool) < kc + 1:
                continue
            w = cap_weights(voronoi_pop(sx[chosen], sy[chosen], *grid))
            days = None if present is None else int((present[:, chosen] @ w >= VALID_WEIGHT - 1e-9).sum())
            if days is not None and days < MIN_TRUTH_DAYS:
                continue
            parts.append(dict(truth=chosen, pool=pool, w=w, valid_days=days, seed=int(rng.integers(2 ** 31)),
                              n_unused=int((np.asarray(pool_ok) & ~clear).sum()) - int(np.asarray(pool_ok)[chosen].sum())))
            if len(parts) == n:
                return kc, parts
    return None


def city_rng(city: str, m_t: int, mode: str) -> np.random.Generator:
    """One seed per city, set and truth rule, so that no city's draw depends on which other cities are in the panel."""
    h = hashlib.sha256(f"{city}|{m_t}|{mode}".encode()).digest()
    return np.random.default_rng([SEED, int.from_bytes(h[:8], "big")])


def allowed(cls: pd.Series, mode: str):
    """3.1: industrial sites are out of both; traffic sites are out of a `background` truth; unknown = background."""
    ind, tra = (cls == "industrial").to_numpy(), (cls == "traffic").to_numpy()
    return ~ind & ~(tra & (mode == "background")), ~ind


def city_partitions(city: str, g: pd.DataFrame, grid_ll, mode: str, m_t: int = M_T, complete: pd.DataFrame | None = None,
                    block_km: float = BLOCK_KM, out=()):
    """g: site_id, lat, lon, class, in a fixed order. grid_ll = (lat, lon, pop). complete: bool, day x site_id, over the primary
    window. out: stations that can be neither truth nor input. Truth and pool come back as site ids."""
    lat0, lon0 = float(np.average(grid_ll[0], weights=grid_ll[2])), float(np.average(grid_ll[1], weights=grid_ll[2]))
    sx, sy = to_km(g.lat, g.lon, lat0, lon0)
    gx, gy = to_km(grid_ll[0], grid_ll[1], lat0, lon0)
    t_ok, p_ok = (x & ~g.site_id.isin(out).to_numpy() for x in allowed(g["class"], mode))
    here = None if complete is None else complete.reindex(columns=g.site_id, fill_value=False).to_numpy(bool)
    r = draw(sx, sy, t_ok, p_ok, (gx, gy, grid_ll[2]), city_rng(city, m_t, mode if block_km == BLOCK_KM else f"{mode}|{block_km:g}km"),
             m_t, present=here, block_km=block_km)
    if r is None:
        return None
    ids = g.site_id.tolist()
    for p in r[1]:
        near = np.min([np.hypot(gx - sx[i], gy - sy[i]) for i in p["truth"]], axis=0) <= COVER_KM
        p["pop_within_5km"] = round(float(grid_ll[2][near].sum() / grid_ll[2].sum()), 4)
        p["truth"], p["pool"] = [ids[i] for i in p["truth"]], [ids[i] for i in p["pool"]]
        p["w"] = [round(float(x), 6) for x in p["w"]]
    return r


# ── inputs from disk ──────────────────────────────────────────────────────────────────────────
def grids() -> dict:
    """{'uc_<id>': (npz path, polygon)} for every downloaded city."""
    from shapely.geometry import shape
    out = {}
    for sfx in ("", "_add13"):
        f = P1 / "static" / f"uc_polygons{sfx}.geojson"
        for ft in json.loads(f.read_text(encoding="utf-8"))["features"]:
            q = ft["properties"]
            if q.get("uc_id") in (None, "", "nan"):
                continue
            p = POP / f"ucdb{sfx}" / f"{q['cand_id']}.npz"
            if p.exists():
                out.setdefault(f"uc_{int(float(q['uc_id']))}", (p, shape(ft["geometry"])))
    return out


def load_grid(path: Path, poly):
    """(lat, lon, people) of the 100 m cells with people whose centre is inside the polygon. No-data (< 0) counts as none."""
    import shapely
    from pyproj import Transformer
    z = np.load(path, allow_pickle=True)
    a, _, x0, _, e, y0 = z["transform"]
    v = z["value"]
    m = np.isfinite(v) & (v > 0)
    lon, lat = Transformer.from_crs("ESRI:54009", 4326, always_xy=True).transform(
        x0 + (z["col"][m] + 0.5) * a, y0 + (z["row"][m] + 0.5) * e)
    inside = shapely.contains_xy(poly, lon, lat)
    return lat[inside], lon[inside], v[m][inside].astype(float)


# ── the build ─────────────────────────────────────────────────────────────────────────────────
def truth_mode(sites: pd.DataFrame, part: dict, primary: set) -> dict:
    """3.1 / D6: background truth is primary if it keeps >= 80 % of the capped P1 cities and >= 90 % of their networks.
    part[(city, mode, m_T)] = result of city_partitions. P1 = cities that qualify with the all-type truth."""
    p1 = [c for c in sorted(primary) if part[(c, "all_sites", M_T)] is not None]
    s = sites[sites.city.isin(p1)]
    keep = {c: part[(c, "background", M_T)] is not None for c in p1}
    r = si.d6(s, lambda t, q: keep[(t if len(t) else q).city.iloc[0]] if len(t) or len(q) else False)
    return {k: v for k, v in r.items() if k not in ("kept", "sites")}


def complete_days(panel: Path, city: str) -> pd.DataFrame:
    """bool, day of the primary window x site: is the station-day complete? Only this column of the daily file is read."""
    import p1v2_io as pio
    import p1v2_spec as sp
    d = pd.read_parquet(Path(panel) / "daily" / pio.file_name(city), columns=["site_id", "date", "complete"])
    d = d[d.complete].assign(date=pd.to_datetime(d.date))
    return pd.crosstab(d.date, d.site_id).reindex(pd.date_range(*sp.load_spec()["window"]["primary_scored"]), fill_value=0) > 0


def k_open(r, complete: pd.DataFrame | None, days: int = OPEN_DAYS) -> int:
    """k_city if the stations closed by the end of the primary window stay closed (reading 29); used for the power of 2027 only. A
    station is open with one complete day in the last `days` days. 0: in some partition the open truth stations hold less than the
    weight a valid day needs, or the pool has no spare input. r: result of city_partitions()."""
    if r is None:
        return 0
    if complete is None:
        return r[0]
    up = complete.iloc[-days:].any()
    up = set(up.index[up])
    if any(sum(w for i, w in zip(p["truth"], p["w"]) if i in up) < VALID_WEIGHT - 1e-6 for p in r[1]):
        return 0
    spare = min(len(up & set(p["pool"])) for p in r[1])
    return max((k for k in K_TRY if k <= r[0] and spare >= k + 1), default=0)


def silent_networks(M: pd.DataFrame) -> pd.DataFrame:
    """Networks that lose more than half of their primary cities to closures: more likely a feed that ended early than closed stations."""
    g = M[M.primary & (M.k_city >= 1)].groupby("network").k_open.agg(cities="size", still_open=lambda x: int((x >= 1).sum()))
    return g[g.still_open < 0.5 * g.cities]


def without(complete: pd.DataFrame, marked: pd.DataFrame, whole: bool) -> tuple[pd.DataFrame, list]:
    """(station-days left, stations left out). whole: a station with one marked complete day is out; otherwise a station that loses days
    and keeps fewer than a truth set needs."""
    hit = complete & marked.reindex(index=complete.index, columns=complete.columns, fill_value=False)
    left = complete & ~hit
    gone = hit.any() if whole else hit.any() & (left.sum() < MIN_TRUTH_DAYS)
    return left, list(gone.index[gone])


def make(sites: pd.DataFrame, primary: set, grid_of, days_of=lambda c: None, marks_of=lambda c: {}) -> tuple[dict, pd.DataFrame, dict]:
    """sites: city, site_id, network, lat, lon, class. grid_of(city) -> (lat, lon, pop). days_of(city) -> complete_days().
    marks_of(city) -> marked_days(): one more set per mark, drawn with the seed of the main set, so a city without marked days keeps it."""
    sites = sites.sort_values(["city", "site_id"]).reset_index(drop=True)
    part, wide, less, seen = {}, {}, {}, {}
    for c, g in sites.groupby("city"):
        ll, dd = grid_of(c), days_of(c)
        seen[c] = dd
        cut = {m: without(dd, x, WITHOUT[m]) for m, x in marks_of(c).items()}
        for mode in ("all_sites", "background"):
            for m_t in (M_T, M_T_SENS):
                part[(c, mode, m_t)] = city_partitions(c, g, ll, mode, m_t, dd)
            wide[(c, mode)] = city_partitions(c, g, ll, mode, M_T, dd, BLOCK_SENS_KM)
            for m, (left, gone) in cut.items():
                less[(c, mode, m)] = city_partitions(c, g, ll, mode, M_T, left, out=gone)
    rule = truth_mode(sites, part, primary)
    mode = rule["primary"]
    rows = []
    for c, g in sites.groupby("city"):
        r, r5 = part[(c, mode, M_T)], part[(c, mode, M_T_SENS)]
        cov = float(np.mean([p["pop_within_5km"] for p in r[1]])) if r else np.nan
        rows.append(dict(city=c, network=g.network.iloc[0], primary=c in primary, k_city=r[0] if r else 0,
                         k_open=k_open(r, seen[c]),
                         k_city_mT5=r5[0] if r5 else 0, n_sites=len(g),
                         min_valid_days=min((p["valid_days"] for p in r[1]), default=0) if r and r[1][0]["valid_days"] is not None else np.nan,
                         distinct_truths=len({tuple(sorted(p["truth"])) for p in r[1]}) if r else 0,
                         pop_within_5km=round(cov, 3), low_coverage=bool(cov < COVER_MIN) if r else False))
    out = {f"{c}|{m}|mT{t}": dict(k_city=v[0], partitions=v[1]) for (c, m, t), v in part.items() if v is not None}
    out |= {f"{c}|{m}|b5": dict(k_city=v[0], partitions=v[1]) for (c, m), v in wide.items() if v is not None}
    out |= {f"{c}|{m}|no_{x}": dict(k_city=v[0], partitions=v[1]) for (c, m, x), v in less.items() if v is not None}
    return out, pd.DataFrame(rows), rule


def marked_days(panel: Path, city: str) -> dict:
    """{mark: bool, day x site} of the daily file; no PM2.5 value is read."""
    import p1v2_io as pio
    d = pd.read_parquet(Path(panel) / "daily" / pio.file_name(city), columns=["site_id", "date", *WITHOUT])
    d = d.assign(date=pd.to_datetime(d.date))
    return {m: d.pivot(index="date", columns="site_id", values=m) > 0 for m in WITHOUT}


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _write(text: str, path: Path) -> None:
    t = path.with_name(path.name + ".tmp")
    t.write_text(text, encoding="utf-8", newline="\n")
    os.replace(t, path)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build"])
    ap.add_argument("--panel", type=Path, default=P1 / "panel")
    a = ap.parse_args()
    if not (a.panel / "manifest.json").exists():
        raise SystemExit(f"no panel in {a.panel}: it is built after the author approves (p1v2_panel.py build)")
    if (a.panel / "assignment.json").exists():
        raise SystemExit("the panel is already assigned; its partitions are frozen")
    S = pd.read_csv(a.panel / "city_sites.csv")
    C = pd.read_csv(a.panel / "cities.csv")
    G = grids()
    lost = sorted(set(S.city) - set(G))
    if lost:
        raise SystemExit(f"no population grid for {len(lost)} panel cities: {lost[:10]}")
    parts, M, rule = make(si.classify(S), set(C[C.primary].city), lambda c: load_grid(*G[c]),
                          lambda c: complete_days(a.panel, c), lambda c: marked_days(a.panel, c))
    made = {n: _sha(a.panel / n) for n in ("manifest.json", "cities.csv", "city_sites.csv")}
    _write(json.dumps(dict(seed=SEED, made_from=made, mode=rule["primary"], rule=rule, sets=parts), indent=1), a.panel / "partitions.json")
    _write(M.to_csv(index=False, lineterminator="\n"), a.panel / "membership.csv")
    print(json.dumps(rule, indent=1))
    P = M[M.primary]
    for k in (1, 3, 5, 8):
        print(f"P{k}: {int((P.k_city >= k).sum())} cities, {P[P.k_city >= k].network.nunique()} networks")
    print(f"open at the end of the data: {int((P.k_open >= 1).sum())} cities, {P[P.k_open >= 1].network.nunique()} networks")
    q = silent_networks(M)
    if len(q):
        print("CHECK THE FEED before the power step; more than half of the cities of these networks went silent:\n" + q.to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
