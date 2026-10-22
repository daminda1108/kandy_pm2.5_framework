"""build_figures.py -- figures of the Kandy PM2.5 research study guide (2026-10-22).

Every figure is drawn from project result files (never typed numbers); vector PDF + 300 dpi PNG preview into
figures/out/. Text in Libertinus Serif (the guide's body font), so figures and prose match. Exits non-zero if any
figure fails (gotcha #108).

Usage:  python build_figures.py [--only fig4_1 fig6_2 ...]
"""
from __future__ import annotations

import json
import sys
import traceback
from pathlib import Path

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt                                        # noqa: E402
import numpy as np                                                     # noqa: E402
import pandas as pd                                                    # noqa: E402
from matplotlib import font_manager                                    # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch         # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
OUT.mkdir(exist_ok=True)
ROOT = HERE.parents[2]
KP = ROOT / "kandy_pm25"
DEC = KP / "data" / "processed" / "decomp"
sys.path.insert(0, str(KP / "scripts")); sys.path.insert(0, str(KP))

FONTDIR = Path.home() / "AppData" / "Local" / "Programs" / "MiKTeX" / "fonts" / "opentype" / "public" / "libertinus-fonts"
for f in FONTDIR.glob("LibertinusSerif-*.otf"):
    font_manager.fontManager.addfont(str(f))
for f in FONTDIR.glob("LibertinusMath-*.otf"):
    font_manager.fontManager.addfont(str(f))

TEAL, GREEN, RED, AMBER, SLATE, GREY = "#0E5C6B", "#2E6B3A", "#9E2A2B", "#B06A00", "#475569", "#8A949C"
LIGHT = "#E8F1F3"
mpl.rcParams.update({
    "font.family": "Libertinus Serif", "mathtext.fontset": "custom", "mathtext.rm": "Libertinus Serif",
    "mathtext.it": "Libertinus Serif:italic", "mathtext.bf": "Libertinus Serif:bold",
    "font.size": 10, "axes.titlesize": 10.5, "axes.labelsize": 10, "xtick.labelsize": 9, "ytick.labelsize": 9,
    "legend.fontsize": 9, "legend.frameon": False, "axes.spines.top": False, "axes.spines.right": False,
    "axes.linewidth": 0.7, "xtick.major.width": 0.7, "ytick.major.width": 0.7, "xtick.direction": "out",
    "ytick.direction": "out", "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.unicode_minus": True,
    "pdf.fonttype": 42, "savefig.bbox": "tight", "savefig.pad_inches": 0.04, "figure.dpi": 110,
    "axes.prop_cycle": mpl.cycler(color=[TEAL, AMBER, RED, GREEN, SLATE, GREY]),
})
W1, W2 = 6.0, 6.0      # inches; the guide's text block is 150 mm = 5.9 in
UG = "µg m$^{-3}$"


def save(fig, name):
    fig.savefig(OUT / f"{name}.pdf")
    fig.savefig(OUT / f"{name}.png", dpi=300)
    plt.close(fig)


def panel(ax, s):
    ax.text(-0.02, 1.04, s, transform=ax.transAxes, fontsize=11, fontweight="bold", ha="right", va="bottom")


_cache: dict = {}


def hourly():
    if "J" not in _cache:
        import theory_tests_2026_10_22 as tt
        _cache["J"], _cache["M"], _cache["g"] = tt.load()
    return _cache["J"]


def tourn():
    return pd.read_csv(DEC / "kandy_cea_baseline_tournament_daily.csv", parse_dates=["day"]).set_index("day")


