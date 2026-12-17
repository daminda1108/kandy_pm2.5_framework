"""Unit tests for scripts/p1v2_panel.py on synthetic data: each rule, and the known past defects
(mixed country labels, the 100 m merge, duplicate feeds without a distance guard, the CNEMC clock, local-day
boundaries, single-link chaining)."""
import numpy as np
import pandas as pd
import pytest

import p1v2_panel as pp

KM_LAT = 1 / 111.195          # degrees of latitude per km


def _daily(ids, n=200, seed=0, base=None, noise=0.0, scale=None):
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2024-01-01", periods=n)
    common = 20 + 8 * np.sin(np.arange(n) / 9) + rng.normal(0, 3, n) if base is None else base
    rows = []
    for k, i in enumerate(ids):
        sc = 1.0 if scale is None else scale[k]
        v = common * sc + rng.normal(0, noise, n)
        rows.append(pd.DataFrame(dict(site_id=i, date=dates, pm25=v, n_hours=24, complete=True)))
    return pd.concat(rows, ignore_index=True)


# ── labels ────────────────────────────────────────────────────────────────────────────────────
def test_network_label_refuses_country_names():
    assert pp.network_label("AirNow", "US") == "AirNow|US"
    for bad in ("United States", "Japan", "us", "USA", "AQ", "-99", None):
        with pytest.raises(ValueError):
            pp.network_label("AirNow", bad)


def test_mixed_country_labels_caught():
    s = pd.DataFrame(dict(site_id=["a", "b"], family=["AirNow", "AirNow"], iso=["US", "United States"],
                          network=["AirNow|US", "AirNow|United States"], city=["c1", "c2"]))
    with pytest.raises(AssertionError):
        pp.assert_network_labels(s)


def test_city_spanning_two_iso_caught():
    s = pd.DataFrame(dict(site_id=["a", "b"], family=["EEA", "EEA"], iso=["DE", "NL"],
                          network=["EEA|DE", "EEA|NL"], city=["c1", "c1"]))
    with pytest.raises(AssertionError):
        pp.assert_network_labels(s)


def test_provider_allow_list():
    assert pp.provider_family("AirGradient", "US")[0] is None
    assert pp.provider_family("Clarity", "US")[0] is None
    assert pp.provider_family("AirNow", "US") == ("AirNow", "confirmed")
    assert pp.provider_family("AirNow", "IN")[0] == "StateAir"            # embassy monitor: own network
    assert pp.provider_family("EEA Germany", "DE") == ("EEA", "confirmed")
    assert pp.provider_family("EEA", "GB")[0] == pp.provider_family("DEFRA", "GB")[0]   # one UK network
    assert pp.provider_family("AirNow", "SG")[0] is None                                # regional aggregates
    assert pp.provider_family("GIOS", "PL")[0] == "EEA"
    assert pp.provider_family("SPARTAN Network", "AE")[0] is None         # filter sampler: not hourly reference
    assert pp.provider_family("Rio City Hall", "BR")[0].startswith("BR-")  # Brazil: agency x BR


# ── merging ───────────────────────────────────────────────────────────────────────────────────
def _sites(coords):
    return pd.DataFrame(dict(site_id=[f"s{i}" for i in range(len(coords))],
                             lat=[c[0] for c in coords], lon=[c[1] for c in coords]))


def test_merge_within_100m_and_identical_coords():
    s = _sites([(10.0, 20.0), (10.0 + 0.05 * KM_LAT, 20.0), (10.0 + 5 * KM_LAT, 20.0), (10.0 + 5 * KM_LAT, 20.0)])
    d = _daily(list(s.site_id), noise=4.0)               # noisy: no duplicate-feed merge
    m, md = pp.merge_sites(s, d)
    assert m.set_index("site_id").merged_into.to_dict() == {"s0": "s0", "s1": "s0", "s2": "s2", "s3": "s2"}
    assert set(m.merge_reason[m.site_id.isin(["s1", "s3"])]) == {"within_100m"}
    assert md.site_id.nunique() == 2


def test_merge_150m_kept_separate():
    s = _sites([(10.0, 20.0), (10.0 + 0.15 * KM_LAT, 20.0)])
    m, _ = pp.merge_sites(s, _daily(list(s.site_id), noise=4.0))
    assert (m.merged_into == m.site_id).all()


