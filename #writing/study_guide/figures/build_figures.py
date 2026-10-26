"""build_figures.py -- figures of the Kandy PM2.5 research study guide (2026-10-22).

Every figure is drawn from project result files (never typed numbers); vector PDF + 300 dpi PNG preview into
figures/out/. Text in Libertinus Serif (the guide's body font), so figures and prose match. Exits non-zero if any
figure fails (gotcha #108).

Usage:  python build_figures.py [--only fig06_1 fig08_2 ...]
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
def fig06_1():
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
    fig.tight_layout(); save(fig, "fig06_1")


def fig06_2():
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
    fig.tight_layout(); save(fig, "fig06_2")


def acf(x, maxlag):
    x = np.asarray(x, float); x = x - np.nanmean(x)
    v = np.nanmean(x * x)
    return np.array([1.0] + [np.nanmean(x[k:] * x[:-k]) / v for k in range(1, maxlag + 1)])


def fig06_3():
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
    fig.tight_layout(); save(fig, "fig06_3")


def fig06_4():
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
    fig.tight_layout(); save(fig, "fig06_4")


def fig06_5():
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
    fig.tight_layout(); save(fig, "fig06_5")


# ── Part 6 ───────────────────────────────────────────────────────────────────────────────────
def fig08_1():
    """Pinball (quantile) loss for three quantiles."""
    u = np.linspace(-3, 3, 400)
    fig, ax = plt.subplots(figsize=(W1, 2.5))
    for q, c in ((0.05, AMBER), (0.5, TEAL), (0.95, RED)):
        ax.plot(u, np.where(u >= 0, q * u, (q - 1) * u), color=c, lw=1.6, label=f"τ = {q}")
    ax.axvline(0, color=GREY, lw=0.6)
    ax.set_xlabel("residual  y − q̂  (observation minus predicted quantile)"); ax.set_ylabel("loss")
    ax.legend(); ax.set_title("Asymmetric penalties make a model learn a quantile")
    fig.tight_layout(); save(fig, "fig08_1")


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


def fig08_2():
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
    fig.autofmt_xdate(); fig.tight_layout(); save(fig, "fig08_2")


def fig08_3():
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
    fig.tight_layout(); save(fig, "fig08_3")


def fig08_4():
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
    fig.tight_layout(); save(fig, "fig08_4")


# ── Part 8 ───────────────────────────────────────────────────────────────────────────────────
def fig10_1():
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
    fig.tight_layout(); save(fig, "fig10_1")


def fig10_2():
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
    fig.tight_layout(); save(fig, "fig10_2")


def fig10_3():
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
    fig.tight_layout(); save(fig, "fig10_3")


def fig10_4():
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
    fig.tight_layout(); save(fig, "fig10_4")


def fig10_5():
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
    fig.tight_layout(); save(fig, "fig10_5")


def fig10_6():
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
    fig.tight_layout(); save(fig, "fig10_6")


def fig10_7():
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
    fig.tight_layout(); save(fig, "fig10_7")


# ── Part 1 the question and the data ─────────────────────────────────────────────────────────
def _box(ax, x, y, w, h, text, fc, ec, fs=8.5, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12", fc=fc, ec=ec, lw=1.1))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, fontweight="bold" if bold else "normal",
            linespacing=1.25)


def _arrow(ax, a, b, c=SLATE):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=10, color=c, lw=1.0))


def fig01_1():
    """The whole pipeline on one page: inputs, the three components, the field, the evidence."""
    from matplotlib.patches import Rectangle
    fig, ax = plt.subplots(figsize=(W1, 7.2))
    ax.set_xlim(-0.75, 10); ax.set_ylim(0, 14.2); ax.axis("off")
    bands = [(9.5, 14.1, "#F4F6F9", SLATE, "INPUTS · Parts 1–5"), (6.5, 9.1, "#EEF5F6", TEAL, "COMPONENTS · 7, 10, 11"),
             (4.2, 6.1, "#FDF8EE", AMBER, "FIELD · 8, 11"), (1.4, 3.8, "#F1F7F2", GREEN, "EVIDENCE · 6, 9, 10, 12")]
    for y0, y1, fc, ec, t in bands:
        ax.add_patch(Rectangle((-0.7, y0), 10.7, y1 - y0, fc=fc, ec="none"))
        ax.text(-0.38, (y0 + y1) / 2, t, fontsize=7.3, fontweight="bold", color=ec, rotation=90, ha="center", va="center")
    inputs = [(0.15, "Satellite surface\nvan Donkelaar\n(annual, 1 km)"), (2.6, "Reanalysis\nGEOS-CF, CAMS,\nERA5, ERA5-Land"),
              (5.05, "Satellite swaths\nMAIAC AOD,\nTROPOMI NO$_2$"), (7.5, "Terrain, geography\nSRTM DEM,\nOSM, 1 km grid")]
    for x, t in inputs:
        _box(ax, x, 11.55, 2.3, 1.95, t, "white", SLATE, fs=8)
    _box(ax, 0.15, 9.7, 4.7, 1.5, "Two low-cost sensors (FECT)\ntraining labels, Barkjohn-corrected", "white", SLATE, fs=8)
    _box(ax, 5.1, 9.7, 4.7, 1.5, "CEA regulatory station\nJan 2019 – Jun 2021 fits level, cycle, width;\nlater record held out",
         "white", SLATE, fs=8)
    comps = [(0.15, "T(t)  temporal anchor\nlag-free LightGBM quantiles,\nre-anchored × β, sharpened"),
             (3.5, "B(t)  regional background\nlong-lived, capped;\nlocal fraction f ≈ 0.51"),
             (6.85, "P(x,y,t)  local pattern\nS$_\\mathrm{emit}$ × M (confinement),\nunit mean")]
    for x, t in comps:
        _box(ax, x, 6.7, 3.0, 1.85, t, "white", TEAL, fs=8)
    for x0 in (1.65, 5.0, 8.35):
        _arrow(ax, (x0, 9.5), (x0, 8.6), TEAL)
    _box(ax, 0.6, 4.35, 8.8, 1.3,
         "PM = B + max(T−B, 0)·P + min(T−B, 0) + ε(P−1)\n1 km, hourly, 2019–2023, central value and 90 % interval",
         "white", AMBER, fs=9, bold=True)
    for x0 in (1.65, 5.0, 8.35):
        _arrow(ax, (x0, 6.5), (x0, 5.7), AMBER)
    ev = [(0.15, "Kandy records\nCEA held out,\nNBRO, Attanayake"), (2.6, "Ten-city transfer\nbudget-matched\nscorecard"),
          (5.05, "Information ladder\n104 cities,\ndeployed rung"), (7.5, "Physics checks\nbox model, O$_x$,\nrain, emissions")]
    for x, t in ev:
        _box(ax, x, 1.55, 2.3, 1.75, t, "white", GREEN, fs=8)
        _arrow(ax, (x + 1.15, 4.2), (x + 1.15, 3.35), GREEN)
    _box(ax, 0.6, 0.15, 8.8, 0.95, "Engineering (Part 13): claims register, schemas, provenance, tests, release parity",
         "white", GREY, fs=8.5)
    fig.tight_layout(); save(fig, "fig01_1")


def fig01_2():
    """Which record covers which years (computed from the stored records)."""
    import theory_tests_2026_10_22 as tt
    d = pd.read_parquet(KP / "data" / "processed" / "stage1_v3" / "dataset_v3_hourly.parquet",
                        columns=["datetime_utc", "sensor_id", "pm25_observed"]).dropna()
    d["day"] = pd.to_datetime(d.datetime_utc, utc=True).dt.tz_convert("Asia/Colombo").dt.tz_localize(None).dt.floor("D")
    cea = pd.read_csv(tt.CEA, parse_dates=["t_local"]).dropna(subset=["pm2_5"])
    cea["day"] = cea.t_local.dt.floor("D")
    rows = [("FECT Akurana (12451)", d[d.sensor_id == 12451].day.unique(), SLATE),
            ("FECT Hantana (33495)", d[d.sensor_id == 33495].day.unique(), SLATE),
            ("CEA AAQMS", cea.day.unique(), RED)]
    spans = [("NBRO (digitised)", ("2021-01-01", "2022-12-31"), AMBER),
             ("Attanayake LCS", ("2022-11-02", "2023-12-31"), AMBER),
             ("KOALA / Senarathna", ("2019-01-01", "2019-12-31"), GREY),
             ("delivered field", ("2019-01-01", "2023-12-31"), TEAL),
             ("extension tier (unsupported)", ("2024-01-01", "2026-06-30"), "#9AB8BE")]
    fig, ax = plt.subplots(figsize=(W1, 3.0))
    n = len(rows) + len(spans)
    for i, (lab, days, c) in enumerate(rows):
        y = n - i
        ax.scatter(pd.to_datetime(days), np.full(len(days), y), marker="|", s=40, color=c, lw=0.6)
        ax.text(pd.Timestamp("2017-12-15"), y, lab, ha="right", va="center", fontsize=8.5)
    for j, (lab, (a, b), c) in enumerate(spans):
        y = n - len(rows) - j
        ax.plot([pd.Timestamp(a), pd.Timestamp(b)], [y, y], lw=6, color=c, solid_capstyle="butt")
        ax.text(pd.Timestamp("2017-12-15"), y, lab, ha="right", va="center", fontsize=8.5)
    ax.axvspan(pd.Timestamp("2019-01-01"), pd.Timestamp("2021-07-01"), color=RED, alpha=0.06, lw=0)
    ax.axvspan(pd.Timestamp("2022-10-01"), pd.Timestamp("2023-11-20"), color=GREEN, alpha=0.08, lw=0)
    ax.text(pd.Timestamp("2020-03-15"), n + 0.8, "CEA: fitting window", ha="center", fontsize=8, color=RED)
    ax.text(pd.Timestamp("2023-04-15"), n + 0.8, "CEA: held out", ha="center", fontsize=8, color=GREEN)
    ax.set_xlim(pd.Timestamp("2018-01-01"), pd.Timestamp("2026-10-31")); ax.set_ylim(0.3, n + 1.3)
    ax.set_yticks([]); ax.spines["left"].set_visible(False)
    fig.tight_layout(); save(fig, "fig01_2")


# ── Part 2 geography ─────────────────────────────────────────────────────────────────────────
PIN = KP / "data" / "processed" / "pinn_inputs"
OSM = DEC / "osm_kandy"
SITES = {"CEA AAQMS": (7.2906, 80.6337), "FECT Hantana": (7.265, 80.625)}


def elev():
    z = np.load(PIN / "kandy_elev_grid_100m.npz")
    return z["elev"], z["lat_grid"], z["lon_grid"]


def hillshade(e, az=315, alt=45, dx=100.0):
    gy, gx = np.gradient(e, dx)
    slope = np.arctan(np.hypot(gx, gy)); aspect = np.arctan2(-gx, gy)
    a, z = np.radians(az), np.radians(90 - alt)
    return np.cos(z) * np.cos(slope) + np.sin(z) * np.sin(slope) * np.cos(a - aspect)


def fig02_1():
    """The Kandy domain: terrain, the 1 km model grid, rivers, places and monitors."""
    import geopandas as gpd
    e, la, lo = elev()
    fig, ax = plt.subplots(figsize=(W1, 5.4))
    ext = [lo.min(), lo.max(), la.min(), la.max()]
    im = ax.imshow(e, origin="lower", extent=ext, cmap="gist_earth", vmin=350, vmax=1300, alpha=0.95)
    ax.imshow(hillshade(e), origin="lower", extent=ext, cmap="gray", alpha=0.28)
    m = np.load(DEC / "M_confinement_kandy.npz")
    dlat, dlon = np.diff(m["lats"]).mean(), np.diff(m["lons"]).mean()
    for v in np.r_[m["lats"] - dlat / 2, m["lats"][-1] + dlat / 2]:
        ax.axhline(v, color="white", lw=0.35, alpha=0.7)
    for v in np.r_[m["lons"] - dlon / 2, m["lons"][-1] + dlon / 2]:
        ax.axvline(v, color="white", lw=0.35, alpha=0.7)
    try:
        gpd.read_file(OSM / "rivers.geojson").plot(ax=ax, color="#1f5fa8", lw=0.8)
        pl = gpd.read_file(OSM / "places.geojson")
        pl = pl[pl.place.isin(["town", "suburb", "city"])]
        for _, r in pl.iterrows():
            x, y = r.geometry.x, r.geometry.y
            if ext[0] < x < ext[1] and ext[2] < y < ext[3]:
                ax.text(x, y, r["name"], fontsize=6.5, color="black", ha="center", va="center",
                        bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.6))
    except Exception:
        pass
    for k, (y, x) in SITES.items():
        ax.plot(x, y, marker="*", ms=13, color=RED, mec="white", mew=0.8)
        ax.text(x + 0.004, y - 0.006, k, fontsize=8, color=RED, fontweight="bold")
    ax.set_xlim(ext[:2]); ax.set_ylim(ext[2:])
    ax.set_xlabel("longitude (°E)"); ax.set_ylabel("latitude (°N)")
    cb = fig.colorbar(im, ax=ax, fraction=0.04, pad=0.02); cb.set_label("elevation (m a.s.l.)")
    ax.set_title("The 15 × 15 km domain and its 16 × 16 grid of 1 km cells")
    fig.tight_layout(); save(fig, "fig02_1")


def fig02_2():
    """Terrain cross-sections through the CEA station."""
    e, la, lo = elev()
    i = np.abs(la[:, 0] - 7.2906).argmin(); j = np.abs(lo[0] - 80.6337).argmin()
    fig, ax = plt.subplots(2, 1, figsize=(W1, 3.6))
    km_x = (lo[0] - lo[0, 0]) * 111.32 * np.cos(np.radians(7.29)); km_y = (la[:, 0] - la[0, 0]) * 110.6
    for a, x, z, lab, xl in ((ax[0], km_x, e[i, :], "west → east", "km from west edge"),
                              (ax[1], km_y, e[:, j], "south → north", "km from south edge")):
        a.fill_between(x, 350, z, color=SLATE, alpha=0.35, lw=0); a.plot(x, z, color=SLATE, lw=1.2)
        a.axhline(z.min() + 300, color=AMBER, ls="--", lw=1, label="valley floor + 300 m (H$_\\mathrm{ridge}$)")
        a.axvline(x[j if a is ax[0] else i], color=RED, lw=1, label="CEA station")
        a.set_ylabel("m a.s.l."); a.set_xlabel(xl); a.set_title(lab); a.set_ylim(350, 1300)
    ax[0].legend(loc="upper left", fontsize=8, ncol=2)
    fig.tight_layout(); save(fig, "fig02_2")


def fig02_3():
    """The spatial layers of the model on the 1 km grid: height above floor, confinement and emission proxy."""
    m = np.load(DEC / "M_confinement_kandy.npz"); s = np.load(DEC / "S_emit_kandy.npz")
    ext = [m["lons"][0], m["lons"][-1], m["lats"][0], m["lats"][-1]]
    fig, ax = plt.subplots(1, 3, figsize=(W2, 2.5))
    for a, arr, lab, cm in ((ax[0], m["dz_grid"], "Δz: height above floor (m)", "terrain"),
                            (ax[1], m["c"], "confinement c (z-score of −Δz)", "magma"),
                            (ax[2], s["S_emit"], "S$_\\mathrm{emit}$ (unit mean)", "YlOrRd")):
        im = a.imshow(arr, origin="lower", extent=ext, cmap=cm, aspect="equal")
        a.set_title(lab, fontsize=9); a.set_xticks([]); a.set_yticks([])
        cb = fig.colorbar(im, ax=a, fraction=0.046, pad=0.03); cb.ax.tick_params(labelsize=7.5)
        a.plot(80.6337, 7.2906, "*", color="white", mec="black", ms=9)
    panel(ax[0], "a"); panel(ax[1], "b"); panel(ax[2], "c")
    fig.tight_layout(); save(fig, "fig02_3")


# ── Part 3 meteorology ───────────────────────────────────────────────────────────────────────
def met_hourly():
    if "met" not in _cache:
        import theory_tests_2026_10_22 as tt
        g = []
        for y in tt.YEARS:
            x = pd.read_parquet(tt.GRID / f"inference_grid_{y}_s12451.parquet",
                                columns=["datetime_utc", "blh_m", "u10", "v10", "t2m", "d2m", "t925_K"])
            x.index = pd.to_datetime(x.datetime_utc, utc=True).dt.tz_convert("Asia/Colombo").dt.tz_localize(None)
            g.append(x[~x.index.duplicated()].drop(columns="datetime_utc"))
        g = pd.concat(g)
        t2, d2 = g.t2m.astype(float), g.d2m.astype(float)
        if t2.median() < 100:
            t2, d2 = t2 + 273.15, d2 + 273.15
        g["T"] = t2 - 273.15; g["rh"] = tt.magnus_rh(t2, d2); g["ws"] = np.hypot(g.u10, g.v10)
        g["wd"] = (np.degrees(np.arctan2(-g.u10, -g.v10)) + 360) % 360
        g["dth"] = g.t925_K.astype(float) - t2 + 0.0098 * 260
        g["rain"] = tt.imerg_daily().reindex(g.index.floor("D")).to_numpy() if False else np.nan
        _cache["met"] = g
    return _cache["met"]


def fig03_1():
    """The seasonal cycle: rain, mixing height, wind and PM2.5."""
    import theory_tests_2026_10_22 as tt
    g = met_hourly()
    rain = tt.imerg_daily()
    rm = rain.groupby([rain.index.year, rain.index.month]).sum().groupby(level=1).mean()
    mid = g[g.index.hour.isin([12, 13, 14, 15])]; nig = g[g.index.hour.isin([0, 1, 2, 3, 4])]
    pm = tourn().obs; pmm = pm.groupby(pm.index.month).mean()
    mo = np.arange(1, 13); lab = list("JFMAMJJASOND")
    fig, ax = plt.subplots(2, 2, figsize=(W2, 4.4), sharex=True)
    ax = ax.ravel()
    ax[0].bar(mo, rm.reindex(mo), color="#1f5fa8", width=0.7); ax[0].set_ylabel("IMERG rain (mm/month)")
    ax[0].set_title("rain")
    ax[1].plot(mo, mid.groupby(mid.index.month).blh_m.mean().reindex(mo), "o-", color=AMBER, label="12–15 h")
    ax[1].plot(mo, nig.groupby(nig.index.month).blh_m.mean().reindex(mo), "s-", color=SLATE, label="00–04 h")
    ax[1].set_ylabel("ERA5 mixing height (m)"); ax[1].legend(fontsize=8); ax[1].set_title("mixing height")
    ax[2].plot(mo, g.groupby(g.index.month).ws.mean().reindex(mo), "o-", color=TEAL)
    ax[2].set_ylabel("10 m wind speed (m s$^{-1}$)"); ax[2].set_title("wind")
    ax[3].bar(mo, pmm.reindex(mo), color=RED, width=0.7, alpha=0.85); ax[3].set_ylabel(f"CEA PM$_{{2.5}}$ ({UG})")
    ax[3].set_title("PM$_{2.5}$ at the CEA station")
    # Department of Meteorology seasons: 1st inter-monsoon Mar-Apr, SW monsoon May-Sep,
    # 2nd inter-monsoon Oct-Nov, NE monsoon Dec-Feb
    for a in ax:
        a.axvspan(4.5, 9.5, color=TEAL, alpha=0.08, lw=0)
        a.axvspan(11.5, 12.5, color=AMBER, alpha=0.08, lw=0); a.axvspan(0.5, 2.5, color=AMBER, alpha=0.08, lw=0)
        a.set_xticks(mo); a.set_xticklabels(lab)
    top = ax[0].get_ylim()[1]; ax[0].set_ylim(0, top * 1.18)
    for x, t, c in ((1.5, "NE", AMBER), (3.5, "IM1", GREY), (7, "SW monsoon", TEAL), (10.5, "IM2", GREY), (12, "NE", AMBER)):
        ax[0].text(x, top * 1.08, t, ha="center", fontsize=8, color=c)
    for k, a in zip("abcd", ax):
        panel(a, k)
    fig.tight_layout(); save(fig, "fig03_1")


def fig03_2():
    """The daily cycle of the lower atmosphere, by season."""
    g = met_hourly()
    seas = {"DJF": [12, 1, 2], "MAM": [3, 4, 5], "JJA": [6, 7, 8], "SON": [9, 10, 11]}
    cols = {"DJF": SLATE, "MAM": RED, "JJA": TEAL, "SON": AMBER}
    fig, ax = plt.subplots(2, 2, figsize=(W2, 4.4), sharex=True)
    ax = ax.ravel()
    for s, mm in seas.items():
        x = g[g.index.month.isin(mm)]; h = x.groupby(x.index.hour)
        ax[0].plot(h.blh_m.mean(), color=cols[s], lw=1.5, label=s)
        ax[1].plot(h.ws.mean(), color=cols[s], lw=1.5)
        ax[2].plot(h["T"].mean(), color=cols[s], lw=1.5)
        ax[3].plot(h.dth.mean(), color=cols[s], lw=1.5)
    ax[0].set_ylabel("mixing height (m)"); ax[1].set_ylabel("wind (m s$^{-1}$)"); ax[2].set_ylabel("2 m temperature (°C)")
    ax[3].set_ylabel("Δθ = T$_{925}$ − T$_{2m}$ + Γ$_d$Δz (K)"); ax[3].axhline(0, color=GREY, lw=0.7)
    for a, t in zip(ax, ["mixing height", "10 m wind", "temperature", "inversion strength"]):
        a.set_title(t); a.set_xticks(range(0, 24, 6))
    ax[2].set_xlabel("hour (local)"); ax[3].set_xlabel("hour (local)"); ax[0].legend(fontsize=8, ncol=2)
    for k, a in zip("abcd", ax):
        panel(a, k)
    fig.tight_layout(); save(fig, "fig03_2")


def fig03_3():
    """Wind roses by monsoon season (ERA5 10 m)."""
    g = met_hourly()
    seas = {"SW monsoon (May–Sep)": [5, 6, 7, 8, 9], "NE monsoon (Dec–Feb)": [12, 1, 2],
            "inter-monsoon (Mar–Apr, Oct–Nov)": [3, 4, 10, 11]}
    fig, ax = plt.subplots(1, 3, figsize=(W2, 2.6), subplot_kw=dict(projection="polar"))
    bins = np.arange(0, 361, 22.5)
    for a, (s, mm) in zip(ax, seas.items()):
        x = g[g.index.month.isin(mm)]
        hist, _ = np.histogram(x.wd, bins=bins, weights=x.ws)
        a.bar(np.radians(bins[:-1] + 11.25), hist / hist.sum(), width=np.radians(20), color=TEAL, alpha=0.8)
        a.set_theta_zero_location("N"); a.set_theta_direction(-1); a.set_yticklabels([])
        a.set_title(s, fontsize=8.5, pad=12); a.tick_params(labelsize=7)
    fig.suptitle("Direction the wind blows FROM, weighted by speed", fontsize=9.5, y=1.02)
    fig.tight_layout(); save(fig, "fig03_3")


def fig03_4():
    """WindNinja diagnostic winds over the terrain: day vs night, south-westerly flow."""
    w = np.load(PIN / "windninja_library.npz")
    e, la, lo = elev()
    d = int(np.argmin(np.abs(w["dirs"] - 225.0)))
    fig, ax = plt.subplots(1, 2, figsize=(W2, 3.1), sharey=True)
    ext = [lo.min(), lo.max(), la.min(), la.max()]
    LA, LO = np.meshgrid(w["lats"], w["lons"], indexing="ij")
    for a, r in zip(ax, (1, 0)):
        a.imshow(e, origin="lower", extent=ext, cmap="gist_earth", vmin=350, vmax=1300, alpha=0.85)
        u, v = w["u"][d, 0, r], w["v"][d, 0, r]
        s = (slice(None, None, 4), slice(None, None, 4))
        a.quiver(LO[s], LA[s], u[s], v[s], color="black", scale=25, width=0.004)
        a.set_title(f"{w['regimes'][r]} regime, 1 m s$^{{-1}}$ from 225°"); a.set_xlabel("longitude (°E)")
        a.plot(80.6337, 7.2906, "*", color=RED, ms=10, mec="white")
    ax[0].set_ylabel("latitude (°N)")
    fig.tight_layout(); save(fig, "fig03_4")


# ── Part 4 remote sensing ────────────────────────────────────────────────────────────────────
STG = KP / "data" / "processed" / "stage1_v3"


def fig04_1():
    """The satellite level, the fitted factor beta and the regulatory station, by year."""
    v = pd.read_csv(STG / "vandonkelaar_kandy_annual.csv").set_index("year").loc[2015:2023]
    t = tourn().obs
    cea = t.groupby(t.index.year).mean()
    fig, ax = plt.subplots(figsize=(W1, 2.8))
    ax.plot(v.index, v.basin_mean, "o-", color=SLATE, label="van Donkelaar basin mean (satellite)")
    ax.plot(v.index, v.city, "s--", color=GREY, ms=4, label="van Donkelaar city cell")
    ax.plot(v.index, v.L_corrected, "o-", color=TEAL, label=f"β × basin mean, β = {v.beta.iloc[0]:.2f}")
    nd = t.groupby(t.index.year).count()
    yrs = [y for y in cea.index if 2019 <= y <= 2023]
    full = [y for y in yrs if nd[y] >= 300]; part = [y for y in yrs if nd[y] < 300]
    ax.plot(full, cea.loc[full], "*", color=RED, ms=12, label="CEA station, annual mean (≥ 300 days)")
    ax.plot(part, cea.loc[part], "*", mfc="none", mec=RED, ms=12, label="CEA station, partial year")
    ax.axvspan(2018.5, 2021.5, color=RED, alpha=0.05, lw=0)
    ax.set_ylabel(f"PM$_{{2.5}}$ ({UG})"); ax.set_xticks(v.index)
    ax.legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2)
    ax.set_title("A satellite level, scaled by one factor fitted to the station")
    fig.tight_layout(); save(fig, "fig04_1")


def fig04_2():
    """How often a satellite sees Kandy: MAIAC AOD and TROPOMI NO2 retrieval days by month."""
    import theory_tests_2026_10_22 as tt
    g = []
    for y in tt.YEARS:
        x = pd.read_parquet(tt.GRID / f"inference_grid_{y}_s12451.parquet",
                            columns=["datetime_utc", "hours_since_aod_overpass", "hours_since_no2_overpass"])
        x.index = pd.to_datetime(x.datetime_utc, utc=True).dt.tz_convert("Asia/Colombo").dt.tz_localize(None)
        g.append(x)
    g = pd.concat(g)
    day = g.index.floor("D")
    aod = (g.hours_since_aod_overpass == 0).groupby(day).any()
    no2 = (g.hours_since_no2_overpass == 0).groupby(day).any()
    mo = np.arange(1, 13)
    fa = aod.groupby(aod.index.month).mean().reindex(mo) * 100
    fn = no2.groupby(no2.index.month).mean().reindex(mo) * 100
    fig, ax = plt.subplots(figsize=(W1, 2.6))
    ax.bar(mo - 0.2, fa, width=0.38, color=TEAL, label="MAIAC AOD (Terra + Aqua)")
    ax.bar(mo + 0.2, fn, width=0.38, color=AMBER, label="TROPOMI NO$_2$")
    ax.axvspan(4.5, 9.5, color=TEAL, alpha=0.06, lw=0)
    ax.set_xticks(mo); ax.set_xticklabels(list("JFMAMJJASOND")); ax.set_ylabel("days with a retrieval (%)")
    ax.set_ylim(0, 100); ax.legend(fontsize=8.5, loc="upper right")
    ax.set_title("Clouds decide when a satellite sees the ground")
    fig.tight_layout(); save(fig, "fig04_2")


def fig04_3():
    """Reanalyses against the regulatory station, one year of days."""
    t = tourn()
    y = t[(t.index >= "2019-01-01") & (t.index < "2020-01-01")]
    y = y.reindex(pd.date_range("2019-01-01", "2019-12-31", freq="D"))   # gaps stay gaps
    fig, ax = plt.subplots(figsize=(W2, 2.7))
    ax.plot(y.index, y.cams, color=AMBER, lw=0.9, label="CAMS EAC4 (raw)")
    ax.plot(y.index, y.geoscf, color=SLATE, lw=0.9, label="GEOS-CF (raw)")
    ax.plot(y.index, y.obs, color=RED, lw=1.3, label="CEA station")
    ax.set_ylabel(f"daily PM$_{{2.5}}$ ({UG})"); ax.legend(ncol=3, fontsize=8.5, loc="upper right")
    ax.set_title("2019: reanalyses get the shape, not the level")
    fig.autofmt_xdate(); fig.tight_layout(); save(fig, "fig04_3")


def fig04_4():
    """Geostationary viewing geometry: viewing zenith angle against longitude difference."""
    Re, Rs = 6371.0, 42164.0
    dl = np.linspace(0, 80, 400)
    fig, ax = plt.subplots(figsize=(W1, 2.7))
    for lat, c in ((7.29, TEAL), (18.8, AMBER), (27.9, SLATE)):
        g = np.arccos(np.cos(np.radians(lat)) * np.cos(np.radians(dl)))
        vza = np.degrees(np.arctan2(Rs * np.sin(g), Rs * np.cos(g) - Re))
        ax.plot(dl, vza, color=c, lw=1.5, label=f"latitude {lat:.0f}°")
    pts = [("Kandy (GEMS, 128.2°E)", 7.29, 128.2 - 80.63, RED), ("Chiang Mai", 18.8, 128.2 - 98.98, AMBER),
           ("Xichang", 27.9, 128.2 - 102.26, SLATE)]
    for lab, lat, d, c in pts:
        g = np.arccos(np.cos(np.radians(lat)) * np.cos(np.radians(d)))
        v = np.degrees(np.arctan2(Rs * np.sin(g), Rs * np.cos(g) - Re))
        ax.plot(d, v, "o", color=c, ms=7, mec="black"); ax.text(d + 1, v - 4, f"{lab}: {v:.0f}°", fontsize=8.5)
    ax.axhline(60, color=GREY, ls=":", lw=1)
    ax.set_xlabel("longitude difference from the satellite (°)"); ax.set_ylabel("viewing zenith angle (°)")
    ax.legend(fontsize=8.5, loc="upper left"); ax.set_title("The farther from the sub-satellite point, the slanter the view")
    fig.tight_layout(); save(fig, "fig04_4")


# ── Part 5 measurement ───────────────────────────────────────────────────────────────────────
def fig05_1():
    """Why humidity matters to an optical sensor, and the Barkjohn correction."""
    rh = np.linspace(0.3, 0.97, 300)
    fig, ax = plt.subplots(1, 2, figsize=(W2, 2.7))
    for k, c in ((0.1, SLATE), (0.3, TEAL), (0.6, AMBER)):
        ax[0].plot(100 * rh, 1 + k * rh / (1 - rh), color=c, lw=1.6, label=f"κ = {k}")
    ax[0].set_yscale("log"); ax[0].set_xlabel("relative humidity (%)"); ax[0].set_ylabel("wet / dry particle volume")
    ax[0].legend(fontsize=8.5); ax[0].set_title("κ-Köhler growth")
    x = np.linspace(0, 80, 50)
    for r, c in ((60, TEAL), (80, AMBER), (95, RED)):
        ax[1].plot(x, 0.524 * x - 0.0862 * r + 5.75, color=c, lw=1.5, label=f"RH {r} %")
    ax[1].plot(x, x, color=GREY, ls="--", lw=0.9, label="1:1")
    ax[1].set_xlabel("PurpleAir cf_1 reading (µg m$^{-3}$)"); ax[1].set_ylabel(f"corrected PM$_{{2.5}}$ ({UG})")
    ax[1].legend(fontsize=8.5); ax[1].set_title("Barkjohn et al. (2021) US-wide correction")
    panel(ax[0], "a"); panel(ax[1], "b")
    fig.tight_layout(); save(fig, "fig05_1")


def fig05_2():
    """A corrected low-cost sensor against the regulatory station on shared days."""
    d = pd.read_parquet(KP / "data" / "processed" / "stage1_v3" / "dataset_v3_hourly.parquet",
                        columns=["datetime_utc", "sensor_id", "pm25_observed"]).dropna()
    d["t"] = pd.to_datetime(d.datetime_utc, utc=True).dt.tz_convert("Asia/Colombo").dt.tz_localize(None)
    a = d[d.sensor_id == 12451]
    n = a.groupby(a.t.dt.floor("D")).pm25_observed.count()
    am = a.groupby(a.t.dt.floor("D")).pm25_observed.mean()[n >= 18]
    obs = tourn().obs
    j = pd.DataFrame({"fect": am, "cea": obs}).dropna()
    r = np.corrcoef(j.cea, j.fect)[0, 1]; ratio = 100 * (j.fect.mean() / j.cea.mean() - 1)
    fig, ax = plt.subplots(figsize=(3.6, 3.4))
    lim = (0, max(j.max()) * 1.05)
    ax.scatter(j.cea, j.fect, s=9, color=TEAL, alpha=0.65, edgecolor="none")
    ax.plot(lim, lim, color=GREY, ls="--", lw=0.9); ax.set_xlim(lim); ax.set_ylim(lim); ax.set_aspect("equal")
    ax.set_xlabel(f"CEA station ({UG})"); ax.set_ylabel(f"FECT Akurana, corrected ({UG})")
    ax.text(0.04, 0.96, f"n = {len(j)} days\nr = {r:.2f}\nmean difference {ratio:+.0f} %", transform=ax.transAxes,
            va="top", fontsize=9)
    ax.set_title("Two instruments, about 8 km apart")
    fig.tight_layout(); save(fig, "fig05_2")


# ── Part 7 machine learning ──────────────────────────────────────────────────────────────────
def fig07_1():
    """Gradient boosting builds a function from many small trees (synthetic illustration)."""
    from sklearn.ensemble import GradientBoostingRegressor
    rng = np.random.default_rng(7)
    x = np.sort(rng.uniform(0, 24, 300)); y = 15 + 6 * np.sin(2 * np.pi * (x - 4) / 24) + 4 * np.exp(-((x - 7.5) / 1.3) ** 2) \
        + rng.normal(0, 2.0, len(x))
    xx = np.linspace(0, 24, 400)[:, None]
    fig, ax = plt.subplots(figsize=(W1, 2.8))
    ax.scatter(x, y, s=6, color=GREY, alpha=0.6, label="noisy observations")
    for n, c in ((1, SLATE), (10, AMBER), (200, TEAL)):
        m = GradientBoostingRegressor(n_estimators=n, learning_rate=0.1, max_depth=2, random_state=0).fit(x[:, None], y)
        ax.plot(xx, m.predict(xx), color=c, lw=1.7, label=f"{n} tree{'s' if n > 1 else ''}")
    ax.set_xlabel("hour of day (synthetic)"); ax.set_ylabel("value"); ax.legend(fontsize=8.5, ncol=2)
    ax.set_title("Each tree fits what the previous ones missed")
    fig.tight_layout(); save(fig, "fig07_1")


def fig07_2():
    """What the deployed anchor relies on: split gain of the median booster."""
    import lightgbm as lgb
    b = lgb.Booster(model_file=str(KP / "results" / "models" / "stage1_v3" / "lgbm_lagfree_q50.txt"))
    imp = b.feature_importance("gain"); names = b.feature_name()
    s = sorted(zip(imp, names), reverse=True)[:15]
    tot = imp.sum()
    grp = {"geos": TEAL, "cams": TEAL, "aod": AMBER, "tropomi": AMBER, "no2": AMBER, "doy": SLATE, "hour": SLATE,
           "dow": SLATE, "solar": SLATE, "daylight": SLATE}
    col = [next((c for k, c in grp.items() if k in n), RED) for _, n in s]
    fig, ax = plt.subplots(figsize=(W1, 3.6))
    ax.barh(range(len(s))[::-1], [100 * v / tot for v, _ in s], color=col)
    ax.set_yticks(range(len(s))[::-1]); ax.set_yticklabels([n for _, n in s], fontsize=8)
    ax.set_xlabel("share of total split gain (%)")
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=TEAL, label="reanalysis composition"), Patch(color=AMBER, label="satellite"),
                       Patch(color=SLATE, label="calendar / sun"), Patch(color=RED, label="meteorology, other")],
              fontsize=8, loc="lower right")
    ax.set_title(f"Lag-free median booster, {b.num_trees()} trees: top 15 of {len(names)} predictors")
    fig.tight_layout(); save(fig, "fig07_2")


def fig07_3():
    """Three ways to split data for validation (schematic)."""
    from matplotlib.patches import Rectangle
    fig, ax = plt.subplots(figsize=(W1, 2.8))
    ax.set_xlim(0, 24); ax.set_ylim(0, 3.4); ax.axis("off")
    rng = np.random.default_rng(3)
    rows = [("random k-fold", lambda i: rng.random() < 0.2), ("leave one month out", lambda i: 8 <= i < 10),
            ("leave one city out", None)]
    for r, (lab, test) in enumerate(rows):
        y = 2.6 - r * 1.05
        ax.text(0, y + 0.42, lab, fontsize=9, fontweight="bold", color=SLATE)
        if test is not None:
            for i in range(24):
                held = test(i)
                ax.add_patch(Rectangle((i, y), 0.92, 0.32, fc=RED if held else TEAL, alpha=0.85 if held else 0.35, lw=0))
        else:
            for k in range(6):
                held = k == 2
                ax.add_patch(Rectangle((k * 4, y), 3.8, 0.32, fc=RED if held else TEAL, alpha=0.85 if held else 0.35, lw=0))
                ax.text(k * 4 + 1.9, y + 0.16, f"city {k + 1}", ha="center", va="center", fontsize=7.5)
    ax.text(24, 0.05, "red = held out, teal = training", ha="right", fontsize=8, color=GREY)
    fig.tight_layout(); save(fig, "fig07_3")


# ── Part 9 spatial statistics ────────────────────────────────────────────────────────────────
def _claims():
    if "claims" not in _cache:
        _cache["claims"] = json.load(open(KP / "data" / "processed" / "modular" / "claims.json", encoding="utf-8"))["claims"]
    return _cache["claims"]


def fig09_1():
    """Spatial autocorrelation, a variogram, and two interpolators (synthetic illustration)."""
    rng = np.random.default_rng(11)
    n = 60
    x = np.linspace(0, 20, 400)
    # a smooth random field from a few cosines
    f = lambda t: 20 + 4 * np.cos(t / 2.2) + 2.5 * np.sin(t / 1.1 + 1) + 1.5 * np.cos(t / 0.6)
    xs = np.sort(rng.uniform(0, 20, 9)); ys = f(xs) + rng.normal(0, 0.4, len(xs))
    # empirical semivariogram from a dense sample
    xd = rng.uniform(0, 20, n); yd = f(xd) + rng.normal(0, 0.4, n)
    h = np.abs(xd[:, None] - xd[None, :]); g = 0.5 * (yd[:, None] - yd[None, :]) ** 2
    bins = np.linspace(0, 10, 16); mid = 0.5 * (bins[1:] + bins[:-1])
    gam = [g[(h > a) & (h <= b)].mean() for a, b in zip(bins[:-1], bins[1:])]
    gam = np.array(gam); sill = float(np.nanmean(gam[mid > 4])); nug = 0.16
    best = min(np.linspace(0.3, 5, 48), key=lambda r: np.nansum((gam - (nug + (sill - nug) * (1 - np.exp(-mid / r)))) ** 2))
    rng_ = float(best)
    model = lambda d: nug + (sill - nug) * (1 - np.exp(-d / rng_))
    def idw(t, p=2):
        d = np.abs(t[:, None] - xs[None, :]) + 1e-9; w = 1 / d ** p
        return (w * ys).sum(1) / w.sum(1)
    def okrige(t):
        D = np.abs(xs[:, None] - xs[None, :]); G = model(D); np.fill_diagonal(G, 0)
        k = len(xs); A = np.ones((k + 1, k + 1)); A[:k, :k] = G; A[k, k] = 0
        out = []
        for ti in t:
            b = np.ones(k + 1); b[:k] = model(np.abs(xs - ti))
            w = np.linalg.solve(A, b)[:k]; out.append(w @ ys)
        return np.array(out)
    fig, ax = plt.subplots(1, 2, figsize=(W2, 2.8))
    ax[0].plot(mid, gam, "o", color=TEAL, ms=4, label="empirical"); dd = np.linspace(0, 10, 100)
    ax[0].plot(dd, model(dd), color=AMBER, lw=1.6, label="exponential model")
    ax[0].axhline(sill, color=GREY, ls=":", lw=0.9); ax[0].text(9.8, sill * 1.02, "sill", ha="right", fontsize=8, color=GREY)
    ax[0].annotate("nugget", xy=(0, nug), xytext=(1.2, sill * 0.08), fontsize=8, color=GREY, arrowprops=dict(arrowstyle="-", color=GREY, lw=0.6))
    ax[0].set_xlabel("separation h (km)"); ax[0].set_ylabel("semivariance γ(h)"); ax[0].legend(fontsize=8)
    ax[0].set_title("semivariogram")
    ax[1].plot(x, f(x), color=GREY, lw=1, label="truth")
    ax[1].plot(x, idw(x), color=SLATE, lw=1.4, label="IDW, p = 2")
    ax[1].plot(x, okrige(x), color=TEAL, lw=1.4, label="ordinary kriging")
    ax[1].plot(xs, ys, "o", color=RED, ms=5, label="9 stations")
    ax[1].set_xlabel("distance along a transect (km)"); ax[1].set_ylabel("value"); ax[1].legend(fontsize=7.5, ncol=4, loc="upper center", bbox_to_anchor=(0.45, -0.2))
    ax[1].set_title("interpolating nine stations")
    panel(ax[0], "a"); panel(ax[1], "b")
    fig.tight_layout(); save(fig, "fig09_1")


def fig09_2():
    """The cross-city spatial tournament: held-out rank skill of seven families."""
    c = _claims()
    fam = [("benchmark (population)", "tour.benchmark"), ("Gaussian process", "tour.gp.rho"),
           ("random forest", "tour.rf.rho"), ("stepwise LUR", "tour.lur.rho"), ("mixed model", "tour.mixed.rho")]
    vals = [c[k]["value"] for _, k in fam]
    fig, ax = plt.subplots(figsize=(W1, 2.6))
    y = np.arange(len(fam))[::-1]
    ax.barh(y, vals, color=[GREY] + [TEAL] * (len(fam) - 1))
    for yi, v in zip(y, vals):
        ax.text(v + 0.005, yi, f"{v:.3f}", va="center", fontsize=8.5)
    ax.set_yticks(y); ax.set_yticklabels([f for f, _ in fam]); ax.set_xlabel("median held-out Spearman ρ across cities")
    ax.set_xlim(0, 0.4)
    ax.set_title(f"{c['tour.cities']['value']} cities, {c['tour.stations']['value']} stations, leave one city out")
    fig.tight_layout(); save(fig, "fig09_2")


# ── Part 11 the model ────────────────────────────────────────────────────────────────────────
def _field_year(y, cols=("time", "lat", "lon", "pm25_q50")):
    f = pd.read_parquet(DEC / f"kandy_decomp_predictions_{y}_additive_v3.parquet", columns=list(cols))
    f["t"] = pd.to_datetime(f.time, utc=True).dt.tz_convert("Asia/Colombo").dt.tz_localize(None)
    return f


def fig11_1():
    """Three days of the decomposition at the CEA station's cell."""
    hourly()
    M = _cache["M"]; J = _cache["J"]
    a, b = pd.Timestamp("2023-02-10"), pd.Timestamp("2023-02-13")
    m = M[(M.index >= a) & (M.index < b)]
    o = J.pm2_5.reindex(m.index)
    fig, ax = plt.subplots(figsize=(W2, 2.8))
    ax.fill_between(m.index, 0, m.B, color=TEAL, alpha=0.18, lw=0, label="background B")
    ax.plot(m.index, m["T"], color=AMBER, lw=1.6, label="anchor T (basin mean)")
    ax.plot(m.index, m.cell, color=SLATE, lw=1.3, ls="--", label="field at the station cell")
    ax.plot(o.index, o, ".", color=RED, ms=4, label="CEA observed")
    ax.set_ylabel(f"PM$_{{2.5}}$ ({UG})"); ax.legend(ncol=4, fontsize=8, loc="upper left")
    ax.set_title("10–12 February 2023 (held out): local excess above a slowly varying background")
    fig.autofmt_xdate(); fig.tight_layout(); save(fig, "fig11_1")


