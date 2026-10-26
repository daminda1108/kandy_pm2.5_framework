"""cea_nbro_seasonal_compare_2026_10_26.py -- is the CEA vs NBRO seasonal-swing disagreement (F.153) the instrument or
the year? Exploratory, descriptive (no production decision follows). Writes
data/processed/decomp/cea_nbro_seasonal_compare_2026_10_26.json.

(A) Same days: the 125 days with both NBRO (digitised daily, Nirmani 2025) and CEA (>= 18 h): level ratio, daily r,
    and the seasonal contrast Jan-Feb vs May-Jun 2021 computed on the matched days only, per record, with a 95 %
    interval from 7-day block bootstrap. If NBRO's contrast is much larger on the same days, the disagreement is the
    instrument/site; if equal, it is the years.
(B) Same years, all days: monthly max/min of CEA by period, and NBRO's 2021 vs 2022, to see whether 2022 (fuel crisis
    from April 2022) inflates NBRO's swing.
"""
import json, os
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "processed" / "decomp" / "cea_nbro_seasonal_compare_2026_10_26.json"
rng = np.random.default_rng(20261026)

nb = pd.read_csv(ROOT / "data/external/nbro/nirmani2025_kandy_daily_digitised.csv", parse_dates=["date"]) \
       .set_index("date").pm25_digitised.rename("nbro")
nbm = pd.read_csv(ROOT / "data/external/nbro/nirmani2025_kandy_monthly_digitised.csv")
h = pd.read_csv(ROOT / "data/external/cea/kandy_aqms_hourly.csv", usecols=["pm2_5", "t_local"])
h["t"] = pd.to_datetime(h.t_local); h = h.dropna(subset=["pm2_5"]); h = h[h.pm2_5 > 0]
h["day"] = h.t.dt.floor("D")
g = h.groupby("day").pm2_5.agg(["mean", "size"]); cea = g[g["size"] >= 18]["mean"].rename("cea")

out = {}
# ---------------- (A) matched days
j = pd.concat([nb, cea], axis=1, join="inner").dropna()
out["matched_days"] = int(len(j))
out["matched_by_month"] = {str(k): int(v) for k, v in j.groupby(j.index.to_period("M")).size().items()}
out["level_ratio_nbro_over_cea"] = round(float(j.nbro.mean() / j.cea.mean()), 3)
out["daily_r"] = round(float(np.corrcoef(j.nbro, j.cea)[0, 1]), 3)
out["daily_r_log"] = round(float(np.corrcoef(np.log(j.nbro), np.log(j.cea))[0, 1]), 3)
by_m = j.groupby(j.index.to_period("M"))[["nbro", "cea"]].mean()
by_m["ratio"] = by_m.nbro / by_m.cea
out["monthly_means_matched"] = {str(k): {c: round(float(v[c]), 2) for c in ("nbro", "cea", "ratio")} for k, v in by_m.iterrows()}

hi = j[(j.index.year == 2021) & (j.index.month.isin([1, 2]))]
lo = j[(j.index.year == 2021) & (j.index.month.isin([5, 6]))]
out["contrast_days"] = dict(high_JanFeb=int(len(hi)), low_MayJun=int(len(lo)))


def contrast(hi, lo):
    return dict(nbro=hi.nbro.mean() / lo.nbro.mean(), cea=hi.cea.mean() / lo.cea.mean())


pt = contrast(hi, lo)
def blocks(d):
    k = ((d.index - d.index.min()).days // 7).values
    return [d.iloc[np.where(k == u)[0]] for u in np.unique(k)]
bh, bl = blocks(hi), blocks(lo)
bs = []
for _ in range(4000):
    hh = pd.concat([bh[i] for i in rng.integers(0, len(bh), len(bh))])
    ll = pd.concat([bl[i] for i in rng.integers(0, len(bl), len(bl))])
    c = contrast(hh, ll); bs.append((c["nbro"], c["cea"], c["nbro"] / c["cea"]))
bs = np.array(bs)
ci = lambda k: [round(float(x), 3) for x in np.percentile(bs[:, k], [2.5, 97.5])]
out["seasonal_contrast_2021_JanFeb_over_MayJun_same_days"] = dict(
    nbro=round(float(pt["nbro"]), 3), nbro_ci95=ci(0), cea=round(float(pt["cea"]), 3), cea_ci95=ci(1),
    ratio_nbro_over_cea=round(float(pt["nbro"] / pt["cea"]), 3), ratio_ci95=ci(2))

# ---------------- (B) years, all days
def maxmin(s):
    m = s.groupby(s.index.month).mean()
    return round(float(m.max() / m.min()), 3), int(m.size)

periods = {"2019": ("2019-01-01", "2019-12-31"), "2020": ("2020-01-01", "2020-12-31"),
           "2021H1": ("2021-01-01", "2021-06-30"), "2022-10..2023-09": ("2022-10-01", "2023-09-30"),
           "2024-2026": ("2024-01-01", "2026-12-31")}
out["cea_monthly_maxmin_by_period"] = {k: dict(zip(("maxmin", "months"), maxmin(cea.loc[a:b]))) for k, (a, b) in periods.items()}
out["nbro_monthly_maxmin"] = {str(y): dict(zip(("maxmin", "months"), maxmin(nb[nb.index.year == y]))) for y in (2021, 2022)}
out["nbro_published_monthly_maxmin"] = {str(y): round(float(g.value.max() / g.value.min()), 3) for y, g in nbm.groupby("year")}
# 2021 H1 only, all days of each record (same months, not same days)
out["H1_2021_maxmin_all_days"] = dict(cea=maxmin(cea.loc["2021-01-01":"2021-06-30"])[0],
                                      nbro=maxmin(nb.loc["2021-01-01":"2021-06-30"])[0])

c = out["seasonal_contrast_2021_JanFeb_over_MayJun_same_days"]
if c["ratio_ci95"][0] > 1:
    out["reading"] = "on the same days NBRO's seasonal contrast exceeds CEA's: the disagreement is instrument/site, not the year"
elif c["ratio_ci95"][1] < 1:
    out["reading"] = "on the same days CEA's contrast exceeds NBRO's"
else:
    out["reading"] = "on the same days the contrasts are not distinguishable: the disagreement is consistent with the years"
tmp = OUT.with_suffix(".tmp.json"); tmp.write_text(json.dumps(out, indent=2), encoding="utf-8"); os.replace(tmp, OUT)
print(json.dumps(out, indent=1))
