"""Stage-2-only Monte Carlo checks that need many replicates (plan v2 §9.1 H3, §9.2 family 2 in Branch B).

    python stage2_mc.py h3          # H3 size at conditional coverage 0.65 and power when calibrated
    python stage2_mc.py selection   # Branch B: moderator selected on D in-window, tested in 2027 on all networks
    python stage2_mc.py h3fix       # proposed H3 test (network-level t on coverage, plus |cov - 0.80| band)

Variance inputs come from the base bank (REML components and the empirical V_c distribution) and, for 'selection',
from the branchB bank (in-window and 2027 estimates of the same cities: real persistence of city effects).
"""
from __future__ import annotations

import sys
import zlib
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).parent))
import core_meta as cm  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / 'data' / 'processed' / 'p1v2_sim'


def seed(*a):
    return zlib.crc32(repr(a).encode())


# ------------------------------------------------------------------------------------------------------------- H3
def h3_rep(args):
    s, M_D, M_C, infl, tn, tc, vpool, cpn_max = args
    rng = np.random.default_rng(s)

    def draw(M, f):
        nets, ys, vs = [], [], []
        for n in range(M):
            u = rng.normal(0, tn * f)
            for c in range(rng.integers(1, cpn_max + 1)):
                v = rng.choice(vpool)
                nets.append(n); vs.append(v); ys.append(-0.8 + u + rng.normal(0, tc * f) + rng.normal(0, np.sqrt(v)))
        return np.array(ys), np.array(vs), np.array(nets)
    yD, vD, nD = draw(M_D, 1.0)
    fit = cm.reml_fit(yD, vD, nD)
    yC, vC, nC = draw(M_C, infl)
    r = cm.h3_test(fit, yC, vC, nC, rng=rng)
    # conditional (population) coverage of this frozen PI on the Cn population
    mu, se2 = fit['beta'][0], fit['vcov'][0, 0]
    q = stats.t.ppf(0.9, len(fit['blocks']) - 1)
    vv = rng.choice(vpool, 4000)
    half = q * np.sqrt(se2 + fit['tn2'] + fit['tc2'] + vv)
    sd = np.sqrt((tn * infl) ** 2 + (tc * infl) ** 2 + vv)
    cond = np.mean(stats.norm.cdf((-0.8 - mu + half) / sd) - stats.norm.cdf((-0.8 - mu - half) / sd))
    # proposed fix: one-sided t-test on network-level coverage proportions (cluster-t), H0 cov <= 0.65
    nc = r['netcov']
    t = (nc.mean() - 0.65) / (nc.std(ddof=1) / np.sqrt(len(nc)) + 1e-12)
    p_t = stats.t.sf(t, len(nc) - 1)
    t70 = (nc.mean() - 0.70) / (nc.std(ddof=1) / np.sqrt(len(nc)) + 1e-12)
    p_t70 = stats.t.sf(t70, len(nc) - 1)          # F7 candidate: null placed at the band's lower edge
    return dict(M_D=M_D, M_C=M_C, infl=infl, cov=r['cov'], cond=cond, p_pct=r['p_pct'], p_shift=r['p_shift'],
                band=r['in_band'], p_t=p_t, p_t70=p_t70)


def run_h3(n=500, infls=(1.0, 1.25, 1.5, 1.75, 2.0), tag=''):
    bank = pd.read_parquet(OUT / 'bank_base.parquet')
    v = (bank['th_M_1__vb'] + bank['th_M_1__vp']).to_numpy()
    fit = cm.reml_fit(bank['th_M_1'].to_numpy(), v, bank.net.to_numpy())
    tn, tc = np.sqrt(fit['tn2']), np.sqrt(fit['tc2'])
    print('base-bank REML components for theta_M(1): tau_net', round(tn, 3), 'tau_city', round(tc, 3),
          'median V', round(np.median(v), 4))
    jobs = []
    for M_D, M_C in ((10, 10), (12, 12), (16, 16), (20, 20)):
        for infl in infls:
            jobs += [(seed('h3', M_D, M_C, infl, i), M_D, M_C, infl, tn, tc, v, 6) for i in range(n)]
    with Pool(4) as pool:
        res = pd.DataFrame(pool.map(h3_rep, jobs, chunksize=50))
    res.to_parquet(OUT / f'stage2_h3{tag}.parquet')
    return res


