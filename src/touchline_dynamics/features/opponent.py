"""Opponent and venue adjustment for match-level metrics.

A 1.5 xG performance away at the best defence is worth more than the same
number at home to the worst. For each match the adjustment asks: what does
this opponent usually allow, at this venue, in its *other* matches of the
season? The adjusted value is the raw value minus that expectation.

This is a descriptive, post-hoc adjustment that uses the whole season. It must
not be used as a pre-match forecasting feature.
"""

from __future__ import annotations

import pandas as pd

MIN_OTHER_MATCHES = 4


def opponent_expectation(matches: pd.DataFrame, allowed: str) -> pd.Series:
    """Mean of ``allowed`` across the opponent's other matches at the same venue role.

    ``allowed`` is a column from the *opponent's* point of view (for example
    ``opp_xg`` is what the opponent conceded). Matches against the focal team
    are left out so a team never contributes to its own benchmark. Falls back
    to all venues when the opponent has too few same-venue matches.
    """
    lookup = matches[["season", "team_id", "opponent_id", "is_home", allowed]].dropna()
    expectations = []
    for row in matches.itertuples():
        pool = lookup[
            (lookup["season"] == row.season)
            & (lookup["team_id"] == row.opponent_id)
            & (lookup["opponent_id"] != row.team_id)
        ]
        same_venue = pool[pool["is_home"] != row.is_home]
        chosen = same_venue if len(same_venue) >= MIN_OTHER_MATCHES else pool
        expectations.append(chosen[allowed].mean() if len(chosen) else float("nan"))
    return pd.Series(expectations, index=matches.index)


def add_opponent_adjusted(matches: pd.DataFrame) -> pd.DataFrame:
    """Add opponent-adjusted xG for, xG against and xG differential."""
    out = matches.copy()
    out["exp_xg"] = opponent_expectation(out, "opp_xg")  # what this opponent usually concedes
    out["exp_xga"] = opponent_expectation(out, "xg")  # what this opponent usually creates
    out["xg_adj"] = out["xg"] - out["exp_xg"]
    out["xga_adj"] = out["opp_xg"] - out["exp_xga"]
    out["xgd_adj"] = out["xg_adj"] - out["xga_adj"]
    out["opp_strength"] = out["exp_xga"] - out["exp_xg"]
    return out
