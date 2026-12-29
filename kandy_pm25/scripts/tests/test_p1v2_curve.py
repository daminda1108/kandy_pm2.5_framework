"""The curve model (plan 10.2). Made-up curves only. Tests that sample need the Stan install; P1V2_SLOW=1 adds the calibration run."""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import p1v2_curve as pc                                                # noqa: E402

needs_stan = pytest.mark.skipif(not (pc.P1 / "stan_paths.env").exists(), reason="Stan is not installed")
TRUE = dict(b0=-0.75, a0=-1.4, g0=0.0, sn=np.array([0.5, 0.4, 0.2]), sc=np.array([0.4, 0.4]), Ln=np.eye(3), Lc=np.eye(2))


@pytest.fixture(scope="module")
def cities():
    return pc.simulate(np.random.default_rng(3), TRUE, [2] * 14, sd=0.08)


# -- data --------------------------------------------------------------------------------------
def score(city, ks, r):
    """The parts of a score_city result the curve reads: two arms, one of them with a lambda grid."""
    keys = [(a, l, k) for k in ks for a, l in (("M", np.nan), ("X", 0.5), ("X", 0.8))]
    A = r.normal(size=(len(keys), len(keys)))
    V = A @ A.T / 1000 + np.eye(len(keys)) * 1e-3
    rows = pd.DataFrame([dict(city=city, network="n", quantity="theta", arm=a, lam=l, k=k, ref="F1", est=r.normal()) for a, l, k in keys])
    return dict(rows=pd.concat([rows, rows.assign(ref="F0", est=99.0)]), info=dict(fstar="F1"),
                vcov=dict(keys=pd.DataFrame(keys, columns=["arm", "lam", "k"]), V=V))


@pytest.mark.parametrize("arm,lam", [("M", None), ("X", {1: 0.8, 2: 0.5, 3: 0.8, 5: 0.8, 8: 0.8})])
def test_curve_data_takes_the_right_rows_and_covariances(arm, lam):
    r = np.random.default_rng(0)
    S = [score("a", (1, 2, 3), r), score("b", (1, 2, 3, 5, 8), r)]
    out = pc.curve_data(S, arm, lam)
    assert [o["k"] for o in out] == [[1, 2, 3], [1, 2, 3, 5, 8]]
    for s, o in zip(S, out, strict=True):
        key = s["vcov"]["keys"]
        for i, k in enumerate(o["k"]):
            m = (key.arm == arm) & (key.k == k) & (True if lam is None else np.isclose(key.lam, lam[k]))
            j = key.index[m][0]
            row = s["rows"][(s["rows"].ref == "F1")].iloc[j]
            assert o["y"][i] == row.est and o["V"][i, i] == s["vcov"]["V"][j, j]
    assert [o["city"] for o in pc.curve_data(S, arm, lam, balanced=8)] == ["b"]


def test_stan_data_pads_short_curves_and_refuses_gaps(cities):
    c = [dict(cities[0], k=[1, 2, 3], y=cities[0]["y"][:3], V=cities[0]["V"][:3, :3]), cities[1]]
    D = pc.stan_data(c)
    assert D["nk"] == [3, 5] and D["kval"] == [1, 2, 3, 5, 8]
    np.testing.assert_allclose(D["V"][0][:3, :3], c[0]["V"], atol=1e-6)
    with pytest.raises(ValueError, match="leading part"):
        pc.stan_data([dict(c[0], k=[1, 3, 5]), cities[1]])


def test_lkj_draws_have_the_right_spread():
    """For LKJ(eta) in d dimensions a correlation is 2 Beta(a, a) - 1 with a = eta + (d - 2) / 2."""
    r = np.random.default_rng(1)
    for d in (2, 3):
        R = np.array([(L := pc.lkj(r, d)) @ L.T for _ in range(4000)])
        assert np.allclose(R[:, range(d), range(d)], 1)
        a = 2 + (d - 2) / 2
        for i in range(1, d):
            assert stats.kstest((R[:, i, 0] + 1) / 2, stats.beta(a, a).cdf).pvalue > 1e-3


