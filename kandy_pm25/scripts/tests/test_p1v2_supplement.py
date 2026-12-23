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
def test_sets_do_not_share_cities_folders_or_boxes():
    t0, r0 = f.geometry()
    b0 = f.regional_boxes()
    with f.use_set("add13"):
        t1, r1 = f.geometry()
        b1 = f.regional_boxes()
        C = f.centres()
    assert (t0, t1) == ("ucdb", "ucdb_add13") and len(r1) == 13
    assert not {r["cand_id"] for r in r0} & {r["cand_id"] for r in r1}
    assert not set(b0.box) & set(b1.box)
    B = pd.concat([b0, b1])
    for c in C.itertuples():                       # every added city has a weather box with the 3-degree margin
        assert ((B.north >= c.lat + 3) & (B.south <= c.lat - 3) & (B.west <= c.lon - 3) & (B.east >= c.lon + 3)).any()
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
