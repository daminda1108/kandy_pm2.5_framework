"""p1v2_tests.py -- from city scores to test decisions. The synthetic gate, the power step and the real run (p1v2_run.py) all
build their tests here, so arm, side and margin are written once (code review H5).

  Rows        indexed score rows (p1v2_score); value() returns one number per city for a test
  discovery() F*, lambda per target network, arm; discovery cities only
  jobs()      engine jobs of the family, and the cities that left each test
  h3()        prediction interval from discovery, scored on networks it never saw
  decide()    gate H1, Holm over the family fixed beforehand, then family 2 (Holm)
  moderators() choice on discovery and jobs of the between-city moderators (plan 9.2)

A choice is a dict: fstar, arm, lambda {k: {network: value}} (a single number per k is also accepted).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

import p1v2_arms as pa
import p1v2_meta as pm
import p1v2_spec as sp

TESTS = {"H1": ("less", 0.0), "H2": ("less", sp.SESOI_H2), "H4": ("less", sp.SESOI_H4),
         "H-M1": ("two.sided", 0.0), "H5": ("two.sided", 0.0)}
FAMILY2_MODERATORS = 2
# G2 candidates of plan 8.2: static column (or derived name) -> expected sign on theta(1); negative = larger gain.
G2 = {"edgar_local_share": -1, "burning_share": -1, "fire_300km": -1, "relief_p95_p5": -1, "closure": -1, "non_high_income": -1,
      "dissimilarity": -1}
# Candidates whose stated effect is on phi or on the gain from k = 1 to 3, so they are tested on theta(3) - theta(1); positive =
# smaller gain. Diameter was stated to give a larger phi AND more gain after k = 1; only the second can be tested here.
G2_H4 = {"secondary_share": 1, "uc_log_pop": -1}
CODE_NAME = {"F1": "F1", "F1-log": "F1log", "F1-linear": "F1lin", "F0": "F0"}


def _lk(lam) -> str:
    return "na" if lam is None or (isinstance(lam, float) and np.isnan(lam)) else f"{float(lam):.2f}"


class Rows:
    """Score rows of many cities, indexed. est / v name the value and variance columns (the gate also uses a one-year pair)."""

    def __init__(self, rows: pd.DataFrame, est: str = "est", v: str = "vboot"):
        b = rows[["city", "network", "quantity", "arm", "lam", "k", "ref"]].assign(est=rows[est], vboot=rows[v])
        b["lk"] = np.where(b.lam.isna(), "na", b.lam.map("{:.2f}".format))
        self.idx = {k: g[["city", "network", "est", "vboot"]] for k, g in b.groupby(["quantity", "arm", "lk", "k", "ref"], sort=False)}
        self.cities = b.drop_duplicates("city")[["city", "network"]]
        self._lam: dict = {}

    def get(self, quantity: str, arm: str, lam, k: int, ref: str) -> pd.DataFrame:
        return self.idx[(quantity, arm, _lk(lam), k, ref)]

    def value(self, test: str, choice: dict, nets=None, quantity: str | None = None) -> pd.DataFrame:
        """city, network, est, vboot of a test for the chosen F*, arm and lambdas, and `key`, the row group it came from.
        A city that has no value is absent."""
        nets = set(self.cities.network) if nets is None else set(nets)
        f, x = choice["fstar"], choice["arm"] == "X" or test == "H2"
        lam = {int(k): v for k, v in choice["lambda"].items()}

        def of(k, n):
            return float(lam[k][n]) if isinstance(lam[k], dict) else float(lam[k])
        groups: dict = {}
        for n in nets:
            groups.setdefault((of(1, n), of(3, n) if test == "H4" else None) if x else (None, None), []).append(n)
        a, out = "X" if x else "M", []
        for (l1, l3), ns in groups.items():
            key = {"H1": (quantity or "theta", a, l1, 1, f), "H2": (quantity or "h2", "X", l1, 1, ""), "H-M1": ("hm1:via", a, l1, 1, f),
                   "H4": (f"h4x:{_lk(l3)}", "X", l1, 3, f) if x else ("h4", "M", None, 3, f), "H5": ("h5", a, l1, 1, f)}[test]
            if (key[0], key[1], _lk(key[2]), key[3], key[4]) in self.idx:
                g = self.get(*key)
                g = g[g.network.isin(ns)]
                out.append(g.assign(key=pd.Series([key] * len(g), index=g.index, dtype=object)))
        d = pd.concat(out).dropna(subset=["est", "vboot"]) if out else self.cities.iloc[0:0].assign(est=0.0, vboot=0.0)
        if d.city.duplicated().any():
            raise ValueError(f"{test}: a city has two values")
        return d


# ── discovery ─────────────────────────────────────────────────────────────────────────────────
def lambda_frame(R: Rows, f: str, d_cities, ks=(1, 3), lams=pa.LAMBDA_GRID) -> pd.DataFrame:
    """theta_X(k) - theta_M(k) of the discovery cities for every lambda."""
    d, out, key = set(d_cities), [], (f, tuple(ks), len(lams))
    if key in R._lam:
        t = R._lam[key]
        return t[t.city.isin(d)]
    d = set(R.cities.city)
    for k in ks:
        if ("theta", "M", "na", k, f) not in R.idx:
            continue
        g = R.get("theta", "M", None, k, f).set_index("city").est
        for lam in lams:
            x = R.get("theta", "X", lam, k, f)
            x = x[x.city.isin(d)]
            out.append(pd.DataFrame(dict(city=x.city.to_numpy(), network=x.network.to_numpy(), k=k, lam=lam, est=x.est.to_numpy() - g.reindex(x.city).to_numpy())))
    R._lam[key] = pd.concat(out, ignore_index=True)
    return R._lam[key][R._lam[key].city.isin(d_cities)]


def choose_fstar(R: Rows, d_cities) -> sp.FStarChoice:
    """Amendment 3 A2, from the log MSE of each candidate on discovery. The choice comes back under its code name."""
    t = {c: R.get("mse_F", "F", None, 0, n).set_index("city") for c, n in CODE_NAME.items()}
    net = t["F1"].network[sorted(d_cities)]
    r = sp.choose_fstar({c: x.est[net.index].to_numpy() for c, x in t.items()}, net.to_numpy())
    r.choice = CODE_NAME[r.choice]
    return r


def discovery(R: Rows, f: str, d_cities, zone, targets=None, ks=(1, 3), lams=pa.LAMBDA_GRID) -> dict:
    """zone(network) -> discovery cities allowed for that network. Arm: X if its bound on discovery is below 0 (plan 5.2).
    A network for which no allowed city has k inputs takes its lambda of the first k (Amendment 10, reading 14); the choice
    lists it under lambda_borrowed."""
    c = dict(fstar=f, arm="M")
    targets = sorted(set(R.cities.network)) if targets is None else targets
    L, z = lambda_frame(R, f, d_cities, ks, lams), {n: list(zone(n)) for n in targets}
    c["lambda"], c["lambda_borrowed"] = {}, {}
    for k in ks:
        g = L[L.k == k]
        own = z if k == ks[0] else {n: v for n, v in z.items() if set(v) & set(g.city)}
        t = pm.lambda_table(g, d_cities, own)[k] if own else {}
        c["lambda"][k] = {n: t[n] if n in t else c["lambda"][ks[0]][n] for n in targets}
        if len(own) < len(z):
            c["lambda_borrowed"][k] = sorted(set(z) - set(own))
    h2 = R.value("H2", c, set(R.cities.network[R.cities.city.isin(d_cities)]))
    c["arm"] = pm.choose_arm(h2[h2.city.isin(d_cities)], d_cities)
    return c


# ── jobs and decisions ────────────────────────────────────────────────────────────────────────
def jobs(R: Rows, choice: dict, conf: pd.DataFrame, tests=("H1", "H2", "H4", "H-M1"), prefix: str = "") -> tuple[pd.DataFrame, dict]:
    """conf: city, network, k_city of the confirmation set. Returns engine jobs and, per test, how many cities it expected and
    which had no value."""
    J, left = [], {}
    for t in tests:
        want = conf[conf.k_city >= (3 if t == "H4" else 1)]
        d = R.value(t, choice, set(want.network))
        d = d[d.city.isin(want.city)]
        left[t] = dict(expected=len(want), networks=int(want.network.nunique()), used=len(d), networks_used=int(d.network.nunique()),
                       without_value=sorted(set(want.city) - set(d.city)))
        if d.network.nunique() > 1:
            J.append(pm.make_job(prefix + t, d, *TESTS[t]))
    return (pd.concat(J, ignore_index=True) if J else pd.DataFrame()), left


def h3(R: Rows, choice: dict, d_fit, n_d_networks: int, unseen: pd.DataFrame) -> dict:
    """d_fit: engine row of H1 on discovery with each city's own V. unseen: city, network never seen by any discovery fit."""
    g = R.value("H1", choice, set(unseen.network))
    g = g[g.city.isin(unseen.city)]
    lo, hi = pm.h3_pi(d_fit, n_d_networks, g.vboot.to_numpy())
    return pm.h3_test(pd.DataFrame(dict(network=g.network, hit=(g.est >= lo) & (g.est <= hi)))) | dict(cities=len(g))


