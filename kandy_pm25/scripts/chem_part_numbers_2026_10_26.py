"""chem_part_numbers_2026_10_26.py -- numbers for the study guide's Part "Atmospheric chemistry".
Descriptive (no hypothesis is tested). Writes data/processed/decomp/chem_part_2026_10_26.json; build_claims.py turns it
into claims chm.*; the guide's figures figchm* read the same file.

1. Air at Kandy: the CEA station's median pressure (hourly weather records, 2019-2023) and the ERA5 2 m temperature and
   dew point at the grid point (mean, 06 and 14 LT). Number density n = p / (k T); ppb -> ug m-3 factors at Kandy and at
   25 C, 1 atm.
2. Water vapour and the OH yield of O(1D): f = k_H2O [H2O] / (k_H2O [H2O] + k_N2 [N2] + k_O2 [O2]) with the ENS4222
   constants (2.0e-10, 3.1e-11, 4.0e-11 cm3 s-1).
3. NO-NO2-O3 photostationary state: k(NO+O3) = 3.0e-12 exp(-1500/T) (Burkholder et al. 2019), J(NO2) = 8e-3 s-1
   (clear sky, high sun; Trebs et al. 2009); [NO]/[NO2] = J / (k [O3]) at O3 = 30 ppb.
4. Ammonium nitrate: ln Kp = 118.87 - 24084/T - 6.025 ln T, Kp in nbar^2 (Mozurkewich 1993), converted to a product of
   mixing ratios in ppb^2 at the station pressure; at the coolest and warmest climatological hour.
5. Rain in equilibrium with CO2 (420 ppm) at the station pressure: K_H = 3.4e-2 M/atm, K1 = 4.45e-7 (ENS4222).
6. Diurnal profiles (local time) of PM2.5, O3, NO2, Ox = O3 + NO2, CO, SO2 at the CEA station, set 1 (2019 -> mid-2021),
   each divided by its own mean: the gas channels' units are not documented (question sent to CEA), so only SHAPES are
   used.
"""
from __future__ import annotations

import glob
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CEA = ROOT / "data" / "external" / "cea"
GRID = ROOT / "data" / "processed" / "stage1_v3"
OUT = ROOT / "data" / "processed" / "decomp" / "chem_part_2026_10_26.json"
TZ = "Asia/Colombo"
KB = 1.380649e-23
YEARS = range(2019, 2024)
M = dict(O3=48.00, NO2=46.01, SO2=64.07, CO=28.01, NH3=17.03, HNO3=63.01)


def station_pressure():
    p = []
    for f in glob.glob(str(CEA / "raw" / "hourly_*.json")):
        try:
            j = json.load(open(f, encoding="utf-8"))
        except Exception:
            continue
        for r in j.get("result", []):
            w = r.get("hourly_weather_data") or {}
            v = w.get("pressure")
            if v is not None and 850 < float(v) < 1050 and str(r.get("created_at", ""))[:4] in {str(y) for y in YEARS}:
                p.append(float(v))
    return float(np.median(p)), len(p)


def era5():
    g = []
    for y in YEARS:
        x = pd.read_parquet(GRID / f"inference_grid_{y}_s12451.parquet", columns=["datetime_utc", "t2m", "d2m"])
        g.append(x)
    g = pd.concat(g)
    g.index = pd.to_datetime(g.datetime_utc, utc=True).dt.tz_convert(TZ).dt.tz_localize(None).dt.floor("h")
    g = g[~g.index.duplicated()]
    t, d = g.t2m.astype(float), g.d2m.astype(float)
    if t.median() > 100:
        t, d = t - 273.15, d - 273.15
    return pd.DataFrame({"t": t, "d": d})


def es_hpa(tc):
    """ENS4222 formula sheet (Magnus): saturation vapour pressure over water, hPa."""
    return 6.112 * np.exp(17.62 * tc / (243.12 + tc))


def kp_nb2(tk):
    return float(np.exp(118.87 - 24084.0 / tk - 6.025 * np.log(tk)))


