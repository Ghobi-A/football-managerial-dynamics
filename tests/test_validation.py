import itertools

import pandas as pd
import pytest

from touchline_dynamics.models.expected_points import goal_distribution, shot_outcome_probabilities
from touchline_dynamics.research.match_state import minutes_by_state, validate_scores
from touchline_dynamics.research.validation import (
    add_shot_xpts,
    block_percentile,
    residual_test,
)


def test_poisson_binomial_matches_enumeration():
    xg = [0.1, 0.5, 0.3]
    brute = [0.0] * 4
    for hits in itertools.product([0, 1], repeat=3):
        p = 1.0
        for h, q in zip(hits, xg, strict=True):
            p *= q if h else 1 - q
        brute[sum(hits)] += p
    assert goal_distribution(xg) == pytest.approx(brute)


def test_certain_chance_wins():
    assert shot_outcome_probabilities([1.0], []) == pytest.approx((1, 0, 0))


def _match():
    m = pd.DataFrame(
        {
            "match_id": ["m", "m"],
            "team_id": ["a", "b"],
            "opponent_id": ["b", "a"],
            "goals_for": [1, 1],
        }
    )
    s = pd.DataFrame(
        {
            "match_id": ["m", "m"],
            "team_id": ["a", "a"],
            "minute": [30, 60],
            "outcome": ["Goal", "Goal"],
            "is_own_goal": [False, True],
            "xg": [0.5, None],
        }
    )
    return m, s


def test_own_goal_credited_to_opponent_and_states():
    m, s = _match()
    assert validate_scores(s, m) == 1.0
    state = minutes_by_state(s, m).set_index("team_id")
    assert state.loc["a"].to_dict() == {"match_id": "m", "leading": 30, "level": 60, "trailing": 0}


def test_residual_tail_uses_observed_value():
    m, s = _match()
    m = add_shot_xpts(m, s)
    m["points"] = [3, 0]
    result = residual_test(m.iloc[[0]], draws=2000)
    assert result["observed_residual"] == pytest.approx(1.0)
    assert result["p_sim_ge_observed"] == pytest.approx(0.5, abs=0.05)


def test_decomposition_sums_to_recorded_goals():
    from touchline_dynamics.research.validation import accounting_gap, decompose

    case = pd.DataFrame(
        {
            "match_id": ["m"],
            "phase": ["p"],
            "goals_for": [3],
            "goals_against": [0],
            "red_cards": [0],
            "opp_red_cards": [0],
        }
    )
    shots = pd.DataFrame(
        {
            "match_id": ["m"] * 5,
            "team_id": ["u", "u", "u", "o", "u"],
            "outcome": ["Goal", "Miss", "Goal", "Goal", "AttemptSaved"],
            "situation": ["RegularPlay", "RegularPlay", "Penalty", "RegularPlay", "RegularPlay"],
            "is_own_goal": [False, False, False, True, False],
            "xg": [0.3, 0.2, 0.79, None, 0.1],
            "xgot": [0.6, 0.0, 0.8, None, 0.05],
        }
    )
    table = decompose(case, shots, "u")
    assert accounting_gap(table).abs().max() < 1e-9
    assert table.loc["p", "att_own_goals"] == 1 and table.loc["p", "def_own_goals"] == 0


def test_blocks_follow_kickoff_order_not_file_order():
    league = pd.DataFrame(
        {
            "team_id": ["b"] * 4 + ["case"] * 4,
            "kickoff_utc": ["2026-01-04", "2026-01-01", "2026-01-03", "2026-01-02"] * 2,
            "points": [3, 3, 0, 0] + [9] * 4,
            "xpts_shot": [0.0] * 8,
        }
    )
    # By date team b has 3, 0, 0, 3: two blocks of 3. In file order they would be 6 and 0.
    result = block_percentile(league, value=4, window=2, exclude="case")
    assert result == {"percentile": 1.0, "blocks": 2}


def test_undefined_block_percentiles_are_rejected():
    league = pd.DataFrame(
        {"team_id": ["b"], "kickoff_utc": ["2026-01-01"], "points": [3], "xpts_shot": [None]}
    )
    with pytest.raises(ValueError, match="window"):
        block_percentile(league, 1, 0, "case")
    with pytest.raises(ValueError, match="case residual"):
        block_percentile(league, float("nan"), 1, "case")
    with pytest.raises(ValueError, match="no complete"):
        block_percentile(league, 1, 2, "case")
    with pytest.raises(ValueError, match="missing"):
        block_percentile(league, 1, 1, "case")
