"""Paper 1 v2 city scorer: truth composite, arms, daily errors, theta, V_c (frozen plan §3.3, §3.5, §7, §8.1, §9;
Amendment 3 F2, F4).

For one city with frozen truth partitions it returns, for every arm (M, R, X(lambda) on the Amendment 3 grid), every
k in the city's grid and every free-estimate reference (F*, F0, ...):

    theta_c(k)  = log[ mean_r MSE_k,r / mean_r MSE_F,r ]        raw; the confirmatory value (§7, R6)
                  MSE_k,r = mean over scored valid days of the draw-averaged daily squared error e2_k(t)
    thetaV      = log(V_k / V_F), MSE = bias^2 + V, bias taken per draw (§8.1, R5)
    theta*      = log[(MSE_k - s2T)/(MSE_F - s2T)], only if s2T / MSE_F <= 0.5 (descriptive, §7; F8: an UPPER bound
                  on steepness, raw theta a lower bound)
    contrasts   H2  log(MSE_X1 / MSE_M1)          per lambda
                H4  theta(3) - theta(1)           per arm
                H5  theta_operator(1) - theta_random(1)
                H-M1 theta_low(1) - theta_high(1) for each supplied stratum pair (>= 60 days each, else NaN)
    V_c         moving-block day bootstrap, 30-day blocks, B = 500, the SAME bootstrap days for every arm, k,
                partition and reference (Amendment 3 F2: V_c = V_boot only). The partition spread S_part / R is
                reported separately (`vpart`) and never added.
    tail (F4)   for every arm: share of MSE carried by the top 1 % of days (each ranked by its own error), and theta with
                the top 1 % truth days removed (`theta:trim`).
    subsets of days   `theta:<view>` for trim, rh (no fireworks, no top 1 % days), complete_truth, complete_input and the
                caller's own views; same definition, with bootstrap variance.
    operator    `theta_op`: siting by p1v2_arms.operator_order, k to 5 where a population grid is given, else k = 1.
    worst class `theta_wc`: random orderings that take the traffic stations of the pool first.
    persistence `theta_pers`: the truth of the day before as the estimate; reported only, it is not a k = 0 method.

Checks made on the arrays that are scored, not on their inputs: same truth and days at every k; R_k on day t does not
change when station values from day t on change.

Composite (§3.3). A site that changed instrument or place inside the window (`period`) counts as two sites here. T_r(d) = sum_s w_s m_s(mon(d)) + sum_present w_s a_s(d) / sum_present w_s, a_s = y_s - m_s; m_s is
the site's mean in that calendar month of the primary window (year-month; window mean if < 10 valid days). Valid truth
day: the present sites hold >= 80 % of the weight. s2T is the delete-one-site jackknife variance of the composite
(§3.5), optionally scaled (`sigma2T_scale`, used by the synthetic gate's 1.5x over-estimate).

Open spec choices made here (to be fixed in p1v2_spec.yaml at `p1v2-spec`, see the thread report):
  * mon(d) = year-month (the simulation review's reading); month-of-year is the alternative.
  * F4 'top 1 % days' for the trimmed theta = the top 1 % of scored days by the partition-mean truth composite.
  * log M_k floored at 1, like F* (p1v2_arms).
"""
from __future__ import annotations

import dataclasses
from typing import Optional, Sequence

import numpy as np
import pandas as pd

import p1v2_arms as pa
import p1v2_spec as sp

# Spec constants (move to p1v2_spec.yaml at `p1v2-spec`).
B_BOOT = 500
BLOCK_DAYS = 30            # Amendment 3 F2
VALID_WEIGHT = 0.80        # §3.3
MONTH_MIN_DAYS = 10        # §3.3
SIGT_SHARE_MAX = 0.5       # §7
STRATUM_MIN_DAYS = 60      # §8.2 (tercile strata); flag strata use 20 (caller passes min_days)
TAIL_SHARE = 0.01          # F4
K_GRID = (1, 2, 3, 5, 8)
OPERATOR_K = (1, 2, 3, 5)
PROBE_DAYS = (0.2, 0.5, 0.9)   # places in the series where the past-only check changes the future


