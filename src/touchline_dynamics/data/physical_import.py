"""Offline adapters for already-authorized provider exports; no network access."""

from collections.abc import Mapping
from typing import Any

from touchline_dynamics.features.physical import METRICS, PhysicalOutput

KEYS = (
    "physical_metrics_distance_covered",
    "physical_metrics_running",
    "physical_metrics_sprinting",
    "physical_metrics_number_of_sprints",
)


def _number(value: Any) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool):
        raise ValueError("Boolean is not a physical measurement")
    return float(value)


def team_physical(payload: Mapping[str, Any], period: str = "All") -> dict[str, PhysicalOutput]:
    """Extract home/away output from an authorized decoded match payload."""
    groups = payload["content"]["stats"]["Periods"][period]["stats"]
    metrics = {side: dict.fromkeys(METRICS) for side in ("home", "away")}
    seen = set()
    for group in groups:
        if group.get("key") != "physical_metrics":
            continue
        for item in group["stats"]:
            key = item.get("key")
            if key not in KEYS:
                continue
            if key in seen:
                raise ValueError(f"Duplicate physical metric: {key}")
            seen.add(key)
            pair = item["stats"]
            if len(pair) != 2:
                raise ValueError("Expected home/away pair")
            name = METRICS[KEYS.index(key)]
            for side, value in zip(metrics, pair, strict=False):
                metrics[side][name] = _number(value)
    return {side: PhysicalOutput(**values) for side, values in metrics.items()}


def player_physical(player: Mapping[str, Any]) -> tuple[PhysicalOutput, float | None, float | None]:
    """Return additive metrics, minutes, top speed; ignore absent stats."""
    stats: dict[str, float | None] = {}
    relevant = (*KEYS, "minutes_played", "physical_metrics_topspeed")
    for group in player.get("stats") or []:
        for item in group["stats"].values():
            key = item.get("key")
            if key not in relevant:
                continue
            value = _number(item["stat"].get("value"))
            if key in stats and stats[key] != value:
                raise ValueError(f"Conflicting player metric: {key}")
            stats[key] = value
    output = PhysicalOutput(*(stats.get(key) for key in KEYS))
    return output, stats.get("minutes_played"), stats.get("physical_metrics_topspeed")