# ── Part 4 ───────────────────────────────────────────────────────────────────────────────────
def fig4_1():
    """Distribution of CEA daily PM2.5: right skew, log-normal fit, mean vs median."""
    d = tourn().obs.dropna()
    fig, ax = plt.subplots(1, 2, figsize=(W2, 2.6))
    ax[0].hist(d, bins=40, color=TEAL, alpha=0.85, edgecolor="white", linewidth=0.4, density=True)
    mu, sd = np.log(d).mean(), np.log(d).std()
    x = np.linspace(0.5, d.max(), 300)
    ax[0].plot(x, np.exp(-(np.log(x) - mu) ** 2 / (2 * sd ** 2)) / (x * sd * np.sqrt(2 * np.pi)), color=AMBER, lw=1.6,
               label="log-normal fit")
    ax[0].axvline(d.mean(), color=RED, lw=1.1, ls="--", label=f"mean {d.mean():.1f}")
    ax[0].axvline(d.median(), color=GREEN, lw=1.1, ls=":", label=f"median {d.median():.1f}")
    ax[0].set_xlabel(f"daily PM$_{{2.5}}$ ({UG})"); ax[0].set_ylabel("density"); ax[0].legend(loc="upper right")
    ax[0].set_title("Raw scale: right-skewed")
    ax[1].hist(np.log(d), bins=40, color=SLATE, alpha=0.85, edgecolor="white", linewidth=0.4, density=True)
    z = np.linspace(np.log(d).min(), np.log(d).max(), 300)
    ax[1].plot(z, np.exp(-(z - mu) ** 2 / (2 * sd ** 2)) / (sd * np.sqrt(2 * np.pi)), color=AMBER, lw=1.6)
    ax[1].set_xlabel("ln(daily PM$_{2.5}$)"); ax[1].set_title("Log scale: near-symmetric")
    panel(ax[0], "a"); panel(ax[1], "b")
    fig.tight_layout(); save(fig, "fig4_1")


def fig4_2():
    """Correlation is not agreement: the field and a scaled reanalysis on held-out CEA days."""
    t = tourn()
    h = t[t.index > "2021-06-30"].dropna(subset=["obs", "field", "cams"])
    fig, ax = plt.subplots(1, 2, figsize=(W2, 2.9), sharey=True)
    lim = (0, max(h.obs.max(), h.field.max(), h.cams.max()) * 1.03)
    for a, col, lab, c in ((ax[0], "field", "delivered field", TEAL), (ax[1], "cams", "raw CAMS reanalysis", AMBER)):
        r = np.corrcoef(h.obs, h[col])[0, 1]
        bias = 100 * (h[col].mean() / h.obs.mean() - 1)
        a.scatter(h.obs, h[col], s=7, color=c, alpha=0.6, edgecolor="none")
        a.plot(lim, lim, color=GREY, lw=0.8, ls="--")
        a.set_xlim(lim); a.set_ylim(lim); a.set_aspect("equal")
        a.set_xlabel(f"CEA station ({UG})"); a.set_title(lab)
        a.text(0.04, 0.96, f"r = {r:.2f}\nbias = {bias:+.0f} %\nn = {len(h)}", transform=a.transAxes, va="top", fontsize=9)
    ax[0].set_ylabel(f"model ({UG})")
    panel(ax[0], "a"); panel(ax[1], "b")
    fig.tight_layout(); save(fig, "fig4_2")


def acf(x, maxlag):
    x = np.asarray(x, float); x = x - np.nanmean(x)
    v = np.nanmean(x * x)
    return np.array([1.0] + [np.nanmean(x[k:] * x[:-k]) / v for k in range(1, maxlag + 1)])


def fig4_3():
    """Autocorrelation of daily CEA anomalies and the effective sample size."""
    t = tourn().obs
    full = t.reindex(pd.date_range(t.index.min(), t.index.max(), freq="D"))
    an = full - full.groupby(full.index.month).transform("mean")
    a = acf(an.values, 20)
    fig, ax = plt.subplots(figsize=(W1, 2.5))
    ax.bar(range(len(a)), a, color=TEAL, width=0.65)
    ax.axhline(0, color="black", lw=0.6)
    n = an.notna().sum()
    ax.axhspan(-1.96 / np.sqrt(n), 1.96 / np.sqrt(n), color=GREY, alpha=0.18, lw=0)
    rho = a[1]
    ax.set_xlabel("lag (days)"); ax.set_ylabel("autocorrelation")
    ax.set_title("Daily anomalies at the CEA station remember yesterday")
    ax.text(0.98, 0.92, f"lag-1 ρ = {rho:.2f}\nn = {n} days\n$n_\\mathrm{{eff}}$ ≈ n(1−ρ)/(1+ρ) = {n * (1 - rho) / (1 + rho):.0f}",
            transform=ax.transAxes, ha="right", va="top", fontsize=9)
    fig.tight_layout(); save(fig, "fig4_3")


