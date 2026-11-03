"""Figures for the final research presentation (ENS4998, 4 Dec 2026): the held-out test at the CEA station.

Reads only existing result files (no new analysis):
  decomp/kandy_cea_baseline_tournament_daily.csv   (F.139: station, field, scaled CAMS, daily)
  decomp/kandy_cea_reference_check_hourly_diurnal.csv (F.137: normalised hour-of-day means)
Writes #writing/presentation/figures/P*.png at slide size, large type (department minimum body 20 pt).
"""
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
DEC = REPO / "data" / "processed" / "decomp"
OUT = REPO.parent / "#writing" / "presentation" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({"font.family": "Arial", "font.size": 20, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.linewidth": 1.2, "legend.frameon": False})
OBS, FIELD, CAMS = "#111111", "#C0392B", "#7F8C8D"

d = pd.read_csv(DEC / "kandy_cea_baseline_tournament_daily.csv", parse_dates=["day"])
h = d[d.day >= "2022-10-01"].set_index("day")

# P1: held-out daily series, station vs field vs scaled CAMS
fig, ax = plt.subplots(figsize=(11, 5.2))
ax.plot(h.index, h.obs, color=OBS, lw=1.8, label="CEA station")
ax.plot(h.index, h.field, color=FIELD, lw=1.8, label="Reconstruction")
ax.plot(h.index, h.cams_ratio, color=CAMS, lw=1.4, ls="--", label="Scaled CAMS reanalysis")
ax.set_ylabel("PM2.5 (µg m$^{-3}$)")
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
ax.xaxis.set_major_locator(mdates.MonthLocator(interval=2))
ax.legend(loc="upper right", ncol=3, fontsize=17)
ax.set_ylim(0, max(h[["obs", "field", "cams_ratio"]].max()) * 1.18)
fig.tight_layout()
fig.savefig(OUT / "P1_heldout_daily.png", dpi=200)
plt.close(fig)

# P2: held-out monthly means, the seasonal swing
m = h.groupby(h.index.to_period("M"))[["obs", "field"]].mean()
x = range(len(m))
fig, ax = plt.subplots(figsize=(11, 5.2))
w = 0.38
ax.bar([i - w / 2 for i in x], m.obs, w, color=OBS, label="CEA station")
ax.bar([i + w / 2 for i in x], m.field, w, color=FIELD, label="Reconstruction")
ax.set_xticks(list(x))
ax.set_xticklabels([p.strftime("%b\n%Y") if p.month in (10, 1) else p.strftime("%b") for p in m.index], fontsize=17)
ax.set_ylabel("Monthly mean (µg m$^{-3}$)")
ax.legend(loc="upper right", fontsize=17)
fig.tight_layout()
fig.savefig(OUT / "P2_heldout_monthly.png", dpi=200)
plt.close(fig)

# P3: hour-of-day shape, station vs delivered anchor vs anchor shaped by the low-cost sensors
di = pd.read_csv(DEC / "kandy_cea_reference_check_hourly_diurnal.csv", index_col=0)
fig, ax = plt.subplots(figsize=(11, 5.2))
ax.plot(di.index, di.station, color=OBS, lw=2.6, marker="o", ms=5, label="CEA station")
ax.plot(di.index, di.production, color=FIELD, lw=2.4, label="Reconstruction (cycle from station)")
ax.plot(di.index, di.before_f137, color=CAMS, lw=2.0, ls="--", label="Cycle from low-cost sensors")
ax.set_xlabel("Hour of day (local time)")
ax.set_ylabel("Relative to daily mean")
ax.set_xticks(range(0, 24, 3))
ax.legend(loc="upper right", fontsize=16)
fig.tight_layout()
fig.savefig(OUT / "P3_diurnal.png", dpi=200)
plt.close(fig)

print("monthly max/min station %.2f field %.2f" % (m.obs.max() / m.obs.min(), m.field.max() / m.field.min()))
print("wrote", sorted(p.name for p in OUT.glob("P*.png")))
