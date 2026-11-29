from dataclasses import dataclass
from datetime import datetime
from math import isfinite


@dataclass(frozen=True)
class MatchTeam:
    match_id: str
    team_id: str
    opponent_id: str
    kickoff: datetime
    goals_for: int
    goals_against: int
    xg_for: float | None = None
    xg_against: float | None = None

    def __post_init__(self):
        if not all((self.match_id, self.team_id, self.opponent_id)):
            raise ValueError("Identifiers are required")
        if self.team_id == self.opponent_id:
            raise ValueError("Team and opponent must differ")
        if self.kickoff.utcoffset() is None:
            raise ValueError("Kickoff must be timezone aware")
        for value in (self.goals_for, self.goals_against):
            if type(value) is not int or value < 0:
                raise ValueError("Goals must be nonnegative integers")
        for value in (self.xg_for, self.xg_against):
            if value is not None and (not isfinite(value) or value < 0):
                raise ValueError("xG must be finite and nonnegative")

    @property
    def xg_differential(self) -> float | None:
        if self.xg_for is None or self.xg_against is None:
            return None
        return self.xg_for - self.xg_against
