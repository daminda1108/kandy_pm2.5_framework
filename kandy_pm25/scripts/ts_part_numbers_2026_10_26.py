"""ts_part_numbers_2026_10_26.py -- numbers for the study guide's Part "Time series".
Descriptive (no hypothesis is tested). Writes data/processed/decomp/ts_part_2026_10_26.json; build_claims.py turns it into
claims ts.*; the guide's figures figts* read the same file.

Record: CEA Kandy hourly PM2.5 (all served sets, local time, gotcha #106), 2019-2023 for 1-3 and 5, 2019-2025 for 4.
1. Variance of ln PM2.5 split by nested means: month of year (season), day (weather, within the month), hour-of-day
   (within the month, the daily cycle), and the rest (within-day noise).
2. Memory of daily anomalies (month climatology removed): autocorrelation at lags 1-30; AR(1) prediction rho1^k;
   e-folding time -1/ln rho1.
3. The mean daily cycle and its Fourier harmonics: share of the cycle's variance captured by 1-4 harmonics.
4. Trend: monthly anomalies 2019-2025, Theil-Sen slope with a 12-month moving-block bootstrap interval, OLS slope, the
   naive Mann-Kendall p-value (independence assumed) and the lag-1 autocorrelation of the monthly anomalies.
5. Persistence: yesterday's anomaly as the forecast of today's, against climatology (anomaly 0): r, RMSE, skill score.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
CEA = ROOT / "data" / "external" / "cea" / "kandy_aqms_hourly.csv"
OUT = ROOT / "data" / "processed" / "decomp" / "ts_part_2026_10_26.json"
SEED = 20261026


def load():
    h = pd.read_csv(CEA, parse_dates=["t_local"])
    h["t"] = h.t_local.dt.floor("h")
    s = h.groupby("t").pm2_5.mean().dropna()
    return s[s > 0]


def main():
    out = {}
    s = load()
    s5 = s[(s.index.year >= 2019) & (s.index.year <= 2023)]
    # 1. variance decomposition of ln PM
    d = pd.DataFrame({"y": np.log(s5)})
    d["m"], d["day"], d["h"] = d.index.month, d.index.normalize(), d.index.hour
    d = d[d.groupby("day").y.transform("count") >= 18]
    tot = d.y.var()
    m_mean = d.groupby("m").y.transform("mean")
    day_mean = d.groupby("day").y.transform("mean")
    hm_mean = (d.y - day_mean).groupby([d.m, d.h]).transform("mean")
    resid = d.y - day_mean - hm_mean
    out["variance"] = dict(hours=int(len(d)), days=int(d.day.nunique()),
                           season=float(m_mean.var() / tot), weather=float((day_mean - m_mean).var() / tot),
                           diurnal=float(hm_mean.var() / tot), within_day=float(resid.var() / tot))
    # 2. memory of daily anomalies
    daily = s5.resample("D").mean()
    daily = daily.where(s5.resample("D").count() >= 18)
    an = daily - daily.groupby(daily.index.month).transform("mean")
    x = an.values - np.nanmean(an.values); v = np.nanmean(x * x)
    acf = [1.0] + [float(np.nanmean(x[k:] * x[:-k]) / v) for k in range(1, 31)]
    r1 = acf[1]
    n = int(np.isfinite(x).sum())
    out["memory"] = dict(days=n, acf=acf, rho1=r1, efold_d=float(-1 / np.log(r1)), ar1=[float(r1 ** k) for k in range(31)],
                         acf7=acf[7], ar1_7=float(r1 ** 7), bound95=float(1.96 / np.sqrt(n)))
    # 3. harmonics of the mean daily cycle
    prof = s5.groupby(s5.index.hour).mean().values
    pa = prof - prof.mean(); F = np.fft.rfft(pa)
    var_k = np.abs(F[1:]) ** 2
    out["harmonics"] = dict(profile=[float(p) for p in prof], share=[float(np.cumsum(var_k)[k] / var_k.sum()) for k in range(4)],
                            amp=[float(2 * np.abs(F[k]) / 24) for k in range(1, 5)])
    # 4. trend 2019-2025
    s7 = s[(s.index.year >= 2019) & (s.index.year <= 2025)]
    mon = s7.resample("MS").mean().where(s7.resample("MS").count() >= 240)
    ma = (mon - mon.groupby(mon.index.month).transform("mean")).dropna()
    tyr = (ma.index - pd.Timestamp("2019-01-01")).days / 365.25
    sen = stats.theilslopes(ma.values, tyr.values)
    ols = stats.linregress(tyr.values, ma.values)
    tau, p_mk = stats.kendalltau(tyr.values, ma.values)
    rng = np.random.default_rng(SEED); B = []
    idx = np.arange(len(ma)); nb = int(np.ceil(len(ma) / 12))
    for _ in range(2000):
        st = rng.integers(0, len(ma) - 12 + 1, nb)
        ii = np.concatenate([idx[s0:s0 + 12] for s0 in st])[:len(ma)]
        B.append(stats.theilslopes(ma.values[ii], tyr.values[ii])[0])
    xa = ma.values - ma.values.mean()
    out["trend"] = dict(months=int(len(ma)), first=str(ma.index.min())[:7], last=str(ma.index.max())[:7],
                        sen=float(sen[0]), sen_lo=float(np.percentile(B, 2.5)), sen_hi=float(np.percentile(B, 97.5)),
                        ols=float(ols.slope), mk_tau=float(tau), mk_p_naive=float(p_mk),
                        rho1_month=float(np.sum(xa[1:] * xa[:-1]) / np.sum(xa * xa)), mean=float(mon.mean()),
                        series=[[str(t)[:7], float(v)] for t, v in ma.items()])
    # 5. persistence
    a = an.dropna(); prev = an.shift(1).reindex(a.index)
    ok = prev.notna()
    a1, p1 = a[ok], prev[ok]
    mse_p, mse_c = float(np.mean((a1 - p1) ** 2)), float(np.mean(a1 ** 2))
    out["persistence"] = dict(days=int(ok.sum()), r=float(np.corrcoef(a1, p1)[0, 1]), rmse=float(np.sqrt(mse_p)),
                              rmse_clim=float(np.sqrt(mse_c)), skill=float(1 - mse_p / mse_c))
    tmp = OUT.with_suffix(".tmp.json"); tmp.write_text(json.dumps(out, indent=1), encoding="utf-8"); os.replace(tmp, OUT)
    show = {k: {kk: vv for kk, vv in v.items() if not isinstance(vv, list) or len(vv) <= 4} for k, v in out.items()}
    print(json.dumps(show, indent=1))


if __name__ == "__main__":
    main()
