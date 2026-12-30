"""Truth partitions, assignment and the guarded loader (plan 3, 4, 11.2, 12.1, 12.5). Synthetic cities and values only."""
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import p1v2_arms as pa                                                 # noqa: E402
import p1v2_assign as asg                                              # noqa: E402
import p1v2_io as pio                                                  # noqa: E402
import p1v2_panel as pp                                                # noqa: E402
import p1v2_siting as si                                               # noqa: E402
import p1v2_spec as sp                                                 # noqa: E402
import p1v2_synth as sy                                                # noqa: E402
import p1v2_truth as tr                                                # noqa: E402

LAT0, LON0 = 45.0, 7.0


def grid_km(half=12.0, step=0.5):
    g = np.arange(-half, half + step / 2, step)
    x, y = (a.ravel() for a in np.meshgrid(g, g))
    return x, y, np.exp(-np.hypot(x, y) / 5) * 1000


def grid_ll():
    x, y, p = grid_km()
    return LAT0 + y / 111.32, LON0 + x / (111.32 * np.cos(np.radians(LAT0))), p


def city(n, name="c", seed=0, spread=10.0, cls=None, network="N"):
    r = np.random.default_rng(seed)
    x, y = r.uniform(-spread, spread, (2, n))
    return pd.DataFrame(dict(city=name, site_id=[f"{name}_{i:02d}" for i in range(n)], network=network,
                             lat=LAT0 + y / 111.32, lon=LON0 + x / (111.32 * np.cos(np.radians(LAT0))),
                             **{"class": cls if cls is not None else ["background"] * n}))


# -- constants ---------------------------------------------------------------------------------
def test_constants_equal_the_spec():
    t, s = sp.load_spec()["truth"], sp.load_spec()
    assert (tr.M_T, tr.M_T_SENS, tr.PARTS, tr.ATTEMPTS) == (t["m_T"], t["m_T_sensitivity"], t["partitions"],
                                                            t["partition_attempts"])
    assert (tr.BLOCK_KM, tr.WEIGHT_CAP, tr.COVER_KM, tr.COVER_MIN) == (
        t["block_km"], t["weight_cap_share"], t["coverage_radius_km"], t["coverage_flag_below"])
    assert (si.CITY_SHARE, si.NETWORK_SHARE) == tuple(t["background_primary_if"].values())
    assert set(tr.K_TRY) == (set(s["k_grid"]) | set(s["k_exploratory"])) - {0, 2}


# -- partitions --------------------------------------------------------------------------------
def test_same_draws_as_the_synthetic_gate():
    for seed in range(6):
        r = np.random.default_rng(seed)
        x, y = r.uniform(-10, 10, (2, 14))
        g, traffic = grid_km(), r.random(14) < 0.2
        a = tr.draw(x, y, ~traffic, np.ones(14, bool), g, np.random.default_rng(9))
        b = sy.draw_partitions(dict(sx=x, sy=y, n=14, gx=g[0], gy=g[1], pop=g[2], traffic=traffic), np.random.default_rng(9))
        assert (a is None) == (b is None)
        if a:
            assert a[0] == b[0]
            for p, q in zip(a[1], b[1], strict=True):
                assert (tuple(p["truth"]), tuple(p["pool"]), p["seed"]) == (q["truth"], q["pool"], q["seed"])
                np.testing.assert_allclose(p["w"], q["w"])


@pytest.mark.parametrize("m_t", [3, 5])
def test_partition_rules(m_t):
    cls = ["traffic", "industrial"] + ["background"] * 18
    g = city(20, seed=3, cls=cls)
    x, y = tr.to_km(g.lat, g.lon, LAT0, LON0)
    k, parts = tr.city_partitions("c", g, grid_ll(), "background", m_t)
    ix = {s: i for i, s in enumerate(g.site_id)}
    assert len(parts) == 5 and k in (1, 3, 5, 8)
    for p in parts:
        t, q = [ix[s] for s in p["truth"]], [ix[s] for s in p["pool"]]
        assert len(set(t)) == m_t and len(q) >= k + 1
        assert not {0, 1} & set(t) and 1 not in q                       # traffic: inputs only; industrial: nowhere
        for a in t:
            assert all(np.hypot(x[a] - x[b], y[a] - y[b]) >= 2 for b in t if b != a)
            assert all(np.hypot(x[a] - x[b], y[a] - y[b]) > 2 for b in q)
        assert abs(sum(p["w"]) - 1) < 1e-4 and max(p["w"]) <= 0.5 + 1e-6
        n_ok = 19                                                       # all but the industrial site
        assert len(q) + p["n_unused"] + m_t == n_ok
        pa.InfoSet("c", 0, 1, (q[0],), tuple(t), x, y).check()          # the scorer's own guard accepts it


