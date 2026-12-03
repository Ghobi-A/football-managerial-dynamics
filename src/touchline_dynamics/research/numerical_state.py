"""Reconstruct score and numerical state from a reconciled match ledger."""

from dataclasses import dataclass, replace
from typing import Literal

Side = Literal["united", "opponent"]
EventKind = Literal["goal", "on_pitch_dismissal", "off_pitch_dismissal"]


@dataclass(frozen=True)
class MatchEvent:
    """Final event on the elapsed playing clock, with a source reference."""

    second: int
    side: Side
    kind: EventKind
    source: str


@dataclass(frozen=True)
class MatchState:
    """Score and player counts from United's perspective."""

    united_goals: int = 0
    opponent_goals: int = 0
    united_players: int = 11
    opponent_players: int = 11


@dataclass(frozen=True)
class Segment:
    """Half-open interval of elapsed playing seconds with a fixed state."""

    start: int
    end: int
    state: MatchState


def _apply(state: MatchState, event: MatchEvent) -> MatchState:
    if event.side not in ("united", "opponent") or not event.source.strip():
        raise ValueError("Every event requires a valid team and a source")
    if event.kind == "goal":
        field = f"{event.side}_goals"
        return replace(state, **{field: getattr(state, field) + 1})
    if event.kind == "on_pitch_dismissal":
        field = f"{event.side}_players"
        players = getattr(state, field) - 1
        if players < 7:
            raise ValueError("Completed matches cannot have fewer than seven players")
        return replace(state, **{field: players})
    if event.kind == "off_pitch_dismissal":
        return state
    raise ValueError("Unknown event type")


def reconstruct_segments(
    duration: int,
    events: tuple[MatchEvent, ...] | None,
    final_state: MatchState,
) -> tuple[Segment, ...] | None:
    """Reconstruct one completed match, preserving missing ledger coverage.

    Duration and events use one elapsed playing clock, including stoppage time
    and excluding half-time. Provide confirmed goals (including own goals
    credited to the scoring team) and confirmed dismissals in source order.
    The independently verified final score and dismissal-adjusted player
    counts reconcile the timeline. A missing ledger is represented by None.
    """
    if events is None:
        return None
    if type(duration) is not int or duration <= 0:
        raise ValueError("Duration must be a positive integer in seconds")

    state = MatchState()
    previous = 0
    segments: list[Segment] = []
    for event in events:
        if type(event.second) is not int or not previous <= event.second <= duration:
            raise ValueError("Events must be chronological and within the match")
        if event.second > previous:
            segments.append(Segment(previous, event.second, state))
        state = _apply(state, event)
        previous = event.second

    if state != final_state:
        raise ValueError("Ledger does not reconcile to the verified final state")
    if previous < duration:
        segments.append(Segment(previous, duration, state))
    return tuple(segments)


def eleven_a_side_seconds(segments: tuple[Segment, ...] | None) -> int | None:
    """Sum 11v11 exposure in seconds, preserving missing match coverage."""
    if segments is None:
        return None
    return sum(
        segment.end - segment.start
        for segment in segments
        if segment.state.united_players == segment.state.opponent_players == 11
    )
