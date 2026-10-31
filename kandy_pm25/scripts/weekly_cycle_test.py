"""weekly_cycle_test.py -- give the valley's own increment its measured weekly rhythm: Sundays, Saturdays and public
holidays (incl. the monthly Poya days) by time of day (2026-10-31; plan item 1c; rules written and committed BEFORE the
first run).

Why: F.157 — at the CEA station Sunday mornings are 21 % cleaner than weekday mornings; the field's whole-day weekly
cycle is right but its Sunday-morning drop is under half the measured one (the anchor has day-of-week harmonics but no
day x hour interaction). Regional air has no week, so the change goes on the LOCAL increment only.

Day type: workday; Saturday; rest day = Sunday or a Sri Lankan public holiday (python `holidays`, country LK, which
includes the Full Moon Poya days). Time band (local): night 22-05, morning 06-09, midday 10-16, evening 17-21.
Excluded everywhere (the curfews broke the weekly rhythm): 2020-03-20 -> 2020-06-28, 2021-05-13 -> 2021-06-21,
2021-08-20 -> 2021-10-01.
Field: the delivered additive_v3 q50 at the CEA station cell, its B and its increment inc = q50 - B (scenario loader).
Fit (CEA 2019-01 -> 2021-06): w(type, band) = [station mean(type,band) / station mean(workday,band)] /
  [field mean(type,band) / field mean(workday,band)]; applied to the increment only:
  q50' = B + inc * g,  g = 1 + (w - 1) * mean_q50(type,band) / mean_inc(type,band)   (so the TOTAL moves by w),
  then every band is renormalised so its fit-period mean is unchanged (workdays absorb the difference).
Held out: 2021-07 -> 2023 CEA hours.

Rules (fixed before running)
  R1 adopt if, on held-out data, BOTH: (a) the RMS of log[(field type/band profile) / (station profile)] over the 8
     non-workday cells falls by >= 25 %; (b) the paired daily squared error of log daily means (field vs station) does
     not rise: mean difference <= 0 and its 95 % upper bound (bootstrap over 7-day blocks, 4,000, seed 20261031) < +0.002.
  R2 otherwise no change.
Out: data/processed/decomp/weekly_cycle_test.json (+ the factor table a rebuild would read)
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
import kandy_interval_widen_fit as W        # noqa: E402  (delivered-field loader at the station cell, eps)

DEC = REPO / "data" / "processed" / "decomp"
CURFEW = [("2020-03-20", "2020-06-28"), ("2021-05-13", "2021-06-21"), ("2021-08-20", "2021-10-01")]
BANDS = [("night", list(range(22, 24)) + list(range(0, 6))), ("morning", range(6, 10)), ("midday", range(10, 17)),
         ("evening", range(17, 22))]
NB, SEED = 4000, 20261031


def day_type(idx):
    import holidays
    hol = holidays.country_holidays("LK", years=range(2019, 2027))
    d = pd.DatetimeIndex(idx).normalize()
    rest = np.array([(x.dayofweek == 6) or (x.date() in hol) for x in d])
    sat = (d.dayofweek == 5) & ~rest
    return np.where(rest, "rest", np.where(sat, "saturday", "workday"))


def band_of(idx):
    h = pd.DatetimeIndex(idx).hour
    out = np.empty(len(h), dtype=object)
    for name, hrs in BANDS:
        out[np.isin(h, list(hrs))] = name
    return out


def main() -> int:
    rng = np.random.default_rng(SEED)
    h = pd.read_csv(W.sc.CEA / "kandy_aqms_hourly.csv", parse_dates=["t_local"]).dropna(subset=["pm2_5"])
    h = h[(h.pm2_5 > 0) & (h.pm2_5 < 500)]
    obs = h.groupby(h.t_local.dt.floor("h")).pm2_5.mean().rename("obs")
    D = pd.concat([W.sc.load_year(y, src=DEC, eps0=W.EPS_NOW)[0] for y in W.sc.YEARS])
    q = W.widened_cell(D, 1.0)[["q50"]]
    q["B"] = D.B.to_numpy()
    q = q.join(obs, how="inner").dropna()
    keep = np.ones(len(q), bool)
    for a, b in CURFEW:
        keep &= ~((q.index >= a) & (q.index < pd.Timestamp(b) + pd.Timedelta(days=1)))
    q = q[keep & (q.q50 > 0)]
    q["type"], q["band"] = day_type(q.index), band_of(q.index)
    q["inc"] = (q.q50 - q.B).clip(lower=0)
    fit, held = q[q.index < W.CAL_END], q[q.index >= W.CAL_END]

    # fit w on the calibration period
    S = fit.groupby(["type", "band"]).obs.mean(); F = fit.groupby(["type", "band"]).q50.mean()
    w = {}
    for (t, b) in S.index:
        w[(t, b)] = float((S[(t, b)] / S[("workday", b)]) / (F[(t, b)] / F[("workday", b)]))
    mq = fit.groupby(["type", "band"]).q50.mean(); mi = fit.groupby(["type", "band"]).inc.mean()

    def apply(df):
        g = np.array([1 + (w[(t, b)] - 1) * mq[(t, b)] / max(mi[(t, b)], 1e-6) for t, b in zip(df.type, df.band)])
        new = df.B + df.inc * np.clip(g, 0, None) + (df.q50 - df.B - df.inc)          # (q50 - B - inc) <= 0 part kept
        return new
    fit_new = apply(fit)
    k_band = {b: float(fit.q50[fit.band == b].mean() / fit_new[fit.band == b].mean()) for b, _ in BANDS}

    def adjusted(df):
        return apply(df) * df.band.map(k_band).to_numpy()

    held = held.assign(q50_new=adjusted(held))

    def profile_err(col):
        st = held.groupby(["type", "band"]).obs.mean(); fd = held.groupby(["type", "band"])[col].mean()
        rel = lambda s: s / s.xs("workday", level="type").reindex(s.index.get_level_values("band")).to_numpy()
        r = np.log(rel(fd) / rel(st))
        r = r[r.index.get_level_values("type") != "workday"]
        return float(np.sqrt((r ** 2).mean())), {f"{t}|{b}": round(float(v), 3) for (t, b), v in r.items()}
    e_old, cells_old = profile_err("q50"); e_new, cells_new = profile_err("q50_new")
    d = held.groupby(held.index.floor("D")).agg(o=("obs", "mean"), f=("q50", "mean"), g=("q50_new", "mean"),
                                                n=("obs", "size"))
    d = d[d.n >= 18]
    diff = (np.log(d.o) - np.log(d.g)) ** 2 - (np.log(d.o) - np.log(d.f)) ** 2
    blk = ((d.index - d.index.min()).days // 7).to_numpy()
    groups = [diff.to_numpy()[blk == k] for k in np.unique(blk)]
    bs = [np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))]).mean() for _ in range(NB)]
    ci = [float(x) for x in np.percentile(bs, [2.5, 97.5])]
    ok = (e_new <= 0.75 * e_old) and diff.mean() <= 0 and ci[1] < 0.002
    res = {"rules": "R1/R2 in the docstring", "w": {f"{t}|{b}": round(v, 4) for (t, b), v in w.items()},
           "band_renorm": {k: round(v, 5) for k, v in k_band.items()},
           "held_profile_rms_log": {"old": round(e_old, 4), "new": round(e_new, 4)},
           "held_cells_old": cells_old, "held_cells_new": cells_new,
           "held_daily_sqerr_diff": {"mean": round(float(diff.mean()), 5), "ci95": [round(x, 5) for x in ci],
                                     "days": int(len(d))},
           "hours": {"fit": int(len(fit)), "held": int(len(held))},
           "verdict": "R1 ADOPT weekly factors" if ok else "R2 no change"}
    p = DEC / "weekly_cycle_test.json"; tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(res, indent=1), encoding="utf-8"); os.replace(tmp, p)
    print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
