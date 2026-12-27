"""p1v2_curve.py -- fit, check and compare the curve model p1v2_curve.stan (frozen plan 10.2; registered secondary).

  curve_data()   per-city theta(k) and their covariance (p1v2_score 'vcov') -> Stan data; balanced=8 is the headline P8 fit
  fit()          4 chains; refuses divergences, R-hat > 1.01 or a low effective sample
  loo()          PSIS leave-one-city-out for power law against exponential. The left-out city's own effects are integrated
                 out numerically (and its network's, if it is the network's only city): conditional on them PSIS fails;
                 a city whose Pareto k is still above 0.7 is refitted without
  parity()       a one-point fit must match the REML mean within 0.02, prior taken out
  sbc()          simulation-based calibration, 200 draws from the prior

  python scripts/p1v2_curve.py sbc [--reps 200] [--procs 3]
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import sys
import warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
P1 = HERE.parent / "data" / "processed" / "p1v2"
STAN = HERE / "p1v2_curve.stan"
WORK = P1 / "stan"
SEED = 20261218
FORMS = {"power": 0, "exponential": 1}
PARS = ("b0", "a0", "g0", "sn[1]", "sn[2]", "sn[3]", "sc[1]", "sc[2]")


def model():
    """Compiled once into data/processed/p1v2/stan; rebuilt when the .stan text changes."""
    import cmdstanpy
    env = dict(x.split("=", 1) for x in (P1 / "stan_paths.env").read_text().split())
    WORK.mkdir(exist_ok=True)
    os.environ["PATH"] = os.pathsep.join([str(Path(env["CMDSTAN_TOOLCHAIN_DIR"]) / "RTools45" / d) for d in
                                          (r"x86_64-w64-mingw32.static.posix\bin", r"usr\bin")] + [os.environ["PATH"]])
    cmdstanpy.set_cmdstan_path(env["CMDSTAN"])
    logging.getLogger("cmdstanpy").setLevel(logging.ERROR)
    dst, txt = WORK / STAN.name, STAN.read_bytes().replace(b"\r\n", b"\n")
    if not dst.exists() or dst.read_bytes() != txt:
        dst.write_bytes(txt)
    return cmdstanpy.CmdStanModel(stan_file=str(dst))


# ── data ──────────────────────────────────────────────────────────────────────────────────────
def stan_data(cities: list, X: np.ndarray | None = None, form: str = "power") -> dict:
    """cities: dicts with network, k (ascending, a leading part of the common grid), y, V."""
    kv = max((c["k"] for c in cities), key=len)
    K, C = len(kv), len(cities)
    nets = sorted({c["network"] for c in cities})
    y, L = np.zeros((C, K)), np.tile(np.eye(K), (C, 1, 1))
    for i, c in enumerate(cities):
        m = len(c["k"])
        if tuple(c["k"]) != tuple(kv[:m]) or not np.isfinite(c["y"]).all():
            raise ValueError(f"city {i}: its k are not a leading part of {kv}, or a theta is missing")
        V = np.asarray(c["V"], float).reshape(m, m)
        y[i, :m], L[i, :m, :m] = c["y"], np.linalg.cholesky(V + 1e-6 * np.diag(V).mean() * np.eye(m))
    X = np.zeros((C, 0)) if X is None else np.asarray(X, float)
    return dict(C=C, N=len(nets), K=K, P=X.shape[1], net=[nets.index(c["network"]) + 1 for c in cities],
                nk=[len(c["k"]) for c in cities], kval=[float(k) for k in kv], y=y, L=L, X=X, form=FORMS[form])


def curve_data(scores: list, arm: str = "M", lam: dict | None = None, balanced: int | None = None) -> list:
    """scores: outputs of score_city. arm X takes lam = {k: lambda_k}. balanced=8: only cities with a k = 8 point."""
    out = []
    for s in scores:
        r, z = s["rows"], s["vcov"]
        key = z["keys"].reset_index(drop=True)
        if arm == "X":
            m = (key.arm.str[0] == "X") & np.isclose(key.lam, key.k.map(lam).astype(float))
        else:
            m = key.arm == arm
        key = key[m].sort_values("k")
        ks = key.k.astype(int).tolist()
        if balanced and max(ks) < balanced:
            continue
        t = r[(r.quantity == "theta") & (r.arm == arm) & (r.ref == s["info"]["fstar"])]
        if arm == "X":
            t = t[np.isclose(t.lam, t.k.map(lam).astype(float))]
        out.append(dict(city=r.city.iloc[0], network=r.network.iloc[0], k=ks, y=t.set_index("k").est[ks].to_numpy(),
                        V=z["V"][np.ix_(key.index, key.index)]))
    return out


# ── fits ──────────────────────────────────────────────────────────────────────────────────────
def fit(data: dict, chains: int = 4, warmup: int = 1000, draws: int = 1000, seed: int = SEED, strict: bool = True, mod=None,
        parallel: int = 3, adapt_delta: float = 0.95):
    f = (mod or model()).sample(data, chains=chains, parallel_chains=min(parallel, chains), iter_warmup=warmup, iter_sampling=draws,
                                seed=seed, adapt_delta=adapt_delta, show_progress=False)
    if strict:
        s = f.summary()
        s = s[s.index.isin(PARS + ("phi", "theta_inf", "gamma"))]
        div, ess = int(np.sum(f.divergences)), float(s[["ESS_bulk", "ESS_tail"]].min().min())
        if div > 0.001 * chains * draws or s.R_hat.max() > 1.01 or ess < 100 * chains:
            raise RuntimeError(f"sampler not healthy: {div} divergences, R-hat {s.R_hat.max():.3f}, effective sample {ess:.0f}")
    return f


def headline(f) -> dict:
    """phi: share of the first-monitor error that more monitors cannot remove; theta_inf: log error ratio with very many."""
    out = {}
    for p in ("b0", "phi", "gamma", "theta_inf"):
        q = np.quantile(f.stan_variable(p), [0.05, 0.5, 0.95])
        out["theta1" if p == "b0" else p] = dict(median=float(q[1]), lo90=float(q[0]), hi90=float(q[2]))
    return out


# ── leave one city out ────────────────────────────────────────────────────────────────────────
def city_loglik(y, V, k, m, S, form: str, na: int = 81, ng: int = 21) -> np.ndarray:
    """log p(y_c) per posterior draw with (theta1, logit phi, log gamma) ~ N(m, S) integrated out: theta1 exactly, the other
    two on a grid. m (draws, 3), S (draws, 3, 3); S[:, 2, 2] = 0 means the network's gamma is known from its other cities."""
    from scipy.special import expit, logsumexp
    y, k = np.asarray(y, float), np.asarray(k, float)
    M = len(y)
    fixed = bool((S[:, 2, 2] == 0).all())
    za = np.linspace(-6, 6, na)
    zg = np.array([0.0]) if fixed else np.linspace(-4.5, 4.5, ng)
    lw = (-0.5 * za ** 2 - np.log(np.exp(-0.5 * za ** 2).sum()))[:, None] + (-0.5 * zg ** 2 - np.log(np.exp(-0.5 * zg ** 2).sum()))[None]
    sa = np.sqrt(S[:, 1, 1])
    cag = S[:, 1, 2] / sa
    sg = np.sqrt(np.maximum(S[:, 2, 2] - cag ** 2, 0))
    c1a = S[:, 0, 1] / sa
    c1g = np.zeros_like(sa) if fixed else (S[:, 0, 2] - c1a * cag) / sg
    s2 = np.maximum(S[:, 0, 0] - c1a ** 2 - c1g ** 2, 0)
    A, G = np.meshgrid(za, zg, indexing="ij")
    out = np.empty(len(m))
    lk = np.log(k) if form == "power" else k - 1
    for d in range(len(m)):
        phi = expit(m[d, 1] + sa[d] * A)
        gam = np.exp(m[d, 2] + cag[d] * A + sg[d] * G)
        mu = m[d, 0] + c1a[d] * A + c1g[d] * G
        e = y - mu[..., None] - np.log(phi[..., None] + (1 - phi[..., None]) * np.exp(-gam[..., None] * lk))
        L = np.linalg.cholesky(V + s2[d])
        q = np.linalg.solve(L, e.reshape(-1, M).T)
        ll = -0.5 * (q ** 2).sum(0).reshape(A.shape) - np.log(np.diag(L)).sum() - 0.5 * M * np.log(2 * np.pi)
        out[d] = logsumexp(ll + lw)
    return out


