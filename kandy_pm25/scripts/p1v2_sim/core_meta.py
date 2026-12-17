"""Stage 2 of the Paper 1 v2 pipeline in numpy/scipy (plan v2 §9, §10.1): a replica of the metafor/clubSandwich calls.

    rma.mv(yi, V, random = ~ 1 | network/city, method = "REML", test = "t", dfs = "contain")
    robust(fit, cluster = network, clubSandwich = TRUE)       # CR2 + Satterthwaite
    wildmeta::Wald_test_cwb(...) if the CR2 df < 4             # cluster wild bootstrap
    p = max(p_reml, p_cr2)

Approximations (stated in the report, §3.3):
  * V is diagonal (one row per city; within-city covariance is irrelevant for one row per city).
  * dfs = "contain" for an intercept or a network-level moderator is taken as (networks - p); for a city-level
    moderator as (cities - networks - p_city) [verify against the installed metafor].
  * CR2 follows clubSandwich's CR2(inverse_var = TRUE) with the upper Cholesky factor of the working covariance and the
    Satterthwaite df of Pustejovsky & Tipton (2018) under the working model.
  * The cluster wild bootstrap keeps the full-model variance components fixed (wildmeta refits them each draw), and
    uses Rademacher weights with R = 999 (plan: Webb if available, R = 4999).
"""
from __future__ import annotations

import numpy as np
from scipy import optimize, stats


def _blocks(net):
    _, inv = np.unique(net, return_inverse=True)
    return [np.flatnonzero(inv == g) for g in range(inv.max() + 1)]


def _sigma_blocks(v, blocks, tn2, tc2):
    return [tn2 * np.ones((len(b), len(b))) + np.diag(tc2 + v[b]) for b in blocks]


def reml_fit(y, v, net, X=None, start=None):
    """Three-level REML (city within network) with known sampling variances v; vectorised over networks."""
    y = np.asarray(y, float); v = np.asarray(v, float)
    X = np.ones((len(y), 1)) if X is None else np.asarray(X, float)
    blocks = _blocks(net)
    _, inv = np.unique(net, return_inverse=True)
    G = np.zeros((len(blocks), len(y))); G[inv, np.arange(len(y))] = 1.0

    def parts(tn2, tc2):
        d = 1.0 / (tc2 + v)
        a = G @ d
        den = 1 + tn2 * a
        dX = d[:, None] * X
        S1 = G @ dX
        s2 = G @ (d * y)
        XtWX = X.T @ dX - (S1.T * (tn2 / den)) @ S1
        XtWy = dX.T @ y - S1.T @ (tn2 * s2 / den)
        logdet = np.log(tc2 + v).sum() + np.log(den).sum()
        return XtWX, XtWy, logdet, d, den

    def nll(par):
        tn2, tc2 = par[0] ** 2, par[1] ** 2
        XtWX, XtWy, logdet, d, den = parts(tn2, tc2)
        try:
            beta = np.linalg.solve(XtWX, XtWy)
        except np.linalg.LinAlgError:
            return 1e12
        r = y - X @ beta
        q = (d * r * r).sum() - tn2 * ((G @ (d * r)) ** 2 / den).sum()
        return 0.5 * (logdet + np.linalg.slogdet(XtWX)[1] + q)

    best = None
    sd0 = np.std(y) if len(y) > 1 else 0.1
    starts = [[0.5 * sd0, 0.5 * sd0], [1e-3, 0.7 * sd0], [0.7 * sd0, 1e-3]] if start is None else [start]
    for st in starts:
        res = optimize.minimize(nll, st, method='L-BFGS-B', bounds=[(0, 10), (0, 10)])
        if best is None or res.fun < best.fun:
            best = res
    tn2, tc2 = best.x[0] ** 2, best.x[1] ** 2
    XtWX, XtWy, _, _, _ = parts(tn2, tc2)
    Minv = np.linalg.inv(XtWX)
    beta = Minv @ XtWy
    return dict(beta=beta, vcov=Minv, tn2=tn2, tc2=tc2, X=X, y=y, v=v, net=np.asarray(net), blocks=blocks)


