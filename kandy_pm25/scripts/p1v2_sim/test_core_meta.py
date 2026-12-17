"""Sanity tests for core_meta (run: python test_core_meta.py). Known closed forms only."""
import numpy as np
from scipy import stats
import core_meta as cm


def test_cr2_reduces_to_classic():
    rng = np.random.default_rng(0)
    y = rng.normal(0.3, 1, 12); v = np.full(12, 1e-8); net = np.arange(12)
    fit = cm.reml_fit(y, v, net)
    Vc, df = cm.cr2(fit)
    # with one row per cluster and equal weights CR2 = s^2/n and df = n-1
    assert abs(Vc - y.var(ddof=1) / 12) < 1e-4 * Vc, (Vc, y.var(ddof=1) / 12)
    assert abs(df - 11) < 1e-3, df
    assert abs(fit['beta'][0] - y.mean()) < 1e-6


def test_reml_matches_grid():
    rng = np.random.default_rng(1)
    net = np.repeat(np.arange(10), 3)
    y = rng.normal(0, 0.5, 10)[net] + rng.normal(0, 0.3, 30) + rng.normal(0, 0.2, 30)
    v = np.full(30, 0.04)
    fit = cm.reml_fit(y, v, net)
    # brute-force REML on a grid
    best = (np.inf, None)
    for tn in np.linspace(0, 1.2, 61):
        for tc in np.linspace(0, 1.0, 51):
            S = np.diag(tc ** 2 + v) + tn ** 2 * (net[:, None] == net[None])
            Si = np.linalg.inv(S); one = np.ones(30)
            a = one @ Si @ one; mu = one @ Si @ y / a; r = y - mu
            nll = 0.5 * (np.linalg.slogdet(S)[1] + np.log(a) + r @ Si @ r)
            if nll < best[0]:
                best = (nll, (tn, tc))
    assert abs(np.sqrt(fit['tn2']) - best[1][0]) < 0.03 and abs(np.sqrt(fit['tc2']) - best[1][1]) < 0.03, (fit, best)


def test_null_calibration_quick():
    rng = np.random.default_rng(2)
    rej = 0; n = 400
    for _ in range(n):
        net = np.repeat(np.arange(12), 3)
        y = rng.normal(0, 0.5, 12)[net] + rng.normal(0, 0.4, 36) + rng.normal(0, 0.2, 36)
        r = cm.engine_test(y, np.full(36, 0.04), net)
        rej += r['p'] < 0.05
    assert rej / n < 0.08, rej / n


if __name__ == '__main__':
    test_cr2_reduces_to_classic(); print('cr2 ok')
    test_reml_matches_grid(); print('reml ok')
    test_null_calibration_quick(); print('null ok')
