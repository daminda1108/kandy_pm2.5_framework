"""v6_nights.py -- implements docs/spec_v6_nights_2026-12-15.md (sha in SPEC_SHA256.txt).

C-L label form chosen on Colombo only (L0 V5 linear, L1 kappa-Koehler, L2 interaction; extrapolation rule).
C-H nested hour calibration from FECT labels. Arms V6, V6-L, V6-H scored once on CEA 2019-2023.
Writes only to data/processed/experiments/v5_audit_2026-12-15/v6/.
"""
from __future__ import annotations

import glob
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import least_squares

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO)); sys.path.insert(0, str(REPO / "scripts"))
import colombo_collocation_check as CC                                       # noqa: E402
import v5_corrected_rebuild as V                                             # noqa: E402
import v5_seeds_forward as A                                                 # noqa: E402
from src.stage1_satml.data.calibrate_fect import CLIM_RH_KANDY, barkjohn    # noqa: E402
from src.stage1_satml.evaluation.compare_senarathna_v3 import SENARATHNA_HOURLY  # noqa: E402

OUT = V.EXP / "v6"


# ── C-L label forms ──────────────────────────────────────────────────────────────────────────────────────
def colombo_frame():
    lc = CC.lowcost(); ref = CC.reference(7802)
    era = pd.concat([pd.read_csv(f, parse_dates=["datetime"]) for f in sorted(glob.glob(str(REPO / "data/raw/era5_colombo/colombo_era5_*.csv")))])
    era = era.drop_duplicates("datetime").set_index("datetime"); era["rh"] = V.rh_from(era.temperature_2m, era.dewpoint_temperature_2m)
    h = pd.DataFrame({"cf1": lc["pm2.5_cf_1"]}).join(ref.rename("ref"), how="inner").join(era.rh, how="inner").dropna()
    h = h[(h.ref > 0) & (h.ref < 500) & (h.cf1 >= 0)]
    h["month"] = (h.index + V.LOCAL).to_period("M")
    return h


def make_form(name, clip):
    lo, hi = clip
    if name == "L0":
        X = lambda cf, rh: np.column_stack([np.ones(len(cf)), cf, np.clip(rh, lo, hi)])
        fitf = lambda cf, rh, y: np.linalg.lstsq(X(cf, rh), y, rcond=None)[0]
        pred = lambda p, cf, rh: X(cf, rh) @ p
    elif name == "L2":
        X = lambda cf, rh: np.column_stack([np.ones(len(cf)), cf, np.clip(rh, lo, hi), cf * np.clip(rh, lo, hi)])
        fitf = lambda cf, rh, y: np.linalg.lstsq(X(cf, rh), y, rcond=None)[0]
        pred = lambda p, cf, rh: X(cf, rh) @ p
    else:  # L1 kappa-Koehler
        def pred(p, cf, rh):
            w = np.minimum(rh, 98.0) / 100.0
            return (p[0] + p[1] * cf) / (1.0 + p[2] * w / (1.0 - w))

        def fitf(cf, rh, y):
            r = least_squares(lambda p: pred(p, cf, rh) - y, x0=[2.0, 0.5, 0.1], bounds=([-50, 0, 0], [50, 5, 3]))
            return r.x
    return fitf, pred