def fig11_2():
    """The delivered field: five-year mean, midday and night means, on the 1 km grid."""
    Z, N, D = [], [], []
    for y in range(2019, 2024):
        f = _field_year(y)
        lats, lons = np.sort(f.lat.unique()), np.sort(f.lon.unique())
        g = lambda s: s.groupby(["lat", "lon"]).pm25_q50.mean().unstack("lon").reindex(index=lats, columns=lons).values
        Z.append(g(f)); N.append(g(f[f.t.dt.hour.isin([0, 1, 2, 3, 4])])); D.append(g(f[f.t.dt.hour.isin([12, 13, 14, 15])]))
    maps = [np.mean(Z, 0), np.mean(D, 0), np.mean(N, 0)]
    ext = [lons[0], lons[-1], lats[0], lats[-1]]
    vmin, vmax = min(m.min() for m in maps), max(m.max() for m in maps)
    fig, ax = plt.subplots(1, 3, figsize=(W2, 2.5))
    for a, m, t in zip(ax, maps, ("all hours", "12–15 h", "00–04 h")):
        im = a.imshow(m, origin="lower", extent=ext, cmap="YlOrRd", vmin=vmin, vmax=vmax)
        a.set_title(f"{t}: mean {m.mean():.1f}", fontsize=9); a.set_xticks([]); a.set_yticks([])
        a.plot(80.6337, 7.2906, "*", color="white", mec="black", ms=8)
    cb = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.02); cb.set_label(UG)
    save(fig, "fig11_2")


def fig11_3():
    """The increment split: how the pattern acts when the anchor is above or below the background (illustration)."""
    P = np.array([0.8, 0.9, 1.0, 1.15, 1.35, 1.15, 1.0, 0.9, 0.75])
    P = P / P.mean(); x = np.arange(len(P))
    B = 10.0
    fig, ax = plt.subplots(1, 2, figsize=(W2, 2.6), sharey=True)
    for a, T, t in ((ax[0], 18.0, "accumulation hour: T = 18 > B"), (ax[1], 7.0, "ventilated hour: T = 7 < B")):
        inc = T - B
        split = B + max(inc, 0) * P + min(inc, 0)
        mult = B + inc * P
        a.axhline(B, color=TEAL, ls=":", lw=1, label="B = 10")
        a.axhline(T, color=AMBER, ls="--", lw=1, label="T (basin mean)")
        a.plot(x, split, "o-", color=SLATE, lw=1.6, label="delivered split")
        if inc < 0:
            a.plot(x, mult, "s:", color=RED, lw=1.2, ms=4, label="naive B + (T−B)P")
        a.set_xticks(x); a.set_xticklabels(["edge"] + [""] * 3 + ["core"] + [""] * 3 + ["edge"])
        a.set_title(t, fontsize=9.5)
    ax[0].set_ylabel(f"PM$_{{2.5}}$ ({UG})"); ax[1].legend(fontsize=7.5, loc="upper right"); ax[0].legend(fontsize=7.5, loc="upper left")
    panel(ax[0], "a"); panel(ax[1], "b")
    fig.tight_layout(); save(fig, "fig11_3")


def fig11_4():
    """The daily cycle: anchor, delivered cell, CEA station and FECT sensors (each normalised to its mean)."""
    J = hourly(); M = _cache["M"]
    held = J[J.index >= "2022-10-01"]
    p_obs = held.groupby("hour").pm2_5.mean(); p_obs /= p_obs.mean()
    mm = M[M.index >= "2022-10-01"]
    p_T = mm.groupby(mm.index.hour)["T"].mean(); p_T /= p_T.mean()
    p_c = mm.groupby(mm.index.hour).cell.mean(); p_c /= p_c.mean()
    d = pd.read_parquet(KP / "data" / "processed" / "stage1_v3" / "dataset_v3_hourly.parquet",
                        columns=["datetime_utc", "pm25_observed"]).dropna()
    t = pd.to_datetime(d.datetime_utc, utc=True).dt.tz_convert("Asia/Colombo").dt.tz_localize(None)
    p_f = d.groupby(t.dt.hour).pm25_observed.mean(); p_f /= p_f.mean()
    fig, ax = plt.subplots(figsize=(W1, 2.8))
    ax.plot(p_obs.index, p_obs, "o-", color=RED, lw=1.8, ms=3.5, label="CEA station (held out)")
    ax.plot(p_c.index, p_c, color=SLATE, lw=1.5, ls="--", label="field at the station cell")
    ax.plot(p_T.index, p_T, color=AMBER, lw=1.3, label="anchor T")
    ax.plot(p_f.index, p_f, color=GREY, lw=1.2, ls=":", label="FECT sensors (training)")
    ax.set_xticks(range(0, 24, 3)); ax.set_xlabel("hour (local)"); ax.set_ylabel("relative to the daily mean")
    ax.legend(fontsize=8, ncol=2); ax.set_title("Two rush hours, a clean night: the refitted daily cycle")
    fig.tight_layout(); save(fig, "fig11_4")


