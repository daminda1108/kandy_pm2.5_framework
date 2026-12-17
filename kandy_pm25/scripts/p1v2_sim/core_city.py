"""Stage 1 of the Paper 1 v2 estimand pipeline, replicated on synthetic cities (plan v2 §3, §5.2, §7).

For one city: truth partitions (m_T = 3, population terciles, 2 km block, panel membership 8/5/3/1 with <= 200
attempts, R = 5), population-Voronoi weights with an iterative 50 % cap, the anomaly composite with the 80 % weight
rule, nested orderings (all combinations when C(|pool|, k) <= 100), arms M_k / R_k / X_k(lambda grid), the operator
first station, draw-averaged daily squared errors, theta = log(mean MSE_k / mean MSE_F) (mean over draws, then log),
V_c = 14-day moving-block bootstrap + S_part / R, the delete-one jackknife sigma2_T and the corrected theta*,
VIa-tercile strata for H-M1, and an ORACLE (same structure, same partitions and orderings, long series) plus the
oracle against the TRUE population-weighted field.
"""
from __future__ import annotations

import itertools
import math
import warnings
import numpy as np
import pandas as pd

from core_world import Scenario, simulate_series

warnings.simplefilter('ignore', RuntimeWarning)

K_GRID = (1, 2, 3, 5, 8)
LAMBDAS = np.round(np.linspace(0, 1, 11), 2)
R_PART = 5
B_BOOT = 300
BLOCK = 14
N_ORDER = 40          # simulation uses 40 orderings per partition (plan: 100 -> 400); see report §3.3


# ------------------------------------------------------------------------------------------------ partitions
def _voronoi_pop(px, py, gx, gy, pop):
    d2 = (gx[:, None] - px[None]) ** 2 + (gy[:, None] - py[None]) ** 2
    return np.bincount(np.argmin(d2, 1), weights=pop, minlength=len(px))


def cap_weights(w, cap=0.5):
    w = w / w.sum()
    for _ in range(50):
        over = w > cap + 1e-12
        if not over.any():
            break
        excess = (w[over] - cap).sum()
        w[over] = cap
        free = ~over & (w < cap)
        if not free.any():
            break
        w[free] += excess * w[free] / w[free].sum()
    return w / w.sum()


def _draw_truth(cs, rng, terc, elig):
    sx, sy = cs['sx'], cs['sy']
    chosen = []
    for tq in (0, 1, 2):
        far = [i for i in elig if all((sx[i] - sx[j]) ** 2 + (sy[i] - sy[j]) ** 2 >= 4.0 for j in chosen)]
        cand = [i for i in far if terc[i] == tq] or far
        if not cand:
            return None
        chosen.append(int(rng.choice(cand)))
    return chosen


def make_partitions(cs, rng, k_try=(8, 5, 3, 1), m_T=3, attempts=200):
    sx, sy, n = cs['sx'], cs['sy'], cs['n']
    cellpop = _voronoi_pop(sx, sy, cs['gx'], cs['gy'], cs['pop'])
    elig = [i for i in range(n) if not cs['traffic'][i]]
    if len(elig) < m_T:
        return None
    q = np.quantile(cellpop[elig], [1 / 3, 2 / 3])
    terc = np.digitize(cellpop, q)
    for kc in k_try:
        parts = []
        for _ in range(attempts):
            tr = _draw_truth(cs, rng, terc, elig)
            if tr is None:
                continue
            d2 = (sx[:, None] - sx[tr][None]) ** 2 + (sy[:, None] - sy[tr][None]) ** 2
            pool = [i for i in range(n) if i not in tr and (d2[i] > 4.0).all()]
            if len(pool) >= kc + 1:
                w = cap_weights(_voronoi_pop(sx[tr], sy[tr], cs['gx'], cs['gy'], cs['pop']))
                parts.append(dict(truth=tr, pool=pool, w=w))
                if len(parts) == R_PART:
                    return kc, parts
    return None


def make_subsets(pool, k, rng, perms):
    n = len(pool)
    if math.comb(n, k) <= N_ORDER:
        return [tuple(pool[i] for i in c) for c in itertools.combinations(range(n), k)]
    return [tuple(int(x) for x in p[:k]) for p in perms]


