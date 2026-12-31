"""Past-only rolling features safe for pre-match forecasting."""

from datetime import datetime

from touchline_dynamics.data.schema import MatchTeam


def past_mean_xgd(
    records: list[MatchTeam], team_id: str, kickoff: datetime, window: int = 5
) -> float | None:
    """Trailing mean over the last window completed matches strictly before kickoff."""
    if window < 1:
        raise ValueError("Window must be positive")
    history = sorted(
        (r for r in records if r.team_id == team_id and r.kickoff < kickoff),
        key=lambda r: r.kickoff,
    )[-window:]
    values = [r.xg_differential for r in history if r.xg_differential is not None]
    return sum(values) / len(values) if values else None
