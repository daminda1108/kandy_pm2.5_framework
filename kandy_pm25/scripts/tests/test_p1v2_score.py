"""Synthetic tests for the Paper 1 v2 scorer, arms, free estimate and stage-2 rules (no panel data is read).

Known-answer checks (closed form), the §12.5 planted-leak tests that live at this level, Amendment 3 rules
(F3 pooled V, F5/F7 margins, A2/A6 choice rules, A3/A5 free-estimate guards)."""
import shutil
import os
import subprocess

import numpy as np
import pandas as pd
import pytest

import p1v2_arms as pa
import p1v2_free as pf
import p1v2_meta as pm
import p1v2_score as ps


# ── known-answer city: exchangeable Gaussian sites, no gaps ─────────────────────────────────────────────────
def _gauss_city(n_days=20000, sig=3.0, sigF=5.0, n_sites=9, seed=1, ks=(1, 2, 3)):
    rng = np.random.default_rng(seed)
    dates = pd.date_range("1990-01-01", periods=n_days + 30)
    Z = 40 + 10 * np.sin(np.arange(len(dates)) / 40) + rng.normal(0, 4, len(dates))
    Y = Z[:, None] + rng.normal(0, sig, (len(dates), n_sites))
    F = Z + rng.normal(0, sigF, len(dates))
    sx = np.arange(n_sites) * 5.0
    truth = (0, 1, 2)
    parts = [dict(truth=truth, pool=tuple(range(3, n_sites)), w=np.ones(3) / 3, seed=0)]
    scored = np.zeros(len(dates), bool); scored[30:] = True
    return ps.CityInput(city="c", network="n", dates=dates, window=np.ones(len(dates), bool), scored=scored, Y=Y,
                        sx=sx, sy=np.zeros(n_sites), is_traffic=np.zeros(n_sites, bool), F={"F1": F},
                        partitions=parts, ks=ks, centre=(0.0, 0.0), seed=3)


def test_theta_matches_closed_form():
    sig, sigF = 3.0, 5.0
    ci = _gauss_city(sig=sig, sigF=sigF)
    r = ps.score_city(ci, "F1", B=0, check=True)["rows"]
    for k in (1, 2, 3):
        th = ps.pick(r, "theta", "M", k, "F1").est.iloc[0]
        expect = np.log((sig ** 2 / k + sig ** 2 / 3) / (sigF ** 2 + sig ** 2 / 3))
        assert abs(th - expect) < 0.03, (k, th, expect)
    # H4 = theta(3) - theta(1)
    h4 = ps.pick(r, "h4", "M", 3, "F1").est.iloc[0]
    assert abs(h4 - np.log((1 / 3 + 1 / 3) / (1 + 1 / 3))) < 0.03


def test_x_arm_endpoints():
    r = ps.score_city(_gauss_city(n_days=600), "F1", B=20)["rows"]
    m = ps.pick(r, "theta", "M", 1, "F1").est.iloc[0]
    rr = ps.pick(r, "theta", "R", 1, "F1").est.iloc[0]
    x1 = ps.pick(r, "theta", "X", 1, "F1", lam=1.0).est.iloc[0]
    x0 = ps.pick(r, "theta", "X", 1, "F1", lam=0.0).est.iloc[0]
    assert np.isclose(m, x1) and np.isclose(rr, x0)
    h2 = r[(r.quantity == "h2") & np.isclose(r.lam, 1.0)].est.iloc[0]
    assert abs(h2) < 1e-12


def test_bootstrap_same_days_and_finite():
    out = ps.score_city(_gauss_city(n_days=400), "F1", B=50)
    r = out["rows"]
    th = r[r.quantity == "theta"]
    assert np.isfinite(th.est).all() and (th.vboot > 0).all()