def cr2(fit, c=None):
    """clubSandwich CR2 (inverse_var=TRUE) variance of c'beta and its Satterthwaite df."""
    X, y, v, blocks = fit['X'], fit['y'], fit['v'], fit['blocks']
    p = X.shape[1]
    c = np.eye(p)[0] if c is None else np.asarray(c, float)
    Th = _sigma_blocks(v, blocks, fit['tn2'], fit['tc2'])
    W = [np.linalg.inv(t) for t in Th]
    M = fit['vcov']
    e = y - X @ fit['beta']
    N = len(y)
    # full (I - H) with H = X M X' W (block-diag W)
    Wfull = np.zeros((N, N))
    for b, w in zip(blocks, W):
        Wfull[np.ix_(b, b)] = w
    IH = np.eye(N) - X @ M @ X.T @ Wfull
    Phi = np.zeros((N, N))
    for b, t in zip(blocks, Th):
        Phi[np.ix_(b, b)] = t
    Vc = 0.0
    qs = []
    for b, t, w in zip(blocks, Th, W):
        Dm = np.linalg.cholesky(t).T                     # upper: D'D = Theta
        IHjj = IH[np.ix_(b, b)]
        G = Dm @ IHjj @ t @ Dm.T
        G = 0.5 * (G + G.T)
        ev, evec = np.linalg.eigh(G)
        Gm = evec @ np.diag(1 / np.sqrt(np.clip(ev, 1e-12, None))) @ evec.T
        A = Dm.T @ Gm @ Dm
        g = A.T @ w @ X[b] @ M @ c                       # (n_j,)
        Vc += (g @ e[b]) ** 2
        q = np.zeros(N); q += IH[b].T @ g                # q_j = (I-H)_{j.}' g_j
        qs.append(q)
    Qm = np.array(qs)                                    # (J, N)
    S = Qm @ Phi @ Qm.T
    df = np.trace(S) ** 2 / (S ** 2).sum()
    return Vc, df


def p_onesided(est, se, df, alternative='less'):
    t = est / se
    if alternative == 'less':
        return stats.t.cdf(t, df)
    if alternative == 'greater':
        return stats.t.sf(t, df)
    return 2 * stats.t.sf(abs(t), df)


def engine_test(y, v, net, alternative='less', margin=0.0, X=None, coef=0, cwb_R=999, rng=None, df_rule='net',
                return_fit=False):
    """Plan §10.1: p = max(p_REML-t, p_CR2), wild cluster bootstrap replaces CR2 when its df < 4."""
    y = np.asarray(y, float) - margin
    fit = reml_fit(y, v, net, X)
    p = fit['X'].shape[1]
    nnet = len(fit['blocks'])
    est = fit['beta'][coef]
    se = np.sqrt(fit['vcov'][coef, coef])
    df_reml = (nnet - p) if df_rule == 'net' else (len(y) - nnet - (p - 1))
    df_reml = max(df_reml, 1)
    pr = p_onesided(est, se, df_reml, alternative)
    c = np.eye(p)[coef]
    Vc, df_cr2 = cr2(fit, c)
    used_cwb = False
    if df_cr2 < 4:
        used_cwb = True
        pc = cwb_pvalue(fit, coef, alternative, R=cwb_R, rng=rng)
    else:
        pc = p_onesided(est, np.sqrt(Vc), df_cr2, alternative)
    out = dict(est=est, se=se, se_cr2=np.sqrt(Vc), df_reml=df_reml, df_cr2=df_cr2, p_reml=pr, p_cr2=pc,
               p=max(pr, pc), tn2=fit['tn2'], tc2=fit['tc2'], cwb=used_cwb)
    if return_fit:
        out['fit'] = fit
    return out