def fig4_4():
    """Bootstrap distribution of a paired difference: field vs scaled CAMS on held-out days."""
    import kandy_cea_baseline_tournament as bt
    t = tourn()
    h = t[t.index > "2021-06-30"].dropna(subset=["obs", "field", "cams_ratio"])
    d = ((h.cams_ratio - h.obs) ** 2 - (h.field - h.obs) ** 2).values
    rng = np.random.default_rng(bt.SEED)
    b = bt.block_boot_mean(d, rng)
    iid = np.array([rng.choice(d, len(d)).mean() for _ in range(5000)])
    fig, ax = plt.subplots(figsize=(W1, 2.6))
    ax.hist(iid, bins=60, color=GREY, alpha=0.55, density=True, label="iid bootstrap")
    ax.hist(b, bins=60, color=TEAL, alpha=0.75, density=True, label="7-day block bootstrap")
    for q, c in ((np.percentile(b, [2.5, 97.5]), TEAL), (np.percentile(iid, [2.5, 97.5]), GREY)):
        for v in q:
            ax.axvline(v, color=c, lw=1, ls="--")
    ax.axvline(0, color=RED, lw=1.2)
    ax.axvline(d.mean(), color="black", lw=1.2)
    ax.set_xlabel("mean paired squared-error difference, scaled CAMS − field (µg$^2$ m$^{-6}$)")
    ax.set_ylabel("density"); ax.legend(loc="upper left")
    ax.set_title("Positive would mean the field is better; the interval straddles zero")
    fig.tight_layout(); save(fig, "fig4_4")


def fig4_5():
    """Bonferroni and Holm thresholds on a sorted set of p-values (illustration)."""
    p = np.sort(np.array([0.001, 0.004, 0.005, 0.006, 0.030, 0.041, 0.06, 0.12, 0.35, 0.6]))
    m = len(p); k = np.arange(1, m + 1)
    holm = 0.05 / (m - k + 1)
    rej = np.zeros(m, bool)
    for i in range(m):
        if p[i] <= holm[i]:
            rej[i] = True
        else:
            break
    fig, ax = plt.subplots(figsize=(W1, 2.7))
    ax.plot(k, p, "o", color=TEAL, ms=6, label="sorted p-values", zorder=3)
    ax.plot(k[rej], p[rej], "o", color=GREEN, ms=8, mfc="none", mew=1.6, label="rejected by Holm", zorder=4)
    ax.step(k, holm, where="mid", color=AMBER, lw=1.5, label="Holm threshold 0.05/(m−k+1)")
    ax.axhline(0.05 / m, color=RED, ls="--", lw=1.1, label="Bonferroni 0.05/m")
    ax.axhline(0.05, color=GREY, ls=":", lw=1.1, label="unadjusted 0.05")
    ax.set_yscale("log"); ax.set_xlabel("rank k"); ax.set_ylabel("p-value"); ax.set_xticks(k)
    ax.legend(loc="upper left", fontsize=8.5)
    ax.set_title(f"Ten tests: {(p <= 0.05).sum()} pass unadjusted, {rej.sum()} pass Holm, "
                 f"{(p <= 0.05 / m).sum()} pass Bonferroni")
    fig.tight_layout(); save(fig, "fig4_5")


# ── Part 6 ───────────────────────────────────────────────────────────────────────────────────
def fig6_1():
    """Pinball (quantile) loss for three quantiles."""
    u = np.linspace(-3, 3, 400)
    fig, ax = plt.subplots(figsize=(W1, 2.5))
    for q, c in ((0.05, AMBER), (0.5, TEAL), (0.95, RED)):
        ax.plot(u, np.where(u >= 0, q * u, (q - 1) * u), color=c, lw=1.6, label=f"τ = {q}")
    ax.axvline(0, color=GREY, lw=0.6)
    ax.set_xlabel("residual  y − q̂  (observation minus predicted quantile)"); ax.set_ylabel("loss")
    ax.legend(); ax.set_title("Asymmetric penalties make a model learn a quantile")
    fig.tight_layout(); save(fig, "fig6_1")


def cell_hourly(year):
    f = pd.read_parquet(DEC / f"kandy_decomp_predictions_{year}_additive_v3.parquet",
                        columns=["time", "lat", "lon", "pm25_q05", "pm25_q50", "pm25_q95"])
    lats, lons = np.sort(f.lat.unique()), np.sort(f.lon.unique())
    la, lo = lats[np.abs(lats - 7.2906).argmin()], lons[np.abs(lons - 80.6337).argmin()]
    c = f[(f.lat == la) & (f.lon == lo)].copy()
    c.index = pd.to_datetime(c.time, utc=True).dt.tz_convert("Asia/Colombo").dt.tz_localize(None)
    c.index = c.index.floor("h")          # field hours are UTC on the hour = :30 local
    c = c[~c.index.duplicated()]
    return c[["pm25_q05", "pm25_q50", "pm25_q95"]]


