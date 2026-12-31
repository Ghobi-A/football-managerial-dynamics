import numpy as np
import pandas as pd
import pytest

from touchline_dynamics.research.falloff import add_falloff_metrics, step_change, tenure_trend


def _league():
    rows = []
    for rnd in range(1, 11):
        for t in range(6):
            rows.append({"season": "s", "round": rnd, "team_id": str(t), "opp_passes": 400 + 10 * t,
                         "tackles": 15 + t, "interceptions": 10, "fouls": 10, "opp_accurate_passes": 330,
                         "running_m": 21000 + 100 * t, "sprinting_m": 2000, "sprint_count": 100, "distance_m": 110000})  # fmt: skip
    return pd.DataFrame(rows)


def test_round_standardisation_centres_each_round():
    out = add_falloff_metrics(_league())
    assert out.groupby("round")["z_high_speed_m"].mean().abs().max() < 1e-9
    assert out.loc[0, "ppda_proxy"] == pytest.approx(400 / 35)


def test_trend_recovers_known_slope():
    rng = np.random.default_rng(0)
    n = 40
    case = pd.DataFrame(
        {"tenure_match": np.arange(1, n + 1), "is_home": np.arange(n) % 2, "prior_opponent_xgd": rng.normal(0, 0.3, n), "possession": 50.0}
    )  # fmt: skip
    case["z_m"] = -0.05 * case["tenure_match"] + rng.normal(0, 0.2, n)
    result = tenure_trend(case, "m")
    assert result["per_10_matches"] == pytest.approx(-0.5, abs=0.15)
    assert result["ci95"][1] < 0


def test_step_change_detects_shift_only_when_present():
    case = pd.DataFrame({"z_m": np.r_[np.zeros(20), np.ones(20)]})
    before = pd.Series([True] * 20 + [False] * 20)
    assert step_change(case, "m", before, ~before, 500)["p_permutation"] < 0.01
    flat = pd.DataFrame({"z_m": np.random.default_rng(1).normal(0, 1, 40)})
    assert step_change(flat, "m", before, ~before, 500)["p_permutation"] > 0.05
