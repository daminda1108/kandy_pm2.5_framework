"""Replicate the confirmatory analyses of plan v2 on a synthetic bank, with known (oracle) truth.

    python analyse_bank.py <bank> [n_rep]

Per replicate (Branch A layout): draw M_C confirmation networks and M_D = max(8, round(2/3 M_C)) disjoint discovery
networks from the bank (network = cluster of 1-6 cities). On D: lambda_1 (grid, network-weighted MSE ratio), primary
arm (X if the upper 90 % cluster-t bound of theta(X1 vs M1) < 0, else M), H3's PI. On Cn: H1 gate, H2, H3, H4, H-M1,
H5 with the engine of core_meta (p = max(REML-t, CR2)). Type-I error uses the oracle shift: every y_i is shifted so
that the bank's network-weighted ORACLE mean sits exactly on the null (the engine is location-equivariant, so this is
the test's behaviour at the least-favourable point of a world with these variance structures). Power uses either the
world's own effect (unshifted) or a planning alternative (oracle mean placed on it).
Writes data/processed/p1v2_sim/rep_<bank>.parquet and prints summary tables.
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
LAMS = [f'{x:.1f}' for x in np.linspace(0, 1, 11)]
L09 = np.log(0.9)
BANK = None


def netmean(df, col):
    return df.groupby('net')[col].mean().mean()


VMODE = 'own'   # 'own' = plan (each city's own V_c); 'const' = proposed fix F3 (V_c replaced by the test's mean V)


def var_of(df, col):
    v = (df[col + '__vb'] + df[col + '__vp']).to_numpy()
    if VMODE == 'const':
        return np.full(len(v), np.nanmean(v))
    return v


def oracle_means(bank):
    """Network-weighted oracle means of every quantity used in a test (the population truth of the bank)."""
    o = {}
    import os
    if os.environ.get('P1V2_SELF') == '1':   # centre on the bank mean of the ESTIMATES (size of the test for the
        bank = bank.copy()                   # estimator's own mean; used when the oracle is unstable: heavy tails)
        for c in [c for c in bank.columns if c.startswith('or__')]:
            if c[4:] in bank:
                bank[c] = bank[c[4:]]
    for c in [c for c in bank.columns if c.startswith('or__')]:
        q = c[4:]
        sub = bank[np.isfinite(bank[c])]
        if len(sub):
            o[q] = netmean(sub, c)
    return o


def pick_lambda(D):
    best, bl = np.inf, '1.0'
    for l in LAMS:
        val = D.assign(r=np.exp(D[f'th_X_1_{l}'])).groupby('net').r.mean().mean()
        if val < best:
            best, bl = val, l
    return bl


def cluster_t_upper(D, col, q=0.90):
    m = D.groupby('net')[col].mean().to_numpy()
    if len(m) < 2:
        return np.inf
    return m.mean() + stats.t.ppf(q, len(m) - 1) * m.std(ddof=1) / np.sqrt(len(m))


def test(df, col, shift, alternative, margin=0.0, rng=None):
    y = df[col].to_numpy() - shift
    v = var_of(df, col)
    ok = np.isfinite(y) & np.isfinite(v)
    if ok.sum() < 4 or df[ok].net.nunique() < 3:
        return dict(p=np.nan, p_reml=np.nan, p_cr2=np.nan, est=np.nan, cwb=False, df_cr2=np.nan)
    return cm.engine_test(y[ok], v[ok], df.net.to_numpy()[ok], alternative=alternative, margin=margin, rng=rng)


def one_rep(args):
    seed, M_C, mode, alt = args
    bank, orc = BANK
    rng = np.random.default_rng(seed)
    nets = bank.net.unique()
    M_D = max(8, int(round(2 / 3 * M_C)))
    pick = rng.choice(nets, M_C + M_D, replace=False)
    D = bank[bank.net.isin(pick[M_C:])]
    C = bank[bank.net.isin(pick[:M_C])]
    lam = pick_lambda(D)
    arm = 'X' if cluster_t_upper(D, f'xm_1_{lam}') < 0 else 'M'
    a1 = f'th_X_1_{lam}' if arm == 'X' else 'th_M_1'
    a13 = f'st13_X_{lam}' if arm == 'X' else 'st13_M'
    ahl = f'hl_X_{lam}' if arm == 'X' else 'hl_M'
    aop = f'op_X_{lam}' if arm == 'X' else 'op_M'
    axm = f'xm_1_{lam}'
    out = dict(seed=seed, M_C=M_C, mode=mode, lam=float(lam), arm=arm)
    # shifts: 'null' -> oracle mean on the null; 'world' -> none; dict alt -> oracle mean on the alternative value
    def sh(q, null_value):
        if mode == 'world' or (mode == 'mixed' and q == a1):
            return 0.0
        target = null_value if mode == 'null' else alt.get(q.split('_')[0], null_value)
        return orc[q] - target
    P1 = C; P3 = C[C.k_city >= 3]
    r1 = test(P1, a1, sh(a1, 0.0), 'less', rng=rng)
    r2 = test(P1, axm, sh(axm, 0.0), 'less', rng=rng)
    r4 = test(P3, a13, sh(a13, L09), 'less', margin=L09, rng=rng) if P3.net.nunique() >= 3 else dict(p=np.nan)
    rm = test(P1, ahl, sh(ahl, 0.0), 'two-sided', rng=rng)
    r5 = test(P1, aop, sh(aop, 0.0), 'two-sided', rng=rng)
    for nm, r in (('H1', r1), ('H2', r2), ('H4', r4), ('HM1', rm), ('H5', r5)):
        for k in ('p', 'p_reml', 'p_cr2', 'est', 'cwb', 'df_cr2'):
            out[f'{nm}_{k}'] = r.get(k, np.nan)
    out['P3_nets'] = P3.net.nunique()
    # H3: PI built on D's theta(1) of the primary arm, scored on Cn
    yD = D[a1].to_numpy(); vD = var_of(D, a1)
    fitD = cm.reml_fit(yD, vD, D.net.to_numpy())
    h3 = cm.h3_test(fitD, C[a1].to_numpy(), var_of(C, a1), C.net.to_numpy(), rng=rng)
    out.update(H3_cov=h3['cov'], H3_p_pct=h3['p_pct'], H3_p_shift=h3['p_shift'], H3_band=h3['in_band'])
    return out


def init(bank, orc, vmode='own'):
    global BANK, VMODE
    BANK = (bank, orc)
    VMODE = vmode


def run(bank_name, n_rep=600, Ms=(8, 12, 16, 20, 28), modes=('null', 'world'), vmode='own'):
    bank = pd.read_parquet(OUT / f'bank_{bank_name}.parquet')
    orc = oracle_means(bank)
    jobs = []
    for M in Ms:
        if 2 * M > bank.net.nunique():
            continue
        for mode in modes:
            alt = {}
            if isinstance(mode, tuple):
                mode, alt = mode[0], dict(mode[1])
            for i in range(n_rep):
                jobs.append((zlib.crc32(repr((bank_name, M, mode, sorted(alt.items()), i)).encode()), M, mode if not alt else 'alt',
                             alt))
    with Pool(4, initializer=init, initargs=(bank, orc, vmode)) as pool:
        res = pool.map(one_rep, jobs, chunksize=8)
    rep = pd.DataFrame(res)
    rep['alt'] = [str(j[3]) for j in jobs]
    return rep, orc


if __name__ == '__main__':
    name = sys.argv[1]
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 600
    modes = ['null', 'world', 'mixed',
             ('alt', {'st13': float(np.log(0.87))}), ('alt', {'st13': float(np.log(0.81))}),
             ('alt', {'st13': float(np.log(0.70))}), ('alt', {'hl': 0.10}), ('alt', {'hl': 0.15})]
    tag = sys.argv[3] if len(sys.argv) > 3 else 'full'
    vmode = sys.argv[4] if len(sys.argv) > 4 else 'own'
    if tag == 'short':
        modes = ['null', 'world', 'mixed']
    elif tag == 'null':
        modes = ['null', 'mixed']
    if tag == 'hm1alt':
        modes = ['world', ('alt', {'hl': 0.10}), ('alt', {'hl': 0.15}), ('alt', {'st13': float(np.log(0.81))})]
    import os
    Ms = tuple(int(x) for x in os.environ.get('P1V2_MS', '8,12,16,20,28').split(','))
    rep, orc = run(name, n, Ms=Ms, modes=modes, vmode=vmode)
    suffix = '' if (tag == 'full' and vmode == 'own') else f'_{tag}_{vmode}'
    rep.to_parquet(OUT / f'rep_{name}{suffix}.parquet')
    print(rep.groupby(['mode', 'M_C'])[['H1_p', 'H2_p', 'H4_p', 'HM1_p', 'H5_p']].apply(lambda g: (g < 0.05).mean()))
