"""Synthetic-world generator for the Paper 1 v2 simulation review (2026-12-17).

One city = a population grid inside an urban-centre disc, N monitoring sites, a daily common signal, site-level
deviations (static micro offset b_s, dynamic nugget, spatial GP part), additive instrument noise, outages, and a free
estimate F that tracks the TRUE population-weighted field with a controllable level bias and error.

All parameters are ranged around the planning values of docs/p1v2_plan/03, 04 and 05 (see PLANNING dict and the
report docs/p1v2_plan/20_review_math_stats_simulation.md, section 2).

Units: daily local-day means, µg/m3. Seeds: every city is generated from (scenario seed, network id, city id) so the
bank is reproducible and the oracle (long series) re-uses the city's persistent structure.
"""
from __future__ import annotations

import dataclasses
import numpy as np
from scipy.signal import lfilter

# ---------------------------------------------------------------------------------------------------------------
# planning values (sources in the report, section 2)
# ---------------------------------------------------------------------------------------------------------------
PLANNING = dict(
    log_mu_mean=np.log(15.0), log_mu_sd=0.45,          # city mean PM2.5 ~ 6-40
    seas_amp=(0.15, 0.40),                              # log seasonal amplitude
    syn_sd=(0.25, 0.40), syn_phi=0.75,                  # synoptic AR(1) of log common signal
    epi_rate=5.0, epi_mag=(0.4, 1.0), epi_len=(1, 5),   # episodes per year, log magnitude, days
    vent_coef=0.15,                                     # log PM falls 0.15 per SD of ventilation
    nug_sd_med=0.09, nug_sd_lsd=0.30, nug_phi=0.4,      # dynamic site nugget (04: 70 % of unshared at 0-2 km)
    gp_sd=0.10, gp_range_km=(25.0, 60.0), gp_phi=0.6,   # spatially structured deviation, L >> city (04)
    b_sd=0.126,                                         # static site offset (04: median |d log mean| 0.12)
    grad=(0.05, 0.20),                                  # centre-high log gradient across the UC
    traffic_share=0.15, traffic_off=0.25, traffic_nug=1.5,
    inst_sd=0.7, inst_rel=0.03,                         # daily instrument noise (05 §3.5: 0.4-1 µg/m3)
    p_miss=0.04, outage_rate=3.0, outage_len=15.0,      # per-site gaps (05 §1.4)
    # free estimate F (F1-like after LONO level learning; 05 §5.4: r 0.75-0.85, level SD between networks)
    F_beta_net_sd=0.25, F_beta_city_sd=0.10,
    F_seas=(0.0, 0.20), F_err_med=0.28, F_err_lsd=0.30, F_phi=0.6,
    F_epi_miss=0.0,                                     # fraction of episode log magnitude F misses
)


@dataclasses.dataclass
class Scenario:
    name: str
    seed: int
    n_days: int = 1015          # primary scored window 2023-07-31 -> 2026-05-11
    burn: int = 30              # unscored burn-in
    prior_days: int = 0         # extra history before burn-in (Branch B 2027: R_k warm-up)
    oracle_days: int = 3000
    heavy: bool = False         # Student-t(3) innovations + stronger episodes
    F_scale: float = 1.0        # multiplies every F error component (H1-null calibration)
    idio_scale: float = 1.0     # multiplies site nugget + b_s + GP (W0 world sets 0)
    grad_scale: float = 1.0     # multiplies the centre-high gradient (site-specific radial bias)
    shared_off: float = 0.0     # log offset common to EVERY monitor vs the population field (shared siting bias)
    inst_scale: float = 1.0
    traffic: bool = True
    hm1_kappa: float = 0.0      # day-level modulation of site heterogeneity by ventilation (H-M1 alternative)
    hm1_kappa_F: float = 0.0
    F_epi_miss: float | None = None
    n_sites: tuple = (5, 22)    # total sites per city (before partitioning); P8 needs >= 3 + 9 + blocking losses
    radius_km: tuple = (5.0, 25.0)
    extra: dict = dataclasses.field(default_factory=dict)

    def p(self, key):
        return self.extra.get(key, PLANNING[key])


def _ar1(rng, n_t, n_s, phi, sd, heavy=False):
    """Stationary AR(1) along axis 0 with marginal SD `sd` (array (n_s,) or scalar)."""
    if heavy:
        e = rng.standard_t(3, size=(n_t, n_s)) / np.sqrt(3.0)
    else:
        e = rng.standard_normal((n_t, n_s))
    x = lfilter([np.sqrt(1 - phi ** 2)], [1, -phi], e, axis=0)
    x[0] = e[0]
    return x * sd


