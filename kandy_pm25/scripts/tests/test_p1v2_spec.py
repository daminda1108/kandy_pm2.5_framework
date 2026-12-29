"""Tests for the Paper 1 v2 spec bundle (gate `p1v2-spec`): the YAML and the code agree, the fireworks list is
reproducible from its rules, and each Amendment 3 open choice behaves as written (A2, A6, F2, F3, F1/F7)."""
import math

import numpy as np
import pandas as pd
import pytest

import p1v2_spec as ps


@pytest.fixture(scope="module")
def spec():
    return ps.load_spec()


# ── the code matches the YAML ─────────────────────────────────────────────────────────────────────────────
def test_code_constants_match_yaml(spec):
    fe, arms, b, cr = spec["free_estimate"], spec["arms"], spec["bootstrap"], spec["count_rules"]
    pairs = [
        (ps.ALPHA, spec["alpha"]), (list(ps.K_GRID), spec["k_grid"]), (ps.M_T, spec["truth"]["m_T"]),
        (ps.BLOCK_KM, spec["truth"]["block_km"]), (ps.PARTITIONS, spec["truth"]["partitions"]),
        (ps.ORDERINGS, spec["orderings"]), (ps.NETWORK_CITY_CAP, spec["network_city_cap"]),
        (ps.EXCLUSION_KM, fe["exclusion_km"]),
        (ps.BOOT_BLOCK_DAYS, b["block_days"]), (ps.BOOT_B, b["B"]), (ps.BOOT_SEED, b["seed"]),
        (ps.FSTAR_DEFAULT, fe["fstar"]["default"]), (list(ps.FSTAR_CANDIDATES), fe["fstar"]["candidates"]),
        (ps.FSTAR_FALLBACK, fe["fstar"]["fallback"]), (ps.FSTAR_UPPER_Q, fe["fstar"]["upper_quantile"]),
        (ps.FSTAR_BOOT_B, fe["fstar"]["bootstrap_B"]), (ps.FSTAR_BOOT_SEED, fe["fstar"]["bootstrap_seed"]),
        (ps.LAMBDA_STEP, arms["lambda"]["grid_step"]), (ps.LAMBDA_TIE, arms["lambda"]["tie_break"]),
        (ps.SESOI_H2, spec["sesoi"]["H2"]), (ps.SESOI_H4, spec["sesoi"]["H4"]), (ps.SESOI_HM1, spec["sesoi"]["HM1"]),
        (ps.BRANCH_A_MIN_CN_NETWORKS, spec["branch_rule"]["A_min_cn_networks"]),
        (ps.BRANCH_A_MIN_CN_P1_CITIES, spec["branch_rule"]["A_min_cn_p1_cities"]),
        (ps.H2_MIN_CONF_NETWORKS, cr["H2_min_confirmation_networks"]),
        (ps.H3_MIN_NEVER_SEEN_NETWORKS, cr["H3_min_never_seen_networks"]),
        (ps.H3_NULL_COVERAGE, cr["H3_null_coverage"]), (list(ps.H3_BAND), cr["H3_band"]),
        (ps.H4_MIN_CONF_P3_NETWORKS, cr["H4_min_confirmation_p3_networks"]),
        (ps.HM1_POWER_ALPHA, cr["HM1_power_alpha"]), (ps.HM1_MIN_POWER, cr["HM1_min_power"]),
        (ps.FAMILY2_MIN_UNSEEN_NETWORKS_B, cr["family2_min_unseen_networks_branch_B"]),
        (ps.P5_MIN_NETWORKS, cr["P5_min_networks"]), (ps.P8_MIN_NETWORKS, cr["P8_min_networks"]),
        (ps.P8_MIN_CITIES, cr["P8_min_cities"]),
    ]
    for code, yml in pairs:
        assert code == yml, (code, yml)
    assert math.isclose(spec["sesoi"]["H2"], math.log(0.95)) and math.isclose(spec["sesoi"]["H4"], math.log(0.9))
    assert spec["holidays_version"] == "0.107"
    assert spec["window"]["primary_scored"] == ["2023-07-31", "2026-05-11"]
    assert spec["window"]["prospective"] == ["2027-04-01", "2028-03-31"]


