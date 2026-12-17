"""fusion_proto.py -- EXPLORATORY stress test of the k = 1 arms (M_1, R_1, X_1) and the lambda learner, on the OLD
spent frames, using the F1 out-of-network predictions written by f1_proto.py. Not a Paper 1 v2 finding.

Per city, P seeded partitions: truth = equal-weight mean of 3 random stations (day valid if >= 2 report; the plan
asks 3, relaxed here because old frames are thin), input = 1 random station from the rest.
  M1  input station on day t; R1 on gap days
  R1  log y = log max(F,1) + n/(n+14) * median_{[t-90,t-1] valid}(log M - log max(F,1))   (strictly < t)
  X1  lambda*M1 + (1-lambda)*R1 on valid days, R1 on gap days
lambda: grid 0..1 step 0.02, minimising the city-weighted mean of per-city MSE/MSE_F (scale-free) over the
training cities (other networks, > 300 km), i.e. LONO like the plan; compared with the in-sample lambda.
Also: F = F0 (raw CAMS) inside R, the level bias of the log-median recalibration, gap behaviour, synthetic
120-day outage.

Out: data/processed/modular/p1v2_f1_proto_exploratory/fusion_{percity.csv,summary.json}
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "data" / "processed" / "modular" / "p1v2_f1_proto_exploratory"
sys.path.insert(0, str(Path(__file__).parent))
from f1_proto import SEED0, hav  # noqa: E402

GRID = np.round(np.arange(0, 1.0001, 0.02), 2)


def recal(F, M, n0=14, win=90):
    """Forward-only R: uses M on days strictly before t (calendar window), F on day t."""
    lF = np.log(np.maximum(F.to_numpy(), 1.0))
    d = pd.Series(np.log(np.maximum(M.to_numpy(), 1e-3)) - lF, index=F.index)   # NaN where M missing
    ok = d.notna().astype(float)
    # rolling over calendar days; shift(1) => strictly before t
    dd = d.copy()
    med = dd.rolling(f"{win}D", min_periods=1).median().shift(1)
    n = ok.rolling(f"{win}D", min_periods=1).sum().shift(1).fillna(0)
    beta = (n / (n + n0)) * med.fillna(0)
    # sensitivity: hold the last estimated beta through an outage instead of decaying to raw F
    bh = beta.where(n > 0).ffill().fillna(0)
    return np.exp(lF + beta.to_numpy()), n.to_numpy(), np.exp(lF + bh.to_numpy())


def city_series(st, c, F, rng):
    s = st[st.city == c]
    ids = np.array(sorted(s.station_id.unique()))
    if len(ids) < 4:
        return None
    rng.shuffle(ids)
    w = s.pivot_table(index="date", columns="station_id", values="pm25")
    tr = w[ids[:3]]
    truth = tr.mean(axis=1).where(tr.notna().sum(axis=1) >= 2)
    inp = w[ids[3]]
    f = F[F.city == c].set_index("date")
    idx = pd.date_range(f.index.min(), f.index.max(), freq="D")
    fr = pd.DataFrame({"F1": f.F1.reindex(idx), "F0": f.F0.reindex(idx),
                       "truth": truth.reindex(idx), "M": inp.reindex(idx)})
    fr[["F1", "F0"]] = fr[["F1", "F0"]].ffill().bfill()
    return fr


def arms(fr, Fcol, outage=None):
    M = fr.M.copy()
    if outage is not None:
        M[outage] = np.nan
    R, n, Rh = recal(fr[Fcol], M)
    Mv = np.where(M.notna(), M, R)
    return pd.DataFrame({"truth": fr.truth.to_numpy(), "F": fr[Fcol].to_numpy(), "M": Mv, "R": R,
                         "valid": M.notna().to_numpy(), "n": n, "Rh": Rh}, index=fr.index)


def main():
    P = pd.read_parquet(OUT / "preds.parquet")
    P["date"] = pd.to_datetime(P.date)
    st = pd.read_parquet(OUT / "stations.parquet")
    st = st[(st.pm25 > 0) & (st.pm25 <= 500)]
    rng = np.random.default_rng(SEED0)
    cm = P.groupby("city").agg(net=("network", "first"), region=("region", "first")).reset_index()
    frm = pd.read_parquet(OUT / "frame.parquet").groupby("city")[["lat", "lon"]].first()
    cm = cm.join(frm, on="city")
    rows, store = [], {}
    for part in range(3):
        for c in cm.city:
            fr = city_series(st, c, P, rng)
            if fr is None:
                continue
            A = arms(fr, "F1"); A0 = arms(fr, "F0")
            A = A[A.index >= A.index.min() + pd.Timedelta(days=30)]          # burn-in, all arms
            A0 = A0.loc[A.index]
            sc = A.truth.notna()
            if sc.sum() < 100:
                continue
            store[(part, c)] = (A[sc], A0[sc])
    print(f"{len(store)} city-partitions")

    def mse(x, y):
        return float(np.mean((x - y) ** 2))

    def lam_curve(keys):
        # scale-free objective: mean over cities of MSE(X_lambda)/MSE(F)
        tot = np.zeros(len(GRID)); k = 0
        for key in keys:
            A, _ = store[key]
            mf = mse(A.F, A.truth)
            Xv = [np.where(A.valid, l * A.M + (1 - l) * A.R, A.R) for l in GRID]
            tot += np.array([mse(x, A.truth) / mf for x in Xv]); k += 1
        return tot / max(k, 1)

    keys_all = list(store)
    lam_in = GRID[np.argmin(lam_curve(keys_all))]
    D = pd.DataFrame(hav(cm.lat.values[:, None], cm.lon.values[:, None], cm.lat.values[None], cm.lon.values[None]),
                     index=cm.city, columns=cm.city)
    lam_lono = {}
    for n in sorted(cm.net.unique()):
        tgt = cm.city[cm.net == n]
        dmin = D.loc[:, tgt].min(axis=1)
        trc = set(cm.city[(cm.net != n).values & (dmin.values > 300)])
        lam_lono[n] = GRID[np.argmin(lam_curve([k for k in keys_all if k[1] in trc]))]
    for (part, c), (A, A0) in store.items():
        n = cm.set_index("city").net[c]
        l = lam_lono[n]
        X = np.where(A.valid, l * A.M + (1 - l) * A.R, A.R)
        Xin = np.where(A.valid, lam_in * A.M + (1 - lam_in) * A.R, A.R)
        best = GRID[np.argmin([mse(np.where(A.valid, g * A.M + (1 - g) * A.R, A.R), A.truth) for g in GRID])]
        mF = mse(A.F, A.truth); mF0 = mse(A0.F, A0.truth)
        r = dict(part=part, city=c, network=n, region=cm.set_index("city").region[c], n=len(A),
                 gap_share=float((~A.valid).mean()),
                 th_F1_vs_F0=np.log(mF / mF0),
                 th_M=np.log(mse(A.M, A.truth) / mF), th_R=np.log(mse(A.R, A.truth) / mF),
                 th_X=np.log(mse(X, A.truth) / mF), th_X_insample=np.log(mse(Xin, A.truth) / mF),
                 th_R_F0_vs_R_F1=np.log(mse(A0.R, A0.truth) / mse(A.R, A.truth)),
                 lam_lono=l, lam_city_oracle=best,
                 level_R=float(A.R.mean() / A.truth.mean()), level_M=float(A.M.mean() / A.truth.mean()),
                 level_F=float(A.F.mean() / A.truth.mean()),
                 mse_X_gapdays=mse(X[~A.valid.to_numpy()], A.truth[~A.valid]) if (~A.valid).sum() > 5 else np.nan,
                 mse_X_validdays=mse(X[A.valid.to_numpy()], A.truth[A.valid]))
        rows.append(r)
    C = pd.DataFrame(rows)

    # synthetic outage: knock out the input for 120 days in the middle, measure R's decay to raw F
    oc = []
    for (part, c), (A, A0) in list(store.items())[: 3 * 119: 3]:
        fr = city_series(st, c, P, np.random.default_rng(SEED0 + 7))
        if fr is None or len(fr) < 400:
            continue
        mid = fr.index[len(fr) // 2]
        out = (fr.index >= mid) & (fr.index < mid + pd.Timedelta(days=120))
        B = arms(fr, "F1", outage=out)
        Bo = arms(fr, "F1")
        seg = B[out & fr.truth.notna().to_numpy()]
        so = Bo[out & fr.truth.notna().to_numpy()]
        if len(seg) < 60:
            continue
        early, late = seg.iloc[:30], seg.iloc[-30:]
        oc.append(dict(city=c, mse_R_out_first30=mse(early.R, early.truth), mse_R_out_last30=mse(late.R, late.truth),
                       mse_Rhold_out_last30=mse(late.Rh, late.truth),
                       mse_F_out_last30=mse(late.F, late.truth), mse_M_no_outage_last30=mse(so.loc[late.index].M, late.truth),
                       n_at_end=float(seg.n.iloc[-1])))
    O = pd.DataFrame(oc)
    g = lambda s: dict(median=float(s.median()), q25=float(s.quantile(.25)), q75=float(s.quantile(.75)))
    Cm = C.groupby("city").mean(numeric_only=True)
    summ = dict(label="EXPLORATORY -- old spent frames; never a finding",
                lam_insample=float(lam_in), lam_lono=dict(min=float(min(lam_lono.values())),
                                                         max=float(max(lam_lono.values())),
                                                         values={k: float(v) for k, v in lam_lono.items()}),
                lam_city_oracle=g(Cm.lam_city_oracle),
                th_M=g(Cm.th_M), th_R=g(Cm.th_R), th_X=g(Cm.th_X), th_X_insample=g(Cm.th_X_insample),
                X_minus_M=g(Cm.th_X - Cm.th_M), Xin_minus_Xlono=g(Cm.th_X_insample - Cm.th_X),
                R_F0_vs_R_F1=g(Cm.th_R_F0_vs_R_F1), F1_vs_F0=g(Cm.th_F1_vs_F0),
                level_R=g(Cm.level_R), level_M=g(Cm.level_M), level_F=g(Cm.level_F),
                gap_share=g(Cm.gap_share),
                outage=O.median(numeric_only=True).to_dict() if len(O) else {},
                by_region=Cm.join(cm.set_index("city").region).groupby("region")[
                    ["th_M", "th_R", "th_X", "th_F1_vs_F0", "lam_city_oracle"]].median().round(3).to_dict())
    C.to_csv(OUT / "fusion_percity.csv", index=False)
    tmp = OUT / "fusion_summary.json.tmp"
    tmp.write_text(json.dumps(summ, indent=1), encoding="utf-8"); os.replace(tmp, OUT / "fusion_summary.json")
    print(json.dumps({k: v for k, v in summ.items() if k not in ("lam_lono", "by_region")}, indent=1))
    print(json.dumps(summ["by_region"], indent=1))


if __name__ == "__main__":
    main()
