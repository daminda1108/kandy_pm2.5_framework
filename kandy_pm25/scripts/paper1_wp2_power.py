"""WP2 (Paper 1 path to A grade): power simulation for a registered confirmation of the station-count curve.

Design simulated (registration draft docs/prereg_station_count_curve_confirmation_DRAFT.md), per fresh city, paired
within city, one-sided, Holm over H1-H4:
  H1  day1 > 0                     the first same-day station reduces daily RMSE vs the free estimate
  H2  day2 - day1 > 0              a second station adds more
  H3  (dayK - day2) - r*day1 < 0   stations 3..K add less than a fraction r of the first, i.e. each costs more than
                                   (K-2)/r times the first per point removed. Primary K = 5, r = 0.3 (>= 10x).
  H4  day2 - cal2 > 0              two stations read on the day beat the same two used only to recalibrate
Inference as the project's ladder: per-city effects (median over 21 splits), median across cities, two-stage cluster
bootstrap (country for OpenAQ, the CNEMC network as one cluster); one-sided p = share of bootstrap medians on the
wrong side of 0.

Fresh pool: paper1_wp1/fresh_city_candidates.csv (metadata only). Primary = REFERENCE-GRADE eligibility (max_k_ref:
CNEMC stations, OpenAQ reference monitors only); sensitivity = mixed grade (max_k, all OpenAQ locations). A city
survives the sufficiency rule with probability ATTRITION = 0.7 (pessimistic). Effects are drawn by resampling the 86
discovery cities' per-city vectors with winner's-curse shrinkage s on the gains; for H3 the adverse case is a smaller
first-station gain with an unshrunk tail (day1*s, block unshrunk).

Out: data/processed/modular/paper1_wp2/{power_grid.csv, power_summary.json}
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "scripts"))
import ladder_v2 as L                                        # noqa: E402
from ladder_frames import SEED                               # noqa: E402

MOD = REPO / "data" / "processed" / "modular"
OUT = MOD / "paper1_wp2"
NSIM, NBOOT, ALPHA, ATT = 200, 600, 0.05, 0.7
K3 = 5
RS = (0.2, 0.25, 0.3)
COUNTRY = {"US": "United States", "USA": "United States", "CN": "CNEMC", "GB": "United Kingdom", "UK": "United Kingdom",
           "DE": "Germany", "ES": "Spain", "JP": "Japan", "TR": "Turkey", "CA": "Canada", "IN": "India", "TH": "Thailand",
           "MX": "Mexico", "PK": "Pakistan", "KG": "Kyrgyzstan", "SI": "Slovenia", "FR": "France", "IT": "Italy",
           "KR": "Korea", "AU": "Australia", "NL": "Netherlands", "BE": "Belgium", "AT": "Austria", "CZ": "Czechia",
           "PL": "Poland", "CH": "Switzerland", "TW": "Taiwan"}


def holm(p):
    order = np.argsort(p)
    rej = np.zeros(len(p), bool)
    for i, j in enumerate(order):
        if p[j] <= ALPHA / (len(p) - i):
            rej[j] = True
        else:
            break
    return rej


def p_one_sided(v, g, rng, greater=True):
    b = L.boot_cluster(v, g, rng, NBOOT)
    return float(np.mean(b <= 0)) if greater else float(np.mean(b >= 0))


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--k3", type=int, default=K3)
    ap.add_argument("--rs", type=float, nargs="+", default=list(RS))
    ap.add_argument("--pools", nargs="+", default=["ref_all", "ref_A1_only", "mixed_all", "ref_tropical"])
    ap.add_argument("--shrinks", type=float, nargs="+", default=[1.0, 0.75, 0.5])
    ap.add_argument("--tag", default="")
    ap.add_argument("--pool-file", default=None,
                    help="frozen panel csv (paper1_curve/fresh_panel_*.csv); its max_k is used for every pool")
    a = ap.parse_args()
    k3, rs = a.k3, tuple(a.rs)
    d = pd.read_csv(MOD / "paper1_wp5" / "cost_per_gain_percity.csv", dtype={"city": str})
    d["block"] = sum(d[f"m{k}"] for k in range(3, k3 + 1))
    disc = d[["day1", "m2", "block", "cal2"]].dropna().to_numpy()
    fresh = pd.read_csv(MOD / "paper1_wp1" / "fresh_city_candidates.csv", dtype={"id": str})
    if a.pool_file:
        fresh = pd.read_csv(a.pool_file, dtype={"id": str})
        fresh["max_k_ref"] = fresh["max_k"]
    fresh["cty"] = np.where(fresh.src == "CNEMC", "CNEMC", fresh.country.map(lambda c: COUNTRY.get(c, c)))
    pools = {"ref_all": (fresh, "max_k_ref"), "ref_A1_only": (fresh[fresh.access == "A1"], "max_k_ref"),
             "mixed_all": (fresh, "max_k"), "ref_tropical": (fresh[fresh.band != "extra_tropical"], "max_k_ref")}
    rng = np.random.default_rng(SEED)
    rows = []
    pools = {k: v for k, v in pools.items() if k in a.pools}
    for pname, (pool, kc) in pools.items():
        for s in a.shrinks:
            hits = {r: np.zeros(4) for r in rs}; halfw = []; n_ok = 0
            for _ in range(NSIM):
                p12 = pool[(pool[kc] >= 2) & (rng.random(len(pool)) < ATT)]
                pk = pool[(pool[kc] >= k3) & (rng.random(len(pool)) < ATT)]
                if len(p12) < 3:
                    continue
                n_ok += 1
                v12 = disc[rng.integers(0, len(disc), len(p12))]
                g12 = p12.cty.to_numpy()
                day1, m2, cal2 = s * v12[:, 0], s * v12[:, 1], s * v12[:, 3]
                base = [p_one_sided(day1, g12, rng), p_one_sided(m2, g12, rng),
                        p_one_sided(day1 + m2 - cal2, g12, rng)]
                vk = disc[rng.integers(0, len(disc), len(pk))] if len(pk) >= 3 else None
                for r in rs:
                    p3 = (p_one_sided(vk[:, 2] - r * s * vk[:, 0], pk.cty.to_numpy(), rng, greater=False)
                          if vk is not None else 1.0)
                    hits[r] += holm(np.array([base[0], base[1], p3, base[2]]))
                b = L.boot_cluster(day1, g12, rng, 400)
                halfw.append((np.percentile(b, 97.5) - np.percentile(b, 2.5)) / 2)
            for r in rs:
                h = hits[r] / max(n_ok, 1)
                rows.append(dict(pool=pname, shrink=s, r=r, k3=k3, cost_ratio=(k3 - 2) / r,
                                 n12_expected=round(int((pool[kc] >= 2).sum()) * ATT),
                                 nK_expected=round(int((pool[kc] >= k3).sum()) * ATT),
                                 clusters12=int(pool[pool[kc] >= 2].cty.nunique()),
                                 power_H1=h[0], power_H2=h[1], power_H3=h[2], power_H4=h[3],
                                 day1_ci_halfwidth=float(np.median(halfw)) if halfw else None))
                print(rows[-1], flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    G = pd.DataFrame(rows)
    G.to_csv(OUT / f"power_grid{a.tag}.csv", index=False)
    res = {"status": "design simulation from discovery effects (86 cities); fresh pool from WP1 metadata",
           "nsim": NSIM, "nboot": NBOOT, "alpha_one_sided_holm": ALPHA, "attrition": ATT, "K3": k3,
           "grid": G.to_dict(orient="records")}
    p = OUT / f"power_summary{a.tag}.json"
    tmp = p.with_suffix(".json.tmp"); tmp.write_text(json.dumps(res, indent=2), encoding="utf-8"); os.replace(tmp, p)


if __name__ == "__main__":
    main()