def test_amendment4_choices_match_the_code(spec):
    import inspect

    import p1v2_fetch2 as f2
    import p1v2_ledger as pl
    import p1v2_siting as si
    d = spec["siting"]["derived"]
    assert (si.NEAR_M, si.LEN_M, si.LEN_R, si.IND_SHARE, si.IND_R, si.PLANT_KM) == (
        d["near_road_m"], d["road_length_m"], d["road_length_radius_m"], d["industrial_share"],
        d["industrial_radius_m"], d["plant_km"])
    b = spec["truth"]["background_primary_if"]
    assert (si.CITY_SHARE, si.NETWORK_SHARE) == (b["p1_city_share"], b["network_share"])
    assert pl.MATCH_KM == spec["freshness_ledger"]["match_km"]
    e = spec["era5_pressure_levels"]
    g = e["grid_deg"]
    assert f2.DS_AREA == e["area_nwse"] and f'grid=["{g}", "{g}"]' in inspect.getsource(f2.era5_pl)


def test_free_estimate_settings_are_the_specs(spec):
    """Code review M11: the seeds differed and no test looked."""
    import p1v2_free as pf
    f = spec["free_estimate"]["lightgbm"]
    assert list(pf.SEEDS) == f["seeds"] == [1, 2, 3, 4, 5]
    assert list(pf.MONOTONE_UP) == f["monotone_increasing"]


def test_count_rules_stand_in_one_place(spec):
    """The 19-network rule stood only in p1v2_meta.py; the YAML lacked it and p1v2_spec.py always kept H2."""
    import p1v2_meta as pm
    cr = spec["count_rules"]
    assert pm.COUNT_RULE_H2_CN_NETS == ps.H2_MIN_CONF_NETWORKS == cr["H2_min_confirmation_networks"] == 19
    assert not hasattr(pm, "membership")                                  # the second copy of the rule is gone
    for n in range(5, 26):
        for p3 in (n, n - 3):
            for pw in (0.4, 0.6):
                want = [h for h, ok in (("H2", n >= 19), ("H3", n >= cr["H3_min_never_seen_networks"]), ("H4", p3 >= cr["H4_min_confirmation_p3_networks"]),
                                        ("H-M1", pw >= cr["HM1_min_power"])) if ok]
                assert ps.confirmatory_family("B", n, p3, n, pw, 10)["family"] == want, (n, p3, pw)


def test_spec_carries_novelty_provenance_and_cycles(spec):
    for doi in ("10.1126/sciadv.adq1071", "10.1016/j.envint.2018.09.051", "10.5194/amt-13-3873-2020"):
        assert doi in spec["novelty"]
    assert "What this study adds" in spec["novelty"] and "Bajgain" in spec["novelty"]
    assert set(spec["provenance"]) == {"CAMS_NRT", "GFAS", "EDGAR", "ERA5", "calendar"}
    cyc = {c["cycle"]: c for c in spec["cams_cycles"]}
    assert cyc["48R1"]["end"] == "2024-11-11" and cyc["49R1"]["start"] == "2024-11-12"
    assert cyc["50R1"]["start"] == "2026-05-12"
    assert "invisible" in spec["estimand_wording"]           # F8
    v = spec["gfas_versions"]                                # the ADS fire archive switches version inside the window
    assert (v[0]["until"], v[1]["from"]) == ("2025-12-31", "2026-01-01")
    import p1v2_free as pf
    assert [t[0] for t in pf.GFAS_VERSIONS] == [x["version"] for x in v]
    assert (pf.GFAS_VERSIONS[0][2], pf.GFAS_VERSIONS[1][1]) == (v[0]["until"], v[1]["from"])
    k = spec["gfas_known_error"]
    assert list(pf.GFAS_BLANK["days"]) == k["dates"] and pf.GFAS_BLANK["lat_min"] == k["blanked"]["lat_min"]
    assert list(pf.GFAS_BLANK["lon"]) == k["blanked"]["lon"]
    assert "[verify" not in ps.SPEC_PATH.read_text(encoding="utf-8")


