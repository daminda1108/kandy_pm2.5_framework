"""p1v2_curve.py -- fit, check and compare the curve model p1v2_curve.stan (frozen plan 10.2; registered secondary).

  curve_data()   per-city theta(k) and their covariance (p1v2_score 'vcov') -> Stan data; balanced=8 is the headline P8 fit,
                 3 and 5 the other balanced fits; star=True the version corrected for the noise of the truth
  fit()          4 chains; refuses divergences, R-hat > 1.01 or a low effective sample
  headline()     phi, theta_inf, gamma and k50 (the k at which half of the whole fall in log error from k = 1 is reached)
  compare()      PSIS leave-one-city-out for power law against exponential. The left-out city's own effects are integrated
                 out numerically (and its network's, if it is the network's only city): conditional on them PSIS fails;
                 a city whose Pareto k is still above 0.7 is refitted without
  parity()       a one-point fit must match the REML mean within 0.02, prior taken out
  prior_check()  what the priors alone say about curves
  sbc()          simulation-based calibration, 200 draws from the prior: both forms, one covariate, noise like the real scores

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
PARS = ("b0", "a0", "g0", "sn[1]", "sn[2]", "sn[3]", "sc[1]", "sc[2]", "sig")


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
    y, S = np.zeros((C, K)), np.tile(np.eye(K), (C, 1, 1))
    for i, c in enumerate(cities):
        m = len(c["k"])
        if tuple(c["k"]) != tuple(kv[:m]) or not np.isfinite(c["y"]).all():
            raise ValueError(f"city {i}: its k are not a leading part of {kv}, or a theta is missing")
        V = np.asarray(c["V"], float).reshape(m, m)
        y[i, :m], S[i, :m, :m] = c["y"], V + 1e-6 * np.diag(V).mean() * np.eye(m)
        np.linalg.cholesky(S[i, :m, :m])                                   # stops here if V is not a covariance
    X = np.zeros((C, 0)) if X is None else np.asarray(X, float)
    return dict(C=C, N=len(nets), K=K, P=X.shape[1], net=[nets.index(c["network"]) + 1 for c in cities],
                nk=[len(c["k"]) for c in cities], kval=[float(k) for k in kv], y=y, V=S, X=X, form=FORMS[form])


def curve_data(scores: list, arm: str = "M", lam: dict | None = None, balanced: int | None = None, star: bool = False) -> list:
    """scores: outputs of score_city. arm X takes lam = {k: lambda_k} or {k: {network: lambda_k}}. balanced = b: cities with a
    point at k = b, cut there. star: the corrected theta*; a city where it does not exist at every k is left out."""
    out, table = [], lam
    for s in scores:
        r, z = s["rows"], s["vcov_star" if star else "vcov"]
        if z is None:
            continue
        if arm == "X":
            net = r.network.iloc[0]
            lam = {k: v[net] if isinstance(v, dict) else v for k, v in table.items()}
        key = z["keys"].reset_index(drop=True)
        if arm == "X":
            m = (key.arm.str[0] == "X") & np.isclose(key.lam, key.k.map(lam).astype(float))
        else:
            m = key.arm == arm
        key = key[m].sort_values("k")
        ks = key.k.astype(int).tolist()
        if balanced:
            if balanced not in ks:
                continue
            key = key[key.k <= balanced]
            ks = key.k.astype(int).tolist()
        t = r[(r.quantity == ("thstar" if star else "theta")) & (r.arm == arm) & (r.ref == s["info"]["fstar"])]
        if arm == "X":
            t = t[np.isclose(t.lam, t.k.map(lam).astype(float))]
        y, V = t.set_index("k").est[ks].to_numpy(), z["V"][np.ix_(key.index, key.index)]
        if star and not (np.isfinite(y).all() and np.isfinite(V).all()):
            continue
        out.append(dict(city=r.city.iloc[0], network=r.network.iloc[0], k=ks, y=y, V=V))
    return out


# ── fits ──────────────────────────────────────────────────────────────────────────────────────
def fit(data: dict, chains: int = 4, warmup: int = 1000, draws: int = 1000, seed: int = SEED, strict: bool = True, mod=None,
        parallel: int = 3, adapt_delta: float = 0.95):
    """strict: an unhealthy fit is an error (Unhealthy, with the fit attached)."""
    f = (mod or model()).sample(data, chains=chains, parallel_chains=min(parallel, chains), iter_warmup=warmup, iter_sampling=draws,
                                seed=seed, adapt_delta=adapt_delta, show_progress=False)
    if strict:
        s = f.summary()
        s = s[s.index.isin(PARS + ("phi", "theta_inf", "gamma"))]
        div, ess = int(np.sum(f.divergences)), float(s[["ESS_bulk", "ESS_tail"]].min().min())
        if div > 0.001 * chains * draws or s.R_hat.max() > 1.01 or ess < 100 * chains:
            raise Unhealthy(f"sampler not healthy: {div} divergences, R-hat {s.R_hat.max():.3f}, effective sample {ess:.0f}", f)
    return f


class Unhealthy(RuntimeError):
    def __init__(self, msg, f):
        super().__init__(msg)
        self.fit = f


def fit_or_flag(data: dict, **kw):
    """(fit, None), after one retry with smaller steps and twice the draws; (fit, reason) if that is unhealthy as well."""
    try:
        return fit(data, **kw), None
    except Unhealthy:
        pass
    try:
        return fit(data, **(kw | dict(adapt_delta=0.995, warmup=2 * kw.get("warmup", 1000), draws=2 * kw.get("draws", 1000)))), None
    except Unhealthy as e:
        return e.fit, str(e)


def k50(phi, gamma, form: str = "power"):
    """k where log[phi + (1 - phi) g(k)] = log(phi) / 2, so g = sqrt(phi) / (1 + sqrt(phi))."""
    lg = np.log(np.sqrt(phi) / (1 + np.sqrt(phi)))
    return np.exp(-lg / gamma) if form == "power" else 1 - lg / gamma


def headline(f, form: str = "power") -> dict:
    """phi: share of the first-monitor error that more monitors cannot remove; theta_inf: log error ratio with very many."""
    out = {}
    for p in ("b0", "phi", "gamma", "theta_inf"):
        q = np.quantile(f.stan_variable(p), [0.05, 0.5, 0.95])
        out["theta1" if p == "b0" else p] = dict(median=float(q[1]), lo90=float(q[0]), hi90=float(q[2]))
    q = np.quantile(k50(f.stan_variable("phi"), f.stan_variable("gamma"), form), [0.05, 0.5, 0.95])
    return out | {"k50": dict(median=float(q[1]), lo90=float(q[0]), hi90=float(q[2]))}


# ── leave one city out ────────────────────────────────────────────────────────────────────────
def city_loglik(y, V, k, m, S, form: str, sig=0.0, n: int = 33, zooms: int = 3) -> np.ndarray:
    """sig: extra error SD per draw. log p(y_c) per posterior draw with (theta1, logit phi, log gamma) ~ N(m, S) integrated out: theta1 exactly, the other
    two on an n x n grid that is narrowed `zooms` times to where the mass lies. m (draws, 3), S (draws, 3, 3); S[:, 2, 2] = 0 means the network's gamma is known from its other cities."""
    from scipy.special import expit, logsumexp
    y, k = np.asarray(y, float), np.asarray(k, float)
    M = len(y)
    fixed = bool((S[:, 2, 2] == 0).all())
    sa = np.sqrt(S[:, 1, 1])
    cag = S[:, 1, 2] / sa
    sg = np.sqrt(np.maximum(S[:, 2, 2] - cag ** 2, 0))
    c1a = S[:, 0, 1] / sa
    c1g = np.zeros_like(sa) if fixed else (S[:, 0, 2] - c1a * cag) / sg
    s2 = np.maximum(S[:, 0, 0] - c1a ** 2 - c1g ** 2, 0)
    out, extra = np.empty(len(m)), np.broadcast_to(np.asarray(sig, float) ** 2, len(m))
    lk = np.log(k) if form == "power" else k - 1
    norm = 0.5 * np.log(2 * np.pi)
    for d in range(len(m)):
        L = np.linalg.cholesky(V + s2[d] + extra[d] * np.eye(M))
        Li, const = np.linalg.inv(L), -np.log(np.diag(L)).sum() - M * norm
        box = [(-6.0, 6.0), (0.0, 0.0) if fixed else (-6.0, 6.0)]
        for z in range(zooms + 1):
            za, zg = np.linspace(*box[0], n), np.linspace(*box[1], 1 if fixed else n)
            A, G = np.meshgrid(za, zg, indexing="ij")
            phi = expit(m[d, 1] + sa[d] * A)[..., None]
            gam = np.exp(m[d, 2] + cag[d] * A + sg[d] * G)[..., None]
            e = y - (m[d, 0] + c1a[d] * A + c1g[d] * G)[..., None] - np.log(phi + (1 - phi) * np.exp(-gam * lk))
            f = const - 0.5 * ((e @ Li.T) ** 2).sum(-1) - 0.5 * A ** 2 - norm - (0 if fixed else 0.5 * G ** 2 + norm)
            da, dg = za[1] - za[0], 1.0 if fixed else zg[1] - zg[0]
            if z == zooms:
                break
            near = f > f.max() - 12                                                 # what is left out is below exp(-12) of the peak
            box = [(max(v[near.any(ax)].min() - h, -6), min(v[near.any(ax)].max() + h, 6)) if len(v) > 1 else (0.0, 0.0)
                   for v, ax, h in ((za, 1, da), (zg, 0, dg))]
        out[d] = logsumexp(f) + np.log(da * dg)
    return out


