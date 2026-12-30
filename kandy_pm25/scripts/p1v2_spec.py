"""p1v2_spec.py -- the frozen specification of Paper 1 v2 and the Amendment 3 open choices, in code.

Reads scripts/p1v2_spec.yaml (gate `p1v2-spec`). The constants below are written out a second time ON PURPOSE:
scripts/tests/test_p1v2_spec.py asserts that each equals its YAML value, so neither file can change alone.

Amendment 3 (docs/p1v2_plan/14_AMENDMENT_2026-12-18.md), "Consequences to carry into the code", item 1:
  - F* rule (A2) .................. choose_fstar()
  - lambda grid (A6) .............. LAMBDA_GRID, fit_lambda()
  - 30-day blocks (F2) ............ block_bootstrap_indices(), theta_bootstrap_var()
  - pooled-V weights (F3) ......... pooled_v()
  - count rules (F1, F7) .......... confirmatory_family(), with branch_rule(), holm_levels(), panel_contingencies()

Nothing here reads PM2.5. Every function takes arrays the scorer will supply on D.
"""
from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import yaml

SPEC_PATH = Path(__file__).resolve().with_name("p1v2_spec.yaml")

# ── constants (each must equal p1v2_spec.yaml; the test checks) ──────────────────────────────────────────
ALPHA = 0.05
K_GRID = (0, 1, 2, 3, 5)
M_T = 3
BLOCK_KM = 2.0
PARTITIONS = 5
ORDERINGS = 100
NETWORK_CITY_CAP = 6
EXCLUSION_KM = 300

# F2
BOOT_BLOCK_DAYS = 30
BOOT_B = 500
BOOT_SEED = 20261218

# A2
FSTAR_DEFAULT = "F1"
FSTAR_CANDIDATES = ("F1-log", "F1", "F1-linear", "F0")
FSTAR_FALLBACK = {"F1": "F1-linear", "F1-log": "F1-linear"}
FSTAR_UPPER_Q = 0.95            # upper end of the two-sided 90 % network-bootstrap interval
FSTAR_BOOT_B = 10_000
FSTAR_BOOT_SEED = 20261218

# A6
LAMBDA_STEP = 0.02
LAMBDA_GRID = np.round(np.arange(0, 1 + LAMBDA_STEP / 2, LAMBDA_STEP), 10)     # 51 values, 0 .. 1
LAMBDA_TIE = "largest"

# F5 / plan A7 SESOIs
SESOI_H2 = math.log(0.95)
SESOI_H4 = math.log(0.90)
SESOI_HM1 = 0.10

# branch rule (plan §9.1) and count rules (F1, F6, F7, plan §4, §9.1)
BRANCH_A_MIN_CN_NETWORKS = 8
BRANCH_A_MIN_CN_P1_CITIES = 25
H2_MIN_CONF_NETWORKS = 19           # Amendment 5 H1
H3_MIN_NEVER_SEEN_NETWORKS = 20
H3_NULL_COVERAGE = 0.70
H3_BAND = (0.70, 0.92)
H4_MIN_CONF_P3_NETWORKS = 20
HM1_POWER_ALPHA = 0.0125
HM1_MIN_POWER = 0.5
FAMILY2_MIN_UNSEEN_NETWORKS_B = 10
P5_MIN_NETWORKS = 8
P8_MIN_NETWORKS = 5
P8_MIN_CITIES = 10


# ── loader ───────────────────────────────────────────────────────────────────────────────────────────────
def load_spec(path: Path = SPEC_PATH) -> dict:
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def spec_sha256(path: Path = SPEC_PATH) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# ── network-weighted means and the network bootstrap ────────────────────────────────────────────────────
def network_weighted_mean(values, networks) -> float:
    """Mean of per-network means: every network weighs 1, whatever its city count."""
    v = np.asarray(values, float)
    n = np.asarray(networks)
    if v.shape != n.shape or v.size == 0:
        raise ValueError("values and networks must be non-empty and the same length")
    if not np.all(np.isfinite(v)):
        raise ValueError("non-finite value: a city with no score must be dropped and counted, not passed as NaN")
    labels, inv = np.unique(n, return_inverse=True)
    sums = np.bincount(inv, weights=v)
    cnt = np.bincount(inv)
    return float(np.mean(sums / cnt))


def network_bootstrap_upper(values, networks, q: float = FSTAR_UPPER_Q, B: int = FSTAR_BOOT_B,
                            seed: int = FSTAR_BOOT_SEED) -> float:
    """q-quantile of the network-weighted mean over B resamples of whole networks (with replacement)."""
    v = np.asarray(values, float)
    labels, inv = np.unique(np.asarray(networks), return_inverse=True)
    net_means = np.bincount(inv, weights=v) / np.bincount(inv)
    rng = np.random.default_rng(seed)
    draws = rng.integers(0, len(net_means), size=(B, len(net_means)))
    return float(np.quantile(net_means[draws].mean(axis=1), q))


