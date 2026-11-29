"""Reconstruct the scoreline minute by minute from shot events.

FotMob tags an own goal with the conceding player's team, so own goals are
credited to the opponent. The reconstruction is only trusted when its final
score equals the recorded score; ``validate_scores`` checks every match.
"""

from __future__ import annotations

import pandas as pd

REGULATION_MINUTES = 90


def goal_events(shots: pd.DataFrame, matches: pd.DataFrame) -> pd.DataFrame:
    """One row per goal with the credited (scoring) team and minute."""
    goals = shots[shots["outcome"] == "Goal"].copy()
    opponent = matches.set_index(["match_id", "team_id"])["opponent_id"]
    own = goals["is_own_goal"].astype(bool)
    keys = list(zip(goals["match_id"], goals["team_id"], strict=True))
    goals["scoring_team"] = [
        opponent.get(key) if is_own else key[1] for key, is_own in zip(keys, own, strict=True)
    ]
    return goals[["match_id", "scoring_team", "minute"]]


def validate_scores(shots: pd.DataFrame, matches: pd.DataFrame) -> float:
    """Share of match-team rows whose reconstructed goals equal ``goals_for``."""
    goals = goal_events(shots, matches)
    counts = goals.groupby(["match_id", "scoring_team"]).size()
    keys = list(zip(matches["match_id"], matches["team_id"], strict=True))
    rebuilt = pd.Series([counts.get(k, 0) for k in keys], index=matches.index)
    return float((rebuilt == matches["goals_for"]).mean())


def minutes_by_state(shots: pd.DataFrame, matches: pd.DataFrame) -> pd.DataFrame:
    """Regulation minutes each team spent leading, level and trailing."""
    goals = goal_events(shots, matches)
    by_match = {k: g.sort_values("minute") for k, g in goals.groupby("match_id")}
    rows = []
    for row in matches.itertuples():
        spent = {"leading": 0, "level": 0, "trailing": 0}
        margin, last = 0, 0
        for goal in by_match.get(row.match_id, pd.DataFrame()).itertuples():
            minute = min(int(goal.minute), REGULATION_MINUTES)
            spent[_state(margin)] += minute - last
            margin += 1 if goal.scoring_team == row.team_id else -1
            last = minute
        spent[_state(margin)] += REGULATION_MINUTES - last
        rows.append({"match_id": row.match_id, "team_id": row.team_id, **spent})
    return pd.DataFrame(rows)


def _state(margin: int) -> str:
    """Name the match state for a goal margin."""
    return "leading" if margin > 0 else "trailing" if margin < 0 else "level"