def _draws(f, data: dict, thin: int) -> dict:
    g = {p: f.stan_variable(p) for p in ("b0", "a0", "g0", "sn", "sc", "Ln", "Lc", "u", *(("b", "a") if data["P"] else ()))}
    n = f.num_draws_sampling
    keep = np.concatenate([np.arange(0, n, thin) + c * n for c in range(f.chains)])
    g = {p: v[keep] for p, v in g.items()}
    B = g["sn"][:, :, None] * g["Ln"]
    g["Sn"] = B @ B.transpose(0, 2, 1)
    B = g["sc"][:, :, None] * g["Lc"]
    g["Sc"] = np.zeros_like(g["Sn"])
    g["Sc"][:, :2, :2] = B @ B.transpose(0, 2, 1)
    return g


def _city(g: dict, y, V, k, x, net: int | None, form: str) -> np.ndarray:
    """net: the network's column in u, or None when no other city of the network is in the fit."""
    m = np.column_stack([g["b0"], g["a0"], g["g0"]])
    if len(x):
        m[:, 0] += g["b"] @ x
        m[:, 1] += g["a"] @ x
    return city_loglik(y, V, k, m if net is None else m + g["u"][:, :, net], g["Sc"] + g["Sn"] if net is None else g["Sc"], form)


def loglik(f, data: dict, thin: int = 4) -> np.ndarray:
    """(chains, draws, cities) for arviz."""
    g = _draws(f, data, thin)
    size = np.bincount(data["net"])
    form = [k for k, v in FORMS.items() if v == data["form"]][0]
    out = []
    for c in range(data["C"]):
        n, i = data["nk"][c], data["net"][c]
        L = data["L"][c][:n, :n]
        out.append(_city(g, data["y"][c, :n], L @ L.T, data["kval"][:n], data["X"][c], None if size[i] == 1 else i - 1, form))
    return np.array(out).T.reshape(f.chains, -1, data["C"])


