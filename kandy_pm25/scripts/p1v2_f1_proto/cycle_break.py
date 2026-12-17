"""cycle_break.py -- EXPLORATORY: does the CAMS NRT level relative to ground PM2.5 step at the cycle changes?

Per city, median log(obs/CAMS) in the D days before vs after the switch date, minus the same statistic at a
placebo date one year later/earlier (removes the seasonal drift of the ratio). Old spent frames only.
"""
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parents[2] / "data" / "processed" / "modular" / "p1v2_f1_proto_exploratory"


def step(q, t, d=45):
    t = pd.Timestamp(t)
    rows = []
    for c, g in q.groupby("city"):
        b = g[(g.date >= t - pd.Timedelta(days=d)) & (g.date < t)]
        a = g[(g.date >= t) & (g.date < t + pd.Timedelta(days=d))]
        if len(b) >= 20 and len(a) >= 20:
            rows.append(dict(city=c, region=g.region.iloc[0],
                             step=np.median(np.log(a.pm25_city / a.cams)) - np.median(np.log(b.pm25_city / b.cams))))
    return pd.DataFrame(rows)


def main():
    import sys
    sys.path.insert(0, str(Path(__file__).parent))
    from f1_proto import REGION
    q = pd.read_parquet(OUT / "frame.parquet")
    q = q[(q.pm25_city > 0) & (q.pm25_city <= 500) & (q.cams_pm25 > 0)].rename(columns={"cams_pm25": "cams"})
    q["region"] = q.network.map(REGION)
    res = []
    for lab, t, plc in (("49R1", "2024-11-12", "2025-11-12"), ("50R1", "2026-05-12", "2025-05-12")):
        s, p = step(q, t), step(q, plc)
        m = s.merge(p, on=["city", "region"], suffixes=("", "_plc"))
        m["net"] = m.step - m.step_plc
        rng = np.random.default_rng(20261217)
        boot = [np.median(rng.choice(m.net, len(m))) for _ in range(2000)]
        res.append(dict(cycle=lab, n_cities=len(m), median_step=float(m.step.median()),
                        median_placebo=float(m.step_plc.median()), median_net=float(m.net.median()),
                        ci=(float(np.quantile(boot, .025)), float(np.quantile(boot, .975))),
                        by_region=m.groupby("region").net.median().round(3).to_dict()))
    for r in res:
        print(r)
    pd.DataFrame(res).to_json(OUT / "cycle_break.json", orient="records", indent=1)


if __name__ == "__main__":
    main()