def test_one_truth_site_per_population_tercile():
    n = 30
    g = city(n, seed=1)
    x, y = tr.to_km(g.lat, g.lon, LAT0, LON0)
    cell = tr.voronoi_pop(x, y, *grid_km())
    ter = np.digitize(cell, np.quantile(cell, [1 / 3, 2 / 3]))
    ok = np.ones(n, bool)
    _, parts = tr.draw(x, y, ok, ok, grid_km(), np.random.default_rng(0))
    assert all([ter[i] for i in p["truth"]] == [0, 1, 2] for p in parts)


def test_draw_is_reproducible_and_does_not_depend_on_other_cities():
    A, B = city(12, "a", 1), city(12, "b", 2)
    one = tr.make(A, {"a"}, lambda c: grid_ll())[0]
    two = tr.make(pd.concat([B, A.sample(frac=1, random_state=0)]), {"a", "b"}, lambda c: grid_ll())[0]
    assert all(two[k] == v for k, v in one.items())


def test_city_too_small_or_too_tight_gets_no_partition():
    assert tr.city_partitions("c", city(4), grid_ll(), "all_sites") is None
    assert tr.city_partitions("c", city(12, spread=0.5), grid_ll(), "all_sites") is None


def test_truth_sets_need_180_valid_days():
    """Code review H2: a city passed with 1,000 scored days while its truth set had none."""
    g, days = city(14, seed=4), pd.date_range("2024-01-01", periods=400)
    full = pd.DataFrame(True, index=days, columns=g.site_id)
    k0, a = tr.city_partitions("c", g, grid_ll(), "all_sites")
    k1, b = tr.city_partitions("c", g, grid_ll(), "all_sites", complete=full)
    assert k0 == k1 and all(p | {"valid_days": 400} == q for p, q in zip(a, b, strict=True))
    bad = full.copy()
    dead = [a[0]["truth"][int(np.argmax(a[0]["w"]))]]                                 # without it > 20 % of the weight is gone
    bad[dead] = False
    r = tr.city_partitions("c", g, grid_ll(), "all_sites", complete=bad)
    for p in r[1]:
        assert p["valid_days"] >= 180
        w = dict(zip(p["truth"], p["w"]))
        assert (bad[p["truth"]].to_numpy() @ np.array(p["w"]) >= 0.8 - 1e-5).sum() == p["valid_days"] and w.get(dead[0], 0) <= 0.2 + 1e-6
    half = full.copy()
    half.iloc[179:] = False
    assert tr.city_partitions("c", g, grid_ll(), "all_sites", complete=half) is None
    half.iloc[179] = True
    assert tr.city_partitions("c", g, grid_ll(), "all_sites", complete=half) is not None


def test_cities_that_stay_open():
    """Reading 29: stations silent in the last 60 days of the window count as closed for the power of 2027."""
    days = pd.date_range("2025-06-30", "2026-05-11")
    ids = list("abcdefgh")
    up = pd.DataFrame(True, index=days, columns=ids)
    r = (3, [dict(truth=["a", "b", "c"], w=[0.5, 0.3, 0.2], pool=["d", "e", "f", "g"]), dict(truth=["d", "b", "c"], w=[0.4, 0.4, 0.2], pool=["a", "e", "f", "g"])])

    def shut(*s, last="2026-03-12"):
        x = up.copy()
        x.loc[x.index > last, list(s)] = False
        return tr.k_open(r, x)
    assert tr.k_open(None, up) == 0 and tr.k_open(r, None) == 3 and tr.k_open(r, up) == 3
    assert shut("c") == 3                                                # 80 % of the weight is left, as on a valid day
    assert shut("b") == 0 and shut("c", "a") == 0
    assert shut("g") == 1 and shut("e", "f") == 1 and shut("e", "f", "g") == 0   # as in the draw, one more input than k
    assert shut("h") == 3                                                # a station no set uses
    assert shut("b", last="2026-03-13") == 3                             # one complete day inside the last 60 is enough
    assert tr.k_open(r, up.drop(columns="b")) == 0                       # a station without any complete day


