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
    tail (F4)   share of MSE_F and MSE_k carried by the top 1 % of days (each ranked by its own error), and theta with
                the top 1 % truth days removed.

Composite (§3.3). T_r(d) = sum_s w_s m_s(mon(d)) + sum_present w_s a_s(d) / sum_present w_s, a_s = y_s - m_s; m_s is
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

# Spec constants (move to p1v2_spec.yaml at `p1v2-spec`).
B_BOOT = 500
BLOCK_DAYS = 30            # Amendment 3 F2
VALID_WEIGHT = 0.80        # §3.3
MONTH_MIN_DAYS = 10        # §3.3
SIGT_SHARE_MAX = 0.5       # §7
STRATUM_MIN_DAYS = 60      # §8.2 (tercile strata); flag strata use 20 (caller passes min_days)
TAIL_SHARE = 0.01          # F4
K_GRID = (1, 2, 3, 5, 8)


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


# ------------------------------------------------------------------------------------------------ composite
def composite(Y, w, truth, dates, window):
    """Anomaly composite, valid-day mask and delete-one jackknife variance (§3.3, §3.5)."""
    yt = Y[:, list(truth)]
    ym = pd.PeriodIndex(dates, freq="M").asi8
    m = np.empty_like(yt)
    for j in range(yt.shape[1]):
        s = pd.Series(np.where(window, yt[:, j], np.nan))
        g = s.groupby(ym)
        mm, cnt = g.transform("mean").to_numpy(), g.transform("count").to_numpy()
        wm = np.nanmean(np.where(window, yt[:, j], np.nan))
        m[:, j] = np.where(cnt >= MONTH_MIN_DAYS, mm, wm)
    a = yt - m
    pres = np.isfinite(a)

    def build(wv, pr, aa, mm):
        wp = (pr * wv[None]).sum(1)
        an = np.where(pr, aa * wv[None], 0.0).sum(1) / np.where(wp > 0, wp, np.nan)
        return (mm * wv[None]).sum(1) + an, wp

    w = np.asarray(w, float) / np.sum(w)
    T, wp = build(w, pres, a, m)
    valid = (wp >= VALID_WEIGHT - 1e-9) & np.isfinite(T)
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
               subsets: Optional[list] = None, operator: bool = True, check: bool = True) -> dict:
    """Score one city. Returns {'rows': DataFrame of (quantity, arm, lam, k, ref, est, vboot, vpart), 'info': dict}.

    `subsets`, if given, is a per-partition {k: [tuples]} (the frozen orderings); otherwise they are drawn from each
    partition's seed. Row 0 of every bootstrap stack is the full sample.
    """
    refs = list(refs) if refs is not None else [fstar]
    if fstar not in refs:
        refs = [fstar] + refs
    scored = np.asarray(ci.scored, bool)
    sl = np.flatnonzero(scored)
    D = len(sl)
    rng_b = np.random.default_rng([ci.seed, 7001])
    W = np.vstack([np.ones((1, D)), block_weights(D, rng_b, B=B)])          # (B+1, D)
    ks = [k for k in K_GRID if k in ci.ks]
    nR = len(ci.partitions)
    L = len(lambdas)
    Fs = {r: np.asarray(ci.F[r], float) for r in refs}
    Fstar = Fs[fstar]
    strata = {nm: (np.asarray(lo, bool)[sl], np.asarray(hi, bool)[sl]) for nm, (lo, hi) in ci.strata.items()}

    # accumulators: per partition, (B+1,) numerators / denominators
    den = np.zeros((nR, B + 1))
    mseF = {r: np.zeros((nR, B + 1)) for r in refs}
    vF = {r: np.zeros((nR, B + 1)) for r in refs}
    accM = {k: np.zeros((nR, B + 1)) for k in ks}
    accR = {k: np.zeros((nR, B + 1)) for k in ks}
    accMR = {k: np.zeros((nR, B + 1)) for k in ks}
    b2 = {k: np.zeros((nR, L + 2, B + 1)) for k in ks}       # mean over draws of bias^2: X(lambda) ..., M, R
    st_den = {nm: np.zeros((nR, 2, B + 1)) for nm in strata}
    st_F = {nm: {r: np.zeros((nR, 2, B + 1)) for r in refs} for nm in strata}
    st_M = {nm: np.zeros((nR, 2, B + 1)) for nm in strata}
    st_R = {nm: np.zeros((nR, 2, B + 1)) for nm in strata}
    st_MR = {nm: np.zeros((nR, 2, B + 1)) for nm in strata}
    op = np.zeros((nR, 3, B + 1))                            # operator k=1: M2, R2, MR
    sigT = np.zeros(nR)
    Tbar = np.zeros(D); Tcnt = np.zeros(D)
    daily_F = {r: np.zeros(D) for r in refs}; daily_M = {k: np.zeros(D) for k in ks}; daily_cnt = np.zeros(D)
    hashes = {}
    info = dict(city=ci.city, network=ci.network, fstar=fstar, n_scored=D, partitions=[])

    for r_i, p in enumerate(ci.partitions):
        T, valid, jk = composite(ci.Y, p["w"], p["truth"], ci.dates, ci.window)
        v = valid[sl].astype(float)
        Ts = np.where(valid, T, 0.0)[sl]
        Tbar += Ts * v; Tcnt += v
        den[r_i] = W @ v
        sigT[r_i] = np.nanmean(jk[sl][v > 0]) if v.sum() else np.nan
        for r in refs:
            e = np.where(valid, Fs[r] - T, 0.0)[sl]
            mseF[r][r_i] = W @ (e * e * v)
            bias = (W @ (e * v)) / den[r_i]
            vF[r][r_i] = mseF[r][r_i] / den[r_i] - bias ** 2
            daily_F[r] += e * e * v
            for nm, (lo, hi) in strata.items():
                st_F[nm][r][r_i, 0] = W @ (e * e * v * lo); st_F[nm][r][r_i, 1] = W @ (e * e * v * hi)
        for nm, (lo, hi) in strata.items():
            st_den[nm][r_i, 0] = W @ (v * lo); st_den[nm][r_i, 1] = W @ (v * hi)
        daily_cnt += v
        subs_p = subsets[r_i] if subsets is not None else pa.make_subsets(
            p["pool"], ks, np.random.default_rng([ci.seed, int(p.get("seed", r_i)), 11]), n_order)
        th = (pa._hash(np.asarray(p["truth"])) + pa._hash(T[valid]), pa._hash(sl[v > 0]))
        for k in ks:
            hashes[k] = th
            subs = subs_p[k]
            if check:
                for s_ in subs:
                    pa.InfoSet(ci.city, r_i, k, tuple(s_), tuple(p["truth"]), ci.sx, ci.sy).check()
            Mf, R, _ = pa.arms(ci.Y, Fstar, subs)
            Tz = np.where(valid, T, 0.0)[:, None]
            eM = np.where(valid[:, None], Mf - Tz, 0.0)[sl]
            eR = np.where(valid[:, None], R - Tz, 0.0)[sl]
            S = eM.shape[1]
            accM[k][r_i] = W @ (eM * eM).mean(1)
            accR[k][r_i] = W @ (eR * eR).mean(1)
            accMR[k][r_i] = W @ (eM * eR).mean(1)
            daily_M[k] += (eM * eM).mean(1)
            bM = (W @ eM) / den[r_i][:, None]                # (B+1, S) per-draw bias
            bR = (W @ eR) / den[r_i][:, None]
            bX = lambdas[:, None, None] * bM[None] + (1 - lambdas)[:, None, None] * bR[None]   # (L, B+1, S)
            b2[k][r_i, :L] = (bX ** 2).mean(2)
            b2[k][r_i, L] = (bM ** 2).mean(1)
            b2[k][r_i, L + 1] = (bR ** 2).mean(1)
            if k == 1:
                for nm, (lo, hi) in strata.items():
                    for j, msk in enumerate((lo, hi)):
                        st_M[nm][r_i, j] = W @ ((eM * eM).mean(1) * msk)
                        st_R[nm][r_i, j] = W @ ((eR * eR).mean(1) * msk)
                        st_MR[nm][r_i, j] = W @ ((eM * eR).mean(1) * msk)
                if operator:
                    o = pa.operator_order(p["pool"], ci.sx, ci.sy, ci.is_traffic, ci.centre, k_max=1)[0]
                    if check:
                        pa.InfoSet(ci.city, r_i, 1, (o,), tuple(p["truth"]), ci.sx, ci.sy).check()
                    Mo, Ro, _ = pa.arms(ci.Y, Fstar, [(o,)])
                    eMo = np.where(valid, Mo[:, 0] - Tz[:, 0], 0.0)[sl]
                    eRo = np.where(valid, Ro[:, 0] - Tz[:, 0], 0.0)[sl]
                    op[r_i, 0] = W @ (eMo * eMo); op[r_i, 1] = W @ (eRo * eRo); op[r_i, 2] = W @ (eMo * eRo)
        info["partitions"].append(dict(valid_days=int(v.sum()), sigT=float(sigT[r_i])))
    if check:
        pa.check_same_across_k(hashes)

    rows, bk, bv = [], [], []                                # bk, bv: bootstrap draws of theta against F*

    def add(q, arm, lam, k, ref, vals_bp):
        """vals_bp: (B+1,) estimate per bootstrap row (row 0 = full); or tuple (full, per-partition array)."""
        full, perpart = vals_bp
        est = float(full[0])
        vb = float(np.var(full[1:], ddof=1)) if B > 1 else np.nan
        vp = float(np.var(perpart, ddof=1) / len(perpart)) if perpart is not None and len(perpart) > 1 else np.nan
        rows.append((q, arm, lam, k, ref, est, vb, vp))
        if q == "theta" and ref == fstar and B > 1:
            bk.append((arm, lam, k))
            bv.append(full[1:])

    def mean_ratio(numA, denA, numB, denB):
        """log(mean_r (numA/denA) / mean_r (numB/denB)) over the (B+1) rows, plus per-partition values (full)."""
        a = numA / denA; b = numB / denB
        tot = np.log(a.mean(0) / b.mean(0))
        per = np.log(a[:, 0] / b[:, 0])
        return tot, per

    def x_mse(k, lam, M_, R_, MR_):
        return lam ** 2 * M_ + 2 * lam * (1 - lam) * MR_ + (1 - lam) ** 2 * R_

    with np.errstate(all="ignore"):
        for ref in refs:
            add("mse_F", "F", np.nan, 0, ref, (np.log((mseF[ref] / den).mean(0)), np.log((mseF[ref] / den)[:, 0])))
            if ref != fstar:
                add("thetaF", ref, np.nan, 0, fstar, mean_ratio(mseF[ref], den, mseF[fstar], den))
            for k in ks:
                arms_k = {"M": accM[k], "R": accR[k]}
                for lam in lambdas:
                    arms_k[f"X{lam:.2f}"] = x_mse(k, lam, accM[k], accR[k], accMR[k])
                for arm, acc in arms_k.items():
                    lam = float(arm[1:]) if arm.startswith("X") else np.nan
                    add("theta", arm[0], lam, k, ref, mean_ratio(acc, den, mseF[ref], den))
                    # thetaV: V = MSE - bias^2 (per draw)
                    if arm == "M":
                        bb = b2[k][:, L]
                    elif arm == "R":
                        bb = b2[k][:, L + 1]
                    else:
                        bb = b2[k][:, int(np.argmin(np.abs(lambdas - lam)))]
                    Vk = acc / den - bb
                    Vf = vF[ref]
                    add("thetaV", arm[0], lam, k, ref, (np.log(Vk.mean(0) / Vf.mean(0)), np.log(Vk[:, 0] / Vf[:, 0])))
                    if 3 in ks and k == 3:
                        acc1 = accM[1] if arm == "M" else accR[1] if arm == "R" else x_mse(1, lam, accM[1], accR[1], accMR[1])
                        t3 = mean_ratio(acc, den, mseF[ref], den); t1 = mean_ratio(acc1, den, mseF[ref], den)
                        add("h4", arm[0], lam, 3, ref, (t3[0] - t1[0], t3[1] - t1[1]))
            # theta*
            s2 = sigT.mean() * sigma2T_scale
            mF = (mseF[ref][:, 0] / den[:, 0]).mean()
            share = s2 / mF
            rows.append(("sigT_share", "F", np.nan, 0, ref, float(share), np.nan, np.nan))
            for k in ks:
                mk = (accM[k][:, 0] / den[:, 0]).mean()
                val = np.log((mk - s2) / (mF - s2)) if (share <= SIGT_SHARE_MAX and mk > s2) else np.nan
                rows.append(("thstar", "M", np.nan, k, ref, float(val), np.nan, np.nan))
            # H5 operator vs random at k = 1
            if operator and 1 in ks:
                for lam in [np.nan] + list(lambdas):
                    if np.isnan(lam):
                        o_acc, r_acc, arm = op[:, 0], accM[1], "M"
                    else:
                        o_acc = x_mse(1, lam, op[:, 0], op[:, 1], op[:, 2])
                        r_acc = x_mse(1, lam, accM[1], accR[1], accMR[1]); arm = "X"
                    to = mean_ratio(o_acc, den, mseF[ref], den); tr = mean_ratio(r_acc, den, mseF[ref], den)
                    add("h5", arm, lam, 1, ref, (to[0] - tr[0], to[1] - tr[1]))
            # H-M1 strata at k = 1
            for nm in strata:
                d_lo, d_hi = st_den[nm][:, 0], st_den[nm][:, 1]
                if d_lo[:, 0].mean() < STRATUM_MIN_DAYS or d_hi[:, 0].mean() < STRATUM_MIN_DAYS:
                    continue
                for lam in [np.nan] + list(lambdas):
                    if np.isnan(lam):
                        lo_acc, hi_acc, arm = st_M[nm][:, 0], st_M[nm][:, 1], "M"
                    else:
                        lo_acc = x_mse(1, lam, st_M[nm][:, 0], st_R[nm][:, 0], st_MR[nm][:, 0])
                        hi_acc = x_mse(1, lam, st_M[nm][:, 1], st_R[nm][:, 1], st_MR[nm][:, 1]); arm = "X"
                    tl = mean_ratio(lo_acc, d_lo, st_F[nm][ref][:, 0], d_lo)
                    th_ = mean_ratio(hi_acc, d_hi, st_F[nm][ref][:, 1], d_hi)
                    add(f"hm1:{nm}", arm, lam, 1, ref, (tl[0] - th_[0], tl[1] - th_[1]))
        # H4 for X with one lambda per k (A6): theta_X(3, l3) - theta_X(1, l1), every pair, against F* only
        if 1 in ks and 3 in ks:
            Fm = (mseF[fstar] / den).mean(0)
            t1 = np.array([np.log((x_mse(1, l, accM[1], accR[1], accMR[1]) / den).mean(0) / Fm) for l in lambdas])
            t3 = np.array([np.log((x_mse(3, l, accM[3], accR[3], accMR[3]) / den).mean(0) / Fm) for l in lambdas])
            diff = t3[None, :, :] - t1[:, None, :]                   # (l1, l3, B+1)
            vb = diff[:, :, 1:].var(axis=2, ddof=1) if B > 1 else np.full(diff.shape[:2], np.nan)
            for i1, l1 in enumerate(lambdas):
                for i3, l3 in enumerate(lambdas):
                    rows.append((f"h4x:{l3:.2f}", "X", float(l1), 3, fstar, float(diff[i1, i3, 0]),
                                 float(vb[i1, i3]), np.nan))
        # H2 (reference-free): log(MSE_X1 / MSE_M1)
        if 1 in ks:
            for lam in lambdas:
                xa = x_mse(1, lam, accM[1], accR[1], accMR[1])
                add("h2", "X", float(lam), 1, "", mean_ratio(xa, den, accM[1], den))
        # F4 tail diagnostic (full sample only)
        ok = daily_cnt > 0
        n_top = max(1, int(np.ceil(TAIL_SHARE * ok.sum())))
        tmean = np.where(ok, Tbar / np.maximum(Tcnt, 1), -np.inf)
        top = np.zeros(D, bool); top[np.argsort(tmean)[::-1][:n_top]] = True
        for ref in refs:
            dF = daily_F[ref] / np.maximum(daily_cnt, 1)
            rows.append(("tail_share", "F", np.nan, 0, ref, float(np.sort(dF[ok])[::-1][:n_top].sum() / dF[ok].sum()),
                         np.nan, np.nan))
            for k in ks:
                dM = daily_M[k] / np.maximum(daily_cnt, 1)
                rows.append(("tail_share", "M", np.nan, k, ref,
                             float(np.sort(dM[ok])[::-1][:n_top].sum() / dM[ok].sum()), np.nan, np.nan))
                keep = ok & ~top
                rows.append(("theta_trim", "M", np.nan, k, ref, float(np.log(dM[keep].sum() / dF[keep].sum())),
                             np.nan, np.nan))
    df = pd.DataFrame(rows, columns=["quantity", "arm", "lam", "k", "ref", "est", "vboot", "vpart"])
    df.insert(0, "network", ci.network)
    df.insert(0, "city", ci.city)
    info["sigT"] = float(np.nanmean(sigT))
    # covariance of theta between every pair of (arm, lambda, k): the curve model needs it (plan 10.2)
    vcov = dict(keys=pd.DataFrame(bk, columns=["arm", "lam", "k"]), V=np.cov(np.array(bv))) if bv else None
    return dict(rows=df, info=info, vcov=vcov)


def pick(rows: pd.DataFrame, quantity: str, arm: str, k: int, ref: str = "", lam: Optional[float] = None):
    """Select one quantity per city from a stacked rows table -> DataFrame(city, network, est, vboot)."""
    q = rows[(rows.quantity == quantity) & (rows.arm == arm) & (rows.k == k) & (rows.ref == ref)]
    if lam is None or (isinstance(lam, float) and np.isnan(lam)):
        q = q[q.lam.isna()]
    else:
        q = q[np.isclose(q.lam, lam)]
    return q[["city", "network", "est", "vboot", "vpart"]].reset_index(drop=True)
