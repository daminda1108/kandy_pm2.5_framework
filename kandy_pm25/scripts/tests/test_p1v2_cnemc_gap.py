"""The China gap download: right days, resumable, and an error page or cut file is never kept."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import p1v2_fetch as pf                                                # noqa: E402
import p1v2_panel as pp                                                # noqa: E402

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
    allday = g + d["overlap"] + d["thin"]
    assert len(d["thin"]) == 22 and len(allday) == len(set(allday)) == 70
    assert set(pd.date_range("2026-05-22", pf.W1 + pd.Timedelta(days=1))) <= set(g)


def test_fetches_once_then_resumes(monkeypatch, tmp_path):
    st, calls = _run(monkeypatch, tmp_path, lambda u: GOOD)
    assert st == pf.DONE and len(calls) == 70
    st, calls = _run(monkeypatch, tmp_path, lambda u: GOOD)
    assert st == pf.DONE and not calls


def test_error_page_and_cut_file_are_left_pending(monkeypatch, tmp_path):
    st, _ = _run(monkeypatch, tmp_path, lambda u: b"<html>busy</html>" if "20260601" in u else GOOD)
    assert st == pf.PENDING and not (tmp_path / "cnemc_quotsoft" / "china_sites_20260601.csv").exists()
    st, _ = _run(monkeypatch, tmp_path / "b", lambda u: GOOD, length=999)
    assert st == pf.PENDING and not list((tmp_path / "b" / "cnemc_quotsoft").glob("*.csv"))


def test_runs_first_in_the_night_job():
    assert pf.ORDER[0] == "cnemc_gap" and set(pf.ORDER) == set(pf.FUNCS)


# ── the marked fill (Amendment 6) ─────────────────────────────────────────────────────────────
def _hours(day0, n):
    return pd.date_range(day0, periods=n, freq="h")


def _archive(raw, month, t, stations=("1A", "2A"), base=10.0):
    d = pd.concat([pd.DataFrame({"station_id": s, "lat": 30.0 + i, "lon": 104.0, "pm25": base + t.hour * 1.0, "o3": 50.0,
                                 "datetime_utc": t.tz_localize("UTC")}) for i, s in enumerate(stations)])
    d.to_parquet(raw / f"{month}.parquet")
    return d


def _second(gap, day, cols=("1A", "2A", "9X"), add=100.0, hours=range(24)):
    r = [[day, h, "PM2.5"] + [add + h] * len(cols) for h in hours] + [[day, h, "AQI"] + [7] * len(cols) for h in hours]
    pd.DataFrame(r, columns=["date", "hour", "type", *cols]).to_csv(gap / f"china_sites_{day}.csv", index=False)


def _setup(monkeypatch, tmp_path):
    raw, gap = tmp_path / "raw", tmp_path / "gap"
    raw.mkdir()
    gap.mkdir()
    monkeypatch.setattr(pp, "CNEMC_RAW", raw)
    monkeypatch.setattr(pp, "CNEMC_GAP", gap)
    monkeypatch.setattr(pp, "CACHE", tmp_path / "cache")
    return raw, gap


def test_fill_adds_only_absent_hours_and_marks_them(monkeypatch, tmp_path):
    raw, gap = _setup(monkeypatch, tmp_path)
    t = _hours("2026-05-01", 24 * 21 + 16)                              # ours stops on 22 May at 15:00
    d = _archive(raw, "2026-05", t)
    d.loc[(d.station_id == "1A") & (d.datetime_utc == pd.Timestamp("2026-05-20 05:00", tz="UTC")), "pm25"] = np.nan
    d.to_parquet(raw / "2026-05.parquet")
    for day in ("20260520", "20260522", "20260523"):
        _second(gap, day)
    m = pp._cnemc_month("2026-05")
    x = m[m.fill.astype(bool)]
    assert set(x.station_id) == {"1A", "2A"}                            # 9X has no position: left out
    assert x.datetime_utc.min() == pd.Timestamp("2026-05-22 16:00", tz="UTC")
    assert len(x) == 2 * (8 + 24) and not m.duplicated(["station_id", "datetime_utc"]).any()
    blank = m[(m.station_id == "1A") & (m.datetime_utc == pd.Timestamp("2026-05-20 05:00", tz="UTC"))]
    assert len(blank) == 1 and blank.pm25.isna().all()                  # our blank stays blank
    _, D, _ = pp.cnemc_pass(["2026-05"])
    g = D[D.site_id == "cnemc:1A"].set_index("date")
    assert g.n_fill[pd.Timestamp("2026-05-21")] == 0
    assert (g.n_fill[pd.Timestamp("2026-05-22")], g.n_hours[pd.Timestamp("2026-05-22")]) == (9, 24)
    assert bool(g.complete[pd.Timestamp("2026-05-22")])
    # hours 1..15 are ours (10+h), 16..23 and the next 00:00 are the second copy's (100+h)
    want = np.mean([10 + h for h in range(1, 16)] + [100 + h for h in range(16, 24)] + [100])
    assert np.isclose(g.pm25[pd.Timestamp("2026-05-22")], want)


def test_month_without_our_file_is_built_and_positioned_from_the_month_before(monkeypatch, tmp_path):
    raw, gap = _setup(monkeypatch, tmp_path)
    _archive(raw, "2026-05", _hours("2026-05-01", 24 * 31))
    _second(gap, "20260630")
    _second(gap, "20260701")                                            # only its 00:00 belongs to June
    S, D, _ = pp.cnemc_pass(["2026-05", "2026-06"])
    j = D[(D.site_id == "cnemc:1A") & (D.date >= "2026-06-01")].set_index("date")
    # the 00:00 stamp of the 30th is the last hour of the 29th
    assert j.n_hours.to_dict() == {pd.Timestamp("2026-06-29"): 1, pd.Timestamp("2026-06-30"): 24}
    assert (j.n_fill == j.n_hours).all()
    assert S.set_index("site_id").lat["cnemc:2A"] == 31.0


def test_fill_off_and_legacy_leave_the_archive_alone(monkeypatch, tmp_path):
    raw, gap = _setup(monkeypatch, tmp_path)
    _archive(raw, "2026-05", _hours("2026-05-01", 24 * 10))
    _second(gap, "20260520")
    on = pp._cnemc_key()
    monkeypatch.setattr(pp, "CNEMC_FILL", False)
    assert "fill" not in pp._cnemc_month("2026-05") and pp._LEGACY["CNEMC_FILL"] is False
    assert "fill" in on and "fill" not in pp._cnemc_key()               # another cache key: never mixed


def test_new_or_changed_second_copy_rebuilds_the_cache(monkeypatch, tmp_path):
    raw, gap = _setup(monkeypatch, tmp_path)
    _archive(raw, "2026-05", _hours("2026-05-01", 24 * 19 + 1))
    _, D, _ = pp.cnemc_pass(["2026-05"])
    assert D.n_fill.sum() == 0
    _second(gap, "20260521")
    _, D, _ = pp.cnemc_pass(["2026-05"])
    assert D.n_fill.sum() == 2 * 24