# ── A2: the F* rule ─────────────────────────────────────────────────────────────────────────────────────
@dataclass
class FStarChoice:
    choice: str
    steps: list = field(default_factory=list)       # (challenger, incumbent, mean delta, upper bound, switched)


def choose_fstar(city_log_mse: dict, networks, fitted: dict | None = None, **boot) -> FStarChoice:
    """A2, applied once on D.

    city_log_mse: {candidate: array of per-city log MSE on D (LONO + 300 km, time-blocked), same city order}.
    networks: network label of each city.
    fitted: {candidate: bool}; a LightGBM candidate that failed to fit is replaced by its declared fallback
            (F1-linear), which then plays its role in the sequence.

    Rule: start from F1. Switch to F1-log if the upper bound of Delta(F1-log - F1) < 0. Then F0 replaces the
    current choice only if the upper bound of Delta(F0 - current) < 0. Delta = network-weighted mean of the
    per-city log MSE difference; upper bound = FSTAR_UPPER_Q quantile of the network bootstrap.
    """
    fitted = fitted or {}
    resolve = {c: (FSTAR_FALLBACK[c] if (c in FSTAR_FALLBACK and fitted.get(c) is False) else c)
               for c in FSTAR_CANDIDATES}
    for c in set(resolve.values()):
        if c not in city_log_mse:
            raise KeyError(f"no D score for candidate {c}")
    current = resolve["F1"]
    out = FStarChoice(choice=current)
    for challenger, incumbent in (("F1-log", "F1"), ("F0", None)):
        ch = resolve[challenger]
        inc = current if incumbent is None else resolve[incumbent]
        if ch == inc:
            continue
        d = np.asarray(city_log_mse[ch], float) - np.asarray(city_log_mse[inc], float)
        mean = network_weighted_mean(d, networks)
        ub = network_bootstrap_upper(d, networks, **boot)
        switch = ub < 0
        out.steps.append((ch, inc, mean, ub, bool(switch)))
        if switch:
            current = ch
    out.choice = current
    return out


# ── A6: the lambda_k objective ──────────────────────────────────────────────────────────────────────────
def _mse_days(err):
    """Draw-averaged daily squared error, then mean over days. err: (..., days); NaN days are dropped."""
    e2 = np.asarray(err, float) ** 2
    if e2.ndim > 1:
        e2 = e2.reshape(-1, e2.shape[-1]).mean(axis=0)
    return float(np.nanmean(e2))


def fit_lambda(cities, networks, grid=LAMBDA_GRID) -> tuple[float, np.ndarray]:
    """A6: lambda_k minimising the network-weighted mean of theta_c(X_k vs M_k) on D.

    cities: list of dicts with arrays 'y' (truth, days), 'M' and 'R' (draws x days or days). On gap days the
    caller passes M = R (plan §5.2), so X = R there for every lambda.
    theta_c(X vs M) = log(mean_t e2_X / mean_t e2_M). Ties go to the largest lambda (nearest X = M).
    Returns (lambda, objective over the grid).
    """
    obj = np.empty(len(grid))
    for j, lam in enumerate(grid):
        th = []
        for c in cities:
            y, M, R = (np.asarray(c[k], float) for k in ("y", "M", "R"))
            X = lam * M + (1 - lam) * R
            th.append(math.log(_mse_days(X - y) / _mse_days(M - y)))
        obj[j] = network_weighted_mean(th, networks)
    best = obj.min()
    ties = np.flatnonzero(np.isclose(obj, best, rtol=0, atol=1e-12))
    pick = ties.max() if LAMBDA_TIE == "largest" else ties.min()
    return float(grid[pick]), obj