def _draws(f, data: dict, thin: int) -> dict:
    g = {p: f.stan_variable(p) for p in ("b0", "a0", "g0", "sn", "sc", "sig", "Ln", "Lc", "u", *(("b", "a") if data["P"] else ()))}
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
    return city_loglik(y, V, k, m if net is None else m + g["u"][:, :, net], g["Sc"] + g["Sn"] if net is None else g["Sc"], form, g["sig"])


def loglik(f, data: dict, thin: int = 4) -> np.ndarray:
    """(chains, draws, cities) for arviz."""
    g = _draws(f, data, thin)
    size = np.bincount(data["net"])
    form = [k for k, v in FORMS.items() if v == data["form"]][0]
    out = []
    for c in range(data["C"]):
        n, i = data["nk"][c], data["net"][c]
        out.append(_city(g, data["y"][c, :n], data["V"][c][:n, :n], data["kval"][:n], data["X"][c], None if size[i] == 1 else i - 1, form))
    return np.array(out).T.reshape(f.chains, -1, data["C"])


def exact(cities: list, X, c: int, form: str, thin: int = 4, **kw) -> tuple[float, str | None]:
    """(log predictive density of city c from a fit that never saw it, why that fit is not healthy)."""
    from scipy.special import logsumexp
    rest = [i for i in range(len(cities)) if i != c]
    D = stan_data([cities[i] for i in rest], None if X is None else np.asarray(X, float)[rest], form)
    nets = sorted({cities[i]["network"] for i in rest})
    z = cities[c]
    f, why = fit_or_flag(D, **kw)
    ll = _city(_draws(f, D, thin), z["y"], np.asarray(z["V"], float), z["k"], np.zeros(0) if X is None else np.asarray(X, float)[c],
               nets.index(z["network"]) if z["network"] in nets else None, form)
    return float(logsumexp(ll) - np.log(len(ll))), why


