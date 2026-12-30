"""p1v2_run.py -- the real run of Paper 1 v2, in the order the plan allows (frozen plan 9, 12, 14; Amendments 3 and 10).

  discovery   discovery cities only: free estimates of every arm for every city (no label of a confirmation city exists), F*,
              lambda per target network, arm M or X, scores, robustness scores, one-year scores, H3 interval, moderators
  curve       the curve form (power law or exponential) and the curves of the discovery cities
  close       after p1v2_power.py: puts the test family and the sha256 of every file into choice.json. Its hash goes into
              the registration; nothing below runs unless the registration names it
  confirm     scores the confirmation cities once. Branch A: the data window. Branch B: the 2027 year, with the saved models,
              frozen ventilation cuts and the PM2.5 and weather of that year, made by p1v2_year.py (--year DIR)
  secondary   the other half of plan 9.1, no decision. Branch A: the confirmation cities again in the 2027 year. Branch B: the
              confirmation cities in the data window
  rescore     the 2027 scores again on the validated European and US feeds (--year DIR of the validated year)

  python scripts/p1v2_run.py discovery --panel DIR [--procs 3]

Every step refuses to overwrite its own result. Free estimates are kept per training set, so a stopped run continues.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p1v2_arms as pa                                                 # noqa: E402
import p1v2_drivers as dr                                              # noqa: E402
import p1v2_frame as fm                                                # noqa: E402
import p1v2_free as fr                                                 # noqa: E402
import p1v2_io as pio                                                  # noqa: E402
import p1v2_meta as pm                                                 # noqa: E402
import p1v2_power as pw                                                # noqa: E402
import p1v2_score as ps                                                # noqa: E402
import p1v2_spec as sp                                                 # noqa: E402
import p1v2_tests as pt                                                # noqa: E402

KS = (1, 2, 3, 5, 8)
WARM_UP = 30                                                           # days for R_k before the first scored day
PARTS = {("A", "confirm"): ("window", "confirmation"), ("B", "confirm"): ("year", "confirmation"),
         ("A", "secondary"): ("year", "secondary"), ("B", "secondary"): ("window", "secondary"),
         ("A", "rescore"): ("year", "rescored"), ("B", "rescore"): ("year", "rescored")}
# robustness of H1: options of Panel.city_input and score_city
VARIANTS = {"eqw": dict(equal_weights=True), "mt5": dict(m_t=5), "valid70": dict(valid_weight=0.70), "block5km": dict(wide_block=True),
            "no_second_copy": dict(drop="n_fill"), "no_preliminary": dict(drop="prelim"), "no_t640": dict(drop="t640")}
DROPS = {v: o["drop"] for v, o in VARIANTS.items() if "drop" in o}      # these days leave the labels of the free estimate too
FROZEN_CYCLE = "49R1"                                                  # CAMS cycle the 2027 inputs are coded as (A4)
VIEWS = ("trim", "rh", "complete_truth", "complete_input")
CHOICE_FILES = ("free.parquet", *(f"free_{v}.parquet" for v in DROPS), "fits.csv", "rows.parquet", "rows_robust.parquet", "rows_year.parquet", "rows_year.json", "vent_cuts.json",
                "moderators.csv", "city_factors.parquet", "curve.json", "power.json")
W: dict = {}                                                           # what a worker process holds


def year_days(first, last) -> pd.DatetimeIndex:
    """The days of the 2027 tables: the scored year and the warm-up before it."""
    return pd.date_range(pd.Timestamp(first) - pd.Timedelta(days=WARM_UP), last)


def save(path: Path, write) -> None:
    t = path.with_name(path.name + ".tmp")
    write(t)
    os.replace(t, path)


def save_json(path: Path, x) -> None:
    save(path, lambda t: t.write_text(json.dumps(x, indent=1, default=lambda v: v.item() if hasattr(v, "item") else sorted(v)), encoding="utf-8", newline="\n"))


def _hold(kw: dict) -> None:
    W.update(kw)


def pool_map(fn, items, procs: int, hold: dict) -> list:
    if procs <= 1:
        _hold(hold)
        return [fn(i) for i in items]
    with ProcessPoolExecutor(procs, initializer=_hold, initargs=(hold,)) as ex:
        return list(ex.map(fn, items))


# ── free estimates ────────────────────────────────────────────────────────────────────────────
def arms_available(F: pd.DataFrame) -> list:
    """Every arm whose inputs exist; the F* candidates must."""
    return [k for k, v in fr.VARIANTS.items() if set(v.get("extra", ())) <= set(F.columns)]


def _free_one(job):
    key, cities = job
    f = W["out"] / "free" / f"{key}.parquet"
    if not f.exists():
        r = fr.free_estimates(W["F"], W["meta"], cities, kinds=W["kinds"], n_seeds=W["n_seeds"], final=True)
        fr.save_models(r.attrs["models"], W["out"] / "models")
        save(f.with_suffix(".csv"), lambda t: r.attrs["fits"].to_csv(t, index=False))
        r.attrs = {}
        save(f, lambda t: r.to_parquet(t, index=False))
    return key


def free_all(F: pd.DataFrame, meta: fr.CityMeta, targets, kinds, out: Path, procs: int = 1, n_seeds: int = fr.N_SEEDS):
    """(estimates, fits) of the target cities. Networks that train on the same cities share one file, so each model is fitted once."""
    (out / "free").mkdir(parents=True, exist_ok=True)
    base = fr.table_sha(F) + fr.settings_sha() + json.dumps([list(kinds), n_seeds])
    labelled = set(F.city[F.label.notna()])
    net = meta.table.set_index("city").network
    groups: dict = {}
    for n in sorted(net[list(targets)].unique()):
        groups.setdefault(tuple(meta.training_cities(n, labelled=labelled)), []).extend(sorted(c for c in targets if net[c] == n))
    import hashlib
    jobs = [(hashlib.sha256((base + json.dumps(c)).encode()).hexdigest()[:20], c) for c in groups.values()]
    keys = pool_map(_free_one, jobs, procs, dict(F=F, meta=meta, kinds=tuple(kinds), n_seeds=n_seeds, out=out))
    return (pd.concat([pd.read_parquet(out / "free" / f"{k}.parquet") for k in keys], ignore_index=True),
            pd.concat([pd.read_csv(out / "free" / f"{k}.csv") for k in keys], ignore_index=True))


# ── scores ────────────────────────────────────────────────────────────────────────────────────
def _score_one(city: str):
    o = dict(W["opt"])
    kw = {k: o.pop(k) for k in ("valid_weight",) if k in o}
    try:
        ci = W["P"].city_input(city, W["F"], W["free"], scored=W.get("scored"), **o)
    except KeyError:                                                    # this city has no such truth set
        return None
    if "ks" in W:
        ci.ks = tuple(k for k in ci.ks if k in W["ks"])
    return ps.score_city(ci, W["fstar"], refs=W["refs"], **kw, **W["more"])


def score(P, F, free, cities, fstar, refs, procs=1, scored=None, opt=None, ks=None, **more) -> list:
    hold = dict(P=P, F=F, free=free, fstar=fstar, refs=refs, scored=scored, opt=opt or {}, more=more)
    if ks:
        hold["ks"] = ks
    W.pop("ks", None)
    return [s for s in pool_map(_score_one, sorted(cities), procs, hold) if s is not None]


def robust_rows(P, F, free, less: dict, cities, f: str, kw: dict) -> pd.DataFrame:
    """less: {variant: free estimates learned without the days that variant leaves out}. A name that is not in VARIANTS is a check
    that changes only the free estimate."""
    out = []
    for v, o in (VARIANTS | {v: {} for v in less if v not in VARIANTS}).items():
        z = score(P, F, less.get(v, free), cities, f, [f], opt=o, extras=False, **kw)
        print(f"  check {v}: {len(z)} of {len(cities)} cities can be scored", flush=True)
        if z:
            out.append(rows_of(z).assign(variant=v))
    return pd.concat(out, ignore_index=True)


def rows_of(S: list) -> pd.DataFrame:
    return pd.concat([s["rows"] for s in S], ignore_index=True)


# ── city factors (plan 8.2) ───────────────────────────────────────────────────────────────────
def dissimilarity(F: pd.DataFrame, d_cities, feats) -> pd.Series:
    """Distance of a city to its nearest discovery city in the standardised inputs of the free estimate (city medians), over the mean
    distance between discovery cities (Meyer & Pebesma, without importance weights). A discovery city is compared with the others."""
    X = F.groupby("city")[list(feats)].median()
    D = X.loc[sorted(d_cities)]
    sd = D.std()
    use = sd.index[sd > 0]
    Z = ((X[use] - D[use].mean()) / sd[use]).fillna(0)
    d = np.sqrt(((Z.to_numpy()[:, None] - Z.loc[D.index].to_numpy()[None]) ** 2).sum(-1))
    d[Z.index.get_indexer(D.index), np.arange(len(D))] = np.nan
    base = np.nanmean(d[Z.index.get_indexer(D.index)])
    return pd.Series(np.nanmin(d, axis=1) / base, Z.index)


def city_factors(P, F: pd.DataFrame, d_cities) -> pd.DataFrame:
    """The G2 candidates, from inputs that exist without a monitor."""
    m = F.groupby("city")[[c for c in F.columns if c not in ("city", "date", "label")]].mean()
    s = m.cams_aod_su + (m.cams_aod_ni + m.cams_aod_am if {"cams_aod_ni", "cams_aod_am"} <= set(m) else 0)
    return pd.DataFrame(dict(edgar_local_share=m.edgar_local_share, burning_share=m.edgar_share_rco + m.edgar_share_awb, fire_300km=m.gfas_pm25_300km_d0,
                             relief_p95_p5=m.relief_p95_p5, closure=m.closure, non_high_income=(m.wb_income < 4).astype(float),
                             secondary_share=s / m.cams_aod, uc_log_pop=m.uc_log_pop, dissimilarity=dissimilarity(F, d_cities, fr.FEATURES)))


def nuisance(P, S: list) -> pd.DataFrame:
    """Design quantities every moderator model holds: truth-noise share, pool size, scored days."""
    out = {}
    for s in S:
        i, r = s["info"], s["rows"]
        sh = r[(r.quantity == "sigT_share") & (r.ref == i["fstar"])].est.iloc[0]
        pool = [len(p["pool"]) for p in P.parts["sets"][f"{i['city']}|{P.mode}|mT3"]["partitions"]]
        out[i["city"]] = dict(sigT_share=sh, pool=np.median(pool), days=np.mean([p["valid_days"] for p in i["partitions"]]))
    return pd.DataFrame.from_dict(out, orient="index")


# ── discovery ─────────────────────────────────────────────────────────────────────────────────
def usable(P) -> pd.DataFrame:
    """city, network, k_city, role of the cities that take part: primary, with at least one k."""
    T = P.T[P.T.primary & (P.T.k_city >= 1) & (P.T.is_d | P.T.is_cn)]
    return T[["city", "network", "iso", "k_city", "is_d", "is_cn"]].reset_index(drop=True)


def regional(d: pd.DataFrame, iso: pd.Series) -> pd.DataFrame:
    """EEA countries grouped by UN M49 subregion instead of one network each."""
    e = d.network.str.startswith("EEA")
    return d.assign(network=d.network.where(~e, "EEA " + d.city.map(iso).map(fm.SUBREGION)))


def robustness(R: pt.Rows, RR: pd.DataFrame, choice: dict, conf: pd.DataFrame, iso: pd.Series, arms, procs: int = 1) -> pd.DataFrame:
    """H1 again under every listed check: one engine row per check, one-sided against 0."""
    J, nets = [], set(conf.network)

    def add(name, d, margin=0.0):
        d = d[d.city.isin(conf.city)]
        if d.network.nunique() > 1:
            J.append(pm.make_job(name, d, "less", margin))
    h1 = R.value("H1", choice, nets)
    add("main", h1)
    add("against log 0.5", h1, float(np.log(0.5)))
    add("EEA by region", regional(h1, iso))
    for v in (*VIEWS, *sorted({q[6:] for q, *_ in R.idx if q.startswith("theta:cycle_")})):
        add(v, R.value("H1", choice, nets, f"theta:{v}"))
    for q in ("thetaV", "thstar", "theta_op", "theta_wc"):
        add(q, R.value("H1", choice, nets, q))
    for v, g in RR.groupby("variant"):
        d = pt.Rows(g).value("H1", choice, nets)
        add(v, d)
        if v == "no_preliminary":                                       # and only the networks whose own feed says what is validated
            add("validated_only", d[d.network.str.startswith("EEA|") | d.network.isin([f"AirNow|{i}" for i in ("US", "PR", "VI", "GU")])])
    d = R.value("H-M1", choice, nets, "hm1:via_res")
    d = d[d.city.isin(conf.city)]
    if d.network.nunique() > 1:
        J.append(pm.make_job("H-M1 without confounders", d, "two.sided"))
    for f in arms:                                                      # the free estimate of another arm as the reference
        if f != choice["fstar"]:
            add(f"against {f}", R.value("H1", choice | dict(fstar=f), nets))
    return pm.run_engine(pd.concat(J, ignore_index=True), procs) if J else pd.DataFrame()


def discovery(panel: Path, daily: pd.DataFrame, extra: pd.DataFrame | None = None, procs: int = 3, P=None, n_seeds: int = fr.N_SEEDS,
              B: int = ps.B_BOOT, n_order: int = pa.N_ORDER) -> dict:
    out = Path(panel) / "discovery"
    if (out / "choice.json").exists():
        raise SystemExit(f"{out}/choice.json exists: discovery is done once. Delete the folder to start again before the registration")
    out.mkdir(exist_ok=True)
    P = P or fm.open_panel(panel)
    F, meta, T = fm.frame(P, daily, extra=extra), fm.meta(P), usable(P)
    dc = sorted(T.city[T.is_d])
    if F[~F.city.isin(P.T.city[P.T.is_d])].label.notna().any():
        raise fr.LeakError("a city outside discovery has a label")
    arms = arms_available(F)
    free, fits = free_all(F, meta, sorted(T.city), arms, out, procs, n_seeds)
    kw = dict(procs=procs, B=B, n_order=n_order)
    # F* from the error of the four candidates, before any station arm is looked at
    cand = list(pt.CODE_NAME.values())
    first = pt.Rows(rows_of(score(P, F, free, dc, "F1", cand, procs, ks=(1,), B=2, n_order=1, extras=False, operator=False)))
    fs = pt.choose_fstar(first, dc)
    f = fs.choice
    refs = [f, *[c for c in free.columns if c not in ("city", "date", f)]]
    S = score(P, F, free, dc, f, refs, **kw)
    rows = rows_of(S)
    R = pt.Rows(rows)
    d_nets = set(T.network[T.is_d])

    def zone(n):
        return [c for c in meta.zone(n) if c in dc]
    choice = pt.discovery(R, f, dc, zone, targets=sorted(set(T.network)))
    pd.to_pickle([dict(rows=s["rows"], info=s["info"], vcov=s["vcov"], vcov_star=s["vcov_star"]) for s in S], out / "scores.pkl")
    less = {v: free for v in DROPS}
    for v, col in DROPS.items():
        if f != "F0" and fr.table_sha(F2 := fm.frame(P, daily, extra=extra, drop=col)) != fr.table_sha(F):
            less[v] = free_all(F2, meta, sorted(T.city), (f,), out, procs, n_seeds)[0]
        save(out / f"free_{v}.parquet", lambda t, v=v: less[v].to_parquet(t, index=False))
    RR = robust_rows(P, F, free, less, dc, f, kw)
    y0, y1 = pw.YEAR_IN_WINDOW
    year = (fm.DATES >= y0) & (fm.DATES <= y1)
    RY = rows_of(score(P, F, free, dc, f, [f], scored=year, extras=False, **kw))
    # H3 interval: the same fit as H1, each city with its own variance
    g = R.value("H1", choice, d_nets)
    h3 = pm.run_engine(pm.make_job("H3", g, "fit", pool=False), 1).iloc[0]
    X, N = city_factors(P, F, dc), nuisance(P, S)
    picked, M = pt.moderators(R, choice, X, d_nets, N, procs)
    cuts = {c: fm.vent_cuts(F[F.city == c].set_index("date").reindex(fm.DATES), fm.PRIMARY & fm.DATES.isin(F.date[F.city == c])) for c in T.city}
    rob = robustness(R, RR, choice, T[T.is_d], T.set_index("city").iso, refs, procs)
    for n, d in (("free.parquet", free), ("rows.parquet", rows), ("rows_robust.parquet", RR), ("rows_year.parquet", RY)):
        save(out / n, lambda t, d=d: d.to_parquet(t, index=False))
    save(out / "city_factors.parquet", lambda t: X.to_parquet(t))
    for n, d in (("fits.csv", fits), ("moderators.csv", M), ("robustness.csv", rob)):
        save(out / n, lambda t, d=d: d.to_csv(t, index=False))
    save_json(out / "rows_year.json", dict(scored=[y0, y1], cities=int(RY.city.nunique())))
    save_json(out / "vent_cuts.json", cuts)
    choice |= dict(fstar_rule=str(fs), arms=arms, h3=dict(est=h3.est, se_reml=h3.se_reml, tau2_net=h3.tau2_net, tau2_city=h3.tau2_city, networks=len(d_nets)),
                   moderators=picked, discovery_cities=dc, features=list(fr.FEATURES), frame_sha=fr.table_sha(F), settings_sha=fr.settings_sha(), closed=False)
    save_json(out / "choice.json", choice)
    return choice


# ── curve ─────────────────────────────────────────────────────────────────────────────────────
def curve_lambdas(rows: pd.DataFrame, choice: dict, dc, zone, targets) -> dict:
    """Lambda per k and target network at every k of the curve; a network no discovery city can serve at some k is left out there."""
    R, out = pt.Rows(rows), {}
    kc = R.idx
    for k in KS:
        if ("theta", "M", "na", k, choice["fstar"]) not in kc:
            continue
        L = pt.lambda_frame(R, choice["fstar"], dc, (k,))
        have = set(L.city)
        t = {n: z for n in targets if (z := [c for c in zone(n) if c in have])}
        out[k] = pm.lambda_table(L, dc, t)[k] if t else {}
    return out


def curves(S: list, choice: dict, form: str | None = None, lam: dict | None = None, **kw) -> dict:
    """form None: chosen here by leave-one-city-out (discovery). Balanced fits to k = 8, 5 and 3, raw and corrected, and the joint fit."""
    import p1v2_curve as pc
    arm = choice["arm"]
    if arm == "X":
        S = [s for s in S if all(s["info"]["network"] in lam.get(k, {}) for k in s["vcov"]["keys"].k.unique())]
    out = {}
    if form is None:
        c = pc.compare(pc.curve_data(S, arm, lam), **kw)
        out["comparison"] = {k: v for k, v in c.items() if k != "fits"}
        form = c["choice"]
    out["form"] = form
    for name, b, star in (("P8", 8, False), ("P5", 5, False), ("P3", 3, False), ("joint", None, False), ("P8 corrected", 8, True),
                          ("P5 corrected", 5, True), ("P3 corrected", 3, True)):
        d = pc.curve_data(S, arm, lam, b, star)
        n = len({c["network"] for c in d})
        out[name] = dict(cities=len(d), networks=n)
        if len(d) >= 5 and n >= 3:                                      # fewer cannot carry the three levels
            f, why = pc.fit_or_flag(pc.stan_data(d, form=form), **kw)
            out[name] |= pc.headline(f, form) | dict(unhealthy=why)
    return out


def curve_step(panel: Path, P=None, **kw) -> dict:
    out = Path(panel) / "discovery"
    choice, P = json.loads((out / "choice.json").read_text(encoding="utf-8")), P or fm.open_panel(panel)
    meta, dc, S = fm.meta(P), choice["discovery_cities"], pd.read_pickle(out / "scores.pkl")
    lam = curve_lambdas(rows_of(S), choice, dc, lambda n: [c for c in meta.zone(n) if c in dc], sorted(set(usable(P).network))) if choice["arm"] == "X" else None
    r = curves(S, choice, lam=lam, **kw) | dict(lambda_curve=lam)
    save_json(out / "curve.json", r)
    return r


# ── close ─────────────────────────────────────────────────────────────────────────────────────
def head() -> str:
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=Path(__file__).parent, capture_output=True, text=True, check=True).stdout.strip()


def close(panel: Path) -> dict:
    """The final choice.json: decisions, test family and the hash of every file they rest on."""
    out = Path(panel) / "discovery"
    c = json.loads((out / "choice.json").read_text(encoding="utf-8"))
    if c["closed"]:
        raise SystemExit("choice.json is already closed")
    lost = [n for n in CHOICE_FILES if not (out / n).exists()]
    if lost:
        raise SystemExit(f"missing before closing: {lost}")
    p = json.loads((out / "power.json").read_text(encoding="utf-8"))
    c |= dict(closed=True, branch=p["branch"], family={k: p[k] for k in ("status", "family", "family2", "holm_levels")}, code=head(),
              files={n: pio.sha256(out / n) for n in CHOICE_FILES}, panel={n: pio.sha256(Path(panel) / n) for n in
                                                                          ("manifest.json", "assignment.json", "partitions.json", "membership.csv")})
    save_json(out / "choice.json", c)
    return c


def check_code(commit: str) -> None:
    """The scripts on disk are those of the registered commit."""
    here = Path(__file__).parent
    r = subprocess.run(["git", "diff", "--name-only", commit, "--", *sorted(p.name for p in here.glob("p1v2_*") if p.is_file())], cwd=here,
                       capture_output=True, text=True)
    if r.returncode or r.stdout.strip():
        raise SystemExit(f"code differs from the registered commit: {r.stdout.split() or r.stderr}")


def verify(panel: Path) -> dict:
    out = Path(panel) / "discovery"
    c = json.loads((out / "choice.json").read_text(encoding="utf-8"))
    if not c.get("closed"):
        raise SystemExit("choice.json is not closed: run p1v2_run.py close, then register")
    bad = [n for n, h in c["files"].items() if pio.sha256(out / n) != h] + [n for n, h in c["panel"].items() if pio.sha256(Path(panel) / n) != h]
    if bad:
        raise SystemExit(f"changed since the choice was closed: {bad}")
    return c


# ── confirmation ──────────────────────────────────────────────────────────────────────────────
def test_all(R: pt.Rows, RR: pd.DataFrame, choice: dict, conf: pd.DataFrame, unseen: set, X: pd.DataFrame, N: pd.DataFrame, procs: int = 1) -> dict:
    """conf: city, network, k_city of the confirmation set; unseen: networks no discovery fit used (H3; family 2 in Branch B)."""
    fam, B = choice["family"], choice["branch"] == "B"
    J, left = pt.jobs(R, choice, conf)
    c2 = conf[conf.network.isin(unseen)] if B else conf
    J2, l2 = [], {}
    if fam["family2"] == "gated":
        for name, Rx in (("H5", R), ("H5|eqw", pt.Rows(RR[RR.variant == "eqw"])), ("H5|mt5", pt.Rows(RR[RR.variant == "mt5"]) if (RR.variant == "mt5").any() else None)):
            if Rx is not None:
                j, l = pt.jobs(Rx, choice, c2, ("H5",), name[2:] and name[2:] + "|")
                l2[name] = l["H5"]
                J2.append(j)
        for m in choice["moderators"]:
            t, c = m.split("|")
            d = R.value(t, choice, set(c2.network))
            J2.append(pt.moderator_job(m, d[d.city.isin(c2.city)], X[c], (pt.G2 if t == "H1" else pt.G2_H4)[c], N))
    res = pd.concat([pm.run_engine(j, procs) for j in ([J] if len(J) else []) + [j for j in J2 if len(j)]], ignore_index=True)
    p = res.set_index("job").p
    fit = pd.Series({k: choice["h3"][k] for k in ("est", "se_reml", "tau2_net", "tau2_city")})
    h3 = pt.h3(R, choice, fit, choice["h3"]["networks"], conf[conf.network.isin(unseen)])
    P1 = {t: float(p.get(t, np.nan)) for t in ("H1", "H2", "H4", "H-M1")} | {"H3": h3["p"]}
    f2 = None
    if fam["family2"] == "gated":
        f2 = {"H5": pt.h5_p(p.get("H5", np.nan), p.get("|eqw|H5"), p.get("|mt5|H5"))} | {m: float(p.get(m, np.nan)) for m in choice["moderators"]}
    return dict(decision=pt.decide(P1, fam, h3["in_band"], f2), p=P1, family2_p=f2, H3=h3, cities=left | l2, engine=res.to_dict("records"))


def cycle_views(table: pd.DataFrame, days: pd.DatetimeIndex) -> dict:
    """{'cycle_<name>': mask over days} from the list of CAMS cycles of the year (columns cycle, start; sorted)."""
    t = pd.to_datetime(table.start)
    if not t.is_monotonic_increasing or t.duplicated().any() or t.iloc[0] > days[0]:
        raise ValueError("cams_cycles.csv: the starts must rise, and the first cycle must hold on the first day")
    end = [*t.iloc[1:], days[-1] + pd.Timedelta(days=1)]
    v = {f"cycle_{c}": np.asarray((days >= x) & (days < y)) for c, x, y in zip(table.cycle, t, end)}
    return {k: m for k, m in v.items() if m.any()}


def covered(F: pd.DataFrame, ref: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """(rows of F without the days on which an input is missing that never was in training, days lost per city). Rule A3: such a day has
    no free estimate, so it is not scored, like a day without CAMS."""
    full = [c for c in fr.FEATURES if ref[c].notna().all()]
    bad = F[full].isna().any(axis=1)
    return F[~bad].reset_index(drop=True), F.city[bad].value_counts()


def year_frame(P, table: pd.DataFrame, days, ref: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    F = fm.features(P.T, table, P.S, dates=days)
    if set(pd.to_datetime(F.date)) - set(days):
        raise ValueError("the 2027 inputs hold days outside the year")
    top = max(c for n, _, _, c in fr.CAMS_CYCLES if n == FROZEN_CYCLE)
    if F.cams_cycle.max() > top:
        raise ValueError(f"the 2027 inputs were not made with the CAMS cycle held at {FROZEN_CYCLE}")
    return covered(F, ref)


def confirm(panel: Path, procs: int = 3, year_panel: Path | None = None, year_daily: pd.DataFrame | None = None, registered: Path = pio.REGISTERED,
            today=None, B: int = ps.B_BOOT, n_order: int = pa.N_ORDER, opener=fm.open_panel, part: str = "confirm", daily: pd.DataFrame | None = None,
            days: pd.DatetimeIndex | None = None, year_harmonised: pd.DataFrame | None = None) -> dict:
    """part: see PARTS. daily: inputs of the data window. year_daily, year_harmonised: inputs of the year, as they are and with CAMS PM2.5
    brought to the level of the frozen cycle. days: the year's days; from the freeze tag if not given."""
    panel = Path(panel)
    choice, src = verify(panel), panel / "discovery"
    where, folder = PARTS[choice["branch"], part]
    out = panel / folder
    if not pio.is_registered(registered, panel):
        raise pio.SealedError("no valid registration of this choice.json")
    if json.loads(Path(registered).read_text(encoding="utf-8"))["code_freeze_hash"] != choice["code"]:
        raise SystemExit("the registered code freeze is not the code that closed the choice")
    check_code(choice["code"])
    if (out / "result.json").exists():
        raise SystemExit(f"{out}/result.json exists: this part is scored once")
    if part == "rescore" and not (panel / PARTS[choice["branch"], "confirm" if choice["branch"] == "B" else "secondary"][1] / "result.json").exists():
        raise SystemExit("the 2027 year is scored on the provisional feeds first")
    f, fits = choice["fstar"], pd.read_csv(src / "fits.csv")
    kw = dict(registered=registered, today=today)
    if daily is None:
        daily = pd.read_parquet(dr.OUT)
    note = {}
    if where == "window":
        P = opener(panel, **kw)
        T = usable(P)
        F, conf = fm.features(P.T, daily, P.S), T[T.is_cn]
        free = pd.read_parquet(src / "free.parquet")
        less = {v: pd.read_parquet(src / f"free_{v}.parquet") for v in DROPS}
    else:
        if year_panel is None or year_daily is None:
            raise SystemExit("this part is scored on the 2027 year: make it with p1v2_year.py and give --year")
        year_panel = Path(year_panel)
        m = json.loads((year_panel / "manifest.json").read_text(encoding="utf-8"))
        if pio.sha256(year_panel / "assignment.json") != choice["panel"]["assignment.json"]:
            raise SystemExit("the 2027 folder does not carry the registered assignment")
        if m["feeds"] != ("validated" if part == "rescore" else "provisional"):
            raise SystemExit(f"{part} is not scored on the {m['feeds']} feeds")
        if pio.sha256(year_panel / "cams_cycles.csv") != m["sha256"]["cams_cycles.csv"]:
            raise SystemExit("cams_cycles.csv does not match the manifest of the year")
        first = sp.prospective_year(pio.frozen_on())[0] if days is None else days[0] + pd.Timedelta(days=WARM_UP)
        days = year_days(*sp.prospective_year(pio.frozen_on())) if days is None else days
        P = opener(panel, dates=days, primary=days >= first, pm_root=year_panel, views=cycle_views(pd.read_csv(year_panel / "cams_cycles.csv"), days),
                   cuts=json.loads((src / "vent_cuts.json").read_text(encoding="utf-8")), **kw)
        conf = usable(P)
        if choice["branch"] == "A":                                     # a replication of the confirmation: the same cities
            conf = conf[conf.is_cn]
        ref = fm.features(P.T, daily, P.S)
        F, lost = year_frame(P, year_daily, days, ref)
        note["days_without_an_input"] = lost.to_dict()
        need = fits[fits.arm.isin([f]) & (fits.quarter == "all")]
        cities = sorted(conf.city)

        def estimate(X):
            if f == "F0":
                return X[["city", "date"]].assign(F0=X.cams_pm25)
            return fr.apply_models(X, need, fr.load_models(src / "models", need.model_sha), fm.meta(P), cities, train_reference=ref)
        free, less = estimate(F), {}                                    # one frozen model for the year; the other checks only change the scores
        if year_harmonised is not None:
            less["cams_harmonised"] = estimate(year_frame(P, year_harmonised, days, ref)[0])
    out.mkdir(exist_ok=True)
    refs = [f, *[c for c in free.columns if c not in ("city", "date", f)]]                    # 2027: only F* has a frozen model, plus F0
    S = score(P, F, free, conf.city, f, refs, procs, B=B, n_order=n_order)
    note["cities_left_out"] = sorted(set(conf.city) - {s["info"]["city"] for s in S})
    rows = rows_of(S)
    RR = robust_rows(P, F, free, less, conf.city, f, dict(procs=procs, B=B, n_order=n_order))
    save(out / "rows.parquet", lambda t: rows.to_parquet(t, index=False))
    save(out / "rows_robust.parquet", lambda t: RR.to_parquet(t, index=False))
    pd.to_pickle(S, out / "scores.pkl")
    R, unseen = pt.Rows(rows), set(conf.network) - {n for c, n in zip(P.T.city, P.T.network) if c in set(choice["discovery_cities"])}
    r = test_all(R, RR, choice, conf, unseen, pd.read_parquet(src / "city_factors.parquet"), nuisance(P, S), procs)
    if part != "confirm":
        r["decision"] = None                                            # only the confirmatory part decides
    rob = robustness(R, RR, choice, conf, conf.set_index("city").iso, refs, procs)
    save(out / "robustness.csv", lambda t: rob.to_csv(t, index=False))
    save_json(out / "result.json", r | note | dict(part=part, scored_on=where, choice_sha=pio.sha256(src / "choice.json"), code=head()))
    return r | note


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["discovery", "curve", "close", "confirm", "secondary", "rescore"])
    ap.add_argument("--panel", type=Path, default=pio.PANEL)
    ap.add_argument("--procs", type=int, default=3)
    ap.add_argument("--year", type=Path, help="folder of the 2027 year made by p1v2_year.py")
    a = ap.parse_args()
    if a.cmd == "discovery":
        x = dr.OUT.with_name("f1_extra.parquet")
        r = discovery(a.panel, pd.read_parquet(dr.OUT), pd.read_parquet(x) if x.exists() else None, a.procs)
    elif a.cmd == "curve":
        r = curve_step(a.panel, parallel=a.procs)
    elif a.cmd == "close":
        r = close(a.panel)
    else:
        y = {}
        if a.year is not None:
            import p1v2_year as py
            y = py.tables(a.year)
        r = confirm(a.panel, a.procs, part=a.cmd, **y)
    print(json.dumps({k: v for k, v in r.items() if k not in ("lambda", "discovery_cities", "features", "engine")}, indent=1, default=str)[:6000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
