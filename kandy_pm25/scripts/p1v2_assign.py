"""p1v2_assign.py -- discovery (D) or confirmation (Cn) per network, branch and count rules (frozen plan 12.1, 9.1, 4).
Metadata and the freshness ledger only: no PM2.5 value is read, not even when files are sealed.

  1. a network with a scored city goes to D, unless its scored cities are <= 20 % of its P1 cities (fallback);
  2. the eligible networks (untouched, fallback) may top D up to ~40 % of all networks: 10,000 seeded draws, the first
     balanced one is taken, else the best one with "balance failed". No top-up if forced D holds >= 40 % of P3 cities;
  3. scored cities of a fallback network that lands in Cn are `excluded` from the in-window Cn check, not from the 2027
     year of Branch B, which runs on every city;
  4. branch A or B, panel contingencies and the count rules that need no PM2.5.

Readings where the plan is silent (docs/p1v2_loaders_ledger_2026-12-23.md section 10):
  * scored share: over all the network's P1 cities, cap excess included; every other count is after the cap;
  * balance: a category's networks in Cn differ from the share expected by <= 1 network, or by <= 10 points. A network
    takes the most frequent category of its capped P1 cities. The same test runs when nothing was left to draw;
  * region = World Bank region (the list that also gives the income group); Koeppen 1991-2020 at the city's mean site.

  python scripts/p1v2_assign.py build [--panel DIR]    writes assignment.json (once)
  python scripts/p1v2_assign.py seal  [--panel DIR]    moves the daily files of every non-D city to panel/sealed/
"""
from __future__ import annotations

import argparse
import io
import json
import os
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p1v2_io as pio                                                           # noqa: E402
import p1v2_ledger as pl                                                        # noqa: E402
import p1v2_spec as sp                                                          # noqa: E402

P1 = Path(__file__).resolve().parents[1] / "data" / "processed" / "p1v2"
D_SHARE, DRAWS, SEED = 0.40, 10_000, 20261218
TOL_NETWORKS, TOL_SHARE = 1.0, 0.10
STRATA = ("region", "koppen", "tropical", "income", "has_p3")
KOPPEN = "1991_2020/koppen_geiger_0p00833333.tif"


# ── balance ───────────────────────────────────────────────────────────────────────────────────
def imbalance(nets: pd.DataFrame, cn: np.ndarray) -> float:
    """Worst category deviation of Cn from all networks, in units of the allowance (<= 1 passes)."""
    n_cn = int(cn.sum())
    if n_cn == 0:
        return float("inf")
    worst = 0.0
    for s in STRATA:
        for v in nets[s].unique():
            has = (nets[s] == v).to_numpy()
            dev = abs((has & cn).sum() - n_cn * has.mean())
            worst = max(worst, min(dev / TOL_NETWORKS, dev / n_cn / TOL_SHARE))
    return float(worst)


def network_table(P: pd.DataFrame, status: pd.Series) -> pd.DataFrame:
    """One row per network from the capped P1 cities."""
    def most(x):
        return x.value_counts().sort_index().idxmax()                           # ties: alphabetical
    n = P.groupby("network").agg(p1=("city", "size"), p3=("k_city", lambda k: int((k >= 3).sum())),
                                 region=("region", most), koppen=("koppen", most), tropical=("tropical", most),
                                 income=("income", most)).reset_index().sort_values("network", ignore_index=True)
    n["has_p3"] = n.p3 > 0
    n["status"] = n.network.map(status)
    return n


