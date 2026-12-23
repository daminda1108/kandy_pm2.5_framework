"""Supplementary city sets of p1v2_fetch2.py: separate outputs, main set untouched, drained in the same run."""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import p1v2_fetch2 as f  # noqa: E402

needs_lists = pytest.mark.skipif(not (f.P1 / "candidate_centres_add13.csv").exists()
                                 or not (f.STATIC / "uc_polygons_add13.geojson").exists(), reason="local lists absent")


def test_year_units_cover_the_same_period_as_quarters():
    q = [f.month_bounds(u) for u in f.month_units()]
    with f.use_set("add13"):
        y = [f.month_bounds(u) for u in f.month_units()]
        months = [m for u in f.month_units() for m in f.unit_months(u)]
    assert all(a[1] == b[0] for a, b in zip(y, y[1:]))
    assert (y[0][0], y[-1][1]) == (q[0][0], q[-1][1])
    assert months == [p.strftime("%Y%m") for p in f.MONTHS]


def test_use_set_restores_after_an_error():
    with pytest.raises(RuntimeError):
        with f.use_set("add13"):
            assert f.sfx() == "_add13"
            raise RuntimeError
    assert f.sfx() == ""


@needs_lists
def test_sets_do_not_share_cities_or_folders():
    t0, r0 = f.geometry()
    C0 = f.centres()
    with f.use_set("add13"):
        t1, r1 = f.geometry()
        C = f.centres()
    assert (t0, t1) == ("ucdb", "ucdb_add13") and len(r1) == 13
    assert not {r["cand_id"] for r in r0} & {r["cand_id"] for r in r1}
    n, w, so, e = f.DS_AREA                          # the shared ERA5 / GFAS band holds every centre + 3 degrees
    for L in (C0, C):
        assert (L.lat + 3 <= n).all() and (L.lat - 3 >= so).all() and (w, e) == (-180, 180)
    assert f.geometry()[0] == "ucdb"


@needs_lists
def test_drain_waits_for_supplementary_exports(monkeypatch):
    """The main items are finished; the drain must keep polling until the added cities' exports have landed."""
    polls, seen = {"n": 0}, set()

    def item(name):
        def run(dry):
            seen.add((name, f.sfx()))
            if name == "era5" and f.sfx():
                polls["n"] += 1
                f.INFLIGHT["era5" + f.sfx()] = 0 if polls["n"] >= 3 else 2
                return f.DONE if polls["n"] >= 3 else f.PENDING
            return f.DONE
        return run
    for k in f.GEE_ITEMS + f.DS_ITEMS + ["aggregate"]:
        monkeypatch.setitem(f.FUNCS, k, item(k))
    monkeypatch.setattr(f, "INFLIGHT", {})
    monkeypatch.setattr(f, "guard", lambda: None)
    monkeypatch.setattr(f.time, "sleep", lambda s: None)
    monkeypatch.setattr(f.night_guard, "remaining", lambda: 1e9)
    assert f.gee_drain(False) == f.DONE
    assert polls["n"] == 3
    assert ("aggregate", "_add13") in seen and ("cams_glob_ant", "_add13") not in seen


def test_supplement_runs_in_the_nightly_order_before_the_drain():
    assert f.ORDER.index("ucdb") < f.ORDER.index("supplement") < f.ORDER.index("gee_drain")
    assert all(k in f.FUNCS for k in f.SUPP_ITEMS)


def test_cds_and_ads_requests_are_few_and_gap_free(monkeypatch):
    got = {}

    class Jobs:
        def __init__(self, name, url, coll, units, folder=None, queued=None):
            got[name] = units

        def run(self, dry):
            return f.DONE
    monkeypatch.setattr(f, "DsJobs", Jobs)
    f.era5_pl(False), f.gfas(False), f.cams_overlap(False)
    months = [f"{r['year'][0]}{m}" for r, _ in got["era5_pl"].values() for m in r["month"]]
    assert months == [p.strftime("%Y%m") for p in f.MONTHS] and len(got["era5_pl"]) == 14
    days = [d for r, _ in got["gfas"].values() for d in pd.date_range(*r["date"][0].split("/"))]
    assert days == list(pd.date_range(f.W0 - pd.Timedelta(days=31), f.W1)) and len(got["gfas"]) <= 8
    days = [d for r, _ in got["cams_overlap"].values() for d in pd.date_range(*r["date"][0].split("/"))]
    assert days == list(pd.date_range("2025-06-01", "2026-05-11")) and len(got["cams_overlap"]) == 12
    assert "cams_overlap" in f.DS_ITEMS and "cams_overlap" not in f.SUPP_ITEMS                # global: fetched once


def test_job_queue_never_exceeds_its_limit(monkeypatch, tmp_path):
    n = {"sub": 0}

    class R:
        status = "accepted"

        def __init__(self, i):
            self.request_id = str(i)

    class C:
        def submit(self, coll, req):
            n["sub"] += 1
            return R(n["sub"])

        def get_remote(self, i):
            return R(i)
    monkeypatch.setattr(f, "RAW", tmp_path)
    monkeypatch.setattr(f, "ds_client", lambda url: C())
    monkeypatch.setattr(f, "guard", lambda: None)
    units = {f"u{i}": ({}, tmp_path / f"{i}.nc") for i in range(5)}
    for _ in range(3):
        assert f.DsJobs("x", "", "c", units, "x_global", queued=1).run(False) == f.PENDING
    assert n["sub"] == 1 and (tmp_path / "x_global" / "jobs.json").exists()
