"""v6h_geoscf_bridge.py -- the frozen GEOS-CF v2 -> v1 bridge for the 2027 V6-H test (review M2, 2026-12-17).

Why: V6-H was trained on GEOS-CF v1 (`NASA/GEOS-CF/v1/rpl/tavg1hr`, band PM25_RH35_GCC). v1 ends 2026-01-02 11:00 UTC;
2027 exists only in v2 (`NASA/GEOS-CF/v2/ana/tavg1hr`, band PM25_RH35). On the Kandy cell over the overlap
(2025-08-04 09:00 -> 2026-01-02 11:00 UTC, 3,624 hours) v2 is 8 % lower on average and has a much weaker daily cycle
(v1 night/midday 3.5, v2 2.2), and GEOS-CF enters V6-H both as the base c_prior = rho*GEOS + b_FECT and through three
derivative features. Raw v2 would therefore change the model's daily cycle, which is what D1 scores.

Candidates (declared before fitting; the choice rule is fixed below):
  Q   global quantile map v2 -> v1: 99 percentiles (1 % steps), linear between them; outside [p1, p99] of the fit
      sample the ratio v1_q/v2_q at p1 (resp. p99) is applied.
  H   log-linear with local-hour intercepts: log v1 = a_h + b log v2 (one slope, 24 intercepts; least squares).
  QH  Q followed by a local-hour ratio r_h = mean(v1)/mean(Q(v2)) over the fit hours of local hour h.
Choice rule: 2-fold cross-validation by alternating ISO weeks (even weeks fit / odd weeks score, and back). Primary
criterion: mean over folds of the hourly RMSE of log(bridged) - log(v1). The candidate with the smallest value is
chosen and refitted on the whole overlap. The local-hour profile error (mean over 24 h of the squared log difference
of mean-1 profiles) is reported beside it, not used for the choice. No CEA value is used anywhere.

Modes
  --fit     writes frozen_v6h/geoscf_bridge_r4.json (refuses to overwrite) with the inputs' sha256, the CV table, the
            chosen candidate and its parameters.
  apply()   importable: bridged series from a v2 hourly series (UTC index), using the frozen JSON.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
SRC = REPO / "data" / "external" / "geos_cf_bridge"
FROZEN_JSON = REPO / "data" / "processed" / "experiments" / "v5_audit_2026-12-15" / "frozen_v6h" / "geoscf_bridge_r4.json"
LOCAL = pd.Timedelta(hours=5, minutes=30)
PCTS = np.arange(1, 100)
V1_LAST_HOUR_UTC = "2026-01-02 11:00"
V2_FIRST_HOUR_UTC = "2025-08-04 09:00"


def sha256(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def local_hour(idx: pd.DatetimeIndex) -> np.ndarray:
    idx = pd.DatetimeIndex(idx)
    if idx.tz is not None:
        idx = idx.tz_convert("UTC").tz_localize(None)
    return (idx + LOCAL).hour.to_numpy()


def load_overlap() -> pd.DataFrame:
    s = {v: pd.read_csv(SRC / f"{v}_kandy_hourly.csv", parse_dates=["datetime_utc"]).set_index("datetime_utc").pm25
         for v in ("v1", "v2")}
    J = pd.concat([s["v1"].rename("v1"), s["v2"].rename("v2")], axis=1).dropna()
    return J[(J > 0).all(axis=1)]


# ---------- candidates ----------
def fit_Q(v2, v1):
    return {"q_v2": np.percentile(v2, PCTS).tolist(), "q_v1": np.percentile(v1, PCTS).tolist()}


def apply_Q(p, x):
    x = np.asarray(x, float); q2, q1 = np.asarray(p["q_v2"]), np.asarray(p["q_v1"])
    y = np.interp(x, q2, q1)
    y = np.where(x < q2[0], x * q1[0] / q2[0], y)
    return np.where(x > q2[-1], x * q1[-1] / q2[-1], y)


def fit_H(v2, v1, hr):
    X = np.column_stack([np.eye(24)[hr], np.log(v2)])
    coef = np.linalg.lstsq(X, np.log(v1), rcond=None)[0]
    return {"a_h": coef[:24].tolist(), "b": float(coef[24])}


def apply_H(p, x, hr):
    return np.exp(np.asarray(p["a_h"])[hr] + p["b"] * np.log(np.asarray(x, float)))


def fit_QH(v2, v1, hr):
    p = fit_Q(v2, v1); q = apply_Q(p, v2)
    r = pd.Series(v1).groupby(hr).mean() / pd.Series(q).groupby(hr).mean()
    p["r_h"] = r.reindex(range(24)).tolist()
    return p


def apply_QH(p, x, hr):
    return apply_Q(p, x) * np.asarray(p["r_h"])[hr]


FIT = {"Q": lambda v2, v1, hr: fit_Q(v2, v1), "H": fit_H, "QH": fit_QH}
APPLY = {"Q": lambda p, x, hr: apply_Q(p, x), "H": apply_H, "QH": apply_QH}


def profile_err(y, v1, hr):
    a = pd.Series(y).groupby(hr).mean(); b = pd.Series(v1).groupby(hr).mean()
    return float(np.mean((np.log(a / a.mean()) - np.log(b / b.mean())) ** 2))


def cross_validate(J: pd.DataFrame) -> dict:
    hr = local_hour(J.index); wk = J.index.isocalendar().week.to_numpy() % 2
    out = {}
    for c in ("Q", "H", "QH"):
        rm, pe = [], []
        for f in (0, 1):
            tr, te = wk == f, wk != f
            p = FIT[c](J.v2.to_numpy()[tr], J.v1.to_numpy()[tr], hr[tr])
            y = APPLY[c](p, J.v2.to_numpy()[te], hr[te])
            rm.append(float(np.sqrt(np.mean((np.log(y) - np.log(J.v1.to_numpy()[te])) ** 2))))
            pe.append(profile_err(y, J.v1.to_numpy()[te], hr[te]))
        out[c] = {"cv_log_rmse": float(np.mean(rm)), "cv_profile_err": float(np.mean(pe))}
    raw = np.sqrt(np.mean((np.log(J.v2) - np.log(J.v1)) ** 2))
    out["raw_v2"] = {"cv_log_rmse": float(raw), "cv_profile_err": profile_err(J.v2.to_numpy(), J.v1.to_numpy(), hr)}
    return out


def fit(write=True) -> dict:
    if write and FROZEN_JSON.exists():
        raise SystemExit(f"{FROZEN_JSON.name} exists: the bridge is frozen once")
    J = load_overlap()
    cv = cross_validate(J)
    chosen = min(("Q", "H", "QH"), key=lambda c: cv[c]["cv_log_rmse"])
    hr = local_hour(J.index)
    par = FIT[chosen](J.v2.to_numpy(), J.v1.to_numpy(), hr)
    y = APPLY[chosen](par, J.v2.to_numpy(), hr)
    rec = {"created": pd.Timestamp.now(tz="Asia/Colombo").isoformat(), "revision": "r4",
           "v1": {"collection": "NASA/GEOS-CF/v1/rpl/tavg1hr", "band": "PM25_RH35_GCC", "last_hour_utc": V1_LAST_HOUR_UTC},
           "v2": {"collection": "NASA/GEOS-CF/v2/ana/tavg1hr", "band": "PM25_RH35", "first_hour_utc": V2_FIRST_HOUR_UTC},
           "geometry": "KANDY_PINN_BBOX mean, scale 27750 m (as the training pull)",
           "overlap_utc": [str(J.index.min()), str(J.index.max())], "overlap_hours": int(len(J)),
           "inputs_sha256": {f"{v}_kandy_hourly.csv": sha256(SRC / f"{v}_kandy_hourly.csv") for v in ("v1", "v2")},
           "script_sha256": sha256(Path(__file__)),
           "choice_rule": "2-fold CV by alternating ISO week; minimum mean hourly log RMSE vs v1",
           "cv": cv, "chosen": chosen, "params": par,
           "in_sample": {"mean_v1": float(J.v1.mean()), "mean_v2": float(J.v2.mean()), "mean_bridged": float(y.mean()),
                         "profile_err_raw": profile_err(J.v2.to_numpy(), J.v1.to_numpy(), hr),
                         "profile_err_bridged": profile_err(y, J.v1.to_numpy(), hr)},
           "use": "every GEOS-CF hour from the v2 collection is bridged before c_prior and the derivative features "
                  "(dt_1h, dt_3h, anom_24h) are computed; v1 hours are used as they are; the blend comparator uses the "
                  "same bridged series"}
    if write:
        t = FROZEN_JSON.with_name(FROZEN_JSON.name + ".tmp"); t.write_text(json.dumps(rec, indent=1)); os.replace(t, FROZEN_JSON)
        print("bridge sha256", sha256(FROZEN_JSON))
    return rec


def load_frozen(expected_sha: str | None = None) -> dict:
    if expected_sha is not None and sha256(FROZEN_JSON) != expected_sha:
        raise SystemExit(f"bridge JSON sha {sha256(FROZEN_JSON)} != frozen {expected_sha}")
    return json.loads(FROZEN_JSON.read_text())


def apply(v2: pd.Series, rec: dict | None = None) -> pd.Series:
    """bridged v1-equivalent series from a v2 hourly series with a UTC DatetimeIndex (naive = UTC)."""
    rec = rec or load_frozen()
    x = v2.astype(float)
    ok = x.notna() & (x > 0)
    out = pd.Series(np.nan, index=x.index)
    out[ok] = APPLY[rec["chosen"]](rec["params"], x[ok].to_numpy(), local_hour(x.index[ok]))
    out[x.notna() & (x <= 0)] = 0.0
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--fit", action="store_true"); ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    r = fit(write=a.fit and not a.dry)
    print(json.dumps({k: r[k] for k in ("overlap_utc", "overlap_hours", "cv", "chosen", "in_sample")}, indent=1))