def operator_first(cs, pool):
    cx = (cs['pop'] * cs['gx']).sum(); cy = (cs['pop'] * cs['gy']).sum()
    cand = [i for i in pool if not cs['traffic'][i]] or list(pool)
    return min(cand, key=lambda i: (cs['sx'][i] - cx) ** 2 + (cs['sy'][i] - cy) ** 2)


# ------------------------------------------------------------------------------------------------ composite
def composite(y, w, tr, month, win):
    """Anomaly composite (plan §3.3). win = boolean mask of the primary window (for m_s)."""
    yt = y[:, tr]
    n_t = yt.shape[0]
    m = np.empty_like(yt)
    for j in range(len(tr)):
        s = pd.Series(np.where(win, yt[:, j], np.nan))
        g = s.groupby(month)
        mm, cnt = g.transform('mean'), g.transform('count')
        wm = np.nanmean(np.where(win, yt[:, j], np.nan))
        m[:, j] = np.where(cnt.to_numpy() >= 10, mm.to_numpy(), wm)
    a = yt - m
    pres = np.isfinite(a)
    wp = (pres * w[None]).sum(1)
    anom = np.nansum(np.where(pres, a * w[None], 0.0), 1) / np.where(wp > 0, wp, np.nan)
    T = (m * w[None]).sum(1) + anom
    valid = wp >= 0.8 - 1e-9
    # delete-one jackknife (descriptive sigma2_T)
    mT = len(tr)
    reps = []
    for i in range(mT):
        keep = np.arange(mT) != i
        wi = w[keep] / w[keep].sum()
        pi = pres[:, keep]
        wpi = (pi * wi[None]).sum(1)
        an = np.nansum(np.where(pi, a[:, keep] * wi[None], 0.0), 1) / np.where(wpi > 0, wpi, np.nan)
        reps.append((m[:, keep] * wi[None]).sum(1) + an)
    reps = np.array(reps)
    jk = (mT - 1) / mT * ((reps - reps.mean(0)) ** 2).sum(0)
    return T, valid, jk


# ------------------------------------------------------------------------------------------------ arms
def arm_series(y, F, subsets, t_lo):
    """M_k and R_k for each subset. Returns M (n_t, S), R (n_t, S), Mvalid (n_t, S)."""
    S = len(subsets)
    n_t = y.shape[0]
    M = np.full((n_t, S), np.nan)
    for j, sub in enumerate(subsets):
        with np.errstate(all='ignore'):
            M[:, j] = np.nanmean(y[:, list(sub)], 1) if len(sub) > 1 else y[:, sub[0]]
    valid = np.isfinite(M)
    Ff = np.maximum(F, 1.0)
    lr = pd.DataFrame(np.log(np.maximum(M, 1.0)) - np.log(Ff)[:, None])
    med = lr.rolling(90, min_periods=1).median().shift(1).to_numpy()
    cnt = lr.notna().astype(float).rolling(90, min_periods=1).sum().shift(1).to_numpy()
    beta = np.where(np.isfinite(med), cnt / (cnt + 14.0) * med, 0.0)
    R = Ff[:, None] * np.exp(beta)
    Mf = np.where(valid, M, R)
    return Mf, R, valid


# ------------------------------------------------------------------------------------------------ city
def _block_weights(n_days, rng, B=B_BOOT, L=BLOCK):
    nb = int(np.ceil(n_days / L))
    starts = rng.integers(0, n_days - L + 1, (B, nb))
    W = np.zeros((B, n_days))
    for b in range(B):
        idx = (starts[b][:, None] + np.arange(L)[None]).ravel()[:n_days]
        W[b] += np.bincount(idx, minlength=n_days)
    return W


