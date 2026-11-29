"""Shot-location analysis: where chances come from and where they are conceded.

FotMob shot coordinates are in metres on a 105 x 68 pitch with every shot
oriented towards the goal at x = 105. Zones follow pitch markings: the six-yard
box, the central lane of the penalty area (the width of the six-yard box), the
wide parts of the penalty area, and everything outside the box.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

GOAL_X = 105.0
SIX_YARD_DEPTH, BOX_DEPTH = 5.5, 16.5
CENTRAL_LANE = (24.84, 43.16)  # six-yard box width, metres
BOX_WIDTH = (13.84, 54.16)
ZONES = ("six_yard", "central_box", "wide_box", "outside_box")
LATE_MINUTE = 76


def zone(x: float, y: float) -> str:
    """Name the pitch zone of a shot location."""
    depth = GOAL_X - x
    central = CENTRAL_LANE[0] <= y <= CENTRAL_LANE[1]
    if depth <= SIX_YARD_DEPTH and central:
        return "six_yard"
    if depth <= BOX_DEPTH and BOX_WIDTH[0] <= y <= BOX_WIDTH[1]:
        return "central_box" if central else "wide_box"
    return "outside_box"


def add_zones(shots: pd.DataFrame) -> pd.DataFrame:
    """Drop own goals and add a ``zone`` column."""
    out = shots[~shots["is_own_goal"].astype(bool)].dropna(subset=["x", "y"]).copy()
    out["zone"] = [zone(x, y) for x, y in zip(out["x"], out["y"], strict=True)]
    return out


def zone_profile(shots: pd.DataFrame, matches: int) -> pd.DataFrame:
    """Shots per match, share of shots, xG per match and xG per shot by zone."""
    grouped = shots.groupby("zone")["xg"].agg(["count", "sum"]).reindex(ZONES, fill_value=0)
    return pd.DataFrame(
        {
            "shots_pm": grouped["count"] / matches,
            "shot_share": grouped["count"] / grouped["count"].sum(),
            "xg_pm": grouped["sum"] / matches,
            "xg_per_shot": grouped["sum"] / grouped["count"].replace(0, np.nan),
        }
    )


def zone_mix_permutation(
    shots: pd.DataFrame, labels: pd.Series, a: str, b: str, draws: int = 5000
) -> dict[str, float]:
    """Permutation test (matches shuffled between blocks) for a change in zone mix.

    Statistic: total variation distance between the two blocks' shot-zone shares.
    Permuting whole matches keeps within-match dependence between shots.
    """
    counts = pd.crosstab(shots["match_id"], shots["zone"]).reindex(columns=ZONES, fill_value=0)
    keep = labels[labels.isin([a, b])]
    counts = counts.reindex(keep.index, fill_value=0)
    in_a = (keep == a).to_numpy()

    def distance(mask: np.ndarray) -> float:
        share_a = counts[mask].sum() / counts[mask].to_numpy().sum()
        share_b = counts[~mask].sum() / counts[~mask].to_numpy().sum()
        return float(0.5 * np.abs(share_a - share_b).sum())

    observed = distance(in_a)
    rng = np.random.default_rng(42)
    null = np.array([distance(rng.permutation(in_a)) for _ in range(draws)])
    return {"tv_distance": observed, "p_value": float((null >= observed).mean())}


def vulnerability_index(
    conceded: pd.DataFrame, league: pd.DataFrame, matches: int, league_matches: int
) -> pd.Series:
    """xG conceded per match by zone divided by the league-average team's."""
    own = conceded.groupby("zone")["xg"].sum().reindex(ZONES, fill_value=0) / matches
    base = league.groupby("zone")["xg"].sum().reindex(ZONES, fill_value=0) / league_matches
    return own / base