def fig6_2():
    """One held-out fortnight at the CEA station: the delivered 90 % interval and the observations."""
    J = hourly()
    c = cell_hourly(2023)
    obs = J.pm2_5[(J.index >= "2023-01-01")].dropna()
    n14 = obs.groupby(obs.index.floor("D")).count().rolling(14).sum()   # the best-covered held-out fortnight
    b = n14.idxmax() + pd.Timedelta(days=1); a = b - pd.Timedelta(days=14)
    c = c[(c.index >= a) & (c.index < b)]
    o = J.pm2_5.reindex(c.index)
    inside = (o >= c.pm25_q05) & (o <= c.pm25_q95)
    fig, ax = plt.subplots(figsize=(W2, 2.7))
    ax.fill_between(c.index, c.pm25_q05, c.pm25_q95, color=TEAL, alpha=0.18, lw=0, label="90 % interval")
    ax.plot(c.index, c.pm25_q50, color=TEAL, lw=1.0, label="median")
    ax.plot(o.index[inside], o[inside], ".", color="black", ms=3, label="observed, inside")
    ax.plot(o.index[~inside & o.notna()], o[~inside & o.notna()], ".", color=RED, ms=4.5, label="observed, outside")
    ax.set_ylabel(f"PM$_{{2.5}}$ ({UG})"); ax.legend(ncol=4, loc="upper left", fontsize=8.5)
    cov = inside[o.notna()].mean()
    ax.set_title(f"Held-out fortnight from {a:%d %b %Y}: {100 * cov:.0f} % of {o.notna().sum()} hours inside")
    fig.autofmt_xdate(); fig.tight_layout(); save(fig, "fig6_2")


def fig6_3():
    """Where the misses fall: before and after the F.137 corrections, by season."""
    pre = json.load(open(DEC / "kandy_cea_interval_check_pre_f137.json"))["held_out_2021H2_2023"]
    post = json.load(open(DEC / "kandy_cea_interval_check.json"))["held_out_2021H2_2023"]
    seas = ["DJF", "MAM", "JJA", "SON"]
    fig, ax = plt.subplots(1, 2, figsize=(W2, 2.8), sharey=True)
    for a, d, lab in ((ax[0], pre, "as first delivered"), (ax[1], post, "after refit + widening")):
        bs = d["by_season"]
        x = np.arange(len(seas) + 1)
        cov = [d["all"]["coverage"]] + [bs[s]["coverage"] for s in seas]
        bel = [d["all"]["below"]] + [bs[s]["below"] for s in seas]
        abv = [d["all"]["above"]] + [bs[s]["above"] for s in seas]
        a.bar(x, np.array(bel) * 100, color=SLATE, width=0.62, label="below interval")
        a.bar(x, np.array(abv) * 100, bottom=np.array(bel) * 100, color=RED, width=0.62, label="above interval")
        for i, cv in enumerate(cov):
            a.text(i, (bel[i] + abv[i]) * 100 + 0.8, f"{100 * cv:.0f} %", ha="center", fontsize=8.5)
        a.axhline(10, color=GREY, ls="--", lw=0.9)
        a.set_xticks(x); a.set_xticklabels(["all"] + seas); a.set_title(lab)
    ax[0].set_ylabel("held-out hours missed (%)"); ax[1].legend(loc="upper right")
    panel(ax[0], "a"); panel(ax[1], "b")
    fig.tight_layout(); save(fig, "fig6_3")


