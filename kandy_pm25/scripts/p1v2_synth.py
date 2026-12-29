"""Paper 1 v2 synthetic gate (frozen plan §12.4; Amendment 3 F2). SYNTHETIC DATA ONLY: this module never reads panel
PM2.5.

Generator (arm / scorer / meta level, a fixed synthetic F), ported from the simulation review's world
(`p1v2_sim/core_world.py`, planning values in `20_review_math_stats_simulation.md` §2) with the gate's additions:
  * a shared network siting bias: every monitor of network n (inputs AND truth) reads exp(s_n) times the field, and F
    does not (s_n ~ N(SHARED_MEAN, SHARED_SD)); invisible to the estimand by construction (F8);
  * input-truth error covariance: the site deviation carries a spatial GP whose range (25-60 km) exceeds the city,
    so inputs and truth share error; its share of MSE_k grows with k as the idiosyncratic part averages away;
  * sigma2_T over-estimated 1.5x in theta* (`sigma2T_scale`);
  * planted knobs: F_scale (theta1), hm1_kappa (delta of H-M1); curve phi, gamma follow from the site structure.

Known answer. Each bank city is scored twice with the SAME structure, partitions and orderings: on its window
(1,015 scored days + 30 burn-in, bootstrap V) and on an independent long ORACLE series (no bootstrap). The oracle value
is the city's population value of every quantity; var(theta_hat - oracle) = V (1 + D / L_oracle).
Meta-level nulls are placed exactly by location shift: the engine (REML, CR2, wild bootstrap) is location-equivariant,
so shifting every city's y by (null - population mean) gives the test's behaviour at its least favourable null with
the bank's real variance structure (as in the simulation review §1). Population mean = network-weighted bank mean of
the oracle values of the same quantity (same lambda).

Commands
    python p1v2_synth.py bank  --out DIR --networks 160 --procs 4 [--oracle-days 6000]
    python p1v2_synth.py gate  --out DIR --reps 1000 --sizes 8,12,19,28 --procs 4
    python p1v2_synth.py plumb --out DIR --reps 3 --procs 3   (the real run, start to end, on a made-up panel)

Pass criteria (§12.4): 90 % interval coverage of theta_c(1) in [0.85, 0.95]; type-I error of H1, H2, H4 and H5
<= alpha under their nulls (H4 null at exactly log 0.9, H2 at log 0.95 per F5); gate + Holm FWER <= 0.05.
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import itertools
import math
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.signal import lfilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p1v2_arms as pa      # noqa: E402
import p1v2_meta as pm      # noqa: E402
import p1v2_score as ps     # noqa: E402
import p1v2_spec as sp      # noqa: E402
import p1v2_tests as pt     # noqa: E402

PLANNING = dict(
    log_mu_mean=np.log(15.0), log_mu_sd=0.45, seas_amp=(0.15, 0.40), syn_sd=(0.25, 0.40), syn_phi=0.75,
    epi_rate=5.0, epi_mag=(0.4, 1.0), epi_len=(1, 5), vent_coef=0.15,
    nug_sd_med=0.09, nug_sd_lsd=0.30, nug_phi=0.4, gp_sd=0.10, gp_range_km=(25.0, 60.0), gp_phi=0.6,
    b_sd=0.126, grad=(0.05, 0.20), traffic_share=0.15, traffic_off=0.25, traffic_nug=1.5,
    inst_sd=0.7, inst_rel=0.03, p_miss=0.04, outage_rate=3.0, outage_len=15.0,
    F_beta_net_sd=0.25, F_beta_city_sd=0.10, F_seas=(0.0, 0.20), F_err_med=0.28, F_err_lsd=0.30, F_phi=0.6,
    F0_extra_err=0.20, F0_extra_bias_sd=0.25,
    shared_mean=0.10, shared_sd=0.10,
)
WINDOW_START = pd.Timestamp("2023-07-01")
BURN = 30
N_SCORED = 1015                    # 2023-07-31 -> 2026-05-11
KS = (1, 2, 3, 5, 8)
R_PART = 5


@dataclasses.dataclass
class Scenario:
    name: str = "base"
    seed: int = 20261220
    F_scale: float = 1.0
    hm1_kappa: float = 0.0
    sigma2T_scale: float = 1.5
    oracle_days: int = 6000
    n_sites: tuple = (5, 22)
    radius_km: tuple = (5.0, 25.0)
    n_order: int = pa.N_ORDER
    B: int = ps.B_BOOT

    def p(self, k):
        return PLANNING[k]


# ------------------------------------------------------------------------------------------------ world
def _ar1(rng, n_t, n_s, phi, sd):
    e = rng.standard_normal((n_t, n_s))
    x = lfilter([np.sqrt(1 - phi ** 2)], [1, -phi], e, axis=0)
    x[0] = e[0]
    return x * sd


def make_network(sc, rng):
    P = sc.p
    return dict(F_beta=rng.normal(0, P("F_beta_net_sd")), F_err=P("F_err_med") * np.exp(rng.normal(0, P("F_err_lsd"))),
                inst_sd=P("inst_sd") * np.exp(rng.normal(0, 0.3)), miss_mult=np.exp(rng.normal(0, 0.4)),
                shared=rng.normal(P("shared_mean"), P("shared_sd")),
                F0_bias=rng.normal(0, P("F0_extra_bias_sd")))


def make_city(sc, net, rng):
    P = sc.p
    R = rng.uniform(*sc.radius_km)
    g = np.linspace(-R, R, 31)
    gx, gy = np.meshgrid(g, g)
    inside = gx ** 2 + gy ** 2 <= R ** 2
    gx, gy = gx[inside], gy[inside]
    rr = np.hypot(gx, gy)
    pop = np.exp(-rr ** 2 / (2 * (0.45 * R) ** 2))
    for _ in range(rng.integers(0, 3)):
        cx, cy = rng.uniform(-0.6 * R, 0.6 * R, 2)
        pop += rng.uniform(0.2, 0.6) * np.exp(-((gx - cx) ** 2 + (gy - cy) ** 2) / (2 * (0.2 * R) ** 2))
    pop *= np.exp(rng.normal(0, 0.3, pop.size)); pop /= pop.sum()
    n = int(rng.integers(sc.n_sites[0], sc.n_sites[1] + 1))
    sx, sy = [], []
    while len(sx) < n:
        if sx and rng.random() < 0.2:
            j = rng.integers(len(sx)); a, d = rng.uniform(0, 2 * np.pi), rng.uniform(0.2, 1.9)
            x, y = sx[j] + d * np.cos(a), sy[j] + d * np.sin(a)
        else:
            x, y = rng.normal(0, 0.38 * R, 2)
        if x * x + y * y <= R * R:
            sx.append(x); sy.append(y)
    sx, sy = np.array(sx), np.array(sy)
    traffic = rng.random(n) < P("traffic_share")
    if traffic.all():
        traffic[0] = False
    b = rng.normal(-0.5 * P("b_sd") ** 2, P("b_sd"), n) + traffic * P("traffic_off")
    nug = P("nug_sd_med") * np.exp(rng.normal(0, P("nug_sd_lsd"))) * np.where(traffic, P("traffic_nug"), 1.0)
    return dict(R=R, gx=gx, gy=gy, pop=pop, sx=sx, sy=sy, n=n, traffic=traffic, b=b, nug=nug,
                grad=rng.uniform(*P("grad")), gp_range=rng.uniform(*P("gp_range_km")),
                mu=rng.normal(P("log_mu_mean"), P("log_mu_sd")), seas_amp=rng.uniform(*P("seas_amp")),
                seas_ph=rng.uniform(0, 2 * np.pi), syn_sd=rng.uniform(*P("syn_sd")),
                F_beta=(net["F_beta"] + rng.normal(0, P("F_beta_city_sd"))) * sc.F_scale,
                F_seas_amp=rng.uniform(*P("F_seas")) * sc.F_scale, F_seas_ph=rng.uniform(0, 2 * np.pi),
                F_err=net["F_err"] * sc.F_scale, inst_sd=net["inst_sd"], miss_mult=net["miss_mult"],
                shared=net["shared"], F0_bias=net["F0_bias"],
                centre=((pop * gx).sum(), (pop * gy).sum()))


def simulate(sc, cs, dates, rng):
    """Daily series for the given dates. Returns y (n_t, n), F1, F0, vent."""
    P = sc.p
    n_t = len(dates)
    doy = dates.dayofyear.to_numpy() + 365.25 * (dates.year.to_numpy() - 2000)
    seas = cs["seas_amp"] * np.sin(2 * np.pi * doy / 365.25 + cs["seas_ph"])
    syn = _ar1(rng, n_t, 1, P("syn_phi"), cs["syn_sd"])[:, 0]
    vent = _ar1(rng, n_t, 1, 0.6, 1.0)[:, 0]
    epi = np.zeros(n_t)
    for st in np.flatnonzero(rng.random(n_t) < P("epi_rate") / 365.25):
        L = int(rng.integers(P("epi_len")[0], P("epi_len")[1] + 1))
        mag = rng.uniform(*P("epi_mag"))
        prof = mag * np.sin(np.linspace(0.3, np.pi - 0.3, L)) ** 0.5 if L > 1 else np.array([mag])
        seg = epi[st:st + L]
        epi[st:st + L] = np.maximum(seg, prof[:seg.size])
    logC = cs["mu"] + seas + syn + epi - P("vent_coef") * vent
    het = np.exp(-sc.hm1_kappa * vent)
    px, py = cs["sx"], cs["sy"]
    d = np.hypot(px[:, None] - px[None], py[:, None] - py[None])
    Lc = np.linalg.cholesky(np.exp(-d / cs["gp_range"]) + 1e-9 * np.eye(len(px)))
    gp = (_ar1(rng, n_t, len(px), P("gp_phi"), 1.0) @ Lc.T) * P("gp_sd") * het[:, None]
    nug = _ar1(rng, n_t, cs["n"], P("nug_phi"), cs["nug"]) * het[:, None]
    r_s = np.hypot(cs["sx"], cs["sy"]) / cs["R"]
    log_site = logC[:, None] + cs["shared"] - cs["grad"] * r_s[None] ** 2 + cs["b"][None] + gp + nug
    y = np.exp(log_site) * (1 + P("inst_rel") * rng.standard_normal((n_t, cs["n"]))) \
        + cs["inst_sd"] * rng.standard_normal((n_t, cs["n"]))
    miss = rng.random((n_t, cs["n"])) < P("p_miss") * cs["miss_mult"]
    for s in range(cs["n"]):
        for st in np.flatnonzero(rng.random(n_t) < P("outage_rate") * cs["miss_mult"] / 365.25):
            miss[st:st + int(rng.geometric(1.0 / P("outage_len"))), s] = True
    y[miss] = np.nan
    r_g = np.hypot(cs["gx"], cs["gy"]) / cs["R"]
    log_pw = logC + np.log((cs["pop"] * np.exp(-cs["grad"] * r_g ** 2)).sum())   # population field, no micro terms
    Fseas = cs["F_seas_amp"] * np.sin(2 * np.pi * doy / 365.25 + cs["F_seas_ph"])
    F1 = np.exp(log_pw + cs["F_beta"] + Fseas + _ar1(rng, n_t, 1, P("F_phi"), cs["F_err"])[:, 0])
    F0 = np.exp(np.log(F1) + cs["F0_bias"] + _ar1(rng, n_t, 1, 0.5, P("F0_extra_err"))[:, 0])
    return y, F1, F0, vent


# ------------------------------------------------------------------------------------------------ truth partitions
def voronoi_pop(px, py, gx, gy, pop):
    d2 = (gx[:, None] - px[None]) ** 2 + (gy[:, None] - py[None]) ** 2
    return np.bincount(np.argmin(d2, 1), weights=pop, minlength=len(px))


def cap_weights(w, cap=0.5):
    w = np.asarray(w, float) / np.sum(w)
    for _ in range(50):
        over = w > cap + 1e-12
        if not over.any():
            break
        excess = (w[over] - cap).sum(); w[over] = cap
        free = ~over & (w < cap)
        if not free.any():
            break
        w[free] += excess * w[free] / w[free].sum()
    return w / w.sum()


def draw_partitions(cs, rng, k_try=(8, 5, 3, 1), m_T=3, R=R_PART, attempts=200, block=pa.BLOCK_KM):
    """§3.2 on synthetic geometry (stand-in for p1v2_truth.py): m_T truth sites, one per population tercile of the
    sites' Voronoi cells in turn (plain draw if a tercile is empty), >= block km apart; pool = non-industrial sites
    > block km from every truth site (no industrial sites are generated). Truth excludes traffic sites."""
    sx, sy, n = cs["sx"], cs["sy"], cs["n"]
    cellpop = voronoi_pop(sx, sy, cs["gx"], cs["gy"], cs["pop"])
    elig = [i for i in range(n) if not cs["traffic"][i]]
    if len(elig) < m_T:
        return None
    terc = np.digitize(cellpop, np.quantile(cellpop[elig], [1 / 3, 2 / 3]))
    for kc in k_try:
        parts = []
        for _ in range(attempts):
            chosen = []
            for tq in range(m_T):
                far = [i for i in elig if i not in chosen and all(np.hypot(sx[i] - sx[j], sy[i] - sy[j]) >= block
                                                                  for j in chosen)]
                cand = [i for i in far if terc[i] == tq % 3] or far
                if not cand:
                    chosen = None; break
                chosen.append(int(rng.choice(cand)))
            if chosen is None:
                continue
            d = np.hypot(sx[:, None] - sx[chosen][None], sy[:, None] - sy[chosen][None])
            pool = [i for i in range(n) if i not in chosen and (d[i] > block).all()]
            if len(pool) >= kc + 1:
                w = cap_weights(voronoi_pop(sx[chosen], sy[chosen], cs["gx"], cs["gy"], cs["pop"]))
                parts.append(dict(truth=tuple(chosen), pool=tuple(pool), w=w, seed=int(rng.integers(2 ** 31))))
                if len(parts) == R:
                    return kc, parts
    return None


# ------------------------------------------------------------------------------------------------ stage 1
def _city_input(sc, cs, parts, kc, net_id, city_id, dates, n_burn, rng, subsets, seed):
    y, F1, F0, vent = simulate(sc, cs, dates, rng)
    n_t = len(dates)
    scored = np.zeros(n_t, bool); scored[n_burn:] = True
    window = np.ones(n_t, bool)
    ym = pd.PeriodIndex(dates, freq="M")
    via = vent - pd.Series(vent).groupby(ym.month).transform("median").to_numpy()
    q = np.quantile(via[scored], [1 / 3, 2 / 3])
    low, high = scored & (via <= q[0]), scored & (via > q[1])
    return ps.CityInput(city=f"n{net_id:03d}c{city_id}", network=f"n{net_id:03d}", dates=dates, window=window,
                        scored=scored, Y=y, sx=cs["sx"], sy=cs["sy"], is_traffic=cs["traffic"],
                        F={"F1": F1, "F0": F0}, partitions=parts, ks=tuple(k for k in KS if k <= kc),
                        centre=cs["centre"], strata={"via": (low, high)}, seed=seed)


def bank_network(args):
    sc, net_id, out = args
    rng = np.random.default_rng([sc.seed, net_id])
    net = make_network(sc, rng)
    n_city = int(rng.integers(1, 7))
    res = []
    for c in range(n_city):
        crng = np.random.default_rng([sc.seed, net_id, c])
        cs = make_city(sc, net, crng)
        pr = draw_partitions(cs, crng)
        if pr is None:
            continue
        kc, parts = pr
        ks = tuple(k for k in KS if k <= kc)
        subsets = [pa.make_subsets(p["pool"], ks, np.random.default_rng([sc.seed, net_id, c, p["seed"]]), sc.n_order)
                   for p in parts]
        dates = pd.date_range(WINDOW_START, periods=BURN + N_SCORED, freq="D")
        ci = _city_input(sc, cs, parts, kc, net_id, c, dates, BURN, np.random.default_rng([sc.seed, net_id, c, 1]),
                         subsets, seed=int(crng.integers(2 ** 31)))
        win = ps.score_city(ci, "F1", refs=["F1", "F0"], B=sc.B, sigma2T_scale=sc.sigma2T_scale, subsets=subsets, extras=False)
        # Branch B: one more year of the same city, independent of the window
        yi = _city_input(sc, cs, parts, kc, net_id, c, pd.date_range("2027-03-02", periods=BURN + 366), BURN,
                         np.random.default_rng([sc.seed, net_id, c, 3]), subsets, seed=ci.seed + 1)
        yr = ps.score_city(yi, "F1", refs=["F1", "F0"], B=sc.B, sigma2T_scale=sc.sigma2T_scale, subsets=subsets, extras=False)
        odates = pd.date_range("1990-01-01", periods=BURN + sc.oracle_days, freq="D")
        oi = _city_input(sc, cs, parts, kc, net_id, c, odates, BURN, np.random.default_rng([sc.seed, net_id, c, 2]),
                         subsets, seed=ci.seed)
        orc = ps.score_city(oi, "F1", refs=["F1", "F0"], B=0, sigma2T_scale=sc.sigma2T_scale, subsets=subsets,
                            check=False, extras=False)
        w = win["rows"]
        o = orc["rows"][["quantity", "arm", "lam", "k", "ref", "est"]].rename(columns={"est": "oracle"})
        key = ["quantity", "arm", "lam", "k", "ref"]
        y = yr["rows"][["quantity", "arm", "lam", "k", "ref", "est", "vboot"]].rename(columns={"est": "est_year", "vboot": "vboot_year"})
        m = w.merge(o, on=key, how="left").merge(y, on=key, how="left")
        m["kc"] = kc
        m["n_sites"] = cs["n"]
        res.append(m)
    return res


def build_bank(out: Path, sc: Scenario, n_networks: int, procs: int):
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    jobs = [(sc, i, out) for i in range(n_networks)]
    frames = []
    with ProcessPoolExecutor(procs) as ex:
        for i, res in enumerate(ex.map(bank_network, jobs, chunksize=1)):
            frames += [r for r in res if len(r)]
            if (i + 1) % 10 == 0:
                print(f"  {i + 1}/{n_networks} networks, {time.time() - t0:6.0f}s", flush=True)
    bank = pd.concat(frames, ignore_index=True)
    bank.to_parquet(out / f"bank_{sc.name}.parquet", index=False)
    (out / f"bank_{sc.name}.json").write_text(json.dumps(dict(dataclasses.asdict(sc), n_networks=n_networks,
                                                              seconds=time.time() - t0, D=N_SCORED), default=str,
                                                         indent=1))
    return bank


# ------------------------------------------------------------------------------------------------ stage 2
# The gate's own copy of side and margin, written as numbers: a wrong margin in p1v2_tests.py shows up as a wrong size.
EXPECTED = {"H1": ("less", 0.0), "H2": ("less", -0.051293294387550578), "H4": ("less", -0.105360515657826281),
            "H-M1": ("two.sided", 0.0), "H5": ("two.sided", 0.0)}
MAX_NO_P = 0.005                   # share of tests without a p-value; each one also counts as a false rejection
PLANT_SE, PLANT_MIN = 4.0, 0.85       # a planted effect of 4 standard errors must be found this often
WRONG_MAX = 0.02                   # rejections of a one-sided test when the same effect points the other way


class Bank:
    """Bank rows for the window (Branch A and every discovery choice) and for one independent year (Branch B)."""

    def __init__(self, bank: pd.DataFrame):
        self.b = bank
        self.rows = {"window": pt.Rows(bank), "year": pt.Rows(bank, "est_year", "vboot_year")}
        self.oracle = pt.Rows(bank, "oracle", "vboot")
        self.cities = bank.drop_duplicates("city")[["city", "network", "kc"]].rename(columns={"kc": "k_city"})
        self.nets = np.array(sorted(self.cities.network.unique()))
        self._pop, self._sd = {}, {}

    def get(self, quantity, arm, lam, k, ref):
        """city, network, est, vboot, oracle."""
        g = self.rows["window"].get(quantity, arm, lam, k, ref)
        return g.assign(oracle=self.oracle.get(quantity, arm, lam, k, ref).est)

    def pop(self, key, when: str = "window") -> tuple:
        """(mean, SD between networks) of the network means over the whole bank. The mean places the null (author decision
        2026-12-20): each replicate is a draw from a bank whose own mean is exactly the null; the bank's offset from the
        truth is checked separately (bias_check)."""
        if (key, when) not in self._pop:
            m = self.rows[when].get(*key).dropna(subset=["est"]).groupby("network").est.mean()
            self._pop[key, when] = (float(m.mean()), float(m.std(ddof=1)))
        return self._pop[key, when]

    def bias_check(self, keys: dict) -> dict:
        """Network-weighted mean of (window - oracle) per quantity, with a network-cluster SE. The scorer is
        unbiased for a quantity if |bias| <= 2 SE or |bias| < 0.01 on the log scale."""
        out = {}
        for name, key in keys.items():
            g = self.get(*key).dropna(subset=["est", "oracle"])
            d = (g.est - g.oracle).groupby(g.network).mean()
            b, se = float(d.mean()), float(d.std(ddof=1) / np.sqrt(len(d)))
            out[name] = dict(bias=b, se=se, n_networks=int(len(d)), ok=bool(abs(b) <= 2 * se or abs(b) < 0.01))
        return out


def replicate_jobs(bank: Bank, branch: str, M: int, rep: int, seed: int):
    """One replicate, through the code of the real run (p1v2_tests). Branch A: M confirmation networks beside 2 M / 3 discovery
    networks, both on the window. Branch B: M networks in all, 40 % of them discovery on the window; the tests run on all M in
    the independent year and H3 on the networks discovery did not see."""
    rng = np.random.default_rng([seed, M, rep, "AB".index(branch)])
    n_d = max(8, int(round(2 * M / 3))) if branch == "A" else max(3, int(round(0.4 * M)))
    perm = rng.permutation(bank.nets)[:n_d + M if branch == "A" else M]
    D, new = set(perm[:n_d]), set(perm[n_d:])
    when = "window" if branch == "A" else "year"
    C = bank.cities[bank.cities.network.isin(perm)]
    d_cities = C[C.network.isin(D)]
    zone = {n: d_cities.city[d_cities.network != n].tolist() for n in perm}
    choice = pt.discovery(bank.rows["window"], "F1", set(d_cities.city), zone.__getitem__, perm)
    conf = C[C.network.isin(new)] if branch == "A" else C
    R, out, shift = bank.rows[when], [], {}
    tag = f"{branch}|{M}|{rep}"
    left = 0
    for t, (alt, margin) in EXPECTED.items():
        J, info = pt.jobs(R, choice, conf, (t,), f"{tag}|")
        left += info[t]["expected"] - info[t]["used"]
        d = R.value(t, choice, set(conf.network)).set_index("city")
        ps_ = {k: bank.pop(k, when) for k in set(d.key)}
        mu = J.city.map(d.key.map(lambda k: ps_[k][0]))
        out.append(J.assign(yi=J.yi - mu + margin, job=J.job + "|null"))       # the null, by the gate's own margin
        shift[t] = -PLANT_SE * float(np.mean([v[1] for v in ps_.values()])) / np.sqrt(J.network.nunique())
        if t == "H1":
            out.append(J.assign(job=J.job + "|world"))
    g = bank.rows["window"].value("H1", choice, D)
    out.append(pm.make_job(f"{tag}|H3|fit", g, "fit", 0.0, pool=False))
    rec = dict(branch=branch, M=M, rep=rep, arm=choice["arm"], lam1=float(np.median(list(choice["lambda"][1].values()))), n_D=len(D),
               p3=int(conf[conf.k_city >= 3].network.nunique()), left=left, shift=shift)
    return pd.concat(out, ignore_index=True), rec, (choice, C[C.network.isin(new)][["city", "network"]], len(D))


def shifted_p(e, shift: float, alt: str) -> float:
    """p-value of the null job `e` after every city is moved by `shift`. In a model with a mean only, a constant shift moves the
    estimate and leaves the variances and the degrees of freedom as they are, so no new fit is needed. Not for the bootstrap."""
    from scipy import stats
    if e.cwb != "no":
        return np.nan

    def p(se, df):
        t = (e.est + shift) / se
        return stats.t.cdf(t, df) if alt == "less" else 2 * stats.t.sf(abs(t), df)
    return max(p(e.se_reml, e.df_reml), p(e.se_cr2, e.df_cr2))


def _worker(a):
    bank, seed, items = a
    return [replicate_jobs(bank, b, m, r, seed) for b, m, r in items]


def outside_engine(folder: Path, jobs: pd.DataFrame) -> pd.DataFrame:
    """Engine results computed elsewhere (p1v2_gate_kaggle.py): only if they are for exactly these jobs."""
    sent = pd.concat([pd.read_csv(f) for f in sorted(folder.glob("in*.csv.gz"))], ignore_index=True)
    a, b = (d.sort_values(["job", "city"]).reset_index(drop=True) for d in (sent, jobs))
    same = len(a) == len(b) and all((a[c] == b[c]).all() for c in ("job", "network", "city", "alt"))
    if not same or max(np.abs(a[c] - b[c]).max() for c in ("yi", "vi", "margin")) > 1e-12:
        raise SystemExit("the jobs computed elsewhere are not the jobs of this gate")
    res = pd.concat([pd.read_csv(f) for f in sorted(folder.glob("engine_*.csv.gz"))], ignore_index=True)
    if res.job.duplicated().any() or set(res.job) != set(jobs.job):
        raise SystemExit("some jobs are missing or doubled in the results computed elsewhere")
    return res


def run_gate(out: Path, bank_name: str, sizes, reps: int, procs: int, seed: int = 20261221, engine: Path | None = None):
    from scipy import stats
    if any(pt.TESTS[t][0] != a or abs(pt.TESTS[t][1] - m) > 1e-12 for t, (a, m) in EXPECTED.items()):
        raise SystemExit(f"p1v2_tests.TESTS {pt.TESTS} is not what the gate expects")
    bank = Bank(pd.read_parquet(out / f"bank_{bank_name}.parquet"))
    meta = json.loads((out / f"bank_{bank_name}.json").read_text())
    L_or, D_days = meta["oracle_days"], meta["D"]
    t0 = time.time()
    items = [(b, m, r) for b in "AB" for m in sizes for r in range(reps)]
    with ProcessPoolExecutor(procs) as ex:
        parts = [x for y in ex.map(_worker, [(bank, seed, items[i::procs]) for i in range(procs)]) for x in y]
    jobs, recs = pd.concat([p[0] for p in parts], ignore_index=True), [p[1] for p in parts]
    h3in = {(p[1]["branch"], p[1]["M"], p[1]["rep"]): p[2] for p in parts}
    print(f"  {jobs.job.nunique()} engine jobs built in {time.time() - t0:.0f}s", flush=True)
    res = (pm.run_engine(jobs, n_proc=procs) if engine is None else outside_engine(engine, jobs)).set_index("job")
    res.to_csv(out / f"gate_{bank_name}_engine.csv")
    print(f"  engine done {time.time() - t0:.0f}s", flush=True)
    rows = []
    for rec in recs:
        key = (rec["branch"], rec["M"], rec["rep"])
        tag = "|".join(map(str, key))
        row = {k: v for k, v in rec.items() if k != "shift"}
        for t in EXPECTED:
            e = res.loc[f"{tag}|{t}|null"]
            row |= {f"p_{t}": e.p, f"preml_{t}": e.p_reml, f"pcr2_{t}": e.p_cr2, f"dfcr2_{t}": e.df_cr2, f"cwb_{t}": e.cwb,
                    f"ci_reml_{t}": abs(e.est) <= stats.t.ppf(0.95, e.df_reml) * e.se_reml,
                    f"ci_cr2_{t}": abs(e.est) <= stats.t.ppf(0.95, e.df_cr2) * e.se_cr2}
            row[f"effect_{t}"] = shifted_p(e, rec["shift"][t], EXPECTED[t][0])
            if EXPECTED[t][0] == "less":
                row[f"wrong_{t}"] = shifted_p(e, -rec["shift"][t], "less")
        row["p_H1_world"] = res.p[f"{tag}|H1|world"]
        choice, unseen, n_d = h3in[key]
        h3 = pt.h3(bank.rows["window" if rec["branch"] == "A" else "year"], choice, res.loc[f"{tag}|H3|fit"], n_d, unseen)
        row |= dict(p_H3=h3["p"], cov_H3=h3["coverage"], band_H3=h3["in_band"])
        # the family as the count rules make it (H-M1 kept in Branch B), and the worst case with every member kept;
        # H1 at its world value, the others at their nulls
        n_new = unseen.network.nunique()
        fam = sp.confirmatory_family(rec["branch"], rec["M"], rec["p3"], n_new, 1.0, n_new)
        every = dict(fam, family=[t for t in ("H2", "H3", "H4", "H-M1") if t != "H2" or rec["M"] >= sp.H2_MIN_CONF_NETWORKS])
        p = dict(H1=row["p_H1_world"], H3=h3["p"], **{t: row[f"p_{t}"] for t in ("H2", "H4", "H-M1")})
        for nm, f in (("rule", fam), ("all", every)):
            r = pt.decide(p, f, h3["in_band"])["rejected"]
            row[f"false_{nm}"] = any(r.get(t, False) for t in ("H2", "H4", "H-M1"))
        row["gate"] = r["H1"]
        rows.append(row)
    G = pd.DataFrame(rows)
    G.to_csv(out / f"gate_{bank_name}_reps.csv", index=False)
    # stage-1 coverage of city theta against the oracle (F2 criterion)
    cov = city_coverage(bank, D_days, L_or)
    cov.to_csv(out / f"gate_{bank_name}_citycov.csv", index=False)
    summ = summarise(G, cov, reps)
    summ["known_answer"] = known_answer(bank)
    summ["bias_check"] = bank.bias_check({
        "theta M(1)": ("theta", "M", None, 1, "F1"), "theta X(1) l0.80": ("theta", "X", 0.8, 1, "F1"),
        "H2 X1 vs M1 l0.80": ("h2", "X", 0.8, 1, ""), "H4 M": ("h4", "M", None, 3, "F1"),
        "H-M1 M": ("hm1:via", "M", None, 1, "F1"), "H5 M": ("h5", "M", None, 1, "F1")})
    summ["verdict"]["bias_ok"] = all(v["ok"] for v in summ["bias_check"].values())
    summ["plain_scorer_max_difference"] = plain_check()
    summ["verdict"]["plain_scorer_ok"] = summ["plain_scorer_max_difference"] < 1e-8
    (out / f"gate_{bank_name}_summary.json").write_text(json.dumps(summ, indent=1, default=float))
    return summ


# ------------------------------------------------------------------------------------------------ a second scorer
def plain_score(ci: ps.CityInput, lam: float) -> dict:
    """The main quantities written out day by day from the plan's formulas, without any function of p1v2_arms or p1v2_score."""
    F, Y, nT = ci.F["F1"], ci.Y, len(ci.dates)
    days = [t for t in range(nT) if ci.scored[t]]
    lo, hi = ci.strata["via"]
    month = [(d.year, d.month) for d in ci.dates]
    acc: dict = {}

    def arms(sub):
        """M, R, X on every day: M is the mean of the valid inputs; R scales F by the past 90 days only."""
        logs = [math.log(max(sum(v) / len(v), 1.0)) - math.log(max(F[t], 1.0)) if (v := [Y[t, i] for i in sub if Y[t, i] == Y[t, i]]) else None
                for t in range(nT)]
        out = []
        for t in range(nT):
            past = sorted(x for x in logs[max(0, t - 90):t] if x is not None)
            n = len(past)
            med = 0.0 if n == 0 else past[n // 2] if n % 2 else (past[n // 2 - 1] + past[n // 2]) / 2
            r = max(F[t], 1.0) * math.exp(n / (n + 14) * med)
            v = [Y[t, i] for i in sub if Y[t, i] == Y[t, i]]
            m = sum(v) / len(v) if v else r
            out.append((m, r, lam * m + (1 - lam) * r))
        return out
    for p in ci.partitions:
        w = [x / sum(p["w"]) for x in p["w"]]
        T = {}
        mean = {}
        for s in p["truth"]:
            allv = [Y[t, s] for t in range(nT) if Y[t, s] == Y[t, s]]
            for mo in set(month):
                v = [Y[t, s] for t in range(nT) if month[t] == mo and Y[t, s] == Y[t, s]]
                mean[s, mo] = sum(v) / len(v) if len(v) >= 10 else sum(allv) / len(allv)
        for t in days:
            here = [(wi, s) for wi, s in zip(w, p["truth"]) if Y[t, s] == Y[t, s]]
            share = sum(wi for wi, _ in here)
            if share >= 0.8 - 1e-9:
                T[t] = sum(wi * mean[s, month[t]] for wi, s in zip(w, p["truth"])) + \
                    sum(wi * (Y[t, s] - mean[s, month[t]]) for wi, s in here) / share
        groups = dict(all=list(T), lo=[t for t in T if lo[t]], hi=[t for t in T if hi[t]])
        for g, dd in groups.items():
            acc.setdefault(("F", 0, g), []).append(sum((F[t] - T[t]) ** 2 for t in dd) / len(dd))
        free = [i for i in p["pool"] if not ci.is_traffic[i]] or list(p["pool"])
        near = min(free, key=lambda i: (ci.sx[i] - ci.centre[0]) ** 2 + (ci.sy[i] - ci.centre[1]) ** 2)
        for name, k, subs in (("rnd", 1, [(i,) for i in p["pool"]]), ("rnd", 3, list(itertools.combinations(p["pool"], 3))), ("op", 1, [(near,)])):
            A = [arms(s) for s in subs]
            for g, dd in groups.items():
                for a in range(3):
                    acc.setdefault((name + "MRX"[a], k, g), []).append(sum((z[t][a] - T[t]) ** 2 for z in A for t in dd) / len(A) / len(dd))
    m = {k: sum(v) / len(v) for k, v in acc.items()}

    def th(a, k, g="all"):
        return math.log(m[a, k, g] / m["F", 0, g])
    return {("theta", "M", 1): th("rndM", 1), ("theta", "R", 1): th("rndR", 1), ("theta", "X", 1): th("rndX", 1), ("theta", "M", 3): th("rndM", 3),
            ("theta", "X", 3): th("rndX", 3), ("h4", "X", 3): th("rndX", 3) - th("rndX", 1), ("h2", "X", 1): math.log(m["rndX", 1, "all"] / m["rndM", 1, "all"]),
            ("h5", "X", 1): th("opX", 1) - th("rndX", 1), ("hm1:via", "X", 1): th("rndX", 1, "lo") - th("rndX", 1, "hi")}


def plain_check(n: int = 2, days: int = 420, lam: float = 0.6) -> float:
    """Largest difference between the scorer and plain_score on n small synthetic cities."""
    worst, done, i = 0.0, 0, 0
    sc = Scenario(n_sites=(8, 10))
    while done < n:
        rng = np.random.default_rng([77, i])
        i += 1
        cs = make_city(sc, make_network(sc, rng), rng)
        pr = draw_partitions(cs, rng, k_try=(3,))
        if pr is None:
            continue
        ci = _city_input(sc, cs, pr[1], 3, 0, i, pd.date_range(WINDOW_START, periods=BURN + days), BURN, rng, None, seed=1)
        got = pt.Rows(ps.score_city(ci, "F1", B=2, extras=False)["rows"])
        for (q, a, k), v in plain_score(ci, lam).items():
            g = got.get(q, a, lam if a == "X" else None, k, "" if q == "h2" else "F1")
            worst = max(worst, abs(float(g.est.iloc[0]) - v))
        done += 1
    return worst


def city_coverage(bank: Bank, D_days: int, L_or: int):
    infl = 1 + D_days / L_or
    checks = [("theta M(1)", ("theta", "M", None, 1, "F1")), ("theta R(1)", ("theta", "R", None, 1, "F1")),
              ("theta X(1) l0.80", ("theta", "X", 0.8, 1, "F1")), ("theta X(1) l0.50", ("theta", "X", 0.5, 1, "F1")),
              ("theta M(3)", ("theta", "M", None, 3, "F1")), ("theta M(8)", ("theta", "M", None, 8, "F1")),
              ("theta M(1) vs F0", ("theta", "M", None, 1, "F0")),
              ("H2 X1 vs M1 l0.80", ("h2", "X", 0.8, 1, "")), ("H4 M", ("h4", "M", None, 3, "F1")),
              ("H4 X l0.80/0.80", ("h4x:0.80", "X", 0.8, 3, "F1")), ("H-M1 M", ("hm1:via", "M", None, 1, "F1")),
              ("H5 M", ("h5", "M", None, 1, "F1")), ("thetaV M(1)", ("thetaV", "M", None, 1, "F1"))]
    rows = []
    for name, key in checks:
        g = bank.get(*key).dropna(subset=["est", "vboot", "oracle"])
        z = (g.est - g.oracle) / np.sqrt(g.vboot * infl)
        rows.append(dict(quantity=name, n=len(g), bias=float((g.est - g.oracle).mean()),
                         bias_se=float((g.est - g.oracle).std() / np.sqrt(len(g))),
                         var_ratio=float(((g.est - g.oracle) ** 2).mean() / (g.vboot * infl).mean()),
                         cover90=float((z.abs() <= 1.6449).mean())))
    return pd.DataFrame(rows)


def fit_curve(ks, th):
    """theta(k) = theta1 + log[phi + (1 - phi) k^-gamma] by least squares (the §10.2 form, pooled)."""
    from scipy.optimize import least_squares
    ks, th = np.asarray(ks, float), np.asarray(th, float)
    f = lambda p: p[0] + np.log(1 / (1 + np.exp(-p[1])) + (1 - 1 / (1 + np.exp(-p[1]))) * ks ** (-np.exp(p[2]))) - th
    best = min((least_squares(f, [th[0], a, g]) for a in (-3, -1, 1) for g in (-0.5, 0, 0.5)), key=lambda r: r.cost)
    t1, a, g = best.x
    phi = 1 / (1 + np.exp(-a))
    return dict(theta1=float(t1), phi=float(phi), gamma=float(np.exp(g)), theta_inf=float(t1 + np.log(phi)))


def known_answer(bank: Bank):
    """Population values of the generator (network-weighted oracle means) and the same read from the window
    estimates: theta1, the balanced-P8 curve (phi, gamma, theta_inf), delta of H-M1, H2, H4 and H5."""
    p8 = set(bank.cities[bank.cities.k_city >= 8].city)
    out = {}
    for col in ("oracle", "est"):
        means = []
        for k in KS:
            g = bank.get("theta", "M", None, k, "F1")
            g = g[g.city.isin(p8)]
            means.append(g.groupby("network")[col].mean().mean())
        out[f"curve_P8_M_{col}"] = dict(fit_curve(KS, means), theta_by_k=[float(x) for x in means])
        nw = lambda key: float(bank.get(*key).groupby("network")[col].mean().mean())
        out[f"scalars_{col}"] = dict(theta1_M=nw(("theta", "M", None, 1, "F1")),
                                     theta1_X080=nw(("theta", "X", 0.8, 1, "F1")),
                                     delta_HM1_M=nw(("hm1:via", "M", None, 1, "F1")),
                                     H2_X080=nw(("h2", "X", 0.8, 1, "")), H4_M=nw(("h4", "M", None, 3, "F1")),
                                     H5_M=nw(("h5", "M", None, 1, "F1")))
    out["n_cities"] = int(bank.cities.shape[0]); out["n_networks"] = int(len(bank.nets))
    out["n_P8_cities"] = len(p8)
    return out


def summarise(G, cov, reps):
    """A test without a p-value counts as a false rejection here."""
    alpha = 0.05
    mc = float(np.sqrt(alpha * (1 - alpha) / reps))
    out, no_p = dict(reps=reps, sizes={}, city_coverage=cov.to_dict(orient="records")), []
    strict = within = planted = True

    def rej(x):
        return float(((x <= alpha) | x.isna()).mean())
    for (branch, M), g in G.groupby(["branch", "M"]):
        s = {}
        for h in EXPECTED:
            no_p.append(g[f"p_{h}"].isna().mean())
            s[h] = dict(size=rej(g[f"p_{h}"]), mc_se=mc, reml_only=float((g[f"preml_{h}"] <= alpha).mean()),
                        cr2_only=float((g[f"pcr2_{h}"] <= alpha).mean()), no_p=float(no_p[-1]),
                        **{f"cwb_{x}": float((g[f"cwb_{h}"] == y).mean()) for x, y in (("fired", "yes"), ("unavailable", "unavailable"), ("error", "error"))},
                        median_df_cr2=float(g[f"dfcr2_{h}"].median()),
                        ci90_reml=float(g[f"ci_reml_{h}"].mean()), ci90_cr2=float(g[f"ci_cr2_{h}"].mean()),
                        finds_planted=float((g[f"effect_{h}"].dropna() <= alpha).mean()))
            if M >= 12:
                planted &= s[h]["finds_planted"] >= PLANT_MIN
            if f"wrong_{h}" in g:
                s[h]["finds_opposite"] = float((g[f"wrong_{h}"].dropna() <= alpha).mean())
                planted &= s[h]["finds_opposite"] <= WRONG_MAX
        s["H1_world_power"] = float((g.p_H1_world <= alpha).mean())
        s["H3"] = dict(pass_rate=float(((g.p_H3 <= alpha) & g.band_H3).mean()), mean_cov=float(g.cov_H3.mean()))
        s["gate_pass"] = float(g.gate.mean())
        s["FWER"], s["FWER_all_members"] = float(g.false_rule.mean()), float(g.false_all.mean())
        s["arm_X_share"], s["lam1_median"] = float((g.arm == "X").mean()), float(g.lam1.median())
        s["cities_without_a_value"] = int(g.left.sum())
        out["sizes"][f"{branch}{M}"] = s
        for h in ("H1", "H4", "H-M1", "H5", *(("H2",) if M >= sp.H2_MIN_CONF_NETWORKS else ())):
            strict &= s[h]["size"] <= alpha
            within &= s[h]["size"] <= alpha + 2 * mc
        for f in ("FWER", "FWER_all_members"):
            strict &= s[f] <= alpha
            within &= s[f] <= alpha + 2 * mc
    c1 = cov.set_index("quantity").cover90
    cov_ok = all(0.85 <= c1[q] <= 0.95 for q in ("theta M(1)", "theta X(1) l0.80", "theta X(1) l0.50"))
    out["verdict"] = dict(city_coverage_ok=bool(cov_ok), size_and_fwer_strict=bool(strict), size_and_fwer_within_mc=bool(within),
                          planted_effects_found=bool(planted), missing_p_ok=bool(max(no_p) <= MAX_NO_P))
    return out


# ------------------------------------------------------------------------------------------------ CLI
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["bank", "gate", "plumb"])
    ap.add_argument("--out", default=str(Path(__file__).resolve().parents[1] / "data/processed/p1v2_synth"))
    ap.add_argument("--name", default="base")
    ap.add_argument("--networks", type=int, default=160)
    ap.add_argument("--procs", type=int, default=4)
    ap.add_argument("--oracle-days", type=int, default=6000)
    ap.add_argument("--F-scale", type=float, default=1.0)
    ap.add_argument("--hm1-kappa", type=float, default=0.0)
    ap.add_argument("--reps", type=int, default=1000)
    ap.add_argument("--sizes", default="8,12,19,28")
    ap.add_argument("--seed", type=int, default=20261220)
    ap.add_argument("--engine", help="gate: folder with engine results computed on Kaggle (p1v2_gate_kaggle.py)")
    a = ap.parse_args()
    out = Path(a.out)
    if a.cmd == "bank":
        sc = Scenario(name=a.name, seed=a.seed, F_scale=a.F_scale, hm1_kappa=a.hm1_kappa, oracle_days=a.oracle_days)
        build_bank(out, sc, a.networks, a.procs)
    elif a.cmd == "gate":
        s = run_gate(out, a.name, [int(x) for x in a.sizes.split(",")], a.reps, a.procs, engine=Path(a.engine) if a.engine else None)
        print(json.dumps(s["verdict"], indent=1))
    else:
        import p1v2_plumb
        p1v2_plumb.run(out, a.reps, a.procs)


if __name__ == "__main__":
    main()
