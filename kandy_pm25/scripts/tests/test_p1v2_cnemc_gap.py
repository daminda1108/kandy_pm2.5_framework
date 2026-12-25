"""The China gap download: right days, resumable, and an error page or cut file is never kept."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import p1v2_fetch as pf                                                # noqa: E402

GOOD = b"date,hour,type,1001A\n20260601,0,PM2.5,10\n"


def _run(monkeypatch, tmp_path, bodies, length=None):
    calls = []

    def dl(url, dest, **kw):
        calls.append(url)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(bodies(url))
        return len(bodies(url))
    monkeypatch.setattr(pf, "RAW", tmp_path)
    monkeypatch.setattr(pf, "download", dl)
    monkeypatch.setattr(pf, "head", lambda u, **k: (200, length or len(bodies(u))))
    monkeypatch.setattr(pf, "guard", lambda: None)
    monkeypatch.setattr(pf.time, "sleep", lambda s: None)
    return pf.cnemc_gap(False), calls


def test_days_cover_the_window_end_and_its_last_hour():
    d = pf.cnemc_gap_days()
    g = d["gap"]
    assert len(g) == len(set(g)) == 45 and not set(g) & set(d["overlap"])
    assert set(pd.date_range("2026-05-22", pf.W1 + pd.Timedelta(days=1))) <= set(g)


def test_fetches_once_then_resumes(monkeypatch, tmp_path):
    st, calls = _run(monkeypatch, tmp_path, lambda u: GOOD)
    assert st == pf.DONE and len(calls) == 48
    st, calls = _run(monkeypatch, tmp_path, lambda u: GOOD)
    assert st == pf.DONE and not calls


def test_error_page_and_cut_file_are_left_pending(monkeypatch, tmp_path):
    st, _ = _run(monkeypatch, tmp_path, lambda u: b"<html>busy</html>" if "20260601" in u else GOOD)
    assert st == pf.PENDING and not (tmp_path / "cnemc_quotsoft" / "china_sites_20260601.csv").exists()
    st, _ = _run(monkeypatch, tmp_path / "b", lambda u: GOOD, length=999)
    assert st == pf.PENDING and not list((tmp_path / "b" / "cnemc_quotsoft").glob("*.csv"))


def test_runs_first_in_the_night_job():
    assert pf.ORDER[0] == "cnemc_gap" and set(pf.ORDER) == set(pf.FUNCS)