def fig6_4():
    """Conditional coverage by observed level: honest on ordinary hours, too narrow on episodes."""
    b = json.load(open(DEC / "kandy_cea_interval_by_level.json"))
    q = b["by_obs_quintile"]
    keys = list(q.keys())
    cov = [q[k]["coverage"] * 100 for k in keys] + [b["obs_above_35"]["coverage"] * 100]
    rec = [q[k]["coverage_recentred"] * 100 for k in keys] + [b["obs_above_35"]["coverage_recentred"] * 100]
    labs = [f"{k}\n(mean {q[k]['obs_mean']:.0f})" for k in keys] + [f">35\n(n={b['obs_above_35']['n']})"]
    x = np.arange(len(cov))
    fig, ax = plt.subplots(figsize=(W1, 2.7))
    ax.bar(x - 0.18, cov, width=0.36, color=TEAL, label="coverage")
    ax.bar(x + 0.18, rec, width=0.36, color=GREY, label="after removing the median offset")
    ax.axhline(90, color=RED, ls="--", lw=1, label="nominal 90 %")
    ax.set_ylim(60, 100); ax.set_xticks(x); ax.set_xticklabels(labs, fontsize=8.5)
    ax.set_ylabel("held-out coverage (%)"); ax.legend(loc="lower left", fontsize=8.5)
    ax.set_title("Conditioning on the observed value locates the failure: episodes")
    fig.tight_layout(); save(fig, "fig6_4")


# ── Part 8 ───────────────────────────────────────────────────────────────────────────────────
def fig8_1():
    """The two-box picture behind the additive decomposition."""
    fig, ax = plt.subplots(figsize=(W1, 3.0))
    ax.set_xlim(0, 10); ax.set_ylim(0, 5); ax.axis("off")
    big = FancyBboxPatch((0.3, 0.4), 9.4, 4.2, boxstyle="round,pad=0.02,rounding_size=0.25", fc=LIGHT, ec=TEAL, lw=1.2)
    city = FancyBboxPatch((3.6, 1.0), 3.2, 2.0, boxstyle="round,pad=0.02,rounding_size=0.2", fc="white", ec=AMBER, lw=1.4)
    ax.add_patch(big); ax.add_patch(city)
    ax.text(0.6, 4.25, "Regional box: background  B(t)", color=TEAL, fontsize=10.5, fontweight="bold")
    ax.text(0.6, 3.85, "transboundary + secondary mass, lifetime days → smooth, daily", color=SLATE, fontsize=9)
    ax.text(5.2, 2.55, "City box (Kandy basin)", color=AMBER, fontsize=10, fontweight="bold", ha="center")
    ax.text(5.2, 2.05, "local increment  T(t) − B(t)", ha="center", fontsize=9.5)
    t7 = json.load(open(DEC / "theory_tests_2026_10_22.json"))["t7_time_scales"]
    ax.text(5.2, 1.55, f"flushing time {t7['flush_h_day_median']:.1f} h (day), {t7['flush_h_night_median']:.1f} h (night)",
            ha="center", fontsize=9, color=SLATE)
    ax.text(5.2, 1.18, "shaped in space by P = S·M", ha="center", fontsize=9, color=SLATE)
    for (x0, y0, x1, y1, lab, c) in ((1.4, 2.0, 3.55, 2.0, "inflow  C$_\\mathrm{in}$ = B", TEAL),
                                    (6.85, 2.0, 9.0, 2.0, "outflow  u·H·W·C", TEAL)):
        ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=12, color=c, lw=1.4))
        ax.text((x0 + x1) / 2, y0 + 0.18, lab, ha="center", fontsize=9, color=c)
    ax.add_patch(FancyArrowPatch((5.2, 0.45), (5.2, 0.98), arrowstyle="-|>", mutation_scale=12, color=RED, lw=1.4))
    ax.text(5.35, 0.55, "local emission E", fontsize=9, color=RED)
    ax.text(0.6, 0.75, "C = B + E·τ / V ,   τ = L/u", fontsize=10)
    fig.tight_layout(); save(fig, "fig8_1")


def fig8_2():
    """Two time scales: the excess forgets within a day, the background over days."""
    J = hourly()
    full = pd.date_range(J.index.min(), J.index.max(), freq="h")
    E = J.E.reindex(full)
    an = E - E.groupby([E.index.month, E.index.hour]).transform("mean")
    Bd = J.B.resample("D").mean()
    Ba = Bd - Bd.groupby(Bd.index.month).transform("mean")
    aE = acf(an.values, 96); aB = acf(Ba.values, 14)
    fig, ax = plt.subplots(1, 2, figsize=(W2, 2.6))
    ax[0].plot(np.arange(len(aE)), aE, color=AMBER, lw=1.5); ax[0].axhline(np.exp(-1), color=GREY, ls="--", lw=0.9)
    ax[0].set_xlabel("lag (hours)"); ax[0].set_ylabel("autocorrelation"); ax[0].set_title("local excess E = CEA − B")
    ax[0].set_xticks(range(0, 97, 24))
    ax[1].plot(np.arange(len(aB)), aB, color=TEAL, lw=1.5, marker="o", ms=3)
    ax[1].axhline(np.exp(-1), color=GREY, ls="--", lw=0.9); ax[1].set_xlabel("lag (days)")
    ax[1].set_title("background B")
    for a in ax:
        a.text(0.97, 0.9, "1/e", transform=a.transAxes, ha="right", color=GREY, fontsize=9)
    panel(ax[0], "a"); panel(ax[1], "b")
    fig.tight_layout(); save(fig, "fig8_2")


