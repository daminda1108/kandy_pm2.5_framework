"""colombo_collocation_check.py -- production low-cost label vs a collocated reference monitor, Colombo (2026-10-29).

Spec (committed before scoring): docs/colombo_collocation_spec_2026-10-29.md. Step 0 gate, rules R1-R3, R4 descriptive.
Low-cost: PurpleAir 29677 Gregorys_Road; references: OpenAQ 7802 (AirNow, same coordinates) and 8054 (US Embassy).

Out: data/processed/experiments/colombo_collocation_2026-10-29/{result.json, daily.csv}
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src" / "stage1_satml" / "data"))
sys.path.insert(0, str(REPO))
from calibrate_fect import QC_FAULT_MASK, add_qc_flags, load_sensor_raw  # noqa: E402

OUT = REPO / "data" / "processed" / "experiments" / "colombo_collocation_2026-10-29"
REF = REPO / "data" / "external" / "openaq" / "colombo_reference_hourly.csv"
LOCAL = pd.Timedelta(hours=5, minutes=30)
NB, SEED = 1000, 0


def labels(cf1, rh):
    return {
        "prod_clim_rh": 0.524 * cf1 - 0.0852 * 80.0 + 5.72,          # production label
        "hourly_rh": 0.524 * cf1 - 0.0852 * rh + 5.72,
        "paper_coef_clim_rh": 0.524 * cf1 - 0.0862 * 80.0 + 5.75,     # F.147
    }


def lowcost():
    d = add_qc_flags(load_sensor_raw(29677, "Gregorys_Road"))
    d = d[(d.qc_flag & QC_FAULT_MASK) == 0].copy()
    d["t"] = d.datetime_utc.dt.floor("h").dt.tz_localize(None)
    for k, v in labels(d["pm2.5_cf_1"], d["humidity"]).items():
        d[k] = v
    return d.set_index("t")


def reference(loc):
    r = pd.read_csv(REF)
    r = r[r.location_id == loc].copy()
    r["t"] = pd.to_datetime(r.t_utc, utc=True).dt.tz_localize(None)
    ok = (r.pm25 > 0) & (r.pm25 < 500) & (r.coverage_pct.isna() | (r.coverage_pct >= 75))
    return r[ok].drop_duplicates("t").set_index("t").pm25


def gate(lc, ref):
    j = lc.join(ref.rename("ref"), how="inner")
    out = {}
    for col in ["pm2.5_atm", "pm2.5_cf_1", "prod_clim_rh", "hourly_rh"]:
        x = j[[col, "ref"]].dropna()
        out[col] = dict(n=len(x), r=float(x[col].corr(x.ref)), med_abs_diff=float((x[col] - x.ref).abs().median()))
    republished = any(v["r"] > 0.995 and v["med_abs_diff"] < 0.5 for v in out.values())
    return out, republished


def daily(lc, ref, label):
    j = lc[[label, "humidity"]].join(ref.rename("ref"), how="inner").dropna(subset=[label, "ref"])
    j["tl"] = j.index + LOCAL
    j["day"] = j.tl.dt.floor("D"); j["hl"] = j.tl.dt.hour
    g = j.groupby("day")
    d = pd.DataFrame({"n": g.size(), "lab": g[label].mean(), "ref": g.ref.mean()})
    for nm, hrs in [("night", range(0, 5)), ("mid", range(12, 16))]:
        s = j[j.hl.isin(hrs)].groupby("day")
        d[f"lab_{nm}"] = s[label].mean(); d[f"ref_{nm}"] = s.ref.mean()
    d = d[d.n >= 18].copy()
    d["month"] = d.index.to_period("M")
    keep = d.groupby("month").size()
    return d[d.month.isin(keep[keep >= 10].index)], j


def stats(d):
    r1 = d.lab.mean() / d.ref.mean()
    cm = d.groupby(d.index.month)[["lab", "ref"]].mean()
    r2 = (cm.lab.max() / cm.lab.min()) / (cm.ref.max() / cm.ref.min()) if len(cm) >= 2 else np.nan
    dd = (d.lab_night / d.lab_mid - d.ref_night / d.ref_mid).dropna()
    return r1, r2, float(dd.median()) if len(dd) else np.nan


def boot(d):
    months = d.month.unique(); rng = np.random.default_rng(SEED); res = []
    by = {m: d[d.month == m] for m in months}
    for _ in range(NB):
        res.append(stats(pd.concat([by[m] for m in rng.choice(months, len(months))])))
    a = np.array(res, dtype=float)
    return [[float(np.nanpercentile(a[:, i], 2.5)), float(np.nanpercentile(a[:, i], 97.5))] for i in range(3)]


def verdicts(ci):
    (l1, h1), (l2, h2), (l3, h3) = ci
    R1 = "confirmed" if (l1 >= 0.90 and h1 <= 1.10) else ("biased" if (h1 < 1 or l1 > 1) and (h1 < 0.90 or l1 > 1.10)
                                                          else "inconclusive")
    R2 = ("inflates" if l2 > 1.10 else "damps" if h2 < 0.90 else
          "no distortion" if (l2 >= 0.90 and h2 <= 1.10) else "inconclusive")
    R3 = "night over-read confirmed" if l3 > 0 else ("under-read" if h3 < 0 else "no difference")
    return dict(R1=R1, R2=R2, R3=R3)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    lc = lowcost()
    res = {"lowcost_hours_qc": int(len(lc)), "lowcost_span": [str(lc.index.min()), str(lc.index.max())]}
    chosen = None
    for loc in (7802, 8054):
        ref = reference(loc)
        g, repub = gate(lc, ref)
        d0, _ = daily(lc, ref, "prod_clim_rh")
        res[f"gate_{loc}"] = dict(checks=g, republished=repub, qualifying_days=int(len(d0)), ref_hours=int(len(ref)))
        print(f"gate {loc}: republished={repub} days={len(d0)} " +
              " ".join(f"{k}: r {v['r']:.3f} mad {v['med_abs_diff']:.2f}" for k, v in g.items()), flush=True)
        if chosen is None and not repub and len(d0) >= 60:
            chosen = loc
    res["reference_used"] = chosen
    if chosen is None:
        res["stop"] = "no independent reference with >= 60 qualifying days"
    else:
        ref = reference(chosen)
        for label in ["prod_clim_rh", "hourly_rh", "paper_coef_clim_rh"]:
            d, j = daily(lc, ref, label)
            pt = stats(d); ci = boot(d)
            out = dict(days=int(len(d)), months=int(d.month.nunique()),
                       daily_r=float(d.lab.corr(d.ref)), lab_mean=float(d.lab.mean()), ref_mean=float(d.ref.mean()),
                       R1_level_ratio=[pt[0], ci[0]], R2_swing_ratio=[pt[1], ci[1]], R3_night_mid_diff=[pt[2], ci[2]],
                       night_mid_lab=float((d.lab_night / d.lab_mid).median()),
                       night_mid_ref=float((d.ref_night / d.ref_mid).median()),
                       verdicts=verdicts(ci))
            bins = pd.cut(j.humidity, [-1, 70, 85, 95, 101], labels=["<70", "70-85", "85-95", ">=95"])
            lr = np.log(j[label].clip(lower=0.5) / j.ref)
            out["R4_logratio_by_rh"] = {str(k): [float(v.median()), int(len(v))] for k, v in lr.groupby(bins, observed=True)}
            res[label] = out
            if label == "prod_clim_rh":
                tmp = OUT / "daily.tmp.csv"; d.to_csv(tmp); os.replace(tmp, OUT / "daily.csv")
            print(label, json.dumps({k: out[k] for k in ["days", "daily_r", "R1_level_ratio", "R2_swing_ratio",
                                                          "R3_night_mid_diff", "verdicts"]}), flush=True)
    tmp = OUT / "result.tmp.json"; tmp.write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    os.replace(tmp, OUT / "result.json")


if __name__ == "__main__":
    main()