# ── Part 12 validation ───────────────────────────────────────────────────────────────────────
def fig12_1():
    """What a station is worth: daily error reduction against k stations, read on the day or used to recalibrate."""
    c = _claims()
    k = np.arange(1, 9)
    get = lambda p, s: np.array([c[f"v2.review.k.{p}{i}.{s}"]["value"] for i in k])
    fig, ax = plt.subplots(figsize=(W1, 2.9))
    for p, col, lab in (("day", TEAL, "read on the day"), ("cal", AMBER, "used only to recalibrate")):
        m, lo, hi = get(p, "median"), get(p, "lo"), get(p, "hi")
        ax.fill_between(k, lo, hi, color=col, alpha=0.15, lw=0)
        ax.plot(k, m, "o-", color=col, lw=1.7, label=lab)
    ax.set_xlabel("stations k"); ax.set_ylabel("daily RMSE reduction over the sensorless rung (%)")
    ax.set_xticks(k); ax.legend(fontsize=8.5, loc="center right")
    ax.set_title(f"{c['panel.station_count']['value']} cities: the value is in reading a station, not in owning it")
    fig.tight_layout(); save(fig, "fig12_1")


def fig12_2():
    """The deployed model on the information ladder (same 104 cities, days and splits)."""
    c = _claims()
    arms = [("sensorless chain only (K0)", "gK0"), ("2 stations, recalibration only", "gBud0cal2"),
            ("deployed model, 2 stations (K2)", "gK2"), ("2 stations read on the day", "gL2same")]
    vals = [c[f"v2.km.reco.unio.{a}_rmse.median"]["value"] for _, a in arms]
    lo = [c[f"v2.km.reco.unio.{a}_rmse.lo"]["value"] for _, a in arms]
    hi = [c[f"v2.km.reco.unio.{a}_rmse.hi"]["value"] for _, a in arms]
    fig, ax = plt.subplots(figsize=(W1, 2.6))
    y = np.arange(len(arms))[::-1]
    cols = [GREY, AMBER, TEAL, SLATE]
    ax.barh(y, vals, color=cols, xerr=[np.array(vals) - lo, np.array(hi) - vals], ecolor="black", capsize=3)
    ax.axvline(0, color="black", lw=0.6)
    ax.set_yticks(y); ax.set_yticklabels([a for a, _ in arms], fontsize=8.5)
    ax.set_xlabel("daily RMSE reduction over the generic sensorless rung (%)")
    ax.set_title(f"{c['v2.km.cities_scored']['value']} cities, reconstruction setting")
    fig.tight_layout(); save(fig, "fig12_2")


# ── Part 14 health and standards ─────────────────────────────────────────────────────────────
def fig14_1():
    """Daily PM2.5 at the CEA station against guidelines, the national standard and AQI categories."""
    t = tourn()
    o = t.obs.dropna()
    bands = [(0, 9.0, "#DDEFD9", "AQI good"), (9.0, 35.4, "#FFF5CC", "moderate"), (35.4, 55.4, "#FDE0C5", "sensitive groups"),
             (55.4, 125.4, "#F9C9C9", "unhealthy")]
    fig, ax = plt.subplots(figsize=(W2, 2.9))
    for lo, hi, c, lab in bands:
        ax.axhspan(lo, hi, color=c, lw=0, zorder=0)
        ax.text(pd.Timestamp("2019-01-10"), min(hi, 72) - 2.5, lab, fontsize=7.5, color=SLATE, va="top")
    ax.plot(o.index, o, ".", ms=2.5, color=SLATE, zorder=2)
    od = o.reindex(pd.date_range(o.index.min(), o.index.max(), freq="D"))   # gaps stay gaps
    ax.plot(od.rolling(30, min_periods=15, center=True).mean(), color=RED, lw=1.4, zorder=3, label="30-day mean")
    ax.axhline(15, color=TEAL, lw=1.1, ls="--", label="WHO 24-h guideline (15)")
    ax.axhline(50, color=AMBER, lw=1.1, ls="--", label="Sri Lanka 24-h standard (50)")
    ax.axhline(5, color=GREEN, lw=1.0, ls=":", label="WHO annual guideline (5)")
    ax.set_ylim(0, 72); ax.set_ylabel(f"daily PM$_{{2.5}}$ ({UG})")
    ax.legend(fontsize=7.5, ncol=2, loc="upper right")
    ax.set_title("The CEA station, 2019–2023, against the guidelines and AQI categories")
    fig.tight_layout(); save(fig, "fig14_1")


# ── Part: Environmental systems science (2026-10-26) ────────────────────────────────────────────
def _claimv(k):
    return float(_claims()[k]["value"])


def _excess_acf(maxlag=96):
    J = hourly()
    full = pd.date_range(J.index.min(), J.index.max(), freq="h")
    E = J.E.reindex(full)
    an = E - E.groupby([E.index.month, E.index.hour]).transform("mean")
    return acf(an.values, maxlag)


def figsys1():
    """First-order box under periodic forcing: amplitude ratio and phase lag against omega*tau, with Kandy's boxes."""
    x = np.logspace(-3, 2.3, 400)                       # omega * tau
    amp = 1 / np.sqrt(1 + x ** 2); lag = np.degrees(np.arctan(x))
    fig, ax = plt.subplots(1, 2, figsize=(W2, 2.75))
    ax[0].semilogx(x, amp, color=TEAL, lw=1.8); ax[1].semilogx(x, lag, color=TEAL, lw=1.8)
    td, tn, tb = _claimv("thy.t7.flush_day"), _claimv("thy.t7.flush_night"), 24 * _claimv("thy.t7.B_efold_d")
    wd, ws = 2 * np.pi / 24, 2 * np.pi / 8760
    pts = [("city box, daily cycle", wd * td, AMBER, "o"), ("city box, daily cycle (night flushing)", wd * tn, AMBER, "s"),
           ("regional box, daily cycle", wd * tb, RED, "D"), ("regional box, seasonal cycle", ws * tb, GREEN, "^")]
    for lab, xx, c, m in pts:
        a = 1 / np.sqrt(1 + xx ** 2)
        ax[0].plot(xx, a, m, color=c, ms=6, label=lab)
        ax[1].plot(xx, np.degrees(np.arctan(xx)), m, color=c, ms=6)
    ax[0].set_xlabel(r"$\omega\tau$  (forcing frequency × residence time)"); ax[0].set_ylabel("response amplitude / forcing")
    ax[1].set_xlabel(r"$\omega\tau$"); ax[1].set_ylabel("phase lag (degrees)")
    ax[0].set_title("Amplitude passed through the box"); ax[1].set_title("Delay of the response")
    ax[0].axvline(1, color=GREY, lw=0.7, ls=":"); ax[1].axvline(1, color=GREY, lw=0.7, ls=":")
    ax[1].set_yticks([0, 30, 60, 90])
    h, l = ax[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=2, fontsize=8.5, bbox_to_anchor=(0.5, -0.13))
    panel(ax[0], "a"); panel(ax[1], "b")
    fig.tight_layout(); save(fig, "figsys1")


def _two_process_fit(obs):
    """rho(s) = w exp(-s/t1) + (1-w) exp(-s/t2): a fast and a slow first-order process added. Grid least squares."""
    L = np.arange(len(obs)); best = None
    for t1 in np.arange(1, 8.01, 0.25):
        for w in np.arange(0.05, 0.96, 0.01):
            for t2 in np.arange(12, 400, 2.0):
                e = np.mean((w * np.exp(-L / t1) + (1 - w) * np.exp(-L / t2) - obs) ** 2)
                if best is None or e < best[0]:
                    best = (e, t1, w, t2)
    return best


def figsys2():
    """Memory of the local excess at the CEA station: one flushing box against a fast + slow pair of processes."""
    obs = _excess_acf(96); L = np.arange(len(obs))
    tau = 0.5 * (_claimv("thy.t7.flush_day") + _claimv("thy.t7.flush_night"))
    # the fit is computed once, by kandy_pm25/scripts/systems_part_numbers_2026_10_26.py; text (claims sys.mem.*) and
    # figure read the same file
    m = json.load(open(DEC / "systems_part_2026_10_26.json", encoding="utf-8"))["memory"]
    t1, w, t2 = m["t1_h"], m["w_fast"], m["t2_h"]
    fig, ax = plt.subplots(figsize=(W1, 2.9))
    ax.plot(L, obs, color=AMBER, lw=2.0, label="observed: local excess E at the CEA station")
    ax.plot(L, np.exp(-L / tau), color=SLATE, lw=1.3, ls="--", label=fr"one flushing box, $\tau$ = {tau:.1f} h (from wind)")
    ax.plot(L, w * np.exp(-L / t1) + (1 - w) * np.exp(-L / t2), color=TEAL, lw=1.5,
            label=fr"fast + slow fitted: $\tau_1$ = {t1:.1f} h ({100 * w:.0f} %), $\tau_2$ = {t2 / 24:.1f} d")
    ax.axhline(np.exp(-1), color=GREY, lw=0.8, ls=":"); ax.text(95, np.exp(-1) + 0.03, "1/e", ha="right", color=GREY, fontsize=9)
    for d in (24, 48, 72):
        ax.annotate("", xy=(d, obs[d] + 0.02), xytext=(d, obs[d] + 0.12), arrowprops=dict(arrowstyle="->", color=GREY, lw=0.7))
    ax.text(48, obs[48] + 0.14, "daily-cycle residue", ha="center", fontsize=8, color=GREY)
    ax.set_xticks(range(0, 97, 12)); ax.set_xlabel("lag (hours)"); ax.set_ylabel("autocorrelation")
    ax.set_ylim(-0.1, 1.02); ax.legend(loc="upper right", fontsize=8.5)
    ax.set_title("Where the memory of the local excess comes from")
    fig.tight_layout(); save(fig, "figsys2")


def figsys3():
    """Power spectrum of hourly PM2.5 at the CEA station (Lomb-Scargle, gaps allowed): peaks and the red continuum."""
    from scipy.signal import lombscargle
    J = hourly()
    y = J.pm2_5.dropna()
    y = y[y > 0]
    t = (y.index - y.index[0]).total_seconds().values / 3600.0          # hours
    v = np.log(y.values); v = v - v.mean()
    periods = np.logspace(np.log10(2.5), np.log10(24 * 365.25), 6000)    # 2.5 h .. 1 yr
    w = 2 * np.pi / periods
    # scipy builds an (n_obs x n_freq) array; chunk the frequencies to keep memory small (~80 MB per chunk)
    p = np.concatenate([lombscargle(t, v, w[i:i + 500], precenter=False, normalize=False) for i in range(0, len(w), 500)])
    # smooth: median power in 40 log-spaced period bins, so the continuum can be read through the line noise
    edges = np.logspace(np.log10(2.5), np.log10(24 * 365.25), 41)
    idx = np.digitize(periods, edges) - 1
    cen = np.sqrt(edges[:-1] * edges[1:]); med = np.array([np.median(p[idx == i]) for i in range(40)])
    fig, ax = plt.subplots(figsize=(W1, 3.0))
    ax.loglog(periods, p, color=TEAL, lw=0.5, alpha=0.25)
    ax.loglog(cen, med, color=TEAL, lw=2.0, label="median power in log bins")
    ylo, yhi = 1e-2, p.max() * 2
    ax.set_ylim(ylo, yhi)
    for per, lab in ((6, "6 h"), (8, "8 h"), (12, "12 h"), (24, "24 h"), (24 * 7, "7 d"), (24 * 365.25 / 2, "½ yr")):
        ax.axvline(per, color=GREY, lw=0.6, ls=":")
        ax.text(per * 0.96, yhi * 0.7, lab, rotation=90, ha="right", va="top", fontsize=8, color=GREY)
    ax.axvspan(1.8, 3.2, color=AMBER, alpha=0.12, lw=0); ax.axvspan(24 * 2, 24 * 5, color=RED, alpha=0.08, lw=0)
    ax.text(2.6, ylo * 1.6, "flushing", fontsize=8, color=AMBER, ha="center", va="bottom")
    ax.text(24 * 3.2, ylo * 1.6, "weather regimes /\nparticle lifetime", fontsize=8, color=RED, ha="center", va="bottom")
    ax.set_xlim(2.5, 24 * 365.25)
    ax.set_xlabel("period (hours, log scale)"); ax.set_ylabel("spectral power of ln PM$_{2.5}$")
    ax.legend(loc="lower right", fontsize=8.5)
    ax.set_title("Variance by time scale, CEA Kandy 2019–2023")
    fig.tight_layout(); save(fig, "figsys3")


# ── Part 2: conceptual diagrams and annotated web images (2026-10-26) ───────────────────────────
WEB = HERE / "web"
SKY, SKYBG, AMBG, REDBG, GRNBG, SLBG = "#2F6FB0", "#E7F0FA", "#FDF1DC", "#FBE6E6", "#E5F2E7", "#EEF1F5"


def _rbox(ax, x, y, w, h, fc, ec, lw=1.4, r=0.03, z=1):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0.0,rounding_size={r}", fc=fc, ec=ec, lw=lw, zorder=z))


def _arr(ax, a, b, c, lw=2.2, ms=16, ls="-", rad=0.0, z=3):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=ms, lw=lw, color=c, linestyle=ls,
                                 connectionstyle=f"arc3,rad={rad}", zorder=z, shrinkA=0, shrinkB=0))


