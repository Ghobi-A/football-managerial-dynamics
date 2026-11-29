from datetime import UTC, datetime, timedelta

import pytest

from touchline_dynamics.data.ingest import read_match_csv
from touchline_dynamics.data.schema import MatchTeam
from touchline_dynamics.evaluation.temporal import expanding_splits
from touchline_dynamics.features.history import past_mean_xgd
from touchline_dynamics.research.intervention import segmented_terms

T = datetime(2026, 1, 1, tzinfo=UTC)


def test_no_same_kickoff_leakage():
    rows = [
        MatchTeam("a", "m", "o", T, 1, 0, 1.5, 0.5),
        MatchTeam("b", "m", "p", T + timedelta(days=1), 5, 0, 5, 0),
    ]
    assert past_mean_xgd(rows, "m", T + timedelta(days=1)) == 1
    assert past_mean_xgd(rows, "m", T) is None


def test_grouped_split():
    times = [T, T, T + timedelta(days=1), T + timedelta(days=2)]
    folds = list(expanding_splits(times, 1))
    assert folds == [([0, 1], [2]), ([0, 1, 2], [3])]


def test_intervention_terms():
    assert segmented_terms(T - timedelta(days=2), T) == (-2, 0, 0)
    assert segmented_terms(T + timedelta(days=3), T) == (3, 1, 3)


def test_missing_xg():
    assert MatchTeam("a", "m", "o", T, 0, 0).xg_differential is None


def test_duplicate_csv(tmp_path):
    path = tmp_path / "matches.csv"
    header = "match_id,team_id,opponent_id,kickoff,goals_for,goals_against\n"
    row = "a,m,o,2026-01-01T00:00:00+00:00,1,0\n"
    path.write_text(header + row + row, encoding="utf-8")
    with pytest.raises(ValueError, match="Duplicate"):
        read_match_csv(path)