def test_composite_fills_missing_site_with_its_month_mean():
    dates = pd.date_range("2024-01-01", periods=60)
    Y = np.column_stack([np.full(60, 10.0), np.full(60, 20.0), np.full(60, 30.0)])
    Y[5, 2] = np.nan
    T, valid, jk = ps.composite(Y, np.array([0.4, 0.4, 0.2]), (0, 1, 2), dates, np.ones(60, bool))
    assert np.allclose(T, 18.0)           # site 3 missing: its month mean enters the level, anomaly 0
    assert valid[5]                        # 0.8 of the weight present


def test_composite_valid_rule():
    dates = pd.date_range("2024-01-01", periods=40)
    Y = np.full((40, 3), 10.0); Y[3, 0] = np.nan
    _, valid, _ = ps.composite(Y, np.array([0.5, 0.3, 0.2]), (0, 1, 2), dates, np.ones(40, bool))
    assert not valid[3] and valid[4]


# ── §12.5 planted leaks (arm/scorer level) ───────────────────────────────────────────────────────────────
def test_leak_truth_site_in_pool():
    ci = _gauss_city(n_days=100)
    ci.partitions[0]["pool"] = (2, 3, 4, 5)          # site 2 is a truth site
    with pytest.raises(pa.LeakError):
        ps.score_city(ci, "F1", B=0)


def test_leak_fitting_station_outside_k():
    sx = np.arange(6) * 5.0
    with pytest.raises(pa.LeakError):
        pa.InfoSet("c", 0, 1, (3, 4), (0, 1, 2), sx, np.zeros(6)).check()


def test_leak_input_within_block():
    sx = np.array([0, 5, 10, 11.5, 20.0])
    with pytest.raises(pa.LeakError):
        pa.InfoSet("c", 0, 1, (3,), (0, 1, 2), sx, np.zeros(5)).check()


def test_recalibration_uses_past_only():
    rng = np.random.default_rng(0)
    M = 20 + rng.normal(0, 3, 300); F = 15 + rng.normal(0, 3, 300)
    pa.check_fit_uses_past(pa.recal_beta(M, F), M, F, [50, 120, 250])


def test_leak_recalibration_using_day_t(monkeypatch):
    def leaky(M, F):                      # no shift: day t enters its own beta
        lr = pd.Series(np.log(np.maximum(M, 1)) - np.log(np.maximum(F, 1)))
        return lr.rolling(90, min_periods=1).median().to_numpy()
    rng = np.random.default_rng(0)
    M = 20 + rng.normal(0, 3, 300); F = 15 + rng.normal(0, 3, 300)
    monkeypatch.setattr(pa, "recal_beta", leaky)
    with pytest.raises(pa.LeakError):
        pa.check_fit_uses_past(leaky(M, F), M, F, [50, 120])


def test_leak_truth_changes_with_k():
    with pytest.raises(pa.LeakError):
        pa.check_same_across_k({1: ("a", "x"), 3: ("b", "x")})


def test_nested_orderings():
    subs = pa.make_subsets(list(range(20)), (1, 2, 3, 5), np.random.default_rng(0))
    assert len(subs[1]) == 20                       # C(20,1) <= 100: every site
    for a, b in zip(subs[3], subs[5]):
        assert a == b[:3]                           # nested in k
    assert all(len(set(s)) == 5 for s in subs[5])


def test_operator_first_is_background_nearest_centre():
    sx = np.array([0.0, 1.0, 5.0, 0.2]); sy = np.zeros(4)
    o = pa.operator_order((1, 2, 3), sx, sy, np.array([False, False, False, True]), (0.0, 0.0))
    assert o == [1]                                 # site 3 is nearer but traffic


# ── free estimate guards (R2, R3, A3, A5) ────────────────────────────────────────────────────────────────
def _meta():
    t = pd.DataFrame(dict(city=["a1", "a2", "b1", "c1", "d1", "e1"], network=["A", "A", "B", "C", "D", "E"],
                          lat=[0, 0.5, 1.0, 20, 40, -30], lon=[0, 0.5, 1.0, 20, 40, 100],
                          is_d=[True, True, True, True, False, True], is_cn=[False, False, False, False, True, False]))
    return pf.CityMeta(t)