def main():
    out = {}
    p_hpa, n_p = station_pressure()
    E = era5()
    hourly = E.groupby(E.index.hour).mean()
    T = float(E.t.mean())
    Tk = T + 273.15
    n_air = p_hpa * 100 / (KB * Tk) * 1e-6                          # molecules cm-3
    n_std = 101325 / (KB * 298.15) * 1e-6
    conv = {s: dict(kandy=float(m * p_hpa * 100 / (8.314462 * Tk) * 1e-3),   # ug m-3 per ppb
                    std=float(m * 101325 / (8.314462 * 298.15) * 1e-3)) for s, m in M.items()}
    out["air"] = dict(p_hpa=p_hpa, p_records=n_p, t_mean_c=T, t_min_hour=int(hourly.t.idxmin()),
                      t_max_hour=int(hourly.t.idxmax()), t_coolest_c=float(hourly.t.min()),
                      t_warmest_c=float(hourly.t.max()), n_air_cm3=n_air, n_std_cm3=n_std,
                      density_ratio=n_air / n_std, conv=conv, hours=int(len(E)))
    # 2. water vapour and O(1D)
    e = es_hpa(float(E.d.mean()))                                   # vapour pressure from the mean dew point
    x_h2o = e / p_hpa
    nh2o = x_h2o * n_air
    lh2o, ln2, lo2 = 2.0e-10 * nh2o, 3.1e-11 * 0.781 * n_air, 4.0e-11 * 0.209 * n_air
    out["water"] = dict(dew_c=float(E.d.mean()), e_hpa=float(e), x_h2o_pct=100 * x_h2o, n_h2o=float(nh2o),
                        rh_pct=float(100 * e / es_hpa(T)), f_oh=float(lh2o / (lh2o + ln2 + lo2)),
                        f_oh_ens=0.084)
    # 3. photostationary state
    k3 = 3.0e-12 * np.exp(-1500.0 / Tk)
    J = 8e-3
    o3 = 30e-9 * n_air
    out["pss"] = dict(k_no_o3=float(k3), k_no_o3_298=float(3.0e-12 * np.exp(-1500.0 / 298.15)), J_no2=J,
                      tau_no2_s=1 / J, o3_ppb=30, o3_cm3=float(o3), no_over_no2=float(J / (k3 * o3)),
                      tau_no_s=float(1 / (k3 * o3)))
    # 4. ammonium nitrate
    pb = p_hpa / 1000.0                                             # bar
    kp = {}
    for name, tc in (("coolest", float(hourly.t.min())), ("warmest", float(hourly.t.max())), ("mean", T),
                     ("t10", 10.0), ("t25", 25.0)):
        k = kp_nb2(tc + 273.15)
        kp[name] = dict(t_c=tc, kp_nb2=k, kp_ppb2=k / pb ** 2, threshold_ppb=float(np.sqrt(k / pb ** 2)))
    kp["ratio_warm_cool"] = kp["warmest"]["kp_nb2"] / kp["coolest"]["kp_nb2"]
    kp["ratio_kandy_vs_10c"] = kp["mean"]["kp_nb2"] / kp["t10"]["kp_nb2"]
    out["nitrate"] = kp
    # 5. rain pH
    pco2 = 420e-6 * p_hpa / 1013.25
    h = np.sqrt(4.45e-7 * 3.4e-2 * pco2)
    out["rain"] = dict(pco2_atm=pco2, pH=float(-np.log10(h)), pH_sealevel=float(-np.log10(np.sqrt(4.45e-7 * 3.4e-2 * 420e-6))))
    # 6. diurnal shapes
    h = pd.read_csv(CEA / "kandy_aqms_hourly.csv", parse_dates=["t_local"])
    h = h[(h.source_set == "set1") & h.t_local.dt.year.isin(list(YEARS))].copy()
    h["t"] = h.t_local.dt.floor("h")
    h = h.groupby("t")[["pm2_5", "o3", "no2", "co", "so2"]].mean()
    both = h.dropna(subset=["o3", "no2"]).copy()
    both["ox"] = both.o3 + both.no2
    prof = {}
    for c, src in (("pm2_5", h), ("o3", both), ("no2", both), ("ox", both), ("co", h), ("so2", h)):
        s = src[c].dropna()
        g = s.groupby(s.index.hour).mean()
        prof[c] = dict(n=int(len(s)), shape=[float(v) for v in g / g.mean()], peak_hour=int(g.idxmax()),
                       min_hour=int(g.idxmin()), max_over_min=float(g.max() / g.min()),
                       cv=float(g.std() / g.mean()))
    out["diurnal"] = prof
    out["temperature_hourly"] = [float(v) for v in hourly.t]
    tmp = OUT.with_suffix(".tmp.json")
    tmp.write_text(json.dumps(out, indent=2), encoding="utf-8")
    os.replace(tmp, OUT)
    print(json.dumps({k: v for k, v in out.items() if k not in ("diurnal", "temperature_hourly")}, indent=1))
    print({c: (v["peak_hour"], v["min_hour"], round(v["max_over_min"], 2), round(v["cv"], 3)) for c, v in prof.items()})


if __name__ == "__main__":
    main()
