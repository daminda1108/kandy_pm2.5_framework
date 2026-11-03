"""Figures for the final research presentation (ENS4998, 4 Dec 2026): the held-out test at the CEA station.

Reads only existing result files (no new analysis):
  decomp/kandy_cea_baseline_tournament_daily.csv   (F.139: station, field, scaled CAMS, daily)
  decomp/kandy_cea_reference_check_hourly_diurnal.csv (F.137: normalised hour-of-day means)
Writes #writing/presentation/figures/P*.png at slide size.

Style (2026-11-03 redesign): grey for context, near-black for the station, one accent (burnt orange) for the
reconstruction; direct labels instead of legends; no box, light horizontal grid only.
"""
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
DEC = REPO / "data" / "processed" / "decomp"
OUT = REPO.parent / "#writing" / "presentation" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

INK, ACCENT, GREY, GRID = "#1F2A33", "#C2571A", "#9AA3AB", "#E6E8EA"
plt.rcParams.update({"font.family": "Arial", "font.size": 20, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.spines.left": False, "axes.edgecolor": "#5B6670", "axes.linewidth": 1.0,
                     "xtick.color": "#5B6670", "ytick.color": "#5B6670", "axes.labelcolor": "#5B6670",
                     "ytick.left": False, "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRID,
                     "grid.linewidth": 1.0, "axes.axisbelow": True})
UNIT = "µg/m³"

d = pd.read_csv(DEC / "kandy_cea_baseline_tournament_daily.csv", parse_dates=["day"])
h = d[d.day >= "2022-10-01"].set_index("day")

# P1: held-out daily series
fig, ax = plt.subplots(figsize=(11, 5.0))
ax.plot(h.index, h.cams_ratio, color=GREY, lw=1.6, label="Scaled CAMS")
ax.plot(h.index, h.obs, color=INK, lw=2.0)
ax.plot(h.index, h.field, color=ACCENT, lw=2.0)
ax.set_ylabel(f"PM2.5 ({UNIT})")
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
ax.xaxis.set_major_locator(mdates.MonthLocator(interval=2))
ax.set_ylim(0, 72)
ax.set_yticks([0, 20, 40, 60])
for txt, y, col in (("CEA station", 66, INK), ("Reconstruction", 59, ACCENT), ("Scaled CAMS", 52, GREY)):
    ax.text(pd.Timestamp("2023-05-10"), y, txt, color=col, fontsize=19, fontweight="bold")
fig.tight_layout()
fig.savefig(OUT / "P1_heldout_daily.png", dpi=200)
plt.close(fig)

# P2: held-out monthly means
m = h.groupby(h.index.to_period("M"))[["obs", "field"]].mean()
x = list(range(len(m)))
fig, ax = plt.subplots(figsize=(11, 5.0))
w = 0.38
ax.bar([i - w / 2 for i in x], m.obs, w, color=INK)
ax.bar([i + w / 2 for i in x], m.field, w, color=ACCENT)
ax.set_xticks(x)
ax.set_xticklabels([p.strftime("%b\n%Y") if p.month in (10, 1) else p.strftime("%b") for p in m.index], fontsize=17)
ax.set_ylabel(f"Monthly mean ({UNIT})")
ax.set_yticks([0, 10, 20, 30])
ax.text(5.6, 31.5, "Reconstruction", color=ACCENT, fontsize=19, fontweight="bold", ha="right")
ax.text(9.6, 27.0, "CEA station", color=INK, fontsize=19, fontweight="bold", ha="right")
ax.set_ylim(0, 34)
fig.tight_layout()
fig.savefig(OUT / "P2_heldout_monthly.png", dpi=200)
plt.close(fig)

# P3: hour-of-day shape
di = pd.read_csv(DEC / "kandy_cea_reference_check_hourly_diurnal.csv", index_col=0)
fig, ax = plt.subplots(figsize=(11, 5.0))
ax.plot(di.index, di.before_f137, color=GREY, lw=2.0, ls="--")
ax.plot(di.index, di.station, color=INK, lw=2.8, marker="o", ms=5)
ax.plot(di.index, di.production, color=ACCENT, lw=2.6)
ax.set_xlabel("Hour of day (local time)")
ax.set_ylabel("Relative to daily mean")
ax.set_xticks(range(0, 24, 3))
ax.text(11.0, 1.62, "CEA station", color=INK, fontsize=19, fontweight="bold")
ax.text(11.0, 1.49, "Reconstruction", color=ACCENT, fontsize=19, fontweight="bold")
ax.text(11.0, 1.36, "Cycle from the low-cost sensors", color=GREY, fontsize=17, fontweight="bold")
fig.tight_layout()
fig.savefig(OUT / "P3_diurnal.png", dpi=200)
plt.close(fig)

print("monthly max/min station %.2f field %.2f" % (m.obs.max() / m.obs.min(), m.field.max() / m.field.min()))
print("wrote", sorted(p.name for p in OUT.glob("P*.png")))