@dataclasses.dataclass
class CityInput:
    city: str
    network: str
    dates: pd.DatetimeIndex          # contiguous LOCAL days: data window incl. burn-in
    window: np.ndarray               # bool (n_t,): primary data window (for m_s)
    scored: np.ndarray               # bool (n_t,): scored days (after burn-in, inside the scored window)
    Y: np.ndarray                    # (n_t, n_sites) daily site means, NaN = invalid day
    sx: np.ndarray                   # site x, km (city-local projection)
    sy: np.ndarray
    is_traffic: np.ndarray           # bool (n_sites,)
    F: dict                          # name -> (n_t,) free estimates; must contain `fstar`
    partitions: list                 # [{'truth': tuple, 'pool': tuple, 'w': array, 'seed': int}]
    ks: tuple = (1,)
    centre: tuple = (0.0, 0.0)       # population-weighted centroid (or largest peak), km
    strata: dict = dataclasses.field(default_factory=dict)   # name -> (low_mask, high_mask), bool (n_t,)
    seed: int = 0
    grid: Optional[tuple] = None     # (x, y, population) for the operator ordering beyond its first station
    period: Optional[np.ndarray] = None      # int (n_t, n_sites): segments between documented station changes
    fireworks: Optional[np.ndarray] = None   # bool (n_t,)
    views: dict = dataclasses.field(default_factory=dict)    # name -> bool (n_t,): days to keep


# ------------------------------------------------------------------------------------------------ composite
def composite(Y, w, truth, dates, window, period=None, valid_weight=VALID_WEIGHT):
    """Anomaly composite, valid-day mask and delete-one jackknife variance (§3.3, §3.5)."""
    yt = Y[:, list(truth)]
    ym = pd.PeriodIndex(dates, freq="M").asi8
    m = np.empty_like(yt)
    for j in range(yt.shape[1]):
        s = pd.Series(np.where(window, yt[:, j], np.nan))
        seg = np.zeros(len(s), int) if period is None else np.asarray(period)[:, truth[j]]
        g = s.groupby([seg, ym])
        mm, cnt = g.transform("mean").to_numpy(), g.transform("count").to_numpy()
        wm = s.groupby(seg).transform("mean").to_numpy()
        m[:, j] = np.where(cnt >= MONTH_MIN_DAYS, mm, wm)
    a = yt - m
    pres = np.isfinite(a)

    def build(wv, pr, aa, mm):
        wp = (pr * wv[None]).sum(1)
        an = np.where(pr, aa * wv[None], 0.0).sum(1) / np.where(wp > 0, wp, np.nan)
        return (mm * wv[None]).sum(1) + an, wp

    w = np.asarray(w, float) / np.sum(w)
    T, wp = build(w, pres, a, m)
    valid = (wp >= valid_weight - 1e-9) & np.isfinite(T)
    mT = len(truth)
    reps = []
    for i in range(mT):
        keep = np.arange(mT) != i
        wi = w[keep] / w[keep].sum()
        reps.append(build(wi, pres[:, keep], a[:, keep], m[:, keep])[0])
    reps = np.array(reps)
    jk = (mT - 1) / mT * ((reps - reps.mean(0)) ** 2).sum(0)
    return T, valid, jk


# ------------------------------------------------------------------------------------------------ bootstrap
def block_weights(n_days: int, rng: np.random.Generator, B: int = B_BOOT, L: int = BLOCK_DAYS) -> np.ndarray:
    """Moving-block bootstrap day counts (B, n_days); row 0 of the caller's stack is the full sample."""
    L = min(L, n_days)
    nb = int(np.ceil(n_days / L))
    starts = rng.integers(0, n_days - L + 1, (B, nb))
    W = np.zeros((B, n_days))
    for b in range(B):
        idx = (starts[b][:, None] + np.arange(L)[None]).ravel()[:n_days]
        W[b] = np.bincount(idx, minlength=n_days)
    return W


