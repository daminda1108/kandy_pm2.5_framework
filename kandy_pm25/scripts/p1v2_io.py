"""p1v2_io.py -- the only way to read panel PM2.5 (frozen plan 11.2 "sealing", 12.5).

load_pm() returns one city's daily site table and refuses, with SealedError:
  * every city, while the panel has no assignment.json (p1v2_assign.py): nobody can say yet which cities are discovery;
  * a confirmation-network city, until REGISTERED.json names the OSF id and the code-freeze and discovery hashes;
  * any day of the prospective year or its slip window, until after `prospective_scoring_after` (2028-06-30);
  * a file whose sha256 differs from the panel manifest, or a sealed city's file lying unsealed.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
from pathlib import Path

import pandas as pd

import p1v2_spec as sp

P1 = Path(__file__).resolve().parents[1] / "data" / "processed" / "p1v2"
PANEL = P1 / "panel"
REGISTERED = P1 / "REGISTERED.json"
REG_KEYS = ("osf_id", "code_freeze_hash", "discovery_hash")


class SealedError(PermissionError):
    """A read the plan does not allow yet."""


def file_name(city: str) -> str:
    """The panel builder's file name of a city."""
    return re.sub(r"[^A-Za-z0-9_+.-]", "_", city) + ".parquet"


def is_registered(path: Path) -> bool:
    if not Path(path).exists():
        return False
    r = json.loads(Path(path).read_text(encoding="utf-8"))
    return all(isinstance(r.get(k), str) and r[k].strip() for k in REG_KEYS)


def load_pm(city: str, panel: Path = PANEL, registered: Path = REGISTERED, today: dt.date | None = None) -> pd.DataFrame:
    panel = Path(panel)
    af = panel / "assignment.json"
    if not af.exists():
        raise SealedError(f"{panel} has no assignment.json: run p1v2_assign.py before reading any PM2.5")
    role = json.loads(af.read_text(encoding="utf-8"))["cities"].get(city)
    if role is None:
        raise KeyError(f"{city} is not in the assignment")
    name = file_name(city)
    if role != "D":
        if (panel / "daily" / name).exists():
            raise SealedError(f"{city} is not a discovery city but its file is unsealed: run p1v2_assign.py seal")
        if not is_registered(registered):
            raise SealedError(f"{city} is sealed until the registration is lodged ({Path(registered).name})")
    p = panel / ("daily" if role == "D" else "sealed") / name
    want = json.loads((panel / "manifest.json").read_text(encoding="utf-8"))["sha256"].get(f"daily/{name}")
    if want is None or hashlib.sha256(p.read_bytes()).hexdigest() != want:
        raise SealedError(f"{p.name} does not match the panel manifest")
    d = pd.read_parquet(p)
    w = sp.load_spec()["window"]
    start = min(pd.Timestamp(w["prospective"][0]), pd.Timestamp(w["prospective_slip"][0]))
    if (today or dt.date.today()) <= pd.Timestamp(w["prospective_scoring_after"]).date() \
            and (pd.to_datetime(d.date) >= start).any():
        raise SealedError(f"{city} holds prospective days (from {start.date()}): closed until after "
                          f"{w['prospective_scoring_after']}")
    return d
