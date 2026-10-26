"""transport_part_numbers_2026_10_26.py -- numbers for the study guide's Part "Transport and dispersion".
Descriptive (no hypothesis is tested). Writes data/processed/decomp/transport_part_2026_10_26.json; build_claims.py turns
it into claims trn.*; the guide's figures figtrn* read the same file.

1. Spreading by molecular and turbulent diffusion: time to spread over L = 100 m, t = L^2 / (2 D).
2. Gaussian plume with the urban Briggs (McElroy-Pooler) coefficients of the ENS4222 notes, Part 7: an illustrative 20 m
   effective-height source of 1 g/s at the ERA5 midday wind (class A-B: strong sun, 2-3 m/s) and night wind (class E-F:
   clear night, < 2 m/s); ground-level centreline maximum and its distance.
3. Traffic as a line source: EDGAR v8.1 road-transport PM2.5 inside the 15 km domain (theory tests, 2019) divided by the
   length of the OpenStreetMap road network inside the same box = the average emission per metre of road; ground-level
   concentration downwind of an infinite line perpendicular to the wind, C = sqrt(2/pi) q / (u sigma_z).
4. Froude number of the flow over the ridges, Fr = U / (N h), with N from the Part 4 numbers (ERA5 2 m and 925 hPa) and the
   300 m ridge-height scale of the confinement factor.
5. Back-trajectories (scripts/w2_trajectories.py, 72 h, 850 hPa): sector shares by season, distance of the 72-h endpoint
   from Kandy, the implied mean transport speed; four example paths each for one north-east-monsoon and one
   south-west-monsoon day, recomputed with the same code.
"""
from __future__ import annotations

import glob
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
DEC = ROOT / "data" / "processed" / "decomp"
OUT = DEC / "transport_part_2026_10_26.json"
BBOX = dict(lat_min=7.2230, lat_max=7.3582, lon_min=80.5660, lon_max=80.7014)
URBAN = {  # (a_y, a_z, z-form) from the ENS4222 notes Part 7 (McElroy-Pooler urban, Briggs 1973 form)
    "A-B": (lambda x: 0.32 * x * (1 + 0.0004 * x) ** -0.5, lambda x: 0.24 * x * (1 + 0.001 * x) ** 0.5),
    "C": (lambda x: 0.22 * x * (1 + 0.0004 * x) ** -0.5, lambda x: 0.20 * x),
    "D": (lambda x: 0.16 * x * (1 + 0.0004 * x) ** -0.5, lambda x: 0.14 * x * (1 + 0.0003 * x) ** -0.5),
    "E-F": (lambda x: 0.11 * x * (1 + 0.0004 * x) ** -0.5, lambda x: 0.08 * x * (1 + 0.0015 * x) ** -0.5),
}


def road_length_m():
    import geopandas as gpd
    from shapely.geometry import box
    r = gpd.read_file(DEC / "osm_kandy" / "roads.geojson")
    r = r.to_crs(4326).clip(box(BBOX["lon_min"], BBOX["lat_min"], BBOX["lon_max"], BBOX["lat_max"]))
    return float(r.to_crs(32644).length.sum()), int(len(r))