# -- the integral behind leave-one-city-out ------------------------------------------------------
@pytest.mark.parametrize("form", ["power", "exponential"])
@pytest.mark.parametrize("fixed", [True, False])
@pytest.mark.parametrize("sig", [0.0, 0.1])
def test_city_likelihood_matches_plain_monte_carlo(form, fixed, sig):
    r = np.random.default_rng(2)
    k, m = np.array([1., 2, 3, 5]), np.array([-0.7, -1.2, 0.1])
    B = np.array([[0.4, 0, 0], [0.1, 0.5, 0], [0.05, -0.1, 0.0 if fixed else 0.3]])
    if fixed:
        B[2] = 0
    V = 0.15 ** 2 * (0.6 + 0.4 * np.eye(4))
    y = np.array([-0.9, -1.1, -1.35, -1.5])
    x = m + r.standard_normal((400000, 3)) @ B.T
    phi, g = 1 / (1 + np.exp(-x[:, 1])), np.exp(x[:, 2])[:, None]
    h = k ** -g if form == "power" else np.exp(-g * (k - 1))
    mu = x[:, [0]] + np.log(phi[:, None] + (1 - phi[:, None]) * h)
    mc = np.log(stats.multivariate_normal(np.zeros(4), V + sig ** 2 * np.eye(4)).pdf(y - mu).mean())
    got = pc.city_loglik(y, V, k, m[None], (B @ B.T)[None], form, np.array([sig]))[0]
    assert abs(got - mc) < 0.03


def test_integration_grid_is_fine_enough_at_small_noise():
    """Code review: with precise scores the old grid (81 x 21) was too coarse."""
    r = np.random.default_rng(4)
    p = TRUE | dict(sig=0.02)
    c = pc.simulate(r, p, [1] * 6, sd=0.04, rho=0.5)
    S = np.diag([0.41, 1.0, 1.0])[None]
    for z in c:
        a, b = (pc.city_loglik(z["y"], z["V"], z["k"], np.array([[-0.75, -1.4, 0.0]]), S, "power", 0.02, *g)[0] for g in ((33, 3), (1201, 0)))
        assert abs(a - b) < 0.01, (a, b)


def test_k50_is_half_of_the_whole_fall():
    for form in pc.FORMS:
        phi, g = 0.3, 0.8
        k = pc.k50(phi, g, form)
        h = k ** -g if form == "power" else np.exp(-g * (k - 1))
        assert np.isclose(np.log(phi + (1 - phi) * h), np.log(phi) / 2) and k > 1


def test_priors_allow_every_plausible_curve():
    """At k = 1 the monitor may help or harm; from 1 to 8 the error never rises, by nothing up to a factor of several."""
    q = pc.prior_check(1500)
    assert 0.5 < q["share_first_monitor_helps"] < 0.9 and q["change_k1_to_k8"][2] <= 0
    assert q["theta1"][0] < np.log(0.1) and 0.2 < q["share_gain_over_half"] < 0.9, q


def test_balanced_and_corrected_curves():
    r = np.random.default_rng(0)
    S = [score("a", (1, 2, 3), r), score("b", (1, 2, 3, 5), r), score("c", (1, 2, 3, 5, 8), r)]
    assert [(o["city"], o["k"][-1], o["V"].shape[0]) for o in pc.curve_data(S, balanced=5)] == [("b", 5, 4), ("c", 5, 4)]
    assert {o["k"][-1] for o in pc.curve_data(S, balanced=3)} == {3}
    for s in S:
        s["rows"] = pd.concat([s["rows"], s["rows"].assign(quantity="thstar", est=s["rows"].est - 1)])
        s["vcov_star"] = dict(s["vcov"], V=s["vcov"]["V"] * 2)
    S[1]["rows"].loc[(S[1]["rows"].quantity == "thstar") & (S[1]["rows"].k == 5), "est"] = np.nan
    S[2]["vcov_star"] = None
    a, b = pc.curve_data(S), pc.curve_data(S, star=True)
    assert [o["city"] for o in b] == ["a"] and np.allclose(b[0]["y"], a[0]["y"] - 1) and np.allclose(b[0]["V"], 2 * a[0]["V"])
    byn = {k: {"n": v} for k, v in {1: 0.8, 2: 0.5, 3: 0.8, 5: 0.8, 8: 0.8}.items()}
    x, y = pc.curve_data(S, "X", byn), pc.curve_data(S, "X", {k: v["n"] for k, v in byn.items()})
    assert all(np.array_equal(i["y"], j["y"]) for i, j in zip(x, y, strict=True))


