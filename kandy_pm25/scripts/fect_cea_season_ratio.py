"""fect_cea_season_ratio.py -- does the production low-cost label's seasonal distortion (F.162) appear at Kandy? (2026-10-29)

Spec: docs/fect_cea_season_ratio_spec_2026-10-29.md (committed c4f7732 before scoring). FECT production label
(dataset_v3_hourly.pm25_observed) vs the CEA Kandy AAQMS, per sensor: S1 Jun-Sep vs Nov-Mar log-ratio contrast,
S2 monthly ratio profile vs Colombo, S3 swing ratio, S4 night/midday. Supporting evidence only (CEA days seen before).

Out: data/processed/experiments/fect_cea_season_ratio_2026-10-29/{result.json, daily.csv}
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "data" / "processed" / "experiments" / "fect_cea_season_ratio_2026-10-29"
COL = REPO / "data" / "processed" / "experiments" / "colombo_collocation_2026-10-29" / "daily.csv"
SENSORS = {12451: "akurana", 33495: "hantana"}
JJAS, NDJFM = {6, 7, 8, 9}, {11, 12, 1, 2, 3}
NIGHT, MID = range(0, 5), range(12, 16)
B, SEED = 1000, 0


def load():
    c = pd.read_csv(REPO / "data" / "external" / "cea" / "kandy_aqms_hourly.csv", parse_dates=["t_local"])
    c = c.dropna(subset=["pm2_5"])
    c = c.assign(t=c.t_local.dt.floor("h")).groupby("t").pm2_5.mean().rename("ref")
    d = pd.read_parquet(REPO / "data" / "processed" / "stage1_v3" / "dataset_v3_hourly.parquet",
                        columns=["datetime_utc", "sensor_id", "pm25_observed"]).dropna()
    d["t"] = pd.to_datetime(d.datetime_utc, utc=True).dt.tz_convert("Asia/Colombo").dt.tz_localize(None).dt.floor("h")
    return c, d


def daily(lab, ref):
    """Qualifying days: >= 18 hourly values in each record, separately."""
    def agg(s):
        g = s.groupby(s.index.floor("D"))
        return g.mean()[g.size() >= 18]
    D = pd.concat([agg(lab).rename("lab"), agg(ref).rename("ref")], axis=1, join="inner")
    D = D[(D.lab > 0) & (D.ref > 0)]
    D["lr"] = np.log(D.lab / D.ref)
    D["month"] = D.index.to_period("M").astype(str)
    D["m"] = D.index.month
    return D


def s1(D):
    a, b = D[D.m.isin(JJAS)].lr, D[D.m.isin(NDJFM)].lr
    return float(np.exp(a.mean() - b.mean())) if len(a) and len(b) else np.nan


def s3(D):
    g = D.groupby("m").agg(n=("lab", "size"), lab=("lab", "mean"), ref=("ref", "mean"))
    g = g[g.n >= 8]
    if len(g) < 4:
        return np.nan
    return float((g.lab.max() / g.lab.min()) / (g.ref.max() / g.ref.min()))


def boot(D, f):
    rng = np.random.default_rng(SEED)
    blocks = [g for _, g in D.groupby("month")]
    vals = []
    for _ in range(B):
        idx = rng.integers(0, len(blocks), len(blocks))
        vals.append(f(pd.concat([blocks[i] for i in idx])))
    v = np.array(vals, float)
    v = v[np.isfinite(v)]
    return [float(np.percentile(v, 5)), float(np.percentile(v, 95))] if len(v) > 100 else None


def verdict(ci, nj, nn):
    if nj < 20 or nn < 20 or ci is None:
        return "insufficient data"
    if ci[1] < 0.90:
        return "transfers"
    if ci[0] > 0.90:
        return "does not transfer"
    return "inconclusive"


def colombo_profile():
    c = pd.read_csv(COL, parse_dates=["day"])
    c = c[(c.lab > 0) & (c.ref > 0)]
    c["m"] = c.day.dt.month
    c["lr"] = np.log(c.lab / c.ref)
    return c.groupby("m").lr.mean()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    ref, d = load()
    col = colombo_profile()
    out, rows = {"spec": "docs/fect_cea_season_ratio_spec_2026-10-29.md", "colombo_S1": None}, []
    cc = pd.read_csv(COL, parse_dates=["day"]).assign(m=lambda x: x.day.dt.month)
    cc = cc[(cc.lab > 0) & (cc.ref > 0)]
    cc["lr"] = np.log(cc.lab / cc.ref)
    out["colombo_S1"] = float(np.exp(cc[cc.m.isin(JJAS)].lr.mean() - cc[cc.m.isin(NDJFM)].lr.mean()))
    for sid, tag in SENSORS.items():
        lab = d[d.sensor_id == sid].groupby("t").pm25_observed.mean()
        D = daily(lab, ref)
        D = D[D.index.year <= 2023]                      # 2024-26: 5 days, May only (spec)
        nj, nn = int(D.m.isin(JJAS).sum()), int(D.m.isin(NDJFM).sum())
        S1 = s1(D); ci = boot(D, s1)
        prof = D.groupby("m").agg(n=("lr", "size"), lr=("lr", "mean"))
        prof = prof[prof.n >= 5]
        common = prof.index.intersection(col.index)
        r_col = float(np.corrcoef(prof.lr[common], col[common])[0, 1]) if len(common) >= 4 else None
        S3 = s3(D)
        H = pd.concat([lab.rename("lab"), ref], axis=1, join="inner").dropna()
        H = H[(H.lab > 0) & (H.ref > 0)]
        H["lr"] = np.log(H.lab / H.ref); H["h"] = H.index.hour
        S4 = float(H[H.h.isin(NIGHT)].lr.median() - H[H.h.isin(MID)].lr.median())
        out[tag] = {
            "days": int(len(D)), "days_jjas": nj, "days_ndjfm": nn, "daily_r": float(D.lab.corr(D.ref)),
            "level_ratio": float(D.lab.mean() / D.ref.mean()),
            "S1_exp_D": S1, "S1_ci90": ci, "verdict": verdict(ci, nj, nn),
            "S2_monthly_ratio": {int(m): [float(np.exp(v)), int(n)] for m, (n, v) in prof[["n", "lr"]].iterrows()},
            "S2_r_vs_colombo": r_col, "S2_months_common": int(len(common)),
            "S3_swing_ratio": S3 if np.isfinite(S3) else None, "S3_ci90": boot(D, s3) if np.isfinite(S3) else None,
            "S4_night_minus_mid_logratio": S4, "S4_hours": int(len(H)),
        }
        rows.append(D.assign(sensor=tag))
    ks = [out[t]["verdict"] for t in SENSORS.values()]
    out["kandy_reading"] = ks[0] if ks[0] == ks[1] or ks[1] == "insufficient data" else "inconclusive (sensors disagree)"
    pd.concat(rows).to_csv(OUT / "daily.csv")
    p = OUT / "result.json"; tmp = p.with_suffix(".tmp.json")
    tmp.write_text(json.dumps(out, indent=2), encoding="utf-8"); os.replace(tmp, p)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