def test_training_excludes_network_zone_and_cn():
    m = _meta()
    tr = m.training_cities("A")
    assert tr == ["c1", "e1"]                       # b1 within 300 km (a same-UC-like neighbour); d1 is Cn
    m.check_training(tr, "A")
    for bad in (["a2"], ["b1"], ["d1"]):
        with pytest.raises(pf.LeakError):
            m.check_training(bad, "A")


def test_city_in_both_sets_refused():
    t = _meta().table.copy(); t.loc[0, "is_cn"] = True
    with pytest.raises(pf.LeakError):
        pf.CityMeta(t)


def test_feature_guards():
    with pytest.raises(pf.LeakError):
        pf.require_covers(["cams_pm25"])
    cols = list(pf.FEATURES)
    assert pf.require_covers(cols) == list(pf.FEATURES)
    with pytest.raises(pf.LeakError):
        pf.require_covers(cols[1:], allow={cols[0]: ""})
    pf.require_covers(cols[1:], allow={cols[0]: "not available for this network"})
    for bad in ("n_stations", "pm25_obs_lag1", "acag_2019_2023", "maiac_aod", "site_dz"):
        with pytest.raises(pf.LeakError):
            pf.assert_admissible([*cols, bad])


def test_prediction_nan_refused():
    tr = pd.DataFrame(dict(a=[1.0, 2, 3]))
    te = pd.DataFrame(dict(a=[1.0, np.nan]))
    with pytest.raises(pf.LeakError):
        pf.assert_prediction_coverage(tr, te)


def test_cams_cycle_table():
    d = pd.to_datetime(["2024-11-11", "2024-11-12", "2026-05-12", "2027-06-01"])
    assert list(pf.cams_cycle(d)) == [0, 1, 2, 2]
    assert list(pf.cams_cycle(d, freeze_at="49R1")) == [0, 1, 1, 1]


def test_fire_archive_version_and_blanked_days():
    assert "gfas_version" in pf.FEATURES
    assert list(pf.gfas_version(pd.to_datetime(["2025-12-31", "2026-01-01", "2027-06-01"]))) == [0, 1, 1]
    lat, lon, x = np.array([70.0, 66.0]), np.array([-20.0, 100.0]), np.ones((2, 2))
    b = pf.gfas_blank(x, "2024-08-14", lat, lon)
    assert np.isnan(b[0, 1]) and np.isnan(b).sum() == 1
    assert np.array_equal(pf.gfas_blank(x, "2024-08-14", lat, lon % 360), b, equal_nan=True)     # 0-360 longitudes
    assert not np.isnan(pf.gfas_blank(x, "2024-08-15", lat, lon)).any()