# ── fireworks_days.csv ────────────────────────────────────────────────────────────────────────────────────
def test_fireworks_csv_is_reproducible_and_well_formed():
    pytest.importorskip("holidays", minversion="0.107")
    import p1v2_calendar as cal
    frozen = cal.load_fireworks()
    rebuilt = cal.build_fireworks_days().astype(str)
    pd.testing.assert_frame_equal(frozen.reset_index(drop=True), rebuilt.reset_index(drop=True))
    d = pd.to_datetime(frozen.date)
    assert d.min() >= pd.Timestamp("2023-07-01") and d.max() <= pd.Timestamp("2028-06-30")
    assert set(frozen.role) == {"event", "after"}
    # each event night pairs with the next local day
    ev = frozen[frozen.role == "event"].assign(d=lambda x: pd.to_datetime(x.date) + pd.Timedelta(days=1))
    af = frozen[frozen.role == "after"].assign(d=lambda x: pd.to_datetime(x.date))
    m = ev.merge(af, on=["iso2", "event", "d"], how="left", indicator=True)
    assert (m[pd.to_datetime(m.date_x) < pd.Timestamp("2028-06-30")]._merge == "both").all()
    # known nights: New Year (all), Lunar New Year eve 2025 (CN), Lantern 2026 = day 1 + 14 (CN), Diwali 2024 (IN)
    for iso, day in [("*", "2025-01-01"), ("CN", "2025-01-28"), ("CN", "2026-03-03"), ("IN", "2024-10-31")]:
        assert ((frozen.iso2 == iso) & (frozen.date == day)).any(), (iso, day)
    flag = cal.fireworks_flag("PL", ["2024-12-31", "2025-01-01", "2025-01-02"], frozen)
    assert flag.tolist() == [1, 1, 0]


# ── A2: the F* rule ───────────────────────────────────────────────────────────────────────────────────────
def _cities(n_net=10, per=3, seed=0):
    rng = np.random.default_rng(seed)
    nets = np.repeat([f"n{i}" for i in range(n_net)], per)
    base = rng.normal(4.0, 0.3, len(nets))
    return nets, base, rng


def test_fstar_rule_switches_only_on_a_clear_bound():
    nets, base, rng = _cities()
    n = len(nets)
    # F1-log clearly better, F0 clearly worse -> F1-log
    s = {"F1": base, "F1-log": base - 0.2 + rng.normal(0, 0.02, n), "F1-linear": base + 0.1, "F0": base + 0.3}
    assert ps.choose_fstar(s, nets).choice == "F1-log"
    # F1-log better on average but the network bootstrap bound straddles 0 -> stay on F1
    noisy = base + np.where(np.arange(n) % 2 == 0, -0.5, 0.45) + rng.normal(0, 0.01, n)
    s2 = {"F1": base, "F1-log": noisy, "F1-linear": base, "F0": base + 0.3}
    r2 = ps.choose_fstar(s2, nets)
    assert r2.choice == "F1" and r2.steps[0][2] < 0 and r2.steps[0][3] >= 0
    # F0 clearly beats the current choice -> F0
    s3 = {"F1": base, "F1-log": base + 0.1, "F1-linear": base, "F0": base - 0.3}
    assert ps.choose_fstar(s3, nets).choice == "F0"
    # LightGBM failed to fit -> F1-linear takes F1's place
    s4 = {"F1": base, "F1-log": base + 0.1, "F1-linear": base, "F0": base + 0.3}
    assert ps.choose_fstar(s4, nets, fitted={"F1": False, "F1-log": False}).choice == "F1-linear"


def test_network_weighting_ignores_city_count():
    v = [0.0, 0.0, 0.0, 0.0, 1.0]
    assert ps.network_weighted_mean(v, ["a", "a", "a", "a", "b"]) == 0.5
    with pytest.raises(ValueError):
        ps.network_weighted_mean([0.0, np.nan], ["a", "b"])


# ── A6: lambda grid and objective ─────────────────────────────────────────────────────────────────────────
def test_lambda_grid_and_objective():
    g = ps.LAMBDA_GRID
    assert len(g) == 51 and g[0] == 0 and g[-1] == 1 and np.allclose(np.diff(g), 0.02)
    rng = np.random.default_rng(1)
    cities, nets = [], []
    for i in range(12):
        y = 20 + rng.normal(0, 5, 2000)
        cities.append(dict(y=y, M=y + rng.normal(0, 1.0, 2000), R=y + rng.normal(0, 2.0, 2000)))
        nets.append(f"n{i // 2}")
    lam, obj = ps.fit_lambda(cities, nets)
    assert abs(lam - 0.8) <= 0.04                     # sigma_R^2 / (sigma_M^2 + sigma_R^2) = 4/5
    assert obj[-1] == pytest.approx(0.0)              # lambda = 1 is X = M
    # M == R everywhere (all gap days): every lambda ties, and the tie goes to lambda = 1
    same = [dict(y=c["y"], M=c["R"], R=c["R"]) for c in cities]
    assert ps.fit_lambda(same, nets)[0] == 1.0


