"""Stage-1 diagnostics on a bank: calibration to planning values, bias of theta vs oracle, V_c calibration,
construction artefacts (truth-noise slope, noise correction, panel membership, balanced vs unbalanced, mean-then-log),
and the bias of the pooled saturating-curve parameters.

    python diag_bank.py <bank> [n_curve_rep]

Writes data/processed/p1v2_sim/diag_<bank>.json and prints tables (markdown-ready).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import core_meta as cm  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / 'data' / 'processed' / 'p1v2_sim'
DAYS, ODAYS = 1015, 3000


def nm(df, col):
    d = df[np.isfinite(df[col])]
    return d.groupby('net')[col].mean().mean()


def main(name, n_curve=300):
    b = pd.read_parquet(OUT / f'bank_{name}.parquet')
    res = {}
    print(f'## bank {name}: {b.net.nunique()} networks, {len(b)} cities; k_city {b.k_city.value_counts().sort_index().to_dict()}')
    # ---- calibration
    v1 = b['th_M_1__vb'] + b['th_M_1__vp']
    fit = cm.reml_fit(b['th_M_1'].to_numpy(), v1.to_numpy(), b.net.to_numpy())
    cal = dict(theta_M1_median=b['th_M_1'].median(), theta_M1_p10=b['th_M_1'].quantile(.1),
               theta_M1_p90=b['th_M_1'].quantile(.9), tau_net=np.sqrt(fit['tn2']), tau_city=np.sqrt(fit['tc2']),
               median_V=v1.median(), median_vb=b['th_M_1__vb'].median(), median_vp=b['th_M_1__vp'].median(),
               sigT_share_median=b['sigT_share'].median(), sigT_share_p90=b['sigT_share'].quantile(.9),
               share_sigT_gt_half=(b['sigT_share'] > 0.5).mean(),
               st13_M_median=b['st13_M'].median() if 'st13_M' in b else np.nan,
               xm_05_median=b['xm_1_0.5'].median(), hl_M_median=b['hl_M'].median(), op_M_median=b['op_M'].median())
    res['calibration'] = cal
    print('calibration', {k: round(float(v), 3) for k, v in cal.items()})
    # ---- bias and V calibration
    qs = ['th_M_1', 'th_M_2', 'th_M_3', 'th_M_5', 'th_M_8', 'th_R_1', 'th_X_1_0.5', 'xm_1_0.5', 'st13_M',
          'st13_X_0.5', 'hl_M', 'op_M']
    rows = []
    infl = 1 + DAYS / ODAYS
    for q in qs:
        if q not in b or 'or__' + q not in b:
            continue
        d = b[np.isfinite(b[q]) & np.isfinite(b['or__' + q])]
        diff = d[q] - d['or__' + q]
        z = diff / np.sqrt(d[q + '__vb'] * infl)
        se_mean = diff.std(ddof=1) / np.sqrt(len(d))
        rows.append(dict(q=q, n=len(d), bias=diff.mean(), bias_se=se_mean, med_sd=np.sqrt(d[q + '__vb']).median(),
                         var_ratio=diff.var(ddof=1) / (d[q + '__vb'].mean() * infl),
                         cover90=(np.abs(z) <= 1.645).mean(), vp_over_vb=(d[q + '__vp'] / d[q + '__vb']).median()))
    bias = pd.DataFrame(rows)
    res['bias'] = bias.to_dict('records')
    print(bias.round(4).to_markdown(index=False))
    # ---- estimand comparison: mean-then-log vs median over draws (oracle)
    est = []
    for k in (1, 2, 3, 5, 8):
        c1, c2 = f'or__th_M_{k}', f'or__med_M_{k}'
        if c1 in b and c2 in b:
            d = b[np.isfinite(b[c1]) & np.isfinite(b[c2])]
            est.append(dict(k=k, n=len(d), mean_then_log=nm(d, c1), median_draws=nm(d, c2), diff=nm(d, c2) - nm(d, c1)))
    res['estimands'] = est
    print(pd.DataFrame(est).round(3).to_markdown(index=False))
    # ---- curve artefacts on P8 cities (oracle): composite raw vs true field vs corrected
    p8 = b[b.k_city == 8]
    curves = []
    for k in (2, 3, 5, 8):
        r = {'k': k}
        for lab, pre in (('raw_composite', 'or__th_M_'), ('true_field', 'or__thtrue_M_'), ('corrected', 'or__ths_M_')):
            r[lab] = nm(p8.assign(_d=p8[pre + str(k)] - p8[pre + '1']), '_d')
        # corrected with sigma2_T over-estimated 1.5x
        mk = p8['or__mseF'] * np.exp(p8[f'or__th_M_{k}']); m1 = p8['or__mseF'] * np.exp(p8['or__th_M_1'])
        s = 1.5 * p8['or__sigT']
        with np.errstate(all='ignore'):
            d15 = np.log((mk - s) / (m1 - s))
        r['corrected_sig1.5'] = nm(p8.assign(_d=d15), '_d')
        r['n_p8'] = len(p8)
        curves.append(r)
    res['curve_artefacts'] = curves
    print(pd.DataFrame(curves).round(3).to_markdown(index=False))
    # ---- balanced vs unbalanced per-k means (oracle) and P1 vs P3 selection check
    bal, unb = {}, {}
    P3 = b[b.k_city >= 3]
    for k in (1, 2, 3):
        bal[k] = nm(P3, f'or__th_M_{k}')
        unb[k] = nm(b[b.k_city >= k], f'or__th_M_{k}')
    res['balanced'] = dict(balanced=bal, unbalanced=unb)
    print('balanced P3 oracle', {k: round(v, 3) for k, v in bal.items()}, 'unbalanced', {k: round(v, 3) for k, v in unb.items()})
    sel = dict(theta1_P3=nm(P3, 'or__th_M_1'), theta1_notP3=nm(b[b.k_city < 3], 'or__th_M_1'))
    if 'orunc__th_M_1' in b:
        d = b[np.isfinite(b['orunc__th_M_1'])]
        for kc in (3, 5, 8):
            dd = d[d.k_city == kc]
            if len(dd):
                sel[f'constrained_minus_unconstrained_kc{kc}'] = nm(dd.assign(_d=dd['or__th_M_1'] - dd['orunc__th_M_1']), '_d')
                sel[f'n_kc{kc}'] = len(dd)
                sel[f'pool_med_constrained_kc{kc}'] = dd.pool_med.median()
                sel[f'pool_med_unconstrained_kc{kc}'] = dd['orunc__pool_med'].median()
    res['selection'] = sel
    print('selection', {k: round(float(v), 3) for k, v in sel.items()})
    # ---- pooled saturating-curve bias (balanced P8 subsample of M8 networks)
    if len(p8) > 20:
        ks = [1, 2, 3, 5, 8]
        tru = cm.fit_curve(ks, [nm(p8, f'or__th_M_{k}') for k in ks], np.full(5, 0.05))
        rng = np.random.default_rng(7)
        nets = p8.net.unique()
        reps = []
        for M8 in (5, 8, 12):
            for i in range(n_curve):
                d = p8[p8.net.isin(rng.choice(nets, min(M8, len(nets)), replace=False))]
                th, se = [], []
                for k in ks:
                    f = cm.reml_fit(d[f'th_M_{k}'].to_numpy(), (d[f'th_M_{k}__vb'] + d[f'th_M_{k}__vp']).to_numpy(),
                                    d.net.to_numpy())
                    th.append(f['beta'][0]); se.append(np.sqrt(f['vcov'][0, 0]))
                c = cm.fit_curve(ks, th, se)
                c['M8'] = M8
                reps.append(c)
        reps = pd.DataFrame(reps)
        summ = reps.groupby('M8')[['theta1', 'phi', 'gamma', 'theta_inf']].agg(['median', lambda x: x.quantile(.1),
                                                                                 lambda x: x.quantile(.9)])
        res['curve_truth'] = tru
        res['curve_reps'] = {str(k): v for k, v in summ.round(4).to_dict().items()}
        res['curve_gamma_at_bound'] = reps.groupby('M8').gamma.apply(lambda x: ((x > 4.9) | (x < 0.06)).mean()).to_dict()
        res['curve_phi_lt_0.01'] = reps.groupby('M8').phi.apply(lambda x: (x < 0.01).mean()).to_dict()
        print('curve truth', {k: round(v, 3) for k, v in tru.items()})
        print(summ.round(3).to_string())
        print('gamma at bound', res['curve_gamma_at_bound'], 'phi<0.01', res['curve_phi_lt_0.01'])
    with open(OUT / f'diag_{name}.json', 'w') as f:
        json.dump(res, f, indent=1, default=float)


if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 300)