def choose_label(h):
    clip = tuple(np.percentile(h.rh, [1, 99]))
    rep = {}
    for nm in ("L0", "L1", "L2"):
        fitf, pred = make_form(nm, clip)
        cf, rh, y = h.cf1.to_numpy(), h.rh.to_numpy(), h.ref.to_numpy()
        lo_m = h.rh <= 90
        p = fitf(cf[lo_m], rh[lo_m], y[lo_m]); te = (~lo_m) & (h.ref > 2)
        px = np.clip(pred(p, cf[te], rh[te]), 0.1, None)
        ext = float(np.mean((np.log(px) - np.log(y[te])) ** 2))
        ext_bias = float(np.mean(np.log(px) - np.log(y[te])))
        oof = np.full(len(h), np.nan)
        for m in h.month.unique():
            tr = (h.month != m).to_numpy(); pm = fitf(cf[tr], rh[tr], y[tr]); oof[~tr] = pred(pm, cf[~tr], rh[~tr])
        rmse = float(np.sqrt(np.mean((oof - y) ** 2)))
        pall = fitf(cf, rh, y)
        hl = (h.index + V.LOCAL).hour; day = (h.index + V.LOCAL).floor("D")
        lab = pd.Series(oof, index=h.index)
        nmr = lambda s: float(s[s.index.isin(range(5))].mean() / s[s.index.isin(range(12, 16))].mean())
        nl = (lab / lab.groupby(day).transform("mean")).groupby(hl).mean(); nr = (h.ref / h.ref.groupby(day).transform("mean")).groupby(hl).mean()
        hb = pd.cut(h.rh, [0, 80, 90, 94.4, 101])
        rep[nm] = {"extrap_msle_rh_gt90": round(ext, 5), "extrap_logbias": round(ext_bias, 4), "lomo_rmse": round(rmse, 3),
                   "params_all": [float(v) for v in pall], "lomo_night_mid_label": round(nmr(nl), 3), "night_mid_ref": round(nmr(nr), 3),
                   "lomo_ratio_by_rh": {str(k): round(float(g.sum() / h.ref[g.index].sum()), 3) for k, g in lab.groupby(hb, observed=True)}}
    order = sorted(rep, key=lambda k: rep[k]["extrap_msle_rh_gt90"])
    chosen = next(k for k in order if rep[k]["lomo_rmse"] <= 1.05 * rep["L0"]["lomo_rmse"])
    return chosen, clip, rep


def kandy_labels(form, clip, params):
    d = pd.read_parquet(V.EXP / "dataset_v5_hourly.parquet").dropna(subset=["residual_target"]).reset_index(drop=True)
    d["datetime_utc"] = pd.to_datetime(d.datetime_utc, utc=True)
    b0, b1 = barkjohn(0.0, CLIM_RH_KANDY), barkjohn(1.0, CLIM_RH_KANDY)
    cf1 = ((d.pm25_observed - b0) / (b1 - b0)).to_numpy(); rh = V.rh_from(d.t2m, d.d2m)
    _, pred = make_form(form, clip)
    d["label"] = pred(np.asarray(params), cf1, rh)
    return d.dropna(subset=["label"]).reset_index(drop=True)


# ── C-H nested hour factors ─────────────────────────────────────────────────────────────────────────────
def window_mask(d, years):
    m = np.zeros(len(d), bool)
    for y in years:
        a = pd.Timestamp(f"{y}-01-01", tz="UTC") - pd.Timedelta(days=14); b = pd.Timestamp(f"{y + 1}-01-01", tz="UTC") + pd.Timedelta(days=14)
        m |= ((d.datetime_utc >= a) & (d.datetime_utc < b)).to_numpy()
    return m


def in_year(d, y):
    return ((d.datetime_utc >= pd.Timestamp(f"{y}-01-01", tz="UTC")) & (d.datetime_utc < pd.Timestamp(f"{y + 1}-01-01", tz="UTC"))).to_numpy()


def hour_factor(fo):
    """fo: t, sensor, obs, mid. Daily-normalised label/prediction ratio by local hour."""
    f = fo.copy(); tl = pd.to_datetime(f.t, utc=True).dt.tz_convert(V.TZ); f["h"] = tl.dt.hour; f["day"] = tl.dt.floor("D")
    g = f.groupby(["sensor", "day"]); f["n"] = g.obs.transform("size")
    f = f[(f.n >= 18) & (f.obs > 0) & (f.mid > 0)]
    on = f.obs / f.groupby(["sensor", "day"]).obs.transform("mean"); mn = f.mid / f.groupby(["sensor", "day"]).mid.transform("mean")
    F = on.groupby(f.h).mean() / mn.groupby(f.h).mean()
    return F.reindex(range(24)).fillna(1.0).to_dict()


def inner_factor(d, col, y):
    parts = []
    for z in V.YEARS:
        if z == y:
            continue
        m = A.train(d[~window_mask(d, [y, z])], col, 1); te = d[in_year(d, z)]
        if len(te) == 0:
            continue
        _, mid, _ = V.predict(m, te)
        parts.append(pd.DataFrame({"t": te.datetime_utc.values, "sensor": te.sensor_id.values, "obs": te[col].values, "mid": mid}))
    return hour_factor(pd.concat(parts, ignore_index=True))


