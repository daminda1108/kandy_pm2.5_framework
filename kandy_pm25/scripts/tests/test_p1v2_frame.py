"""Joining the input tables to the panel (plan 3.3, 5.1, 12.5; Amendment 7). Made-up panel and values only."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import p1v2_arms as pa                                                 # noqa: E402
import p1v2_frame as fm                                                # noqa: E402
import p1v2_free as fr                                                 # noqa: E402
import p1v2_io as pio                                                  # noqa: E402
import p1v2_score as ps                                                # noqa: E402
import p1v2_siting as si                                               # noqa: E402
import p1v2_static as st                                               # noqa: E402
import p1v2_truth as tr                                                # noqa: E402

FAULT = pd.date_range("2024-02-17", "2024-02-23")
CITIES = {"uc_1": ("N1", 45.0, 7.0, "D"), "uc_2": ("N2", 30.0, 60.0, "D"), "uc_3": ("N3", -20.0, 20.0, "D"),
          "uc_4": ("N4", 10.0, -70.0, "Cn"), "uc_5": ("N1", 45.9, 7.0, "D")}
ISO = dict(uc_1="IT", uc_2="IR", uc_3="BW", uc_4="VE", uc_5="IT", uc_6="ID", uc_7="CA", uc_8="AU")
N_SITES = 12


def make_grid(lat0, lon0):
    g = np.arange(-12, 12.25, 0.5)
    x, y = (a.ravel() for a in np.meshgrid(g, g))
    return lat0 + y / 111.32, lon0 + x / (111.32 * np.cos(np.radians(lat0))), np.exp(-np.hypot(x, y) / 5) * 1000


def write(root, city, d):
    f = root / "daily" / pio.file_name(city)
    d.to_parquet(f)
    m = json.loads((root / "manifest.json").read_text()) if (root / "manifest.json").exists() else dict(sha256={})
    m["sha256"][f"daily/{f.name}"] = hashlib.sha256(f.read_bytes()).hexdigest()
    (root / "manifest.json").write_text(json.dumps(m))


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    """Five cities in four networks; uc_4 is sealed."""
    mp = pytest.MonkeyPatch()
    yield build(tmp_path_factory.mktemp("p") / "panel", CITIES, mp)
    mp.undo()


def build(root, CITIES, mp):
    """PM2.5 = city level x day signal + site noise, CAMS sees the signal."""
    mp.setattr(tr, "load_grid", make_grid)
    mp.setattr(si, "classify", lambda s: s.assign(**{"class": np.where(s.site_id.str.endswith("00"), "traffic", "background")}))
    (root / "daily").mkdir(parents=True)
    (root / "sealed").mkdir()
    n, sites, daily, static = len(fm.DATES), [], [], []
    for i, (c, (net, la, lo, _)) in enumerate(CITIES.items()):
        r = np.random.default_rng(i)
        x, y = r.uniform(-9, 9, (2, N_SITES))
        g = pd.DataFrame(dict(city=c, network=net, site_id=[f"{c}_{j:02d}" for j in range(N_SITES)], lat=la + y / 111.32,
                              lon=lo + x / (111.32 * np.cos(np.radians(la)))))
        sites.append(g)
        z = (12 + 6 * i) * np.exp(0.4 * np.sin(np.arange(n) / 58) + 0.25 * r.standard_normal(n))
        Y = z[:, None] * np.exp(0.1 * r.standard_normal(N_SITES)) + r.normal(0, 1.5, (n, N_SITES))
        ok = r.random((n, N_SITES)) > 0.1
        L = pd.DataFrame(dict(city=c, site_id=np.tile(g.site_id, n), date=np.repeat(fm.DATES, N_SITES), pm25=Y.ravel(), n_hours=24,
                              complete=ok.ravel(), n_fill=np.where(np.repeat(np.arange(n), N_SITES) == 400, 3, 0)))
        L["t640"] = ((i == 0) & L.site_id.str[-2:].isin(["01", "02"])).astype(int)          # two T640 stations in the first city
        L["prelim"] = ((i == 1) & (L.date >= "2026-01-01")).astype(int)                     # the second city: 2026 not validated yet
        write(root, c, L.sample(frac=1, random_state=1))
        F = pd.DataFrame({f: r.standard_normal(n) for f in fr.FEATURES if f not in st.COLS})
        F["cams_pm25"] = z * np.exp(0.2 * r.standard_normal(n))
        for f in ("era5_blh_mean", "era5_ws10"):
            F[f] = np.exp(F[f])
        F.loc[pd.Index(fm.DATES).isin(FAULT), "cams_pm25"] = np.nan
        for f, t in (("cams_cycle", fr.CAMS_CYCLES), ("gfas_version", fr.GFAS_VERSIONS)):
            if f in F:
                F[f] = t[0][-1]
        daily.append(F.assign(city=c, date=fm.DATES))
        static.append(dict(city=c, iso=ISO[c], lat_popw=la, lon_popw=lo, **{k: float(i) for k in st.COLS}))
    S = pd.concat(sites)
    parts, M, _ = tr.make(si.classify(S), set(CITIES), lambda c: make_grid(*CITIES[c][1:3]), lambda c: tr.complete_days(root, c), lambda c: tr.marked_days(root, c))
    S.to_csv(root / "city_sites.csv", index=False)
    M.to_csv(root / "membership.csv", index=False)
    M[["city", "network"]].to_csv(root / "cities.csv", index=False)
    (root / "partitions.json").write_text(json.dumps(dict(mode="background", sets=parts), default=lambda v: v.item()))
    A = dict(cities={c: v[3] for c, v in CITIES.items()}, contingencies=dict(k5="secondary", k8="exploratory"))
    (root / "assignment.json").write_text(json.dumps(A))
    for c in [c for c, v in CITIES.items() if v[3] != "D"]:
        f = root / "daily" / pio.file_name(c)
        f.rename(root / "sealed" / f.name)
    W = dict(root=root, daily=pd.concat(daily, ignore_index=True), static=pd.DataFrame(static), grids={c: v[1:3] for c, v in CITIES.items()})
    W["P"] = fm.Panel(root, W["static"], W["grids"])
    W["F"] = fm.frame(W["P"], W["daily"])
    return W


@pytest.fixture(scope="module")
def free(world):
    return fr.free_estimates(world["F"], fm.meta(world["P"]), ["uc_1", "uc_4"], kinds=("F1lin",))


def test_frame_has_every_input_and_no_day_of_the_faulty_week(world):
    F = world["F"]
    assert set(fr.FEATURES) <= set(F.columns) and not F.duplicated(["city", "date"]).any()
    assert not F.date.isin(FAULT).any()
    assert (F.groupby("city").size() == len(fm.DATES) - len(FAULT)).all()


def test_sealed_city_has_inputs_but_no_label_and_cannot_be_scored(world, free):
    F = world["F"]
    assert F[F.city == "uc_4"].label.isna().all() and F[F.city == "uc_1"].label.notna().sum() > 800
    assert np.isfinite(free[free.city == "uc_4"][["F0", "F1lin"]].to_numpy()).all()
    with pytest.raises(pio.SealedError):
        world["P"].city_input("uc_4", F, free)
    with pytest.raises(pio.SealedError):
        world["P"].labels("uc_4")


def test_label_equals_the_scorer_composite_over_all_eligible_sites(world):
    """R13 label parity: one 'truth set' holding every eligible site gives the same series in the scorer."""
    P = world["P"]
    g, (sx, sy), grid, _ = P.geometry("uc_1")
    Y = fm.site_matrix(pio.load_pm("uc_1", world["root"]), g.site_id.tolist())
    e = np.flatnonzero(g["class"] == "background")
    w = tr.cap_weights(tr.voronoi_pop(sx[e], sy[e], *grid))
    T, ok, _ = ps.composite(Y, w, e, fm.DATES, np.ones(len(fm.DATES), bool))
    L = pd.Series(P.labels("uc_1"), fm.DATES)
    inside = fm.DATES <= fm.W["primary_scored"][1]
    np.testing.assert_allclose(L[inside & ok], T[inside & ok])
    assert L[~inside].isna().all() and L[inside & ~ok].isna().all() and len(e) == N_SITES - 1


def test_label_needs_three_sites():
    Y = np.ones((len(fm.DATES), 4))
    Y[:, 3] = np.nan                                                        # a site without one complete day does not count
    x, y = np.array([0., 3, 6, 9]), np.zeros(4)
    g = (np.arange(10.), np.zeros(10), np.ones(10))
    assert np.isfinite(fm.label(Y, x, y, np.ones(4, bool), g)).any()
    assert np.isnan(fm.label(Y, x, y, np.array([1, 1, 0, 1], bool), g)).all()


def test_site_matrix_follows_ids_not_file_order(world):
    d = pio.load_pm("uc_1", world["root"])
    ids = sorted(d.site_id.unique())[::-1]
    Y = fm.site_matrix(d, ids)
    q = d[(d.site_id == ids[2]) & (d.date == fm.DATES[50])].iloc[0]
    assert (np.isnan(Y[50, 2]) if not q.complete else Y[50, 2] == q.pm25)
    assert np.isfinite(Y[400]).any() and np.isnan(fm.site_matrix(d, ids, drop="n_fill")[400]).all()
    with pytest.raises(ValueError, match="not in city_sites"):
        fm.site_matrix(d, ids[1:])
    with pytest.raises(ValueError, match="two values"):
        fm.site_matrix(pd.concat([d, d]), ids)


def test_city_input_scores_and_skips_the_faulty_week(world, free):
    ci = world["P"].city_input("uc_1", world["F"], free)
    d = pd.Index(ci.dates[ci.scored])
    assert not d.isin(FAULT).any() and d.min() == pd.Timestamp("2023-07-31") and d.max() == pd.Timestamp("2026-05-11")
    ids = world["P"].geometry("uc_1")[0].site_id.tolist()
    raw = world["P"].parts["sets"]["uc_1|background|mT3"]["partitions"]
    assert [tuple(ids[i] for i in p["truth"]) for p in ci.partitions] == [tuple(p["truth"]) for p in raw]
    assert not any("_00" in s for p in raw for s in p["truth"])            # the traffic site is never truth ...
    assert ci.is_traffic.tolist() == [s.endswith("_00") for s in ids]
    lo, hi = ci.strata["via"]
    assert not (lo & hi).any() and abs(lo.sum() - hi.sum()) <= 2 and not (lo & ~ci.scored).any()
    out = ps.score_city(ci, "F1lin", refs=["F1lin", "F0"], B=30)
    th = out["rows"][out["rows"].quantity == "theta"]
    assert np.isfinite(th.est).all() and np.isfinite(out["vcov"]["V"]).all()
    assert ps.pick(out["rows"], "theta", "M", 1, "F1lin").est.iloc[0] < 0   # one real site beats a poor free estimate


def test_theta_covariance_agrees_with_the_reported_variances(world, free):
    out = ps.score_city(world["P"].city_input("uc_1", world["F"], free), "F1lin", B=40)
    k, V = out["vcov"]["keys"], out["vcov"]["V"]
    i = k.index[(k.arm == "M") & (k.k == 1)][0]
    assert np.isclose(V[i, i], ps.pick(out["rows"], "theta", "M", 1, "F1lin").vboot.iloc[0])
    assert np.linalg.eigvalsh(V).min() > -1e-9


# -- planted leaks -----------------------------------------------------------------------------
def test_leak_truth_site_in_the_pool(world, free):
    ci = world["P"].city_input("uc_1", world["F"], free)
    p = ci.partitions[0]
    p["pool"] = p["truth"][:1] + p["pool"]
    with pytest.raises(pa.LeakError):
        ps.score_city(ci, "F1lin", B=0)


def test_target_network_labels_never_change_its_estimate(world, free):
    F = world["F"].copy()
    m = F.city.isin(["uc_1", "uc_5"])                                       # uc_5 shares the network of uc_1
    F.loc[m, "label"] = 1e6
    r = fr.free_estimates(F, fm.meta(world["P"]), ["uc_1"], kinds=("F1lin",))
    np.testing.assert_allclose(r.F1lin, free[free.city == "uc_1"].F1lin)


def test_pm_derived_input_is_refused(world):
    with pytest.raises(fr.LeakError):
        fr.assert_admissible([*fr.FEATURES, "station_mean"])
    with pytest.raises(fr.LeakError, match="missing"):
        fm.frame(world["P"], world["daily"].drop(columns="era5_rh"))


def test_daily_table_must_hold_every_local_day_once(world):
    D = world["daily"]
    with pytest.raises(ValueError, match="every day"):
        fm.features(world["P"].T, D[~((D.city == "uc_2") & (D.date == fm.DATES[9]))], world["static"])
    with pytest.raises(ValueError, match="no daily inputs"):
        fm.features(world["P"].T, D[D.city != "uc_2"], world["static"])


def test_scored_day_without_a_free_estimate_stops(world, free):
    bad = free.copy()
    bad.loc[(bad.city == "uc_1") & (bad.date == "2025-01-10"), "F1lin"] = np.nan
    with pytest.raises(ValueError, match="no free estimate"):
        world["P"].city_input("uc_1", world["F"], bad)


def test_confounders_leave_the_residual_strata():
    """Warm still days: after temperature is taken out, the low stratum is no longer the hot one."""
    r, n = np.random.default_rng(0), len(fm.DATES)
    t = 15 + 12 * r.standard_normal(n)
    hdd, cdd = np.where(t <= 15, 18 - t, 0), np.where(t >= 24, t - 21, 0)
    v = 0.08 * hdd - 0.10 * cdd + 0.3 * r.standard_normal(n)
    F = pd.DataFrame(dict(era5_t2m=t, holiday=0, fireworks=0, gfas_pm25_300km_d1=0.0, era5_blh_mean=500 * np.exp(v), era5_ws10=2.0), fm.DATES)
    day = np.asarray(fm.PRIMARY)
    (a, b), (c, d) = fm.ventilation(F, day), fm.ventilation(F, day, residual=True)
    assert cdd[a].mean() - cdd[b].mean() > 3 and abs(cdd[c].mean() - cdd[d].mean()) < 0.5 and abs(c.sum() - day.sum() / 3) < 3


def test_planted_utc_days_are_caught_at_the_join(world):
    T = world["P"].T.assign(tz="Asia/Tehran")
    D = world["daily"]
    fm.features(T, D.assign(tz="Asia/Tehran"), world["static"])
    with pytest.raises(ValueError, match="different clocks"):
        fm.features(T, D.assign(tz=np.where(D.city == "uc_2", "UTC", "Asia/Tehran")), world["static"])
    with pytest.raises(ValueError, match="which clock"):
        fm.features(T, D, world["static"])


def test_second_provider_in_the_same_centre_never_trains(world, free):
    """Its stations lie in the target's urban centre under another network's name: distance 0, so inside the 300 km zone."""
    m = fm.meta(world["P"]).table
    twin = m[m.city == "uc_1"].assign(city="twin", network="OTHER")
    M = fr.CityMeta(pd.concat([m, twin], ignore_index=True))
    F = pd.concat([world["F"], world["F"][world["F"].city == "uc_1"].assign(city="twin", label=1e6)], ignore_index=True)
    assert "twin" not in M.zone("N1") and "uc_1" not in M.zone("OTHER") and "twin" in M.zone("N2")
    r = fr.free_estimates(F, M, ["uc_1"], kinds=("F1lin",))
    np.testing.assert_allclose(r.F1lin, free[free.city == "uc_1"].F1lin)


def test_an_excluded_city_is_in_neither_set(world, tmp_path):
    import shutil
    for n in ("assignment.json", "cities.csv", "city_sites.csv", "membership.csv", "partitions.json", "manifest.json"):
        shutil.copy(world["root"] / n, tmp_path / n)
    A = json.loads((tmp_path / "assignment.json").read_text())
    A["cities"]["uc_4"] = "excluded"
    (tmp_path / "assignment.json").write_text(json.dumps(A))
    t = fm.meta(fm.Panel(tmp_path, world["static"], world["grids"])).table.set_index("city").loc["uc_4"]
    assert not t.is_d and not t.is_cn


def test_frozen_ventilation_cuts_are_used(world, free):
    X = world["F"][world["F"].city == "uc_1"].set_index("date").reindex(fm.DATES)
    c = fm.vent_cuts(X, fm.PRIMARY)
    a, b = fm.ventilation(X, fm.PRIMARY), fm.ventilation(X, fm.PRIMARY, json.loads(json.dumps(c)))
    assert all((x == y).all() for x, y in zip(a, b))
    lo, _ = fm.ventilation(X.assign(era5_ws10=X.era5_ws10 / 50), fm.PRIMARY, c)               # a still year: nearly all days are low
    assert lo.sum() > 0.9 * (fm.PRIMARY & X.era5_ws10.notna()).sum()


def test_options_of_the_robustness_checks(world, free):
    P, F = world["P"], world["F"]
    ci = P.city_input("uc_1", F, free, equal_weights=True)
    assert all((p["w"] == 1 / len(p["w"])).all() for p in ci.partitions)
    d = P.city_input("uc_1", F, free, drop="n_fill")
    assert np.isnan(d.Y[400]).all() and np.isfinite(ci.Y[400]).any() and ci.grid is not None and ci.fireworks is not None


def test_days_can_be_left_out_by_their_mark(world, free):
    P, F = world["P"], world["F"]
    a, b = P.city_input("uc_1", F, free, drop="t640"), P.city_input("uc_1", F, free)
    ids = P.sites[P.sites.city == "uc_1"].site_id.tolist()
    t = {ids.index("uc_1_01"), ids.index("uc_1_02")}
    assert not any(t & (set(p["truth"]) | set(p["pool"])) for p in a.partitions) and any(t & (set(p["truth"]) | set(p["pool"])) for p in b.partitions)
    late = fm.DATES >= "2026-01-01"
    y = fm.site_matrix(P.pm("uc_2"), P.sites[P.sites.city == "uc_2"].site_id.tolist(), "prelim")
    assert np.isnan(y[late]).all() and np.isfinite(y[~late]).any()
    l0, l1 = P.labels("uc_2"), P.labels("uc_2", "prelim")
    assert np.isnan(l1[late]).all() and np.isfinite(l0[late & fm.PRIMARY]).any()
    with pytest.raises(ValueError, match="no column"):
        fm.site_matrix(P.pm("uc_2").drop(columns="t640"), [], "t640")
    few = fm.PRIMARY & (fm.DATES >= "2025-12-01")                                             # 31 validated days
    with pytest.raises(KeyError, match="too few days"):
        P.city_input("uc_1", F, free, drop="t640", scored=few & ~late)


def test_every_country_of_the_plan_has_a_region():
    iso = pd.concat([pd.read_csv(f, keep_default_na=False) for f in tr.P1.glob("candidate_centres*.csv")]).iso
    assert set(iso) <= set(fm.SUBREGION) and fm.SUBREGION["KR"] == fm.SUBREGION["CN"] != fm.SUBREGION["TH"]


def test_periods_follow_the_station_and_fill_gaps():
    d = pd.DataFrame(dict(site_id=["a", "a", "b"], date=[fm.DATES[1], fm.DATES[5], fm.DATES[0]], period=[0, 1, 0]))
    p = fm.period_matrix(d, ["b", "a"])
    assert p[4, 1] == 0 and p[5, 1] == 1 and p[-1, 1] == 1 and (p[:, 0] == 0).all()
    assert fm.period_matrix(d.assign(period=0), ["a", "b"]) is None and fm.period_matrix(d.drop(columns="period"), ["a"]) is None


def test_no_assignment_no_panel(world, tmp_path):
    with pytest.raises(FileNotFoundError):
        fm.Panel(tmp_path, world["static"], world["grids"])


# -- small rules -------------------------------------------------------------------------------
def test_only_the_declared_gdp_gap_is_filled():
    S = pd.DataFrame(dict(city=["a", "b"], iso=["TW", "FR"], gdp_pc_ppp=[np.nan, 5.0]))
    inc = pd.Series({"FR": "High income", "US": "High income", "PE": "Upper middle income"})
    assert fm.fill_gdp(S, {"FR": 40., "US": 60., "PE": 1.}, inc).gdp_pc_ppp.tolist() == [50.0, 5.0]
    with pytest.raises(ValueError, match="XK"):
        fm.fill_gdp(S.assign(iso=["XK", "FR"]), {"FR": 40.}, inc)


def test_ventilation_is_relative_to_the_calendar_month():
    r = np.random.default_rng(0)
    n = len(fm.DATES)
    season = np.where(np.isin(fm.DATES.month, (12, 1, 2)), 0.1, 1.0)
    F = pd.DataFrame(dict(era5_blh_mean=1000 * season * np.exp(r.standard_normal(n)), era5_ws10=np.ones(n), era5_t2m=20.0, holiday=0, fireworks=0, gfas_pm25_300km_d1=0.0), index=fm.DATES)
    lo, hi = fm.ventilation(F, fm.PRIMARY)
    winter = np.isin(fm.DATES.month, (12, 1, 2)) & fm.PRIMARY
    assert abs(lo[winter].mean() - 1 / 3) < 0.05 and abs(hi[winter].mean() - 1 / 3) < 0.05
