"""Paper 1 v2 stage 2: discovery choices, the confirmatory family and the R engine driver (frozen plan §5.1, §5.2,
§9, §10.1; Amendment 3 A2, A6, F3, F5, F7 and the count rules).

    run_engine(jobs)      -> p1v2_meta.R (metafor REML-t + clubSandwich CR2, wild bootstrap if CR2 df < 4);
                             p = max of the two, both must reject
    pooled(v)             F3: every confirmatory call uses the mean V_c of the cities entering that test
    choose_lambda(...)    A6: lambda_k on the grid minimising the network-weighted mean of theta_c(X_k vs M_k) on D
    lambda_table(...)     Amendment 10 M8: one such lambda per target network, from discovery cities outside its zone
    choose_arm(...)       §5.2: X if D's upper 90 % network bound of theta(X_1 vs M_1) < 0 (cluster-t below 15
                          networks, network bootstrap otherwise); else M
    h3_pi(...)            80 % t prediction interval for a new network's theta(1), built on D
    h3_test(...)          F7: one-sided cluster-t on per-network coverage, H0 coverage <= 0.70, df = networks - 1;
                          success also needs point coverage in [0.70, 0.92]
    family(...)           gate H1 (alpha 0.05), then Holm over the remaining members

The F* rule and the family membership live in p1v2_spec.py only. A test without a p-value counts as p = 1.
"""
from __future__ import annotations

import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd
from scipy import stats

import p1v2_spec as sp

HERE = Path(__file__).resolve().parent
R_SCRIPT = HERE / "p1v2_meta.R"
ALPHA = sp.ALPHA
H2_MARGIN, H4_MARGIN = sp.SESOI_H2, sp.SESOI_H4
H3_NULL, H3_BAND = sp.H3_NULL_COVERAGE, sp.H3_BAND
H3_LEVEL = 0.80
# H2 is confirmatory only with >= 19 Cn networks (author decision 2026-12-20, from the synthetic gate): the gain of
# the free estimate is right-skewed across networks (a few regionally dominated networks where CAMS tracks the haze
# well pull the mean), so a t-reference on fewer networks is too liberal (size 0.075 at 8, 0.057 at 12, 0.049 at 19;
# gate write-up section 3.6).
COUNT_RULE_H2_CN_NETS = sp.H2_MIN_CONF_NETWORKS


class LeakError(AssertionError):
    """A discovery choice was about to read a city outside discovery."""


# ------------------------------------------------------------------------------------------------ engine
def pooled(v: np.ndarray) -> np.ndarray:
    v = np.asarray(v, float)
    return np.full_like(v, np.nanmean(v))


def run_engine(jobs: pd.DataFrame, n_proc: int = 1, rscript: str = "Rscript") -> pd.DataFrame:
    """jobs columns: job, yi, vi, network, city, alt, margin; for a moderator test also m_<name> columns and `test`.
    Returns one row per job (see p1v2_meta.R)."""
    need = ["job", "yi", "vi", "network", "city", "alt", "margin"]
    miss = set(need) - set(jobs.columns)
    if miss:
        raise ValueError(f"jobs missing {miss}")
    if jobs[["yi", "vi"]].isna().any().any():
        raise ValueError("NaN yi or vi in an engine job")
    extra = [c for c in jobs.columns if c.startswith("m_") or c == "test"]        # moderators and the tested one
    ids = jobs.job.unique()
    chunks = [ids[i::n_proc] for i in range(n_proc)] if n_proc > 1 else [ids]

    def one(chunk):
        with tempfile.TemporaryDirectory() as td:
            fi, fo = Path(td) / "in.csv", Path(td) / "out.csv"
            jobs[jobs.job.isin(chunk)][need + extra].to_csv(fi, index=False)
            r = subprocess.run([rscript, str(R_SCRIPT), str(fi), str(fo)], capture_output=True, text=True)
            if r.returncode != 0:
                raise RuntimeError(f"p1v2_meta.R failed: {r.stderr[-2000:]}")
            return pd.read_csv(fo, keep_default_na=True)

    if len(chunks) == 1:
        return one(chunks[0])
    with ThreadPoolExecutor(n_proc) as ex:
        return pd.concat(list(ex.map(one, chunks)), ignore_index=True)


def make_job(job: str, d: pd.DataFrame, alt: str, margin: float = 0.0, pool: bool = True) -> pd.DataFrame:
    """d: (city, network, est, vboot) -> engine rows; pooled V (F3) unless pool=False (descriptive / H3 PI)."""
    d = d.dropna(subset=["est", "vboot"])
    return pd.DataFrame(dict(job=job, yi=d.est.to_numpy(), vi=pooled(d.vboot) if pool else d.vboot.to_numpy(),
                             network=d.network.astype(str).to_numpy(), city=d.city.astype(str).to_numpy(),
                             alt=alt, margin=margin))


# ------------------------------------------------------------------------------------------------ discovery rules
def network_means(d: pd.DataFrame, col: str = "est") -> pd.Series:
    return d.groupby("network")[col].mean()


def upper_bound(d: pd.DataFrame, level: float = 0.95, n_boot: int = 10000, seed: int = 20261218,
                force: Optional[str] = None) -> float:
    """Upper end of the two-sided 90 % interval (spec PR #1: upper_quantile 0.95, B 10000, seed 20261218)
    of the network-weighted mean (cluster-t below 15 networks, else bootstrap)."""
    nm = network_means(d).to_numpy()
    M = len(nm)
    method = force or ("t" if M < 15 else "boot")
    if method == "t":
        return float(nm.mean() + stats.t.ppf(level, M - 1) * nm.std(ddof=1) / np.sqrt(M))
    return sp.network_bootstrap_upper(d.est, d.network, level, n_boot, seed)