# ------------------------------------------------------------------------------------------------ scorer
def score_city(ci: CityInput, fstar: str, refs: Optional[Sequence[str]] = None, B: int = B_BOOT,
               lambdas: np.ndarray = pa.LAMBDA_GRID, sigma2T_scale: float = 1.0, n_order: int = pa.N_ORDER,
               subsets: Optional[list] = None, operator: bool = True, check: bool = True, extras: bool = True,
               valid_weight: float = VALID_WEIGHT) -> dict:
    """Score one city. Returns {'rows': DataFrame of (quantity, arm, lam, k, ref, est, vboot, vpart), 'info': dict}.

    `subsets`, if given, is a per-partition {k: [tuples]} (the frozen orderings); otherwise they are drawn from each
    partition's seed. Row 0 of every bootstrap stack is the full sample. extras=False leaves out the day subsets, the
    worst-class ordering, the operator beyond k = 1 and persistence.
    """
    refs = list(refs) if refs is not None else [fstar]
    if fstar not in refs:
        refs = [fstar] + refs
    sl = np.flatnonzero(np.asarray(ci.scored, bool))
    D = len(sl)
    W = np.vstack([np.ones((1, D)), block_weights(D, np.random.default_rng([sp.BOOT_SEED, ci.seed, 7001]), B=B)])      # (B+1, D)
    ks = [k for k in K_GRID if k in ci.ks]
    nR, L = len(ci.partitions), len(lambdas)
    Fs = {r: np.asarray(ci.F[r], float) for r in refs}
    Fstar = Fs[fstar]
    strata = {nm: (np.asarray(lo, bool)[sl], np.asarray(hi, bool)[sl]) for nm, (lo, hi) in ci.strata.items()}

    # ── truth of every partition, then the days that belong to each view ─────────────────────────────────────
    comp = [composite(ci.Y, p["w"], p["truth"], ci.dates, ci.window, ci.period, valid_weight) for p in ci.partitions]
    vd = np.array([c[1][sl] for c in comp], float)                                                    # (R, D)
    if (vd.sum(1) == 0).any():
        raise ValueError(f"{ci.city}: a truth set has no valid scored day")
    Td = np.array([np.where(c[1], c[0], 0.0)[sl] for c in comp])
    sigT = np.array([np.nanmean(c[2][sl][v > 0]) for c, v in zip(comp, vd)])
    ok = vd.sum(0) > 0
    n_top = max(1, int(np.ceil(TAIL_SHARE * ok.sum())))
    top = np.zeros(D, bool)
    top[np.argsort(np.where(ok, (Td * vd).sum(0) / np.maximum(vd.sum(0), 1), -np.inf))[::-1][:n_top]] = True
    views = {}
    if extras:
        views["trim"] = np.tile(~top, (nR, 1))
        if ci.fireworks is not None:
            views["rh"] = np.tile(~top & ~np.asarray(ci.fireworks, bool)[sl], (nR, 1))
        views["complete_truth"] = np.array([np.isfinite(ci.Y[np.ix_(sl, list(p["truth"]))]).all(1) for p in ci.partitions])
        views.update({n: np.tile(np.asarray(m, bool)[sl], (nR, 1)) for n, m in ci.views.items()})

    den = vd @ W.T                                                                                     # (R, B+1)
    e2F, vF = {}, {}
    for r in refs:
        e = np.where(vd > 0, Fs[r][sl] - Td, 0.0)
        e2F[r] = e * e
        vF[r] = e2F[r] @ W.T / den - (e @ W.T / den) ** 2
    mseF = {r: x @ W.T for r, x in e2F.items()}

    # ── station arms: draw-averaged daily errors per partition and k ─────────────────────────────────────────
    e2 = {k: np.zeros((3, nR, D)) for k in ks}                                    # M^2, R^2, M R
    e2c, cin = {k: np.zeros((3, nR, D)) for k in ks}, {k: np.zeros((nR, D)) for k in ks}     # draws with every input present
    b2 = {k: np.zeros((nR, L + 2, B + 1)) for k in ks}                            # mean over draws of bias^2: X(lambda) ..., M, R
    kop = [k for k in ks if k in OPERATOR_K and (k == 1 or (extras and ci.grid is not None))] if operator else []
    op, wc = {k: np.zeros((3, nR, D)) for k in kop}, {k: np.zeros((3, nR, D)) for k in ks if k in OPERATOR_K}
    has_wc = extras and all(any(ci.is_traffic[i] for i in p["pool"]) for p in ci.partitions)
    info = dict(city=ci.city, network=ci.network, fstar=fstar, n_scored=D, worst_class=has_wc,
                partitions=[dict(valid_days=int(v.sum()), sigT=float(s)) for v, s in zip(vd, sigT)])
    probe = [int(q * len(ci.dates)) for q in PROBE_DAYS]

    def errors(r_i, k, subs, first=False):
        """Daily (M^2, R^2, MR) for one set of k-subsets, with the leak checks; also the raw errors."""
        p = ci.partitions[r_i]
        T, valid, _ = comp[r_i]
        if check:
            for s_ in subs:
                pa.InfoSet(ci.city, r_i, k, tuple(s_), tuple(p["truth"]), ci.sx, ci.sy).check()
        Mf, R, _ = pa.arms(ci.Y, Fstar, subs)
        if check and first:
            pa.check_arm_uses_past(ci.Y, Fstar, subs[:1], R[:, :1], probe)
        Tz = np.where(valid, T, 0.0)[:, None]
        eM, eR = np.where(valid[:, None], Mf - Tz, 0.0)[sl], np.where(valid[:, None], R - Tz, 0.0)[sl]
        used = (pa._hash(np.asarray(p["truth"])) + pa._hash(Tz[sl]), pa._hash(np.asarray(valid)[sl]))
        return eM, eR, used

    def day_mean(eM, eR):
        return np.array([(eM * eM).mean(1), (eR * eR).mean(1), (eM * eR).mean(1)])

    for r_i, p in enumerate(ci.partitions):
        subs_p = subsets[r_i] if subsets is not None else pa.make_subsets(
            p["pool"], ks, np.random.default_rng([ci.seed, int(p.get("seed", r_i)), 11]), n_order)
        hashes = {}
        for k in ks:
            eM, eR, hashes[k] = errors(r_i, k, subs_p[k], first=True)
            e2[k][:, r_i] = day_mean(eM, eR)
            if extras:
                full = np.array([np.isfinite(ci.Y[np.ix_(sl, list(s_))]).all(1) for s_ in subs_p[k]]).T
                e2c[k][:, r_i], cin[k][r_i] = day_mean(eM * full, eR * full), full.mean(1)
            bM, bR = (W @ eM) / den[r_i][:, None], (W @ eR) / den[r_i][:, None]                       # (B+1, S) per-draw bias
            MM, RR, MR = (bM ** 2).mean(1), (bR ** 2).mean(1), (bM * bR).mean(1)
            b2[k][r_i, :L] = lambdas[:, None] ** 2 * MM + 2 * (lambdas * (1 - lambdas))[:, None] * MR + (1 - lambdas)[:, None] ** 2 * RR
            b2[k][r_i, L], b2[k][r_i, L + 1] = MM, RR
        if kop:
            o = pa.operator_order(p["pool"], ci.sx, ci.sy, ci.is_traffic, ci.centre, None if ci.grid is None else ci.grid[:2],
                                  None if ci.grid is None else ci.grid[2], k_max=max(kop))
            for k in kop:
                eM, eR, hashes[f"op{k}"] = errors(r_i, k, [tuple(o[:k])], first=True)
                op[k][:, r_i] = day_mean(eM, eR)
        if has_wc:
            order = pa.worst_class_orders(p["pool"], ci.is_traffic, np.random.default_rng([ci.seed, int(p.get("seed", r_i)), 13]), max(wc), n_order)
            for k in wc:
                eM, eR, hashes[f"wc{k}"] = errors(r_i, k, sorted({tuple(sorted(x[:k])) for x in order}) if k == 1 else [x[:k] for x in order])
                wc[k][:, r_i] = day_mean(eM, eR)
        if check:
            pa.check_same_across_k(hashes)

    # ── quantities ───────────────────────────────────────────────────────────────────────────────────────────
    rows, cov = [], {"theta": ([], []), "thstar": ([], [])}                        # bootstrap draws against F*, for the curve model

    def add(q, arm, lam, k, ref, vals_bp):
        """vals_bp: (estimate per bootstrap row (row 0 = full), per-partition values or None)."""
        full, perpart = vals_bp
        vb = float(np.var(full[1:], ddof=1)) if B > 1 else np.nan
        vp = float(np.var(perpart, ddof=1) / len(perpart)) if perpart is not None and len(perpart) > 1 else np.nan
        rows.append((q, arm, lam, k, ref, float(full[0]), vb, vp))
        if q in cov and ref == fstar and B > 1:
            cov[q][0].append((arm, lam, k))
            cov[q][1].append(full[1:])

    def mean_ratio(numA, denA, numB, denB):
        """log(mean_r (numA/denA) / mean_r (numB/denB)) over the (B+1) rows, plus per-partition values (full)."""
        a = numA / denA; b = numB / denB
        return np.log(a.mean(0) / b.mean(0)), np.log(a[:, 0] / b[:, 0])

    def mix(lam, z):
        return lam ** 2 * z[0] + 2 * lam * (1 - lam) * z[2] + (1 - lam) ** 2 * z[1]

    def arm_list(z, with_r=True):
        """(arm, lambda, error) for M, R and X at every lambda, from the triple M^2, R^2, MR."""
        return [("M", np.nan, z[0])] + ([("R", np.nan, z[1])] if with_r else []) + [("X", float(l), mix(l, z)) for l in lambdas]

    acc = {k: z @ W.T for k, z in e2.items()}                                      # (3, R, B+1)
    with np.errstate(all="ignore"):
        for ref in refs:
            add("mse_F", "F", np.nan, 0, ref, (np.log((mseF[ref] / den).mean(0)), np.log((mseF[ref] / den)[:, 0])))
            if ref != fstar:
                add("thetaF", ref, np.nan, 0, fstar, mean_ratio(mseF[ref], den, mseF[fstar], den))
            for k in ks:
                for i, (arm, lam, a) in enumerate(arm_list(acc[k])):
                    add("theta", arm, lam, k, ref, mean_ratio(a, den, mseF[ref], den))
                    Vk = a / den - b2[k][:, (L, L + 1)[i] if i < 2 else i - 2]             # V = MSE - bias^2 (per draw)
                    add("thetaV", arm, lam, k, ref, (np.log(Vk.mean(0) / vF[ref].mean(0)), np.log(Vk[:, 0] / vF[ref][:, 0])))
                    if k == 3 and 1 in ks:
                        t3 = mean_ratio(a, den, mseF[ref], den)
                        t1 = mean_ratio(arm_list(acc[1])[i][2], den, mseF[ref], den)
                        add("h4", arm, lam, 3, ref, (t3[0] - t1[0], t3[1] - t1[1]))
            # theta*
            s2 = sigT.mean() * sigma2T_scale
            mF = (mseF[ref] / den).mean(0)
            share = s2 / mF[0]
            rows.append(("sigT_share", "F", np.nan, 0, ref, float(share), np.nan, np.nan))
            for k in ks:
                for arm, lam, a in arm_list(acc[k]):
                    mk = (a / den).mean(0)
                    good = share <= SIGT_SHARE_MAX and mk[0] > s2
                    x = np.log((mk - s2) / (mF - s2)) if good else np.full(B + 1, np.nan)
                    if good and not np.isfinite(x).all():                          # a bootstrap sample below the noise: no variance
                        x = np.where(np.arange(B + 1) == 0, x, np.nan)
                    add("thstar", arm, lam, k, ref, (x, None))
            # H5 operator vs random, k = 1
            if 1 in kop:
                for (arm, lam, o_), (_, _, a) in zip(arm_list(op[1] @ W.T, False), arm_list(acc[1], False)):
                    to, tr = mean_ratio(o_, den, mseF[ref], den), mean_ratio(a, den, mseF[ref], den)
                    add("h5", arm, lam, 1, ref, (to[0] - tr[0], to[1] - tr[1]))
            # H-M1 strata at k = 1
            for nm, masks in strata.items():
                d = [(vd * m) @ W.T for m in masks]
                if min(x[:, 0].mean() for x in d) < STRATUM_MIN_DAYS:
                    continue
                f = [(e2F[ref] * m) @ W.T for m in masks]
                lo, hi = (arm_list((e2[1] * m) @ W.T, False) for m in masks)
                for (arm, lam, a), (_, _, b) in zip(lo, hi):
                    tl, th = mean_ratio(a, d[0], f[0], d[0]), mean_ratio(b, d[1], f[1], d[1])
                    add(f"hm1:{nm}", arm, lam, 1, ref, (tl[0] - th[0], tl[1] - th[1]))
        # H4 for X with one lambda per k (A6): theta_X(3, l3) - theta_X(1, l1), every pair, against F* only
        if 1 in ks and 3 in ks:
            Fm = (mseF[fstar] / den).mean(0)
            t1, t3 = (np.array([np.log((mix(l, acc[k]) / den).mean(0) / Fm) for l in lambdas]) for k in (1, 3))
            diff = t3[None, :, :] - t1[:, None, :]                   # (l1, l3, B+1)
            vb = diff[:, :, 1:].var(axis=2, ddof=1) if B > 1 else np.full(diff.shape[:2], np.nan)
            rows += [(f"h4x:{l3:.2f}", "X", float(l1), 3, fstar, float(diff[i1, i3, 0]), float(vb[i1, i3]), np.nan)
                     for i1, l1 in enumerate(lambdas) for i3, l3 in enumerate(lambdas)]
        # H2 (reference-free): log(MSE_X1 / MSE_M1)
        if 1 in ks:
            for lam in lambdas:
                add("h2", "X", float(lam), 1, "", mean_ratio(mix(lam, acc[1]), den, acc[1][0], den))
        # everything below: against F* only
        F2 = mseF[fstar]
        for z, name in ((op if extras else {}, "theta_op"), (wc if has_wc else {}, "theta_wc")):
            for k in z:
                for arm, lam, a in arm_list(z[k] @ W.T, False):
                    add(name, arm, lam, k, fstar, mean_ratio(a, den, F2, den))
        for nm, keep in views.items():
            d = (vd * keep) @ W.T
            info.setdefault("view_days", {})[nm] = [int(x) for x in d[:, 0]]
            if d[:, 0].min() < STRATUM_MIN_DAYS or (d <= 0).any():
                continue
            f = (e2F[fstar] * keep) @ W.T
            for k in ks:
                for arm, lam, a in arm_list((e2[k] * keep) @ W.T, False):
                    add(f"theta:{nm}", arm, lam, k, fstar, mean_ratio(a, d, f, d))
        if extras:
            for k in ks:
                d = (vd * cin[k]) @ W.T
                if (d > 0).all():
                    f = (e2F[fstar] * cin[k]) @ W.T
                    for arm, lam, a in arm_list(e2c[k] @ W.T, False):
                        add("theta:complete_input", arm, lam, k, fstar, mean_ratio(a, d, f, d))
            # yesterday's truth, on days where the day before is a valid truth day too
            both, e2p = np.zeros((nR, D)), np.zeros((nR, D))
            for r_i, (T, valid, _) in enumerate(comp):
                y1, v1 = np.roll(np.where(valid, T, 0.0), 1), np.roll(valid, 1)
                v1[0] = False
                both[r_i] = vd[r_i] * v1[sl]
                e2p[r_i] = both[r_i] * (y1[sl] - Td[r_i]) ** 2
            d = both @ W.T
            if (d > 0).all():
                add("theta_pers", "P", np.nan, 0, fstar, mean_ratio(e2p @ W.T, d, (e2F[fstar] * both) @ W.T, d))
            # F4: share of the error on the worst 1 % of days
            n = np.maximum(vd.sum(0), 1)
            for ref in refs:
                x = np.sort((e2F[ref].sum(0) / n)[ok])[::-1]
                rows.append(("tail_share", "F", np.nan, 0, ref, float(x[:n_top].sum() / x.sum()), np.nan, np.nan))
            for k in ks:
                for arm, lam, a in arm_list(e2[k]):
                    x = np.sort((a.sum(0) / n)[ok])[::-1]
                    rows.append(("tail_share", arm, lam, k, fstar, float(x[:n_top].sum() / x.sum()), np.nan, np.nan))
    df = pd.DataFrame(rows, columns=["quantity", "arm", "lam", "k", "ref", "est", "vboot", "vpart"])
    df.insert(0, "network", ci.network)
    df.insert(0, "city", ci.city)
    info["sigT"] = float(np.nanmean(sigT))
    # covariance between every pair of (arm, lambda, k): the curve model needs it (plan 10.2); `star`: the corrected version
    out = {q: dict(keys=pd.DataFrame(b, columns=["arm", "lam", "k"]), V=np.cov(np.array(v))) if v else None for q, (b, v) in cov.items()}
    return dict(rows=df, info=info, vcov=out["theta"], vcov_star=out["thstar"])


def pick(rows: pd.DataFrame, quantity: str, arm: str, k: int, ref: str = "", lam: Optional[float] = None):
    """Select one quantity per city from a stacked rows table -> DataFrame(city, network, est, vboot)."""
    q = rows[(rows.quantity == quantity) & (rows.arm == arm) & (rows.k == k) & (rows.ref == ref)]
    if lam is None or (isinstance(lam, float) and np.isnan(lam)):
        q = q[q.lam.isna()]
    else:
        q = q[np.isclose(q.lam, lam)]
    return q[["city", "network", "est", "vboot", "vpart"]].reset_index(drop=True)