def fig8_3():
    """Diurnal cycles at the CEA station, 2019–mid-2021: titration and odd oxygen."""
    J = hourly()
    d = J[J.set == "set1"].dropna(subset=["o3", "no2"]).copy()
    d["ox"] = d.o3 + d.no2
    p = d.groupby("hour")[["o3", "no2", "ox", "pm2_5"]].mean()
    fig, ax = plt.subplots(figsize=(W1, 2.9))
    ax.plot(p.index, p.o3, color=TEAL, lw=1.6, marker="o", ms=3, label="O$_3$")
    ax.plot(p.index, p.no2, color=RED, lw=1.6, marker="s", ms=3, label="NO$_2$")
    ax.plot(p.index, p.ox, color=SLATE, lw=2.0, label="O$_x$ = O$_3$ + NO$_2$")
    ax.set_xlabel("hour of day (local)"); ax.set_ylabel("as reported (unit not stated)")
    ax2 = ax.twinx(); ax2.spines["right"].set_visible(True)
    ax2.plot(p.index, p.pm2_5, color=AMBER, lw=1.4, ls="--", label="PM$_{2.5}$")
    ax2.set_ylabel(f"PM$_{{2.5}}$ ({UG})", color=AMBER)
    ax.axvspan(5.5, 8.5, color=AMBER, alpha=0.08, lw=0)
    ax.set_xticks(range(0, 24, 3))
    h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=4, fontsize=8.5)
    ax.annotate("04 h spike: likely the\ninstrument's daily check", xy=(4, p.ox[4]), xytext=(0.3, p.ox.max() * 0.98),
                fontsize=8, color=SLATE, arrowprops=dict(arrowstyle="-", color=SLATE, lw=0.6))
    ax.set_title("Morning rush: O$_3$ titrated as NO$_2$ and PM$_{2.5}$ peak")
    fig.tight_layout(); save(fig, "fig8_3")


def fig8_4():
    """Box-model ventilation prediction vs the observed excess, by hour."""
    J = hourly().dropna(subset=["E", "vi"])
    p = J.groupby("hour").agg(E=("E", "mean"), inv=("vi", lambda v: (1 / v).mean()))
    mid = [12, 13, 14, 15]
    pred = p.inv / p.inv[mid].mean() * p.E[mid].mean()
    fig, ax = plt.subplots(figsize=(W1, 2.8))
    ax.plot(p.index, pred, color=GREY, lw=1.6, ls="--", label="box prediction, constant emission (scaled to midday)")
    ax.plot(p.index, p.E, color=AMBER, lw=2.0, marker="o", ms=3, label="observed excess E = CEA − B")
    ax.set_yscale("log"); ax.set_xticks(range(0, 24, 3))
    ax.set_xlabel("hour of day (local)"); ax.set_ylabel(f"excess ({UG}), log scale")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=2, fontsize=8.5)
    ax.set_title("A shallow, calm ERA5 night should be the worst hour; it is the cleanest")
    fig.tight_layout(); save(fig, "fig8_4")


def fig8_5():
    """Wet removal: anomaly on rain days vs dry days, for the station, the field and the background."""
    t = json.load(open(DEC / "theory_tests_2026_10_22.json"))["t4_wet_removal"]
    lab = ["CEA station", "delivered field", "background B"]
    k = ["pm2_5", "cell", "B"]
    v = [100 * t[f"effect_{x}"] for x in k]
    lo = [100 * t[f"ci95_{x}"][0] for x in k]; hi = [100 * t[f"ci95_{x}"][1] for x in k]
    fig, ax = plt.subplots(figsize=(W1, 2.4))
    y = np.arange(3)[::-1]
    ax.errorbar(v, y, xerr=[np.array(v) - lo, np.array(hi) - v], fmt="o", color=TEAL, ecolor=TEAL, capsize=4, ms=7)
    ax.axvline(0, color=GREY, lw=0.8)
    ax.set_yticks(y); ax.set_yticklabels(lab); ax.set_xlabel("wet-day minus dry-day anomaly (%), 95 % interval")
    ax.set_title(f"Rain ≥ 10 mm: {t['wet_days']} wet vs {t['dry_days']} dry days")
    fig.tight_layout(); save(fig, "fig8_5")