def run_city(sc: Scenario, cs: dict, parts: list, kc: int, rng: np.random.Generator, n_days: int,
             prior: int, burn: int, bootstrap=True, want_draws=True, unconstrained=None):
    """Score one realisation of length prior + burn + n_days with the city's frozen partitions/orderings.

    Returns dict of per-partition daily quantity arrays reduced to (estimates, bootstrap variances, partition
    variances) for every quantity listed in `out`.
    """
    n_t = prior + burn + n_days
    ser = simulate_series(sc, cs, n_t, rng)
    y, F, Ypw, vent = ser['y'], ser['F'], ser['Ypw'], ser['vent']
    sc0 = prior + burn
    scored = np.zeros(n_t, bool); scored[sc0:] = True
    win = np.zeros(n_t, bool); win[prior:] = True
    month = (np.arange(n_t) // 30.44).astype(int)
    # ventilation strata (VIa = vent - city x month median), terciles over scored days
    via = vent - pd.Series(vent).groupby(month % 12).transform('median').to_numpy()
    q = np.quantile(via[scored], [1 / 3, 2 / 3])
    low = scored & (via <= q[0]); high = scored & (via > q[1])
    ks = [k for k in K_GRID if k <= kc]
    D = n_days
    sl = slice(sc0, n_t)
    names = []           # quantity names; each quantity is a daily series per partition (summed then / count)
    Qs = []              # list over partitions of (D, nQ)
    masks = []           # per partition valid scored-day mask (D,)
    extra = dict(sigT=[], draws_med={k: [] for k in ks})
    for r, p in enumerate(parts):
        T, valid, jk = composite(y, p['w'], p['truth'], month, win)
        v = valid[sl]
        cols = {}
        eF = F - T
        cols['F2'] = eF ** 2
        cols['F2true'] = (F - Ypw) ** 2
        cols['F2_low'] = eF ** 2 * low; cols['F2_high'] = eF ** 2 * high
        extra['sigT'].append(np.nanmean(jk[sl][v]))
        for k in ks:
            subs = p['subsets'][k]
            Mf, R, _ = arm_series(y, F, subs, sc0)
            eM = Mf - T[:, None]; eR = R - T[:, None]
            cols[f'M2_{k}'] = (eM ** 2).mean(1)
            cols[f'R2_{k}'] = (eR ** 2).mean(1)
            cols[f'MR_{k}'] = (eM * eR).mean(1)
            cols[f'M2true_{k}'] = ((Mf - Ypw[:, None]) ** 2).mean(1)
            if k == 1:
                for nm, ind in (('low', low), ('high', high)):
                    cols[f'M2_1_{nm}'] = cols['M2_1'] * ind
                    cols[f'R2_1_{nm}'] = cols['R2_1'] * ind
                    cols[f'MR_1_{nm}'] = cols['MR_1'] * ind
                # operator first station
                j = [i for i, s in enumerate(subs) if s[0] == p['op']][0]
                cols['M2_op'] = eM[:, j] ** 2; cols['R2_op'] = eR[:, j] ** 2; cols['MR_op'] = eM[:, j] * eR[:, j]
            if want_draws:   # median over draws of per-draw log ratio (sensitivity estimand)
                mse_d = np.nanmean(np.where(v[:, None], (eM ** 2)[sl], np.nan), 0)
                extra['draws_med'][k].append(np.log(mse_d / np.nanmean(eF[sl][v] ** 2)))
        if not names:
            names = list(cols)
        Qs.append(np.column_stack([np.where(v, cols[nm][sl], 0.0) for nm in names]))
        masks.append(v.astype(float))
    Q = np.stack(Qs)            # (R, D, nQ)
    Vm = np.stack(masks)        # (R, D)
    lowm = low[sl].astype(float); highm = high[sl].astype(float)
    # counts per partition: all, low, high
    def reduce(W):
        num = np.einsum('bd,rdq->brq', W, Q)
        den = np.einsum('bd,rd->br', W, Vm)
        denl = np.einsum('bd,rd->br', W, Vm * lowm[None])
        denh = np.einsum('bd,rd->br', W, Vm * highm[None])
        return num, den, denl, denh
    full = reduce(np.ones((1, D)))
    boot = reduce(_block_weights(D, rng, L=BLOCK)) if bootstrap else None
    idx = {nm: i for i, nm in enumerate(names)}

    def mse(red, nm, stratum=None):
        num, den, denl, denh = red
        d = {None: den, 'low': denl, 'high': denh}[stratum]
        return num[:, :, idx[nm]] / d              # (b, R)

    def theta_fns():
        """Dictionary of quantity -> function(red) giving (b, R) per-partition MSE pairs (num, den)."""
        fns = {}
        def X(red, k, lam, suf=''):
            return (lam ** 2 * mse(red, f'M2_{k}{suf}', None if not suf else suf[1:])
                    + 2 * lam * (1 - lam) * mse(red, f'MR_{k}{suf}', None if not suf else suf[1:])
                    + (1 - lam) ** 2 * mse(red, f'R2_{k}{suf}', None if not suf else suf[1:]))
        for k in ks:
            fns[f'th_M_{k}'] = (lambda red, k=k: (mse(red, f'M2_{k}'), mse(red, 'F2')))
            fns[f'th_R_{k}'] = (lambda red, k=k: (mse(red, f'R2_{k}'), mse(red, 'F2')))
            fns[f'thtrue_M_{k}'] = (lambda red, k=k: (mse(red, f'M2true_{k}'), mse(red, 'F2true')))
            for lam in LAMBDAS:
                fns[f'th_X_{k}_{lam:.1f}'] = (lambda red, k=k, lam=lam: (X(red, k, lam), mse(red, 'F2')))
        for lam in LAMBDAS:
            fns[f'xm_1_{lam:.1f}'] = (lambda red, lam=lam: (X(red, 1, lam), mse(red, 'M2_1')))
            fns[f'hl_X_{lam:.1f}'] = ('ratio2', lambda red, lam=lam: (X(red, 1, lam, '_low'), mse(red, 'F2_low', 'low'),
                                                                      X(red, 1, lam, '_high'), mse(red, 'F2_high', 'high')))
            fns[f'op_X_{lam:.1f}'] = ('ratio2', lambda red, lam=lam: (
                lam ** 2 * mse(red, 'M2_op') + 2 * lam * (1 - lam) * mse(red, 'MR_op') + (1 - lam) ** 2 * mse(red, 'R2_op'),
                mse(red, 'F2'), X(red, 1, lam), mse(red, 'F2')))
            if 3 in ks:
                fns[f'st13_X_{lam:.1f}'] = ('ratio2', lambda red, lam=lam: (X(red, 3, lam), mse(red, 'F2'),
                                                                            X(red, 1, lam), mse(red, 'F2')))
        fns['hl_M'] = ('ratio2', lambda red: (mse(red, 'M2_1_low', 'low'), mse(red, 'F2_low', 'low'),
                                              mse(red, 'M2_1_high', 'high'), mse(red, 'F2_high', 'high')))
        fns['op_M'] = ('ratio2', lambda red: (mse(red, 'M2_op'), mse(red, 'F2'), mse(red, 'M2_1'), mse(red, 'F2')))
        if 3 in ks:
            fns['st13_M'] = ('ratio2', lambda red: (mse(red, 'M2_3'), mse(red, 'F2'), mse(red, 'M2_1'), mse(red, 'F2')))
        return fns

    out = {}
    for nm, fn in theta_fns().items():
        two = isinstance(fn, tuple)
        f = fn[1] if two else fn

        def val(red):
            parts_ = f(red)
            if two:
                a, b, c, d = parts_
                tot = np.log(a.mean(1) / b.mean(1)) - np.log(c.mean(1) / d.mean(1))
                per = np.log(a / b) - np.log(c / d)
            else:
                a, b = parts_
                tot = np.log(a.mean(1) / b.mean(1))
                per = np.log(a / b)
            return tot, per
        est, per = val(full)
        out[nm] = est[0]
        out[nm + '__vp'] = np.var(per[0], ddof=1) / len(parts)
        if boot is not None:
            bt, _ = val(boot)
            out[nm + '__vb'] = np.var(bt, ddof=1)
    # truth noise and corrected theta* (M arm)
    sig = float(np.mean(extra['sigT']))
    mseF = mse(full, 'F2')[0].mean()
    out['sigT'] = sig; out['sigT_share'] = sig / mseF
    for k in ks:
        mk = mse(full, f'M2_{k}')[0].mean()
        out[f'ths_M_{k}'] = np.log((mk - sig) / (mseF - sig)) if (mk > sig and mseF > sig) else np.nan
        if want_draws:
            out[f'med_M_{k}'] = float(np.median(np.concatenate(extra['draws_med'][k])))
    out['mseF'] = mseF
    out['ndays_valid'] = float(Vm.sum(1).mean())
    return out


def prepare_city(cs, rng, k_try=(8, 5, 3, 1)):
    pr = make_partitions(cs, rng, k_try=k_try)
    if pr is None:
        return None
    kc, parts = pr
    for p in parts:
        p['seed'] = int(rng.integers(2 ** 31))
        prng = np.random.default_rng(p['seed'])
        perms = [prng.permutation(p['pool']) for _ in range(N_ORDER)]
        p['subsets'] = {k: make_subsets(p['pool'], k, prng, perms) for k in K_GRID if k <= kc}
        p['op'] = operator_first(cs, p['pool'])
    return kc, parts
