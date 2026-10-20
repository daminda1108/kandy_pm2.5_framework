"""kandy_cea_interval_by_level.py -- held-out coverage of the delivered 90 % interval at the CEA station, split by how
polluted the hour was (2026-10-20, improvement plan item G1). EXPLORATORY, post hoc; complements
kandy_cea_interval_check.py (which splits by hour band and season) and reuses its loaders and scorer unchanged.

Bins are quintiles of the OBSERVED hourly value on the held-out hours (2021-07 ->), so they condition on the outcome:
a diagnostic of where the interval fails (episodes vs clean hours), never a coverage claim on its own.
Out: data/processed/decomp/kandy_cea_interval_by_level.json
"""
from __future__ import annotations

import json
import os

import pandas as pd

import kandy_cea_interval_check as ic


def main():
    h = pd.read_csv(ic.CEA / "kandy_aqms_hourly.csv", parse_dates=["t_local"]).dropna(subset=["pm2_5"])
    h = h[(h.pm2_5 > 0) & (h.pm2_5 < 500)]
    obs = h.groupby(h.t_local.dt.floor("h")).pm2_5.mean().rename("obs")
    j = ic.cell(range(2019, 2024), "").join(obs, how="inner").dropna()
    j = j[j.index >= ic.CAL_END]
    q = pd.qcut(j.obs, 5, labels=[f"Q{i}" for i in range(1, 6)])
    edges = j.obs.quantile([0, .2, .4, .6, .8, 1]).round(1).tolist()
    out = {"held_out_hours": int(len(j)), "quintile_edges_obs": edges,
           "all": ic.score(j), "by_obs_quintile": {k: ic.score(g) for k, g in j.groupby(q, observed=True)},
           "obs_above_35": ic.score(j[j.obs > 35])}
    p = ic.DEC / "kandy_cea_interval_by_level.json"
    tmp = p.with_suffix(".tmp.json"); tmp.write_text(json.dumps(out, indent=1), encoding="utf-8"); os.replace(tmp, p)
    print("edges", edges)
    for k, s in [("all", out["all"])] + list(out["by_obs_quintile"].items()) + [(">35", out["obs_above_35"])]:
        if s:
            print(f"{k:4s} n {s['n']:5d} cov {s['coverage']:.3f} below {s['below']:.3f} above {s['above']:.3f}")


if __name__ == "__main__":
    main()
