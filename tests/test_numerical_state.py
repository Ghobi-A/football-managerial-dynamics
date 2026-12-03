"""Synthetic, hand-checkable score and player-count examples."""

import pytest

from touchline_dynamics.research.numerical_state import (
    MatchEvent,
    MatchState,
    eleven_a_side_seconds,
    reconstruct_segments,
)


def test_simultaneous_dismissals_and_stoppage_time():
    events = (
        MatchEvent(3000, "united", "off_pitch_dismissal", "synthetic"),
        MatchEvent(5400, "opponent", "on_pitch_dismissal", "synthetic"),
        MatchEvent(5400, "united", "on_pitch_dismissal", "synthetic"),
        MatchEvent(5500, "united", "goal", "synthetic"),
    )
    segments = reconstruct_segments(5580, events, MatchState(1, 0, 10, 10))
    assert eleven_a_side_seconds(segments) == 5400
    assert [(s.start, s.end) for s in segments][-2:] == [(5400, 5500), (5500, 5580)]
    assert segments[-1].state == MatchState(1, 0, 10, 10)


def test_unknown_coverage_differs_from_confirmed_empty_ledger():
    assert eleven_a_side_seconds(reconstruct_segments(5400, None, MatchState())) is None
    assert eleven_a_side_seconds(reconstruct_segments(5400, (), MatchState())) == 5400


def test_rejects_unreconciled_and_out_of_order_ledgers():
    with pytest.raises(ValueError, match="reconcile"):
        reconstruct_segments(5400, (), MatchState(1))
    events = (
        MatchEvent(200, "united", "goal", "synthetic"),
        MatchEvent(100, "opponent", "goal", "synthetic"),
    )
    with pytest.raises(ValueError, match="chronological"):
        reconstruct_segments(5400, events, MatchState(1, 1))