def apply_factor(S, F):
    S = S.copy(); h = pd.to_datetime(S.t, utc=True).dt.tz_convert(V.TZ).dt.hour; f = h.map(F).to_numpy(); m0 = S.mid.mean()
    S[["lo", "mid", "hi"]] = S[["lo", "mid", "hi"]].mul(f, axis=0); S[["lo", "mid", "hi"]] *= m0 / S.mid.mean()
    return S


def outer(d, col, grids):
    grid, fo = {}, {}
    for y in V.YEARS:
        tr = d[~window_mask(d, [y])]; te = d[in_year(d, y)]; gp, fp = [], []
        for s in A.SEEDS:
            m = A.train(tr, col, s)
            gp.append(pd.DataFrame(dict(zip(("lo", "mid", "hi"), V.predict(m, grids[y])))).assign(t=grids[y].datetime_utc.values))
            fp.append(pd.DataFrame(dict(zip(("lo", "mid", "hi"), V.predict(m, te)))).assign(t=te.datetime_utc.values))
        grid[y] = A.mean_frames([g[["t", "lo", "mid", "hi"]] for g in gp])
        f = A.mean_frames([g[["t", "lo", "mid", "hi"]] for g in fp]); f["sensor"] = te.sensor_id.values; f["obs"] = te[col].values; fo[y] = f
    return grid, fo


