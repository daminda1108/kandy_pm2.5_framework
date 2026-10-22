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