def cwb_pvalue(fit, coef, alternative, R=999, rng=None):
    """Cluster wild bootstrap (null-restricted residuals, Rademacher, CR2 t), variance components held fixed."""
    rng = np.random.default_rng(12345) if rng is None else rng
    X, y, blocks = fit['X'], fit['y'], fit['blocks']
    keep = [j for j in range(X.shape[1]) if j != coef]
    Th = _sigma_blocks(fit['v'], blocks, fit['tn2'], fit['tc2'])
    Wfull = np.zeros((len(y), len(y)))
    for b, t in zip(blocks, Th):
        Wfull[np.ix_(b, b)] = np.linalg.inv(t)
    if keep:
        X0 = X[:, keep]
        b0 = np.linalg.solve(X0.T @ Wfull @ X0, X0.T @ Wfull @ y)
        yhat0 = X0 @ b0
    else:
        yhat0 = np.zeros(len(y))
    e0 = y - yhat0
    M = fit['vcov']
    c = np.eye(X.shape[1])[coef]

    def tstat(yy):
        beta = M @ X.T @ Wfull @ yy
        f = dict(fit); f['beta'] = beta; f['y'] = yy
        Vc, _ = cr2(f, c)
        return beta[coef] / np.sqrt(Vc)
    t_obs = tstat(y)
    J = len(blocks)
    ts = np.empty(R)
    for r in range(R):
        eta = rng.choice([-1.0, 1.0], J)
        ys = yhat0.copy()
        for j, b in enumerate(blocks):
            ys[b] += eta[j] * e0[b]
        ts[r] = tstat(ys)
    p2 = np.mean(np.abs(ts) >= abs(t_obs))
    if alternative == 'two-sided':
        return p2
    est = fit['beta'][coef]
    lower = est < 0
    if alternative == 'less':
        return p2 / 2 if lower else 1 - p2 / 2
    return p2 / 2 if not lower else 1 - p2 / 2


def holm(pvals: dict, alpha=0.05):
    """Holm step-down. Returns dict name -> rejected."""
    names = sorted(pvals, key=lambda n: pvals[n])
    m = len(names)
    rej = {n: False for n in names}
    for i, n in enumerate(names):
        if pvals[n] <= alpha / (m - i):
            rej[n] = True
        else:
            break
    return rej


def h3_test(fitD, y_new, v_new, net_new, level=0.80, null_cov=0.65, B=2000, rng=None, band=(0.70, 0.92),
            df=None):
    """Plan §9.1 H3: D-built 80 % PI for a new network's city theta(1); network-weighted coverage on new networks;
    one-sided network-bootstrap p of H0 coverage <= 0.65 (percentile); success also needs point coverage in band."""
    rng = np.random.default_rng(1) if rng is None else rng
    mu = fitD['beta'][0]; se2 = fitD['vcov'][0, 0]
    nD = len(fitD['blocks'])
    df = nD - 1 if df is None else df
    q = stats.t.ppf(0.5 + level / 2, df)
    half = q * np.sqrt(se2 + fitD['tn2'] + fitD['tc2'] + np.asarray(v_new))
    hit = (np.abs(np.asarray(y_new) - mu) <= half).astype(float)
    blocks = _blocks(net_new)
    netcov = np.array([hit[b].mean() for b in blocks])
    cov = netcov.mean()
    bs = netcov[rng.integers(0, len(blocks), (B, len(blocks)))].mean(1)
    p_pct = np.mean(bs <= null_cov)
    p_shift = np.mean(bs - cov >= cov - null_cov)
    return dict(cov=cov, p_pct=p_pct, p_shift=p_shift, in_band=band[0] <= cov <= band[1], netcov=netcov)


def fit_curve(ks, th, se):
    """Pooled saturating curve theta(k) = t1 + log(phi + (1-phi) k^-gamma), WLS on per-k means."""
    ks = np.asarray(ks, float); th = np.asarray(th, float); se = np.asarray(se, float)

    def res(p):
        t1, lphi, lg = p
        phi = 1 / (1 + np.exp(-lphi)); g = np.exp(lg)
        return (t1 + np.log(phi + (1 - phi) * ks ** (-g)) - th) / se
    best = None
    for lphi0 in (-3, -1, 1):
        for lg0 in (-1, 0, 0.7):
            r = optimize.least_squares(res, [th[0], lphi0, lg0], bounds=([-10, -12, np.log(0.05)], [5, 12, np.log(5)]))
            if best is None or r.cost < best.cost:
                best = r
    t1, lphi, lg = best.x
    phi = 1 / (1 + np.exp(-lphi))
    return dict(theta1=t1, phi=phi, gamma=np.exp(lg), theta_inf=t1 + np.log(phi), cost=best.cost)