def test_no_single_link_chaining_in_merge():
    # A-B 80 m, B-C 80 m, A-C 160 m: single linkage would make one site; complete linkage must not
    s = _sites([(10.0, 20.0), (10.0 + 0.08 * KM_LAT, 20.0), (10.0 + 0.16 * KM_LAT, 20.0)])
    m, _ = pp.merge_sites(s, _daily(list(s.site_id), noise=4.0))
    assert m.merged_into.nunique() == 2


def test_duplicate_feed_merged_within_1km():
    s = _sites([(10.0, 20.0), (10.0 + 0.5 * KM_LAT, 20.0)])
    d = _daily(list(s.site_id), noise=0.05, scale=[1.0, 1.01])
    m, _ = pp.merge_sites(s, d)
    assert m.merged_into.nunique() == 1
    assert "duplicate_feed" in set(m.merge_reason)


def test_duplicate_rule_does_not_merge_distinct_sites_2km_apart():
    s = _sites([(10.0, 20.0), (10.0 + 2.0 * KM_LAT, 20.0)])
    d = _daily(list(s.site_id), noise=0.3, scale=[1.0, 1.01])
    r, bias, n = pp.pair_stats(d, "s0", "s1")
    assert r >= 0.99 and abs(bias) < 0.05 and n >= 60                     # would pass without the guard
    m, _ = pp.merge_sites(s, d)
    assert (m.merged_into == m.site_id).all()


def test_duplicate_needs_bias_and_shared_days():
    s = _sites([(10.0, 20.0), (10.0 + 0.5 * KM_LAT, 20.0)])
    m, _ = pp.merge_sites(s, _daily(list(s.site_id), noise=0.05, scale=[1.0, 1.10]))     # 10 % bias
    assert m.merged_into.nunique() == 2
    m, _ = pp.merge_sites(s, _daily(list(s.site_id), n=40, noise=0.05))                  # 40 shared days
    assert m.merged_into.nunique() == 2


# ── city unit ─────────────────────────────────────────────────────────────────────────────────
def test_proxy_cities_no_chaining():
    # 6 sites in a line, 20 km apart (100 km end to end): single linkage at 25 km would chain all six
    s = pd.DataFrame(dict(site_id=[f"s{i}" for i in range(6)], iso="XX",
                          lat=[10 + 20 * i * KM_LAT for i in range(6)], lon=20.0))
    lab = pp.proxy_cities(s, 30.0)
    for c, g in s.groupby(lab):
        assert pp.diameter_km(g.lat.to_numpy(), g.lon.to_numpy()) <= 30.0
    assert lab.nunique() >= 3


def test_proxy_cities_split_by_iso():
    s = pd.DataFrame(dict(site_id=["a", "b"], iso=["DE", "NL"], lat=[52.0, 52.0], lon=[7.0, 7.01]))
    assert pp.proxy_cities(s, 30.0).nunique() == 2


# ── time ──────────────────────────────────────────────────────────────────────────────────────
def test_cnemc_clock():
    stored = pd.Series(pd.to_datetime(["2024-07-01 15:00", "2024-07-01 00:00"]).tz_localize("UTC"))
    utc = pp.cnemc_stored_to_utc(stored)
    assert list(utc.dt.hour) == [7, 16]                                   # 15 CST = 07 UTC
    assert utc.iloc[1].day == 30                                          # 00 CST Jul 1 = 16 UTC Jun 30
    # local day back from the true instant is the stored calendar day
    h = pp.to_local_hourly(pd.DataFrame(dict(site_id="x", t_utc=utc, value=[1.0, 2.0])), "Asia/Shanghai")
    assert set(h.t_local.dt.date.astype(str)) == {"2024-07-01"}


def test_cnemc_ozone_phase_after_conversion():
    hours = np.arange(24)
    o3_stored = 40 + 30 * np.cos((hours - 15) / 24 * 2 * np.pi)          # stored peak at 15 (CST)
    stored = pd.Series(pd.to_datetime([f"2024-07-01 {h:02d}:00" for h in hours]).tz_localize("UTC"))
    loc = pp.cnemc_stored_to_utc(stored).dt.tz_convert("Asia/Shanghai").dt.hour
    prof = pd.Series(o3_stored, index=loc.to_numpy())
    assert pp.ozone_phase_ok(prof)
    wrong = pd.Series(o3_stored, index=stored.dt.tz_convert("Asia/Shanghai").dt.hour.to_numpy())
    assert not pp.ozone_phase_ok(wrong)                                   # treating stored as UTC fails


