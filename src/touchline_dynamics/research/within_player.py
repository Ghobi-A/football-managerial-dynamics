"""Same-player physical comparison across managers.

Team running totals change when the eleven changes. Comparing each player with
himself removes that: only players with enough qualifying appearances in both
periods count, and each appearance is expressed relative to league players in
the same position group in the same season.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

MIN_MINUTES = 60
PHYSICAL = ("distance_m", "running_m", "sprinting_m", "sprint_count")


def position_group(position_id: float) -> str:
    """Collapse FotMob position ids into broad outfield lines.

    Ids encode the pitch grid: the tens digit rises from defence to attack.
    """
    if pd.isna(position_id):
        return "unknown"
    line = int(position_id) // 10
    if line <= 3:
        return "defence"
    if line <= 7:
        return "midfield"
    return "attack"


def qualifying_appearances(players: pd.DataFrame, min_minutes: int = MIN_MINUTES) -> pd.DataFrame:
    """Outfield starters with enough minutes, with per-90 physical output.

    Substitutes are excluded because short cameos inflate per-90 sprint rates.
    """
    mask = (
        (~players["is_goalkeeper"])
        & (players["started"] == True)  # noqa: E712 - column holds None for unknown
        & (players["minutes"] >= min_minutes)
    )
    out = players[mask & players["distance_m"].notna()].copy()
    out["position_group"] = out["position_id"].map(position_group)
    for metric in PHYSICAL:
        out[f"{metric}_p90"] = out[metric] / out["minutes"] * 90
    return out


def add_position_zscores(appearances: pd.DataFrame) -> pd.DataFrame:
    """Z-score per-90 output against the same season and position group league-wide."""
    out = appearances.copy()
    groups = [out["season"], out["position_group"]]
    for metric in PHYSICAL:
        column = out[f"{metric}_p90"]
        grouped = column.groupby(groups)
        out[f"z_{metric}"] = (column - grouped.transform("mean")) / grouped.transform("std")
    out["z_high_intensity"] = out[["z_running_m", "z_sprinting_m", "z_sprint_count"]].mean(axis=1)
    return out


def paired_change(
    appearances: pd.DataFrame, before: str, after: str, metric: str, min_apps: int = 3
) -> pd.DataFrame:
    """Per-player mean of ``metric`` in two phases, for players qualifying in both."""
    subset = appearances[appearances["phase"].isin([before, after])]
    stats = subset.groupby(["player_id", "player", "phase"])[metric].agg(["mean", "count"])
    wide = stats.unstack("phase")
    enough = (wide[("count", before)] >= min_apps) & (wide[("count", after)] >= min_apps)
    table = wide[enough]["mean"].rename(columns={before: "before", after: "after"})
    table["change"] = table["after"] - table["before"]
    return table.reset_index().sort_values("change")


def bootstrap_mean_ci(values: np.ndarray, seed: int = 42, draws: int = 5000) -> tuple[float, float]:
    """Percentile bootstrap 95% interval for a mean."""
    values = np.asarray(values, dtype=float)
    if len(values) < 2:
        return float("nan"), float("nan")
    rng = np.random.default_rng(seed)
    means = rng.choice(values, size=(draws, len(values)), replace=True).mean(axis=1)
    return float(np.quantile(means, 0.025)), float(np.quantile(means, 0.975))