def _toy_frame(n=600, seed=0):
    rng = np.random.default_rng(seed)
    cams = rng.lognormal(3, 0.4, n)
    X = {c: rng.normal(0, 1, n) for c in pf.FEATURES}
    X["cams_pm25"] = cams; X["cams_pm25_3d"] = cams; X["cams_cycle"] = np.ones(n)
    X["gfas_version"] = np.zeros(n)
    df = pd.DataFrame(X)
    df["label"] = 0.8 * cams + rng.normal(0, 3, n)
    df["city"] = np.repeat([f"c{i}" for i in range(6)], n // 6)
    return df


def test_lgbm_deterministic_and_monotone():
    pytest.importorskip("lightgbm")
    tr = _toy_frame(); te = _toy_frame(seed=1).iloc[:50].copy()
    feats = list(pf.FEATURES)
    a = pf.fit_predict(tr, te, feats, "F1", n_seeds=2)
    b = pf.fit_predict(tr, te, feats, "F1", n_seeds=2)
    assert np.array_equal(a, b)
    hi = te.copy(); hi["cams_pm25"] *= 2; hi["cams_pm25_3d"] *= 2
    assert (pf.fit_predict(tr, hi, feats, "F1", n_seeds=2) >= a - 1e-9).all()
    lg = pf.fit_predict(tr, te, feats, "F1log", n_seeds=2)
    assert np.isfinite(lg).all() and abs(np.log(lg.mean() / a.mean())) < 0.3


# ── stage 2 rules ─────────────────────────────────────────────────────────────────────────────────────────
def test_holm_and_gate():
    assert pm.holm({"a": 0.01, "b": 0.03, "c": 0.04}) == {"a": True, "b": False, "c": False}
    assert pm.holm({"a": 0.01, "b": 0.02, "c": 0.04}) == {"a": True, "b": True, "c": True}
    out = pm.family(0.2, {"H2": 0.0001})
    assert out == {"H1": False, "H2": False}
    out = pm.family(0.01, {"H2": 0.001, "H3": 0.001}, extra_success={"H3": False})
    assert out["H2"] and not out["H3"]


def test_count_rules():
    assert pm.membership(19, 19, 0.4) == ["H2"]
    assert pm.membership(18, 18, 0.4) == []
    assert pm.membership(20, 20, 0.6) == ["H2", "H3", "H4", "HM1"]


def test_pooled_v_and_margins():
    assert np.allclose(pm.pooled([1.0, 3.0]), [2.0, 2.0])
    assert np.isclose(pm.H2_MARGIN, np.log(0.95)) and np.isclose(pm.H4_MARGIN, np.log(0.9))


def test_h3_cluster_t():
    hits = pd.DataFrame(dict(network=np.repeat(range(20), 3), hit=np.tile([1, 1, 0], 20) == 1))
    r = pm.h3_test(hits)
    assert np.isclose(r["coverage"], 2 / 3) and not r["in_band"] and r["p"] > 0.05


def test_choose_lambda_minimises_network_mean():
    rows = []
    for net in range(4):
        for lam in pa.LAMBDA_GRID:
            rows.append(dict(city=f"c{net}", network=net, k=1, lam=lam, est=(lam - 0.6) ** 2))
    assert pm.choose_lambda(pd.DataFrame(rows))[1] == pytest.approx(0.6)


def _r_engine_available() -> bool:
    """Rscript with metafor and clubSandwich (CI runners have R but not these packages)."""
    if shutil.which("Rscript") is None:
        return False
    r = subprocess.run(["Rscript", "-e", "quit(status = !all(sapply(c('metafor','clubSandwich'), requireNamespace, quietly = TRUE)))"],
                       capture_output=True)
    return r.returncode == 0


@pytest.mark.skipif(not _r_engine_available(), reason="R with metafor and clubSandwich not installed")
def test_engine_gives_a_p_value_when_networks_do_not_differ():
    """metafor's default optimiser stops without converging on about 1 in 20 such sets (2026-12-27)."""
    sizes = [1, 1, 2, 3, 3, 4, 5, 6, 8, 10] * 2
    net = np.repeat(np.arange(20), sizes)
    rng = np.random.default_rng(4)
    J = [pm.make_job(f"j{i}", pd.DataFrame(dict(city=np.arange(len(net)), network=net, vboot=0.0169,
                                               est=rng.normal(0.1, 0.2, len(net)))), "two.sided") for i in range(30)]
    r = pm.run_engine(pd.concat(J), 2)
    assert r.p.notna().all() and (r.tau2_net < 1e-4).any()


@pytest.mark.skipif(not _r_engine_available(), reason="R with metafor and clubSandwich not installed")
def test_engine_contain_df_and_both_must_reject():
    rng = np.random.default_rng(0)
    d = pd.DataFrame(dict(city=[f"c{i}" for i in range(30)], network=np.repeat(range(10), 3),
                          est=rng.normal(-0.4, 0.5, 30), vboot=0.02))
    r = pm.run_engine(pm.make_job("t", d, "less")).iloc[0]
    assert r.df_reml == 9                            # F9: contain df = networks - 1 for the intercept model
    assert r.p == max(r.p_reml, r.p_cr2)


def test_engine_constants_match_spec():
    """p1v2_meta.R hard-codes the engine settings; they must be the spec's (engine: block)."""
    import re
    import p1v2_spec as pspec
    eng = pspec.load_spec()["engine"]
    src = pm.R_SCRIPT.read_text(encoding="utf-8")
    call = re.search(r"cwb <- tryCatch\(cwb_wald\((.*?)error = function", src, re.S).group(1)
    assert f"R = {eng['cwb_R']}" in call and f"seed = {eng['cwb_seed']}" in call
    assert f'auxiliary_dist = "{eng["wildmeta_weights"]}"' in call
    assert f"rob$ddf < {eng['cr2_min_df']}" in src
    assert f'res$cwb_weights <- "{eng["wildmeta_weights"]}"' in src


def _wildmeta_available() -> bool:
    if not _r_engine_available():
        return False
    return subprocess.run(["Rscript", "-e", "quit(status = !requireNamespace('wildmeta', quietly = TRUE))"],
                          capture_output=True).returncode == 0


@pytest.mark.skipif(not _wildmeta_available(), reason="R with metafor, clubSandwich and wildmeta not installed")
@pytest.mark.skipif(os.environ.get("P1V2_SLOW") != "1", reason="4,999 refits (~23 min); set P1V2_SLOW=1")
def test_engine_wild_bootstrap_below_df4_with_recorded_versions():
    """Three networks give a CR2 df < 4, so the job goes to the Webb cluster wild bootstrap (p1v2_cwb.R, null mean
    0), which must return a finite p with p = max(p_reml, p_cwb); the package versions the engine reports must be
    the ones recorded in the spec (F9)."""
    import p1v2_spec as pspec
    eng = pspec.load_spec()["engine"]
    rng = np.random.default_rng(1)
    d = pd.DataFrame(dict(city=[f"c{i}" for i in range(9)], network=np.repeat(range(3), 3),
                          est=rng.normal(-0.4, 0.5, 9), vboot=0.02))
    r = pm.run_engine(pm.make_job("t", d, "less")).iloc[0]
    assert r.df_cr2 < eng["cr2_min_df"]
    assert r.cwb_weights == eng["wildmeta_weights"]
    assert r.cwb == "yes", r.err
    assert np.isfinite(r.p_cr2) and 0 <= r.p_cr2 <= 1 and r.p == max(r.p_reml, r.p_cr2)
    assert r.cwb_failed_refits < 50                  # under 1 % of the 4,999 refits
    assert str(r.metafor) == eng["metafor_version"]
    assert str(r.clubSandwich) == eng["clubsandwich_version"]
    assert str(r.wildmeta) == eng["wildmeta_version"]


@pytest.mark.skipif(not _wildmeta_available(), reason="R with metafor, clubSandwich and wildmeta not installed")
@pytest.mark.skipif(os.environ.get("P1V2_SLOW") != "1", reason="784 refits (~7 min); set P1V2_SLOW=1")
def test_cwb_matches_wildmeta():
    """p1v2_cwb.R reproduces wildmeta draw for draw where wildmeta works (a moderator in the model), for the slope
    and for the intercept, Webb six and Rademacher, on network/city models (small R to keep the test short)."""
    here = pm.R_SCRIPT.parent
    r = subprocess.run(["Rscript", str(here / "p1v2_cwb_check.R"), str(here / "p1v2_cwb.R"), "49", "2"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-2000:]


def test_choose_lambda_tie_goes_to_largest():
    rows = [dict(city=f"c{n}", network=f"n{n}", k=1, lam=lam, est=0.0 if lam >= 0.5 else 1.0)
            for n in range(3) for lam in (0.0, 0.5, 0.8, 1.0)]
    assert pm.choose_lambda(pd.DataFrame(rows))[1] == pytest.approx(1.0)