def test_local_day_boundary():
    # 23:30 UTC on Jan 1 is Jan 2 in Tokyo and Jan 1 in New York
    t = pd.Series(pd.to_datetime(["2024-01-01T23:30:00Z"], utc=True))
    df = pd.DataFrame(dict(site_id="x", t_utc=t, value=[10.0]))
    assert str(pp.to_local_hourly(df, "Asia/Tokyo").t_local.dt.date.iloc[0]) == "2024-01-02"
    assert str(pp.to_local_hourly(df, "America/New_York").t_local.dt.date.iloc[0]) == "2024-01-01"


def test_parse_utc_mixed_offsets():
    s = pd.Series(["2023-01-01T13:00:00-01:00", "2023-01-01T09:00:00-05:00"])   # Medellin-style stamps
    u = pp.parse_utc(s)
    assert u.iloc[0] == u.iloc[1]


def test_completeness_18h():
    t = pd.date_range("2024-03-01", periods=48, freq="h", tz="UTC")
    v = np.ones(48)
    v[24:24 + 7] = np.nan                                                 # day 2: 17 valid hours
    d, _ = pp.hourly_to_daily(pd.DataFrame(dict(site_id="x", t_utc=t, value=v)), "UTC", integer_network=True)
    assert d.set_index("date").complete.tolist() == [True, False]
    assert d.n_hours.tolist() == [24, 17]


# ── QC ────────────────────────────────────────────────────────────────────────────────────────
def test_qc_values():
    out = pp.qc_values([0, -1.5, 9999, -9999, 12.3, 999.0, 1000])
    assert np.isnan(out[[0, 1, 2, 3, 6]]).all()
    assert out[4] == 12.3 and out[5] == 999.0


def test_flat_line_skipped_for_integer_networks():
    t = pd.date_range("2024-03-01", periods=24, freq="h", tz="UTC")
    v = np.r_[np.full(12, 5.0), np.arange(12) + 6.0]                     # 12 identical hours
    df = pd.DataFrame(dict(site_id="x", t_utc=t, value=v))
    d_int, _ = pp.hourly_to_daily(df, "UTC", integer_network=True)
    d_dec, st = pp.hourly_to_daily(df, "UTC", integer_network=False)
    assert d_int.n_hours.iloc[0] == 24
    assert d_dec.n_hours.iloc[0] == 12                                    # decimal network: run dropped
    assert st.long_run_share.iloc[0] == 0.0                               # 12 h < 72 h


def test_integer_share():
    assert pp.integer_share([1.0, 2.0, 3.0]) == 1.0
    assert pp.integer_share([1.5, 2.0]) == 0.5


# ── city rules ────────────────────────────────────────────────────────────────────────────────
def test_scored_days_needs_truth_sites_beyond_block():
    # 4 sites within 1 km of each other: no site has 3 others >= 2 km away -> no scored day
    s = _sites([(10.0, 20.0), (10.0 + 0.3 * KM_LAT, 20.0), (10.0 + 0.6 * KM_LAT, 20.0), (10.0 + 0.9 * KM_LAT, 20.0)])
    assert len(pp.scored_days(_daily(list(s.site_id), n=10), s, 3, 2.0)) == 0
    s2 = _sites([(10.0, 20.0), (10.0 + 3 * KM_LAT, 20.0), (10.0 + 6 * KM_LAT, 20.0), (10.0 + 9 * KM_LAT, 20.0)])
    assert len(pp.scored_days(_daily(list(s2.site_id), n=10), s2, 3, 2.0)) == 10


def test_network_cap_seeded_and_size_blind():
    c = pd.DataFrame(dict(city=[f"c{i}" for i in range(10)], network="N|XX"))
    k1 = pp.network_cap(c, 6, 1)
    assert k1.sum() == 6
    assert (pp.network_cap(c, 6, 1) == k1).all()                          # deterministic
    assert not (pp.network_cap(c, 6, 2) == k1).all()                      # depends on the seed
    c2 = pd.concat([c, pd.DataFrame(dict(city=["d0", "d1"], network="M|YY"))], ignore_index=True)
    k = pp.network_cap(c2, 6, 1)
    assert k[c2.network == "M|YY"].all() and k[c2.network == "N|XX"].sum() == 6


def test_complete_link_diameter():
    lat = np.array([0, 10, 20, 30, 40]) * KM_LAT
    lab = pp.complete_link(lat, np.zeros(5), 25.0)
    for L in np.unique(lab):
        m = lab == L
        assert pp.diameter_km(lat[m], np.zeros(m.sum())) <= 25.0
