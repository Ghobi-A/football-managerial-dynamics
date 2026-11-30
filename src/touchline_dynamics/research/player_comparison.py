"""Matched-player, matched-position descriptive physical output contrasts."""

from collections import defaultdict
from typing import Any

from touchline_dynamics.features.physical import METRICS
from touchline_dynamics.research.match_metrics import no_red_cards, number

Row = dict[str, Any]


def _true(value: Any) -> bool:
    return value is True or value == "True"


def _false(value: Any) -> bool:
    return value is False or value == "False"


def _per90(rows: list[Row], metric: str) -> float | None:
    observed = [(number(r, metric), number(r, "minutes")) for r in rows]
    valid = [(x, m) for x, m in observed if x is not None and m is not None]
    if len(valid) < 2:
        return None
    return 90 * sum(x for x, _ in valid) / sum(m for _, m in valid)


def compare_players(  # noqa: C901 - pairing rules, fully tested
    players: list[Row], matches: list[Row], before: set[str], after: set[str]
) -> list[Row]:
    """Compare starters in the same recorded position, excluding red-card games.

    Require at least two measured appearances per metric per group. Minutes-
    weighted rates are descriptive; positional IDs are provider-specific.
    """
    if before & after:
        raise ValueError("Comparison groups must be disjoint")
    match_map = {(m["match_id"], m["team_id"]): m for m in matches}
    groups: dict[tuple[str, str], dict[str, list[Row]]] = defaultdict(
        lambda: {"before": [], "after": []}
    )
    for row in players:
        match = match_map.get((row["match_id"], row["team_id"]))
        if match is None or not no_red_cards(match):
            continue
        if not _true(row.get("started")) or not _false(row.get("is_goalkeeper")):
            continue
        minutes = number(row, "minutes")
        position = row.get("position_id")
        if minutes is None or minutes < 30 or position in (None, ""):
            continue
        phase = match["phase"]
        side = "before" if phase in before else "after" if phase in after else None
        if side:
            groups[(row["player_id"], str(position))][side].append(row)
    result = []
    for (player, position), pair in sorted(groups.items()):
        a, b = pair["before"], pair["after"]
        if min(len(a), len(b)) < 2:
            continue
        for metric in METRICS:
            first, second = _per90(a, metric), _per90(b, metric)
            if first is not None and second is not None:
                result.append(
                    {
                        "player_id": player,
                        "position_id": position,
                        "metric": metric,
                        "before_per90": first,
                        "after_per90": second,
                        "difference_per90": second - first,
                        "before_appearances": sum(number(r, metric) is not None for r in a),
                        "after_appearances": sum(number(r, metric) is not None for r in b),
                    }
                )
    return result
