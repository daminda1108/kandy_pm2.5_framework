"""Fix check F2: day-bootstrap block length. Re-scores bank cities with the SAME in-window series (same seeds) and
14/30/60-day moving blocks, and compares var(theta_hat - oracle) with the bootstrap variance (oracle noise allowed for).

    python fix_bootstrap.py [n_networks]
"""
from __future__ import annotations

import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import core_city  # noqa: E402
from build_bank import SCENARIOS, OUT  # noqa: E402
from core_world import make_network, make_city_structure  # noqa: E402

QS = ['th_M_1', 'th_M_3', 'th_X_1_0.8', 'xm_1_0.8', 'st13_M', 'st13_X_0.8', 'hl_M', 'op_M']


def one(nid):
    sc = SCENARIOS['base']
    rng = np.random.default_rng([sc.seed, nid])
    net = make_network(sc, rng)
    rows = []
    for cid in range(int(rng.integers(1, 7))):
        crng = np.random.default_rng([sc.seed, nid, cid])
        cs = make_city_structure(sc, net, crng)
        pr = core_city.prepare_city(cs, crng)
        if pr is None:
            continue
        kc, parts = pr
        row = dict(net=nid, city=f'{nid}_{cid}')
        for L in (14, 30, 60):
            core_city.BLOCK = L
            e = core_city.run_city(sc, cs, parts, kc, np.random.default_rng([sc.seed, nid, cid, 1]), sc.n_days,
                                   sc.prior_days, sc.burn, want_draws=False)
            for q in QS:
                if q in e:
                    row[f'{q}'] = e[q]; row[f'{q}__vb{L}'] = e[q + '__vb']; row[f'{q}__vp'] = e[q + '__vp']
        rows.append(row)
    return rows


if __name__ == '__main__':
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 60
    with Pool(4) as p:
        res = [r for rr in p.map(one, range(n)) for r in rr]
    df = pd.DataFrame(res)
    bank = pd.read_parquet(OUT / 'bank_base.parquet').set_index('city')
    infl = 1 + 1015 / 3000
    out = []
    for q in QS:
        if q not in df:
            continue
        d = df[np.isfinite(df[q])]
        orc = bank.loc[d.city, 'or__' + q].to_numpy()
        diff = d[q].to_numpy() - orc
        for L in (14, 30, 60):
            vb = d[f'{q}__vb{L}'].to_numpy()
            z = diff / np.sqrt(vb * infl)
            out.append(dict(q=q, block=L, n=len(d), var_ratio=diff.var(ddof=1) / (vb.mean() * infl),
                            cover90=float((np.abs(z) <= 1.645).mean())))
        vt = d[f'{q}__vb14'].to_numpy() + d[f'{q}__vp'].to_numpy()
        out.append(dict(q=q, block='14+part', n=len(d), var_ratio=diff.var(ddof=1) / (vt.mean() + d[f'{q}__vb14'].mean() / (infl - 1) * 0 + d[f'{q}__vb14'].mean() * (infl - 1)),
                        cover90=float((np.abs(diff) <= 1.645 * np.sqrt(vt + d[f'{q}__vb14'] * (infl - 1))).mean())))
    r = pd.DataFrame(out)
    r.to_csv(OUT / 'fix_bootstrap.csv', index=False)
    print(r.round(3).to_markdown(index=False))
