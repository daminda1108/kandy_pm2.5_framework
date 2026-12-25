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
            if name == "era5" and f.sfx() == "_add13":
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
        def __init__(self, name, url, coll, units, folder=None, superseded=None):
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
    monkeypatch.setattr(f, "host_up", lambda url: True)
    monkeypatch.setattr(f, "guard", lambda: None)
    units = {f"u{i}": ({}, tmp_path / f"{i}.nc") for i in range(5)}
    for _ in range(3):
        assert f.DsJobs("x", "", "c", units, "x_global").run(False) == f.PENDING
    assert n["sub"] == 1 and (tmp_path / "x_global" / "jobs.json").exists()


def _fake_store(monkeypatch, tmp_path, status="accepted", why=""):
    calls = {"submit": 0, "deleted": []}

    class R:
        def __init__(self, i):
            self.request_id, self.status = str(i), status

        def get_results(self):
            raise RuntimeError(why)

        def delete(self):
            calls["deleted"].append(self.request_id)

    class C:
        def submit(self, coll, req):
            calls["submit"] += 1
            return R(calls["submit"])

        def get_remote(self, i):
            return R(i)
    monkeypatch.setattr(f, "RAW", tmp_path)
    monkeypatch.setattr(f, "ds_client", lambda url: C())
    monkeypatch.setattr(f, "host_up", lambda url: True)
    monkeypatch.setattr(f, "guard", lambda: None)
    monkeypatch.setattr(f, "INFLIGHT", {})
    monkeypatch.setattr(f, "DS_HOLD", {})
    return calls


def test_queue_full_holds_back_resubmission_but_keeps_polling(monkeypatch, tmp_path):
    calls = _fake_store(monkeypatch, tmp_path, "rejected", "Maximum number queued requests for this dataset")
    now = {"t": 1000.0}
    monkeypatch.setattr(f.time, "time", lambda: now["t"])
    units = {"a": ({}, tmp_path / "a.nc"), "b": ({}, tmp_path / "b.nc")}

    def run():
        return f.DsJobs("x", "", "c", units).run(False)
    for _ in range(20):
        assert run() == f.PENDING
        assert f.inflight("x") >= 1
    assert calls["submit"] == 1
    now["t"] += f.DS_HOLD_S + 1
    run()
    assert calls["submit"] == 2


def test_unreachable_host_is_skipped_quickly_and_keeps_its_jobs(monkeypatch, tmp_path):
    calls = _fake_store(monkeypatch, tmp_path)
    monkeypatch.setattr(f, "host_up", lambda url: False)
    f.write_json(tmp_path / "x" / "jobs.json", {"_fails": {}, "a": "id-a"})
    units = {"a": ({}, tmp_path / "a.nc")}
    assert f.DsJobs("x", "https://h.example/api", "c", units).run(False) == f.PENDING
    assert calls["submit"] == 0 and f.inflight("x") == 1
    assert f.read_json(tmp_path / "x" / "jobs.json", {})["a"] == "id-a"


def test_only_recorded_superseded_jobs_are_cancelled(monkeypatch, tmp_path):
    calls = _fake_store(monkeypatch, tmp_path)
    f.write_json(tmp_path / "old" / "jobs.json", {"_fails": {}, "b1": "id-1", "b2": "id-2"})
    units = {"a": ({}, tmp_path / "a.nc")}
    f.DsJobs("x", "", "c", units, "new", superseded="old").run(False)
    assert calls["deleted"] == ["id-1", "id-2"] and calls["submit"] == 1
    assert f.read_json(tmp_path / "old" / "jobs.json", {}) == {"_fails": {}}


def test_population_no_data_never_enters_a_weight():
    import inspect
    src = inspect.getsource(f)
    # every GHS-POP image used as a weight or a sum goes through pop_mask; the clips drop -200 after download
    assert "pop_mask(" in inspect.getsource(f.ee_pop) and "pop_mask(pop)" in inspect.getsource(f.ghs_built)
    assert "nodata=-200.0" in inspect.getsource(f.ghs_pop)
    assert src.count("GHSL/P2023A/GHS_POP") == 3