def _canvas(w, h):
    fig = plt.figure(figsize=(w, h)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    return fig, ax


def _credit(name):
    c = {r["file"]: r for r in json.load(open(WEB / "credits.json", encoding="utf-8"))}
    return c[name]


def figsysA():
    """The Kandy basin as a system, drawn over a real view of the bowl (Wikimedia Commons, CC BY-SA 4.0)."""
    from PIL import Image
    im = np.asarray(Image.open(WEB / "kandy_viewpoint.jpg").convert("RGB"))
    h, w = im.shape[:2]
    fig = plt.figure(figsize=(W1, W1 * h / w)); ax = fig.add_axes([0, 0, 1, 1]); ax.imshow(im); ax.axis("off")
    # the box: valley air from the lake up to above the ridgelines
    ax.add_patch(FancyBboxPatch((0.04 * w, 0.20 * h), 0.92 * w, 0.52 * h, boxstyle="round,pad=0,rounding_size=30",
                                fc=(0.055, 0.36, 0.42, 0.13), ec="white", lw=2.2, ls="--", zorder=2))
    ax.text(0.5 * w, 0.17 * h, "THE SYSTEM: air of the basin, from the ground to the top of the mixed layer", ha="center",
            va="center", fontsize=9.5, color="white", fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.3", fc=TEAL, ec="none", alpha=0.92), zorder=5)
    _lab = dict(fontsize=8.5, color="white", fontweight="bold", zorder=6)
    ax.annotate("", xy=(0.17 * w, 0.40 * h), xytext=(0.0 * w, 0.40 * h),
                arrowprops=dict(arrowstyle="-|>", color=SKY, lw=3, mutation_scale=18), zorder=6)
    ax.text(0.01 * w, 0.36 * h, "regional air in\n(background B)", ha="left", va="bottom",
            bbox=dict(boxstyle="round,pad=0.25", fc=SKY, ec="none"), **_lab)
    ax.annotate("", xy=(1.0 * w, 0.40 * h), xytext=(0.83 * w, 0.40 * h),
                arrowprops=dict(arrowstyle="-|>", color=RED, lw=3, mutation_scale=18), zorder=6)
    ax.text(0.99 * w, 0.36 * h, "ventilated\nair out", ha="right", va="bottom",
            bbox=dict(boxstyle="round,pad=0.25", fc=RED, ec="none"), **_lab)
    for xx in (0.30, 0.42, 0.55):
        ax.annotate("", xy=(xx * w, 0.47 * h), xytext=(xx * w, 0.58 * h),
                    arrowprops=dict(arrowstyle="-|>", color=AMBER, lw=2.6, mutation_scale=15), zorder=6)
    ax.text(0.425 * w, 0.62 * h, "local emissions: traffic, cooking, burning", ha="center", va="top",
            bbox=dict(boxstyle="round,pad=0.25", fc=AMBER, ec="none"), **_lab)
    ax.annotate("ridges enclose the floor", xy=(0.86 * w, 0.32 * h), xytext=(0.66 * w, 0.26 * h),
                arrowprops=dict(arrowstyle="-|>", color="white", lw=1.6), ha="center", va="center",
                bbox=dict(boxstyle="round,pad=0.25", fc=SLATE, ec="none"), **_lab)
    save(fig, "figsysA")


def figsysB():
    """The regional box seen from space: haze over the Indo-Gangetic Plain and the Bay of Bengal (NASA, public domain)."""
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    img = Image.open(WEB / "nasa_haze_bay_of_bengal_2011.jpg").convert("RGB")
    img.thumbnail((2200, 2200))
    im = np.asarray(img); h, w = im.shape[:2]
    fig = plt.figure(figsize=(W1, W1 * h / w)); ax = fig.add_axes([0, 0, 1, 1]); ax.imshow(im); ax.axis("off")
    _lab = dict(fontsize=8.5, color="white", fontweight="bold", zorder=6)
    ax.text(0.20 * w, 0.42 * h, "haze over the\nIndo-Gangetic Plain", ha="center", va="center",
            bbox=dict(boxstyle="round,pad=0.3", fc=AMBER, ec="none", alpha=0.95), **_lab)
    ax.annotate("", xy=(0.66 * w, 0.84 * h), xytext=(0.47 * w, 0.30 * h),
                arrowprops=dict(arrowstyle="-|>", color="white", lw=3.2, mutation_scale=22,
                                connectionstyle="arc3,rad=0.25"), zorder=6)
    ax.text(0.77 * w, 0.93 * h, "carried south over the Bay of Bengal;\nSri Lanka lies about 1,500 km beyond the lower edge",
            ha="center", va="center", bbox=dict(boxstyle="round,pad=0.3", fc=SKY, ec="none", alpha=0.95), **_lab)
    ax.text(0.83 * w, 0.06 * h, "Himalaya", ha="center", va="center", bbox=dict(boxstyle="round,pad=0.25", fc=SLATE, ec="none"),
            **_lab)
    save(fig, "figsysB")


def figsysC():
    """Stocks, flows and forcings of the Kandy basin box."""
    fig, ax = _canvas(W1, 3.9)
    _rbox(ax, 0.30, 0.22, 0.40, 0.44, TEAL + "22", TEAL, lw=2.0)
    ax.text(0.50, 0.53, "STOCK", ha="center", fontsize=11, fontweight="bold", color=TEAL)
    ax.text(0.50, 0.44, "PM$_{2.5}$ mass in the basin air", ha="center", fontsize=9.5)
    ax.text(0.50, 0.35, r"$M = C\,V$,   $V = L\,W\,H$", ha="center", fontsize=10)
    ax.text(0.50, 0.27, "intensive $C$ (µg m$^{-3}$) × volume", ha="center", fontsize=8.5, color=SLATE)
    # inflows
    _arr(ax, (0.03, 0.47), (0.29, 0.47), SKY, lw=3)
    ax.text(0.03, 0.51, "regional air in\n$u\\,H\\,W\\,C_{\\rm in}$", fontsize=9, color=SKY, va="bottom", fontweight="bold")
    _arr(ax, (0.50, 0.04), (0.50, 0.21), AMBER, lw=3)
    ax.text(0.485, 0.07, "local emission $E$\ntraffic · cooking\n· burning", fontsize=9, color=AMBER, fontweight="bold", ha="right")
    # outflows
    _arr(ax, (0.71, 0.47), (0.97, 0.47), RED, lw=3)
    ax.text(0.97, 0.51, "ventilation out\n$u\\,H\\,W\\,C$", fontsize=9, color=RED, va="bottom", ha="right", fontweight="bold")
    _arr(ax, (0.32, 0.21), (0.21, 0.06), GREEN, lw=2.4)
    ax.text(0.02, 0.12, "dry deposition\n$v_d\\,C$ per area", fontsize=9, color=GREEN, fontweight="bold")
    _arr(ax, (0.66, 0.21), (0.76, 0.06), SKY, lw=2.4, ls="--")
    ax.text(0.78, 0.07, "rain washout", fontsize=9, color=SKY, fontweight="bold")
    # forcings
    for i, (t, c) in enumerate((("sun → mixing height $H$", AMBER), ("weather → wind $u$", SLATE), ("calendar → traffic, monsoon", GREEN))):
        x0 = 0.05 + 0.31 * i
        _rbox(ax, x0, 0.82, 0.28, 0.12, "white", c, lw=1.2, r=0.02)
        ax.text(x0 + 0.14, 0.88, t, ha="center", va="center", fontsize=8.8, color=c, fontweight="bold")
        _arr(ax, (x0 + 0.14, 0.81), (0.32 + 0.18 * i, 0.67), c, lw=1.2, ms=10, ls=":")
    ax.text(0.5, 0.975, "FORCINGS (outside the system)", ha="center", va="center", fontsize=8.5, color=SLATE)
    save(fig, "figsysC")


def figsysD():
    """A small fixed box for the continuity equation: flux in, flux out, production inside."""
    fig, ax = _canvas(W1, 3.0)
    d = (0.07, 0.10)                                         # oblique depth offset
    x0, y0, a, b = 0.36, 0.20, 0.28, 0.50
    front = [(x0, y0), (x0 + a, y0), (x0 + a, y0 + b), (x0, y0 + b)]
    back = [(x + d[0], y + d[1]) for x, y in front]
    from matplotlib.patches import Polygon
    ax.add_patch(Polygon(back, closed=True, fc=TEAL + "10", ec=TEAL, lw=1.0, ls="--"))
    for (p, q) in zip(front, back):
        ax.plot([p[0], q[0]], [p[1], q[1]], color=TEAL, lw=1.0)
    ax.add_patch(Polygon(front, closed=True, fc=TEAL + "22", ec=TEAL, lw=1.8))
    ax.text(x0 + a / 2 - 0.03, y0 + b / 2 + 0.06, r"$C(x,y,z,t)$", ha="center", fontsize=11, zorder=5,
            bbox=dict(fc="white", ec="none", alpha=0.85, pad=1.5))
    ax.text(x0 + a / 2 - 0.03, y0 + b / 2 - 0.08, r"source $S$ inside", ha="center", fontsize=9.5, color=AMBER, fontweight="bold", zorder=5,
            bbox=dict(fc="white", ec="none", alpha=0.85, pad=1.5))
    _arr(ax, (0.06, y0 + b / 2), (x0 - 0.01, y0 + b / 2), SKY, lw=3)
    ax.text(0.06, y0 + b / 2 + 0.05, r"in: $F_x(x)\,\Delta y\,\Delta z$", fontsize=10, color=SKY)
    _arr(ax, (x0 + a + d[0] + 0.01, y0 + b / 2), (0.98, y0 + b / 2), RED, lw=3)
    ax.text(0.735, y0 + b / 2 + 0.05, r"out: $F_x(x+\Delta x)\,\Delta y\,\Delta z$", fontsize=10, color=RED)
    ax.annotate("", xy=(x0 + a, y0 - 0.06), xytext=(x0, y0 - 0.06), arrowprops=dict(arrowstyle="<->", color=SLATE, lw=1))
    ax.text(x0 + a / 2, y0 - 0.12, r"$\Delta x$", ha="center", fontsize=10, color=SLATE)
    ax.text(0.5, 0.95, r"net gain $=-\dfrac{\partial F_x}{\partial x}\,\Delta x\,\Delta y\,\Delta z$  (+ the $y$ and $z$ faces) $+\,S\,\Delta V$",
            ha="center", va="center", fontsize=10.5, color=SLATE)
    save(fig, "figsysD")


def figsysE():
    """Two boxes in series: the regional air mass feeding the Kandy basin."""
    fig, ax = _canvas(W1, 2.9)
    _rbox(ax, 0.03, 0.14, 0.46, 0.70, AMBG, AMBER, lw=2.0)
    ax.text(0.26, 0.75, "REGIONAL BOX", ha="center", fontsize=11, fontweight="bold", color=AMBER)
    ax.text(0.26, 0.64, "South Asian air mass", ha="center", fontsize=9.5)
    ax.text(0.26, 0.52, r"$\dfrac{dR}{dt}=s_R-\dfrac{R}{\tau_R}$", ha="center", fontsize=11)
    ax.text(0.26, 0.36, r"$\tau_R\approx$ days (rain, deposition)", ha="center", fontsize=9.5, color=AMBER)
    ax.text(0.26, 0.24, "sources spread over 10$^6$ km$^2$", ha="center", fontsize=8.5, color=SLATE)
    _rbox(ax, 0.62, 0.30, 0.34, 0.42, TEAL + "22", TEAL, lw=2.0)
    ax.text(0.79, 0.64, "KANDY BOX", ha="center", fontsize=11, fontweight="bold", color=TEAL)
    ax.text(0.79, 0.50, r"$\dfrac{dC}{dt}=s_c+\dfrac{R-C}{\tau_f}$", ha="center", fontsize=11)
    ax.text(0.79, 0.36, r"$\tau_f\approx$ 2–3 h (wind)", ha="center", fontsize=9.5, color=TEAL)
    _arr(ax, (0.50, 0.52), (0.61, 0.52), SKY, lw=3.2)
    ax.text(0.555, 0.57, r"$R$", ha="center", fontsize=11, color=SKY, fontweight="bold")
    _arr(ax, (0.79, 0.08), (0.79, 0.29), AMBER, lw=2.4)
    ax.text(0.82, 0.10, r"local $s_c$", fontsize=9.5, color=AMBER)
    ax.text(0.79, 0.88, r"steady state:  $C = R + s_c\,\tau_f$   →   background + local increment",
            ha="center", va="center", fontsize=9.5, color=SLATE, fontweight="bold")
    save(fig, "figsysE")


def figsysF():
    """The aerosol--boundary-layer feedback loop."""
    fig, ax = _canvas(W1 * 0.86, 3.4)
    nodes = [("more PM$_{2.5}$\nin the air", 0.50, 0.86, RED), ("less sunlight\nreaches the ground", 0.83, 0.50, AMBER),
             ("weaker surface heating\nand turbulence", 0.50, 0.14, SLATE), ("shallower\nmixed layer $H$", 0.17, 0.50, SKY)]
    for t, x, y, c in nodes:
        _rbox(ax, x - 0.15, y - 0.085, 0.30, 0.17, "white", c, lw=1.8, r=0.03, z=2)
        ax.text(x, y, t, ha="center", va="center", fontsize=9.5, color=c, fontweight="bold", zorder=3)
    pts = [(0.62, 0.79), (0.83, 0.585), (0.83, 0.415), (0.62, 0.21), (0.38, 0.21), (0.17, 0.415), (0.17, 0.585), (0.38, 0.79)]
    for i in range(0, 8, 2):
        _arr(ax, pts[i], pts[i + 1], RED, lw=2.2, rad=-0.3)
        mx, my = (pts[i][0] + pts[i + 1][0]) / 2, (pts[i][1] + pts[i + 1][1]) / 2
        ax.text(mx + (0.05 if mx > 0.5 else -0.05), my + (0.05 if my > 0.5 else -0.05), "+", fontsize=15, color=RED,
                ha="center", va="center", fontweight="bold")
    ax.text(0.50, 0.50, "positive\nfeedback\n$\\Delta x=\\dfrac{\\Delta x_0}{1-g}$", ha="center", va="center", fontsize=10, color=RED)
    save(fig, "figsysF")


def figsysG():
    """The ladder of time scales, with the clocks measured at Kandy."""
    fig, ax = plt.subplots(figsize=(W1, 2.9))
    sec = dict(s=1, min=60, h=3600, d=86400, yr=3.156e7)
    bands = [("turbulent eddies,\nsingle plumes", 1, 600, SLATE), ("basin\nflushing", 1.8 * 3600, 3.2 * 3600, AMBER),
             ("daily\ncycle", 20 * 3600, 28 * 3600, RED), ("weather regimes,\nparticle lifetime", 2 * 86400, 7 * 86400, SKY),
             ("monsoons", 60 * 86400, 180 * 86400, GREEN), ("economy,\nENSO, policy", 3.156e7, 3.156e8, TEAL)]
    for i, (t, a, b, c) in enumerate(bands):
        y = 0.25 + (i % 2) * 0.35
        ax.add_patch(FancyBboxPatch((a, y), b - a, 0.22, boxstyle="round,pad=0,rounding_size=0.02", fc=c, ec="none",
                                    alpha=0.85, mutation_aspect=0.02))
        ax.text(np.sqrt(a * b), y + 0.26, t, ha="center", va="bottom", fontsize=8.3, color=c, fontweight="bold")
    for lab, v in (("1 s", 1), ("1 min", 60), ("1 h", 3600), ("1 day", 86400), ("1 month", 2.6e6), ("1 yr", 3.156e7),
                   ("10 yr", 3.156e8)):
        ax.axvline(v, color=GREY, lw=0.5, ls=":", zorder=0)
    ax.set_xscale("log"); ax.set_xlim(0.5, 6e8); ax.set_ylim(0, 1.2)
    ax.set_xticks([1, 60, 3600, 86400, 2.6e6, 3.156e7, 3.156e8])
    ax.set_xticklabels(["1 s", "1 min", "1 h", "1 day", "1 month", "1 yr", "10 yr"])
    ax.set_yticks([]); ax.spines["left"].set_visible(False)
    ax.set_title("Clocks of the Kandy air, from seconds to decades")
    fig.tight_layout(); save(fig, "figsysG")


# ── Part: Atmospheric chemistry (2026-10-26) ─────────────────────────────────────────────────────
VIOLET = "#6B4C9A"


def _chem():
    if "chem" not in _cache:
        _cache["chem"] = json.load(open(DEC / "chem_part_2026_10_26.json", encoding="utf-8"))
    return _cache["chem"]


def figchm1():
    """Diurnal shapes of the CEA gases and PM2.5 (set 1, 2019 -> mid-2021), each divided by its own mean."""
    d = _chem()["diurnal"]; h = np.arange(24)
    fig, ax = plt.subplots(1, 2, figsize=(W2, 2.9), sharey=True)
    for a in ax:
        for x0, x1 in ((6, 9), (16, 20)):
            a.axvspan(x0, x1, color=AMBG, zorder=0)
        a.axhline(1, color=GREY, lw=0.6, ls=":")
        a.set_xticks(range(0, 25, 3)); a.set_xlim(0, 23); a.set_xlabel("hour of day (local time)")
    ax[0].plot(h, d["o3"]["shape"], color=SKY, lw=2.0, label="O$_3$")
    ax[0].plot(h, d["no2"]["shape"], color=RED, lw=2.0, label="NO$_2$")
    ax[0].plot(h, d["ox"]["shape"], color=VIOLET, lw=2.4, ls="--", label="O$_x$ = O$_3$ + NO$_2$")
    ax[0].set_ylabel("value ÷ its own daily mean")
    ax[0].set_title("Oxidants: titration and odd oxygen")
    ax[0].legend(loc="upper left", fontsize=8)
    ax[1].plot(h, d["pm2_5"]["shape"], color=TEAL, lw=2.0, label="PM$_{2.5}$")
    ax[1].plot(h, d["co"]["shape"], color=SLATE, lw=2.0, label="CO")
    ax[1].plot(h, d["so2"]["shape"], color=AMBER, lw=2.0, label="SO$_2$")
    ax[1].set_title("Combustion tracers and PM$_{2.5}$")
    ax[1].legend(loc="upper left", fontsize=8)
    ax[1].text(7.5, 0.35, "rush hours", ha="center", fontsize=8, color=AMBER)
    ax[1].text(18, 0.35, "rush hours", ha="center", fontsize=8, color=AMBER)
    ax[0].annotate("04 h spike: suspected\ncalibration cycle", xy=(4, d["o3"]["shape"][4]), xytext=(9.6, 0.42),
                   fontsize=7.6, color=SLATE, arrowprops=dict(arrowstyle="-|>", color=SLATE, lw=0.9))
    ax[0].set_ylim(0.3, 1.9)
    fig.tight_layout(); save(fig, "figchm1")


def figchm2():
    """The NO-NO2-O3 null cycle and the peroxy-radical bypass that lets ozone accumulate."""
    fig, ax = _canvas(W1, 3.9)
    nodes = {"NO2": (0.20, 0.50, RED), "NO": (0.80, 0.50, SKY), "O3": (0.50, 0.22, VIOLET)}
    for k, (x, y, c) in nodes.items():
        _rbox(ax, x - 0.085, y - 0.065, 0.17, 0.13, "white", c, lw=2.2, r=0.04, z=2)
        lab = {"NO2": "NO$_2$", "NO": "NO", "O3": "O$_3$"}[k]
        ax.text(x, y, lab, ha="center", va="center", fontsize=15, color=c, fontweight="bold", zorder=3)
    _arr(ax, (0.29, 0.50), (0.71, 0.50), RED, lw=2.4)
    ax.text(0.50, 0.535, r"$h\nu$ ($\lambda<400$ nm), $J\approx8\times10^{-3}$ s$^{-1}$", ha="center", fontsize=9, color=RED)
    _arr(ax, (0.33, 0.43), (0.42, 0.29), VIOLET, lw=1.8)
    ax.text(0.27, 0.34, "O + O$_2$ + M → O$_3$", ha="right", fontsize=9, color=VIOLET)
    _arr(ax, (0.59, 0.24), (0.76, 0.43), SLATE, lw=1.8, rad=0.25)
    ax.text(0.73, 0.25, "NO + O$_3$ → NO$_2$ + O$_2$\n(uses up the ozone)", ha="left", fontsize=9, color=SLATE)
    _arr(ax, (0.80, 0.575), (0.20, 0.575), GREEN, lw=3.2, rad=0.42)
    _rbox(ax, 0.08, 0.86, 0.84, 0.11, GRNBG, GREEN, lw=1.4, r=0.03, z=2)
    ax.text(0.50, 0.915, "HO$_2$ + NO → OH + NO$_2$        RO$_2$ + NO → RO + NO$_2$", ha="center", va="center",
            fontsize=9.5, color=GREEN, fontweight="bold", zorder=3)
    ax.text(0.50, 0.79, "peroxy radicals from VOC and CO oxidation turn NO into NO$_2$ without using ozone",
            ha="center", fontsize=8.8, color=GREEN)
    ax.text(0.50, 0.035, "lower loop alone: ozone made = ozone used (the photostationary state)   ·   "
            "green bypass: each pass leaves one extra O$_3$", ha="center", fontsize=8.4, color=SLATE)
    save(fig, "figchm2")


def _po3_grid(nox_ppb, R, n_air, r_no):
    """Steady-state P(O3) (ppb/h) of a lumped radical budget (Kleinman 1994; Sillman 1999):
    Q = k_on [OH][NO2] + 2 k_hh [HO2]^2 and R [OH] = k_hn [HO2][NO] + 2 k_hh [HO2]^2; P(O3) = k_hn [HO2][NO]."""
    Q, k_hn, k_on, k_hh = 4.7e6, 8.5e-12, 1.1e-11, 3.0e-12
    nox = nox_ppb * 1e-9 * n_air
    no2 = nox / (1 + r_no); no = nox - no2
    a2 = 2 * k_hh * (k_on * no2 / R + 1); a1 = k_on * no2 * k_hn * no / R
    h = (-a1 + np.sqrt(a1 ** 2 + 4 * a2 * Q)) / (2 * a2)
    return k_hn * h * no / n_air * 1e9 * 3600


def figchm3():
    """Ozone production isopleths from the lumped radical budget, with the ridge separating the two regimes."""
    c = _chem(); n = c["air"]["n_air_cm3"]; r = c["pss"]["no_over_no2"]
    nox = np.logspace(-1, 2, 300); R = np.logspace(-0.5, 1.8, 300)
    X, Y = np.meshgrid(nox, R)
    P = _po3_grid(X, Y, n, r)
    fig, ax = plt.subplots(figsize=(W1 * 0.82, 3.6))
    lv = [0.5, 1, 2, 4, 8, 12, 16, 24]
    cf = ax.contourf(X, Y, P, levels=[0] + lv + [P.max()], cmap="YlOrRd", alpha=0.9)
    cs = ax.contour(X, Y, P, levels=lv, colors="k", linewidths=0.6)
    ax.clabel(cs, fmt="%g", fontsize=7.5)
    ridge = nox[np.argmax(P, axis=1)]
    ax.plot(ridge, R, color=TEAL, lw=2.2, ls="--")
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlabel("NO$_x$ (ppb)"); ax.set_ylabel("VOC + CO reactivity with OH (s$^{-1}$)")
    ax.text(0.15, 25, "NO$_x$-limited:\nmore NO$_x$ → more O$_3$", fontsize=8.5, color=SLATE, fontweight="bold")
    ax.text(7, 0.45, "VOC-limited:\nmore NO$_x$ → less O$_3$", fontsize=8.5, color=SLATE, fontweight="bold")
    ax.text(ridge[220] * 1.15, R[220], "ridge", color=TEAL, fontsize=9, fontweight="bold")
    cb = fig.colorbar(cf, ax=ax, pad=0.02, ticks=[0] + lv); cb.set_label("ozone production P(O$_3$) (ppb h$^{-1}$)")
    cb.ax.set_yticklabels([f"{x:g}" for x in [0] + lv])
    ax.set_title("Ozone production computed from the radical budget")
    fig.tight_layout(); save(fig, "figchm3")


def figchm4():
    """Ammonium nitrate dissociation constant against temperature (Mozurkewich 1993), with Kandy's daily range."""
    c = _chem(); nt = c["nitrate"]; p = c["air"]["p_hpa"] / 1000
    t = np.linspace(-5, 35, 200)
    kp = np.exp(118.87 - 24084.0 / (t + 273.15) - 6.025 * np.log(t + 273.15)) / p ** 2
    fig, ax = plt.subplots(figsize=(W1 * 0.82, 3.1))
    ax.axvspan(nt["coolest"]["t_c"], nt["warmest"]["t_c"], color=AMBG, zorder=0)
    ax.semilogy(t, kp, color=TEAL, lw=2.2)
    ax.fill_between(t, 1e-4, kp, color=GRNBG, zorder=0.5)
    ax.text(0, 0.002, "particle side: NH$_4$NO$_3$(s) is stable\nwhen [NH$_3$][HNO$_3$] > $K_p$", fontsize=8.5, color=GREEN)
    ax.text(-4, 350, "gas side: the salt evaporates", fontsize=8.5, color=RED)
    for k, col in (("coolest", SKY), ("warmest", RED)):
        ax.plot(nt[k]["t_c"], nt[k]["kp_ppb2"], "o", color=col, ms=7, zorder=4)
    ax.annotate(f"Kandy, {nt['coolest']['t_c']:.0f}–{nt['warmest']['t_c']:.0f} °C:\n$K_p$ rises {nt['ratio_warm_cool']:.1f}× from dawn to noon",
                xy=(nt["warmest"]["t_c"], nt["warmest"]["kp_ppb2"]), xytext=(1, 12), fontsize=8.5, color=AMBER,
                arrowprops=dict(arrowstyle="-|>", color=AMBER, lw=1.2))
    ax.plot(10, nt["t10"]["kp_ppb2"], "s", color=SLATE, ms=6)
    ax.text(11, nt["t10"]["kp_ppb2"] * 0.45, "a 10 °C winter night", fontsize=8, color=SLATE)
    ax.set_ylim(1e-3, 1e3); ax.set_xlim(-5, 35)
    ax.set_xlabel("temperature (°C)"); ax.set_ylabel("$K_p$ (ppb$^2$, at Kandy's pressure)")
    ax.set_title("Ammonium nitrate: a salt that evaporates when warm")
    fig.tight_layout(); save(fig, "figchm4")


def figchm5():
    """Absorptive partitioning: particle fraction 1/(1 + C*/C_OA) for three organic aerosol loadings."""
    cs = np.logspace(-3, 4, 300)
    fig, ax = plt.subplots(figsize=(W1 * 0.82, 2.9))
    for coa, col in ((1, SKY), (5, TEAL), (20, RED)):
        ax.semilogx(cs, 1 / (1 + cs / coa), color=col, lw=2.1, label=f"$C_{{OA}}$ = {coa} {UG}")
        ax.plot(coa, 0.5, "o", color=col, ms=5)
    ax.axhline(0.5, color=GREY, lw=0.6, ls=":")
    for x0, x1, lab, col in ((1e-3, 1e-1, "LVOC", GREEN), (1e-1, 1e2, "SVOC", AMBER), (1e2, 1e4, "IVOC", RED)):
        ax.axvspan(x0, x1, ymin=0.93, ymax=1.0, color=col, alpha=0.35)
        ax.text(np.sqrt(x0 * x1), 1.03, lab, ha="center", fontsize=8, color=col, fontweight="bold")
    ax.set_ylim(0, 1.1); ax.set_xlabel(f"saturation concentration $C^*$ ({UG})"); ax.set_ylabel("fraction in the particle")
    ax.legend(loc="lower left", fontsize=8)
    ax.set_title("Where an organic vapour ends up")
    fig.tight_layout(); save(fig, "figchm5")


def figchm6():
    """Pathways that give PM2.5 its mass: primary emissions and the three secondary routes."""
    fig, ax = _canvas(W1, 3.9)
    ax.text(0.17, 0.95, "EMITTED GASES", ha="center", fontsize=9.5, fontweight="bold", color=SLATE)
    ax.text(0.50, 0.95, "OXIDISED BY OH, O$_3$, NO$_3$", ha="center", fontsize=9.5, fontweight="bold", color=SLATE)
    ax.text(0.84, 0.95, "IN THE PARTICLE", ha="center", fontsize=9.5, fontweight="bold", color=SLATE)
    rows = [(0.78, "SO$_2$\n(coal, oil, ships)", "H$_2$SO$_4$\n(weeks in clear air;\nfar faster in cloud)", "sulphate\n(NH$_4$)$_2$SO$_4$", AMBER, AMBG),
            (0.56, "NO$_x$\n(traffic, power)", "HNO$_3$\n(about a day)", "nitrate NH$_4$NO$_3$\n(only when cool)", RED, REDBG),
            (0.34, "VOCs\n(traffic, plants, burning)", "oxidised organics\n(several generations)", "secondary\norganic aerosol", GREEN, GRNBG)]
    for y, a, b, cc, col, bg in rows:
        for x, t in ((0.04, a), (0.37, b), (0.71, cc)):
            _rbox(ax, x, y - 0.075, 0.26, 0.15, bg, col, lw=1.5, r=0.025, z=2)
            ax.text(x + 0.13, y, t, ha="center", va="center", fontsize=8.6, color=col, fontweight="bold", zorder=3)
        _arr(ax, (0.305, y), (0.365, y), col, lw=2.2)
        _arr(ax, (0.635, y), (0.705, y), col, lw=2.2)
    _rbox(ax, 0.04, 0.035, 0.26, 0.15, SLBG, SLATE, lw=1.5, r=0.025, z=2)
    ax.text(0.17, 0.11, "soot, dust, sea salt,\nprimary organics", ha="center", va="center", fontsize=8.6, color=SLATE,
            fontweight="bold", zorder=3)
    _arr(ax, (0.305, 0.11), (0.705, 0.11), SLATE, lw=2.2)
    ax.text(0.505, 0.135, "emitted directly as particles (primary)", ha="center", fontsize=8.4, color=SLATE)
    _rbox(ax, 0.71, 0.035, 0.26, 0.15, SLBG, SLATE, lw=1.5, r=0.025, z=2)
    ax.text(0.84, 0.11, "primary PM$_{2.5}$", ha="center", va="center", fontsize=8.6, color=SLATE, fontweight="bold", zorder=3)
    ax.text(0.665, 0.70, "NH$_3$\nneutralises", fontsize=7.8, color=AMBER, ha="center")
    save(fig, "figchm6")


def figchm7():
    """What Kandy's PM2.5 is made of: the Katugastota PMF shares and the secondary fraction by air-mass origin."""
    cl = _claims(); v = lambda k: float(cl[k]["value"])
    fig, ax = plt.subplots(1, 2, figsize=(W2, 2.9), gridspec_kw=dict(width_ratios=[1, 1.25]))
    parts = [("biomass burning", v("chm.pmf.biomass"), AMBER), ("traffic", v("chm.pmf.traffic"), RED),
             ("soil", v("chm.pmf.soil"), "#A07850"), ("sea salt", v("chm.pmf.seasalt"), SKY)]
    rest = 100 - sum(p[1] for p in parts)
    left = 0
    for lab, val, col in parts + [("not attributed by\nthe elements measured", rest, "#D5DAE0")]:
        ax[0].barh(0, val, left=left, color=col, height=0.5)
        left += val
    ax[0].text(28.7 + rest / 2, 0, f"{rest:.0f}% not resolved\nby the elements\nmeasured", ha="center", va="center",
               fontsize=8, color=SLATE)
    ax[0].set_xlim(0, 100); ax[0].set_yticks([]); ax[0].set_xlabel("% of fine mass")
    ax[0].spines["left"].set_visible(False)
    ax[0].legend(handles=[mpl.patches.Patch(color=c, label=f"{l} {x:.1f}%") for l, x, c in parts], loc="upper center",
                 bbox_to_anchor=(0.5, -0.32), ncol=2, fontsize=7.5)
    ax[0].set_title("Sources at Katugastota, 2012–14 (PMF)")
    sec = [("SW\nmonsoon", "SW_marine"), ("Bay of\nBengal", "BoB_marine"), ("local\nrecirc.", "local_recirc"),
           ("peninsular\nIndia", "Penin_India"), ("Indo-\nGangetic", "IGP_E_India")]
    vals = [v(f"chem.sec_frac.{k}") for _, k in sec]
    cols = [SKY, SKY, TEAL, AMBER, RED]
    ax[1].bar(range(5), vals, color=cols, width=0.65)
    for i, x in enumerate(vals):
        ax[1].text(i, x + 0.008, f"{x:.2f}", ha="center", fontsize=8)
    ax[1].set_xticks(range(5)); ax[1].set_xticklabels([s for s, _ in sec], fontsize=7.4)
    ax[1].set_ylim(0.25, 0.48); ax[1].set_ylabel("secondary share of PM$_{2.5}$")
    ax[1].set_title("Secondary share by where the air came from")
    fig.tight_layout(w_pad=2.5); save(fig, "figchm7")


def figchm8():
    """Fraction of O(1D) that makes OH against water vapour, with Kandy and the ENS4222 worked example."""
    c = _chem(); n = c["air"]["n_air_cm3"]
    x = np.linspace(0, 4, 200) / 100
    lh = 2.0e-10 * x * n; ln = 3.1e-11 * 0.781 * n; lo = 4.0e-11 * 0.209 * n
    f = lh / (lh + ln + lo)
    fig, ax = plt.subplots(figsize=(W1 * 0.7, 2.6))
    ax.plot(100 * x, 100 * f, color=TEAL, lw=2.2)
    kx, kf = c["water"]["x_h2o_pct"], 100 * c["water"]["f_oh"]
    ax.plot(kx, kf, "o", color=RED, ms=8, zorder=4)
    ax.annotate(f"Kandy mean air:\n{kx:.1f}% water, {kf:.0f}% → OH", xy=(kx, kf), xytext=(2.65, 5), fontsize=8.5, color=RED,
                arrowprops=dict(arrowstyle="-|>", color=RED, lw=1.1))
    ax.plot(1.5, 8.4, "s", color=SLATE, ms=6)
    ax.text(1.5, 10.6, "ENS4222 example\n(1.5%, 8%)", fontsize=8, color=SLATE, ha="center")
    ax.set_xlabel("water vapour (% of molecules)"); ax.set_ylabel("O($^1$D) that makes OH (%)")
    ax.set_xlim(0, 4); ax.set_ylim(0, 20)
    ax.set_title("Humid air is oxidising air")
    fig.tight_layout(); save(fig, "figchm8")


def figchmA():
    """Two of Kandy's combustion sources: street traffic and the oil lamp (Wikimedia Commons)."""
    from PIL import Image
    im1 = np.asarray(Image.open(WEB / "kandy_downtown_traffic.jpg").convert("RGB"))
    im2 = np.asarray(Image.open(WEB / "oil_lamp_sri_lanka.jpg").convert("RGB"))
    r1, r2 = im1.shape[1] / im1.shape[0], im2.shape[1] / im2.shape[0]
    hgt = W1 / (r1 + r2 + 0.02)
    fig = plt.figure(figsize=(W1, hgt))
    a1 = fig.add_axes([0, 0, r1 * hgt / W1, 1]); a2 = fig.add_axes([1 - r2 * hgt / W1, 0, r2 * hgt / W1, 1])
    for a, im in ((a1, im1), (a2, im2)):
        a.imshow(im); a.axis("off")
    h1, w1 = im1.shape[:2]; h2, w2 = im2.shape[:2]
    lab = dict(fontsize=8.6, color="white", fontweight="bold", va="bottom")
    cl = _claims()
    a1.text(0.03 * w1, 0.96 * h1, f"traffic: NO$_x$, CO, soot, VOCs\n{cl['chm.pmf.traffic']['value']}% of fine mass at Katugastota", **lab,
            bbox=dict(boxstyle="round,pad=0.3", fc=RED, ec="none", alpha=0.92))
    a2.text(0.04 * w2, 0.96 * h2, f"lamps, incense, open burning:\nbiomass smoke, {cl['chm.pmf.biomass']['value']}%", **lab,
            bbox=dict(boxstyle="round,pad=0.3", fc=AMBER, ec="none", alpha=0.92))
    save(fig, "figchmA")


# ── Part: The physical atmosphere (2026-10-26) ───────────────────────────────────────────────────
def _atm():
    if "atm" not in _cache:
        _cache["atm"] = json.load(open(DEC / "atm_part_2026_10_26.json", encoding="utf-8"))
    return _cache["atm"]


MON = ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"]


def figatm1():
    """The sun at Kandy: noon zenith angle through the year, and monthly insolation at the top and at the surface."""
    s = _atm()["sun"]; n = np.arange(1, 366)
    fig, ax = plt.subplots(1, 2, figsize=(W2, 2.9))
    ax[0].plot(n, s["zen_noon_doy"], color=AMBER, lw=2.2)
    for d, lab in zip(s["overhead_doy"], s["overhead_dates"]):
        ax[0].axvline(d, color=RED, lw=0.8, ls="--")
        mm, dd = lab.split("-")
        ax[0].text(d + 4, 26, f"overhead\n{int(dd)} {['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][int(mm)-1]}",
                   fontsize=7.8, color=RED)
    ax[0].set_xticks([15 + 30.4 * i for i in range(12)]); ax[0].set_xticklabels(MON)
    ax[0].set_ylabel("noon zenith angle (°)"); ax[0].set_xlim(1, 365); ax[0].set_ylim(0, 33)
    ax[0].set_title("The noon sun at 7.3° N")
    m = np.arange(1, 13)
    ax[1].bar(m - 0.2, s["toa_monthly"], width=0.4, color=AMBER, alpha=0.85, label="top of atmosphere")
    ax[1].bar(m + 0.2, s["ssr_monthly"], width=0.4, color=TEAL, label="absorbed at the surface (ERA5)")
    ax[1].set_xticks(m); ax[1].set_xticklabels(MON); ax[1].set_ylabel("daily mean (W m$^{-2}$)")
    ax[1].set_ylim(0, 520); ax[1].legend(fontsize=7.6, loc="upper center", ncol=1)
    ax[1].set_title("Sunlight arriving and absorbed")
    fig.tight_layout(); save(fig, "figatm1")


def figatm2():
    """Planck spectra of the Sun and of Kandy's surface, each scaled to its own peak, with the Wien wavelengths."""
    a = _atm(); Tk = a["hydro"]["t_mean"] + 273.15
    lam = np.logspace(-1, 2, 600) * 1e-6
    h, c, k = 6.626e-34, 2.998e8, 1.381e-23
    B = lambda T: 2 * h * c ** 2 / lam ** 5 / (np.exp(h * c / (lam * k * T)) - 1)
    bs, be = B(5772), B(Tk)
    fig, ax = plt.subplots(figsize=(W1 * 0.86, 2.7))
    ax.fill_between(lam * 1e6, bs / bs.max(), color=AMBER, alpha=0.35); ax.plot(lam * 1e6, bs / bs.max(), color=AMBER, lw=2)
    ax.fill_between(lam * 1e6, be / be.max(), color=RED, alpha=0.25); ax.plot(lam * 1e6, be / be.max(), color=RED, lw=2)
    ax.axvspan(0.38, 0.75, color="#cfe3f5", alpha=0.6, zorder=0)
    ax.text(0.52, 1.07, "visible", ha="center", fontsize=8, color=SKY)
    ax.text(0.105, 0.82, f"Sun, 5772 K\npeak {a['emit']['wien_sun_um']:.2f} µm", fontsize=8.5, color=AMBER,
            ha="left")
    ax.text(a["emit"]["wien_kandy_um"] * 2.0, 0.78, f"Kandy surface, {Tk - 273.15:.1f} °C\npeak {a['emit']['wien_kandy_um']:.1f} µm",
            fontsize=8.5, color=RED)
    ax.axvline(4, color=GREY, lw=0.8, ls=":"); ax.text(4.2, 1.06, "4 µm: shortwave | longwave", fontsize=7.8, color=SLATE)
    ax.set_xscale("log"); ax.set_xlim(0.1, 100); ax.set_ylim(0, 1.15)
    ax.set_xlabel("wavelength (µm)"); ax.set_ylabel("emission ÷ its own peak")
    ax.set_title("Two blackbodies: the Sun and the ground")
    fig.tight_layout(); save(fig, "figatm2")


def figatm3():
    """Surface energy balance by day and by night."""
    fig, ax = _canvas(W1, 3.3)
    for x0, title, night in ((0.0, "DAY", False), (0.5, "NIGHT", True)):
        _rbox(ax, x0 + 0.02, 0.06, 0.46, 0.18, "#B5D6A7" if not night else "#8FB08A", GREEN, lw=1.2, r=0.02)
        ax.text(x0 + 0.25, 0.15, "ground", ha="center", va="center", fontsize=9, color=GREEN, fontweight="bold")
        ax.text(x0 + 0.25, 0.93, title, ha="center", fontsize=11, fontweight="bold", color=AMBER if not night else SLATE)
        if not night:
            _arr(ax, (x0 + 0.08, 0.86), (x0 + 0.08, 0.26), AMBER, lw=4.5)
            ax.text(x0 + 0.10, 0.70, "sunlight\n(shortwave)", fontsize=8, color=AMBER)
        _arr(ax, (x0 + 0.21, 0.26), (x0 + 0.21, 0.74), RED, lw=2.4)
        ax.text(x0 + 0.215, 0.77, "longwave\nout", fontsize=8, color=RED, ha="center")
        _arr(ax, (x0 + 0.29, 0.74), (x0 + 0.29, 0.26), VIOLET, lw=1.8)
        ax.text(x0 + 0.305, 0.77, "longwave\nback", fontsize=8, color=VIOLET, ha="center")
        hw = 2.6 if not night else 1.0
        if not night:
            _arr(ax, (x0 + 0.37, 0.26), (x0 + 0.37, 0.62), AMBER, lw=hw, ls="--")
            ax.text(x0 + 0.38, 0.64, "H\n(warms air)", fontsize=8, color=AMBER, ha="center")
            _arr(ax, (x0 + 0.44, 0.26), (x0 + 0.44, 0.52), SKY, lw=hw, ls="--")
            ax.text(x0 + 0.455, 0.54, "LE\n(evaporation)", fontsize=8, color=SKY, ha="center")
        else:
            _arr(ax, (x0 + 0.40, 0.55), (x0 + 0.40, 0.26), AMBER, lw=1.2, ls="--")
            ax.text(x0 + 0.40, 0.58, "H small,\ntowards ground", fontsize=8, color=AMBER, ha="center")
            ax.text(x0 + 0.25, 0.32, "cooling ground chills the air above → inversion", fontsize=7.8, color=SLATE, ha="center")
    ax.plot([0.5, 0.5], [0.04, 0.98], color=GREY, lw=0.6, ls=":")
    ax.text(0.5, 0.005, "$R_n = H + LE + G$: net radiation is shared between heating the air, evaporating water and heating the ground",
            ha="center", fontsize=8.4, color=SLATE)
    save(fig, "figatm3")


def figatm4():
    """Pressure falls exponentially with height: the hydrostatic profile, with the station and the 925 hPa level."""
    a = _atm()["hydro"]; H = a["scale_height_m"]
    z = np.linspace(0, 3000, 300); p = 1013.25 * np.exp(-z / H)
    fig, ax = plt.subplots(figsize=(W1 * 0.7, 3.0))
    ax.plot(p, z, color=TEAL, lw=2.2)
    ax.plot(a["p_station"], a["z_station_m"], "o", color=RED, ms=8, zorder=4)
    ax.annotate(f"CEA station: {a['p_station']:.1f} hPa\n→ {a['z_station_m']:.0f} m", xy=(a["p_station"], a["z_station_m"]),
                xytext=(965, 1150), fontsize=8.5, color=RED, arrowprops=dict(arrowstyle="-|>", color=RED, lw=1.1))
    ax.axhline(a["z_925_m"], color=AMBER, lw=1.2, ls="--")
    ax.text(705, a["z_925_m"] + 50, ha="right", s= f"925 hPa level ≈ {a['z_925_m']:.0f} m", fontsize=8.5, color=AMBER)
    ax.set_xlim(1030, 700); ax.set_xlabel("pressure (hPa)"); ax.set_ylabel("height above sea level (m)")
    ax.set_title(f"Hydrostatic profile, H = {H / 1000:.2f} km")
    fig.tight_layout(); save(fig, "figatm4")


def figatm5():
    """Clausius-Clapeyron: saturation vapour pressure against temperature, with Kandy's mean daily cycle."""
    m = _atm()["moist"]
    T = np.linspace(10, 35, 200); es = 6.112 * np.exp(17.62 * T / (243.12 + T))
    t, td = np.array(m["t_hourly"]), np.array(m["td_hourly"])
    e = 6.112 * np.exp(17.62 * td / (243.12 + td))
    fig, ax = plt.subplots(1, 2, figsize=(W2, 2.9), gridspec_kw=dict(width_ratios=[1.15, 1]))
    ax[0].plot(T, es, color=SKY, lw=2.2, label="saturation $e_s(T)$")
    ax[0].fill_between(T, es, 45, color=SKYBG, zorder=0)
    sc = ax[0].scatter(t, e, c=np.arange(24), cmap="twilight_shifted", s=26, zorder=4, edgecolor="k", lw=0.3)
    ax[0].plot(np.r_[t, t[0]], np.r_[e, e[0]], color=SLATE, lw=0.8, zorder=3)
    ax[0].text(13, 38, "supersaturated:\nwater condenses", fontsize=8, color=SKY)
    ax[0].set_xlim(10, 35); ax[0].set_ylim(10, 45)
    ax[0].set_xlabel("temperature (°C)"); ax[0].set_ylabel("vapour pressure (hPa)")
    cb = fig.colorbar(sc, ax=ax[0], pad=0.02, ticks=[0, 6, 12, 18, 23]); cb.set_label("hour", fontsize=8)
    ax[0].set_title("Kandy's air hugs saturation at night")
    h = np.arange(24)
    ax[1].plot(h, t, color=RED, lw=2, label="temperature")
    ax[1].plot(h, td, color=SKY, lw=2, label="dew point")
    a2 = ax[1].twinx(); a2.plot(h, m["rh_hourly"], color=TEAL, lw=1.6, ls="--", label="RH")
    a2.set_ylabel("relative humidity (%)", color=TEAL); a2.set_ylim(50, 100); a2.spines["right"].set_visible(True)
    ax[1].set_xlabel("hour (local time)"); ax[1].set_ylabel("°C"); ax[1].set_xticks(range(0, 25, 6))
    hl = ax[1].get_legend_handles_labels(); h2 = a2.get_legend_handles_labels()
    ax[1].legend(hl[0] + h2[0], hl[1] + h2[1], loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=3, fontsize=7.6)
    ax[1].set_title("The daily cycle (ERA5-Land)")
    fig.tight_layout(); save(fig, "figatm5")


def figatm6():
    """Stability: environmental profiles against the dry and moist adiabats, with Kandy's day and night lapse rates."""
    a = _atm(); la = a["lapse"]; T0 = a["hydro"]["t_mean"]
    z = np.linspace(0, 1.0, 50)
    fig, ax = plt.subplots(figsize=(W1 * 0.82, 3.2))
    ax.plot(T0 - la["dry_k_km"] * z, z, color=RED, lw=2, ls="--", label=f"dry adiabat, {la['dry_k_km']:.1f} K/km")
    ax.plot(T0 - la["moist_k_km"] * z, z, color=SKY, lw=2, ls="--", label=f"moist adiabat, {la['moist_k_km']:.1f} K/km")
    ax.plot(T0 + 2 - la["obs_midday"] * z, z, color=AMBER, lw=2.6, label=f"Kandy midday, {la['obs_midday']:.1f} K/km")
    ax.plot(T0 - 3 - la["obs_night"] * z, z, color=VIOLET, lw=2.6, label=f"Kandy night, {la['obs_night']:.1f} K/km")
    ax.fill_betweenx(z, T0 - la["dry_k_km"] * z, T0 - 15, color=REDBG, zorder=0)
    ax.text(T0 - 13.5, 0.07, "steeper than dry:\nabsolutely unstable", fontsize=7.8, color=RED)
    ax.text(T0 - 1.4, 0.9, "warmer aloft:\ninversion", fontsize=7.8, color=VIOLET)
    ax.set_xlim(T0 - 15, T0 + 4); ax.set_ylim(0, 1.0)
    ax.set_xlabel("temperature (°C)"); ax.set_ylabel("height above the ground (km)")
    ax.legend(fontsize=7.4, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=2)
    ax.set_title("Lapse rates: the adiabats and Kandy's air")
    fig.tight_layout(); save(fig, "figatm6")


def figatm7():
    """The daily cycle of the boundary layer (after Stull 1988), drawn on ERA5's median mixing height at Kandy."""
    b = _atm()["blgrowth"]; h = np.arange(24); blh = np.array(b["blh_hourly"])
    fig, ax = plt.subplots(figsize=(W2, 3.0))
    hh = np.r_[h, 24]; bb = np.r_[blh, blh[0]]
    ax.fill_between(hh, 0, bb, where=(hh >= 7) & (hh <= 18), color="#F6D7A7", step=None, label="mixed layer (turbulent)")
    ax.fill_between(hh, 0, bb, where=(hh <= 7) | (hh >= 18), color="#C9D7EA", label="stable layer")
    ax.fill_between(hh, bb, 1150, where=(hh <= 7.5) | (hh >= 17.5), color="#E9E2F2", label="residual layer")
    ax.plot(hh, bb, color=TEAL, lw=2.4, label="ERA5 median mixing height")
    ax.plot(b["hours"], b["h_enc"], color=RED, lw=1.6, ls="--", label="encroachment model (assumed heating)")
    ax.fill_between([0, 24], 1150, 1400, color="#EEF1F5")
    ax.text(12, 1260, "free atmosphere", ha="center", fontsize=8.5, color=SLATE)
    ax.text(12, 450, "convective mixed layer", ha="center", fontsize=9, color=AMBER, fontweight="bold")
    ax.text(21.5, 60, "stable\nlayer", ha="center", fontsize=8, color=SKY)
    ax.annotate("fumigation", xy=(8.2, 380), xytext=(4.6, 480), fontsize=8, color=RED,
                arrowprops=dict(arrowstyle="-|>", color=RED, lw=1))
    ax.set_xlim(0, 24); ax.set_ylim(0, 1400); ax.set_xticks(range(0, 25, 3))
    ax.set_xlabel("hour (local time)"); ax.set_ylabel("height above the ground (m)")
    ax.legend(fontsize=7.4, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=3)
    ax.set_title("A day in the life of Kandy's boundary layer")
    fig.tight_layout(); save(fig, "figatm7")


def figatmA():
    """Morning mist over Kandy: cold, saturated air trapped below a night-time inversion (Wikimedia Commons)."""
    from PIL import Image
    im = np.asarray(Image.open(WEB / "kandy_morning_mist.jpg").convert("RGB")); h, w = im.shape[:2]
    fig = plt.figure(figsize=(W1, W1 * h / w)); ax = fig.add_axes([0, 0, 1, 1]); ax.imshow(im); ax.axis("off")
    lab = dict(fontsize=8.6, color="white", fontweight="bold")
    ax.text(0.03 * w, 0.10 * h, "clear, drier air above: warmer than below (inversion)", **lab, va="top",
            bbox=dict(boxstyle="round,pad=0.3", fc=SKY, ec="none", alpha=0.9))
    ax.annotate("", xy=(0.55 * w, 0.30 * h), xytext=(0.55 * w, 0.13 * h),
                arrowprops=dict(arrowstyle="-|>", color="white", lw=1.8))
    ax.text(0.60 * w, 0.40 * h, "top of the mist = top of the\ncold, saturated layer", **lab, va="center",
            bbox=dict(boxstyle="round,pad=0.3", fc=VIOLET, ec="none", alpha=0.9))
    ax.text(0.03 * w, 0.93 * h, "town on the valley sides, under the cold pool", **lab, va="bottom",
            bbox=dict(boxstyle="round,pad=0.3", fc=SLATE, ec="none", alpha=0.9))
    save(fig, "figatmA")


def figatmB():
    """The monsoons over Sri Lanka's relief: SRTM topography (NASA, public domain) with the two monsoon winds."""
    from PIL import Image
    im = np.asarray(Image.open(WEB / "srilanka_topography_srtm.jpg").convert("RGB")); h, w = im.shape[:2]
    blue = (im[:, :, 2] > 150) & (im[:, :, 0] < 60) & (im[:, :, 1] > 120) & (im[:, :, 1] < 200)
    land = ~blue
    rows = np.flatnonzero(land.mean(axis=1) > 0.002); cols = np.flatnonzero(land.mean(axis=0) > 0.002)
    r0, r1, c0, c1 = rows.min(), rows.max(), cols.min(), cols.max()
    # island extremes: Point Pedro 9.83 N, Dondra Head 5.92 N; west of Kalpitiya/Mannar ~79.65 E, Sangamankanda 81.88 E
    lat2r = lambda la: r0 + (9.83 - la) / (9.83 - 5.92) * (r1 - r0)
    lon2c = lambda lo: c0 + (lo - 79.65) / (81.88 - 79.65) * (c1 - c0)
    fig = plt.figure(figsize=(W1 * 0.62, W1 * 0.62 * h / w)); ax = fig.add_axes([0, 0, 1, 1]); ax.imshow(im); ax.axis("off")
    kx, ky = lon2c(80.635), lat2r(7.29)
    ax.plot(kx, ky, "o", ms=9, mfc=RED, mec="white", mew=1.5)
    ax.text(kx + 0.04 * w, ky - 0.01 * h, "Kandy", color="white", fontsize=9, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.25", fc=RED, ec="none"))
    _a = lambda p, q, c: ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=22, lw=4, color=c))
    _a((0.05 * w, 0.93 * h), (0.30 * w, 0.72 * h), SKY)
    ax.text(0.02 * w, 0.985 * h, "SW monsoon\nMay–Sep", color="white", fontsize=8.5, fontweight="bold", va="bottom",
            bbox=dict(boxstyle="round,pad=0.25", fc=SKY, ec="none"))
    _a((0.97 * w, 0.20 * h), (0.74 * w, 0.40 * h), AMBER)
    ax.text(0.98 * w, 0.17 * h, "NE monsoon\nDec–Feb", color="white", fontsize=8.5, fontweight="bold", ha="right", va="bottom",
            bbox=dict(boxstyle="round,pad=0.25", fc=AMBER, ec="none"))
    ax.text(0.5 * w, 0.015 * h, "central highlands lift the monsoon air: rain on the windward side", color="white", fontsize=7.5,
            ha="center", va="top", bbox=dict(boxstyle="round,pad=0.25", fc=SLATE, ec="none", alpha=0.9))
    save(fig, "figatmB")


# ── Part: Transport and dispersion (2026-10-26) ──────────────────────────────────────────────────
def _trn():
    if "trn" not in _cache:
        _cache["trn"] = json.load(open(DEC / "transport_part_2026_10_26.json", encoding="utf-8"))
    return _cache["trn"]


_URB = {  # McElroy-Pooler urban, the ENS4222 notes Part 7 (same as transport_part_numbers_2026_10_26.py)
    "A-B": (lambda x: 0.32 * x * (1 + 0.0004 * x) ** -0.5, lambda x: 0.24 * x * (1 + 0.001 * x) ** 0.5),
    "C": (lambda x: 0.22 * x * (1 + 0.0004 * x) ** -0.5, lambda x: 0.20 * x),
    "D": (lambda x: 0.16 * x * (1 + 0.0004 * x) ** -0.5, lambda x: 0.14 * x * (1 + 0.0003 * x) ** -0.5),
    "E-F": (lambda x: 0.11 * x * (1 + 0.0004 * x) ** -0.5, lambda x: 0.08 * x * (1 + 0.0015 * x) ** -0.5),
}


def figtrn1():
    """Gaussian plume of a 1 g/s source at 20 m: night plan view, and ground-level centreline by stability class."""
    t = _trn(); ud, un = t["plume"]["A-B"]["u"], t["plume"]["E-F"]["u"]
    fig, ax = plt.subplots(1, 2, figsize=(W2, 2.9), gridspec_kw=dict(width_ratios=[1.15, 1]))
    x = np.linspace(20, 2000, 400); y = np.linspace(-250, 250, 300); X, Y = np.meshgrid(x, y)
    sy, sz = _URB["E-F"][0](X), _URB["E-F"][1](X)
    C = 1 / (np.pi * un * sy * sz) * np.exp(-Y ** 2 / (2 * sy ** 2)) * np.exp(-20 ** 2 / (2 * sz ** 2)) * 1e6
    from matplotlib.colors import LogNorm
    cf = ax[0].contourf(X, Y, np.clip(C, 0.5, None), levels=np.logspace(np.log10(0.5), np.log10(400), 14), norm=LogNorm(),
                        cmap="YlOrRd")
    ax[0].plot(0, 0, marker="^", color=SLATE, ms=8); ax[0].set_xlim(0, 2000)
    cb = fig.colorbar(cf, ax=ax[0], pad=0.02, ticks=[1, 10, 100]); cb.set_label(f"ground level ({UG})", fontsize=8)
    ax[0].set_xlabel("downwind (m)"); ax[0].set_ylabel("crosswind (m)")
    ax[0].set_title("Night (class E–F): ground-level plume")
    xs = np.linspace(10, 3000, 600)
    for cls, col, u, lab in (("A-B", AMBER, ud, "A–B sunny day"), ("C", GREEN, ud, "C"), ("D", SLATE, ud, "D overcast"),
                             ("E-F", VIOLET, un, "E–F clear night")):
        c = 1 / (np.pi * u * _URB[cls][0](xs) * _URB[cls][1](xs)) * np.exp(-20 ** 2 / (2 * _URB[cls][1](xs) ** 2)) * 1e6
        ax[1].plot(xs, c, color=col, lw=2, label=lab)
        i = np.argmax(c); ax[1].plot(xs[i], c[i], "o", color=col, ms=5)
    ax[1].set_yscale("log"); ax[1].set_ylim(0.5, 600); ax[1].set_xlabel("downwind (m)")
    ax[1].set_ylabel(f"centreline, ground ({UG})"); ax[1].legend(fontsize=7.4, loc="upper right")
    ax[1].set_title("Same source, four stability classes")
    fig.tight_layout(); save(fig, "figtrn1")


def figtrn2():
    """Plume shapes and the temperature profiles that make them (after the ENS4222 notes, Part 6)."""
    fig, axs = plt.subplots(2, 3, figsize=(W2, 3.9))
    names = ["Looping", "Coning", "Fanning", "Lofting", "Fumigation", "Trapping"]
    notes = ["unstable", "neutral", "stable (inversion)", "stable below, neutral above", "inversion aloft, unstable below",
             "lid above the stack"]
    x = np.linspace(0.30, 1.0, 120); hs = 0.42
    for k, ax in enumerate(axs.flat):
        ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.set_xticks([]); ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(True); sp.set_color("#C9D1D9")
        ax.set_title(names[k], fontsize=9.5, color=TEAL)
        ax.text(0.5, -0.09, notes[k], transform=ax.transAxes, ha="center", fontsize=7.4, color=SLATE)
        # temperature profile (left strip)
        z = np.linspace(0.05, 0.95, 10)
        ax.plot(0.20 - 0.10 * (z - 0.05), z, color=GREY, lw=1, ls="--")          # dry adiabat
        prof = {0: 0.21 - 0.16 * (z - 0.05), 1: 0.20 - 0.10 * (z - 0.05), 2: 0.10 + 0.08 * (z - 0.05),
                3: np.where(z < hs, 0.10 + 0.08 * (z - 0.05), 0.13 - 0.10 * (z - hs)),
                4: np.where(z < 0.62, 0.20 - 0.10 * (z - 0.05), 0.143 + 0.08 * (z - 0.62)),
                5: np.where(z < 0.58, 0.20 - 0.10 * (z - 0.05), 0.147 + 0.08 * (z - 0.58))}[k]
        ax.plot(prof, z, color=RED, lw=1.6)
        ax.text(0.03, 0.02, "T", fontsize=7, color=RED)
        ax.add_patch(mpl.patches.Rectangle((0.30, 0.0), 0.035, hs, color=SLATE))
        d = (x - 0.33)
        if k == 0:
            cz = hs + 0.18 * np.sin(d * 14) * d / 0.7; w = 0.05 + 0.1 * d
        elif k == 1:
            cz = hs + 0 * d; w = 0.03 + 0.42 * d
        elif k == 2:
            cz = hs + 0 * d; w = 0.025 + 0.02 * d
        if k in (0, 1, 2):
            lo, hi = cz - w, cz + w
        elif k == 3:
            lo, hi = hs + 0 * d, hs + 0.03 + 0.55 * d
        elif k == 4:
            lo, hi = np.maximum(hs - 0.03 - 0.9 * d, 0), np.minimum(hs + 0.03 + 0.4 * d, 0.62)
            ax.axhline(0.62, xmin=0.25, color=VIOLET, lw=1, ls=":")
        else:
            lo, hi = np.maximum(hs - 0.03 - 0.45 * d, 0), np.minimum(hs + 0.03 + 0.45 * d, 0.58)
            ax.axhline(0.58, xmin=0.25, color=VIOLET, lw=1, ls=":")
        ax.fill_between(x, np.clip(lo, 0, 1), np.clip(hi, 0, 1), color="#8C8C8C", alpha=0.55, lw=0)
        ax.plot([0.25, 1], [0, 0], color=GREEN, lw=2)
    fig.tight_layout(h_pad=1.6); save(fig, "figtrn2")


def figtrn3():
    """Flow over a ridge by day and by night: the Froude number decides whether air crosses or pools."""
    t = _trn()["froude"]
    fig, ax = plt.subplots(1, 2, figsize=(W2, 2.6))
    xs = np.linspace(-3, 3, 400); ridge = 0.3 * np.exp(-xs ** 2 / 0.35)
    for a, night in zip(ax, (False, True)):
        a.fill_between(xs, 0, ridge, color="#9DBF8E", zorder=3); a.plot(xs, ridge, color=GREEN, lw=1.2, zorder=4)
        a.set_xlim(-3, 3); a.set_ylim(0, 1.0); a.set_xticks([]); a.set_yticks([])
        for sp in a.spines.values():
            sp.set_visible(False)
        if not night:
            for z0 in (0.08, 0.2, 0.35, 0.5, 0.65, 0.8):
                zz = z0 + 0.3 * np.exp(-xs ** 2 / 0.35) * (1 - z0) ** 1.5
                a.plot(xs, zz, color=AMBER, lw=1.3)
            a.set_title(f"Midday: Fr = {t['fr_mid']:.2f}, air crosses the ridge", fontsize=9.5)
        else:
            a.fill_between(xs, 0, 0.22, where=xs < -0.45, color="#C9D7EA", zorder=2)
            a.fill_between(xs, 0, 0.22, where=xs > 0.45, color="#C9D7EA", zorder=2)
            a.text(-2.1, 0.08, "cold pool", fontsize=8, color=SKY)
            a.text(1.45, 0.08, "cold pool", fontsize=8, color=SKY)
            for z0 in (0.42, 0.55, 0.7, 0.85):
                zz = z0 + 0.06 * np.exp(-xs ** 2 / 0.35)
                a.plot(xs, zz, color=VIOLET, lw=1.3)
            a.plot(xs[xs < -0.6], 0.15 + 0 * xs[xs < -0.6], color=VIOLET, lw=1.0, ls=":")
            a.set_title(f"Night: Fr = {t['fr_night']:.2f}, low air is blocked", fontsize=9.5)
    fig.text(0.5, 0.01, f"Fr = U/(N h) with h = {t['h']:.0f} m; N and U from ERA5 at Kandy", ha="center", fontsize=8, color=SLATE)
    fig.tight_layout(rect=(0, 0.05, 1, 1)); save(fig, "figtrn3")


def figtrn4():
    """Back-trajectories arriving at Kandy at 850 hPa, 2018-2025: 72-h endpoints by sector and two example days."""
    import cartopy.crs as ccrs
    import cartopy.feature as cfeature
    t = _trn()["traj"]
    tr = pd.read_parquet(DEC / "w2" / "d1_trajectories_850.parquet").sample(4000, random_state=1)
    col = {"BoB_marine": SKY, "SW_marine": TEAL, "IGP_E_India": RED, "Penin_India": AMBER, "local_recirc": VIOLET, "other": GREY}
    lab = {"BoB_marine": "Bay of Bengal", "SW_marine": "SW monsoon (sea)", "IGP_E_India": "Indo-Gangetic / E India",
           "Penin_India": "peninsular India", "local_recirc": "local", "other": "other"}
    fig = plt.figure(figsize=(W1, 4.2)); ax = fig.add_axes([0.02, 0.1, 0.96, 0.85], projection=ccrs.PlateCarree())
    ax.set_extent([62, 98, -2, 27], crs=ccrs.PlateCarree())
    ax.add_feature(cfeature.LAND.with_scale("50m"), facecolor="#F1EEE6"); ax.add_feature(cfeature.OCEAN.with_scale("50m"), facecolor="#EAF2F8")
    ax.coastlines("50m", lw=0.6, color=SLATE)
    for s, g in tr.groupby("sector"):
        ax.scatter(g.end_lon, g.end_lat, s=3, color=col[s], alpha=0.35, transform=ccrs.PlateCarree(), label=lab[s])
    for tag, c, ls in (("NE", RED, "-"), ("SW", TEAL, "-")):
        for p in t["examples"][tag]["paths"]:
            p = np.array(p); ax.plot(p[:, 1], p[:, 0], color=c, lw=1.8, ls=ls, transform=ccrs.PlateCarree())
    ax.plot(80.63, 7.29, marker="*", ms=14, mfc="gold", mec="k", transform=ccrs.PlateCarree(), zorder=5)
    ax.text(81.3, 6.6, "Kandy", fontsize=9, fontweight="bold", transform=ccrs.PlateCarree())
    ax.text(88.5, 12.2, f"{t['examples']['NE']['date']}\n(north-east monsoon)", color=RED, fontsize=8.5, fontweight="bold",
            transform=ccrs.PlateCarree(), bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=RED, alpha=0.9))
    ax.text(63, 1.5, f"{t['examples']['SW']['date']} (south-west monsoon)", color=TEAL, fontsize=8.5, fontweight="bold",
            transform=ccrs.PlateCarree(), bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=TEAL, alpha=0.9))
    leg = ax.legend(loc="upper left", fontsize=7.2, markerscale=4, framealpha=0.9, title="72-h origin", title_fontsize=7.5)
    gl = ax.gridlines(draw_labels=True, lw=0.3, color="#BBBBBB"); gl.top_labels = gl.right_labels = False
    gl.xlabel_style = gl.ylabel_style = dict(size=7.5)
    save(fig, "figtrn4")


