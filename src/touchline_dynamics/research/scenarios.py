"""What-if expected points: how much would a given change in chances be worth?

Assumptions, stated plainly:
- Each shot is an independent Bernoulli trial with probability equal to its xG.
- The team faces the same shots (count and location) as in the observed matches;
  a scenario rescales the xG of shots in chosen zones, capped below 1.
- The scaled shots are as likely to be taken as before (no behavioural response).
- Results are expected points per match, scaled to a 38-match season. They are
  conditional projections, not forecasts of what a tactical change would achieve.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from touchline_dynamics.models.expected_points import expected_points, shot_outcome_probabilities

SEASON_MATCHES = 38
MAX_SHOT_XG = 0.99


def _scaled(shots: pd.DataFrame, scale: dict[str, float]) -> list[float]:
    """Shot xG values after per-zone scaling."""
    factors = shots["zone"].map(scale).fillna(1.0)
    return list(np.minimum(shots["xg"] * factors, MAX_SHOT_XG))


def match_xpts(
    shots: pd.DataFrame, team: str, att: dict[str, float], dfn: dict[str, float]
) -> pd.Series:
    """Expected points per match for ``team`` under attacking and defensive zone scalings."""
    values = {}
    for match_id, group in shots.groupby("match_id"):
        ours, theirs = group[group.team_id == team], group[group.team_id != team]
        probs = shot_outcome_probabilities(_scaled(ours, att), _scaled(theirs, dfn))
        values[match_id] = expected_points(probs)
    return pd.Series(values)


def scenario_gain(
    shots: pd.DataFrame, team: str, att: dict[str, float], dfn: dict[str, float]
) -> dict:
    """Season-equivalent xPts gain versus no change, with a match bootstrap interval."""
    base = match_xpts(shots, team, {}, {})
    new = match_xpts(shots, team, att, dfn)
    diff = (new - base).to_numpy()
    rng = np.random.default_rng(42)
    boot = rng.choice(diff, (5000, len(diff))).mean(axis=1) * SEASON_MATCHES
    return {
        "xpts_per_season_gain": float(diff.mean() * SEASON_MATCHES),
        "ci95": [float(np.quantile(boot, 0.025)), float(np.quantile(boot, 0.975))],
        "matches": len(diff),
    }
