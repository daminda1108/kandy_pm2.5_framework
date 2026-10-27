"""webapp_mockup_assets.py -- real-data assets for the redesign mock-ups (plan docs/webapp_redesign_plan_2026-10-27.md,
direction A "The Valley", phase 0). Design material only; nothing here feeds the live site.

Writes kandy_webapp/design/mockups/assets/:
  terrain.json   150x150 elevation (100 m grid, rows south->north) + bbox
  day.json       one haze day (2022-12-07, Sri Lanka time): 24 hourly 16x16 q50 fields, basin q05/q50/q95, background B
  clean.json     one clean monsoon hour for contrast
  years.json     daily basin means 2019-2026 (anchored + extension) for the year ribbon, with tier
  meta.json      landmarks + grid copied from the shipped payload
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
DEC = REPO / "data" / "processed" / "decomp"
OUT = Path(r"D:/ProjectCD/kandy_webapp/design/mockups/assets")
TZ = pd.Timedelta(hours=5, minutes=30)
HAZE_DAY = "2022-12-07"
CLEAN_HOUR = "2023-07-12 13:30"


def field_path(y: int) -> Path:
    return DEC / f"kandy_decomp_predictions_{y}_additive_v3{'_drv' if y >= 2024 else ''}.parquet"


def load(y: int, cols=("time", "lat", "lon", "pm25_q50", "pm25_q05", "pm25_q95")) -> pd.DataFrame:
    f = pd.read_parquet(field_path(y), columns=list(cols))
    t = pd.to_datetime(f.time)
    if t.dt.tz is not None:
        t = t.dt.tz_convert("UTC").dt.tz_localize(None)
    f["local"] = t + TZ
    return f


def grid(g: pd.DataFrame, col: str) -> list:
    """16x16 row-major, lat ascending (index 0 = south), as the shipped payload."""
    g = g.sort_values(["lat", "lon"])
    return [round(float(v), 2) for v in g[col].to_numpy()]


def write(name: str, obj) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / name
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, separators=(",", ":")), encoding="utf-8")
    os.replace(tmp, p)
    print(f"  {name}: {p.stat().st_size / 1e3:.0f} kB")


def main() -> None:
    z = np.load(REPO / "data" / "processed" / "pinn_inputs" / "kandy_elev_grid_100m.npz")
    E, LA, LO = z["elev"], z["lat_grid"], z["lon_grid"]
    if LA[0, 0] > LA[-1, 0]:                       # make rows south -> north
        E, LA, LO = E[::-1], LA[::-1], LO[::-1]
    write("terrain.json", dict(n=int(E.shape[0]), lat0=float(LA.min()), lat1=float(LA.max()), lon0=float(LO.min()),
                               lon1=float(LO.max()), zmin=float(np.nanmin(E)), zmax=float(np.nanmax(E)),
                               elev=[int(round(v)) for v in np.nan_to_num(E, nan=float(np.nanmin(E))).ravel()]))

    f = load(2022)
    B = pd.read_parquet(DEC / "B_background_hourly_2022_v2.parquet")
    bt = pd.to_datetime(B.datetime_utc, utc=True).dt.tz_localize(None)
    B = pd.Series(B.B.to_numpy(), index=bt + TZ)
    day = f[f.local.dt.strftime("%Y-%m-%d") == HAZE_DAY]
    hours = []
    for t, g in day.groupby("local"):
        b = B.reindex([t], method="nearest", tolerance=pd.Timedelta("1h")).iloc[0]
        hours.append(dict(t=t.strftime("%Y-%m-%d %H:%M"), q50=grid(g, "pm25_q50"),
                          basin=round(float(g.pm25_q50.mean()), 2), lo=round(float(g.pm25_q05.mean()), 2),
                          hi=round(float(g.pm25_q95.mean()), 2), B=round(float(b), 2)))
    write("day.json", dict(date=HAZE_DAY, title="7 December 2022 — nationwide haze", hours=hours))

    c = load(2023)
    tc = pd.Timestamp(CLEAN_HOUR)
    near = c.local.iloc[(c.local - tc).abs().argsort().iloc[0]]
    g = c[c.local == near]
    write("clean.json", dict(t=near.strftime("%Y-%m-%d %H:%M"), q50=grid(g, "pm25_q50"),
                             basin=round(float(g.pm25_q50.mean()), 2)))

    rows = []
    for y in range(2019, 2027):
        if not field_path(y).exists():
            continue
        d = load(y, ("time", "pm25_q50"))
        s = d.groupby(d.local.dt.floor("D")).pm25_q50.mean()
        rows += [dict(d=k.strftime("%Y-%m-%d"), v=round(float(v), 1), tier="anchored" if y <= 2023 else "extension")
                 for k, v in s.items() if k.year == y]
    write("years.json", rows)

    m = json.loads(Path(r"D:/ProjectCD/kandy_webapp/data/meta.json").read_text(encoding="utf-8"))
    write("meta.json", dict(grid=m["grid"], landmarks=m["landmarks"], episodes=m["episodes"], scale=m["scale"]))


if __name__ == "__main__":
    main()
