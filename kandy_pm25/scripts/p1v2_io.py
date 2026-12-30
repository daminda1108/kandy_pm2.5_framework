"""p1v2_io.py -- the only way to read panel PM2.5 (frozen plan 11.2 "sealing", 12.5).

load_pm() returns one city's daily site table and refuses, with SealedError:
  * every city, while the panel has no assignment.json (p1v2_assign.py): nobody can say yet which cities are discovery;
  * a confirmation-network city, until REGISTERED.json names the OSF id, a commit of this repository (code freeze) and the
    sha256 of the choice file that discovery wrote (panel/discovery/choice.json);
  * any day of the prospective year or its slip window, until after `prospective_scoring_after` (2028-06-30);
  * a file whose sha256 differs from the panel manifest, or a sealed city's file lying unsealed.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import subprocess
from pathlib import Path

import pandas as pd

import p1v2_spec as sp

P1 = Path(__file__).resolve().parents[1] / "data" / "processed" / "p1v2"
PANEL = P1 / "panel"
REGISTERED = P1 / "REGISTERED.json"
FREEZE_TAG = "p1v2-prospective-freeze"
REG_KEYS = ("osf_id", "code_freeze_hash", "discovery_hash")


class SealedError(PermissionError):
    """A read the plan does not allow yet."""


def file_name(city: str) -> str:
    """The panel builder's file name of a city."""
    return re.sub(r"[^A-Za-z0-9_+.-]", "_", city) + ".parquet"


def sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def is_commit(h: str) -> bool:
    r = subprocess.run(["git", "cat-file", "-t", h], cwd=Path(__file__).parent, capture_output=True, text=True)
    return r.returncode == 0 and r.stdout.strip() == "commit"


def is_registered(path: Path, panel: Path = PANEL) -> bool:
    """The record must point at real things: an OSF id, a commit that exists here, and the choice file as it stands now."""
    if not Path(path).exists():
        return False
    r = json.loads(Path(path).read_text(encoding="utf-8"))
    if not all(isinstance(r.get(k), str) for k in REG_KEYS):
        return False
    choice = Path(panel) / "discovery" / "choice.json"
    return bool(re.fullmatch(r"[a-z0-9]{5}", r["osf_id"]) and re.fullmatch(r"[0-9a-f]{40}", r["code_freeze_hash"])
                and choice.exists() and r["discovery_hash"] == sha256(choice) and is_commit(r["code_freeze_hash"]))


def frozen_on() -> dt.date:
    """The day the prospective freeze was tagged. It decides between the two years the plan allows."""
    r = subprocess.run(["git", "for-each-ref", "--format=%(creatordate:short)", f"refs/tags/{FREEZE_TAG}"], cwd=Path(__file__).parent,
                       capture_output=True, text=True)
    if r.returncode or not r.stdout.strip():
        raise SealedError(f"no tag {FREEZE_TAG}: the prospective year is not fixed yet")
    return dt.date.fromisoformat(r.stdout.strip())


def assert_year_open(registered: Path = REGISTERED, panel: Path = PANEL, today: dt.date | None = None, what: str = "the 2027 year") -> None:
    """PM2.5 of the prospective year may be read only after a valid registration and after the plan's scoring date."""
    w = sp.load_spec()["window"]
    if not is_registered(registered, panel):
        raise SealedError(f"{what} holds prospective days and there is no valid registration")
    if (today or dt.date.today()) <= pd.Timestamp(w["prospective_scoring_after"]).date():
        start = min(pd.Timestamp(w["prospective"][0]), pd.Timestamp(w["prospective_slip"][0]))
        raise SealedError(f"{what} holds prospective days (from {start.date()}): closed until after {w['prospective_scoring_after']}")


def load_pm(city: str, panel: Path = PANEL, registered: Path = REGISTERED, today: dt.date | None = None,
            choice_root: Path | None = None) -> pd.DataFrame:
    """choice_root: the panel whose discovery was registered, if it is not this one (the 2027 year lies in its own folder)."""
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
        if not is_registered(registered, choice_root or panel):
            raise SealedError(f"{city} is sealed until the registration is lodged ({Path(registered).name})")
    p = panel / ("daily" if role == "D" else "sealed") / name
    want = json.loads((panel / "manifest.json").read_text(encoding="utf-8"))["sha256"].get(f"daily/{name}")
    if want is None or sha256(p) != want:
        raise SealedError(f"{p.name} does not match the panel manifest")
    d = pd.read_parquet(p)
    w = sp.load_spec()["window"]
    start = min(pd.Timestamp(w["prospective"][0]), pd.Timestamp(w["prospective_slip"][0]))
    if (pd.to_datetime(d.date) >= start).any():
        assert_year_open(registered, choice_root or panel, today, city)
    return d
