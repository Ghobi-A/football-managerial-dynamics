"""League-wide managerial transitions: does what the outgoing manager left predict the bounce?

Every mid-dataset coach change with enough matches on both sides is one
observation. Outgoing state is measured over the outgoing coach's last matches;
the bounce over the incoming coach's first matches. With roughly a dozen
transitions this is descriptive: correlations with bootstrap intervals, not a
causal model.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

WINDOW = 10  # matches either side of the change
MIN_SIDE = 5  # minimum matches required on each side


def _spells(group: pd.DataFrame) -> list[pd.DataFrame]:
    """Consecutive runs of matches under the same coach."""
    run_id = (group["coach"].fillna("?") != group["coach"].fillna("?").shift()).cumsum()
    return [g for _, g in group.groupby(run_id, sort=True)]


def find_transitions(matches: pd.DataFrame) -> list[dict]:
    """Coach changes with at least ``MIN_SIDE`` matches either side.

    A short interim spell (fewer than ``MIN_SIDE`` matches) between two longer
    spells is bridged: the transition is outgoing -> incoming, flagged ``interim``.
    """
    found = []
    for team, group in matches.sort_values("kickoff_utc").groupby("team_id"):
        spells = _spells(group)
        for i in range(1, len(spells)):
            before, after, interim = spells[i - 1], spells[i], False
            if len(before) < MIN_SIDE:
                continue
            if len(after) < MIN_SIDE and i + 1 < len(spells):
                after, interim = spells[i + 1], True
            if len(after) >= MIN_SIDE and after["coach"].iloc[0] != before["coach"].iloc[0]:
                found.append(
                    {
                        "team_id": team,
                        "before": before.tail(WINDOW),
                        "after": after.head(WINDOW),
                        "interim": interim,
                    }
                )
    return found


def squad_continuity(players: pd.DataFrame, before: pd.DataFrame, after: pd.DataFrame) -> float:
    """Share of the incoming coach's minutes played by players used by the outgoing coach."""
    team = before["team_id"].iloc[0]
    used = set(
        players[players.match_id.isin(before.match_id) & (players.team_id == team)].player_id
    )
    new = players[players.match_id.isin(after.match_id) & (players.team_id == team)]
    return float(new.loc[new.player_id.isin(used), "minutes"].sum() / new["minutes"].sum())


def transition_table(matches: pd.DataFrame, players: pd.DataFrame) -> pd.DataFrame:
    """One row per transition with outgoing state, context and bounce outcomes."""
    rows = []
    for t in find_transitions(matches):
        b, a = t["before"], t["after"]
        rows.append(
            {
                "team": a["team"].iloc[0],
                "outgoing": b["coach"].iloc[0],
                "incoming": a["coach"].iloc[0],
                "first_match": a["kickoff_utc"].iloc[0][:10],
                "out_poi_rel": b["poi_rel"].mean(),
                "out_xgd_adj": b["xgd_adj"].mean(),
                "out_points_minus_xpts": b["points_minus_xpts"].mean(),
                "squad_continuity": squad_continuity(players, b, a),
                "formation_changed": a["formation"].mode().iloc[0] != b["formation"].mode().iloc[0],
                "after_preseason": a["season"].iloc[0] != b["season"].iloc[0],
                "interim_bridged": t["interim"],
                "bounce_points_minus_xpts": a["points_minus_xpts"].mean(),
                "bounce_xgd_adj_change": a["xgd_adj"].mean() - b["xgd_adj"].mean(),
                "bounce_poi_rel_change": a["poi_rel"].mean() - b["poi_rel"].mean(),
            }
        )
    return pd.DataFrame(rows)


def bootstrap_corr(x: pd.Series, y: pd.Series, draws: int = 5000) -> dict[str, float]:
    """Pearson correlation with a percentile bootstrap 95% interval."""
    data = pd.concat([x, y], axis=1).dropna().to_numpy(float)
    rng = np.random.default_rng(42)
    idx = rng.integers(0, len(data), (draws, len(data)))
    boot = [np.corrcoef(data[i].T)[0, 1] for i in idx]
    low, high = np.nanquantile(boot, [0.025, 0.975])
    return {
        "r": float(np.corrcoef(data.T)[0, 1]),
        "ci95": [float(low), float(high)],
        "n": len(data),
    }
