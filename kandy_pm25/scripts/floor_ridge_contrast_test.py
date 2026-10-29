"""floor_ridge_contrast_test.py -- is the town-floor vs ridge contrast in Kandy a VENTILATION signal, and how strong
should the model's confinement term be? (2026-10-29; rules written and committed BEFORE the first run.)

Why: on shared days the CEA regulatory station (city centre, Bogambara, ~500 m) reads 1.93x the FECT Hantana sensor
(ridge slope, 738 m) (F.131), while the delivered field puts the two cells only 1.05x apart. Part of that gap may be
siting (town traffic vs a quiet campus) and part ventilation (the floor traps air under a shallow mixed layer). Only the
second belongs in the model's map-wide physics. They are separated by how the contrast moves with mixing height.

Data (hourly, shared hours, both > 1 ug/m3):
  CEA AAQMS PM2.5   data/external/cea/kandy_aqms_hourly.csv (t_local -> UTC, floored to the hour; gotcha #106)
  FECT Hantana      stage1_v3/dataset_v3_hourly.parquet, sensor 33495, pm25_observed (the corrected label)
  model inputs      the delivered field's hourly anchors and mixing height (kandy_webapp/data/scalars_{y}.json, an
                    exact QA-verified copy) and the pattern parts S_emit, c, H_ridge (data/processed/decomp/*.npz)
L_obs = log(CEA / Hantana).  w = clip((H_ridge - BLH) / H_ridge, 0, 1), the model's own trapping index.
Model ratio for confinement strength k: q = B + max(max(T-B,0),eps)*P + min(T-B,0) - max(0, eps-max(T-B,0)),
P = S*(1 + k*w*c) / mean(S*(1 + k*w*c)) (production form); L_mod(k) = log(q_cea / q_han).
Fit: k on a grid 0.00..0.38 step 0.01 (0.38 keeps P >= 0 in every cell at w = 1, since min c = -2.52), minimising
  sum (L_obs - L_mod(k) - d)^2 with a free constant d. The constant absorbs SITING (traffic at the station, sensor
  type); k can only explain the part of the contrast that varies with trapping.
Split: fit on 2020 (calendar year). Held out: 2019, 2021 and 2026 shared hours. 95 % intervals by bootstrap over
  local days (4,000 draws, seed 20261029).

Rules (fixed before running):
  R1 mechanism (fit year): mean L_obs in trapped hours (w >= 0.5) minus mixed hours (w = 0) has a lower bound > 0.
     Fail -> the contrast is not ventilation-linked at this pair; the delivered field is NOT changed.
  R2 transfer (held out): per-day mean squared error of (L_obs - L_mod(k) - d), k_fit (with its d) vs production
     k = 0.15 (with its own d fitted on 2020); adopt only if the paired difference's upper bound < 0.
  R3 guard (no harm at the regulatory station, 2022-2023, the F.132 check years): with k_fit the delivered field's
     CEA-cell daily mean must keep its level bias within +-5 percentage points of production and its daily r within
     -0.02. Fail -> report, do not adopt.
  Adopt (all three pass) -> k_fit replaces 0.15 in M_confinement and the field is rebuilt through the standard chain;
  the webapp says the strength is fitted to one town-ridge pair. If k_fit sits on the grid edge (0.38), say so.
Described, not tested: the hour-of-day profile of L_obs and L_mod; trapped/mixed contrast in held-out years.
Out: data/processed/decomp/floor_ridge_contrast_test.json
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
DEC = REPO / "data" / "processed" / "decomp"
WEB = Path(r"D:/ProjectCD/kandy_webapp/data")
CEA_LL, HAN_LL = (7.2906, 80.6337), (7.265, 80.625)
KGRID = np.round(np.arange(0.0, 0.381, 0.01), 2)
K_PROD, NB, SEED = 0.15, 4000, 20261029


def load_pairs() -> pd.DataFrame:
    c = pd.read_csv(REPO / "data" / "external" / "cea" / "kandy_aqms_hourly.csv",
                    usecols=["pm2_5", "t_local"]).dropna(subset=["pm2_5"])
    c["utc"] = (pd.to_datetime(c.t_local) - pd.Timedelta(hours=5.5)).dt.floor("h")
    d = pd.read_parquet(REPO / "data" / "processed" / "stage1_v3" / "dataset_v3_hourly.parquet",
                        columns=["datetime_utc", "sensor_id", "pm25_observed"]).dropna()
    h = d[d.sensor_id == 33495].copy()
    h["utc"] = pd.to_datetime(h.datetime_utc).dt.tz_localize(None).dt.floor("h")
    m = c.groupby("utc").pm2_5.mean().to_frame("cea").join(h.groupby("utc").pm25_observed.mean().rename("han"), how="inner")
    return m[(m.cea > 1) & (m.han > 1)]


def model_inputs(years):
    meta = json.loads((WEB / "meta.json").read_text(encoding="utf-8"))
    g = meta["grid"]; la, lo = np.array(g["lats"]), np.array(g["lons"])
    idx = lambda ll: int(np.abs(la - ll[0]).argmin() * g["n_lon"] + np.abs(lo - ll[1]).argmin())
    S = np.load(DEC / "S_emit_kandy.npz"); M = np.load(DEC / "M_confinement_kandy.npz")
    s, c, sl = S["S_emit"].astype(float), M["c"].astype(float), S["lats"]
    if sl[0] > sl[-1]:
        s, c = s[::-1], c[::-1]
    rows = []
    for y in years:
        sc = json.loads((WEB / f"scalars_{y}.json").read_text(encoding="utf-8"))
        rows.append(pd.DataFrame({k: sc[k] for k in ("T", "B", "blh")},
                                 index=pd.to_datetime(np.array(sc["hours_utc"]), unit="s")))
    return (pd.concat(rows), s.ravel() / s.mean(), c.ravel(), float(M["H_ridge_m"]), float(meta["eps_floor"]),
            idx(CEA_LL), idx(HAN_LL))


def field_at(X, s, c, H, eps, k, cells):
    """Delivered-field construction at the given cells for confinement strength k (vectorised over hours)."""
    w = np.clip((H - X.blh.to_numpy()) / H, 0, 1)[:, None]
    P = s[None, :] * (1 + k * w * c[None, :])
    P = P / P.mean(axis=1, keepdims=True)
    inc = (X["T"] - X["B"]).to_numpy()[:, None]          # X.T is the transpose (gotcha #88)
    q = X.B.to_numpy()[:, None] + np.maximum(np.maximum(inc, 0), eps) * P[:, cells] + np.minimum(inc, 0) \
        - np.maximum(0, eps - np.maximum(inc, 0))
    return np.maximum(q, 0.1), w[:, 0]


def boot_days(days, vals, rng, stat=np.mean):
    u = np.unique(days); grp = {d: vals[days == d] for d in u}
    out = []
    for _ in range(NB):
        pick = rng.choice(u, len(u))
        out.append(stat(np.concatenate([grp[d] for d in pick])))
    return [round(float(x), 4) for x in np.percentile(out, [2.5, 97.5])]


def main() -> int:
    rng = np.random.default_rng(SEED)
    pairs = load_pairs()
    X, s, c, H, eps, ic, ih = model_inputs(sorted(set(pairs.index.year) | {2022, 2023}))
    J = pairs.join(X, how="inner")
    J["L"] = np.log(J.cea / J.han)
    J["day"] = (J.index + pd.Timedelta(hours=5.5)).floor("D")
    fit, held = J[J.index.year == 2020], J[J.index.year != 2020]
    res = {"rules": "R1-R3 in the docstring", "pairs": int(len(J)), "fit_hours": int(len(fit)), "held_hours": int(len(held)),
           "held_years": sorted(int(y) for y in held.index.year.unique()),
           "median_ratio_obs": round(float(np.exp(J.L.median())), 3)}

    def Lmod(D, k):
        q, w = field_at(D, s, c, H, eps, k, [ic, ih]); return np.log(q[:, 0] / q[:, 1]), w

    # R1 mechanism on the fit year
    _, wf = Lmod(fit, K_PROD)
    tr, mx = wf >= 0.5, wf == 0
    diff = fit.L[tr].mean() - fit.L[mx].mean()
    u = fit.day.unique(); gT = {d: fit.L[tr & (fit.day == d).to_numpy()].to_numpy() for d in u}
    gM = {d: fit.L[mx & (fit.day == d).to_numpy()].to_numpy() for d in u}
    bs = []
    for _ in range(NB):
        pick = rng.choice(u, len(u))
        a, b = np.concatenate([gT[d] for d in pick]), np.concatenate([gM[d] for d in pick])
        if len(a) and len(b): bs.append(a.mean() - b.mean())
    ci = [round(float(x), 4) for x in np.percentile(bs, [2.5, 97.5])]
    res["R1"] = {"trapped_minus_mixed_logratio": round(float(diff), 4), "ci95": ci,
                 "ratio_trapped": round(float(np.exp(fit.L[tr].mean())), 3), "ratio_mixed": round(float(np.exp(fit.L[mx].mean())), 3),
                 "n_trapped": int(tr.sum()), "n_mixed": int(mx.sum()), "pass": bool(ci[0] > 0)}

    # fit k (+ constant d) on 2020
    sse = {}
    for k in KGRID:
        lm, _ = Lmod(fit, k); r = fit.L.to_numpy() - lm; d = r.mean(); sse[float(k)] = (float(((r - d) ** 2).sum()), float(d))
    kfit = min(sse, key=lambda k: sse[k][0]); dfit, dprod = sse[kfit][1], sse[K_PROD][1]
    res["fit"] = {"k_fit": kfit, "on_grid_edge": bool(kfit >= KGRID[-1]), "d_fit": round(dfit, 4), "d_prod": round(dprod, 4),
                  "siting_ratio_at_k_fit": round(float(np.exp(dfit)), 3),
                  "sse_curve": {str(k): round(v[0], 2) for k, v in sse.items() if int(round(k * 100)) % 5 == 0}}

    # R2 transfer on held-out years
    lf, wh = Lmod(held, kfit); lp, _ = Lmod(held, K_PROD)
    ef = (held.L.to_numpy() - lf - dfit) ** 2; ep = (held.L.to_numpy() - lp - dprod) ** 2
    dd = pd.Series(ef - ep, index=held.index).groupby(held.day.to_numpy()).mean()
    ci2 = boot_days(dd.index.to_numpy(), dd.to_numpy(), rng)
    trh, mxh = wh >= 0.5, wh == 0
    res["R2"] = {"mse_k_fit": round(float(ef.mean()), 4), "mse_prod": round(float(ep.mean()), 4),
                 "paired_daily_diff": round(float(dd.mean()), 4), "ci95": ci2, "days": int(len(dd)), "pass": bool(ci2[1] < 0),
                 "held_trapped_minus_mixed_obs": round(float(held.L[trh].mean() - held.L[mxh].mean()), 4) if trh.any() and mxh.any() else None}

    # R3 guard at the regulatory station, 2022-2023 (daily means of the CEA cell)
    cd = pd.read_csv(REPO / "data" / "external" / "cea" / "kandy_aqms_hourly.csv", usecols=["pm2_5", "t_local"]).dropna()
    cd = cd.groupby(pd.to_datetime(cd.t_local).dt.floor("D")).pm2_5.agg(["mean", "size"])
    cd = cd[cd["size"] >= 18]["mean"]
    Y = X[(X.index.year >= 2022) & (X.index.year <= 2023)]
    g3 = {}
    for name, k in (("prod", K_PROD), ("k_fit", kfit)):
        q, _ = field_at(Y, s, c, H, eps, k, [ic])
        dm = pd.Series(q[:, 0], index=(Y.index + pd.Timedelta(hours=5.5)).floor("D")).groupby(level=0).mean()
        jj = pd.concat([dm.rename("m"), cd.rename("o")], axis=1, join="inner")
        jj = jj[(jj.index >= "2022-01-01") & (jj.index < "2024-01-01")]
        g3[name] = {"bias_pct": round(float(100 * (jj.m.mean() / jj.o.mean() - 1)), 2), "daily_r": round(float(jj.m.corr(jj.o)), 4),
                    "days": int(len(jj))}
    ok3 = abs(g3["k_fit"]["bias_pct"] - g3["prod"]["bias_pct"]) <= 5 and g3["k_fit"]["daily_r"] - g3["prod"]["daily_r"] >= -0.02
    res["R3"] = {**g3, "pass": bool(ok3)}

    # described: hour-of-day profile (local)
    hr = (J.index + pd.Timedelta(hours=5.5)).hour
    la, _ = Lmod(J, kfit); lb, _ = Lmod(J, K_PROD)
    res["hourly_ratio"] = {int(h): {"obs": round(float(np.exp(J.L[hr == h].mean())), 3),
                                    "k_fit": round(float(np.exp(la[hr == h].mean() + dfit)), 3),
                                    "prod": round(float(np.exp(lb[hr == h].mean() + dprod)), 3)} for h in range(24)}
    res["model_ratio_no_siting"] = {"prod": round(float(np.exp(lb.mean())), 3), "k_fit": round(float(np.exp(la.mean())), 3)}
    res["verdict"] = ("ADOPT k_fit" if res["R1"]["pass"] and res["R2"]["pass"] and res["R3"]["pass"]
                      else "R1 fail: not ventilation-linked; no change" if not res["R1"]["pass"]
                      else "R2 fail: no held-out gain; no change" if not res["R2"]["pass"] else "R3 fail: harms the station; no change")
    p = DEC / "floor_ridge_contrast_test.json"; tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(res, indent=1), encoding="utf-8"); os.replace(tmp, p)
    print(json.dumps({k: v for k, v in res.items() if k != "hourly_ratio"}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