def _d_only(d: pd.DataFrame, d_cities) -> None:
    out = sorted(set(d.city) - set(d_cities))
    if out:
        raise LeakError(f"lambda or arm choice on cities outside discovery: {out[:5]}")


def _lambda_of(m: np.ndarray, net: np.ndarray, lams: np.ndarray) -> float:
    """m: (cities, lambdas) of theta_X - theta_M. Smallest mean over networks; ties go to the largest lambda (spec)."""
    _, inv = np.unique(net, return_inverse=True)
    nm = np.zeros((inv.max() + 1, m.shape[1]))
    np.add.at(nm, inv, m)
    obj = (nm / np.bincount(inv)[:, None]).mean(0)
    return float(lams[np.flatnonzero(np.isclose(obj, obj.min(), rtol=0, atol=1e-12)).max()])


def lambda_table(theta_x_minus_m: pd.DataFrame, d_cities, targets: dict) -> dict:
    """A6 with Amendment 10 M8: {k: {network: lambda}}. Frame (city, network, k, lam, est) of theta_X(k) - theta_M(k) on
    discovery; targets: network -> the discovery cities allowed for it (p1v2_free.CityMeta.zone)."""
    _d_only(theta_x_minus_m, d_cities)
    out = {}
    for k, g in theta_x_minus_m.groupby("k"):
        P = g.pivot(index=["city", "network"], columns="lam", values="est")
        if P.isna().any().any():
            raise ValueError("a discovery city lacks a value for some lambda")
        city, net, m, lams, seen = P.index.get_level_values(0), P.index.get_level_values(1).to_numpy(), P.to_numpy(), P.columns.to_numpy(float), {}
        out[int(k)] = {}
        for target, allowed in targets.items():
            key = frozenset(allowed)
            use = city.isin(key)
            if (net[use] == target).any():
                raise LeakError(f"{target}: its own cities are in its lambda fit")
            if not use.any():
                raise ValueError(f"{target}: no discovery city left to fit lambda at k = {k}")
            if key not in seen:
                seen[key] = _lambda_of(m[use], net[use], lams)
            out[int(k)][target] = seen[key]
    return out


def choose_lambda(theta_x_minus_m: pd.DataFrame, d_cities) -> dict:
    """{k: lambda} from all the cities given."""
    return {k: v[""] for k, v in lambda_table(theta_x_minus_m, d_cities, {"": list(d_cities)}).items()}


def choose_arm(h2_at_lambda1: pd.DataFrame, d_cities) -> str:
    _d_only(h2_at_lambda1, d_cities)
    return "X" if upper_bound(h2_at_lambda1) < 0 else "M"


# ------------------------------------------------------------------------------------------------ H3
def h3_pi(d_fit: pd.Series, n_networks_d: int, v_c: np.ndarray, level: float = H3_LEVEL):
    """Per-city PI bounds. d_fit: an engine row fitted on D with city-specific V (est, se_reml, tau2_net, tau2_city)."""
    t = stats.t.ppf(0.5 + level / 2, n_networks_d - 1)
    half = t * np.sqrt(d_fit.se_reml ** 2 + d_fit.tau2_net + d_fit.tau2_city + np.asarray(v_c, float))
    return d_fit.est - half, d_fit.est + half


def h3_test(covered: pd.DataFrame):
    """covered: (network, hit) per Cn city. Returns (p, point coverage, success-condition flags)."""
    nm = covered.groupby("network").hit.mean().to_numpy()
    M = len(nm)
    point = float(nm.mean())
    se = nm.std(ddof=1) / np.sqrt(M) if M > 1 else np.nan
    if not np.isfinite(se) or se == 0:
        p = 0.0 if point > H3_NULL else 1.0
    else:
        p = float(stats.t.sf((point - H3_NULL) / se, M - 1))
    return dict(p=p, coverage=point, in_band=H3_BAND[0] <= point <= H3_BAND[1], n_net=M)


# ------------------------------------------------------------------------------------------------ family
def holm(pvals: dict, alpha: float = ALPHA) -> dict:
    """Holm step-down; returns {name: rejected}. A missing p-value counts as 1 and keeps its place in
    the family, so it never makes another test easier."""
    items = sorted(((p if np.isfinite(p) else 1.0, n) for n, p in pvals.items()), key=lambda x: x[0])
    m = len(items)
    rej = {n: False for n in pvals}
    for i, (p, n) in enumerate(items):
        if p <= alpha / (m - i):
            rej[n] = True
        else:
            break
    return rej


def family(p_h1: float, family_p: dict, extra_success: Optional[dict] = None, alpha: float = ALPHA) -> dict:
    """Gate then Holm (§9.1). family_p: {name: p} of the members that stay in the family (count/power rules applied
    by the caller from metadata). extra_success: {name: bool} conditions beyond the p-value (H3's band)."""
    out = {"H1": bool(np.isfinite(p_h1) and p_h1 <= alpha)}
    if not out["H1"]:
        out.update({n: False for n in family_p})
        return out
    rej = holm(family_p, alpha)
    for n, r in rej.items():
        out[n] = bool(r and (extra_success or {}).get(n, True))
    return out