# ── F2: 30-day moving-block day bootstrap ───────────────────────────────────────────────────────────────
def block_bootstrap_indices(n_days: int, block: int = BOOT_BLOCK_DAYS, B: int = BOOT_B,
                            seed: int = BOOT_SEED) -> np.ndarray:
    """(B, n_days) day indices. Each row concatenates blocks of `block` consecutive days, start drawn uniformly
    from 0 .. n_days - block, cut to n_days. One matrix serves every arm and every k of a city (same days)."""
    if n_days < block:
        raise ValueError(f"{n_days} days < block {block}")
    nb = -(-n_days // block)
    rng = np.random.default_rng(seed)
    starts = rng.integers(0, n_days - block + 1, size=(B, nb))
    idx = (starts[:, :, None] + np.arange(block)[None, None, :]).reshape(B, nb * block)
    return idx[:, :n_days]


def theta_bootstrap_var(e2_k, e2_F, idx: np.ndarray | None = None) -> float:
    """V_c = V_boot only (F2): variance over bootstrap rows of log(mean e2_k / mean e2_F), resampling the SAME days
    for both. e2_k, e2_F: draw-averaged daily squared errors on the city's scored days (equal length)."""
    a, b = np.asarray(e2_k, float), np.asarray(e2_F, float)
    if a.shape != b.shape:
        raise ValueError("arm and F* must be scored on the same days")
    if idx is None:
        idx = block_bootstrap_indices(len(a))
    th = np.log(a[idx].mean(axis=1) / b[idx].mean(axis=1))
    return float(np.var(th, ddof=1))


# ── F3: pooled V for confirmatory calls ─────────────────────────────────────────────────────────────────
def pooled_v(v) -> np.ndarray:
    """Replace each city's V_c by the mean V_c of the cities entering the test (vector of variances, or an
    (n, k, k) stack of covariance blocks). The weights of rma.mv then depend on network and city counts only."""
    v = np.asarray(v, float)
    if v.ndim not in (1, 3) or v.shape[0] == 0:
        raise ValueError("pass n variances or an (n, k, k) stack")
    return np.broadcast_to(v.mean(axis=0), v.shape).copy()


# ── count rules (F1, F6, F7; plan §4, §9) ───────────────────────────────────────────────────────────────
def prospective_year(frozen_on, spec: dict | None = None) -> tuple:
    """(first, last) day of the prospective year. frozen_on: the day the registration objects were frozen; the plan's only slip
    rule (section 6) moves the year by three months if that was after 2027-03-31."""
    import pandas as pd
    w = (load_spec() if spec is None else spec)["window"]
    late = pd.Timestamp(frozen_on) > pd.Timestamp(w["prospective_slip_if_not_frozen_by"])
    a, b = w["prospective_slip" if late else "prospective"]
    return pd.Timestamp(a), pd.Timestamp(b)


def branch_rule(cn_networks: int, cn_p1_cities: int, balance_ok: bool) -> str:
    ok = (cn_networks >= BRANCH_A_MIN_CN_NETWORKS and cn_p1_cities >= BRANCH_A_MIN_CN_P1_CITIES and balance_ok)
    return "A" if ok else "B"


def holm_levels(m: int, alpha: float = ALPHA) -> list[float]:
    """Holm step-down levels, smallest first: alpha/m, alpha/(m-1), ..., alpha."""
    return [alpha / (m - i) for i in range(m)]


def panel_contingencies(p5_networks: int, p8_networks: int, p8_cities: int) -> dict:
    return {"k5": "secondary" if p5_networks >= P5_MIN_NETWORKS else "exploratory",
            "k8": "exploratory" if (p8_networks >= P8_MIN_NETWORKS and p8_cities >= P8_MIN_CITIES) else "dropped"}


def confirmatory_family(branch: str, conf_networks: int, conf_p3_networks: int, h3_never_seen_networks: int,
                        hm1_power: float | None, family2_unseen_networks: int | None = None) -> dict:
    """Which hypotheses sit in the Holm family behind the H1 gate, from metadata counts at panel freeze.

    conf_networks: all networks in the confirmation set (H2 needs H2_MIN_CONF_NETWORKS, else it is secondary).
    conf_p3_networks: P3 networks in the confirmation set (Cn in Branch A, all networks in Branch B).
    h3_never_seen_networks: networks the H3 PI never saw that H3 is scored on.
    hm1_power: H-M1 power at alpha 0.0125, |delta| = 0.10, from D's variance components (Branch B only).
    family2_unseen_networks: Branch B only; networks not in D available to family 2 (F6).
    """
    if branch not in ("A", "B"):
        raise ValueError(branch)
    status = {"H1": "gate"}
    status["H2"] = "family" if conf_networks >= H2_MIN_CONF_NETWORKS else "secondary"
    status["H3"] = "family" if h3_never_seen_networks >= H3_MIN_NEVER_SEEN_NETWORKS else "secondary"
    status["H4"] = "family" if conf_p3_networks >= H4_MIN_CONF_P3_NETWORKS else "secondary"
    if branch == "A":
        status["H-M1"] = "secondary"
    else:
        if hm1_power is None:
            raise ValueError("Branch B needs the D-calibrated H-M1 power")
        status["H-M1"] = "family" if hm1_power >= HM1_MIN_POWER else "secondary"
    family = [h for h in ("H2", "H3", "H4", "H-M1") if status[h] == "family"]
    if branch == "B":
        if family2_unseen_networks is None:
            raise ValueError("Branch B needs the count of networks not in D (F6)")
        fam2 = "gated" if family2_unseen_networks >= FAMILY2_MIN_UNSEEN_NETWORKS_B else "dropped"
    else:
        fam2 = "gated"
    return {"status": status, "family": family, "holm_levels": holm_levels(len(family)) if family else [],
            "family2": fam2}
