"""network_daily_timing_test.py -- can the island's air-quality network give Kandy's map the day-to-day timing the
2024-26 extension lacks? (2026-10-31; rules written and committed BEFORE the first run.)

Why: after 2023 the delivered field has the station's season but no day-to-day skill beyond it (F.139, F.162); its
daily variation comes from GEOS-CF and meteorology. F.136 found the Kandy CEA station's within-month anomaly
correlates with regional IQAir towns at r 0.79, against 0.54 for GEOS-CF: day-to-day PM2.5 in Kandy is largely
advected regional air (F.15). The CEA AirShare network (IQAir towns from 2024-06, data/external/cea/network_daily.csv)
reports in real time, never uses the Kandy station, and so is an admissible driver for the map and for "Now".

Scored quantity, LEVEL-FREE so the station's post-2022 step (F.164) cannot matter: the within-month daily anomaly
  a(d) = log x(d) - mean of log x over the station's reporting days in that calendar month (same year),
computed on the common day set. Station: CEA Kandy AAQMS daily means (hourly file, t_local, days with >= 18 h; plus the
network file's Kandy rows for days the hourly file lacks).
Predictors (all anomalies on the same days):
  F  delivered field: the valley-average daily mean (kandy_webapp/data/static/daily.json; the station cell's
     anomaly follows the valley average closely, the pattern being a slowly varying multiple)
  N  network index: for each IQAir town within 150 km of Kandy (not Kandy, not Battaramulla/Colombo), its own daily
     anomaly; N(d) = median over towns reporting that day; days with < 3 towns are dropped. A town's calibration and
     level cancel in its own anomaly.
  N* = b * N with b fitted by least squares (no intercept) on the fit period only.
Split by time: fit 2024-10-01 -> 2025-09-30; held out 2025-10-01 -> end. 95 % intervals by bootstrap over 7-day
blocks (4,000 draws, seed 20261031).

Rules (fixed before running)
  R1 held-out paired squared error of the anomaly, N* minus F: adopt the network driver if the upper bound < 0.
  R2 described: held-out r of each predictor's anomaly with the station's; and the same with b = 1 (no fitting).
  R3 described: days lost to the >= 3-town requirement; held-out results by season.
  Adopt -> a separate build step: the extension tier's daily modulation (T and B) is re-weighted to the network
  anomaly where >= 3 towns report (fallback: current drivers), and the "Now" tier uses the live network. Not done here.
Out: data/processed/decomp/network_daily_timing_test.json
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
CEA = REPO / "data" / "external" / "cea"
OUT = REPO / "data" / "processed" / "decomp" / "network_daily_timing_test.json"
DAILY = Path(r"D:/ProjectCD/kandy_webapp/data/static/daily.json")
KANDY = (7.2906, 80.6337)
FIT_END, HELD_START = "2025-09-30", "2025-10-01"
NB, SEED, MAX_KM, MIN_TOWNS = 4000, 20261031, 150.0, 3


def km(la1, lo1, la2, lo2):
    p = np.pi / 180
    a = np.sin((la2 - la1) * p / 2) ** 2 + np.cos(la1 * p) * np.cos(la2 * p) * np.sin((lo2 - lo1) * p / 2) ** 2
    return 12742 * np.arcsin(np.sqrt(a))


def station_daily() -> pd.Series:
    c = pd.read_csv(CEA / "kandy_aqms_hourly.csv", usecols=["pm2_5", "t_local"]).dropna()
    c["t"] = pd.to_datetime(c.t_local)
    d = c.groupby(c.t.dt.floor("D")).pm2_5.agg(["mean", "size"])
    s = d[d["size"] >= 18]["mean"]
    n = pd.read_csv(CEA / "network_daily.csv", parse_dates=["day"])
    k = n[(n.name == "Kandy") & (n.equipment == "AAQMS")].set_index("day").pm2_5
    s = s.combine_first(k)
    return s[s > 0].rename("station")


def network_index() -> tuple[pd.Series, list]:
    n = pd.read_csv(CEA / "network_daily.csv", parse_dates=["day"])
    n = n[(n.equipment == "IQAir") & (n.pm2_5 > 0)].copy()
    n["km"] = km(KANDY[0], KANDY[1], n.lat, n.lon)
    n = n[(n.km <= MAX_KM) & (n.name != "Battaramulla") & (n.name != "Kandy")]
    towns = sorted(n.name.unique())
    w = n.pivot_table(index="day", columns="name", values="pm2_5")
    lg = np.log(w)
    an = lg - lg.groupby([lg.index.year, lg.index.month]).transform("mean")    # each town's own anomaly
    cnt = an.notna().sum(axis=1)
    return an.median(axis=1).where(cnt >= MIN_TOWNS).rename("N"), towns


def field_daily() -> pd.Series:
    D = json.loads(DAILY.read_text(encoding="utf-8"))["days"]
    s = pd.Series({pd.Timestamp(d[0] + 5.5 * 3600, unit="s").floor("D"): d[1] for d in D})
    return s[s > 0].rename("F")


def anomalies(j: pd.DataFrame) -> pd.DataFrame:
    lg = np.log(j[["station", "F"]])
    g = [j.index.year, j.index.month]
    out = lg - lg.groupby(g).transform("mean")
    out["N"] = j.N - j.N.groupby(g).transform("mean")         # re-centre on the common day set
    return out


def block_ci(x: pd.Series, rng) -> list:
    blk = ((x.index - x.index.min()).days // 7).to_numpy()
    groups = [x.to_numpy()[blk == b] for b in np.unique(blk)]
    bs = [np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))]).mean() for _ in range(NB)]
    return [round(float(v), 5) for v in np.percentile(bs, [2.5, 97.5])]


def main() -> int:
    rng = np.random.default_rng(SEED)
    st, (N, towns), F = station_daily(), network_index(), field_daily()
    j = pd.concat([st, F, N], axis=1, join="inner").dropna()
    j = j[j.index >= "2024-10-01"]
    lost = int(pd.concat([st, F], axis=1, join="inner").dropna().loc["2024-10-01":].shape[0] - len(j))
    # months with a single common day carry no anomaly information
    j = j[j.groupby([j.index.year, j.index.month]).station.transform("size") >= 3]
    a = anomalies(j)
    fit, held = a.loc[:FIT_END], a.loc[HELD_START:]
    b = float((fit.N * fit.station).sum() / (fit.N ** 2).sum())
    res = {"rules": "R1-R3 in the docstring", "towns": towns, "days_common": int(len(a)), "days_fit": int(len(fit)),
           "days_held": int(len(held)), "days_lost_to_town_rule": lost, "b_fit": round(b, 3)}
    e_n, e_f, e_1 = (held.station - b * held.N) ** 2, (held.station - held.F) ** 2, (held.station - held.N) ** 2
    d = e_n - e_f
    ci = block_ci(d, rng)
    res["R1_held_sqerr_Nstar_minus_F"] = {"mean": round(float(d.mean()), 5), "ci95": ci,
                                          "mse_Nstar": round(float(e_n.mean()), 5), "mse_F": round(float(e_f.mean()), 5),
                                          "adopt": bool(ci[1] < 0)}
    res["R2_held_r"] = {"F": round(float(held.station.corr(held.F)), 3), "N": round(float(held.station.corr(held.N)), 3),
                        "mse_N_b1": round(float(e_1.mean()), 5),
                        "fit_r": {"F": round(float(fit.station.corr(fit.F)), 3), "N": round(float(fit.station.corr(fit.N)), 3)}}
    season = {12: "DJF", 1: "DJF", 2: "DJF", 3: "MAM", 4: "MAM", 5: "MAM", 6: "JJA", 7: "JJA", 8: "JJA", 9: "SON", 10: "SON", 11: "SON"}
    res["R3_held_by_season"] = {s: {"n": int(len(g)), "r_F": round(float(g.station.corr(g.F)), 3),
                                    "r_N": round(float(g.station.corr(g.N)), 3),
                                    "sqerr_diff": round(float(((g.station - b * g.N) ** 2 - (g.station - g.F) ** 2).mean()), 5)}
                                for s, g in held.groupby(held.index.month.map(season)) if len(g) >= 10}
    res["verdict"] = "ADOPT network driver" if res["R1_held_sqerr_Nstar_minus_F"]["adopt"] else "no held-out gain; keep current drivers"
    tmp = OUT.with_suffix(".tmp"); tmp.write_text(json.dumps(res, indent=1), encoding="utf-8"); os.replace(tmp, OUT)
    print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
