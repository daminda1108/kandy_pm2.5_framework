"""p1v2_calendar.py -- the fireworks/festival day list of Paper 1 v2 (plan §5.1, §5.4, §8.2 R-H).

`fireworks_days.csv` is frozen at `p1v2-spec`, before any panel PM2.5 is loaded. It is generated here from customs and
calendars only (no PM): the rules below plus the lunisolar dates of the pinned `holidays` package (0.107). The test
regenerates the file and compares it byte for byte.

Rule. A fireworks night flags two LOCAL days: the evening's day ("event") and the next day ("after"), because the
burning runs past midnight and the PM2.5 of the night lands mostly in the second local day.

Columns: iso2 ("*" = every country), date, event, role (event|after), basis.

Usage:  python scripts/p1v2_calendar.py fireworks          # (re)write scripts/fireworks_days.csv
"""
from __future__ import annotations

import argparse
import os
import sys
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
FIREWORKS_CSV = HERE / "fireworks_days.csv"
RANGE = (date(2023, 7, 1), date(2028, 6, 30))
HOLIDAYS_VERSION = "0.107"
COLUMNS = ["iso2", "date", "event", "role", "basis"]

# Fixed Gregorian fireworks nights: (iso2, month, day, event, basis)
FIXED = [
    ("*", 12, 31, "new_year_eve", "Gregorian New Year's Eve: displays and private fireworks in most countries"),
    ("US", 7, 4, "independence_day", "consumer fireworks on 4 July"),
    ("CA", 7, 1, "canada_day", "fireworks on Canada Day"),
    ("FR", 7, 14, "bastille_day", "fireworks on 14 July"),
    ("GB", 11, 5, "bonfire_night", "Guy Fawkes / Bonfire Night"),
    ("NZ", 11, 5, "guy_fawkes", "Guy Fawkes; retail fireworks sale is limited to the days before 5 November"),
    ("ZA", 11, 5, "guy_fawkes", "Guy Fawkes, a customary fireworks night (municipal by-laws vary)"),
    ("CO", 12, 7, "noche_de_velitas", "Noche de las Velitas, fireworks (polvora)"),
    ("CO", 12, 24, "nochebuena", "Christmas Eve fireworks at midnight"),
    ("EC", 12, 24, "nochebuena", "Christmas Eve fireworks at midnight"),
    ("PE", 12, 24, "nochebuena", "Christmas Eve fireworks at midnight"),
    ("AR", 12, 24, "nochebuena", "Christmas Eve fireworks at midnight"),
    ("MX", 12, 24, "nochebuena", "Christmas Eve fireworks at midnight"),
    ("MX", 9, 15, "grito", "Independence eve (El Grito), fireworks"),
]

# Lunisolar nights from the pinned `holidays` package: (iso2, event, offset from lunar day 1, basis)
#   offset -1 = New Year's Eve, +4 = 5th day (Po Wu), +14 = Lantern Festival (15th day of the 1st month).
LUNAR = [
    ("CN", "lunar_new_year_eve", -1, "Spring Festival eve fireworks"),
    ("CN", "po_wu", 4, "5th day of the 1st month (Po Wu), fireworks for the God of Wealth"),
    ("CN", "lantern_festival", 14, "Lantern Festival, 15th day of the 1st month"),
    ("TW", "lunar_new_year_eve", -1, "Lunar New Year eve fireworks"),
    ("TW", "lantern_festival", 14, "Lantern Festival (incl. Yanshui beehive fireworks)"),
    ("HK", "lunar_new_year_eve", -1, "Lunar New Year eve"),
    ("VN", "lunar_new_year_eve", -1, "Tet eve fireworks (public displays)"),
]
# Diwali night (Lakshmi Puja) from the pinned package, per country
DIWALI = [("IN", "Diwali night"), ("TT", "Divali night"), ("ZA", "Diwali, a customary fireworks night")]


def _holidays():
    import holidays
    if holidays.__version__ != HOLIDAYS_VERSION:
        raise RuntimeError(f"holidays {holidays.__version__} != pinned {HOLIDAYS_VERSION}")
    return holidays


def _lunar_day1(years) -> list[date]:
    """Lunar New Year day 1 from the CN calendar of the pinned package (same day in TW/HK/VN for 2023-2028)."""
    h = _holidays().country_holidays("CN", years=years, language="en_US")
    days = sorted({d for d, n in h.items() if "spring festival" in n.lower() and "observed" not in n.lower()})
    firsts = [d for d in days if d - timedelta(days=1) not in days]
    return firsts


def _diwali(iso: str, years) -> list[date]:
    hol = _holidays()
    if iso == "ZA":                     # the ZA calendar has no Diwali holiday: use India's date
        iso = "IN"
    h = hol.country_holidays(iso, years=years, language="en_US")
    return sorted(d for d, n in h.items() if n.lower().startswith(("diwali", "divali")) and "observed" not in n.lower())


def build_fireworks_days() -> pd.DataFrame:
    years = range(RANGE[0].year - 1, RANGE[1].year + 2)
    nights = []                                         # (iso2, night date, event, basis)
    for y in years:
        for iso, m, d, ev, basis in FIXED:
            nights.append((iso, date(y, m, d), ev, basis))
    day1 = _lunar_day1(list(years))
    for d1 in day1:
        for iso, ev, off, basis in LUNAR:
            nights.append((iso, d1 + timedelta(days=off), ev, basis))
    for iso, basis in DIWALI:
        for d in _diwali(iso, list(years)):
            nights.append((iso, d, "diwali", basis))
    rows = []
    for iso, d, ev, basis in nights:
        rows.append((iso, d, ev, "event", basis))
        rows.append((iso, d + timedelta(days=1), ev, "after", basis))
    df = pd.DataFrame(rows, columns=COLUMNS)
    df = df[(df.date >= RANGE[0]) & (df.date <= RANGE[1])]
    df["date"] = pd.to_datetime(df.date).dt.strftime("%Y-%m-%d")
    df = df.drop_duplicates().sort_values(["iso2", "date", "event", "role"]).reset_index(drop=True)
    if df.duplicated(["iso2", "date", "event"]).any():
        raise AssertionError("one event flags a day twice")
    return df


def write_fireworks(path: Path = FIREWORKS_CSV) -> Path:
    df = build_fireworks_days()
    tmp = path.with_suffix(".csv.tmp")
    df.to_csv(tmp, index=False, lineterminator="\n")
    os.replace(tmp, path)                               # gotcha #81: never truncate in place
    return path


def load_fireworks(path: Path = FIREWORKS_CSV) -> pd.DataFrame:
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def fireworks_flag(iso2: str, dates, table: pd.DataFrame | None = None) -> pd.Series:
    """1 on a flagged local day for this country (its own rows plus the '*' rows), else 0."""
    t = load_fireworks() if table is None else table
    days = set(t.loc[t.iso2.isin([iso2, "*"]), "date"])
    d = pd.to_datetime(pd.Series(dates)).dt.strftime("%Y-%m-%d")
    return d.isin(days).astype(int)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["fireworks"])
    a = ap.parse_args(argv)
    if a.cmd == "fireworks":
        p = write_fireworks()
        print(f"wrote {p} ({len(load_fireworks(p))} rows)")


if __name__ == "__main__":
    sys.exit(main())
