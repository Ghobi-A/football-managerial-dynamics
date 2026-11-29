"""Does running more than the opponent go with better chance difference?

Within-team association: each team's metrics are centred on its own season
mean, so the slope compares a team's high- and low-output matches with each
other rather than comparing intense teams with good teams.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def within_team_slope(matches: pd.DataFrame, x: str, y: str) -> dict[str, float]:
    """OLS slope of team-demeaned ``y`` on team-demeaned ``x`` with a cluster bootstrap CI."""
    data = matches.dropna(subset=[x, y]).copy()
    for column in (x, y):
        data[column] = data[column] - data.groupby(["season", "team_id"])[column].transform("mean")
    slope = float(np.polyfit(data[x], data[y], 1)[0])
    rng = np.random.default_rng(42)
    teams = data["team_id"].unique()
    groups = {team: frame for team, frame in data.groupby("team_id")}
    draws = []
    for _ in range(1000):
        sample = pd.concat([groups[t] for t in rng.choice(teams, len(teams))])
        draws.append(np.polyfit(sample[x], sample[y], 1)[0])
    low, high = np.quantile(draws, [0.025, 0.975])
    return {"slope": slope, "ci95_low": float(low), "ci95_high": float(high), "n": len(data)}