def test_a_network_that_goes_silent_is_named():
    M = pd.DataFrame(dict(network=list("aaabbc"), primary=[True] * 5 + [False], k_city=[3, 1, 1, 1, 1, 1], k_open=[3, 0, 0, 1, 0, 0]))
    q = tr.silent_networks(M)
    assert list(q.index) == ["a"] and q.cities["a"] == 3 and q.still_open["a"] == 1


def test_the_city_list_carries_the_open_count():
    S = pd.concat([city(25, "a", 1), city(25, "b", 2)])
    days = pd.date_range("2025-06-30", "2026-05-11")

    def full(c):
        x = pd.DataFrame(True, index=days, columns=sorted(S[S.city == c].site_id))
        if c == "b":
            x.iloc[-60:] = False
        return x
    M = tr.make(S, {"a", "b"}, lambda c: grid_ll(), full)[1].set_index("city")
    assert M.k_open["a"] == M.k_city["a"] >= 1 and M.k_city["b"] >= 1 and M.k_open["b"] == 0


def test_truth_step_reads_completeness_only(tmp_path):
    (tmp_path / "daily").mkdir()
    pd.DataFrame(dict(site_id=["a", "a", "b"], date=pd.to_datetime(["2023-10-05", "2023-10-06", "2023-10-05"]), complete=[True, False, True])).to_parquet(
        tmp_path / "daily" / "uc_1.parquet")                                          # no pm25 column: reading it would fail
    d = tr.complete_days(tmp_path, "uc_1")
    assert d.sum().to_dict() == {"a": 1, "b": 1} and len(d) > 900


def test_sets_without_marked_days():
    """A city without marked days keeps the main sets; a station with a T640 day is in no set; days not validated do not count."""
    days = pd.date_range("2024-01-01", periods=400)
    S = pd.concat([city(25, "a", seed=5), city(25, "b", seed=6)])
    full = lambda c: pd.DataFrame(True, index=days, columns=S.site_id[S.city == c])                       # noqa: E731

    def marks(c):
        t, p = full(c) & False, full(c) & False
        if c == "b":
            t.iloc[7, :4] = True
            p.iloc[300:] = True
            p.iloc[100:, 5] = True                                                    # 100 validated days: too few to stay
        return dict(t640=t, prelim=p)
    z = tr.make(S, {"a", "b"}, lambda c: grid_ll(), full, marks)[0]
    for m in ("background", "all_sites"):
        assert z[f"a|{m}|no_t640"] == z[f"a|{m}|no_prelim"] == z[f"a|{m}|mT3"]
        used = {i for p in z[f"b|{m}|no_t640"]["partitions"] for i in p["truth"] + p["pool"]}
        assert used and not used & {f"b_{i:02d}" for i in range(4)}
        P = z[f"b|{m}|no_prelim"]["partitions"]
        assert all(p["valid_days"] == 300 and "b_05" not in p["truth"] + p["pool"] for p in P)
        assert {f"b_{i:02d}" for i in range(4)} & {i for p in P for i in p["truth"] + p["pool"]}


def test_block_distance_set():
    out = tr.make(city(25, seed=5, spread=14), {"c"}, lambda c: grid_ll())[0]["c|all_sites|b5"]
    g = city(25, seed=5, spread=14).set_index("site_id")
    x, y = (pd.Series(v, g.index) for v in tr.to_km(g.lat, g.lon, LAT0, LON0))
    for p in out["partitions"]:
        assert min(np.hypot(x[a] - x[b], y[a] - y[b]) for a in p["truth"] for b in p["pool"]) > 5


def test_cap_weights():
    np.testing.assert_allclose(tr.cap_weights([90, 5, 5]), [0.5, 0.25, 0.25])
    np.testing.assert_allclose(tr.cap_weights([1, 0, 0]), [0.5, 0.25, 0.25])
    np.testing.assert_allclose(tr.cap_weights([60, 39, 1]), [0.5, 0.4875, 0.0125])
    np.testing.assert_allclose(tr.cap_weights([98, 1.9, 0.1]), [0.5, 0.475, 0.025])
    np.testing.assert_allclose(tr.cap_weights([1, 1, 1]), [1 / 3] * 3)
    with pytest.raises(ValueError):
        tr.cap_weights([0, 0, 0])


