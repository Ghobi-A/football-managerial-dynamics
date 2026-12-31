"""League-wide placebo distributions for case-study statistics.

A number like "+12 points above expected over 17 matches" means little on its
own. These helpers ask how often any Premier League team, over any window of
the same length, produced something as extreme. The case team's own windows
are excluded so the reference is genuinely external.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def rolling_window_sums(
    matches: pd.DataFrame, column: str, window: int, exclude_team: str
) -> np.ndarray:
    """Sums of ``column`` over every consecutive ``window``-match run of every other team."""
    sums = []
    for _team, group in matches[matches["team_id"] != exclude_team].groupby("team_id"):
        values = group.sort_values("kickoff_utc")[column].dropna().to_numpy()
        if len(values) >= window:
            sums.extend(np.convolve(values, np.ones(window), mode="valid"))
    return np.asarray(sums)


def placebo_break(
    matches: pd.DataFrame, column: str, break_time: str, season: str, exclude_team: str
) -> np.ndarray:
    """Post-minus-pre mean of ``column`` at ``break_time`` for every other team in ``season``."""
    data = matches[(matches["season"] == season) & (matches["team_id"] != exclude_team)]
    after = data["kickoff_utc"] >= break_time
    means = data.groupby([data["team_id"], after])[column].mean().unstack()
    return (means[True] - means[False]).dropna().to_numpy()


def percentile_rank(value: float, reference: np.ndarray) -> float:
    """Share of the reference strictly below ``value`` (0 to 1)."""
    return float((reference < value).mean())