def make_city_structure(sc: Scenario, net: dict, rng: np.random.Generator) -> dict:
    """Persistent city structure: geometry, population, sites, static offsets, F bias parameters."""
    P = sc.p
    R = rng.uniform(*sc.radius_km)
    # population grid (1 km-ish cells inside the disc)
    g = np.linspace(-R, R, 31)
    gx, gy = np.meshgrid(g, g)
    inside = gx ** 2 + gy ** 2 <= R ** 2
    gx, gy = gx[inside], gy[inside]
    rr = np.sqrt(gx ** 2 + gy ** 2)
    # polycentric population: main centre + 0-2 sub-centres
    pop = np.exp(-rr ** 2 / (2 * (0.45 * R) ** 2))
    for _ in range(rng.integers(0, 3)):
        cx, cy = rng.uniform(-0.6 * R, 0.6 * R, 2)
        pop += rng.uniform(0.2, 0.6) * np.exp(-((gx - cx) ** 2 + (gy - cy) ** 2) / (2 * (0.2 * R) ** 2))
    pop *= np.exp(rng.normal(0, 0.3, pop.size))
    pop /= pop.sum()
    # sites: over-sample the core (gotcha #99) and 20 % placed within 2 km of another site (04 G11)
    n = int(rng.integers(sc.n_sites[0], sc.n_sites[1] + 1))
    sx, sy = [], []
    while len(sx) < n:
        if sx and rng.random() < 0.2:
            j = rng.integers(len(sx))
            a, d = rng.uniform(0, 2 * np.pi), rng.uniform(0.2, 1.9)
            x, y = sx[j] + d * np.cos(a), sy[j] + d * np.sin(a)
        else:
            x, y = rng.normal(0, 0.38 * R, 2)
        if x * x + y * y <= R * R:
            sx.append(x); sy.append(y)
    sx, sy = np.array(sx), np.array(sy)
    traffic = (rng.random(n) < P('traffic_share')) if sc.traffic else np.zeros(n, bool)
    if traffic.all():
        traffic[0] = False
    isc = sc.idio_scale
    b = rng.normal(-0.5 * (P('b_sd') * isc) ** 2, P('b_sd') * isc, n) + traffic * P('traffic_off') * isc + sc.shared_off
    nug_city = P('nug_sd_med') * np.exp(rng.normal(0, P('nug_sd_lsd')))
    nug = nug_city * np.where(traffic, P('traffic_nug'), 1.0) * isc
    grad = rng.uniform(*P('grad')) * sc.grad_scale
    gp_range = rng.uniform(*P('gp_range_km'))
    # F (free estimate) persistent parameters
    fs = sc.F_scale
    F_beta = (net['F_beta'] + rng.normal(0, P('F_beta_city_sd'))) * fs
    F_seas_amp = rng.uniform(*P('F_seas')) * fs
    F_seas_ph = rng.uniform(0, 2 * np.pi)
    F_err = net['F_err'] * fs
    # coarse grid for the true population-weighted field (aggregate pop to ~80 cells)
    cg = np.linspace(-R, R, 11)
    ci = np.clip(np.searchsorted(cg, gx) - 1, 0, 9)
    cj = np.clip(np.searchsorted(cg, gy) - 1, 0, 9)
    cell = ci * 10 + cj
    ucell, inv = np.unique(cell, return_inverse=True)
    cpop = np.bincount(inv, weights=pop)
    cx = np.bincount(inv, weights=pop * gx) / cpop
    cy = np.bincount(inv, weights=pop * gy) / cpop
    return dict(R=R, gx=gx, gy=gy, pop=pop, sx=sx, sy=sy, n=n, traffic=traffic, b=b, nug=nug, grad=grad,
                gp_range=gp_range, mu=rng.normal(P('log_mu_mean'), P('log_mu_sd')),
                seas_amp=rng.uniform(*P('seas_amp')), seas_ph=rng.uniform(0, 2 * np.pi),
                syn_sd=rng.uniform(*P('syn_sd')), F_beta=F_beta, F_seas_amp=F_seas_amp, F_seas_ph=F_seas_ph,
                F_err=F_err, cx=cx, cy=cy, cpop=cpop / cpop.sum(), inst_sd=net['inst_sd'] * sc.inst_scale,
                miss_mult=net['miss_mult'])


def make_network(sc: Scenario, rng: np.random.Generator) -> dict:
    P = sc.p
    return dict(F_beta=rng.normal(0, P('F_beta_net_sd')),
                F_err=P('F_err_med') * np.exp(rng.normal(0, P('F_err_lsd'))),
                inst_sd=P('inst_sd') * np.exp(rng.normal(0, 0.3)),
                miss_mult=np.exp(rng.normal(0, 0.4)))


