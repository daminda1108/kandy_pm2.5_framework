"""Paper 1 v2 station arms and their information guard (frozen plan `12_INTEGRATED_PLAN_v2.md` §5.2, §5.3, §12.5,
with Amendment 3 `14_AMENDMENT_2026-12-18.md`).

Names. The decision record (`p1v2_DECISION_2026-12-17.md`) called the station arms S1 / S1c / S1f. The frozen plan
renamed them, and the plan's names are used here:

    S1  (read the station directly, F* on gap days)      = M_k
    S1c (F* recalibrated forward in time only)           = R_k
    S1f (fusion of the two, weight fitted on D only)     = X_k(lambda)

Arms, for one city, one truth partition r and one input subset (k stations drawn from the pool Pi_r):

    M_k(t) = equal-weight mean of the valid input stations on day t; R_k(t) on a day with none valid
    R_k(t) = exp(log max(F*,1) + beta_t),  beta_t = n/(n+14) * median_{[t-90, t-1]} (log max(M_k,1) - log max(F*,1))
             n = valid days in that window; beta_t = 0 when n = 0. Uses stations on days < t only.
    X_k(t) = lambda_k * M_k(t) + (1 - lambda_k) * R_k(t)          (= R_k on a gap day)

Floors. The plan writes log M_k; a daily mean <= 0 has no log, so M_k is floored at 1 like F* (as in the simulation
review). The floor touches only days with M_k < 1 ug/m3.

Orderings (§7, §3.2). Per partition, N_ORDER seeded random permutations of the pool; the k-subset of an ordering is its
first k sites, so subsets are nested in k. When C(|Pi|, k) <= N_ORDER every combination is used instead.

Operator ordering (§5.3). First a background (non-traffic) pool site nearest the population-weighted centroid (or the
given largest-peak point if the city is polycentric), then greedy p-median on a population grid.

`InfoSet` (§12.5) records what one arm evaluation may see and asserts the guards that are checkable at this level:
local station ids = exactly the k-subset; truth and inputs disjoint; every input > 2 km from every truth site;
recalibration uses days < t; truth and scored-day hashes identical across k.
"""
from __future__ import annotations

import dataclasses
import hashlib
import itertools
import math
from typing import Sequence

import numpy as np
import pandas as pd

# Constants below move into p1v2_spec.yaml at `p1v2-spec`; the spec test will assert equality.
N_ORDER = 100            # §7: orderings per partition (raised to 400 by the MC rule)
R_WINDOW = 90            # §5.2: trailing window of R_k, days
R_SHRINK = 14.0          # §5.2: n / (n + 14)
F_FLOOR = 1.0            # §5.2: log max(F*, 1)
BLOCK_KM = 2.0           # §3.2: truth/input separation
LAMBDA_GRID = np.round(np.linspace(0.0, 1.0, 51), 2)   # Amendment 3 A6: {0, 0.02, ..., 1}


class LeakError(AssertionError):
    """Raised by an InfoSet guard. Planted-leak tests expect it."""


def _hash(arr) -> str:
    a = np.ascontiguousarray(np.asarray(arr))
    return hashlib.sha256(a.tobytes() + str(a.dtype).encode() + str(a.shape).encode()).hexdigest()[:16]


# ------------------------------------------------------------------------------------------------ orderings
def make_subsets(pool: Sequence[int], ks: Sequence[int], rng: np.random.Generator, n_order: int = N_ORDER):
    """Nested random orderings of `pool`; returns {k: list of k-tuples}. All combinations when C(|pool|, k) <= n_order."""
    pool = [int(p) for p in pool]
    perms = [tuple(int(x) for x in rng.permutation(pool)) for _ in range(n_order)]
    out = {}
    for k in ks:
        if k > len(pool):
            continue
        if math.comb(len(pool), k) <= n_order:
            out[k] = [tuple(c) for c in itertools.combinations(pool, k)]
        else:
            out[k] = [p[:k] for p in perms]
    return out


def worst_class_orders(pool: Sequence[int], is_traffic, rng: np.random.Generator, k_max: int, n_order: int = N_ORDER):
    """Random orderings with every traffic station of the pool before the others; None if the pool has no traffic station."""
    tr = [int(i) for i in pool if is_traffic[i]]
    if not tr:
        return None
    rest = [int(i) for i in pool if not is_traffic[i]]
    return [(*(int(x) for x in rng.permutation(tr)), *(int(x) for x in rng.permutation(rest)))[:k_max] for _ in range(n_order)]


def operator_order(pool, sx, sy, is_traffic, centre, grid_xy=None, grid_pop=None, k_max=8):
    """Operator siting (§5.3): background site nearest `centre`, then greedy p-median on the population grid.

    sx, sy: site coordinates (km, city-local projection). centre: (x, y) of the population-weighted centroid or of
    the largest peak. Without a grid, only the first station is defined."""
    pool = [int(p) for p in pool]
    bg = [i for i in pool if not is_traffic[i]] or pool
    first = min(bg, key=lambda i: (sx[i] - centre[0]) ** 2 + (sy[i] - centre[1]) ** 2)
    order = [first]
    if grid_xy is None:
        return order
    gx, gy = np.asarray(grid_xy[0], float), np.asarray(grid_xy[1], float)
    pop = np.asarray(grid_pop, float)
    d_best = np.hypot(gx - sx[first], gy - sy[first])
    rest = [i for i in pool if i != first]
    while rest and len(order) < k_max:
        costs = [(pop * np.minimum(d_best, np.hypot(gx - sx[i], gy - sy[i]))).sum() for i in rest]
        j = rest.pop(int(np.argmin(costs)))
        order.append(j)
        d_best = np.minimum(d_best, np.hypot(gx - sx[j], gy - sy[j]))
    return order


