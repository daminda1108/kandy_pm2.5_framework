"""atm_part_numbers_2026_10_26.py -- numbers for the study guide's Part "The physical atmosphere".
Descriptive (no hypothesis is tested). Writes data/processed/decomp/atm_part_2026_10_26.json; build_claims.py turns it
into claims atm.*; the guide's figures figatm* read the same file.

1. Hydrostatics: scale height H = R_d T / g at the ERA5 mean temperature; the altitude implied by the CEA station's median
   pressure for a 1013.25 hPa sea-level reference (an assumption: sea-level pressure is not in the record); the height of
   the 925 hPa surface above the station.
2. Sun: declination (Cooper 1969), noon zenith angle through the year at 7.29 N, the two dates the sun is overhead, daily
   top-of-atmosphere insolation (with the eccentricity factor), monthly means; ERA5-Land net surface solar radiation
   (ssr, J m-2 per hour) as monthly and hourly means; the ratio surface-net / TOA by month.
3. Emission: sigma T^4 at the mean temperature; Wien peaks for the Sun (5772 K) and Kandy's surface.
4. Moisture: e_s at the mean temperature (Magnus, ENS4222 Part 6), d ln e_s / dT = L_v / (R_v T^2), hourly T, T_d, RH.
5. Lapse rates: dry g/c_p; moist adiabatic at the mean T and the station pressure; the observed 2 m -> 925 hPa lapse rate
   by hour from ERA5 (t2m, t925).
6. Coriolis parameter at 7.29 N and 45 N; the inertial period; a Rossby number for U = 5 m/s, L = 100 km.
7. Boundary-layer growth by encroachment, h(t) = sqrt(2/gamma * integral of the kinematic heat flux), with an ASSUMED
   sensible heat flux (half-sine 07-17 h, peak 150 W m-2) and an ASSUMED morning potential-temperature gradient
   (5 K/km); compared with the ERA5 median mixing height by hour.
"""
from __future__ import annotations

import glob
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
GRID = ROOT / "data" / "processed" / "stage1_v3"
CHEM = ROOT / "data" / "processed" / "decomp" / "chem_part_2026_10_26.json"
OUT = ROOT / "data" / "processed" / "decomp" / "atm_part_2026_10_26.json"
TZ = "Asia/Colombo"
YEARS = range(2019, 2024)
LAT = 7.2906                         # Kandy city centre
RD, RV, CP, G, LV = 287.05, 461.5, 1004.0, 9.81, 2.501e6
S0, SIGMA, OMEGA = 1361.0, 5.670374e-8, 7.2921e-5
P0 = 1013.25


def es_hpa(tc):
    return 6.112 * np.exp(17.62 * tc / (243.12 + tc))


def decl_deg(n):
    return 23.45 * np.sin(np.radians(360.0 * (284 + n) / 365.0))


def toa_daily(n, lat):
    phi, dl = np.radians(lat), np.radians(decl_deg(n))
    h0 = np.arccos(np.clip(-np.tan(phi) * np.tan(dl), -1, 1))
    e = 1 + 0.033 * np.cos(2 * np.pi * n / 365.0)
    return S0 / np.pi * e * (h0 * np.sin(phi) * np.sin(dl) + np.cos(phi) * np.cos(dl) * np.sin(h0))


def era5():
    g = []
    for y in YEARS:
        x = pd.read_parquet(GRID / f"inference_grid_{y}_s12451.parquet",
                            columns=["datetime_utc", "t2m", "d2m", "t925_K", "blh_m", "ssr_j_m2", "wind_speed_10m"])
        g.append(x)
    g = pd.concat(g)
    g.index = pd.to_datetime(g.datetime_utc, utc=True).dt.tz_convert(TZ).dt.tz_localize(None).dt.floor("h")
    g = g[~g.index.duplicated()].drop(columns="datetime_utc")
    for c in ("t2m", "d2m"):
        if g[c].median() > 100:
            g[c] = g[c] - 273.15
    g["t925"] = g.t925_K - 273.15
    g["ssr_w"] = g.ssr_j_m2.clip(lower=0) / 3600.0
    return g