def figtrn5():
    """Traffic as a line source: increment downwind of an average Kandy road, by day and by night."""
    t = _trn()["line"]; q = t["q_ug_m_s"] * 1e-6
    d = np.linspace(10, 300, 200)
    fig, ax = plt.subplots(figsize=(W1 * 0.75, 2.7))
    for cls, col, u, lab in (("A-B", AMBER, _trn()["plume"]["A-B"]["u"], "sunny day (A–B)"),
                             ("E-F", VIOLET, _trn()["plume"]["E-F"]["u"], "clear night (E–F)")):
        ax.plot(d, np.sqrt(2 / np.pi) * q / (u * _URB[cls][1](d)) * 1e6, color=col, lw=2.2, label=lab)
    ax.set_xlabel("distance downwind of the road (m)"); ax.set_ylabel(f"increment ({UG})")
    ax.legend(fontsize=8)
    ax.set_title(f"An average road: {t['q_ug_m_s']:.1f} µg m$^{{-1}}$ s$^{{-1}}$ (EDGAR ÷ OSM)")
    fig.tight_layout(); save(fig, "figtrn5")


def figtrnA():
    """A polluted layer capped by an inversion, seen from above it (Wikimedia Commons)."""
    from PIL import Image
    im = np.asarray(Image.open(WEB / "inversion_cheshire.jpg").convert("RGB")); h, w = im.shape[:2]
    fig = plt.figure(figsize=(W1 * 0.8, W1 * 0.8 * h / w)); ax = fig.add_axes([0, 0, 1, 1]); ax.imshow(im); ax.axis("off")
    lab = dict(fontsize=8.4, color="white", fontweight="bold")
    ax.annotate("", xy=(0.62 * w, 0.497 * h), xytext=(0.62 * w, 0.30 * h), arrowprops=dict(arrowstyle="-|>", color="white", lw=1.8))
    ax.text(0.43 * w, 0.24 * h, "flat top of the hazy layer = the inversion", **lab,
            bbox=dict(boxstyle="round,pad=0.3", fc=VIOLET, ec="none", alpha=0.9))
    ax.annotate("", xy=(0.25 * w, 0.525 * h), xytext=(0.18 * w, 0.38 * h), arrowprops=dict(arrowstyle="-|>", color="white", lw=1.8))
    ax.text(0.03 * w, 0.36 * h, "polluted air below it, seen edge-on", **lab, va="bottom",
            bbox=dict(boxstyle="round,pad=0.3", fc=AMBER, ec="none", alpha=0.9))
    ax.text(0.03 * w, 0.06 * h, "clean air above", **lab, bbox=dict(boxstyle="round,pad=0.3", fc=SKY, ec="none", alpha=0.9))
    ax.text(0.03 * w, 0.93 * h, "viewer on a hill above the lid", **lab, va="bottom",
            bbox=dict(boxstyle="round,pad=0.3", fc=SLATE, ec="none", alpha=0.9))
    save(fig, "figtrnA")


