"""hysplit_origin_q3b.py -- Q3b of docs/hysplit_origin_check_spec_2026-10-27.md (fe02e89), run because Q1 came out
"moderate" (kappa 0.591). Written after Q1 was known, as the spec makes Q3b conditional on it; descriptive only.

The background construction (class level x within-class GEOS-CF daily modulation, uncapped, as
background_regional_check.b_method) is built twice for 2019-2023: with the W2 class (production) and with the HYSPLIT
3-D 1500 m class. Each daily B is scored against the CEA Kandy daily within-month anomaly: OLS of the CEA anomaly on the
B anomaly fitted on 2019-01 -> 2021-06, held-out squared error on 2022-10 -> 2023-08, paired HYSPLIT - W2 with a
week-block bootstrap; also the held-out anomaly r of each.
Out: data/processed/hysplit/origin_check_q3b.json
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
import build_additive_field_v2 as bv          # noqa: E402
import hysplit_origin_check as hc             # noqa: E402

B_ANN = 7.96                                  # delivered 2019-2023 mean background (as background_regional_check)


def b_daily(cls: pd.DataFrame) -> pd.Series:
    parts = []
    for y in range(2019, 2024):
        g = bv.geos_daily(y).rename("g")
        g.index = pd.to_datetime(g.index)
        idx = pd.date_range(f"{y}-01-01", f"{y}-12-31 18:00", freq="6h")
        h = pd.DataFrame({"arrival": idx, "date": idx.floor("D")}).merge(cls, on="arrival", how="left")
        h = h.merge(g.rename_axis("date").reset_index(), on="date", how="left")
        h = h[h.g.notna() & h.marine.notna()].copy()
        h["marine"] = h.marine.astype(bool)
        fm = h.marine.mean()
        h["level"] = np.where(h.marine, bv.B_MARINE, (B_ANN - fm * bv.B_MARINE) / (1 - fm))
        h["gz"] = h.groupby("marine").g.transform(lambda s: s / s.mean())
        parts.append((h.level * h.gz).groupby(h.date).mean())
    return pd.concat(parts)


def main() -> int:
    rng = np.random.default_rng(hc.SEED)
    e = pd.read_parquet(hc.HY / "endpoints.parquet")
    hy = e[(e["mode"] == 0) & (e.start_m == 1500.0)][["arrival", "marine"]]
    w = pd.read_parquet(bv.TRAJ); w["arrival"] = pd.to_datetime(w.arrival)
    w["marine"] = [bv._is_marine(s, m) for s, m in zip(w.sector, w.arrival.dt.month)]
    common = set(hy.arrival) & set(w.arrival)                   # same arrivals in both, so only the class differs
    Bw = b_daily(w[w.arrival.isin(common)][["arrival", "marine"]])
    Bh = b_daily(hy[hy.arrival.isin(common)])
    cd = pd.read_csv(hc.CEA / "kandy_aqms_daily.csv", parse_dates=["created_at"]).dropna(subset=["pm2_5"])
    y = cd.groupby((cd.created_at + pd.Timedelta(hours=5, minutes=30)).dt.floor("D")).pm2_5.mean()
    df = pd.DataFrame({"y": y, "w": Bw, "h": Bh}).dropna()
    fit = pd.DataFrame({k: hc.anom(df.loc[hc.FIT[0]:hc.FIT[1], k]) for k in df})
    hold = pd.DataFrame({k: hc.anom(df.loc[hc.HOLD[0]:hc.HOLD[1], k]) for k in df})
    out, se = {}, {}
    for k in ("w", "h"):
        X = lambda d: np.column_stack([np.ones(len(d)), d[k]])     # noqa: E731
        b = np.linalg.lstsq(X(fit), fit.y, rcond=None)[0]
        pred = X(hold) @ b
        se[k] = (hold.y - pred) ** 2
        out[k] = dict(coef=[float(v) for v in b], mse_hold=float(se[k].mean()),
                      anomaly_r_hold=float(np.corrcoef(hold.y, hold[k])[0, 1]))
    d = pd.DataFrame({"d": se["h"] - se["w"]}, index=hold.index)
    groups = [g.d.to_numpy() for _, g in d.groupby(d.index.to_period("W"))]
    bs = [np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))]).mean() for _ in range(hc.NB)]
    res = dict(spec="docs/hysplit_origin_check_spec_2026-10-27.md (fe02e89), Q3b", fit_days=int(len(fit)),
               hold_days=int(len(hold)), arrivals_common=len(common), W2_class=out["w"], HYSPLIT_class=out["h"],
               dSE_hysplit_minus_w2=float(d.d.mean()),
               dSE_ci95=[float(v) for v in np.percentile(bs, [2.5, 97.5])],
               B_daily_r_between_classes=float(df.w.corr(df.h)))
    p = hc.HY / "origin_check_q3b.json"
    tmp = p.with_suffix(".tmp.json"); tmp.write_text(json.dumps(res, indent=1), encoding="utf-8"); os.replace(tmp, p)
    print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
