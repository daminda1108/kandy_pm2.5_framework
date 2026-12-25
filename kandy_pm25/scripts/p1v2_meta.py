"""Paper 1 v2 stage 2: discovery choices, the confirmatory family and the R engine driver (frozen plan §5.1, §5.2,
§9, §10.1; Amendment 3 A2, A6, F3, F5, F7 and the count rules).

    run_engine(jobs)      -> p1v2_meta.R (metafor REML-t + clubSandwich CR2, wild bootstrap if CR2 df < 4);
                             p = max of the two, both must reject
    pooled(v)             F3: every confirmatory call uses the mean V_c of the cities entering that test
    choose_fstar(...)     A2: start F1; F1log if its 90 % network-bootstrap upper bound of the log-MSE difference
                          is < 0; then F0 only if it beats the choice with upper bound < 0
    choose_lambda(...)    A6: lambda_k on the grid minimising the network-weighted mean of theta_c(X_k vs M_k) on D
    choose_arm(...)       §5.2: X if D's upper 90 % network bound of theta(X_1 vs M_1) < 0 (cluster-t below 15
                          networks, network bootstrap otherwise); else M
    h3_pi(...)            80 % t prediction interval for a new network's theta(1), built on D
    h3_test(...)          F7: one-sided cluster-t on per-network coverage, H0 coverage <= 0.70, df = networks - 1;
                          success also needs point coverage in [0.70, 0.92]
    family(...)           gate H1 (alpha 0.05), then Holm over the remaining members
"""
from __future__ import annotations

import os
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Optional, Sequence

import numpy as np
import pandas as pd
from scipy import stats

HERE = Path(__file__).resolve().parent
R_SCRIPT = HERE / "p1v2_meta.R"
ALPHA = 0.05
H2_MARGIN = float(np.log(0.95))      # Amendment 3 F5
H4_MARGIN = float(np.log(0.90))      # §9.1
H3_NULL = 0.70                       # Amendment 3 F7
H3_BAND = (0.70, 0.92)
H3_LEVEL = 0.80
COUNT_RULE_H4_P3_NETS = 20           # Amendment 3 F1
# H2 is confirmatory only with >= 19 Cn networks (author decision 2026-12-20, from the synthetic gate): the gain of
# the free estimate is right-skewed across networks (a few regionally dominated networks where CAMS tracks the haze
# well pull the mean), so a t-reference on fewer networks is too liberal (size 0.075 at 8, 0.057 at 12, 0.049 at 19;
# gate write-up section 3.6).
COUNT_RULE_H2_CN_NETS = 19
COUNT_RULE_H3_CN_NETS = 20           # Amendment 3 F7
HM1_POWER_MIN = 0.5                  # §9.1 power rule


# ------------------------------------------------------------------------------------------------ engine
def pooled(v: np.ndarray) -> np.ndarray:
    v = np.asarray(v, float)
    return np.full_like(v, np.nanmean(v))


def run_engine(jobs: pd.DataFrame, n_proc: int = 1, rscript: str = "Rscript") -> pd.DataFrame:
    """jobs columns: job, yi, vi, network, city, alt, margin. Returns one row per job (see p1v2_meta.R)."""
    need = ["job", "yi", "vi", "network", "city", "alt", "margin"]
    miss = set(need) - set(jobs.columns)
    if miss:
        raise ValueError(f"jobs missing {miss}")
    if jobs[["yi", "vi"]].isna().any().any():
        raise ValueError("NaN yi or vi in an engine job")
    ids = jobs.job.unique()
    chunks = [ids[i::n_proc] for i in range(n_proc)] if n_proc > 1 else [ids]

    def one(chunk):
        with tempfile.TemporaryDirectory() as td:
            fi, fo = Path(td) / "in.csv", Path(td) / "out.csv"
            jobs[jobs.job.isin(chunk)][need].to_csv(fi, index=False)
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
    rng = np.random.default_rng(seed)
    bs = nm[rng.integers(0, M, (n_boot, M))].mean(1)
    return float(np.quantile(bs, level))


def choose_fstar(delta_f1log_f1: pd.DataFrame, delta_f0_choice: dict) -> str:
    """A2. delta_* frames: per-city log(MSE_a / MSE_b) with (city, network, est).
    delta_f0_choice: {'F1': frame of log(MSE_F0/MSE_F1), 'F1log': frame of log(MSE_F0/MSE_F1log)}."""
    choice = "F1"
    if upper_bound(delta_f1log_f1, force="boot") < 0:
        choice = "F1log"
    if upper_bound(delta_f0_choice[choice], force="boot") < 0:
        choice = "F0"
    return choice


def choose_lambda(theta_x_minus_m: pd.DataFrame) -> dict:
    """A6. Frame (city, network, k, lam, est) of theta_X(k) - theta_M(k); returns {k: lambda}."""
    out = {}
    for k, g in theta_x_minus_m.groupby("k"):
        nm = g.groupby(["lam", "network"]).est.mean().groupby("lam").mean()
        best = nm.min()
        # tie -> largest lambda (spec: nearest pure reading)
        out[int(k)] = float(nm[np.isclose(nm, best, rtol=0, atol=1e-12)].index.max())
    return out


def choose_arm(h2_at_lambda1: pd.DataFrame) -> str:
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
    """Holm step-down; returns {name: rejected}. NaN p-values never reject and do not stop the others."""
    items = sorted(((p, n) for n, p in pvals.items() if np.isfinite(p)), key=lambda x: x[0])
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


def membership(n_p3_networks_cn: int, n_cn_networks: int, hm1_power: Optional[float]) -> list:
    """Metadata-only demotions (Amendment 3 count rules, §9.1 power rule). Returns the family-1 members after H1."""
    mem = []
    if n_cn_networks >= COUNT_RULE_H2_CN_NETS:
        mem.append("H2")
    if n_cn_networks >= COUNT_RULE_H3_CN_NETS:
        mem.append("H3")
    if n_p3_networks_cn >= COUNT_RULE_H4_P3_NETS:
        mem.append("H4")
    if hm1_power is not None and hm1_power >= HM1_POWER_MIN:
        mem.append("HM1")
    return mem