# ── Part: Aerosol physics (2026-10-26) ───────────────────────────────────────────────────────────
def _aer():
    if "aer" not in _cache:
        _cache["aer"] = json.load(open(DEC / "aerosol_part_2026_10_26.json", encoding="utf-8"))
    return _cache["aer"]


def _lnpdf(d, cmd, sg):
    return np.exp(-(np.log(d / cmd)) ** 2 / (2 * np.log(sg) ** 2)) / (np.sqrt(2 * np.pi) * np.log(sg))


def figaer1():
    """An illustrative three-mode aerosol by number, surface and volume, with the PM2.5 cut."""
    d = np.logspace(-3, 2, 600)
    modes = [(1.2e4, 0.02, 1.7, "nucleation / Aitken"), (_aer()["mode"]["n_cm3"], 0.12, 1.8, "accumulation"),
             (0.05, 3.0, 2.0, "coarse")]
    cols = [VIOLET, TEAL, AMBER]
    fig, ax = plt.subplots(1, 3, figsize=(W2, 2.6), sharex=True)
    for k, (wt, lab) in enumerate(((0, "number  dN/dlog D"), (2, "surface  dS/dlog D"), (3, "volume (mass)  dV/dlog D"))):
        tot = np.zeros_like(d)
        for (n, cmd, sg, nm), c in zip(modes, cols):
            y = n * _lnpdf(d, cmd, sg) * d ** wt * np.log(10)
            tot += y; ax[k].fill_between(d, y, color=c, alpha=0.35, lw=0)
        ax[k].plot(d, tot, color="k", lw=1.4)
        ax[k].axvline(2.5, color=RED, lw=1.1, ls="--")
        ax[k].set_xscale("log"); ax[k].set_yticks([]); ax[k].set_xlim(1e-3, 1e2)
        ax[k].set_title(lab, fontsize=9); ax[k].set_xlabel("diameter (µm)")
        ax[k].set_ylim(0, tot.max() * 1.15)
    ax[0].text(2.8, ax[0].get_ylim()[1] * 0.85, "2.5 µm", color=RED, fontsize=8)
    for (n, cmd, sg, nm), c, yy in zip(modes, cols, (0.92, 0.75, 0.58)):
        ax[2].text(1.2e-3, ax[2].get_ylim()[1] * yy, nm, color=c, fontsize=8, fontweight="bold")
    fig.tight_layout(); save(fig, "figaer1")


def figaer2():
    """Particles and water: kappa-Koehler growth across Kandy's humidity range, and Koehler activation curves."""
    a = _aer(); rh = np.linspace(0.3, 0.985, 300)
    fig, ax = plt.subplots(1, 2, figsize=(W2, 2.9))
    lo, hi = a["water"]["rh_min"], a["water"]["rh_max"]
    ax[0].axvspan(100 * lo, 100 * hi, color=AMBG, zorder=0)
    ax[0].text(100 * lo + 0.5, 3.1, "Kandy, noon → dawn", fontsize=8, color=AMBER)
    for k, c in ((0.1, SKY), (0.3, TEAL), (0.6, RED)):
        ax[0].plot(100 * rh, (1 + k * rh / (1 - rh)) ** (1 / 3), color=c, lw=2, label=f"κ = {k}")
    for v, lab in ((lo, "noon"), (hi, "dawn")):
        g = (1 + 0.3 * v / (1 - v)) ** (1 / 3); ax[0].plot(100 * v, g, "o", color=TEAL, ms=6)
    ax[0].set_xlim(30, 100); ax[0].set_ylim(1, 3.3); ax[0].legend(fontsize=8, loc="upper left")
    ax[0].set_xlabel("relative humidity (%)"); ax[0].set_ylabel("diameter growth factor")
    ax[0].set_title("Hygroscopic growth (κ-Köhler)")
    A = a["water"]["A_nm"] * 1e-3                                                     # um
    for dd, c in ((0.05, VIOLET), (0.1, TEAL)):
        Dw = np.logspace(np.log10(dd * 1.01), np.log10(dd * 40), 400)
        S = (Dw ** 3 - dd ** 3) / (Dw ** 3 - dd ** 3 * (1 - 0.3)) * np.exp(A / Dw)
        ax[1].plot(Dw, 100 * (S - 1), color=c, lw=2, label=f"dry {dd} µm")
        i = np.argmax(S); ax[1].plot(Dw[i], 100 * (S[i] - 1), "o", color=c, ms=5)
    ax[1].axhline(0, color=GREY, lw=0.7, ls=":")
    ax[1].set_xscale("log"); ax[1].set_ylim(-3, 1.0)
    ax[1].set_xlabel("wet diameter (µm)"); ax[1].set_ylabel("supersaturation (%)")
    ax[1].legend(fontsize=8, loc="lower right"); ax[1].set_title("Köhler curves (κ = 0.3)")
    fig.tight_layout(); save(fig, "figaer2")


def figaer3():
    """How particles move: Stokes settling speed and Brownian displacement in one hour, by size, at Kandy."""
    a = _aer()["motion"]; T = 296.6; mu = a["mu"]; lam = a["lam_um"]
    d = np.logspace(-2.3, 1.5, 300)
    kn = 2 * lam / d; cc = 1 + kn * (1.257 + 0.4 * np.exp(-1.1 / kn))
    vs = 1500 * (d * 1e-6) ** 2 * 9.81 * cc / (18 * mu)
    D = 1.380649e-23 * T * cc / (3 * np.pi * mu * d * 1e-6)
    fig, ax = plt.subplots(figsize=(W1 * 0.86, 2.9))
    ax.loglog(d, vs * 3600 * 1000, color=AMBER, lw=2.2, label="settling in 1 h (Stokes)")
    ax.loglog(d, np.sqrt(2 * D * 3600) * 1000, color=VIOLET, lw=2.2, label="Brownian spread in 1 h")
    ax.axvspan(0.1, 1.0, color="#E5F2E7", zorder=0)
    ax.text(0.105, 4e3, "accumulation mode:\nneither process removes it\n→ lives until rain", fontsize=8, color=GREEN)
    ax.axvline(2.5, color=RED, lw=1, ls="--"); ax.text(2.7, 3e-1, "2.5 µm", color=RED, fontsize=8)
    ax.set_xlabel("diameter (µm)"); ax.set_ylabel("distance moved in one hour (mm)")
    ax.legend(fontsize=8, loc="upper left"); ax.set_title("Two ways a particle moves through still air")
    fig.tight_layout(); save(fig, "figaer3")


def figaer4():
    """Mie optics at 550 nm: extinction efficiency and mass extinction efficiency by size, with the accumulation mode."""
    m = _aer()["mie"]; d = np.array(m["d"])
    fig, ax = plt.subplots(1, 2, figsize=(W2, 2.9))
    ax[0].plot(d, m["qext_s"], color=SKY, lw=2, label="scattering")
    ax[0].plot(d, m["qext_bc"], color="k", lw=2, label="black carbon")
    ax[0].axvspan(0.01, 0.06, color="#EEF1F5", zorder=0); ax[0].text(0.012, 3.6, "Rayleigh\n∝ D⁴", fontsize=7.8, color=SLATE)
    ax[0].axvline(0.55, color=GREY, lw=0.8, ls=":"); ax[0].text(0.58, 0.15, "D = λ", fontsize=7.8, color=SLATE)
    ax[0].set_xscale("log"); ax[0].set_xlim(0.01, 20); ax[0].set_ylim(0, 4.6)
    ax[0].set_xlabel("diameter (µm)"); ax[0].set_ylabel("extinction efficiency $Q_{ext}$")
    ax[0].legend(fontsize=7.4, loc="upper right"); ax[0].set_title("Light per unit cross-section")
    ax[1].plot(d, m["mee_s"], color=SKY, lw=2, label="scattering")
    ax[1].plot(d, m["mee_bc"], color="k", lw=2, label="black carbon")
    dd = np.logspace(-2, 1.3, 300); v = _lnpdf(dd, 0.12, 1.8) * dd ** 3; v = v / v.max() * 6
    ax[1].fill_between(dd, v, color=TEAL, alpha=0.2, lw=0)
    ax[1].text(1.6, 7.0, "shaded: mass in an\naccumulation mode\n(CMD 0.12 µm, σ 1.8)", fontsize=7.6, color=TEAL)
    ax[1].set_xscale("log"); ax[1].set_xlim(0.01, 20); ax[1].set_ylim(0, 14)
    ax[1].set_xlabel("diameter (µm)"); ax[1].set_ylabel("mass extinction (m$^2$ g$^{-1}$)")
    ax[1].legend(fontsize=7.4, loc="upper right"); ax[1].set_title("Light per unit mass")
    fig.tight_layout(); save(fig, "figaer4")


def figaerA():
    """Scanning-electron micrographs of airborne particles (Wikimedia Commons)."""
    from PIL import Image
    im = np.asarray(Image.open(WEB / "pm_micrographs_astana.png").convert("RGB")); h, w = im.shape[:2]
    fig = plt.figure(figsize=(W1 * 0.7, W1 * 0.7 * h / w)); ax = fig.add_axes([0, 0, 1, 1]); ax.imshow(im); ax.axis("off")
    save(fig, "figaerA")


# ── Part: Time series (2026-10-26) ───────────────────────────────────────────────────────────────
def _ts():
    if "ts" not in _cache:
        _cache["ts"] = json.load(open(DEC / "ts_part_2026_10_26.json", encoding="utf-8"))
    return _cache["ts"]


def _cea_hourly():
    h = pd.read_csv(KP / "data" / "external" / "cea" / "kandy_aqms_hourly.csv", parse_dates=["t_local"])
    h["t"] = h.t_local.dt.floor("h")
    return h.groupby("t").pm2_5.mean().dropna()


def figts1():
    """Rhythms at the CEA station: three weeks of hourly PM2.5 with its day means, and the variance by time scale."""
    s = _cea_hourly(); v = _ts()["variance"]
    w = s["2020-02-03":"2020-02-23"]
    fig, ax = plt.subplots(1, 2, figsize=(W2, 2.8), gridspec_kw=dict(width_ratios=[2.1, 1]))
    ax[0].plot(w.index, w.values, color=GREY, lw=0.8, label="hourly")
    dm = w.resample("D").mean()
    ax[0].step(dm.index, dm.values, where="post", color=TEAL, lw=2, label="day mean")
    ax[0].axhline(s[s.index.month == 2].mean(), color=AMBER, lw=1.6, ls="--", label="February mean")
    ax[0].set_ylabel(f"PM$_{{2.5}}$ ({UG})"); ax[0].legend(fontsize=7.6, loc="upper left", ncol=3)
    ax[0].xaxis.set_major_formatter(mpl.dates.DateFormatter("%d %b")); ax[0].set_title("Three weeks at the CEA station, 2020")
    parts = [("season", v["season"], AMBER), ("day-to-day weather", v["weather"], TEAL), ("daily cycle", v["diurnal"], RED),
             ("within-day noise", v["within_day"], GREY)]
    bottom = 0
    for lab, val, col in parts:
        ax[1].bar(0, 100 * val, bottom=bottom, color=col, width=0.55)
        ax[1].text(0.34, bottom + 50 * val, f"{lab} {100 * val:.0f}%", va="center", fontsize=8, color=col)
        bottom += 100 * val
    ax[1].set_xlim(-0.4, 1.9); ax[1].set_ylim(0, 100); ax[1].set_xticks([])
    ax[1].set_ylabel("% of variance of ln PM$_{2.5}$"); ax[1].set_title("By time scale, 2019–2023")
    fig.tight_layout(); save(fig, "figts1")


def figts2():
    """Memory of daily anomalies at the CEA station: observed autocorrelation against an AR(1) process."""
    m = _ts()["memory"]; k = np.arange(31)
    fig, ax = plt.subplots(figsize=(W1 * 0.82, 2.7))
    ax.axhspan(-m["bound95"], m["bound95"], color="#EEF1F5", zorder=0)
    ax.bar(k, m["acf"], color=TEAL, width=0.6, label="observed")
    ax.plot(k, m["ar1"], color=RED, lw=2, marker="o", ms=3, label=f"AR(1), ρ$_1$ = {m['rho1']:.2f}")
    ax.text(25, m["bound95"] + 0.02, "95 % band\nfor no memory", fontsize=7.6, color=SLATE)
    ax.set_xlabel("lag (days)"); ax.set_ylabel("autocorrelation"); ax.set_xlim(-0.6, 30.6)
    ax.legend(fontsize=8); ax.set_title(f"Daily anomalies forget in about {m['efold_d']:.0f} days")
    fig.tight_layout(); save(fig, "figts2")


def figts3():
    """The mean daily cycle at the CEA station and its reconstruction from 1, 2 and 4 Fourier harmonics."""
    h = _ts()["harmonics"]; p = np.array(h["profile"]); F = np.fft.rfft(p - p.mean()); hrs = np.arange(24)
    fig, ax = plt.subplots(figsize=(W1 * 0.82, 2.8))
    ax.plot(hrs, p, "o", color="k", ms=5, label="observed mean", zorder=5)
    for nh, col in ((1, AMBER), (2, TEAL), (4, RED)):
        G = np.zeros_like(F); G[1:nh + 1] = F[1:nh + 1]
        ax.plot(np.linspace(0, 23, 200), p.mean() + np.interp(np.linspace(0, 23, 200), hrs, np.fft.irfft(G, 24)),
                color=col, lw=2, label=f"{nh} harmonic{'s' if nh > 1 else ''}: {100 * h['share'][nh - 1]:.0f}% of the cycle")
    ax.set_xticks(range(0, 25, 3)); ax.set_xlabel("hour (local time)"); ax.set_ylabel(f"PM$_{{2.5}}$ ({UG})")
    ax.legend(fontsize=7.6, loc="upper right"); ax.set_title("Two peaks a day need two harmonics")
    fig.tight_layout(); save(fig, "figts3")


def figts4():
    """Monthly anomalies at the CEA station, 2019-2025, with the Theil-Sen trend and its block-bootstrap range."""
    t = _ts()["trend"]
    d = pd.to_datetime([r[0] for r in t["series"]]); y = np.array([r[1] for r in t["series"]])
    yr = (d - pd.Timestamp("2019-01-01")).days / 365.25
    fig, ax = plt.subplots(figsize=(W2, 2.6))
    ax.axhline(0, color=GREY, lw=0.6)
    ax.plot(d, y, "o-", color=SLATE, ms=4, lw=0.9)
    xx = np.linspace(yr.min(), yr.max(), 50); dd = pd.Timestamp("2019-01-01") + pd.to_timedelta(xx * 365.25, "D")
    mid = np.median(y) - t["sen"] * np.median(yr)
    for sl, col, ls in ((t["sen"], RED, "-"), (t["sen_lo"], RED, ":"), (t["sen_hi"], RED, ":")):
        ax.plot(dd, mid + sl * xx, color=col, ls=ls, lw=2 if ls == "-" else 1.2)
    for a, b in zip(d[:-1], d[1:]):
        if (b - a).days > 95:
            ax.axvspan(a + pd.Timedelta(days=31), b - pd.Timedelta(days=1), color="#EEF1F5", zorder=0)
            ax.text(a + pd.Timedelta(days=45), ax.get_ylim()[1] * 0.72, "no usable\nmonths", fontsize=7.6, color=SLATE)
    ax.set_ylabel(f"anomaly ({UG})")
    ax.set_title(f"Trend {t['sen']:+.1f} µg m$^{{-3}}$ yr$^{{-1}}$, range [{t['sen_lo']:+.1f}, {t['sen_hi']:+.1f}] (dotted)")
    fig.tight_layout(); save(fig, "figts4")


