"""valley_station_contrast.py -- how different are two monitors 3-10 km apart in data-rich valley cities?
(2026-10-29; descriptive, answers "Peradeniya vs Kandy, Halloluwa vs Katugastota" by analogy.)

For each city of the transfer panel (`data/processed/stage2/{city}_stage3_perstation.parquet`, hourly PM2.5 per
reference station), every station pair whose separation is 3-10 km (the town-to-town scale inside the Kandy basin)
is compared on the hours BOTH report (paired; a difference of means over different hours would mix in sampling,
gotcha #91). Per pair: ratio of the dirtier station's mean to the cleaner's, overall, at night (00-05 local solar
time) and at midday (11-15). Per city: median and 90th percentile of the pair ratio, and how often the same station
of a pair is the dirtier one by night and by day.

Out: data/processed/decomp/valley_station_contrast.csv (per pair), valley_station_contrast.json (per city)
"""
from __future__ import annotations

import json
import os
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
SRC = REPO / "data" / "processed" / "stage2"
OUT = REPO / "data" / "processed" / "decomp"
MIN_KM, MAX_KM = 3.0, 10.0
MIN_SHARED_H = 2000          # pair must share at least ~3 months of hours
CITIES = ["kathmandu", "baoji", "bazhou", "chandigarh", "chiangmai", "jincheng", "taian", "xichang", "yichang",
          "bogota", "mexico_city"]


def km(la1, lo1, la2, lo2):
    p = np.pi / 180
    a = np.sin((la2 - la1) * p / 2) ** 2 + np.cos(la1 * p) * np.cos(la2 * p) * np.sin((lo2 - lo1) * p / 2) ** 2
    return 12742 * np.arcsin(np.sqrt(a))


def city(c: str):
    d = pd.read_parquet(SRC / f"{c}_stage3_perstation.parquet",
                        columns=["datetime_utc", "station_id", "lat", "lon", "pm25"])
    d = d[(d.pm25 > 0) & (d.pm25 < 1000)].dropna()
    d["t"] = pd.to_datetime(d.datetime_utc, utc=True).dt.tz_localize(None)
    loc = d.groupby("station_id")[["lat", "lon"]].median()
    solar = (d.t + pd.to_timedelta(loc.lon.mean() / 15, unit="h")).dt.hour
    d["band"] = np.where(solar <= 5, "night", np.where((solar >= 11) & (solar <= 15), "midday", "other"))
    wide = d.pivot_table(index=["t", "band"], columns="station_id", values="pm25")
    rows = []
    for a, b in combinations(loc.index, 2):
        dist = float(km(loc.lat[a], loc.lon[a], loc.lat[b], loc.lon[b]))
        if not MIN_KM <= dist <= MAX_KM or a not in wide or b not in wide:
            continue
        pair = wide[[a, b]].dropna()
        if len(pair) < MIN_SHARED_H:
            continue
        r = {"city": c, "a": a, "b": b, "km": round(dist, 2), "hours": len(pair)}
        for band in ("all", "night", "midday"):
            p = pair if band == "all" else pair[pair.index.get_level_values("band") == band]
            ma, mb = p[a].mean(), p[b].mean()
            r[f"ratio_{band}"] = float(max(ma, mb) / min(ma, mb))
            r[f"a_dirtier_{band}"] = bool(ma > mb)
        rows.append(r)
    return pd.DataFrame(rows), len(loc)


def main() -> int:
    pairs, summ = [], {}
    for c in CITIES:
        if not (SRC / f"{c}_stage3_perstation.parquet").exists():
            continue
        p, nst = city(c)
        if p.empty:
            summ[c] = {"stations": nst, "pairs_3_10km": 0}
            continue
        pairs.append(p)
        same = (p.a_dirtier_night == p.a_dirtier_midday).mean()
        summ[c] = {"stations": nst, "pairs_3_10km": int(len(p)),
                   "median_ratio": round(float(p.ratio_all.median()), 3),
                   "p90_ratio": round(float(p.ratio_all.quantile(0.9)), 3),
                   "median_ratio_night": round(float(p.ratio_night.median()), 3),
                   "median_ratio_midday": round(float(p.ratio_midday.median()), 3),
                   "same_station_dirtier_night_and_midday": round(float(same), 3)}
        print(f"{c:12s} stations {nst:3d} pairs {len(p):4d}  median {summ[c]['median_ratio']:.2f}  "
              f"p90 {summ[c]['p90_ratio']:.2f}  night {summ[c]['median_ratio_night']:.2f}  "
              f"midday {summ[c]['median_ratio_midday']:.2f}  same order day/night {same:.2f}", flush=True)
    allp = pd.concat(pairs)
    summ["_pooled"] = {"pairs": int(len(allp)), "median_ratio": round(float(allp.ratio_all.median()), 3),
                       "p90_ratio": round(float(allp.ratio_all.quantile(0.9)), 3),
                       "median_ratio_night": round(float(allp.ratio_night.median()), 3),
                       "median_ratio_midday": round(float(allp.ratio_midday.median()), 3),
                       "share_pairs_over_1.25": round(float((allp.ratio_all > 1.25).mean()), 3)}
    print("pooled", summ["_pooled"], flush=True)
    # bootstrap over cities (big networks contribute many pairs; resample cities, not pairs)
    rng = np.random.default_rng(20261029)
    groups = {c: allp[allp.city == c] for c in allp.city.unique()}
    names = list(groups)
    boot = np.array([pd.concat([groups[c] for c in rng.choice(names, len(names))]).pipe(
        lambda d: (d.ratio_all.median(), d.ratio_all.quantile(0.9), (d.ratio_all > 1.25).mean())) for _ in range(4000)])
    ci = lambda k: [round(float(x), 3) for x in np.percentile(boot[:, k], [2.5, 97.5])]   # noqa: E731
    summ["_pooled"].update(median_ratio_ci95=ci(0), p90_ratio_ci95=ci(1), share_over_1_25_ci95=ci(2))
    for name, obj in (("valley_station_contrast.csv", allp), ("valley_station_contrast.json", summ)):
        p = OUT / name; tmp = p.with_suffix(".tmp")
        (allp.to_csv(tmp, index=False) if name.endswith("csv")
         else tmp.write_text(json.dumps(summ, indent=1), encoding="utf-8"))
        os.replace(tmp, p)
    # the explorer's town-to-town answer (redesign v2, Where pane; ledger F.158). A size, never a direction.
    pooled, ktm = summ["_pooled"], summ.get("kathmandu", {})
    web = {"pairs": pooled["pairs"], "cities": len(groups), "km": [MIN_KM, MAX_KM],
           "median_ratio": pooled["median_ratio"], "median_ratio_ci95": pooled["median_ratio_ci95"],
           "p90_ratio": pooled["p90_ratio"], "share_over_1_25": pooled["share_pairs_over_1.25"],
           "night": pooled["median_ratio_night"], "midday": pooled["median_ratio_midday"],
           "kathmandu": {"pairs": ktm.get("pairs_3_10km"), "median_ratio": ktm.get("median_ratio"),
                         "p90_ratio": ktm.get("p90_ratio")},
           "source": "reference monitors 3-10 km apart in 11 valley and basin cities, compared on shared hours; "
                     "kandy_pm25/scripts/valley_station_contrast.py, ledger F.158"}
    WEB = Path(r"D:/ProjectCD/kandy_webapp/data/static/spatial_spread.json")
    tmp = WEB.with_suffix(".tmp"); tmp.write_text(json.dumps(web, separators=(",", ":")), encoding="utf-8")
    os.replace(tmp, WEB)
    print(f"wrote {WEB}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