# ── F2: 30-day blocks ─────────────────────────────────────────────────────────────────────────────────────
def test_block_bootstrap_uses_30_day_blocks_and_same_days():
    idx = ps.block_bootstrap_indices(1015)
    assert idx.shape == (500, 1015) and idx.min() >= 0 and idx.max() < 1015
    blocks = idx[:, :1015 // 30 * 30].reshape(500, -1, 30)
    assert (np.diff(blocks, axis=2) == 1).all()       # every full block is 30 consecutive days
    assert (ps.block_bootstrap_indices(1015) == idx).all()     # seeded: one matrix for every arm and k
    # same days for arm and F*: identical series give V = 0 exactly
    e2 = np.random.default_rng(2).gamma(2, 10, 1015)
    assert ps.theta_bootstrap_var(e2, e2, idx) == 0.0
    # on serially correlated errors a 30-day block sees more variance than a 1-day block
    rng = np.random.default_rng(3)
    a = np.zeros(1015)
    for t in range(1, 1015):
        a[t] = 0.9 * a[t - 1] + rng.normal()
    ek, eF = np.exp(a) * 5, np.full(1015, 5.0)
    v30 = ps.theta_bootstrap_var(ek, eF, idx)
    v1 = ps.theta_bootstrap_var(ek, eF, ps.block_bootstrap_indices(1015, block=1))
    assert v30 > 2 * v1


# ── F3: pooled V ──────────────────────────────────────────────────────────────────────────────────────────
def test_pooled_v_makes_weights_depend_on_counts_only():
    vi = np.array([0.01, 0.04, 0.20, 0.05])
    pv = ps.pooled_v(vi)
    assert np.allclose(pv, vi.mean()) and np.allclose(ps.pooled_v(vi[::-1]), pv)
    yi = np.array([-0.5, -0.1, -1.0, -0.3])
    w = 1 / pv
    assert np.isclose((w * yi).sum() / w.sum(), yi.mean())    # single level: the fit is the plain mean
    blocks = np.stack([np.eye(3) * v for v in vi])
    assert np.allclose(ps.pooled_v(blocks), np.eye(3) * vi.mean())


# ── F1 / F7 count rules, branch, Holm ─────────────────────────────────────────────────────────────────────
def test_count_rules_and_holm_levels():
    assert ps.branch_rule(8, 25, True) == "A"
    assert ps.branch_rule(8, 24, True) == "B" and ps.branch_rule(12, 40, False) == "B"
    assert ps.holm_levels(3) == pytest.approx([0.05 / 3, 0.025, 0.05])
    assert ps.holm_levels(4) == pytest.approx([0.0125, 0.05 / 3, 0.025, 0.05])
    # r22-like panel: 19 networks -> H3 and H4 below 20 are secondary (F1, F7); Branch B power fails -> H-M1 out
    r = ps.confirmatory_family("B", conf_networks=19, conf_p3_networks=19, h3_never_seen_networks=19, hm1_power=0.45,
                               family2_unseen_networks=9)
    assert r["family"] == ["H2"] and r["holm_levels"] == [0.05]
    assert r["status"]["H3"] == r["status"]["H4"] == r["status"]["H-M1"] == "secondary"
    assert r["family2"] == "dropped"                  # F6: < 10 networks not in D
    # at the thresholds everything enters
    r = ps.confirmatory_family("B", 20, 20, 20, 0.5, 10)
    assert r["family"] == ["H2", "H3", "H4", "H-M1"] and r["holm_levels"][0] == pytest.approx(0.0125)
    assert r["family2"] == "gated"
    # Branch A: H-M1 is secondary whatever its power
    assert ps.confirmatory_family("A", 25, 25, 25, 0.99)["status"]["H-M1"] == "secondary"
    assert ps.panel_contingencies(7, 5, 10) == {"k5": "exploratory", "k8": "exploratory"}
    assert ps.panel_contingencies(8, 4, 10)["k8"] == "dropped"