def main():
    out = {}
    chem = json.load(open(CHEM, encoding="utf-8"))
    p_sta = chem["air"]["p_hpa"]
    E = era5()
    T = float(E.t2m.mean()); Tk = T + 273.15
    H = RD * Tk / G
    z_sta = H * np.log(P0 / p_sta)
    dz925 = H * np.log(p_sta / 925.0)
    out["hydro"] = dict(t_mean=T, scale_height_m=H, p_station=p_sta, z_station_m=z_sta, dz_925_m=dz925,
                        z_925_m=z_sta + dz925, p_ratio_1km=float(np.exp(-1000 / H)))
    # sun
    n = np.arange(1, 366)
    dl = decl_deg(n)
    zen_noon = np.abs(LAT - dl)
    over = n[np.r_[False, np.diff(np.sign(dl - LAT)) != 0]]
    toa = toa_daily(n, LAT)
    month = pd.to_datetime("2021-01-01") + pd.to_timedelta(n - 1, "D")
    toa_m = pd.Series(toa, index=month).groupby(month.month).mean()
    ssr_m = E.ssr_w.groupby(E.index.month).mean()
    ssr_h = E.ssr_w.groupby(E.index.hour).mean()
    out["sun"] = dict(lat=LAT, zen_noon_min=float(zen_noon.min()), zen_noon_max=float(zen_noon.max()),
                      overhead_doy=[int(v) for v in over],
                      overhead_dates=[str((pd.Timestamp("2021-01-01") + pd.Timedelta(days=int(v) - 1)).date())[5:] for v in over],
                      toa_annual=float(toa.mean()), toa_monthly=[float(v) for v in toa_m],
                      ssr_monthly=[float(v) for v in ssr_m], ssr_hourly=[float(v) for v in ssr_h],
                      ssr_annual=float(E.ssr_w.mean()), ratio_monthly=[float(a / b) for a, b in zip(ssr_m, toa_m)],
                      ratio_annual=float(E.ssr_w.mean() / toa.mean()), ssr_peak_hour=int(ssr_h.idxmax()),
                      ssr_peak=float(ssr_h.max()), ratio_min_month=int(np.argmin([a / b for a, b in zip(ssr_m, toa_m)]) + 1),
                      ratio_max_month=int(np.argmax([a / b for a, b in zip(ssr_m, toa_m)]) + 1),
                      zen_noon_doy=[float(v) for v in zen_noon], toa_doy=[float(v) for v in toa])
    out["emit"] = dict(sigma_t4=float(SIGMA * Tk ** 4), wien_sun_um=2898.0 / 5772.0, wien_kandy_um=2898.0 / Tk)
    # moisture
    hourly = E.groupby(E.index.hour).mean()
    rh_h = 100 * es_hpa(hourly.d2m) / es_hpa(hourly.t2m)
    out["moist"] = dict(es_mean=float(es_hpa(T)), cc_pct_per_k=float(100 * LV / (RV * Tk ** 2)),
                        e_mean=float(es_hpa(E.d2m.mean())),
                        rh_max_hour=int(rh_h.idxmax()), rh_max=float(rh_h.max()), rh_min_hour=int(rh_h.idxmin()),
                        rh_min=float(rh_h.min()), dd_night=float((hourly.t2m - hourly.d2m)[[0, 1, 2, 3, 4, 5]].mean()),
                        dd_midday=float((hourly.t2m - hourly.d2m)[[12, 13, 14, 15]].mean()),
                        t_hourly=[float(v) for v in hourly.t2m], td_hourly=[float(v) for v in hourly.d2m],
                        rh_hourly=[float(v) for v in rh_h])
    # lapse rates
    rs = 0.622 * es_hpa(T) / (p_sta - es_hpa(T))
    gm = G * (1 + LV * rs / (RD * Tk)) / (CP + LV ** 2 * rs * 0.622 / (RD * Tk ** 2))
    lapse_h = (hourly.t2m - hourly.t925) / dz925 * 1000
    out["lapse"] = dict(dry_k_km=G / CP * 1000, moist_k_km=float(gm * 1000), rs_gkg=float(rs * 1000),
                        obs_hourly=[float(v) for v in lapse_h], obs_night=float(lapse_h[[0, 1, 2, 3, 4, 5]].mean()),
                        obs_midday=float(lapse_h[[12, 13, 14, 15]].mean()),
                        n2_night=float(G / Tk * ((hourly.t925 - hourly.t2m)[[0, 1, 2, 3, 4, 5]].mean() / dz925 + G / CP)),
                        n2_midday=float(G / Tk * ((hourly.t925 - hourly.t2m)[[12, 13, 14, 15]].mean() / dz925 + G / CP)))
    # Coriolis
    f7, f45 = 2 * OMEGA * np.sin(np.radians(LAT)), 2 * OMEGA * np.sin(np.radians(45))
    out["coriolis"] = dict(f_kandy=f7, f_45=f45, inertial_h=float(2 * np.pi / f7 / 3600), rossby=float(5 / (f7 * 1e5)))
    # boundary-layer growth by encroachment (assumed forcing)
    hrs = np.arange(0, 24, 0.25)
    flux = np.where((hrs >= 7) & (hrs <= 17), 150 * np.sin(np.pi * (hrs - 7) / 10), 0.0)      # W m-2, assumed
    rho = p_sta * 100 / (RD * Tk)
    kin = flux / (rho * CP)                                                                  # K m s-1
    gamma = 5.0 / 1000                                                                       # K m-1, assumed
    cum = np.cumsum(kin) * 900
    h_enc = np.sqrt(2 * cum / gamma)
    blh_h = E.blh_m.groupby(E.index.hour).median()
    out["blgrowth"] = dict(flux_peak=150, gamma_k_km=5.0, rho=float(rho), hours=[float(v) for v in hrs],
                           h_enc=[float(v) for v in h_enc], h_enc_14=float(h_enc[hrs == 14][0]),
                           h_enc_17=float(h_enc[hrs == 17][0]), blh_hourly=[float(v) for v in blh_h],
                           blh_14=float(blh_h[14]))
    tmp = OUT.with_suffix(".tmp.json")
    tmp.write_text(json.dumps(out, indent=1), encoding="utf-8")
    os.replace(tmp, OUT)
    show = {k: {kk: vv for kk, vv in v.items() if not isinstance(vv, list) or len(vv) < 4} for k, v in out.items()}
    print(json.dumps(show, indent=1))


if __name__ == "__main__":
    main()