def test_background_truth_is_primary_only_if_it_keeps_the_panel():
    ok = [city(12, f"a{i}", i, network=f"N{i}") for i in range(5)]
    bad = city(12, "z", 9, cls=["traffic"] * 10 + ["background"] * 2, network="N0")
    S = pd.concat(ok + [bad])
    _, M, r = tr.make(S, set(S.city), lambda c: grid_ll())
    assert (r["primary"], r["cities_kept"], r["cities"]) == ("background", 5, 6)
    assert M.set_index("city").k_city["z"] == 0
    worse = [city(12, f"y{i}", i, cls=["traffic"] * 12, network="N0") for i in range(3)]
    _, M, r = tr.make(pd.concat(ok + worse), {c.city.iloc[0] for c in ok + worse}, lambda c: grid_ll())
    assert r["primary"] == "all_sites" and M.set_index("city").k_city["y0"] >= 1


# -- assignment --------------------------------------------------------------------------------
def table(nets):
    """nets: {network: (n_cities, n_scored, k_city, region)}"""
    rows = [dict(city=f"{n}_{i}", network=n, primary=i < 6, k_city=k, region=rg, koppen="C", tropical=False, income="H",
                 scored=i < s) for n, (m, s, k, rg) in nets.items() for i in range(m)]
    M = pd.DataFrame(rows)
    return M.drop(columns="scored"), M[["city", "scored"]]


def test_scored_network_goes_to_discovery_and_twenty_percent_is_the_limit():
    A = asg.assign(*table({"S": (3, 1, 3, "x"), "F": (10, 2, 3, "x"), "G": (9, 2, 3, "x"), "U": (2, 0, 3, "x")}))
    role = {n["network"]: (n["status"], n["role"]) for n in A["networks"]}
    assert role["S"] == ("forced_D", "D") and role["G"] == ("forced_D", "D")
    assert role["F"] == ("fallback", "Cn") and role["U"] == ("untouched", "Cn")
    assert A["cities"]["F_0"] == "excluded" and A["cities"]["F_5"] == "Cn"
    assert A["balance"]["drawn_to_D"] == 0 and A["cn"]["cities"] == 4 + 2     # after the cap, without the scored two


def test_top_up_draw_is_balanced_seeded_and_forty_percent():
    nets = {f"n{i:02d}": (4, 0, 3, "xy"[i % 2]) for i in range(20)}
    A, B = asg.assign(*table(nets)), asg.assign(*table(nets))
    assert A == B and A["balance"]["ok"] and A["balance"]["drawn_to_D"] == 8
    d = [n["region"] for n in A["networks"] if n["role"] == "Cn"]
    assert len(d) == 12 and abs(d.count("x") - 6) <= 1.2
    assert A["branch"] == "A" and A["hypotheses"]["H-M1"] == "secondary"


def test_unbalanced_draw_is_kept_but_fails_branch_a():
    nets = {f"n{i:02d}": (4, 0, 3, "x") for i in range(10)} | {f"s{i:02d}": (4, 1, 3, "y") for i in range(10)}
    A = asg.assign(*table(nets))
    assert not A["balance"]["ok"] and A["cn"]["cities"] == 40 and A["branch"] == "B"


def test_todays_shape_gives_branch_b():
    nets = {f"s{i:02d}": (4, 2, 3, "x") for i in range(22)} | {f"u{i}": (1, 0, 1, "x") for i in range(3)} | {"AQS": (11, 2, 3, "x")}
    A = asg.assign(*table(nets))
    assert A["branch"] == "B" and len(A["cn"]["networks"]) == 4 and A["cn"]["cities"] == 3 + 4
    assert A["confirmation"] == dict(networks=26, cities=22 * 4 + 3 + 6, p3_networks=23)   # 2027: every capped city
    assert A["hypotheses"]["H2"] == "family" and A["hypotheses"]["H3"] == "secondary"
    assert A["hypotheses"]["H-M1"].startswith("decided on D") and A["family2"] == "dropped"


def test_assignment_refuses_missing_information():
    M, s = table({"a": (3, 0, 3, "x"), "b": (3, 0, 3, "x")})
    with pytest.raises(ValueError, match="ledger"):
        asg.assign(M, s.iloc[1:])
    M.loc[0, "region"] = None
    with pytest.raises(ValueError, match="region"):
        asg.assign(M, s)