# ── the assignment ────────────────────────────────────────────────────────────────────────────
def assign(M: pd.DataFrame, scored: pd.DataFrame, draws: int = DRAWS, seed: int = SEED) -> dict:
    """M: city, network, primary, k_city, region, koppen, tropical, income (all panel cities).
    scored: city, scored (bool), for the same cities."""
    M = M.merge(scored[["city", "scored"]], on="city", how="left", validate="1:1")
    if M.scored.isna().any():
        raise ValueError(f"cities without a ledger row: {M[M.scored.isna()].city.tolist()[:10]}")
    M["scored"] = M.scored.astype(bool)
    Q = M[M.k_city >= 1]
    if Q[list(("region", "koppen", "tropical", "income"))].isna().any().any():
        raise ValueError("a P1 city has no region, climate or income class")
    g = Q.groupby("network").scored.agg(["sum", "size"])
    status = pd.Series(np.where(g["sum"] == 0, "untouched",
                                np.where(g["sum"] / g["size"] <= pl.FALLBACK_SHARE, "fallback", "forced_D")), g.index)
    P = Q[Q.primary]
    N = network_table(P, status)
    forced = (N.status == "forced_D").to_numpy()
    elig = np.flatnonzero(~forced)
    p3_forced = N.p3[forced].sum() / N.p3.sum() if N.p3.sum() else 0.0
    n_more = 0 if p3_forced >= D_SHARE else int(np.clip(round(D_SHARE * len(N)) - forced.sum(), 0, len(elig)))
    best, n_tried = None, 0
    if n_more in (0, len(elig)):
        d = forced.copy()
        d[elig[:n_more]] = True
        best = (imbalance(N, ~d), d)
    else:
        rng = np.random.default_rng(seed)
        for n_tried in range(1, draws + 1):
            d = forced.copy()
            d[rng.choice(elig, n_more, replace=False)] = True
            b = imbalance(N, ~d)
            if best is None or b < best[0]:
                best = (b, d)
            if b <= 1 + 1e-9:
                break
    N["role"] = np.where(best[1], "D", "Cn")
    role = dict(zip(N.network, N.role))
    # a network with no capped P1 city has no role; its cities stay sealed and unused
    cities = {r.city: ("excluded" if r.network not in role or (role[r.network] == "Cn" and r.scored)
                       else role[r.network]) for r in M.itertuples()}
    P = P.assign(role=P.city.map(cities))
    cn = P[P.role == "Cn"]
    ok = bool(best[0] <= 1 + 1e-9)
    branch = sp.branch_rule(cn.network.nunique(), len(cn), ok)
    conf = cn if branch == "A" else P                       # B: the 2027 year, on all networks and cities (9.1)

    def nets(x, k):
        return int(x[x.k_city >= k].network.nunique())
    fam = sp.confirmatory_family(branch, nets(conf, 1), nets(conf, 3), nets(cn, 1), 1.0, nets(cn, 1))
    st = fam["status"]
    if branch == "B":
        st["H-M1"] = "decided on D (power rule)"
    return dict(
        branch=branch, balance=dict(ok=ok, worst=None if not np.isfinite(best[0]) else round(best[0], 3), draws=n_tried,
                                    drawn_to_D=n_more, forced_share_of_p3=round(float(p3_forced), 3)),
        cn=dict(networks=sorted(cn.network.unique()), cities=len(cn), p3_networks=nets(cn, 3),
                regions=cn.drop_duplicates("network").region.value_counts().to_dict(),
                tropical_share=round(float(cn.tropical.mean()), 3) if len(cn) else None),
        confirmation=dict(networks=nets(conf, 1), cities=len(conf), p3_networks=nets(conf, 3)),
        contingencies=sp.panel_contingencies(nets(conf, 5), nets(conf, 8), int((conf.k_city >= 8).sum())),
        hypotheses=st, family2=fam["family2"], networks=N.to_dict("records"), cities=cities, seed=seed)


