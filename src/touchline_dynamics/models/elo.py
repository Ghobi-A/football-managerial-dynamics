"""Pre-match Elo ratings for football with a home-advantage term.

Ratings update after each match from goal-difference-weighted results and are
pulled one third of the way back to the mean between seasons (promoted teams
start at the league's mean rating minus a promotion penalty).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from math import log

BASE = 1500.0
K = 20.0
HOME_ADVANTAGE = 60.0
SEASON_REGRESSION = 1 / 3
PROMOTED_PENALTY = 100.0


@dataclass
class Elo:
    """Rating table that yields strictly pre-match differences."""

    ratings: dict[str, float] = field(default_factory=dict)

    def rating(self, team: str) -> float:
        """Current rating, defaulting a new team to below the mean (promotion)."""
        if team not in self.ratings:
            mean = sum(self.ratings.values()) / len(self.ratings) if self.ratings else BASE
            self.ratings[team] = mean - (PROMOTED_PENALTY if self.ratings else 0)
        return self.ratings[team]

    def expected_home(self, home: str, away: str) -> float:
        """Expected home score (win = 1, draw = 0.5) before kickoff."""
        diff = self.rating(home) + HOME_ADVANTAGE - self.rating(away)
        return 1 / (1 + 10 ** (-diff / 400))

    def update(self, home: str, away: str, home_goals: int, away_goals: int) -> None:
        """Apply a result with a goal-difference multiplier."""
        expected = self.expected_home(home, away)
        actual = 1.0 if home_goals > away_goals else 0.5 if home_goals == away_goals else 0.0
        margin = log(abs(home_goals - away_goals) + 1) + 1
        change = K * margin * (actual - expected)
        self.ratings[home] += change
        self.ratings[away] -= change

    def new_season(self) -> None:
        """Regress every rating part of the way to the mean."""
        mean = sum(self.ratings.values()) / len(self.ratings)
        for team, value in self.ratings.items():
            self.ratings[team] = value - SEASON_REGRESSION * (value - mean)
