"""WP5 (Paper 1 path to A grade): turn the station-count curve into cost per point of error removed. EXPLORATORY.

Inputs: the 86-city same-day curve (review_k_full_percity.csv; per-city medians over 21 splits). Every quantity is
PAIRED within city (gotcha #91): marginal gain of station k = day_k - day_{k-1} in the same city, day_0 = 0.

Two outputs:
 1. PRICE-FREE ratios: cost per point of station k relative to station 1 = (1 / m_k) / (1 / m_1) = m_1 / m_k,
    where m_k is the median paired marginal gain. Independent of what a station costs anywhere. Also the block
    ratio for stations 3..8 together vs the first: 6 * m_1 / (day8 - day2).
 2. PRICED scenarios (USD per percentage point of daily RMSE removed, per year) for a reference station and a
    low-cost node, with sourced low / central / high station-year costs (research note cost_per_gain.md). The
    low-cost rows ASSUME a calibrated low-cost node delivers the same same-day gain, which this panel does not test.

It also derives the candidate margin for the registered diminishing-returns test (WP3, H3):
    H3: per-city  (day8 - day2) - r * day1  < 0,  i.e. six more stations add less than a fraction r of what the
    first station adds  <=>  their cost per point is more than 6/r times the first station's.

Out: data/processed/modular/paper1_wp5/{cost_per_gain_percity.csv, cost_per_gain_summary.json}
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

OUT = REPO / "data" / "processed" / "modular" / "paper1_wp5"
KMAX = 8
BOOT = 4000

# USD per station-year. Sources and status in papers/paper1_information_budget/research_notes/
# "Paper 1 path to A grade"/cost_per_gain.md. All are estimates built from quoted prices, not quotes for Sri Lanka.
COSTS = {
    "reference_station": {"low": 30_000, "central": 80_000, "high": 150_000,
                          "basis": "South Asia regulatory station: capital USD 135-400k amortised over 5-10 yr plus "
                                   "O&M > USD 15k/yr (CPCB 2021 sanction; BMC Mumbai 2026 tender incl. 5-yr O&M; "
                                   "Clarity citing EPA). Central = Mumbai 2026 basis. Estimates, exchange rates approximate."},
    "low_cost_node":     {"low": 300, "central": 1_000, "high": 3_000,
                          "basis": "Hardware USD 150-500 (AirQo, AirGradient, PurpleAir list prices) amortised over "
                                   "2-3 yr, plus maintenance and connectivity; high case includes a share of a "
                                   "collocation programme. Estimates."},
}


def boot_median(v, g, rng, n=BOOT):
    v, g = np.asarray(v, float), np.asarray(g).astype(str)
    ok = np.isfinite(v)
    return L.boot_cluster(v[ok], g[ok], rng, n)


def ci(b):
    return [float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))]


def main():
    C = pd.read_csv(L.OUTD / "review_k_full_percity.csv", dtype={"city": str}).set_index("city")
    rng = np.random.default_rng(SEED)
    g = C.cluster.astype(str).to_numpy()
    day = {0: np.zeros(len(C))} | {k: C[f"day{k}_rmse"].to_numpy() for k in range(1, KMAX + 1)}
    P = pd.DataFrame(index=C.index)
    for k in range(1, KMAX + 1):
        P[f"m{k}"] = day[k] - day[k - 1]
    P["block_3to8"] = day[8] - day[2]
    P["cal1"] = C.cal1_rmse
    P["cal2"] = C.cal2_rmse
    P["day1"] = day[1]
    P["band"] = C.band
    P["cluster"] = C.cluster
    OUT.mkdir(parents=True, exist_ok=True)
    P.to_csv(OUT / "cost_per_gain_percity.csv")

    res = {"status": "EXPLORATORY (post hoc, 86 existing cities; per-city medians over 21 splits)",
           "cities": int(len(P)), "marginal_gain_pts": {}, "price_free": {}, "priced_usd_per_pt_year": {},
           "costs_usd_per_station_year": COSTS}
    med = {}
    for k in range(1, KMAX + 1):
        b = boot_median(P[f"m{k}"], g, rng)
        med[k] = float(np.nanmedian(P[f"m{k}"]))
        res["marginal_gain_pts"][f"station_{k}"] = dict(median=med[k], cluster95=ci(b))
    blk = float(np.nanmedian(P.block_3to8))
    res["marginal_gain_pts"]["stations_3to8_block"] = dict(median=blk, cluster95=ci(boot_median(P.block_3to8, g, rng)))
    res["marginal_gain_pts"]["recalibration_two_stations"] = dict(median=float(np.nanmedian(P.cal2)),
                                                                  cluster95=ci(boot_median(P.cal2, g, rng)))

    # price-free: cost per point of station k relative to station 1 (ratio of medians of PAIRED marginals is
    # a summary; the per-city ratio is unstable when m_k ~ 0, so it is not used)
    for k in range(2, KMAX + 1):
        res["price_free"][f"station_{k}_vs_1"] = (med[1] / med[k]) if med[k] > 0 else None
    res["price_free"]["stations_3to8_each_vs_1"] = 6 * med[1] / blk if blk > 0 else None
    res["price_free"]["recalibration_2_stations_vs_sameday_2"] = (float(np.nanmedian(P.day1 + P.m2)) /
                                                                 float(np.nanmedian(P.cal2)))

    for kind, c in COSTS.items():
        rows = {}
        for lvl in ("low", "central", "high"):
            cost = c[lvl]
            rows[lvl] = {f"station_{k}": round(cost / med[k]) if med[k] > 0 else None for k in range(1, KMAX + 1)}
            rows[lvl]["stations_3to8_each"] = round(6 * cost / blk) if blk > 0 else None
            rows[lvl]["two_stations_recalibration_only"] = round(2 * cost / float(np.nanmedian(P.cal2)))
            rows[lvl]["two_stations_same_day"] = round(2 * cost / float(np.nanmedian(P.day1 + P.m2)))
        res["priced_usd_per_pt_year"][kind] = rows

    # H3 margin candidates: per-city paired statistic d_r = (day8 - day2) - r * day1, one-sided upper bound < 0
    res["h3_margin_candidates"] = {}
    for r in (0.2, 0.25, 1 / 3, 0.5):
        d = P.block_3to8 - r * P.day1
        b = boot_median(d, g, rng)
        res["h3_margin_candidates"][f"r={r:.3f}"] = dict(
            cost_ratio_implied=6 / r, median=float(np.nanmedian(d)), upper95_one_sided=float(np.percentile(b, 95)),
            passes_on_discovery=bool(np.percentile(b, 95) < 0))
    res["by_band"] = {bd: dict(n=int(len(d)), m1=float(np.nanmedian(d.m1)), m2=float(np.nanmedian(d.m2)),
                               block_3to8=float(np.nanmedian(d.block_3to8)))
                      for bd, d in P.groupby("band")}
    p = OUT / "cost_per_gain_summary.json"
    tmp = p.with_suffix(".json.tmp"); tmp.write_text(json.dumps(res, indent=2), encoding="utf-8"); os.replace(tmp, p)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
