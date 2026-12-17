"""Tables from rep_<bank>.parquet (type-I, FWER, power, engine diagnostics).  python summarize_reps.py <bank>"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import core_meta as cm  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / 'data' / 'processed' / 'p1v2_sim'


def rate(x, a):
    x = x[np.isfinite(x)]
    return np.mean(x < a) if len(x) else np.nan


def main(name):
    r = pd.read_parquet(OUT / f'rep_{name}.parquet')
    r = r[r['mode'] != '__none__']
    tabs = {}
    nul = r[r['mode'] == 'null']
    rows = []
    for M, g in nul.groupby('M_C'):
        row = dict(M_C=M, n=len(g))
        for h in ('H1', 'H2', 'H4', 'HM1', 'H5'):
            row[f'{h}_max'] = rate(g[f'{h}_p'], 0.05)
            row[f'{h}_reml'] = rate(g[f'{h}_p_reml'], 0.05)
            row[f'{h}_cr2'] = rate(g[f'{h}_p_cr2'], 0.05)
        row['cwb_share_H1'] = g['H1_cwb'].mean(); row['df_cr2_H1_med'] = g['H1_df_cr2'].median()
        row['P3_nets_med'] = g['P3_nets'].median()
        rows.append(row)
    tabs['typeI'] = pd.DataFrame(rows)
    # FWER of the gated family with H1 true-alternative and H2, H4 (+ H-M1) exactly null
    mix = r[r['mode'] == 'mixed']
    rows = []
    for M, g in mix.groupby('M_C'):
        f3 = f4 = 0
        for _, x in g.iterrows():
            if not (x.H1_p < 0.05):
                continue
            p3 = {k: (x[f'{k}_p'] if np.isfinite(x[f'{k}_p']) else 1.0) for k in ('H2', 'H4')}
            p3['H3'] = 1.0  # H3 is not null here; giving it p = 1 is the least favourable for the others' levels
            f3 += any(cm.holm(p3).values())
            p4 = dict(p3); p4['HM1'] = x.HM1_p if np.isfinite(x.HM1_p) else 1.0
            f4 += any(v for k, v in cm.holm(p4).items() if k != 'H3')
        rows.append(dict(M_C=M, gate_pass=(g.H1_p < 0.05).mean(), FWER_H2H4=f3 / len(g), FWER_H2H4HM1=f4 / len(g)))
    tabs['fwer'] = pd.DataFrame(rows)
    # power in the world as generated
    w = r[r['mode'] == 'world']
    rows = []
    for M, g in w.groupby('M_C'):
        rows.append(dict(M_C=M, arm_X=(g.arm == 'X').mean(), lam_med=g.lam.median(),
                         H1=rate(g.H1_p, 0.05), H2=rate(g.H2_p, 0.0167), H2_est=g.H2_est.median(),
                         H4=rate(g.H4_p, 0.0167), H4_est=g.H4_est.median(),
                         H3_cov=g.H3_cov.mean(), H3_pass_pct=((g.H3_p_pct < 0.0167) & g.H3_band).mean(),
                         H3_pass_shift=((g.H3_p_shift < 0.0167) & g.H3_band).mean(),
                         H5=rate(g.H5_p, 0.05)))
    tabs['power_world'] = pd.DataFrame(rows)
    alt = r[r['mode'] == 'alt']
    rows = []
    for (a, M), g in alt.groupby(['alt', 'M_C']):
        if 'st13' in a:
            rows.append(dict(alt=a, M_C=M, P3_nets=g.P3_nets.median(), power_0167=rate(g.H4_p, 0.0167),
                             power_05=rate(g.H4_p, 0.05)))
        else:
            rows.append(dict(alt=a, M_C=M, power_0125=rate(g.HM1_p, 0.0125), power_05=rate(g.HM1_p, 0.05)))
    tabs['power_alt'] = pd.DataFrame(rows)
    for k, t in tabs.items():
        print(f'\n### {name}: {k}\n')
        print(t.round(3).to_markdown(index=False))
        t.to_csv(OUT / f'tab_{name}_{k}.csv', index=False)


if __name__ == '__main__':
    main(sys.argv[1])