# ------------------------------------------------------------------------------------------------- selection
SELBANK = None


def _sel_init(b):
    global SELBANK
    SELBANK = b


def sel_rep(args):
    try:
        return _sel_rep(args)
    except (np.linalg.LinAlgError, ValueError, FloatingPointError):
        return dict(M=args[1], selected=np.nan, rej_all=np.nan, rej_cn_only=np.nan, persist_r=np.nan, failed=True)


def _sel_rep(args):
    s, M, fracD, K = args
    bank = SELBANK
    rng = np.random.default_rng(s)
    nets = rng.choice(bank.net.unique(), M, replace=False)
    B = bank[bank.net.isin(nets)].copy()
    nD = int(round(fracD * M))
    Dn = set(nets[:nD])
    X = rng.standard_normal((len(B), K))          # null city-level moderators (persistent, no true effect)
    D = B.net.isin(Dn).to_numpy()
    y_in = B['th_M_1'].to_numpy(); v_in = (B['th_M_1__vb'] + B['th_M_1__vp']).to_numpy()
    y27 = B['y27__th_M_1'].to_numpy(); v27 = (B['y27__th_M_1__vb'] + B['y27__th_M_1__vp']).to_numpy()
    net = B.net.to_numpy()
    best, bk = 0, None
    for k in range(K):
        Xk = np.column_stack([np.ones(D.sum()), X[D, k]])
        r = cm.engine_test(y_in[D], v_in[D], net[D], alternative='greater', X=Xk, coef=1, df_rule='city', rng=rng)
        # stated sign '+' for every candidate; posterior P(sign) >= 0.9 ~ one-sided p <= 0.10 under flat prior
        if r['p_reml'] <= 0.10 and abs(r['est']) > best:
            best, bk = abs(r['est']), k
    out = dict(M=M, selected=bk is not None)
    for lab, mask in (('all', np.ones(len(B), bool)), ('cn_only', ~D)):
        if bk is None or len(np.unique(net[mask])) < 3:
            out[f'rej_{lab}'] = False; continue
        Xk = np.column_stack([np.ones(mask.sum()), X[mask, bk]])
        r = cm.engine_test(y27[mask], v27[mask], net[mask], alternative='greater', X=Xk, coef=1, df_rule='city',
                           rng=rng)
        out[f'rej_{lab}'] = r['p'] < 0.05
    out['persist_r'] = np.corrcoef(y_in, y27)[0, 1]
    return out


def run_selection(n=400):
    bank = pd.read_parquet(OUT / 'bank_branchB.parquet')
    jobs = [(seed('sel', M, i), M, 0.6, 6) for M in (20, 30) for i in range(n)]
    with Pool(4, initializer=_sel_init, initargs=(bank,)) as pool:
        res = pd.DataFrame(pool.map(sel_rep, jobs, chunksize=25))
    res.to_parquet(OUT / 'stage2_selection.parquet')
    return res


if __name__ == '__main__':
    what = sys.argv[1]
    if what == 'h3fix':
        run_h3(n=600, infls=(1.0, 1.4, 1.5, 1.6), tag='_fix')
    elif what == 'h3':
        r = run_h3()
        g = r.groupby(['M_C', 'infl'])
        print(g.apply(lambda d: pd.Series(dict(cond=d.cond.mean(), cov=d['cov'].mean(),
                                                 pass_pct=((d.p_pct < 0.0167) & d.band).mean(),
                                                 pass_shift=((d.p_shift < 0.0167) & d.band).mean(),
                                                 pass_t=((d.p_t < 0.0167) & d.band).mean()))).round(3))
    elif what == 'selection':
        r = run_selection()
        r = r[r.selected.notna()].astype({'selected': bool, 'rej_all': bool, 'rej_cn_only': bool})
        print('n ok', len(r)); print(r.groupby('M')[['selected', 'rej_all', 'rej_cn_only', 'persist_r']].mean().round(3))