# ── Part: Measuring PM2.5, upgrade (2026-10-26) ─────────────────────────────────────────────────
def figmeas1():
    """Four ways to measure PM2.5: weigh a filter, attenuate beta rays, weigh by frequency, count scattered light."""
    fig, ax = _canvas(W1, 3.4)
    boxes = [(0.01, "GRAVIMETRIC", "weigh a filter before\nand after a day of air", "$C=\\Delta m\\,/\\,(Q\\,t)$", TEAL, LIGHT),
             (0.26, "BETA ATTENUATION", "beta rays through the\ndeposit on a tape", "$m/A=\\ln(I_0/I)\\,/\\,\\mu$", AMBER, AMBG),
             (0.51, "TEOM BALANCE", "frequency of a tapered\nelement carrying a filter", "$\\Delta m=K_0(f_1^{-2}-f_0^{-2})$", GREEN, GRNBG),
             (0.76, "OPTICAL COUNTER", "flashes of laser light\nscattered by each particle", "size from brightness,\nmass assumed", RED, REDBG)]
    for x0, t, d, eq, c, bg in boxes:
        _rbox(ax, x0, 0.10, 0.23, 0.80, bg, c, lw=1.6, r=0.03)
        ax.text(x0 + 0.115, 0.82, t, ha="center", fontsize=8.6, fontweight="bold", color=c)
        ax.text(x0 + 0.115, 0.62, d, ha="center", va="center", fontsize=8.2)
        ax.text(x0 + 0.115, 0.40, eq, ha="center", va="center", fontsize=9.2, color=c)
    tags = [("reference: one value\nper filter (daily)", 0.125), ("regulatory, hourly", 0.375), ("regulatory, hourly;\nheated inlet", 0.625),
            ("low-cost, every few\nseconds; humidity-\nsensitive", 0.875)]
    for t, x in tags:
        ax.text(x, 0.20, t, ha="center", va="center", fontsize=7.6, color=SLATE)
    ax.text(0.5, 0.965, "all four start from the same size-selective inlet", ha="center", fontsize=8.4, color=SLATE)
    save(fig, "figmeas1")


def figmeas2():
    """What 'PM2.5' means physically: collection efficiency of a size-selective inlet against aerodynamic diameter."""
    d = np.logspace(-1, 1.6, 400)
    fig, ax = plt.subplots(figsize=(W1 * 0.82, 2.8))
    for s, col, lab in ((3.0, TEAL, "sharp cut (impactor)"), (1.3, AMBER, "gentle cut (cyclone)")):
        pen = 1 / (1 + (d / 2.5) ** (2 * s))
        ax.plot(d, pen, color=col, lw=2.2, label=lab)
    ax.axvline(2.5, color=RED, lw=1, ls="--"); ax.axhline(0.5, color=GREY, lw=0.7, ls=":")
    ax.text(2.65, 0.88, "50 % cut at\n2.5 µm", color=RED, fontsize=8)
    ax.set_xscale("log"); ax.set_xlim(0.1, 40); ax.set_ylim(0, 1.05)
    ax.set_xlabel("aerodynamic diameter (µm)"); ax.set_ylabel("fraction passing the inlet")
    ax.legend(fontsize=8, loc="lower left"); ax.set_title("A size-selective inlet: the definition of PM$_{2.5}$")
    fig.tight_layout(); save(fig, "figmeas2")


def figmeasA():
    """A regulatory-grade PM2.5 monitor with its size-selective inlet (Wikimedia Commons)."""
    from PIL import Image
    im = np.asarray(Image.open(WEB / "bam_monitor_pm25_head.jpg").convert("RGB")); h, w = im.shape[:2]
    fig = plt.figure(figsize=(W1 * 0.5, W1 * 0.5 * h / w)); ax = fig.add_axes([0, 0, 1, 1]); ax.imshow(im); ax.axis("off")
    lab = dict(fontsize=7.6, color="white", fontweight="bold")
    ax.text(0.40 * w, 0.18 * h, "PM$_{2.5}$ inlet:\nlarger particles\nremoved here", **lab, va="center",
            bbox=dict(boxstyle="round,pad=0.3", fc=TEAL, ec="none", alpha=0.92))
    ax.text(0.03 * w, 0.65 * h, "light-scattering cell\nand electronics", **lab, va="center",
            bbox=dict(boxstyle="round,pad=0.3", fc=RED, ec="none", alpha=0.92))
    ax.text(0.38 * w, 0.88 * h, "filter tape: deposit\nweighed by beta rays", **lab, va="center",
            bbox=dict(boxstyle="round,pad=0.3", fc=AMBER, ec="none", alpha=0.92))
    save(fig, "figmeasA")


# ── Part: Remote sensing and reanalysis, upgrade (2026-10-26) ────────────────────────────────────
def figrs1():
    """What a satellite receives: path radiance from the aerosol layer plus surface reflection attenuated twice."""
    fig, ax = _canvas(W1, 3.2)
    ax.add_patch(mpl.patches.Rectangle((0, 0.04), 1, 0.12, color="#9DBF8E"))
    ax.text(0.5, 0.09, "surface: reflectance $\\rho_s$ (dark vegetation easy, bright city and cloud hard)", ha="center",
            fontsize=8.4, color=GREEN, fontweight="bold")
    ax.add_patch(mpl.patches.Rectangle((0, 0.20), 1, 0.30, color="#E9DFC9", alpha=0.85))
    ax.text(0.985, 0.47, "aerosol layer: optical depth $\\tau$", ha="right", va="top", fontsize=8.4, color=AMBER, fontweight="bold")
    rng = np.random.default_rng(3)
    ax.scatter(rng.uniform(0.02, 0.98, 160), rng.uniform(0.22, 0.48, 160), s=4, color="#A07850", alpha=0.6)
    ax.plot([0, 1], [0.86, 0.86], color=SLATE, lw=0.8, ls="--"); ax.text(0.40, 0.875, "top of the atmosphere", fontsize=8, color=SLATE)
    ax.add_patch(mpl.patches.Ellipse((0.08, 0.93), 0.036, 0.0675, color="gold", ec=AMBER, lw=1.5))
    _rbox(ax, 0.86, 0.90, 0.10, 0.06, "#CFD8E3", SLATE, lw=1.2, r=0.01); ax.text(0.91, 0.93, "satellite", ha="center", va="center", fontsize=7.6)
    _arr(ax, (0.11, 0.90), (0.42, 0.17), AMBER, lw=2.2)
    _arr(ax, (0.42, 0.17), (0.88, 0.89), GREEN, lw=2.2)
    ax.text(0.71, 0.55, "surface signal\n$T^2\\rho_s$", fontsize=8.6, color=GREEN, fontweight="bold")
    _arr(ax, (0.11, 0.90), (0.30, 0.36), AMBER, lw=1.4, ls="--")
    _arr(ax, (0.30, 0.36), (0.87, 0.905), RED, lw=2.2, ls="--")
    ax.text(0.30, 0.66, "path radiance $\\rho_{path}(\\tau)$:\nlight scattered by the aerosol", fontsize=8.6, color=RED, fontweight="bold")
    ax.text(0.5, 0.005, "$\\rho_{TOA}\\approx\\rho_{path}(\\tau)+T^2\\rho_s$: the retrieval must separate the two to find $\\tau$",
            ha="center", fontsize=8.6, color=SLATE)
    save(fig, "figrs1")


def figrs2():
    """Data assimilation in one dimension: a model background and an observation combined into an analysis."""
    xb, sb, xo, so = 25.0, 8.0, 16.0, 4.0
    K = sb ** 2 / (sb ** 2 + so ** 2); xa = xb + K * (xo - xb); sa = np.sqrt((1 - K) * sb ** 2)
    x = np.linspace(0, 45, 400); g = lambda m, s: np.exp(-(x - m) ** 2 / (2 * s ** 2)) / (s * np.sqrt(2 * np.pi))
    fig, ax = plt.subplots(1, 2, figsize=(W2, 2.7), gridspec_kw=dict(width_ratios=[1.4, 1]))
    for m, s, col, lab in ((xb, sb, SLATE, f"model background {xb:.0f} ± {sb:.0f}"), (xo, so, AMBER, f"observation {xo:.0f} ± {so:.0f}"),
                           (xa, sa, TEAL, f"analysis {xa:.1f} ± {sa:.1f}")):
        ax[0].fill_between(x, g(m, s), color=col, alpha=0.25); ax[0].plot(x, g(m, s), color=col, lw=2, label=lab)
    ax[0].set_xlabel(f"PM$_{{2.5}}$ ({UG})"); ax[0].set_yticks([]); ax[0].legend(fontsize=7.6, loc="upper right")
    ax[0].set_title("Combining two uncertain estimates")
    r = np.linspace(0.1, 4, 200)
    ax[1].plot(r, 1 / (1 + r ** 2), color=TEAL, lw=2.2); ax[1].plot(so / sb, K, "o", color=RED, ms=7)
    ax[1].text(so / sb + 0.15, K, f"K = {K:.2f}", color=RED, fontsize=8.5, va="center")
    ax[1].set_xlabel("observation error ÷ background error"); ax[1].set_ylabel("weight on the observation K")
    ax[1].set_ylim(0, 1.02); ax[1].set_title("How much to trust the data")
    fig.tight_layout(); save(fig, "figrs2")


def figrsA():
    """MODIS Terra mean aerosol optical depth, 2007-2011 (Wikimedia Commons)."""
    from PIL import Image
    im = np.asarray(Image.open(WEB / "modis_aod_2007_2011.png").convert("RGB")); h, w = im.shape[:2]
    fig = plt.figure(figsize=(W1, W1 * h / w)); ax = fig.add_axes([0, 0, 1, 1]); ax.imshow(im); ax.axis("off")
    save(fig, "figrsA")


def figrsB():
    """Global annual surface PM2.5 from satellite AOD, 2015 (SEDAC / van Donkelaar et al.; Wikimedia Commons)."""
    from PIL import Image
    im = np.asarray(Image.open(WEB / "sedac_pm25_global_2015.jpg").convert("RGB")); h, w = im.shape[:2]
    fig = plt.figure(figsize=(W1, W1 * h / w)); ax = fig.add_axes([0, 0, 1, 1]); ax.imshow(im); ax.axis("off")
    save(fig, "figrsB")


# ── Part: Geography, upgrade (2026-10-26) ───────────────────────────────────────────────────────
def figgeo1():
    """Degrees to kilometres: the length of a degree against latitude, and the error of a flat-Earth distance."""
    phi = np.linspace(0, 80, 300)
    fig, ax = plt.subplots(1, 2, figsize=(W2, 2.7))
    ax[0].plot(phi, 111.32 * np.cos(np.radians(phi)), color=TEAL, lw=2.2, label="1° of longitude")
    ax[0].axhline(110.6, color=AMBER, lw=2, ls="--", label="1° of latitude (≈ constant)")
    ax[0].plot(7.29, 111.32 * np.cos(np.radians(7.29)), "o", color=RED, ms=7)
    ax[0].text(14, 70, "Kandy, 7.3° N:\n110.4 km", color=RED, fontsize=8)
    ax[0].set_xlabel("latitude (°)"); ax[0].set_ylabel("km per degree"); ax[0].set_ylim(0, 120)
    ax[0].legend(fontsize=7.8, loc="lower left"); ax[0].set_title("How long is a degree?")
    R = 6371.0; d = np.linspace(1, 3000, 300)
    la1 = np.radians(7.29); dl = d / (R * np.cos(la1))            # due east, distance d along the parallel's start
    # great-circle distance between (7.29, 80.63) and the point reached by flat-earth stepping north-east
    dd = d / np.sqrt(2) / R
    la2 = la1 + dd; dlon = dd / np.cos(la1)
    a = np.sin((la2 - la1) / 2) ** 2 + np.cos(la1) * np.cos(la2) * np.sin(dlon / 2) ** 2
    hav = 2 * R * np.arcsin(np.sqrt(a))
    ax[1].plot(d, 100 * (d - hav) / hav, color=VIOLET, lw=2.2)
    ax[1].axvline(15, color=AMBER, lw=1, ls=":"); ax[1].text(60, 0.45, "domain", fontsize=8, color=AMBER)
    ax[1].axvline(1550, color=RED, lw=1, ls=":"); ax[1].text(1600, 0.2, "72-h trajectory", fontsize=8, color=RED)
    ax[1].set_xlabel("distance (km), heading north-east"); ax[1].set_ylabel("flat-Earth error (%)")
    ax[1].set_title("When the Earth's curvature matters")
    fig.tight_layout(); save(fig, "figgeo1")


def figgeo2():
    """The Kandy basin in three dimensions (SRTM 100 m), with the Mahaweli floor and the Hantana ridge."""
    from matplotlib.colors import LightSource
    e, la, lo = elev()
    X, Y = (lo - lo.min()) * 110.4, (la - la.min()) * 110.6               # lat/lon are 2-D grids here
    fig = plt.figure(figsize=(W1, 4.0)); ax = fig.add_subplot(111, projection="3d")
    ax.computed_zorder = False
    from matplotlib.colors import LinearSegmentedColormap
    land = LinearSegmentedColormap.from_list("land", plt.get_cmap("terrain")(np.linspace(0.25, 0.95, 256)))
    ls = LightSource(azdeg=315, altdeg=40)
    rgb = ls.shade(e, cmap=land, vert_exag=1.5, blend_mode="soft", vmin=350, vmax=1300)
    ax.plot_surface(X, Y, e, facecolors=rgb, rstride=1, cstride=1, linewidth=0, antialiased=False, shade=False, zorder=1)
    ax.set_box_aspect((1, 1, 0.28)); ax.view_init(elev=32, azim=-62)
    ax.set_xlabel("west → east (km)", fontsize=8, labelpad=-2); ax.set_ylabel("south → north (km)", fontsize=8, labelpad=-2)
    ax.set_zlabel("m", fontsize=8, labelpad=-4); ax.tick_params(labelsize=7, pad=-1)
    from mpl_toolkits.mplot3d import proj3d
    fig.canvas.draw()
    i, j = np.unravel_index(np.argmax(e), e.shape)
    k = np.unravel_index(np.argmin(e), e.shape)
    ci, cj = np.unravel_index(np.argmin((la - 7.2906) ** 2 + (lo - 80.6337) ** 2), e.shape)
    ax.scatter([X[ci, cj]], [Y[ci, cj]], [e[ci, cj] + 30], color="gold", edgecolor="k", s=60, depthshade=False, zorder=9)
    for (r, c), lab, col, off in (((i, j), "Hantana ridge (highest point)", RED, (-0.30, 0.32)),
                                  (k, "Mahaweli valley floor (lowest)", SKY, (0.10, 0.30)),
                                  ((ci, cj), "city centre", "k", (0.05, 0.38))):
        x2, y2, _ = proj3d.proj_transform(X[r, c], Y[r, c], e[r, c], ax.get_proj())
        ax.annotate(lab, xy=(x2, y2), xytext=(x2 + off[0] * 0.25, y2 + off[1] * 0.25), color=col, fontsize=8.6, fontweight="bold",
                    arrowprops=dict(arrowstyle="-|>", color=col, lw=1.1), zorder=10,
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85))
    save(fig, "figgeo2")


# ── Part 1 and Part 19 web figures (2026-10-26) ─────────────────────────────────────────────────
def figdataA():
    """Sizes of airborne particles (Wikimedia Commons) with the PM2.5 and PM10 limits marked."""
    from PIL import Image
    im = Image.open(WEB / "particle_size_chart.png").convert("RGBA")
    bg = Image.new("RGBA", im.size, (255, 255, 255, 255)); bg.alpha_composite(im)
    a = np.asarray(bg.convert("RGB")); h, w = a.shape[:2]
    # axis read off the chart: 1 um gridline at x = 1114 px, one decade = 247.5 px (1920 px-wide rendering)
    s = w / 1920.0
    x1, dec = 1114 * s, 247.5 * s
    xd = lambda d: x1 + dec * np.log10(d)
    fig = plt.figure(figsize=(W1 * 0.62, W1 * 0.62 * h / w)); ax = fig.add_axes([0, 0, 1, 1]); ax.imshow(a); ax.axis("off")
    top, bot = 125 * s, 2103 * s
    ax.add_patch(mpl.patches.Rectangle((125 * s, top), xd(2.5) - 125 * s, bot - top, color=RED, alpha=0.13, lw=0))
    ax.plot([xd(2.5)] * 2, [top, bot], color=RED, lw=2.2)
    ax.plot([xd(10)] * 2, [top, bot], color=AMBER, lw=2.0, ls="--")
    ax.text(xd(2.5) - 10 * s, bot - 60 * s, "PM$_{2.5}$", color=RED, fontsize=10, fontweight="bold", ha="right",
            bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85))
    ax.text(xd(10) + 10 * s, bot - 60 * s, "PM$_{10}$", color=AMBER, fontsize=10, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85))
    save(fig, "figdataA")


def fighlthA():
    """How deep particles of each size reach into the lungs (Wikimedia Commons, CC0)."""
    from PIL import Image
    im = np.asarray(Image.open(WEB / "lung_penetration.jpg").convert("RGB")); h, w = im.shape[:2]
    fig = plt.figure(figsize=(W1 * 0.62, W1 * 0.62 * h / w)); ax = fig.add_axes([0, 0, 1, 1]); ax.imshow(im); ax.axis("off")
    save(fig, "fighlthA")


def fighlth1():
    """Attributable fraction of natural-cause deaths against annual PM2.5 (log-linear RR, Chen & Hoek 2020), counterfactual 5."""
    cl = _claims(); lo, hi = float(cl["kandy.mean_min"]["value"]), float(cl["kandy.mean_max"]["value"])
    c = np.linspace(5, 60, 300)
    af = lambda rr: 100 * (1 - 1 / rr ** ((c - 5) / 10))
    fig, ax = plt.subplots(figsize=(W1 * 0.82, 2.8))
    ax.fill_between(c, af(1.06), af(1.09), color=REDBG, zorder=0, label="RR 1.06–1.09 per 10 µg m$^{-3}$")
    ax.plot(c, af(1.08), color=RED, lw=2.2, label="RR 1.08 per 10 µg m$^{-3}$")
    ax.axvspan(lo, hi, color=AMBG, zorder=0)
    ax.text((lo + hi) / 2, 2, "Kandy\nannual\nmeans", ha="center", fontsize=8, color=AMBER)
    ax.set_xlabel(f"annual PM$_{{2.5}}$ ({UG})"); ax.set_ylabel("deaths attributable (%)")
    ax.legend(fontsize=7.8, loc="upper left"); ax.set_xlim(5, 60); ax.set_ylim(0, 40)
    ax.set_title("A concentration–response function, applied (illustrative)")
    fig.tight_layout(); save(fig, "fighlth1")


def figstatA():
    """Galton's regression diagram (Wikimedia Commons, CC BY-SA 4.0, Madprime after Galton 1889)."""
    from PIL import Image
    im = np.asarray(Image.open(WEB / "galton_regression.png").convert("RGB")); h, w = im.shape[:2]
    fig = plt.figure(figsize=(W1 * 0.5, W1 * 0.5 * h / w)); ax = fig.add_axes([0, 0, 1, 1]); ax.imshow(im); ax.axis("off")
    save(fig, "figstatA")


def figstat1():
    """Central limit theorem: sampling distribution of the mean of n log-normal days (CEA log-scale parameters)."""
    rng = np.random.default_rng(1)
    mu, sg = 2.72, 0.48
    fig, axs = plt.subplots(1, 3, figsize=(W1, 2.5), sharey=False)
    for ax, n, col in zip(axs, (1, 5, 30), (AMBER, TEAL, GREEN)):
        m = rng.lognormal(mu, sg, size=(40000, n)).mean(axis=1)
        m = m[m < np.quantile(m, 0.995)]
        ax.hist(m, bins=70, density=True, color=col, alpha=0.75)
        se = np.sqrt((np.exp(sg**2) - 1) * np.exp(2 * mu + sg**2) / n); mean = np.exp(mu + sg**2 / 2)
        x = np.linspace(m.min(), m.max(), 300)
        ax.plot(x, np.exp(-0.5 * ((x - mean) / se) ** 2) / (se * np.sqrt(2 * np.pi)), color=RED, lw=1.3)
        ax.set_title(f"n = {n} day" + ("s" if n > 1 else "")); ax.set_xlabel("mean (µg m$^{-3}$)"); ax.set_yticks([])
    axs[0].set_ylabel("density")
    fig.tight_layout(); save(fig, "figstat1")


def figstat2():
    """Effective sample size: variance of the mean of an AR(1) series against the (1-rho)/(1+rho) rule."""
    rng = np.random.default_rng(2)
    n, reps = 365, 4000
    rhos = np.linspace(0, 0.9, 10); sim = []
    for r in rhos:
        e = rng.standard_normal((reps, n)); x = np.empty_like(e); x[:, 0] = e[:, 0]
        for t in range(1, n):
            x[:, t] = r * x[:, t - 1] + np.sqrt(1 - r**2) * e[:, t]
        sim.append(1 / x.mean(axis=1).var())          # n_eff = sigma^2 / var(mean), sigma = 1
    fig, ax = plt.subplots(figsize=(W1 * 0.75, 2.7))
    rr = np.linspace(0, 0.92, 200)
    ax.plot(rr, n * (1 - rr) / (1 + rr), color=TEAL, lw=1.6, label=r"$n(1-\rho)/(1+\rho)$")
    ax.plot(rhos, sim, "o", color=AMBER, ms=6, label="simulated AR(1), 4000 years")
    cl = _claims(); r1 = float(cl["guide.cea.rho1"]["value"])
    ax.axvline(r1, color=RED, ls="--", lw=1.1); ax.text(r1 - 0.015, 230, f"CEA anomalies\nρ = {r1:.2f}", color=RED, fontsize=8.5, ha="right")
    ax.set_xlabel(r"lag-1 autocorrelation $\rho$"); ax.set_ylabel(r"effective days $n_{\rm eff}$ (of 365)")
    ax.legend(loc="upper left", bbox_to_anchor=(0.3, 0.98), fontsize=8.5); ax.set_ylim(0, 380)
    fig.tight_layout(); save(fig, "figstat2")


def figspA():
    """John Snow's 1854 cholera map of Soho (Wikimedia Commons, public domain)."""
    from PIL import Image
    im = np.asarray(Image.open(WEB / "snow_cholera_map.jpg").convert("RGB")); h, w = im.shape[:2]
    fig = plt.figure(figsize=(W1 * 0.8, W1 * 0.8 * h / w)); ax = fig.add_axes([0, 0, 1, 1]); ax.imshow(im); ax.axis("off")
    save(fig, "figspA")


def _ok_weights(S, s0, cov):
    n = len(S); D = np.linalg.norm(S[:, None] - S[None], axis=2); d0 = np.linalg.norm(S - s0, axis=1)
    A = np.zeros((n + 1, n + 1)); A[:n, :n] = cov(D); A[:n, n] = 1; A[n, :n] = 1
    x = np.linalg.solve(A, np.r_[cov(d0), 1]); return x[:n], x[n], d0


def figsp1():
    """IDW against ordinary-kriging weights when two of three stations are clustered (exponential covariance)."""
    cov = lambda h: 16 * np.exp(-h / 2)
    S = np.array([[1, 0], [1.2, 0.3], [-1.5, 0]]); s0 = np.zeros(2); z = np.array([30, 28, 14.])
    lam, mu, d0 = _ok_weights(S, s0, cov); w = d0 ** -2; w = w / w.sum()
    fig, axs = plt.subplots(1, 2, figsize=(W1, 2.6))
    for ax, wt, name, col in ((axs[0], w, "inverse-distance (p = 2)", AMBER), (axs[1], lam, "ordinary kriging", TEAL)):
        ax.scatter(S[:, 0], S[:, 1], s=1500 * wt, color=col, alpha=0.75, edgecolor="k", lw=0.6, zorder=3)
        ax.plot(0, 0, marker="X", color=RED, ms=10, zorder=4)
        for (x, y), v, lab, wi in zip(S, z, "ABC", wt):
            dy = {"A": -0.62, "B": 0.62, "C": 0.55}[lab]
            ax.annotate(f"{lab}: {v:.0f} µg m$^{{-3}}$\nweight {wi:.2f}", (x, y), xytext=(x, y + dy), ha="center",
                        va="center", fontsize=8)
        ax.text(0, -0.3, "target", color=RED, ha="center", va="top", fontsize=8.5)
        ax.set_xlim(-2.4, 2.2); ax.set_ylim(-1.15, 1.15); ax.set_aspect("equal"); ax.set_xlabel("km")
        ax.set_title(f"{name}: estimate {wt @ z:.1f}")
    axs[0].set_ylabel("km")
    fig.tight_layout(); save(fig, "figsp1")