# ── attributes from disk ──────────────────────────────────────────────────────────────────────
def world_bank() -> pd.DataFrame:
    """ISO2 -> World Bank region and FY2026 income group, read without openpyxl."""
    import xml.etree.ElementTree as ET
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    z = zipfile.ZipFile(P1 / "raw" / "worldbank" / "CLASS_FY2026.xlsx")
    ss = ["".join(t.text or "" for t in si.iter(f"{{{ns['m']}}}t"))
          for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", ns)]
    rows = []
    for r in ET.fromstring(z.read("xl/worksheets/sheet1.xml")).iterfind(".//m:row", ns):
        d = {}
        for c in r.findall("m:c", ns):
            v = c.find("m:v", ns)
            if v is not None:
                d[c.get("r")[0]] = ss[int(v.text)] if c.get("t") == "s" else v.text
        rows.append(d)
    h = rows[0]
    if (h.get("B"), h.get("C"), h.get("D")) != ("Code", "Region", "Income group"):
        raise ValueError(f"unexpected World Bank header {h}")
    W = pd.DataFrame(rows[1:]).rename(columns={"B": "iso3", "C": "region", "D": "income"})
    J = json.loads((P1 / "raw" / "worldbank" / "NY.GDP.PCAP.PP.KD.json").read_text(encoding="utf-8"))
    recs = J[1] if isinstance(J, list) and len(J) == 2 and isinstance(J[1], list) else J
    iso = {r["countryiso3code"]: r["country"]["id"] for r in recs if r.get("countryiso3code")}
    iso["TWN"] = "TW"                                                          # the GDP series has no Taiwan
    W["iso"] = W.iso3.map(iso)
    return W.dropna(subset=["iso", "region", "income"]).drop_duplicates("iso").set_index("iso")[["region", "income"]]


def koppen(lat, lon) -> list:
    """Main class A-E of the 1 km cell (Beck et al. 2023, 1991-2020). A mean site over water (Boston, Dalian) takes the
    nearest land cell within 20 cells; None if there is none."""
    import rasterio
    z = zipfile.ZipFile(P1 / "raw" / "koppen" / "koppen_geiger_tif.zip")
    with rasterio.open(io.BytesIO(z.read(KOPPEN))) as src:
        a, v = src.read(1), []
        for y, x in zip(lat, lon):
            r, c = src.index(x, y)
            r0, c0 = max(r - 20, 0), max(c - 20, 0)
            w = a[r0:r + 21, c0:c + 21]
            i, j = np.nonzero(w)
            k = np.argmin((i + r0 - r) ** 2 + ((j + c0 - c) * np.cos(np.radians(y))) ** 2) if len(i) else None
            v.append(0 if k is None else int(w[i[k], j[k]]))
    return [next((c for c, hi in (("A", 3), ("B", 7), ("C", 16), ("D", 28), ("E", 30)) if 0 < x <= hi), None) for x in v]


def attributes(C: pd.DataFrame) -> pd.DataFrame:
    """C: city, iso, lat, lon -> + region, income, koppen, tropical."""
    C = C.join(world_bank(), on="iso")
    C["koppen"] = koppen(C.lat, C.lon)
    C["tropical"] = np.where(C.koppen.isna(), None, C.koppen == "A")
    return C


# ── is everything of the same date? ───────────────────────────────────────────────────────────
def check_current(panel: Path, evidence: Path, manifest_time: float | None = None) -> None:
    """The truth partitions must come from this panel, and the freshness ledger must have been scanned after it was built and
    after every result file that lies on disk (code review M16)."""
    P = json.loads((panel / "partitions.json").read_text(encoding="utf-8"))
    for n, h in P.get("made_from", {"manifest.json": ""}).items():
        if pio.sha256(panel / n) != h:
            raise SystemExit(f"{n} changed after the truth partitions were drawn: run p1v2_truth.py build again")
    M = pd.read_csv(panel / "membership.csv")
    C = pd.read_csv(panel / "cities.csv", keep_default_na=False, na_values=[""])
    if set(M.city) != set(C[C.fail.isin(["", "cap_excess"]) | C.fail.isna()].city):
        raise SystemExit("membership.csv and cities.csv name different cities: run p1v2_truth.py build again")
    if not evidence.exists():
        raise SystemExit("no freshness ledger: run p1v2_ledger.py scan")
    t = evidence.stat().st_mtime
    if t < (panel / "manifest.json").stat().st_mtime:
        raise SystemExit("the freshness ledger is older than the panel: run p1v2_ledger.py scan again")
    late = pl.newer_than(t)
    if late:
        raise SystemExit(f"{len(late)} result files are newer than the freshness ledger, e.g. {late[:3]}: run p1v2_ledger.py scan again")


# ── sealing ───────────────────────────────────────────────────────────────────────────────────
def seal(panel: Path) -> int:
    """Move the daily file of every city that is not discovery to sealed/. Only names are used; repeatable."""
    loose = sorted(str(d) for d in panel.parent.glob("panel_*/daily") if any(d.glob("*.parquet")))
    if loose:
        raise SystemExit(f"earlier trial panels still hold readable daily tables: {loose}. Move or delete them, then seal")
    roles = json.loads((panel / "assignment.json").read_text(encoding="utf-8"))["cities"]
    known = {pio.file_name(c) for c in roles}
    stray = sorted(f.name for f in (panel / "daily").glob("*.parquet") if f.name not in known)
    if stray:
        raise SystemExit(f"daily files outside the assignment: {stray[:10]}")
    (panel / "sealed").mkdir(exist_ok=True)
    n = 0
    for c, r in roles.items():
        src, dst = panel / "daily" / pio.file_name(c), panel / "sealed" / pio.file_name(c)
        if r != "D" and src.exists():
            if dst.exists():
                raise SystemExit(f"{dst.name} exists both sealed and unsealed")
            os.replace(src, dst)
            n += 1
    return n


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build", "seal"])
    ap.add_argument("--panel", type=Path, default=P1 / "panel")
    a = ap.parse_args()
    out = a.panel / "assignment.json"
    if a.cmd == "seal":
        print(f"sealed {seal(a.panel)} files")
        return 0
    if out.exists():
        raise SystemExit("assignment.json exists: the assignment is made once")
    if not (a.panel / "membership.csv").exists():
        raise SystemExit(f"no membership.csv in {a.panel}: run p1v2_truth.py build first")
    check_current(a.panel, pl.OUT / "evidence.csv")
    M = pd.read_csv(a.panel / "membership.csv")
    C = pd.read_csv(a.panel / "cities.csv", keep_default_na=False, na_values=[""])[["city", "iso", "lat", "lon"]]
    M = attributes(M.merge(C, on="city", how="left", validate="1:1"))
    led, _ = pl.match(M, pd.read_csv(pl.OUT / "evidence.csv"))
    res = {r: assign(M, led.rename(columns={c: "scored"})) for r, c in
           (("qc_ok", "scored_qc_ok"), ("strict", "scored_strict"))}
    A = res["qc_ok"]
    A["strict_reading_same_roles"] = res["strict"]["cities"] == A["cities"]
    pio_text = json.dumps(A, indent=1, default=lambda x: x.item())
    t = out.with_name(out.name + ".tmp")
    t.write_text(pio_text, encoding="utf-8", newline="\n")
    os.replace(t, out)
    print(json.dumps({k: v for k, v in A.items() if k not in ("cities", "networks")}, indent=1, default=lambda x: x.item()))
    print("next: p1v2_assign.py seal")
    return 0


if __name__ == "__main__":
    sys.exit(main())
