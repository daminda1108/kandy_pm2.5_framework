"""aerosol_part_numbers_2026_10_26.py -- numbers for the study guide's Part "Aerosol physics".
Descriptive (no hypothesis is tested). Writes data/processed/decomp/aerosol_part_2026_10_26.json; build_claims.py turns
it into claims aer.*; the guide's figures figaer* read the same file.

1. A log-normal accumulation mode (count median 0.12 um, geometric SD 1.8, density 1.5 g cm-3: ILLUSTRATIVE values of the
   usual order for continental aerosol) holding Kandy's 2019-2023 mean basin concentration: number concentration and the
   volume (mass) median diameter from the Hatch-Choate relation.
2. Air at Kandy (Part 4 / chemistry numbers): viscosity (Sutherland), mean free path (Seinfeld & Pandis eq. 9.6),
   Cunningham slip correction (eq. 9.34); Stokes settling velocity and Brownian diffusivity by size; time to settle 1 km
   and distance diffused in one hour.
3. kappa-Koehler growth (Petters & Kreidenweis 2007): sub-saturated growth factor GF^3 = 1 + kappa aw / (1 - aw), at Kandy's
   hourly-mean RH (ERA5-Land) for kappa 0.1, 0.3, 0.6; the Kelvin factor for 0.1 and 0.01 um droplets.
4. Mie optics at 550 nm (miepython 2.5.5): extinction efficiency by size for a scattering sphere (m = 1.53, ammonium sulphate
   order) and black carbon (m = 1.95 - 0.79i, Bond & Bergstrom 2006); mass extinction efficiency of the accumulation mode,
   dry and grown at the mean RH with kappa 0.3 (volume-mixing rule for the refractive index), and the humidity factor f(RH).
5. Column closure: with the wet mass extinction efficiency, the effective height H = AOD / (PM * MEE) implied by the
   project's median PM/AOD ratio (claim thy.t5.eta, F.146).
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import miepython
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DEC = ROOT / "data" / "processed" / "decomp"
OUT = DEC / "aerosol_part_2026_10_26.json"
CLAIMS = ROOT / "data" / "processed" / "modular" / "claims.json"
KB, R, G = 1.380649e-23, 8.314462, 9.81
LAM = 0.55                                    # um
CMD, SG, RHO = 0.12, 1.8, 1500.0              # um, -, kg m-3 (illustrative accumulation mode)


def cunningham(d_um, lam_um):
    kn = 2 * lam_um / d_um
    return 1 + kn * (1.257 + 0.4 * np.exp(-1.1 / kn))


def lognormal_pdf(d, cmd, sg):
    """dN/dlnD normalised to unit number."""
    return np.exp(-(np.log(d / cmd)) ** 2 / (2 * np.log(sg) ** 2)) / (np.sqrt(2 * np.pi) * np.log(sg))


def main():
    c = json.load(open(CLAIMS, encoding="utf-8"))["claims"]
    chem = json.load(open(DEC / "chem_part_2026_10_26.json", encoding="utf-8"))
    atm = json.load(open(DEC / "atm_part_2026_10_26.json", encoding="utf-8"))
    T = chem["air"]["t_mean_c"] + 273.15; p = chem["air"]["p_hpa"] * 100
    pm = float(c["sys.stock.T_mean"]["value"])
    out = {}
    # 1. accumulation mode
    lsg2 = np.log(SG) ** 2
    vmd = CMD * np.exp(3 * lsg2)
    vmean_um3 = np.pi / 6 * CMD ** 3 * np.exp(4.5 * lsg2)
    m_part_ug = vmean_um3 * 1e-18 * RHO * 1e9
    out["mode"] = dict(cmd=CMD, sg=SG, rho=RHO, pm=pm, vmd=float(vmd), n_cm3=float(pm / m_part_ug / 1e6),
                       smd=float(CMD * np.exp(2 * lsg2)))
    # 2. motion
    mu = 1.458e-6 * T ** 1.5 / (T + 110.4)
    lam_air = 2 * mu / (p * np.sqrt(8 * 0.02897 / (np.pi * R * T))) * 1e6       # um
    sizes = [0.01, 0.1, 0.3, 1.0, 2.5, 10.0]
    mot = {}
    for d in sizes:
        cc = cunningham(d, lam_air)
        vs = RHO * (d * 1e-6) ** 2 * G * cc / (18 * mu)
        D = KB * T * cc / (3 * np.pi * mu * d * 1e-6)
        mot[str(d)] = dict(cc=float(cc), vs=float(vs), t_fall_1km_d=float(1000 / vs / 86400), D=float(D),
                           x_1h_m=float(np.sqrt(2 * D * 3600)))
    out["motion"] = dict(mu=mu, lam_um=float(lam_air), sizes=mot)
    # 3. kappa-Koehler
    rh = np.array(atm["moist"]["rh_hourly"]) / 100
    gf = {str(k): [float(v) for v in (1 + k * rh / (1 - rh)) ** (1 / 3)] for k in (0.1, 0.3, 0.6)}
    A = 4 * 0.072 * 0.018015 / (R * T * 997.0)                                   # m, Kelvin length
    out["water"] = dict(gf_hourly=gf, rh_min=float(rh.min()), rh_max=float(rh.max()),
                        gf03_min=float((1 + 0.3 * rh.min() / (1 - rh.min())) ** (1 / 3)),
                        gf03_max=float((1 + 0.3 * rh.max() / (1 - rh.max())) ** (1 / 3)),
                        vol_ratio03=float((1 + 0.3 * rh.max() / (1 - rh.max())) / (1 + 0.3 * rh.min() / (1 - rh.min()))),
                        kelvin_01=float(np.exp(A / 0.1e-6)), kelvin_001=float(np.exp(A / 0.01e-6)), A_nm=float(A * 1e9))
    # 4. Mie
    d = np.logspace(-2, 1.3, 300)
    x = np.pi * d / LAM
    q_s = np.array([miepython.mie(1.53 - 0j, xi)[0] for xi in x])
    q_bc = np.array([miepython.mie(1.95 - 0.79j, xi)[0] for xi in x])
    q_bc_sca = np.array([miepython.mie(1.95 - 0.79j, xi)[1] for xi in x])
    mee_s = 3 * q_s / (2 * 1700.0 * d * 1e-6) / 1000                               # m2 g-1 (rho 1.7 g/cm3)
    mee_bc = 3 * q_bc / (2 * 1800.0 * d * 1e-6) / 1000
    out["mie"] = dict(d=[float(v) for v in d], qext_s=[float(v) for v in q_s], qext_bc=[float(v) for v in q_bc],
                      ssa_bc=[float(v) for v in q_bc_sca / q_bc], mee_s=[float(v) for v in mee_s],
                      mee_bc=[float(v) for v in mee_bc], d_peak_qext=float(d[np.argmax(q_s)]),
                      d_peak_mee=float(d[np.argmax(mee_s)]), mee_s_peak=float(mee_s.max()))
    # mode-integrated MEE, dry and wet
    dd = np.logspace(-2.5, 1.0, 600); w = lognormal_pdf(dd, CMD, SG); dlnd = np.gradient(np.log(dd))
    mass = np.sum(w * RHO * np.pi / 6 * (dd * 1e-6) ** 3 * dlnd)
    qd = np.array([miepython.mie(1.53 - 0j, np.pi * di / LAM)[0] for di in dd])
    b_dry = np.sum(w * qd * np.pi / 4 * (dd * 1e-6) ** 2 * dlnd)
    rh_m = float(c["guide.met.rh_mean"]["value"]) / 100
    gfm = (1 + 0.3 * rh_m / (1 - rh_m)) ** (1 / 3)
    n_wet = (1.53 + (gfm ** 3 - 1) * 1.333) / gfm ** 3
    qw = np.array([miepython.mie(n_wet - 0j, np.pi * di * gfm / LAM)[0] for di in dd])
    b_wet = np.sum(w * qw * np.pi / 4 * (dd * gfm * 1e-6) ** 2 * dlnd)
    mee_dry, mee_wet = b_dry / mass / 1000, b_wet / mass / 1000                    # m2 per g dry mass
    eta = float(c["thy.t5.eta"]["value"])                                          # ug m-3 per unit AOD
    out["optics"] = dict(mee_dry=float(mee_dry), mee_wet=float(mee_wet), f_rh=float(b_wet / b_dry), gf_mean=float(gfm),
                         n_wet=float(n_wet), rh_mean=rh_m, eta=eta, h_eff_m=float(1 / (eta * 1e-6 * mee_wet)),
                         h_eff_dry_m=float(1 / (eta * 1e-6 * mee_dry)))
    tmp = OUT.with_suffix(".tmp.json"); tmp.write_text(json.dumps(out, indent=1), encoding="utf-8"); os.replace(tmp, OUT)
    show = dict(mode=out["mode"], motion=dict(mu=mu, lam_um=lam_air, sizes=mot), optics=out["optics"],
                water={k: v for k, v in out["water"].items() if k != "gf_hourly"},
                mie={k: v for k, v in out["mie"].items() if not isinstance(v, list)})
    print(json.dumps(show, indent=1))


if __name__ == "__main__":
    main()