# -- sealing and the loader --------------------------------------------------------------------
@pytest.fixture
def panel(tmp_path):
    p = tmp_path / "panel"
    (p / "daily").mkdir(parents=True)
    sha = {}
    for c in ("uc_1", "uc_2", "uc_3"):
        f = p / "daily" / f"{c}.parquet"
        pd.DataFrame(dict(city=c, site_id="s", date=pd.date_range("2024-01-01", periods=3), pm25=[1., 2., 3.])).to_parquet(f)
        sha[f"daily/{c}.parquet"] = hashlib.sha256(f.read_bytes()).hexdigest()
    (p / "manifest.json").write_text(json.dumps(dict(sha256=sha)))
    return p


def give_roles(p):
    (p / "assignment.json").write_text(json.dumps(dict(cities={"uc_1": "D", "uc_2": "Cn", "uc_3": "excluded"})))


def test_loader_is_closed_until_the_right_step(panel, tmp_path):
    reg = tmp_path / "REGISTERED.json"
    with pytest.raises(pio.SealedError, match="assignment"):
        pio.load_pm("uc_1", panel, reg)
    give_roles(panel)
    with pytest.raises(pio.SealedError, match="unsealed"):
        pio.load_pm("uc_2", panel, reg)
    assert asg.seal(panel) == 2 and asg.seal(panel) == 0
    assert len(pio.load_pm("uc_1", panel, reg)) == 3
    for c in ("uc_2", "uc_3"):
        with pytest.raises(pio.SealedError, match="registration"):
            pio.load_pm(c, panel, reg)
    choice = panel / "discovery" / "choice.json"
    choice.parent.mkdir()
    choice.write_text("{}")
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=Path(__file__).parent, capture_output=True, text=True).stdout.strip()
    good = dict(osf_id="abcde", code_freeze_hash=head, discovery_hash=pio.sha256(choice))
    for k, bad in (("osf_id", ""), ("osf_id", "https://osf.io/abcde"), ("code_freeze_hash", "x"), ("code_freeze_hash", "0" * 40),
                   ("discovery_hash", "y"), ("discovery_hash", "0" * 64), ("discovery_hash", None)):
        reg.write_text(json.dumps(good | {k: bad}))
        with pytest.raises(pio.SealedError):
            pio.load_pm("uc_2", panel, reg)                             # any text is not a hash; a hash must be of the real thing
    reg.write_text(json.dumps(good))
    assert len(pio.load_pm("uc_2", panel, reg)) == 3
    choice.write_text('{"arm": "X"}')
    with pytest.raises(pio.SealedError):
        pio.load_pm("uc_2", panel, reg)                                 # the choice was changed after registration


def test_loader_refuses_changed_files_and_the_prospective_year(panel, tmp_path, monkeypatch):
    give_roles(panel)
    asg.seal(panel)
    f = panel / "daily" / "uc_1.parquet"
    pd.DataFrame(dict(city="uc_1", site_id="s", date=pd.to_datetime(["2027-04-01"]), pm25=[1.])).to_parquet(f)
    with pytest.raises(pio.SealedError, match="manifest"):
        pio.load_pm("uc_1", panel, tmp_path / "no")
    (panel / "manifest.json").write_text(json.dumps(
        dict(sha256={"daily/uc_1.parquet": hashlib.sha256(f.read_bytes()).hexdigest()})))
    with pytest.raises(pio.SealedError, match="no valid registration"):                      # the date alone does not open the year
        pio.load_pm("uc_1", panel, tmp_path / "no", today=dt.date(2028, 7, 1))
    monkeypatch.setattr(pio, "is_registered", lambda *a: True)
    for day in (dt.date(2027, 6, 1), dt.date(2028, 6, 30)):
        with pytest.raises(pio.SealedError, match="prospective"):
            pio.load_pm("uc_1", panel, tmp_path / "no", today=day)
    assert len(pio.load_pm("uc_1", panel, tmp_path / "no", today=dt.date(2028, 7, 1))) == 1


def test_seal_refuses_while_a_trial_panel_is_readable(panel):
    give_roles(panel)
    d = panel.parent / "panel_proxy" / "daily"
    d.mkdir(parents=True)
    (d / "px.parquet").write_bytes(b"x")
    with pytest.raises(SystemExit, match="trial panels"):
        asg.seal(panel)
    (d / "px.parquet").unlink()
    assert asg.seal(panel) == 2