# ------------------------------------------------------------------------------------------------ guard
@dataclasses.dataclass
class InfoSet:
    """What one (city, partition, k, subset) evaluation is allowed to see (§12.5)."""
    city: str
    partition: int
    k: int
    inputs: tuple
    truth: tuple
    sx: np.ndarray
    sy: np.ndarray

    def check(self):
        if len(self.inputs) != self.k or len(set(self.inputs)) != self.k:
            raise LeakError(f"{self.city} r{self.partition}: input ids {self.inputs} are not a {self.k}-subset")
        if set(self.inputs) & set(self.truth):
            raise LeakError(f"{self.city} r{self.partition}: truth site among the inputs")
        for i in self.inputs:
            d = np.hypot(self.sx[list(self.truth)] - self.sx[i], self.sy[list(self.truth)] - self.sy[i])
            if (d <= BLOCK_KM).any():
                raise LeakError(f"{self.city} r{self.partition}: input {i} within {BLOCK_KM} km of a truth site")
        return self


def check_arm_uses_past(Y: np.ndarray, F: np.ndarray, subsets: Sequence[tuple], R: np.ndarray, probe_days: Sequence[int]):
    """The same check through `arms`, for the R that is being scored: station values from day t on are changed."""
    for t in probe_days:
        Y2 = Y.copy()
        Y2[t:] = Y2[t:] * 3.0 + 50.0
        R2 = arms(Y2, F, subsets)[1]
        if not np.allclose(R2[: t + 1], R[: t + 1], equal_nan=True):
            raise LeakError(f"R_k on days <= {t} depends on station data dated >= {t}")


def check_fit_uses_past(beta: np.ndarray, M: np.ndarray, F: np.ndarray, probe_days: Sequence[int]):
    """Planted-future check for R_k: changing M on day t must leave beta on days <= t unchanged."""
    for t in probe_days:
        for f in (lambda x: x * 3.0 + 50.0, lambda x: np.full_like(x, 1.0)):    # push day t up, then down
            M2 = M.copy()
            M2[t:] = np.where(np.isfinite(M2[t:]), f(M2[t:]), np.nan)
            b2 = recal_beta(M2, F)
            if not np.allclose(np.nan_to_num(b2[: t + 1]), np.nan_to_num(beta[: t + 1])):
                raise LeakError(f"R_k beta on days <= {t} depends on station data dated >= {t}")


def check_same_across_k(hashes: dict):
    """hashes: {k: (truth_hash, scored_hash)}; every k must carry the same truth and scored days."""
    vals = set(hashes.values())
    if len(vals) != 1:
        raise LeakError(f"truth or scored days differ across k: {hashes}")


# ------------------------------------------------------------------------------------------------ arms
def station_mean(Y: np.ndarray, subsets: Sequence[tuple]) -> np.ndarray:
    """M_k before gap filling: (n_t, S) equal-weight mean of the valid inputs; NaN where none are valid."""
    n_t = Y.shape[0]
    M = np.full((n_t, len(subsets)), np.nan)
    for j, sub in enumerate(subsets):
        block = Y[:, list(sub)]
        cnt = np.isfinite(block).sum(1)
        tot = np.nansum(block, 1)
        M[:, j] = np.where(cnt > 0, tot / np.maximum(cnt, 1), np.nan)
    return M


def recal_beta(M: np.ndarray, F: np.ndarray) -> np.ndarray:
    """beta_t of R_k for each column of M (n_t, S) or a vector. Strictly days < t (shift by one day)."""
    one = M.ndim == 1
    M2 = M[:, None] if one else M
    lr = pd.DataFrame(np.log(np.maximum(M2, F_FLOOR)) - np.log(np.maximum(F, F_FLOOR))[:, None])
    lr[~np.isfinite(M2)] = np.nan
    med = lr.rolling(R_WINDOW, min_periods=1).median().shift(1).to_numpy()
    cnt = lr.notna().astype(float).rolling(R_WINDOW, min_periods=1).sum().shift(1).to_numpy()
    cnt = np.nan_to_num(cnt)
    beta = np.where(np.isfinite(med), cnt / (cnt + R_SHRINK) * med, 0.0)
    return beta[:, 0] if one else beta


def arms(Y: np.ndarray, F: np.ndarray, subsets: Sequence[tuple]):
    """Returns (Mf, R, valid): M_k gap-filled with R_k, R_k, and the valid-station mask, each (n_t, S)."""
    M = station_mean(Y, subsets)
    beta = recal_beta(M, F)
    R = np.maximum(F, F_FLOOR)[:, None] * np.exp(beta)
    valid = np.isfinite(M)
    return np.where(valid, M, R), R, valid


def x_arm(Mf: np.ndarray, R: np.ndarray, lam: float) -> np.ndarray:
    return lam * Mf + (1.0 - lam) * R
