"""exp_physics_2026_10_22.py -- physics-motivated experiments W (washout), S (stability diagnostic), G (gazette rule).
EXPLORATORY. Spec, committed before scoring: docs/spec_physics_experiments_2026-10-22.md (7db1999).
Out: data/processed/decomp/exp_physics_2026_10_22.json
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
import kandy_cea_baseline_tournament as bt                                # noqa: E402
import theory_tests_2026_10_22 as tt                                      # noqa: E402

DEC = REPO / "data" / "processed" / "decomp"
OUT = DEC / "exp_physics_2026_10_22.json"
EPS0 = float(json.loads((DEC / "additive_v3_eps.json").read_text())["eps0"])
DZ = 260.0


def daily_frame():
    d = pd.read_csv(DEC / "kandy_cea_reference_check_daily.csv", parse_dates=["day"]).set_index("day")
    J = d[["obs", "delivered"]].copy()
    Bh = []
    for y in tt.YEARS:
        b = pd.read_parquet(DEC / f"B_background_hourly_{y}_v2.parquet", columns=["datetime_utc", "B"])
        b.index = pd.to_datetime(b.datetime_utc, utc=True).dt.tz_convert(tt.TZ).dt.tz_localize(None)
        Bh.append(b.B)
    B = pd.concat(Bh)
    J["B"] = B.groupby(B.index.floor("D")).mean().reindex(J.index)
    J["R"] = tt.imerg_daily().reindex(J.index)
    return J.dropna()


def washout(J):
    cal, ho = J[J.index <= bt.CAL_END], J[J.index > bt.CAL_END]
    arm = lambda D, lam: D.B + (D.delivered - D.B) * np.exp(-lam * D.R)
    grid = np.round(np.arange(0, 0.2001, 0.001), 3)
    sse = [float(((arm(cal, l) - cal.obs) ** 2).sum()) for l in grid]
    lam = float(grid[int(np.argmin(sse))])
    H = ho.copy(); H["W"] = arm(ho, lam)
    rng = np.random.default_rng(bt.SEED)
    dd = (H.delivered - H.obs) ** 2 - (H.W - H.obs) ** 2            # positive = W better
    b = bt.block_boot_mean(dd.values, rng)
    ci = [float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))]

    def wetdry(D, col):
        a = D[col] / D[col].rolling(31, center=True, min_periods=15).median()
        return float(a[D.R >= 10].median() - a[D.R < 0.5].median())
    full = J.copy(); full["W"] = arm(J, lam)
    out = dict(lambda_per_mm=lam, cal_days=int(len(cal)), held_days=int(len(ho)),
               held_control=bt.stats(H.obs, H.delivered) | {"anomaly_r": bt.anomaly_r(H, "delivered")},
               held_W=bt.stats(H.obs, H.W) | {"anomaly_r": bt.anomaly_r(H, "W")},
               paired_sqerr_advantage=dict(mean=float(dd.mean()), ci95=ci),
               wet_minus_dry=dict(obs=wetdry(full, "obs"), control=wetdry(full, "delivered"), W=wetdry(full, "W")),
               eps_floor_bound=EPS0,
               mean_increment_change=float((full.W - full.delivered).mean()))
    out["adopt"] = bool(lam > 0 and ci[0] > 0)
    return out


def stability(Jh, g):
    g = g.copy()
    t9 = []
    for y in tt.YEARS:
        x = pd.read_parquet(tt.GRID / f"inference_grid_{y}_s12451.parquet", columns=["datetime_utc", "t925_K", "t2m"])
        x.index = pd.to_datetime(x.datetime_utc, utc=True).dt.tz_convert(tt.TZ).dt.tz_localize(None).dt.floor("h")
        t9.append(x[~x.index.duplicated()])
    t9 = pd.concat(t9)
    t2 = t9.t2m.astype(float); t2 = t2 + 273.15 if t2.median() < 100 else t2
    dth = t9.t925_K.astype(float) - t2 + 0.0098 * DZ
    q = Jh.join(dth.rename("dth"), how="left").dropna(subset=["E", "vi", "dth"])
    q = q[q.E > 1].copy()
    q["ly"], q["lv"], q["di"] = np.log(q.E), np.log(1 / q.vi), q.dth
    q["grp"] = q.hour.astype(str) + "_" + q.index.month.astype(str)

    def fit(sub, cols):
        y = sub.ly - sub.groupby("grp").ly.transform("mean")
        X = np.column_stack([sub[c] - sub.groupby("grp")[c].transform("mean") for c in cols])
        b = np.linalg.lstsq(X, y, rcond=None)[0]
        r2 = 1 - float(((y - X @ b) ** 2).sum() / (y ** 2).sum())
        return b, r2
    out = dict(hours=int(len(q)), dtheta_median_night=float(q.dth[q.hour.isin(tt.NIGHT)].median()),
               dtheta_median_midday=float(q.dth[q.hour.isin(tt.MIDDAY)].median()),
               t925_coverage=float(dth.notna().mean()))
    dates = q.day.to_numpy()
    for name, cols in (("vent", ["lv"]), ("inversion", ["di"]), ("both", ["lv", "di"])):
        b, r2 = fit(q, cols)
        ci = [tt.block_boot(dates, lambda i, k=k: float(fit(q.iloc[i], cols)[0][k])) for k in range(len(cols))]
        out[name] = dict(slopes=[float(v) for v in b], ci95=ci, within_r2=r2, cols=cols)
    iv = out["inversion"]
    out["inversion_better"] = bool(iv["ci95"][0] and iv["ci95"][0][0] > 0 and iv["within_r2"] > out["vent"]["within_r2"])
    return out


def gazette(J):
    h = pd.read_csv(tt.CEA, parse_dates=["t_local"])
    h = h[h.t_local.dt.year.isin(list(tt.YEARS))]
    h["t"] = h.t_local.dt.floor("h")
    hh = h.groupby("t").pm2_5.mean().dropna()
    n = hh.groupby(hh.index.floor("D")).count()
    dm = hh.groupby(hh.index.floor("D")).mean()[n >= 18]
    ho = J[J.index > bt.CAL_END].copy()
    G = ho[["delivered"]].join(dm.rename("obs_g"), how="inner").join(ho.obs, how="inner")
    served = G.rename(columns={"obs": "obs_s"})
    a = bt.stats(served.obs_s, served.delivered) | {"anomaly_r": bt.anomaly_r(served.rename(columns={"obs_s": "obs"}), "delivered")}
    b = bt.stats(served.obs_g, served.delivered) | {"anomaly_r": bt.anomaly_r(served.rename(columns={"obs_g": "obs"}).drop(columns="obs_s"), "delivered")}
    alls = bt.stats(ho.obs, ho.delivered)
    return dict(held_days_served_all=int(len(ho)), held_served_all=alls, common_days=int(len(G)),
                served_on_common=a, gazette_on_common=b,
                served_minus_gazette_mean=float((G.obs - G.obs_g).mean()),
                material=bool(abs(a["r"] - b["r"]) > 0.02 or abs(a["bias_pct"] - b["bias_pct"]) > 2))


def main():
    J = daily_frame()
    Jh, M, g = tt.load()
    out = {"spec": "docs/spec_physics_experiments_2026-10-22.md (7db1999)"}
    out["W_washout"] = washout(J)
    print("W", json.dumps(out["W_washout"])[:1500], flush=True)
    out["S_stability"] = stability(Jh, g)
    print("S", json.dumps(out["S_stability"])[:1500], flush=True)
    out["G_gazette"] = gazette(J)
    print("G", json.dumps(out["G_gazette"])[:1500], flush=True)
    tmp = OUT.with_suffix(".tmp.json"); tmp.write_text(json.dumps(out, indent=1), encoding="utf-8"); os.replace(tmp, OUT)


if __name__ == "__main__":
    main()