def figsp2():
    """Land-use regression buffers: major-road length within 100/300/1000 m of the KOALA/NIFS site, Kandy OSM roads."""
    import json
    lat0, lon0 = 7.2839, 80.6322
    kx, ky = 111.32 * np.cos(np.radians(lat0)), 110.57          # km per degree
    g = json.load(open(ROOT / "kandy_pm25/data/processed/decomp/osm_kandy/roads.geojson", encoding="utf-8"))
    cols = {"trunk": RED, "primary": AMBER, "secondary": TEAL, "tertiary": SLATE}
    fig, ax = plt.subplots(figsize=(W1 * 0.72, W1 * 0.72))
    radii = (0.1, 0.3, 1.0); length = {r: 0.0 for r in radii}
    for f in g["features"]:
        hw = f["properties"].get("highway"); hw = hw[0] if isinstance(hw, list) else hw
        xy = np.array(f["geometry"]["coordinates"]); x = (xy[:, 0] - lon0) * kx; y = (xy[:, 1] - lat0) * ky
        if np.min(np.hypot(x, y)) > 2.2:
            continue
        ax.plot(x, y, color=cols.get(hw, GREY), lw=1.6 if hw in ("trunk", "primary") else 1.0, zorder=2)
        # length inside each buffer, by sub-sampling each segment
        for (xa, ya, xb, yb) in zip(x[:-1], y[:-1], x[1:], y[1:]):
            t = np.linspace(0, 1, 21); px, py = xa + (xb - xa) * t, ya + (yb - ya) * t
            seg = np.hypot(xb - xa, yb - ya) / 20; mid = np.hypot((px[1:] + px[:-1]) / 2, (py[1:] + py[:-1]) / 2)
            for r in radii:
                length[r] += seg * np.sum(mid <= r)
    th = np.linspace(0, 2 * np.pi, 300)
    for r, ls in zip(radii, (":", "--", "-")):
        ax.plot(r * np.cos(th), r * np.sin(th), color=GREEN, ls=ls, lw=1.3, zorder=3)
        ax.text(r * np.cos(-0.8) + 0.03, r * np.sin(-0.8) - 0.03, f"{int(r * 1000)} m", color=GREEN, fontsize=8,
                ha="left", va="top", zorder=5, bbox=dict(fc="white", ec="none", alpha=0.85, pad=0.4))
    ax.text(1.95, -1.95, "major-road length within\n" + "\n".join(f"{int(r * 1000)} m: {length[r] * 1000:,.0f} m"
            for r in radii), color=GREEN, fontsize=8.5, ha="right", va="bottom", zorder=5,
            bbox=dict(fc="white", ec=GREEN, alpha=0.95, pad=0.4))
    ax.plot(0, 0, marker="*", color="k", ms=12, zorder=4)
    for k, c in cols.items():
        ax.plot([], [], color=c, lw=1.6, label=k)
    ax.legend(loc="lower left", fontsize=8, frameon=True, framealpha=0.92, title="OSM road class", title_fontsize=8)
    ax.set_xlim(-2, 2); ax.set_ylim(-2, 2); ax.set_aspect("equal"); ax.set_xlabel("km east"); ax.set_ylabel("km north")
    fig.tight_layout(); save(fig, "figsp2")
    return length


def figml1():
    """Bias-variance trade-off: training and held-out error against polynomial degree (synthetic, 200 repeats)."""
    rng = np.random.default_rng(3)
    f = lambda x: np.sin(2 * np.pi * x) * 8 + 20
    degs = np.arange(0, 13); tr, te = np.zeros((200, len(degs))), np.zeros((200, len(degs)))
    xt = np.linspace(0, 1, 200)
    for r in range(200):
        x = rng.uniform(0, 1, 25); y = f(x) + rng.normal(0, 3, 25)
        y2 = f(xt) + rng.normal(0, 3, xt.size)
        for k, d in enumerate(degs):
            c = np.polyfit(x, y, d); tr[r, k] = np.mean((np.polyval(c, x) - y) ** 2)
            te[r, k] = np.mean((np.polyval(c, xt) - y2) ** 2)
    tr, te = np.median(tr, axis=0), np.median(te, axis=0)      # median over repeats: a few explosive fits do not dominate
    fig, axs = plt.subplots(1, 2, figsize=(W1, 2.6), gridspec_kw={"width_ratios": [1.25, 1]})
    ax = axs[0]
    ax.plot(degs, np.sqrt(tr), "o-", color=TEAL, ms=4, label="training")
    ax.plot(degs, np.sqrt(te), "o-", color=RED, ms=4, label="held-out")
    ax.axhline(3, color=GREY, ls=":", lw=1.1); ax.text(12, 3.15, "noise σ", color=GREY, ha="right", fontsize=8.5)
    ax.set_yscale("log"); ax.set_xlabel("polynomial degree (flexibility)"); ax.set_ylabel("RMSE (median of 200 samples)")
    ax.set_xticks(degs[::2])
    from matplotlib.ticker import NullFormatter
    ax.set_yticks([2, 3, 5, 10, 20, 40]); ax.set_yticklabels(["2", "3", "5", "10", "20", "40"])
    ax.yaxis.set_minor_formatter(NullFormatter())
    ax.legend(loc="upper center", fontsize=8.5); ax.set_title("(a) error against flexibility")
    ax = axs[1]
    x = rng.uniform(0, 1, 25); y = f(x) + rng.normal(0, 3, 25)
    ax.plot(x, y, "o", color="k", ms=3.5, zorder=4)
    for d, col, lab in ((1, AMBER, "degree 1: bias"), (4, GREEN, "degree 4"), (12, SLATE, "degree 12: variance")):
        ax.plot(xt, np.polyval(np.polyfit(x, y, d), xt), color=col, lw=1.4, label=lab)
    ax.set_ylim(5, 35); ax.set_xlabel("x"); ax.set_ylabel("y"); ax.legend(loc="upper right", fontsize=7.5)
    ax.set_title("(b) three fits to one sample")
    fig.tight_layout(); save(fig, "figml1")


def figml2():
    """A depth-2 regression tree fitted to the FECT hourly record: mixing height and 10 m wind speed."""
    import pandas as pd
    from sklearn.tree import DecisionTreeRegressor
    from matplotlib.patches import Rectangle
    d = pd.read_parquet(KP / "data/processed/stage1_v3/dataset_v3_hourly.parquet",
                        columns=["pm25_observed", "blh_m", "wind_speed_10m"]).dropna()
    X = d[["blh_m", "wind_speed_10m"]].to_numpy(); y = d["pm25_observed"].to_numpy()
    t = DecisionTreeRegressor(max_depth=2, min_samples_leaf=300, random_state=0).fit(X, y).tree_
    names = ["mixing height", "wind speed"]; units = ["m", "m s$^{-1}$"]
    fig = plt.figure(figsize=(W1, 2.9))
    ax = fig.add_axes([0, 0, 0.52, 1]); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    pos = {0: (0.5, 0.86)}; kids = []
    for node, (xn, yn) in list(pos.items()):
        pass
    def place(n, x, y, dx):
        pos[n] = (x, y)
        if t.children_left[n] != -1:
            place(t.children_left[n], x - dx, y - 0.36, dx / 2); place(t.children_right[n], x + dx, y - 0.36, dx / 2)
    place(0, 0.5, 0.86, 0.25)
    leaves = [n for n in pos if t.children_left[n] == -1]
    vals = t.value.ravel(); vmin, vmax = vals[leaves].min(), vals[leaves].max()
    cmap = plt.get_cmap("YlOrRd")
    for n, (x, yy) in pos.items():
        if t.children_left[n] != -1:
            for c, lab in ((t.children_left[n], "yes"), (t.children_right[n], "no")):
                cx, cy = pos[c]; ax.plot([x, cx], [yy - 0.07, cy + 0.07], color=SLATE, lw=1.1, zorder=1)
                ax.text((x + cx) / 2 + (-0.03 if lab == "yes" else 0.03), (yy + cy) / 2, lab, fontsize=7.5,
                        ha="right" if lab == "yes" else "left", color=SLATE)
            f = t.feature[n]; thr = t.threshold[n]
            txt = f"{names[f]} < {thr:.0f} {units[f]}?" if f == 0 else f"{names[f]} < {thr:.1f} {units[f]}?"
            _rbox(ax, x - 0.2, yy - 0.07, 0.4, 0.14, "#EEF4F6", TEAL, lw=1.1, r=0.02, z=2)
            ax.text(x, yy, txt + f"\n{t.n_node_samples[n]:,} h", ha="center", va="center", fontsize=7.5, zorder=3)
        else:
            col = cmap(0.25 + 0.65 * (vals[n] - vmin) / (vmax - vmin + 1e-9))
            _rbox(ax, x - 0.115, yy - 0.075, 0.23, 0.15, col, "k", lw=0.8, r=0.02, z=2)
            ax.text(x, yy, f"{vals[n]:.1f}\n{t.n_node_samples[n]:,} h", ha="center", va="center", fontsize=7.5, zorder=3)
    ax.text(0.5, 0.02, "leaf value = mean PM$_{2.5}$ (µg m$^{-3}$) of the training hours in it", ha="center", fontsize=7.5,
            color=SLATE)
    # partition
    ax2 = fig.add_axes([0.62, 0.17, 0.36, 0.74])
    rng = np.random.default_rng(0); i = rng.choice(len(y), 2500, replace=False)
    ax2.scatter(X[i, 0], X[i, 1], s=2, color="k", alpha=0.25, zorder=3, lw=0)
    xmax, ymax = np.quantile(X[:, 0], 0.995), np.quantile(X[:, 1], 0.995)
    def rect(n, x0, x1, y0, y1):
        if t.children_left[n] == -1:
            col = cmap(0.25 + 0.65 * (vals[n] - vmin) / (vmax - vmin + 1e-9))
            ax2.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=col, ec="k", lw=0.6, zorder=1))
            ax2.text((x0 + x1) / 2, (y0 + y1) / 2, f"{vals[n]:.1f}", ha="center", va="center", fontsize=8, zorder=4,
                     bbox=dict(fc="white", ec="none", alpha=0.8, pad=0.3))
            return
        f, th = t.feature[n], t.threshold[n]
        if f == 0:
            rect(t.children_left[n], x0, th, y0, y1); rect(t.children_right[n], th, x1, y0, y1)
        else:
            rect(t.children_left[n], x0, x1, y0, th); rect(t.children_right[n], x0, x1, th, y1)
    rect(0, 0, xmax, 0, ymax)
    ax2.set_xlim(0, xmax); ax2.set_ylim(0, ymax); ax2.set_xlabel("mixing height (m)"); ax2.set_ylabel("wind speed (m s$^{-1}$)")
    save(fig, "figml2")
    return {int(n): (int(t.feature[n]), float(t.threshold[n]), float(vals[n]), int(t.n_node_samples[n])) for n in pos}


def figuq1():
    """Split conformal by simulation: (a) spread of realised coverage for small and large calibration sets
    (exchangeable errors); (b) coverage when the test period's error scale drifts from the calibration period's."""
    rng = np.random.default_rng(4)
    fig, axs = plt.subplots(1, 2, figsize=(W1, 2.7))
    ax = axs[0]
    for n, col in ((19, AMBER), (199, TEAL)):
        cov = []
        for _ in range(4000):
            cal = np.abs(rng.standard_normal(n)); k = int(np.ceil((n + 1) * 0.9))
            s = np.sort(cal)[k - 1]; test = np.abs(rng.standard_normal(2000)); cov.append(np.mean(test <= s))
        cov = np.array(cov)
        ax.hist(100 * cov, bins=np.linspace(60, 100, 41), density=True, color=col, alpha=0.6,
                label=f"n = {n}: mean {100 * cov.mean():.1f} %")
    ax.axvline(90, color=RED, ls="--", lw=1.1)
    ax.set_xlabel("realised coverage (%)"); ax.set_ylabel("density"); ax.set_yticks([])
    ax.legend(loc="upper left", fontsize=8); ax.set_title("(a) exchangeable: right on average")
    ax = axs[1]
    drifts = np.linspace(0.6, 1.6, 21); res = []
    for g in drifts:
        c = []
        for _ in range(400):
            cal = np.abs(rng.standard_normal(500)); s = np.sort(cal)[int(np.ceil(501 * 0.9)) - 1]
            c.append(np.mean(np.abs(g * rng.standard_normal(2000)) <= s))
        res.append(100 * np.mean(c))
    ax.plot(drifts, res, "o-", color=TEAL, ms=3.5)
    ax.axhline(90, color=RED, ls="--", lw=1.1); ax.axvline(1, color=GREY, ls=":", lw=1.0)
    ax.set_xlabel("test error scale ÷ calibration error scale"); ax.set_ylabel("coverage (%)")
    ax.set_title("(b) drift: the guarantee is lost")
    fig.tight_layout(); save(fig, "figuq1")


def figmod1():
    """Monthly means of the anchor T and the capped background B, 2019-2023: the partition month by month."""
    import pandas as pd
    D = KP / "data/processed"; rows = []
    for y in range(2019, 2024):
        b = pd.read_parquet(D / f"decomp/B_background_hourly_{y}_v2.parquet")
        t = pd.read_parquet(D / f"stage1_v3/T_anchor/T_kandy_hourly_{y}.parquet", columns=["datetime_utc", "T_q50"])
        m = t.merge(b[["datetime_utc", "B"]], on="datetime_utc")
        m["mon"] = pd.to_datetime(m["datetime_utc"]).dt.to_period("M")
        rows.append(m.groupby("mon")[["T_q50", "B"]].mean())
        f = 1 - m["B"].mean() / m["T_q50"].mean()
        if y == 2023:
            fc = float(_claims()["partition.f_2023"]["value"])
            assert abs(f - fc) < 0.005, (f, fc)      # the figure must draw the field the claims describe (gotcha #86)
    g = pd.concat(rows); x = g.index.to_timestamp()
    fig, ax = plt.subplots(figsize=(W1, 2.7))
    ax.fill_between(x, 0, g["B"], step="mid", color=TEAL, alpha=0.55, label="background $B$ (regional)")
    ax.fill_between(x, g["B"], g["T_q50"], step="mid", color=AMBER, alpha=0.6, label="local increment $T-B$")
    ax.step(x, g["T_q50"], where="mid", color="k", lw=1.0, label="anchor $T$ (basin mean)")
    ax.set_ylabel("monthly mean (µg m$^{-3}$)"); ax.set_ylim(0, None)
    ax.legend(loc="upper right", fontsize=8, ncol=3, frameon=True, framealpha=0.92)
    ax.set_ylim(0, g["T_q50"].max() * 1.25)
    fig.tight_layout(); save(fig, "figmod1")


def figmod2():
    """The rebuild chain: the order in which the delivered field is made, and the checks after it."""
    fig, ax = _canvas(W1, 3.3)
    steps = [("learn", "three quantile\nboosters", TEAL), ("calibrate", "Mondrian\nconformal", TEAL),
             ("re-anchor", "β × satellite\nlevel", TEAL), ("sharpen", "hour & month\nfactors, once", TEAL),
             ("widen", "interval ×k\nabout median", TEAL)]
    steps2 = [("background", "level × air-mass\nclass × daily shape", SLATE), ("cap", "B ≤ 0.98 min$_{day}$ T", SLATE),
              ("pattern", "P = S$_{emit}$M\nunit mean", GREEN), ("assemble", "B + max(T−B,0)P\n+ min(T−B,0)", AMBER),
              ("texture", "+ ε(P − 1)", AMBER)]
    w, h = 0.165, 0.2
    for row, (lst, y) in enumerate(((steps, 0.68), (steps2, 0.3))):
        for i, (t, sub, c) in enumerate(lst):
            x = 0.02 + i * 0.197
            _rbox(ax, x, y, w, h, "white", c, lw=1.6, r=0.02)
            ax.text(x + w / 2, y + h - 0.05, t, ha="center", va="center", fontsize=8.5, weight="bold", color=c)
            ax.text(x + w / 2, y + 0.07, sub, ha="center", va="center", fontsize=7)
            if i < len(lst) - 1:
                _arr(ax, (x + w + 0.004, y + h / 2), (x + 0.197 - 0.004, y + h / 2), c, lw=1.3, ms=10)
    ax.text(0.02, 0.93, "anchor $T(t)$", fontsize=9, color=TEAL, weight="bold")
    ax.text(0.02, 0.54, "background $B(t)$ and field", fontsize=9, color=SLATE, weight="bold")
    _arr(ax, (0.02 + 4 * 0.197 + w * 0.15, 0.68), (0.02 + 1 * 0.197 + w * 0.8, 0.5), TEAL, lw=1.1, ms=9, rad=-0.08)
    _arr(ax, (0.02 + 4 * 0.197 + w * 0.45, 0.68), (0.02 + 3 * 0.197 + w * 0.6, 0.5), TEAL, lw=1.1, ms=9)
    ax.text(0.62, 0.6, "T feeds the cap and the field", fontsize=7, color=TEAL, ha="center", style="italic")
    _rbox(ax, 0.02, 0.03, 0.96, 0.17, "#F3F6F4", GREEN, lw=1.2, r=0.02)
    ax.text(0.5, 0.115, "after every rebuild:  T-lock (grid mean = T every hour)  ·  reproducibility from stored inputs\n"
            "release parity with the standalone code  ·  explorer QA within 0.25 µg m$^{-3}$", ha="center", va="center",
            fontsize=7.8, color=GREEN)
    _arr(ax, (0.02 + 4 * 0.197 + w / 2, 0.3), (0.02 + 4 * 0.197 + w / 2, 0.2), AMBER, lw=1.2, ms=10)
    save(fig, "figmod2")


def figval1():
    """Taylor diagram of the four held-out arms at the CEA station (daily, after June 2021)."""
    t = tourn(); h = t[t.index > "2021-06-30"].dropna(subset=["obs"])
    arms = [("field", "delivered field", TEAL), ("cams_ratio", "scaled CAMS", AMBER),
            ("geoscf_lin", "scaled GEOS-CF", SLATE), ("clim_month", "monthly climatology", GREEN)]
    so = h.obs.std(ddof=0)
    fig = plt.figure(figsize=(W1 * 0.8, W1 * 0.8)); ax = fig.add_axes([0.08, 0.3, 0.84, 0.64], projection="polar")
    ax.set_thetamin(0); ax.set_thetamax(90); smax = 1.35 * so
    ax.set_ylim(0, smax)
    rt = np.array([0, 0.2, 0.4, 0.6, 0.7, 0.8, 0.9, 0.95, 0.99])
    ax.set_thetagrids(np.degrees(np.arccos(rt)), [f"{v:g}" for v in rt], fontsize=8)
    ax.text(np.radians(48), smax * 1.13, "correlation", rotation=-42, ha="center", va="center", fontsize=9)
    th = np.linspace(0, np.pi / 2, 200)
    for e in (2, 4, 6, 8, 10):                                   # centred-RMS circles about the reference point
        x = so + e * np.cos(np.linspace(0, np.pi, 300)); y = e * np.sin(np.linspace(0, np.pi, 300))
        rr, tt = np.hypot(x, y), np.arctan2(y, x); ok = (rr <= smax) & (tt <= np.pi / 2)
        ax.plot(tt[ok], rr[ok], color=GREY, lw=0.6, ls=":")
        k = np.argmax(ok * (tt > 0.9));
        if ok.any():
            j = np.where(ok)[0][len(np.where(ok)[0]) // 2]; ax.text(tt[j], rr[j], f"{e}", color=GREY, fontsize=7)
    ax.plot(th, np.full_like(th, so), color=RED, lw=0.8, ls="--")
    ax.plot(0, so, marker="*", color=RED, ms=12, clip_on=False, zorder=5); ax.text(0.04, so * 1.02, "station", color=RED, fontsize=8)
    for c, lab, col in arms:
        r = np.corrcoef(h.obs, h[c])[0, 1]; s = h[c].std(ddof=0)
        ax.plot(np.arccos(r), s, "o", color=col, ms=8, mec="k", mew=0.5, zorder=6, label=f"{lab}: r {r:.2f}, sd {s:.1f}")
    ax.set_xlabel("")
    fig.text(0.5, 0.235, "standard deviation (µg m$^{-3}$); dotted arcs: centred RMS difference", ha="center", fontsize=8.5)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=2, fontsize=7.5, frameon=False)
    save(fig, "figval1")


def figval2():
    """Which record covers which days, and in what role: FECT (training), CEA (calibration / held-out), NBRO (independent)."""
    import pandas as pd
    t = tourn(); cea = t.obs.dropna().index
    d = pd.read_parquet(KP / "data/processed/stage1_v3/dataset_v3_hourly.parquet", columns=["sensor_name", "datetime_utc", "pm25_observed"])
    d = d.dropna(subset=["pm25_observed"]); d["day"] = pd.to_datetime(d.datetime_utc).dt.tz_localize(None).dt.normalize()
    fig, ax = plt.subplots(figsize=(W1, 2.4))
    rows = []
    for i, (name, g) in enumerate(sorted(d.groupby("sensor_name"))):
        nm = name.replace("FECT_", "").replace("_TR4", "")
        days = pd.DatetimeIndex(sorted(g.day.unique())); rows.append((f"FECT {nm}", days, TEAL, "training (in-sample)"))
    cal = cea[cea <= "2021-06-30"]; ho = cea[cea > "2021-06-30"]
    rows.append(("CEA station", cal, AMBER, "calibration")); rows.append(("CEA station", ho, RED, "held-out check"))
    nb = pd.date_range("2021-01-01", "2022-12-31", freq="D")
    rows.append(("NBRO (digitised)", nb, SLATE, "independent, level"))
    labels = []; seen = set()
    for name, days, col, role in rows:
        if name not in labels: labels.append(name)
        y = labels.index(name)
        ax.vlines(days, y - 0.32, y + 0.32, color=col, lw=0.6, label=None if role in seen else role); seen.add(role)
    ax.set_yticks(range(len(labels))); ax.set_yticklabels(labels, fontsize=8.5); ax.invert_yaxis()
    ax.set_xlim(pd.Timestamp("2019-01-01"), pd.Timestamp("2024-01-01"))
    ax.axvline(pd.Timestamp("2021-07-01"), color="k", lw=0.8, ls="--")
    ax.text(pd.Timestamp("2021-07-10"), -0.75, "calibration ends", fontsize=7.5, va="bottom")
    lg = ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=4, fontsize=7.5, frameon=False)
    for l in lg.get_lines(): l.set_linewidth(3)
    fig.tight_layout(); save(fig, "figval2")


def figeng1():
    """The life of a number: result files -> generator -> claims register -> documents, with the gates that stop a build."""
    cl = _claims(); n = len(cl)
    fig, ax = _canvas(W1, 3.0)
    _rbox(ax, 0.02, 0.38, 0.19, 0.3, "white", SLATE, lw=1.5, r=0.02)
    ax.text(0.115, 0.6, "result files", ha="center", fontsize=9, weight="bold", color=SLATE)
    ax.text(0.115, 0.47, "JSON · CSV · Parquet\nwritten by one\nscript each", ha="center", va="center", fontsize=7.2)
    _rbox(ax, 0.27, 0.38, 0.19, 0.3, "white", TEAL, lw=1.5, r=0.02)
    ax.text(0.365, 0.6, "build_claims.py", ha="center", fontsize=8.5, weight="bold", color=TEAL)
    ax.text(0.365, 0.47, "one generator\nfunction per\nresult", ha="center", va="center", fontsize=7.2)
    _rbox(ax, 0.52, 0.3, 0.2, 0.46, "#FFF6E8", AMBER, lw=1.8, r=0.02)
    ax.text(0.62, 0.69, "claims register", ha="center", fontsize=9, weight="bold", color=AMBER)
    ax.text(0.62, 0.5, f"{n:,} numbers, each with\nvalue · statistic · n\nsource file · script\nledger entry",
            ha="center", va="center", fontsize=7.2)
    docs = [("thesis", "{{claim:key}}", 0.78), ("research guide", r"\claim{key}", 0.53), ("paper · summary", "tokens", 0.28)]
    for name, tok, y in docs:
        _rbox(ax, 0.79, y - 0.08, 0.19, 0.16, "white", GREEN, lw=1.4, r=0.02)
        ax.text(0.885, y + 0.025, name, ha="center", fontsize=8.5, weight="bold", color=GREEN)
        ax.text(0.885, y - 0.04, tok, ha="center", fontsize=7, family="monospace")
        _arr(ax, (0.722, 0.53), (0.788, y), GREEN, lw=1.1, ms=9)
    _arr(ax, (0.212, 0.53), (0.268, 0.53), SLATE, lw=1.3, ms=10); _arr(ax, (0.462, 0.53), (0.518, 0.53), TEAL, lw=1.3, ms=10)
    gates = [(0.365, "freshness: recompute and compare;\ndrift > 1e-9 stops the build"),
             (0.62, "unknown or unresolved token\nstops the build"),
             (0.885, "figures: provenance tracer,\nretired inputs flagged")]
    for x, t in gates:
        ax.text(x, 0.1, t, ha="center", va="center", fontsize=7, color=RED,
                bbox=dict(fc="#FBECEC", ec=RED, lw=0.8, boxstyle="round,pad=0.35"))
    ax.text(0.5, 0.95, "a number is computed once, stored once, and printed only by reference", ha="center", fontsize=9,
            style="italic", color=SLATE)
    save(fig, "figeng1")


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