def exact(cities: list, X, c: int, form: str, thin: int = 4, **kw) -> float:
    """log predictive density of city c from a fit that never saw it."""
    from scipy.special import logsumexp
    rest = [i for i in range(len(cities)) if i != c]
    D = stan_data([cities[i] for i in rest], None if X is None else np.asarray(X, float)[rest], form)
    nets = sorted({cities[i]["network"] for i in rest})
    z = cities[c]
    ll = _city(_draws(fit(D, **kw), D, thin), z["y"], np.asarray(z["V"], float), z["k"], np.zeros(0) if X is None else np.asarray(X, float)[c],
               nets.index(z["network"]) if z["network"] in nets else None, form)
    return float(logsumexp(ll) - np.log(len(ll)))


def compare(cities: list, X=None, **kw) -> dict:
    """The form with the higher expected log density. Cities whose Pareto k exceeds 0.7 are refitted without them."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        import arviz as az
        pt, bad, fits = {}, {}, {}
        for form in FORMS:
            D = stan_data(cities, X, form)
            fits[form] = fit(D, **kw)
            ll = loglik(fits[form], D)
            r = az.loo(az.from_dict(posterior={"b0": np.zeros(ll.shape[:2])}, log_likelihood={"y": ll}), pointwise=True)
            pt[form] = np.array(r.loo_i.values, float)
            bad[form] = np.flatnonzero(~(r.pareto_k.values <= 0.7))
            for c in bad[form]:
                pt[form][c] = exact(cities, X, int(c), form, **kw)
    d = pt["power"] - pt["exponential"]
    return dict(elpd={k: float(v.sum()) for k, v in pt.items()}, difference=float(d.sum()), se=float(np.sqrt(len(d)) * d.std(ddof=1)),
                refitted={k: len(v) for k, v in bad.items()}, choice="exponential" if d.sum() < 0 else "power", fits=fits)


def parity(cities: list, k: int, reml: float, tol: float = 0.02, **kw) -> dict:
    """The model on the one point k alone is a two-level mean: phi and gamma drop out. REML has no prior, so the pull of
    b0 ~ N(-0.5, 1) is taken out first (normal posterior); `stan` is the raw mean."""
    j = [(c, list(c["k"]).index(k)) for c in cities if k in c["k"]]
    D = stan_data([dict(network=c["network"], k=[1], y=np.asarray(c["y"])[[i]], V=np.asarray(c["V"])[i, i]) for c, i in j])
    b = fit(D, **kw).stan_variable("b0")
    free = float((b.mean() / b.var() + 0.5) / (1 / b.var() - 1))
    return dict(k=k, stan=float(b.mean()), stan_without_prior=free, reml=reml, ok=abs(free - reml) <= tol)


# ── simulation-based calibration ──────────────────────────────────────────────────────────────
def lkj(rng, d: int, eta: float = 2.0) -> np.ndarray:
    """Cholesky factor of an LKJ(eta) correlation matrix (onion method: partial correlations from beta draws)."""
    L = np.zeros((d, d))
    L[0, 0] = 1
    for i in range(1, d):
        r2 = rng.beta(i / 2, eta + (d - 1 - i) / 2)
        z = rng.standard_normal(i)
        L[i, :i] = np.sqrt(r2) * z / np.linalg.norm(z)
        L[i, i] = np.sqrt(1 - r2)
    return L


def draw_prior(rng) -> dict:
    return dict(b0=rng.normal(-0.5, 1), a0=rng.normal(-1.5, 1.5), g0=rng.normal(0, 0.5), sn=abs(rng.standard_normal(3)),
                sc=abs(rng.standard_normal(2)), Ln=lkj(rng, 3), Lc=lkj(rng, 2))


def simulate(rng, p: dict, sizes, ks=(1, 2, 3, 5, 8), sd: float = 0.12, rho: float = 0.8, form: str = "power") -> list:
    """Cities of len(sizes) networks from known parameters; ks may be one grid or one per city."""
    out = []
    for n, m in enumerate(sizes):
        u = p["sn"] * (p["Ln"] @ rng.standard_normal(3))
        for _ in range(m):
            v = p["sc"] * (p["Lc"] @ rng.standard_normal(2))
            k = ks if np.isscalar(ks[0]) else ks[len(out)]
            kk = np.asarray(k, float)
            t1, phi, g = p["b0"] + u[0] + v[0], 1 / (1 + np.exp(-(p["a0"] + u[1] + v[1]))), np.exp(p["g0"] + u[2])
            mu = t1 + np.log(phi + (1 - phi) * (kk ** -g if form == "power" else np.exp(-g * (kk - 1))))
            V = sd ** 2 * (rho + (1 - rho) * np.eye(len(kk)))
            out.append(dict(city=f"c{len(out)}", network=f"n{n:02d}", k=list(k), y=rng.multivariate_normal(mu, V), V=V))
    return out


def one_sbc(rep: int, sizes=(1, 2, 3, 3, 4, 1, 2, 4), warmup: int = 500, draws: int = 500) -> dict:
    rng = np.random.default_rng([SEED, rep])
    p = draw_prior(rng)
    f = fit(stan_data(simulate(rng, p, sizes)), chains=2, warmup=warmup, draws=draws, seed=rep + 1, strict=False, parallel=1)
    truth = [p["b0"], p["a0"], p["g0"], *p["sn"], *p["sc"]]
    x = f.draws_pd()[list(PARS)].iloc[::10].to_numpy()                                  # 100 nearly independent draws
    return dict(rep=rep, divergences=int(np.sum(f.divergences)), **{n: int((x[:, i] < truth[i]).sum()) for i, n in enumerate(PARS)})


def sbc(reps: int = 200, procs: int = 3) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Ranks must be uniform on 0..100: chi-square over 10 bins, and the share of truths inside the central 90 %."""
    from scipy import stats
    model()
    with ProcessPoolExecutor(procs) as ex:
        R = pd.DataFrame(ex.map(one_sbc, range(reps)))
    rows = []
    for p in PARS:
        h = np.histogram(R[p], bins=np.linspace(-0.5, 100.5, 11))[0]
        rows.append(dict(parameter=p, p_uniform=float(stats.chisquare(h).pvalue), cover90=float(R[p].between(5, 95).mean()),
                         mean_rank=float(R[p].mean())))
    return R, pd.DataFrame(rows)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["sbc"])
    ap.add_argument("--reps", type=int, default=200)
    ap.add_argument("--procs", type=int, default=3)
    a = ap.parse_args()
    R, S = sbc(a.reps, a.procs)
    R.to_csv(WORK / "sbc_ranks.csv", index=False)
    S.to_csv(WORK / "sbc_summary.csv", index=False)
    print(S.round(3).to_string(index=False))
    print(json.dumps(dict(reps=len(R), fits_with_divergences=int((R.divergences > 0).sum()), smallest_p=float(S.p_uniform.min()),
                          passed=bool(S.p_uniform.min() > 0.01 / len(PARS)))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