def compare(cities: list, X=None, **kw) -> dict:
    """The form with the higher expected log density. Cities whose Pareto k exceeds 0.7 are refitted without them. An unhealthy
    fit does not stop the comparison: it is listed, and a form whose main fit is unhealthy cannot win against a healthy one."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        import arviz as az
        pt, bad, fits, sick = {}, {}, {}, {}
        for form in FORMS:
            D = stan_data(cities, X, form)
            fits[form], sick[form] = fit_or_flag(D, **kw)
            ll = loglik(fits[form], D)
            r = az.loo(az.from_dict(posterior={"b0": np.zeros(ll.shape[:2])}, log_likelihood={"y": ll}), pointwise=True)
            pt[form] = np.array(r.loo_i.values, float)
            bad[form] = np.flatnonzero(~(r.pareto_k.values <= 0.7))
            for c in bad[form]:
                pt[form][c], why = exact(cities, X, int(c), form, **kw)
                if why:
                    sick[f"{form} without city {c}"] = why
    d = pt["power"] - pt["exponential"]
    choice = "exponential" if d.sum() < 0 else "power"
    if bool(sick["power"]) != bool(sick["exponential"]):
        choice = "power" if sick["exponential"] else "exponential"
    return dict(elpd={k: float(v.sum()) for k, v in pt.items()}, difference=float(d.sum()), se=float(np.sqrt(len(d)) * d.std(ddof=1)),
                refitted={k: len(v) for k, v in bad.items()}, unhealthy={k: v for k, v in sick.items() if v}, choice=choice, fits=fits)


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


def draw_prior(rng, P: int = 0) -> dict:
    return dict(b0=rng.normal(-0.5, 1), a0=rng.normal(-1.5, 1.5), g0=rng.normal(0, 0.5), sn=abs(rng.standard_normal(3)),
                sc=abs(rng.standard_normal(2)), Ln=lkj(rng, 3), Lc=lkj(rng, 2), sig=abs(rng.normal(0, 0.1)),
                b=rng.normal(0, 0.5, P), a=rng.normal(0, 0.5, P))


def simulate(rng, p: dict, sizes, ks=(1, 2, 3, 5, 8), sd: float = 0.12, rho: float = 0.8, form: str = "power", X=None) -> list:
    """X: covariates, one row per city. Cities of len(sizes) networks from known parameters; ks may be one grid or one per city."""
    out = []
    for n, m in enumerate(sizes):
        u = p["sn"] * (p["Ln"] @ rng.standard_normal(3))
        for _ in range(m):
            v = p["sc"] * (p["Lc"] @ rng.standard_normal(2))
            k = ks if np.isscalar(ks[0]) else ks[len(out)]
            kk = np.asarray(k, float)
            xb, xa = (0.0, 0.0) if X is None else (X[len(out)] @ p["b"], X[len(out)] @ p["a"])
            t1, phi, g = p["b0"] + xb + u[0] + v[0], 1 / (1 + np.exp(-(p["a0"] + xa + u[1] + v[1]))), np.exp(p["g0"] + u[2])
            mu = t1 + np.log(phi + (1 - phi) * (kk ** -g if form == "power" else np.exp(-g * (kk - 1))))
            V = sd ** 2 * (rho + (1 - rho) * np.eye(len(kk)))
            out.append(dict(city=f"c{len(out)}", network=f"n{n:02d}", k=list(k), y=rng.multivariate_normal(mu, V + p.get("sig", 0.0) ** 2 * np.eye(len(kk))), V=V))
    return out


def prior_check(n: int = 4000, seed: int = SEED) -> dict:
    """Curves the priors allow for a new city: 5 %, 50 % and 95 % points. Wide is fine; impossible or one-sided is not."""
    rng = np.random.default_rng(seed)
    y = []
    for _ in range(n):
        c = simulate(rng, draw_prior(rng), (1,), sd=1e-6)[0]["y"]
        y.append((c[0], c[-1] - c[0]))
    t1, gain = np.array(y).T
    q = lambda v: [round(float(x), 3) for x in np.quantile(v, [0.05, 0.5, 0.95])]             # noqa: E731
    return dict(theta1=q(t1), change_k1_to_k8=q(gain), share_first_monitor_helps=float((t1 < 0).mean()), share_gain_over_half=float((gain < np.log(0.5)).mean()))


SBC_PARS = (*PARS, "b[1]", "a[1]")


def one_sbc(rep: int, sizes=(1, 2, 3, 3, 4, 1, 2, 4), warmup: int = 500, draws: int = 500) -> dict:
    """Even replicates the power law, odd ones the exponential. Day-to-day noise SD between 0.04 and 0.12, one covariate."""
    rng = np.random.default_rng([SEED, rep])
    p, form = draw_prior(rng, 1), list(FORMS)[rep % 2]
    X = rng.standard_normal((sum(sizes), 1))
    c = simulate(rng, p, sizes, sd=float(rng.uniform(0.04, 0.12)), form=form, X=X)
    f = fit(stan_data(c, X, form), chains=2, warmup=warmup, draws=draws, seed=rep + 1, strict=False, parallel=1)
    truth = [p["b0"], p["a0"], p["g0"], *p["sn"], *p["sc"], p["sig"], p["b"][0], p["a"][0]]
    x = f.draws_pd()[list(SBC_PARS)].iloc[::10].to_numpy()                              # 100 nearly independent draws
    return dict(rep=rep, form=form, divergences=int(np.sum(f.divergences)), **{n: int((x[:, i] < truth[i]).sum()) for i, n in enumerate(SBC_PARS)})


def sbc(reps: int = 200, procs: int = 3) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Ranks must be uniform on 0..100: chi-square over 10 bins, and the share of truths inside the central 90 %."""
    from scipy import stats
    model()
    with ProcessPoolExecutor(procs) as ex:
        R = pd.DataFrame(ex.map(one_sbc, range(reps)))
    rows = []
    for p in SBC_PARS:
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
                          passed=bool(S.p_uniform.min() > 0.01 / len(SBC_PARS)))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