def main():
    out = {}
    L = 100.0
    out["diffusion"] = dict(L_m=L, D_mol=2e-5, K_turb=10.0, t_mol_s=L ** 2 / (2 * 2e-5), t_turb_s=L ** 2 / (2 * 10.0))
    tt = json.load(open(DEC / "theory_tests_2026_10_22.json", encoding="utf-8"))
    atm = json.load(open(DEC / "atm_part_2026_10_26.json", encoding="utf-8"))
    u_day, u_night = tt["t1_ventilation"]["ws_midday_median"], tt["t1_ventilation"]["ws_night_median"]
    # 2. plume
    x = np.linspace(10, 5000, 5000)
    plume = {}
    for cls, u in (("A-B", u_day), ("E-F", u_night)):
        sy, sz = URBAN[cls][0](x), URBAN[cls][1](x)
        c = 1.0 / (np.pi * u * sy * sz) * np.exp(-20.0 ** 2 / (2 * sz ** 2)) * 1e6        # ug m-3 for Q = 1 g/s, H = 20 m
        i = int(np.argmax(c))
        plume[cls] = dict(u=u, cmax=float(c[i]), xmax=float(x[i]), c_1km=float(c[np.argmin(abs(x - 1000))]))
    out["plume"] = plume
    # 3. line source
    edgar = tt["t2_box_closure"]["2019"]
    tro, rco, tot = edgar["edgar_TRO"]["g_s"], edgar["edgar_RCO"]["g_s"], edgar["edgar_TOTALS"]["g_s"]
    Lr, nseg = road_length_m()
    q = tro / Lr
    line = {}
    for cls, u in (("A-B", u_day), ("E-F", u_night)):
        line[cls] = {str(d): float(np.sqrt(2 / np.pi) * q / (u * URBAN[cls][1](d)) * 1e6) for d in (20, 50, 100, 200)}
    out["line"] = dict(edgar_tro_gs=tro, edgar_rco_gs=rco, edgar_tot_gs=tot, tro_share=tro / tot, rco_share=rco / tot,
                       road_km=Lr / 1000, road_segments=nseg, q_ug_m_s=q * 1e6, conc=line)
    # 4. Froude
    n_night, n_mid = np.sqrt(atm["lapse"]["n2_night"]), np.sqrt(atm["lapse"]["n2_midday"])
    out["froude"] = dict(h=300.0, n_night=float(n_night), n_mid=float(n_mid), u_night=u_night, u_mid=u_day,
                         fr_night=float(u_night / (n_night * 300)), fr_mid=float(u_day / (n_mid * 300)))
    # 5. trajectories
    tr = pd.read_parquet(DEC / "w2" / "d1_trajectories_850.parquet")
    tr["month"] = tr.arrival.dt.month
    seas = {"DJF": [12, 1, 2], "MAM": [3, 4, 5], "JJA": [6, 7, 8], "SON": [9, 10, 11]}
    share = {s: tr[tr.month.isin(m)].sector.value_counts(normalize=True).round(3).to_dict() for s, m in seas.items()}
    share["all"] = tr.sector.value_counts(normalize=True).round(3).to_dict()
    R = 6371.0
    la1, lo1 = np.radians(7.29), np.radians(80.63)
    la2, lo2 = np.radians(tr.end_lat.values), np.radians(tr.end_lon.values)
    d = 2 * R * np.arcsin(np.sqrt(np.sin((la2 - la1) / 2) ** 2 + np.cos(la1) * np.cos(la2) * np.sin((lo2 - lo1) / 2) ** 2))
    tr["dist_km"] = d
    out["traj"] = dict(n=int(len(tr)), first=str(tr.arrival.min())[:10], last=str(tr.arrival.max())[:10], share=share,
                       dist_median_km=float(np.median(d)), speed_median_ms=float(np.median(d) * 1000 / (72 * 3600)),
                       dist_djf_km=float(tr[tr.month.isin(seas["DJF"])].dist_km.median()),
                       dist_jja_km=float(tr[tr.month.isin(seas["JJA"])].dist_km.median()))
    # example paths
    import w2_trajectories as w2
    import xarray as xr
    paths = {}
    for tag, ym, sec in (("NE", "202101", ("IGP_E_India", "BoB_marine")), ("SW", "202107", ("SW_marine",))):
        prev = (pd.Timestamp(ym + "01") - pd.Timedelta(days=1)).strftime("%Y%m")
        fs = [str(w2.WINDS / f"era5_traj_uv_{p}.nc") for p in (prev, ym)]
        ds = xr.open_mfdataset(fs, combine="by_coords")
        lev = "pressure_level" if "pressure_level" in ds.coords else "level"
        ds = ds.sel({lev: 850})
        tname = "valid_time" if "valid_time" in ds else "time"
        ds = ds.rename({tname: "time"})
        if float(ds.latitude[0]) > float(ds.latitude[-1]):
            ds = ds.sortby("latitude")
        ds = ds[["u", "v"]].load()
        lats, lons, times = ds.latitude.values.astype(float), ds.longitude.values.astype(float), ds.time.values
        mon = tr[(tr.arrival.dt.strftime("%Y%m") == ym) & tr.sector.isin(sec) & (tr.arrival.dt.day >= 10)]
        day = mon.groupby(mon.arrival.dt.day).size().idxmax()
        ps = []
        for h in (0, 6, 12, 18):
            ta = np.datetime64(f"{ym[:4]}-{ym[4:]}-{day:02d}T{h:02d}:00")
            _, p = w2.back_trajectory(ds.u.values, ds.v.values, lats, lons, times, ta)
            ps.append([[round(float(a), 3), round(float(b), 3)] for a, b in p])
        paths[tag] = dict(date=f"{ym[:4]}-{ym[4:]}-{day:02d}", sectors=list(sec), paths=ps)
    out["traj"]["examples"] = paths
    tmp = OUT.with_suffix(".tmp.json")
    tmp.write_text(json.dumps(out, indent=1), encoding="utf-8")
    os.replace(tmp, OUT)
    show = {k: v for k, v in out.items() if k != "traj"}
    show["traj"] = {k: v for k, v in out["traj"].items() if k != "examples"}
    print(json.dumps(show, indent=1))
    print({k: v["date"] for k, v in paths.items()})


if __name__ == "__main__":
    main()