def h5_p(primary: float, equal_weight: float | None, m_t5: float | None) -> float:
    """H5 must also reject with equal-weight truth and, where it exists, with five truth sites (plan 9.2)."""
    p = [primary, equal_weight] + ([] if m_t5 is None else [m_t5])
    return 1.0 if any(x is None or not np.isfinite(x) for x in p) else float(max(p))


def decide(p: dict, fam: dict, h3_in_band: bool | None = None, family2: dict | None = None) -> dict:
    """p: {test: p-value or NaN} for H1 and every family member. fam: p1v2_spec.confirmatory_family, fixed before the scores.
    A member without an entry in p is an error; a missing p-value is p = 1."""
    miss = [t for t in ("H1", *fam["family"]) if t not in p]
    if miss:
        raise KeyError(f"no result for {miss}: the family was fixed before scoring")
    out = pm.family(p["H1"], {t: p[t] for t in fam["family"]}, {"H3": bool(h3_in_band)})
    r = dict(rejected=out, no_p=[t for t in ("H1", *fam["family"]) if not np.isfinite(p[t])], secondary=[t for t, s in fam["status"].items() if s == "secondary"])
    if family2 is not None:
        if fam["family2"] != "gated":
            raise ValueError("family 2 was dropped by the count rule")
        r["family2"] = pm.holm(family2) if out["H1"] else {t: False for t in family2}
    return r


