"""Late-match chance quality from shot-level data, a proxy for fading."""

from __future__ import annotations

import pandas as pd

LATE_MINUTE = 76


def late_xg_by_team(shots: pd.DataFrame, late_minute: int = LATE_MINUTE) -> pd.DataFrame:
    """Sum xG created from ``late_minute`` onwards for each team in each match."""
    valid = shots[~shots["is_own_goal"]]
    late = valid[valid["minute"] >= late_minute]
    totals = late.groupby(["match_id", "team_id"])["xg"].sum().rename("late_xg")
    return totals.reset_index()


def add_late_game(matches: pd.DataFrame, shots: pd.DataFrame) -> pd.DataFrame:
    """Add late xG for and against, and their difference, to match-team rows."""
    late = late_xg_by_team(shots)
    out = matches.merge(late, on=["match_id", "team_id"], how="left")
    conceded = late.rename(columns={"team_id": "opponent_id", "late_xg": "late_xga"})
    out = out.merge(conceded, on=["match_id", "opponent_id"], how="left")
    has_shots = out["match_id"].isin(shots["match_id"])
    for column in ("late_xg", "late_xga"):
        out[column] = out[column].where(~has_shots, out[column].fillna(0.0))
    out["late_xgd"] = out["late_xg"] - out["late_xga"]
    return out