def test_an_unhealthy_fit_does_not_stop_the_comparison(monkeypatch, cities):
    calls = []

    class Fake:
        def __init__(self, form):
            self.form = form

    def fake_fit(data, **kw):
        calls.append(kw.get("adapt_delta"))
        if data["form"] == 1:
            raise pc.Unhealthy("bad", Fake("exponential"))
        return Fake("power")
    monkeypatch.setattr(pc, "fit", fake_fit)
    monkeypatch.setattr(pc, "loglik", lambda f, D, thin=4: np.random.default_rng(0).normal(-5 if f.form == "power" else -1, 0.1, (2, 200, D["C"])))
    r = pc.compare(cities)
    assert r["choice"] == "power" and r["difference"] < 0 and list(r["unhealthy"]) == ["exponential"] and 0.995 in calls


# -- sampling ------------------------------------------------------------------------------------
@needs_stan
def test_known_curve_is_recovered(cities):
    D = pc.stan_data(cities)
    f = pc.fit(D)
    h = pc.headline(f)
    assert np.isfinite(pc.loglik(f, D, thin=100)).all()                     # the path without covariates
    phi = 1 / (1 + np.exp(-TRUE["a0"]))
    for name, true in (("theta1", TRUE["b0"]), ("phi", phi), ("gamma", 1.0), ("theta_inf", TRUE["b0"] + np.log(phi))):
        w = h[name]["hi90"] - h[name]["lo90"]
        assert h[name]["lo90"] - 0.5 * w < true < h[name]["hi90"] + 0.5 * w, (name, true, h[name])


KW = dict(chains=2, warmup=400, draws=400, strict=False)


@needs_stan
def test_the_true_form_wins():
    c = pc.simulate(np.random.default_rng(8), TRUE, [3] * 6, sd=0.10, form="exponential")
    x = np.random.default_rng(0).normal(size=(len(c), 1))                  # one covariate, so that path runs too
    r = pc.compare(c, x, **KW)
    assert r["choice"] == "exponential" and r["difference"] < 0 and max(r["refitted"].values()) <= 9, r


@needs_stan
def test_a_refit_agrees_with_the_shortcut_where_the_shortcut_is_reliable(cities):
    import arviz as az
    c = [dict(z, V=z["V"] * 6) for z in cities[:14]]                       # noisy curves: Pareto k is low
    D, kw = pc.stan_data(c), dict(KW, draws=3000)                           # 800 draws leave a noise of 0.2
    ll = pc.loglik(pc.fit(D, **kw), D)
    r = az.loo(az.from_dict(posterior={"b0": ll[..., 0]}, log_likelihood={"y": ll}), pointwise=True)
    i = int(np.argmin(r.pareto_k.values))
    assert r.pareto_k.values[i] < 0.6 and abs(pc.exact(c, None, i, "power", **kw)[0] - r.loo_i.values[i]) < 0.25


@needs_stan
def test_one_point_fit_is_the_two_level_mean(cities):
    """REML mean 2026-12-27 from p1v2_meta.R on the same 28 cities: -1.002837."""
    r = pc.parity(cities, 1, -1.002837, chains=2, draws=2500)
    assert r["ok"] and abs(r["stan"] - r["stan_without_prior"]) < 0.03, r


@needs_stan
@pytest.mark.skipif(os.environ.get("P1V2_SLOW") != "1", reason="200 fits (~95 min); set P1V2_SLOW=1")
def test_simulation_based_calibration():
    _, s = pc.sbc(200, 3)
    assert s.p_uniform.min() > 0.01 / len(pc.SBC_PARS), s
