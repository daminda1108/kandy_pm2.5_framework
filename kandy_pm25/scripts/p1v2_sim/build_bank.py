"""Build a bank of synthetic networks/cities for one scenario (seeded, reproducible, 4 processes).

    python build_bank.py <scenario> [n_networks]

Each row = one city: the in-window estimates (theta, bootstrap and partition variances) for every quantity of
core_city.run_city, the ORACLE value of the same quantity (same city, same partitions and orderings, 6,000-day
series), panel class k_city, pool sizes, and for k_city >= 3 the oracle theta(1) under UNCONSTRAINED partitions
(only |pool| >= 2 required) for the panel-membership check. Scenario 'branchB' also scores a 2027-like year
(365 scored days, 120-day R_k warm-up, F level shifted by a year effect) for the selection check.
Output: kandy_pm25/data/processed/p1v2_sim/bank_<scenario>.parquet
"""
from __future__ import annotations

import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from core_world import Scenario, make_network, make_city_structure  # noqa: E402
from core_city import prepare_city, run_city  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / 'data' / 'processed' / 'p1v2_sim'

SCENARIOS = {
    'base': Scenario('base', 101),
    'null1': Scenario('null1', 202, F_scale=0.66),
    'heavy': Scenario('heavy', 303, heavy=True),
    'branchB': Scenario('branchB', 404),
    'w0': Scenario('w0', 505, idio_scale=0.0, traffic=False, grad_scale=3.0),
    'w0b': Scenario('w0b', 606, idio_scale=0.0, traffic=False, grad_scale=0.0, shared_off=0.25),
}


def one_network(args):
    name, nid = args
    sc = SCENARIOS[name]
    rng = np.random.default_rng([sc.seed, nid])
    net = make_network(sc, rng)
    rows = []
    for cid in range(int(rng.integers(1, 7))):
        crng = np.random.default_rng([sc.seed, nid, cid])
        cs = make_city_structure(sc, net, crng)
        pr = prepare_city(cs, crng)
        if pr is None:
            continue
        kc, parts = pr
        row = dict(net=nid, city=f'{nid}_{cid}', n_sites=cs['n'], k_city=kc,
                   pool_min=min(len(p['pool']) for p in parts), pool_med=float(np.median([len(p['pool']) for p in parts])))
        est = run_city(sc, cs, parts, kc, np.random.default_rng([sc.seed, nid, cid, 1]), sc.n_days, sc.prior_days, sc.burn)
        orc = run_city(sc, cs, parts, kc, np.random.default_rng([sc.seed, nid, cid, 2]), sc.oracle_days, 0, sc.burn,
                       bootstrap=False)
        row.update(est)
        row.update({'or__' + k: v for k, v in orc.items() if '__' not in k})
        if kc >= 3:
            pr1 = prepare_city(cs, np.random.default_rng([sc.seed, nid, cid, 3]), k_try=(1,))
            if pr1 is not None:
                o1 = run_city(sc, cs, pr1[1], 1, np.random.default_rng([sc.seed, nid, cid, 4]), sc.oracle_days, 0,
                              sc.burn, bootstrap=False, want_draws=False)
                row['orunc__th_M_1'] = o1['th_M_1']
                row['orunc__th_X_1_0.5'] = o1['th_X_1_0.5']
                row['orunc__pool_med'] = float(np.median([len(p['pool']) for p in pr1[1]]))
        if name == 'branchB':
            cs27 = dict(cs)
            yr = np.random.default_rng([sc.seed, nid, 99])  # network-level year effect, shared by its cities
            cs27['F_beta'] = cs['F_beta'] + yr.normal(0, 0.10) + crng.normal(0, 0.05)
            e27 = run_city(sc, cs27, parts, kc, np.random.default_rng([sc.seed, nid, cid, 5]), 365, 120, 30,
                           want_draws=False)
            row.update({'y27__' + k: v for k, v in e27.items()})
        rows.append(row)
    return rows


def main():
    name = sys.argv[1]
    nnet = int(sys.argv[2]) if len(sys.argv) > 2 else 300
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    with Pool(4) as pool:
        res = pool.map(one_network, [(name, i) for i in range(nnet)], chunksize=2)
    df = pd.DataFrame([r for rr in res for r in rr])
    df.to_parquet(OUT / f'bank_{name}.parquet')
    print(name, 'networks', df.net.nunique(), 'cities', len(df), 'k_city counts', df.k_city.value_counts().to_dict(),
          'minutes', round((time.time() - t0) / 60, 1))


if __name__ == '__main__':
    main()