def simulate_series(sc: Scenario, cs: dict, n_t: int, rng: np.random.Generator) -> dict:
    """Daily series for one realisation of length n_t (all days, incl. burn-in / prior)."""
    P = sc.p
    heavy = sc.heavy
    t = np.arange(n_t)
    seas = cs['seas_amp'] * np.sin(2 * np.pi * t / 365.25 + cs['seas_ph'])
    syn = _ar1(rng, n_t, 1, P('syn_phi'), cs['syn_sd'], heavy)[:, 0]
    vent = _ar1(rng, n_t, 1, 0.6, 1.0)[:, 0]
    # episodes
    epi = np.zeros(n_t)
    rate = P('epi_rate') * (2.0 if heavy else 1.0)
    for st in np.flatnonzero(rng.random(n_t) < rate / 365.25):
        L = int(rng.integers(P('epi_len')[0], P('epi_len')[1] + 1))
        mag = rng.uniform(*P('epi_mag')) * (1.5 if heavy else 1.0)
        prof = mag * np.sin(np.linspace(0.3, np.pi - 0.3, L)) ** 0.5 if L > 1 else np.array([mag])
        seg = epi[st:st + L]
        epi[st:st + L] = np.maximum(seg, prof[:seg.size])
    logC = cs['mu'] + seas + syn + epi - P('vent_coef') * vent
    # heterogeneity modulation by ventilation (H-M1 alternative) and by episodes (heavy scenario)
    het = np.exp(-sc.hm1_kappa * vent) * (1.0 + (0.5 * (epi > 0) if heavy else 0.0))
    # spatial GP part on sites + coarse grid cells (joint), exponential covariance
    px = np.concatenate([cs['sx'], cs['cx']]); py = np.concatenate([cs['sy'], cs['cy']])
    d = np.sqrt((px[:, None] - px[None]) ** 2 + (py[:, None] - py[None]) ** 2)
    K = np.exp(-d / cs['gp_range']) + 1e-9 * np.eye(len(px))
    Lc = np.linalg.cholesky(K)
    z = _ar1(rng, n_t, len(px), P('gp_phi'), 1.0, heavy) @ Lc.T
    gp = z * P('gp_sd') * sc.idio_scale * het[:, None]
    ns = cs['n']
    r_s = np.sqrt(cs['sx'] ** 2 + cs['sy'] ** 2) / cs['R']
    r_c = np.sqrt(cs['cx'] ** 2 + cs['cy'] ** 2) / cs['R']
    nug = _ar1(rng, n_t, ns, P('nug_phi'), cs['nug'], heavy) * het[:, None]
    log_site = logC[:, None] - cs['grad'] * r_s[None] ** 2 + cs['b'][None] + gp[:, :ns] + nug
    log_cell = logC[:, None] - cs['grad'] * r_c[None] ** 2 + gp[:, ns:]
    Ypw = np.exp(log_cell) @ cs['cpop']                      # TRUE population-weighted field
    x = np.exp(log_site)
    inst = rng.standard_normal((n_t, ns))
    if heavy:
        inst = rng.standard_t(3, size=(n_t, ns)) / np.sqrt(3.0)
    y = x * (1 + P('inst_rel') * rng.standard_normal((n_t, ns))) + cs['inst_sd'] * inst
    # missingness: iid days + outages
    miss = rng.random((n_t, ns)) < P('p_miss') * cs['miss_mult']
    for s in range(ns):
        for st in np.flatnonzero(rng.random(n_t) < P('outage_rate') * cs['miss_mult'] / 365.25):
            miss[st:st + int(rng.geometric(1.0 / P('outage_len'))), s] = True
    y[miss] = np.nan
    # free estimate F: tracks log Ypw with level bias, seasonal bias, AR error, misses part of episodes
    epi_miss = sc.F_epi_miss if sc.F_epi_miss is not None else (0.5 if heavy else P('F_epi_miss'))
    Fseas = cs['F_seas_amp'] * np.sin(2 * np.pi * t / 365.25 + cs['F_seas_ph'])
    Ferr = _ar1(rng, n_t, 1, P('F_phi'), cs['F_err'], heavy)[:, 0] * np.exp(-sc.hm1_kappa_F * vent)
    F = np.exp(np.log(Ypw) + cs['F_beta'] + Fseas + Ferr - epi_miss * epi)
    return dict(y=y, F=F, Ypw=Ypw, vent=vent, epi=epi, n_t=n_t)
