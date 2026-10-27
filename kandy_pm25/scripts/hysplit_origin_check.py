"""hysplit_origin_check.py -- does the background's air-mass class survive HYSPLIT? (spec
docs/hysplit_origin_check_spec_2026-10-27.md, committed before the batch ran: fe02e89).

Q1  agreement of the production marine flag (and the six sectors) between W2 (isobaric, ERA5 0.5 deg, 850 hPa) and
    HYSPLIT 3-D at 1500 m AGL (NCEP/NCAR 2.5 deg); Cohen's kappa, week-block bootstrap. Attribution: W2 vs HYSPLIT
    isobaric, and HYSPLIT isobaric vs HYSPLIT 3-D. Sensitivities: 500 and 3000 m.
Q2  F.93 C-H1 with HYSPLIT sectors: continental vs marine GEOS-CF secondary fraction, Mann-Whitney.
Q3  CEA daily within-month anomaly: M0 = GEOS-CF anomaly; M1 = M0 + HYSPLIT continental- and marine-share anomalies.
    Fit 2019-01 -> 2021-06, score 2022-10 -> 2023-08; paired squared error M1 - M0, week-block bootstrap.
Out: data/processed/hysplit/endpoints.parquet, origin_check.json
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
import build_additive_field_v2 as bv          # noqa: E402
import w2_trajectories as w2                  # noqa: E402

HY = REPO / "data" / "processed" / "hysplit"
DEC = REPO / "data" / "processed" / "decomp"
CEA = REPO / "data" / "external" / "cea"
NB, SEED = 2000, 20261027
CONT, MAR = ["Penin_India", "IGP_E_India"], ["BoB_marine", "SW_marine"]
FIT = ("2019-01-01", "2021-06-30")
HOLD = ("2022-10-01", "2023-08-31")


def read_tdump(p: Path, mode: int) -> list[dict]:
    lines = p.read_text().splitlines()
    i = next(k for k, l in enumerate(lines) if "PRESSURE" in l)
    starts = {}
    rows = []
    for l in lines[i + 1:]:
        s = l.split()
        if len(s) < 12:
            continue
        tr, age = int(s[0]), float(s[8])
        if age == 0:
            starts[tr] = float(s[11])
        rows.append((tr, age, float(s[9]), float(s[10]), float(s[11])))
    arrival = pd.Timestamp(p.name[6:10] + "-" + p.name[10:12] + "-" + p.name[12:14]) + pd.Timedelta(hours=int(p.name[14:16]))
    out = []
    for tr in sorted(starts):
        pts = [r for r in rows if r[0] == tr]
        end = min(pts, key=lambda r: r[1])
        out.append(dict(arrival=arrival, mode=mode, start_m=starts[tr], age_end=end[1], end_lat=end[2], end_lon=end[3],
                        end_agl=end[4]))
    return out


def endpoints() -> pd.DataFrame:
    rows = []
    for mode in (0, 1):
        for p in sorted((HY / "runs" / f"m{mode}").glob("tdump_*")):
            rows += read_tdump(p, mode)
    e = pd.DataFrame(rows)
    e = e[e.age_end <= -72].copy()                 # complete 72-h trajectories only (early Jan 2019 lacks Dec 2018 met)
    e["sector"] = [w2.sector(a, b) for a, b in zip(e.end_lat, e.end_lon)]
    e["marine"] = [bv._is_marine(s, m) for s, m in zip(e.sector, e.arrival.dt.month)]
    tmp = HY / "endpoints.tmp.parquet"; e.to_parquet(tmp); os.replace(tmp, HY / "endpoints.parquet")
    return e


def kappa(a, b) -> float:
    a, b = pd.Series(a).astype(str).to_numpy(), pd.Series(b).astype(str).to_numpy()
    po = (a == b).mean()
    cats = np.union1d(a, b)
    pe = sum((a == c).mean() * (b == c).mean() for c in cats)
    return float((po - pe) / (1 - pe)) if pe < 1 else float("nan")


def week_boot(df: pd.DataFrame, fn, rng) -> list[float]:
    wk = df.arrival.dt.to_period("W") if "arrival" in df else df.index.to_period("W")
    groups = [g for _, g in df.groupby(wk)]
    vals = []
    for _ in range(NB):
        ii = rng.integers(0, len(groups), len(groups))
        vals.append(fn(pd.concat([groups[i] for i in ii])))
    return [float(v) for v in np.nanpercentile(vals, [2.5, 97.5])]


def agree(a: pd.DataFrame, b: pd.DataFrame, rng, sa="a", sb="b") -> dict:
    j = a.merge(b, on="arrival", suffixes=(f"_{sa}", f"_{sb}"))
    fm = lambda d: kappa(d[f"marine_{sa}"], d[f"marine_{sb}"])           # noqa: E731
    fs = lambda d: kappa(d[f"sector_{sa}"], d[f"sector_{sb}"])           # noqa: E731
    return dict(n=int(len(j)),
                marine_agree=float((j[f"marine_{sa}"] == j[f"marine_{sb}"]).mean()),
                marine_rate=[float(j[f"marine_{sa}"].mean()), float(j[f"marine_{sb}"].mean())],
                kappa_marine=fm(j), kappa_marine_ci95=week_boot(j, fm, rng),
                sector_agree=float((j[f"sector_{sa}"] == j[f"sector_{sb}"]).mean()),
                kappa_sector=fs(j), kappa_sector_ci95=week_boot(j, fs, rng),
                crosstab=pd.crosstab(j[f"sector_{sa}"], j[f"sector_{sb}"]).to_dict())


def q2(h: pd.DataFrame) -> dict:
    sp = pd.read_csv(DEC / "kandy_geoscf_speciation_daily.csv", parse_dates=["date"])
    sp["sec_frac"] = (sp.sulphate + sp.nitrate + sp.secondary_organic) / (
        sp.sulphate + sp.nitrate + sp.secondary_organic + sp.black_carbon + sp.organic_carbon)
    h = h.assign(date=h.arrival.dt.floor("D"))
    dom = h.groupby("date").sector.agg(lambda s: s.mode().iloc[0]).rename("sector").reset_index()
    d = sp.merge(dom, on="date")
    c, m = d[d.sector.isin(CONT)].sec_frac.dropna(), d[d.sector.isin(MAR)].sec_frac.dropna()
    p = float(mannwhitneyu(c, m, alternative="greater").pvalue) if len(c) and len(m) else float("nan")
    return dict(days=int(len(d)), n_cont=int(len(c)), n_mar=int(len(m)),
                median_cont=float(c.median()), median_mar=float(m.median()), p_greater=p,
                holds=bool(c.median() > m.median() and p < 0.05),
                by_sector={k: dict(n=int(len(g)), median=float(g.sec_frac.median())) for k, g in d.groupby("sector")})


def anom(s: pd.Series) -> pd.Series:
    return s - s.groupby(s.index.to_period("M")).transform("mean")


def q3(h: pd.DataFrame, rng) -> dict:
    cd = pd.read_csv(CEA / "kandy_aqms_daily.csv", parse_dates=["created_at"]).dropna(subset=["pm2_5"])
    day = (cd.created_at + pd.Timedelta(hours=5, minutes=30)).dt.floor("D")
    y = cd.groupby(day).pm2_5.mean()
    g = pd.concat([bv.geos_daily(yr) for yr in range(2019, 2024)])
    g.index = pd.to_datetime(g.index)
    hd = h.assign(date=h.arrival.dt.floor("D")).groupby("date")
    cont = hd.sector.apply(lambda s: s.isin(CONT).mean())
    mar = hd.marine.mean()
    df = pd.DataFrame({"y": y, "g": g, "cont": cont, "mar": mar}).dropna()
    out = {}
    for name, (a, b) in (("fit", FIT), ("hold", HOLD)):
        sub = df.loc[a:b]
        out[name] = pd.DataFrame({k: anom(sub[k]) for k in sub})
    fit, hold = out["fit"], out["hold"]
    X0 = lambda d: np.column_stack([np.ones(len(d)), d.g])                          # noqa: E731
    X1 = lambda d: np.column_stack([np.ones(len(d)), d.g, d.cont, d.mar])           # noqa: E731
    b0 = np.linalg.lstsq(X0(fit), fit.y, rcond=None)[0]
    b1 = np.linalg.lstsq(X1(fit), fit.y, rcond=None)[0]
    e0 = (hold.y - X0(hold) @ b0) ** 2
    e1 = (hold.y - X1(hold) @ b1) ** 2
    d = pd.DataFrame({"d": e1 - e0}, index=hold.index)
    wk = d.index.to_period("W"); groups = [g_.d.to_numpy() for _, g_ in d.groupby(wk)]
    bs = [np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))]).mean() for _ in range(NB)]
    ci = [float(v) for v in np.percentile(bs, [2.5, 97.5])]
    return dict(fit_days=int(len(fit)), hold_days=int(len(hold)), coef_M0=[float(v) for v in b0],
                coef_M1=[float(v) for v in b1], mse_M0=float(e0.mean()), mse_M1=float(e1.mean()),
                dSE_mean=float(d.d.mean()), dSE_ci95=ci, adopt_B_term=bool(ci[1] < 0),
                r_hold_M0=float(np.corrcoef(hold.y, X0(hold) @ b0)[0, 1]),
                r_hold_M1=float(np.corrcoef(hold.y, X1(hold) @ b1)[0, 1]))


def verdict(k: float) -> str:
    return "robust" if k >= 0.6 else ("moderate" if k >= 0.4 else "not robust")


def main() -> int:
    rng = np.random.default_rng(SEED)
    e = endpoints()
    w = pd.read_parquet(bv.TRAJ)
    w["arrival"] = pd.to_datetime(w.arrival)
    w = w[(w.arrival >= "2019-01-01") & (w.arrival < "2024-01-01")].copy()
    w["marine"] = [bv._is_marine(s, m) for s, m in zip(w.sector, w.arrival.dt.month)]
    W = w[["arrival", "sector", "marine"]]
    sel = lambda mode, h: e[(e["mode"] == mode) & (e.start_m == h)][["arrival", "sector", "marine"]]   # noqa: E731
    res = {"spec": "docs/hysplit_origin_check_spec_2026-10-27.md (fe02e89)", "n_endpoints": int(len(e))}
    res["Q1_primary_W2_vs_3D_1500"] = agree(W, sel(0, 1500.0), rng, "w2", "h3d")
    res["Q1_verdict"] = verdict(res["Q1_primary_W2_vs_3D_1500"]["kappa_marine"])
    res["Q1_attr_W2_vs_iso_1500"] = agree(W, sel(1, 1500.0), rng, "w2", "hiso")
    res["Q1_attr_iso_vs_3D_1500"] = agree(sel(1, 1500.0), sel(0, 1500.0), rng, "hiso", "h3d")
    for h in (500.0, 3000.0):
        res[f"Q1_sens_W2_vs_3D_{int(h)}"] = agree(W, sel(0, h), rng, "w2", "h3d")
    res["Q2_CH1_hysplit_3D_1500"] = q2(e[(e["mode"] == 0) & (e.start_m == 1500.0)])
    res["Q3_B_term"] = q3(e[(e["mode"] == 0) & (e.start_m == 1500.0)], rng)
    for k, v in res.items():
        if isinstance(v, dict) and "crosstab" in v:
            v["crosstab"] = {str(a): {str(b): int(c) for b, c in col.items()} for a, col in v["crosstab"].items()}
    p = HY / "origin_check.json"
    tmp = p.with_suffix(".tmp.json"); tmp.write_text(json.dumps(res, indent=1), encoding="utf-8"); os.replace(tmp, p)
    q1 = res["Q1_primary_W2_vs_3D_1500"]
    print(f"Q1 W2 vs HYSPLIT-3D 1500 m: n {q1['n']}, marine agree {q1['marine_agree']:.3f}, kappa {q1['kappa_marine']:.3f} "
          f"{q1['kappa_marine_ci95']}, sectors kappa {q1['kappa_sector']:.3f} -> {res['Q1_verdict']}")
    for k in ("Q1_attr_W2_vs_iso_1500", "Q1_attr_iso_vs_3D_1500", "Q1_sens_W2_vs_3D_500", "Q1_sens_W2_vs_3D_3000"):
        v = res[k]; print(f"  {k}: kappa marine {v['kappa_marine']:.3f}, sectors {v['kappa_sector']:.3f}, n {v['n']}")
    c = res["Q2_CH1_hysplit_3D_1500"]
    print(f"Q2 C-H1: cont {c['median_cont']:.3f} (n {c['n_cont']}) vs mar {c['median_mar']:.3f} (n {c['n_mar']}), "
          f"p {c['p_greater']:.2g} -> {'holds' if c['holds'] else 'does not hold'}")
    q = res["Q3_B_term"]
    print(f"Q3: hold {q['hold_days']} d, MSE M0 {q['mse_M0']:.2f} M1 {q['mse_M1']:.2f}, dSE {q['dSE_mean']:+.2f} "
          f"{q['dSE_ci95']} -> {'ADOPT' if q['adopt_B_term'] else 'descriptive'}; r {q['r_hold_M0']:.3f} -> {q['r_hold_M1']:.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