def test_popfix_rows_replace_the_first_exports(monkeypatch, tmp_path):
    monkeypatch.setattr(f, "P1", tmp_path)
    monkeypatch.setattr(f, "DRV", tmp_path / "drivers")
    monkeypatch.setattr(f, "guard", lambda: None)
    monkeypatch.setattr(f, "_tz_map", lambda rows: {"a": "UTC", "b": "UTC"})
    monkeypatch.setattr(f, "geometry", lambda: ("ucdb" + f.sfx(), []))
    pd.DataFrame({"cand_id": ["b"], "lat": [0.0], "lon": [0.0]}).to_csv(tmp_path / "candidate_centres_popfix.csv")
    monkeypatch.setattr(f, "daily_frame", lambda files, src, tz, kind="uc":
                        pd.DataFrame({"cand_id": ["a", "b"], "x": [1.0, 2.0]}) if kind == "uc" else None)
    for tag in ("ucdb", "ucdb_popfix"):
        for src in ("era5", "firms"):
            f.write_bytes(tmp_path / "drivers" / tag / src / "raw" / "2024Q1.csv", b"x")

    def cities(tag, src):
        return set(pd.read_parquet(tmp_path / "drivers" / tag / f"{src}_daily.parquet").cand_id)
    assert f.aggregate(False) == f.DONE
    assert cities("ucdb", "era5") == {"a"} and cities("ucdb", "firms") == {"a", "b"}
    with f.use_set("popfix"):
        f.aggregate(False)
    assert "b" in cities("ucdb_popfix", "era5")


def _slot_store(monkeypatch, tmp_path):
    """A store whose job states the test sets by hand; ids are c1, c2, ... in submission order."""
    jobs, log = {}, []

    class R:
        def __init__(self, i):
            if i not in jobs:
                e = RuntimeError("not found")
                e.response = type("Resp", (), {"status_code": 404})()
                raise e
            self.request_id, self.status = i, jobs[i]

        def download(self, p):
            Path(p).write_bytes(b"x")

    class C:
        def submit(self, coll, req):
            log.append(coll)
            jobs[f"c{len(log)}"] = "accepted"
            return R(f"c{len(log)}")

        def get_remote(self, i):
            return R(i)
    monkeypatch.setattr(f, "RAW", tmp_path)
    monkeypatch.setattr(f, "DS_HOLD", {})
    monkeypatch.setattr(f, "ds_client", lambda url: C())
    monkeypatch.setattr(f, "host_up", lambda url: True)
    monkeypatch.setattr(f, "guard", lambda: None)
    monkeypatch.setattr(f, "_check_download", lambda p: "ok")
    return jobs, log


def test_one_ecmwf_job_at_a_time_over_all_items_and_each_gets_a_turn(monkeypatch, tmp_path):
    jobs, log = _slot_store(monkeypatch, tmp_path)
    left = {n: {f"{n}{i}": ({}, tmp_path / n / f"{i}.nc") for i in range(3)} for n in ("gfas", "era5")}
    # era5 starts with two jobs left over from the old limit
    jobs.update(o1="accepted", o2="accepted")
    f.write_json(tmp_path / "era5" / "jobs.json", {"_fails": {}, "era50": "o1", "era51": "o2"})

    def poll():
        return [f.DsJobs(n, "", n, u).run(False) for n, u in left.items()]
    poll()
    assert log == [] and f.inflight("gfas") >= 1                         # slot taken: nothing new, still polled
    jobs["o1"] = "successful"
    poll()
    assert log == []
    jobs["o2"] = "successful"
    poll()                                                               # collected now; era5 does not grab the slot
    assert log == []
    for _ in range(40):
        res = poll()
        assert f.ds_busy() <= 1 and sum(s == "accepted" for s in jobs.values()) <= 1
        for k in jobs:
            jobs[k] = "successful"
        if set(res) == {f.DONE}:
            break
    assert res == [f.DONE, f.DONE] and log == ["gfas", "era5", "gfas", "gfas"]      # they take turns


def test_lost_or_already_collected_jobs_do_not_hold_the_slot(monkeypatch, tmp_path):
    jobs, log = _slot_store(monkeypatch, tmp_path)
    (tmp_path / "have.nc").write_bytes(b"x")
    f.write_json(tmp_path / "x" / "jobs.json", {"_fails": {}, "have": "gone1", "want": "gone2"})
    units = {"have": ({}, tmp_path / "have.nc"), "want": ({}, tmp_path / "want.nc")}
    f.DsJobs("x", "", "c", units).run(False)
    assert f.ds_busy() == 0 and log == []
    f.DsJobs("x", "", "c", units).run(False)
    assert f.ds_busy() == 1 and log == ["c"]