# ── between-city moderators (plan 9.2, 10.1) ──────────────────────────────────────────────────
def mundlak(d: pd.DataFrame, x: pd.Series, nuisance: pd.DataFrame | None = None) -> pd.DataFrame:
    """Standardised moderator split into the network mean (m_between) and the deviation from it (m_within)."""
    d = d.assign(x=d.city.map(x)).dropna(subset=["x"])
    d["x"] = (d.x - d.x.mean()) / d.x.std()
    d["m_between"] = d.groupby("network").x.transform("mean")
    d["m_within"] = d.x - d.m_between
    if nuisance is not None:
        for c in nuisance:
            v = d.city.map(nuisance[c])
            if v.isna().any():
                raise ValueError(f"nuisance {c} missing")
            d["m_n_" + c] = (v - v.mean()) / v.std()
    drop = [c for c in d.columns if c.startswith("m_") and not d[c].std() > 1e-9]
    return d.drop(columns=drop)


def moderator_job(name: str, d: pd.DataFrame, x: pd.Series, sign: int, nuisance: pd.DataFrame | None = None) -> pd.DataFrame:
    """One-sided test of the network-level slope in the stated direction. The slope within networks is adjusted for."""
    z = mundlak(d, x, nuisance)
    J = pm.make_job(name, z, "less" if sign < 0 else "greater")
    for c in [c for c in z.columns if c.startswith("m_")]:
        J[c] = z[c].to_numpy()
    return J.assign(test="m_between")


def moderators(R: Rows, choice: dict, X: pd.DataFrame, d_nets, nuisance: pd.DataFrame | None = None, n_proc: int = 1) -> tuple[list, pd.DataFrame]:
    """X: candidate columns indexed by city. Picks at most two: the largest standardised slope among those whose stated sign has
    probability >= 0.9 on discovery (one-sided t of the REML fit, flat prior)."""
    J, sg = [], {}
    for t, cand in (("H1", G2), ("H4", G2_H4)):
        d = R.value(t, choice, d_nets)
        for c, s in cand.items():
            if c in X and X[c].reindex(d.city).std() > 0:
                J.append(moderator_job(f"{t}|{c}", d, X[c], s, nuisance).assign(alt="fit"))         # only the fit is used: no bootstrap
                sg[f"{t}|{c}"] = s
    res = pd.concat([pm.run_engine(j, 1) for j in J], ignore_index=True)
    res["sign"] = res.job.map(sg)
    res["p_sign"] = stats.t.cdf(res.sign * res.est / res.se_reml, res.df_reml)
    ok = res[(res.p_sign >= 0.9) & np.isfinite(res.est)]
    return ok.reindex(ok.est.abs().sort_values(ascending=False).index).job.head(FAMILY2_MODERATORS).tolist(), res