def main():
    OUT.mkdir(parents=True, exist_ok=True); res = {"spec": (V.EXP / "SPEC_SHA256.txt").read_text().strip().splitlines()}
    rng = np.random.default_rng(V.SEED + 2)
    h = colombo_frame(); chosen, clip, rep = choose_label(h)
    res["label_selection"] = {"chosen": chosen, "clip": clip, "forms": rep}; print("label", chosen, json.dumps(rep), flush=True)
    grids = {y: pd.read_parquet(V.GRIDS / f"inference_grid_{y}_s12451.parquet") for y in V.YEARS}
    for g in grids.values():
        g["datetime_utc"] = pd.to_datetime(g.datetime_utc, utc=True)

    # V5-label arm (for V6-H): outer = A1 seeds, inner factors here
    d5 = V.kandy_frame(V.colombo_fit()).rename(columns={"label_v5": "label"})
    arms = {}
    if chosen == "L0":
        dL = d5
    else:
        dL = kandy_labels(chosen, clip, rep[chosen]["params_all"])
    res["label_means"] = {str(s): round(float(g.label.mean()), 2) for s, g in dL.groupby("sensor_id")}
    cache = OUT / f"outer_{chosen}.parquet"
    if chosen != "L0":
        if cache.exists():
            allg = pd.read_parquet(cache); allf = pd.read_parquet(OUT / f"outerfect_{chosen}.parquet")
            gridL = {y: allg[allg.y == y].drop(columns="y").reset_index(drop=True) for y in V.YEARS}
            foL = {y: allf[allf.y == y].drop(columns="y").reset_index(drop=True) for y in V.YEARS}
        else:
            gridL, foL = outer(dL, "label", grids)
            pd.concat([g.assign(y=y) for y, g in gridL.items()]).to_parquet(cache)
            pd.concat([g.assign(y=y) for y, g in foL.items()]).to_parquet(OUT / f"outerfect_{chosen}.parquet")
    # V5 outer from A1
    s5 = A.mean_frames([pd.read_parquet(V.EXP / "a1" / f"loyo_seed{s}.parquet") for s in A.SEEDS]); s5["t"] = pd.to_datetime(s5.t, utc=True)
    f5 = A.mean_frames([pd.read_parquet(V.EXP / "a1" / f"fectoof_seed{s}.parquet") for s in A.SEEDS]); f5["t"] = pd.to_datetime(f5.t, utc=True)
    grid5 = {y: s5[s5.t.dt.year == y].reset_index(drop=True) for y in V.YEARS}
    fo5 = {y: f5[f5.t.dt.year == y].reset_index(drop=True) for y in V.YEARS}
    if chosen == "L0":
        gridL, foL = grid5, fo5

    factors = {}
    for nm, dd, G, FO in (("V5label", d5, grid5, fo5), (chosen, dL, gridL, foL)):
        if nm in factors:
            continue
        fp = OUT / f"factors_{nm}.json"
        if fp.exists():
            factors[nm] = {int(k): {int(a): b for a, b in v.items()} for k, v in json.loads(fp.read_text()).items()}
        else:
            factors[nm] = {y: inner_factor(dd, "label", y) for y in V.YEARS}; fp.write_text(json.dumps(factors[nm]))
        print("factors", nm, flush=True)
    res["hour_factors"] = {k: {str(y): {str(hh): round(v, 3) for hh, v in F.items()} for y, F in fs.items()} for k, fs in factors.items()}

    def build(G, FO, F):
        g = pd.concat([apply_factor(G[y], F[y]) if F else G[y] for y in V.YEARS], ignore_index=True)
        fo = pd.concat([apply_factor(FO[y], F[y]) if F else FO[y] for y in V.YEARS], ignore_index=True)
        ks = V.conformal_k(fo); return V.post(g, "C8", ks), fo, ks
    variants = {"V5_seedmean": build(grid5, fo5, None), "V6-H": build(grid5, fo5, factors["V5label"]),
                "V6-L": build(gridL, foL, None), "V6": build(gridL, foL, factors[chosen])}

    oh = V.cea_hourly(); od = V.daily(oh)
    G = pd.concat([grids[y][["datetime_utc", "cams_pm25_raw"]] for y in V.YEARS]).rename(columns={"datetime_utc": "t"})
    cams = V.daily(V.to_local(G, "cams_pm25_raw"))
    v5d = V.daily(V.to_local(variants["V5_seedmean"][0], "mid"))
    nmr = lambda s: float(s[s.index.isin(range(5))].mean() / s[s.index.isin(range(12, 16))].mean())
    sc = {}
    for nm, (S, fo, ks) in variants.items():
        xh = V.to_local(S, "mid"); xd = V.daily(xh)
        r = {w: V.metrics(xd[(xd.index >= a) & (xd.index <= b)], od) for w, (a, b) in V.WIN.items()}
        r["diurnal"] = V.diurnal(xh, oh); r["coverage"] = V.coverage(S, oh); r["conformal_k"] = ks
        r["primary_abs_log_night_gap"] = round(abs(float(np.log(r["diurnal"]["night_mid_model"] / r["diurnal"]["night_mid_obs"]))), 4)
        r["E1_vs_CAMS"] = {w: V.paired(xd[(xd.index >= a) & (xd.index <= b)], cams, od, rng) for w, (a, b) in V.WIN.items()}
        r["paired_vs_V5"] = V.paired(xd, v5d, od, rng)
        k19 = xh[xh.index.year == 2019]; kh = np.array([SENARATHNA_HOURLY[k] for k in sorted(SENARATHNA_HOURLY)], float)
        r["koala_diurnal_r"] = round(float(np.corrcoef(k19.groupby(k19.index.hour).mean().to_numpy(), kh)[0, 1]), 3)
        fz = fo.assign(h=pd.to_datetime(fo.t, utc=True).dt.tz_convert(V.TZ).dt.hour, day=pd.to_datetime(fo.t, utc=True).dt.tz_convert(V.TZ).dt.floor("D"))
        r["fect_oof_night_mid"] = {}
        for s_, g in fz.groupby("sensor"):
            on = (g.obs / g.groupby("day").obs.transform("mean")).groupby(g.h).mean(); mn = (g.mid / g.groupby("day").mid.transform("mean")).groupby(g.h).mean()
            r["fect_oof_night_mid"][str(s_)] = {"label": round(nmr(on), 3), "model": round(nmr(mn), 3)}
        sc[nm] = r; S.to_parquet(OUT / f"T_{nm}.parquet")
        print(nm, r["diurnal"], r["paired_vs_V5"], r["E1_vs_CAMS"]["all"], flush=True)
    res["scores"] = sc
    p = sc["V6"]; res["verdict_V6"] = {"night_gap_smaller": p["primary_abs_log_night_gap"] < sc["V5_seedmean"]["primary_abs_log_night_gap"],
                                       "skill_kept": p["paired_vs_V5"]["ci95"][1] < 0.01}
    (OUT / "result_v6.json").write_text(json.dumps(res, indent=1, default=str)); print(json.dumps(res["verdict_V6"]))


if __name__ == "__main__":
    main()