def fig8_6():
    """Column-to-surface: PM/AOD falls as humidity grows the particles."""
    J = hourly()
    cnt = J.dropna(subset=["pm2_5"]).groupby("day").pm2_5.count()
    mid = J[J.hour.isin(range(10, 15))]
    D = pd.DataFrame(dict(pm=J.groupby("day").pm2_5.mean(), aod=J.groupby("day").aod_maiac.mean(),
                          rh=mid.groupby("day").rh.mean())).dropna()
    D = D[D.index.isin(cnt[cnt >= 18].index) & (D.aod > 0.02) & (D.rh < 99)]
    x = np.log(1 / (1 - D.rh / 100)); y = np.log(D.pm / D.aod)
    b = np.polyfit(x, y, 1)
    fig, ax = plt.subplots(figsize=(W1, 2.8))
    ax.scatter(x, y, s=10, color=TEAL, alpha=0.6, edgecolor="none")
    xx = np.linspace(x.min(), x.max(), 50); ax.plot(xx, np.polyval(b, xx), color=AMBER, lw=1.8,
                                                   label=f"OLS slope {b[0]:.2f}  (theory: −γ)")
    ax.set_xlabel("ln[1/(1 − RH)]   (daytime ERA5 RH)"); ax.set_ylabel("ln(PM$_{2.5}$ / AOD)")
    ax.legend(loc="lower left"); ax.set_title(f"{len(D)} MAIAC days: wetter air, more extinction per unit mass")
    fig.tight_layout(); save(fig, "fig8_6")


def fig8_7():
    """Emission closure: box-implied local emission vs the EDGAR inventory."""
    t = json.load(open(DEC / "theory_tests_2026_10_22.json"))["t2_box_closure"]
    yrs = ["2019", "2022"]
    q = [t[y]["Q_implied_g_s"] for y in yrs]
    e = [t[y]["edgar_TOTALS"]["g_s"] for y in yrs]
    r = [t[y]["edgar_RCO"]["g_s"] for y in yrs]; tr = [t[y]["edgar_TRO"]["g_s"] for y in yrs]
    x = np.arange(2)
    fig, ax = plt.subplots(figsize=(W1, 2.6))
    ax.bar(x - 0.2, q, width=0.38, color=AMBER, label="implied by the box (daytime)")
    ax.bar(x + 0.2, r, width=0.38, color=TEAL, label="EDGAR residential")
    ax.bar(x + 0.2, tr, bottom=r, width=0.38, color=RED, label="EDGAR road transport")
    ax.bar(x + 0.2, np.array(e) - np.array(r) - np.array(tr), bottom=np.array(r) + np.array(tr), width=0.38,
           color=GREY, label="EDGAR other sectors")
    for i in range(2):
        ax.text(x[i] - 0.2, q[i] + 4, f"ratio {q[i] / e[i]:.1f}", ha="center", fontsize=9)
        ax.text(x[i] + 0.2, e[i] + 4, f"road {tr[i]:.1f}", ha="center", fontsize=8, color=RED)
    ax.set_xticks(x); ax.set_xticklabels(yrs); ax.set_ylabel("PM$_{2.5}$ emission (g s$^{-1}$)")
    ax.legend(loc="upper left", bbox_to_anchor=(1.0, 1.0)); ax.set_title("The excess holds ~7× the inventory's primary mass")
    fig.tight_layout(); save(fig, "fig8_7")


FIGS = {k: v for k, v in globals().items() if k.startswith("fig") and callable(v)}


def main():
    only = sys.argv[sys.argv.index("--only") + 1:] if "--only" in sys.argv else list(FIGS)
    bad = []
    for k in only:
        try:
            FIGS[k](); print("ok", k, flush=True)
        except Exception:
            traceback.print_exc(); bad.append(k)
    if bad:
        print("FAILED:", bad); sys.exit(1)


if __name__ == "__main__":
    main()
