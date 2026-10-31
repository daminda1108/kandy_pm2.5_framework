"""reference_equivalent_label_test.py -- plan item 3a (docs/improvement_plan_2026-10-31.md): can a correction fitted ONLY
on the Colombo collocation (PurpleAir 29677 vs the BAM reference, F.162) remove the production label's seasonal and
night distortion, so that a rebuilt anchor (3b) is trained on reference-equivalent labels? Committed before the first run.

Data. Low-cost: PurpleAir 29677 "Gregorys_Road", QC as F.162 (calibrate_fect.add_qc_flags, fault mask). Reference: the
one reference chosen by F.162's gate (OpenAQ 7802; 8054 is its AirNow twin). Hourly pairs, local days (UTC+05:30),
qualifying day = >= 18 paired hours, qualifying month = >= 10 qualifying days (F.162's definitions).

Candidates (hourly, inputs cf_1 = pm2.5_cf_1 and RH = humidity only; NO hour-of-day term, which would carry
Colombo's coastal diurnal cycle into Kandy):
  C0 production   0.524 cf_1 - 0.0852 * 80 + 5.72                       (no fit)
  C1 linear       ref = a + b cf_1 + c RH                                (OLS)
  C2 log-log      log(ref) = a + b log(cf_1 + 1) + c RH + d RH^2        (OLS; prediction exp(.) x smearing factor)
Fits use hours with 0 < ref < 500 and RH < 99. Out-of-fold: leave-one-calendar-month-out (every month is predicted by a
fit that never saw it); C0 needs no fold.

Scores on the out-of-fold daily means (F.162's statistics and 1,000 month-block resamples, seed 0, 95 % intervals):
  E  level-free daily error: mean over days of (log lab - log ref - month mean of the same)^2   (lower is better)
  R2 seasonal swing ratio (monthly max/min, label / reference)
  R3 night (00-04) / midday (12-15) ratio, label minus reference

Rules (fixed now):
  SELECT  among C1, C2 the candidate with the lowest E point value.
  PASS    the selected candidate passes if its R2 interval is NOT entirely above 1.10 (no "inflates") AND its R3 interval
          includes 0 or lies within +/-0.05. PASS -> it is the candidate label for 3b (to be frozen in the amended
          registration); FAIL -> 3b uses the production label with the season taken from B (F.155 construction) only.
  Level is NOT scored: the rebuilt anchor is re-levelled to beta x satellite every year (F.132), and F.162's level does
  not transfer to Kandy (F.131: corrected Akurana vs CEA -5 %).
Supporting only (CEA days seen before; never decides): the selected candidate applied to the FECT raw records
(12451 Akurana, 33495 Hantana), F.163's S1 (Jun-Sep / Nov-Mar ratio) and S3 (swing ratio) vs the CEA station, beside
the production label's values.

Out: data/processed/experiments/reference_label_2026-10-31/result.json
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
sys.path.insert(0, str(REPO / "scripts"))
from calibrate_fect import QC_FAULT_MASK, add_qc_flags, load_sensor_raw  # noqa: E402
import colombo_collocation_check as CC  # noqa: E402
import fect_cea_season_ratio as FS  # noqa: E402

OUT = REPO / "data" / "processed" / "experiments" / "reference_label_2026-10-31"
REF_LOC = 7802
LOCAL = pd.Timedelta(hours=5, minutes=30)
NB, SEED = 1000, 0
NIGHT, MID = range(0, 5), range(12, 16)


def prod(cf1, rh):
    return 0.524 * cf1 - 0.0852 * 80.0 + 5.72


def design(cf1, rh, kind):
    if kind == "C1":
        return np.column_stack([np.ones(len(cf1)), cf1, rh])
    lc = np.log(np.clip(cf1, 0, None) + 1.0)
    return np.column_stack([np.ones(len(cf1)), lc, rh, rh ** 2])


def fit(h, kind):
    X = design(h.cf1.to_numpy(), h.rh.to_numpy(), kind)
    y = h.ref.to_numpy() if kind == "C1" else np.log(h.ref.to_numpy())
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    smear = 1.0 if kind == "C1" else float(np.mean(np.exp(y - X @ beta)))
    return beta, smear


def predict(cf1, rh, kind, beta, smear):
    if kind == "C0":
        return prod(cf1, rh)
    z = design(np.asarray(cf1, float), np.asarray(rh, float), kind) @ beta
    return z if kind == "C1" else np.exp(z) * smear


def colombo_hours():
    lc = CC.lowcost()
    ref = CC.reference(REF_LOC)
    h = pd.DataFrame({"cf1": lc["pm2.5_cf_1"], "rh": lc["humidity"]}).join(ref.rename("ref"), how="inner").dropna()
    h = h[(h.ref > 0) & (h.ref < 500) & (h.rh < 99) & (h.cf1 >= 0)]
    h["tl"] = h.index + LOCAL
    h["month"] = h.tl.dt.to_period("M")
    return h


def oof(h, kind):
    if kind == "C0":
        return pd.Series(prod(h.cf1, h.rh), index=h.index)
    out = pd.Series(np.nan, index=h.index)
    for m in h.month.unique():
        tr, te = h[h.month != m], h.month == m
        beta, smear = fit(tr, kind)
        out[te] = predict(h.cf1[te], h.rh[te], kind, beta, smear)
    return out


def daily(h, lab):
    j = h.assign(lab=lab)
    j["day"] = j.tl.dt.floor("D"); j["hl"] = j.tl.dt.hour
    g = j.groupby("day")
    d = pd.DataFrame({"n": g.size(), "lab": g.lab.mean(), "ref": g.ref.mean()})
    for nm, hrs in [("night", NIGHT), ("mid", MID)]:
        s = j[j.hl.isin(hrs)].groupby("day")
        d[f"lab_{nm}"] = s.lab.mean(); d[f"ref_{nm}"] = s.ref.mean()
    d = d[(d.n >= 18) & (d.lab > 0) & (d.ref > 0)].copy()
    d["month"] = d.index.to_period("M")
    keep = d.groupby("month").size()
    return d[d.month.isin(keep[keep >= 10].index)]


def scores(d):
    lr = np.log(d.lab / d.ref)
    E = float(((lr - lr.groupby(d.month).transform("mean")) ** 2).mean())
    cm = d.groupby(d.index.month)[["lab", "ref"]].mean()
    R2 = float((cm.lab.max() / cm.lab.min()) / (cm.ref.max() / cm.ref.min()))
    dd = (d.lab_night / d.lab_mid - d.ref_night / d.ref_mid).dropna()
    return E, R2, float(dd.median())


def boot(d):
    months = d.month.unique(); rng = np.random.default_rng(SEED)
    by = {m: d[d.month == m] for m in months}
    a = np.array([scores(pd.concat([by[m] for m in rng.choice(months, len(months))])) for _ in range(NB)], float)
    return [[float(np.nanpercentile(a[:, i], 2.5)), float(np.nanpercentile(a[:, i], 97.5))] for i in range(3)]


def passes(ci):
    r2_ok = not (ci[1][0] > 1.10)
    r3_ok = (ci[2][0] <= 0 <= ci[2][1]) or (ci[2][0] >= -0.05 and ci[2][1] <= 0.05)
    return bool(r2_ok and r3_ok), dict(R2_not_inflating=bool(r2_ok), R3_night_ok=bool(r3_ok))


def kandy_support(kind, beta, smear):
    c, _ = FS.load()
    rows = {}
    for sid, name in FS.SENSORS.items():
        raw = add_qc_flags(load_sensor_raw(sid, {12451: "FECT_Akurana", 33495: "FECT_Hantana_TR4"}[sid]))
        raw = raw[(raw.qc_flag & QC_FAULT_MASK) == 0]
        t = raw.datetime_utc.dt.tz_convert("Asia/Colombo").dt.tz_localize(None).dt.floor("h")
        rh = raw.humidity.clip(upper=98.9).fillna(80.0)
        res = {}
        for nm, v in (("production", prod(raw["pm2.5_cf_1"], rh)),
                      ("corrected", predict(raw["pm2.5_cf_1"].to_numpy(), rh.to_numpy(), kind, beta, smear))):
            s = pd.Series(np.asarray(v, float), index=t.to_numpy()).groupby(level=0).mean()
            D = FS.daily(s, c)
            res[nm] = dict(days=int(len(D)), S1=[FS.s1(D), FS.boot(D, FS.s1)], S3=[FS.s3(D), FS.boot(D, FS.s3)])
        rows[name] = res
    return rows


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    h = colombo_hours()
    res = {"reference": REF_LOC, "hours": int(len(h)), "months": int(h.month.nunique()), "candidates": {}}
    for kind in ("C0", "C1", "C2"):
        d = daily(h, oof(h, kind))
        pt, ci = scores(d), boot(d)
        res["candidates"][kind] = dict(days=int(len(d)), E=[pt[0], ci[0]], R2=[pt[1], ci[1]], R3=[pt[2], ci[2]],
                                       pass_=passes(ci))
        print(f"{kind}: days {len(d)}  E {pt[0]:.4f} {ci[0]}  R2 {pt[1]:.2f} {ci[1]}  R3 {pt[2]:+.3f} {ci[2]}", flush=True)
    sel = min(("C1", "C2"), key=lambda k: res["candidates"][k]["E"][0])
    ok, why = res["candidates"][sel]["pass_"]
    beta, smear = fit(h, sel)
    res.update(selected=sel, verdict="PASS" if ok else "FAIL", why=why,
               full_fit=dict(beta=[float(b) for b in beta], smear=smear))
    print(f"selected {sel}: {'PASS' if ok else 'FAIL'} {why}  beta {np.round(beta, 5).tolist()} smear {smear:.4f}")
    res["kandy_support"] = kandy_support(sel, beta, smear)
    print(json.dumps(res["kandy_support"], indent=1))
    tmp = OUT / "result.tmp.json"; tmp.write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    os.replace(tmp, OUT / "result.json")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
