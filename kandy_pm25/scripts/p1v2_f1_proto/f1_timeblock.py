"""f1_timeblock.py -- EXPLORATORY: how much of in-window F1 skill is same-date regional information?

For each target network and each calendar quarter Q of scored days, F1 (frozen hyper-parameters, 1 seed) is
trained on the usual LONO + 300 km set MINUS every training row dated within Q +/- 14 days. The model therefore
cannot see any other city's label on (or near) the scored dates -- the information state of the 2027 prospective
F1. Compared with the standard F1 (R300, same seed) on the same rows. Old spent frames; never a finding.

Usage: python f1_timeblock.py --built built.parquet   (env P1V2_OUT sets the output directory)
Out:   timeblock_preds.parquet
"""
import argparse
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from f1_proto import CAL_F, CAMS_F, FIRE_F, MET_F, OUT, SEED0, STAT_F, Design, fit_lgb  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--built", required=True)
    ap.add_argument("--buffer", type=int, default=14)
    ap.add_argument("--shard", default="0/1")
    a = ap.parse_args()
    i, k = map(int, a.shard.split("/"))
    q = pd.read_parquet(a.built)
    feats = CAMS_F + MET_F + FIRE_F + CAL_F + STAT_F
    Dz = Design(q)
    q["Q"] = pd.to_datetime(q.date).dt.to_period("Q")
    outs = []
    nets = [n for j, n in enumerate(sorted(q.network.unique())) if j % k == i]
    for n in nets:
        t0 = time.time()
        te = q[q.network == n]
        tr = q[q.city.isin(Dz.train_cities(n, 300))]
        base = fit_lgb(tr, te, feats, SEED0)[0]
        tb = np.full(len(te), np.nan)
        for Qp in sorted(te.Q.unique()):
            lo = Qp.start_time - pd.Timedelta(days=a.buffer)
            hi = Qp.end_time + pd.Timedelta(days=a.buffer)
            trq = tr[(tr.date < lo) | (tr.date > hi)]
            m = (te.Q == Qp).to_numpy()
            tb[m] = fit_lgb(trq, te[m], feats, SEED0)[0]
        outs.append(pd.DataFrame({"city": te.city.values, "date": te.date.values, "obs": te.pm25_city.values,
                                  "F0": te.cams.values, "F1_base1": base, "F1_TB": tb, "network": n,
                                  "region": te.region.values}))
        print(f"{n:<6} {time.time() - t0:6.1f}s", flush=True)
    P = pd.concat(outs, ignore_index=True)
    P.to_parquet(Path(OUT) / f"timeblock_preds_shard{i}.parquet", index=False)


if __name__ == "__main__":
    main()