def test_assignment_refuses_stale_partitions_and_ledger(panel, monkeypatch):
    C = pd.DataFrame(dict(city=["uc_1", "uc_2", "uc_3"], fail=["", "", "lt_5_sites"]))
    C.to_csv(panel / "cities.csv", index=False)
    C[:2].to_csv(panel / "membership.csv", index=False)
    (panel / "partitions.json").write_text(json.dumps(dict(made_from={"cities.csv": pio.sha256(panel / "cities.csv")})))
    ev = panel.parent / "evidence.csv"
    ev.write_text("x")
    monkeypatch.setattr(asg.pl, "newer_than", lambda t: [])
    asg.check_current(panel, ev)
    os.utime(ev, (1e9, 1e9))
    with pytest.raises(SystemExit, match="older than the panel"):
        asg.check_current(panel, ev)
    os.utime(ev, (4e9, 4e9))
    monkeypatch.setattr(asg.pl, "newer_than", lambda t: ["new.csv"])
    with pytest.raises(SystemExit, match="newer than the freshness"):
        asg.check_current(panel, ev)
    C[:1].to_csv(panel / "membership.csv", index=False)
    with pytest.raises(SystemExit, match="different cities"):
        asg.check_current(panel, ev)
    C.assign(x=1).to_csv(panel / "cities.csv", index=False)
    with pytest.raises(SystemExit, match="cities.csv changed"):
        asg.check_current(panel, ev)


def test_ledger_lists_newer_results(tmp_path):
    import p1v2_ledger as pl
    (tmp_path / "a.csv").write_text("x")
    (tmp_path / "p1v2" / "raw").mkdir(parents=True)
    (tmp_path / "p1v2" / "raw" / "b.csv").write_text("x")
    assert pl.newer_than(0, [(tmp_path, "")]) == ["a.csv"] and pl.newer_than(4e9, [(tmp_path, "")]) == []


def test_seal_refuses_a_file_nobody_assigned(panel):
    give_roles(panel)
    (panel / "daily" / "uc_9.parquet").write_bytes(b"x")
    with pytest.raises(SystemExit, match="uc_9"):
        asg.seal(panel)


def test_an_assigned_panel_cannot_be_rebuilt_in_place(panel):
    give_roles(panel)
    with pytest.raises(SystemExit, match="assigned"):
        pp.build(False, panel)


@pytest.mark.skipif(not (si.OSM / "ucdb").exists(), reason="maps not on this machine")
def test_siting_runs_with_every_download_set_present():
    """The popfix set (24 Dec) has polygons but no site list; classify() stopped on it."""
    C = pd.read_csv(tr.P1 / "census_pool.csv").query("cand == 'px_AT_+048.18_+0016.37'").head(4)
    S = C[["site_id", "lat", "lon"]].assign(siting_class=["traffic", None, None, None][:len(C)])
    r = si.classify(S)
    assert r["class_source"].iloc[0] == "declared" and set(r.class_source.iloc[1:]) == {"derived"}


# -- files on disk -----------------------------------------------------------------------------
@pytest.mark.skipif(not (tr.P1 / "static" / "uc_polygons.geojson").exists(), reason="maps not on this machine")
def test_real_grids_lie_inside_their_city():
    G = tr.grids()
    assert len(G) > 300
    for c in sorted(G)[::75]:
        lat, lon, pop = tr.load_grid(*G[c])
        x0, y0, x1, y1 = G[c][1].bounds
        assert len(pop) > 50 and (pop > 0).all() and lat.min() >= y0 and lat.max() <= y1 and lon.min() >= x0 and lon.max() <= x1


@pytest.mark.skipif(not (asg.P1 / "raw" / "worldbank" / "CLASS_FY2026.xlsx").exists(), reason="tables not on this machine")
def test_real_attributes():
    pytest.importorskip("rasterio")
    C = pd.DataFrame(dict(city=list("abcde"), iso=["LK", "FI", "TW", "PR", "NA"], lat=[6.93, 60.17, 25.03, 18.4, -22.56],
                          lon=[79.88, 24.94, 121.56, -66.06, 17.08]))
    A = asg.attributes(C)
    assert A.region.notna().all() and A.income.iloc[:3].tolist() == ["Lower middle income", "High income", "High income"]
    assert A.koppen.tolist() == ["A", "D", "C", "A", "B"] and A.tropical.tolist() == [True, False, False, True, False]
    # two real panel cities whose mean site falls on a water cell; and open ocean
    assert asg.koppen([42.330327, 38.954, 0.0], [-71.047412, 121.630863, -30.0]) == ["D", "D", None]
