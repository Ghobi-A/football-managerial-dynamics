"""Parse authorized FotMob exports without network access."""

import re
from datetime import datetime
from math import isfinite
from typing import Any

Row = dict[str, Any]
TEAM_STATS = {
    "BallPossesion": "possession",
    "expected_goals": "xg",
    "expected_goals_open_play": "xg_open_play",
    "expected_goals_set_play": "xg_set_play",
    "expected_goals_non_penalty": "npxg",
    "expected_goals_on_target": "xgot",
    "total_shots": "shots",
    "ShotsOnTarget": "shots_on_target",
    "big_chance": "big_chances",
    "touches_opp_box": "touches_opp_box",
    "passes": "passes",
    "accurate_passes": "accurate_passes",
    "opposition_half_passes": "opp_half_passes",
    "matchstats.headers.tackles": "tackles",
    "interceptions": "interceptions",
    "clearances": "clearances",
    "fouls": "fouls",
    "duel_won": "duels_won",
    "red_cards": "red_cards",
    "physical_metrics_distance_covered": "distance_m",
    "physical_metrics_running": "running_m",
    "physical_metrics_sprinting": "sprinting_m",
    "physical_metrics_number_of_sprints": "sprint_count",
}
HALF_STATS = {"distance_m", "running_m", "sprinting_m", "sprint_count", "xg"}
PLAYER_STATS = {
    **{k: v for k, v in TEAM_STATS.items() if v in HALF_STATS - {"xg"}},
    "minutes_played": "minutes",
    "rating_title": "rating",
    "physical_metrics_topspeed": "top_speed_kmh",
    "touches": "touches",
    "defensive_actions": "defensive_actions",
    "recoveries": "recoveries",
    "duel_won": "duels_won",
    "duel_lost": "duels_lost",
}
_NUMBER = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*(?:%|\(\d+(?:\.\d+)?%\))?\s*$")


def to_number(value: Any) -> float | None:
    """Parse numeric stats and strings such as '443 (83%)' without guessing."""
    if value is None or value in ("", "-", "N/A"):
        return None
    if isinstance(value, bool):
        raise ValueError("Boolean is not a measurement")
    if isinstance(value, (int, float)):
        number = float(value)
    else:
        match = _NUMBER.fullmatch(str(value))
        if not match:
            raise ValueError(f"Unrecognized numeric stat: {value!r}")
        number = float(match.group(1))
    if not isfinite(number) or number < 0:
        raise ValueError("Stats must be finite and nonnegative")
    return number


def _identifier(value: Any) -> str:
    if value is None or isinstance(value, bool) or not str(value).strip():
        raise ValueError("Missing or invalid identifier")
    return str(value)


def _merge(stats: Row, key: str, value: Any) -> None:
    if key in stats and stats[key] != value:
        raise ValueError(f"Conflicting duplicate stat: {key}")
    stats[key] = value


def period_stats(props: Row, period: str) -> dict[str, tuple[Any, Any]]:
    """Extract home/away pairs; absent groups remain missing."""
    periods = (props["content"].get("stats") or {}).get("Periods") or {}
    found: dict[str, tuple[Any, Any]] = {}
    for group in (periods.get(period) or {}).get("stats", []):
        for stat in group.get("stats", []):
            key = stat.get("key")
            if key not in TEAM_STATS or stat.get("type") == "title":
                continue
            values = stat.get("stats")
            if values is None:
                continue
            if len(values) != 2:
                raise ValueError(f"Invalid home/away pair: {key}")
            _merge(found, key, tuple(to_number(x) for x in values))
    return found


def _side_stats(props: Row, side: int) -> Row:
    full = period_stats(props, "All")
    row = {stem: full.get(key, (None, None))[side] for key, stem in TEAM_STATS.items()}
    for period, suffix in (("FirstHalf", "h1"), ("SecondHalf", "h2")):
        stats = period_stats(props, period)
        for key, stem in TEAM_STATS.items():
            if stem in HALF_STATS:
                row[f"{stem}_{suffix}"] = stats.get(key, (None, None))[side]
    return row


def parse_match_teams(props: Row) -> list[Row]:
    """Two reciprocal team rows; completion must be verified by fixture manifest."""
    general, header = props["general"], props["header"]
    teams = header["teams"]
    if len(teams) != 2 or teams[0]["id"] == teams[1]["id"]:
        raise ValueError("Expected distinct home and away teams")
    kickoff = datetime.fromisoformat(general["matchTimeUTCDate"])
    if kickoff.utcoffset() is None:
        raise ValueError("Kickoff must include timezone")
    lineup = props["content"].get("lineup") or {}
    sides = [_side_stats(props, i) for i in range(2)]
    scores = [to_number(t["score"]) for t in teams]
    if any(s is None or not s.is_integer() for s in scores):
        raise ValueError("Missing or invalid completed match score")
    rows = []
    for side, lineup_key in enumerate(("homeTeam", "awayTeam")):
        other = 1 - side
        team_lineup = lineup.get(lineup_key) or {}
        coach = team_lineup.get("coach") or {}
        row = {
            "match_id": _identifier(general["matchId"]),
            "kickoff_utc": kickoff.isoformat(),
            "round": general.get("matchRound"),
            "team_id": _identifier(teams[side]["id"]),
            "team": teams[side]["name"],
            "opponent_id": _identifier(teams[other]["id"]),
            "opponent": teams[other]["name"],
            "is_home": side == 0,
            "coach": coach.get("name"),
            "formation": team_lineup.get("formation"),
            "goals_for": int(scores[side]),
            "goals_against": int(scores[other]),
            **sides[side],
            **{f"opp_{k}": v for k, v in sides[other].items()},
        }
        rows.append(row)
    return rows


def _positions(props: Row) -> dict[str, tuple[bool, Any]]:
    result = {}
    lineup = props["content"].get("lineup") or {}
    for side in ("homeTeam", "awayTeam"):
        team = lineup.get(side) or {}
        for started, group in ((True, "starters"), (False, "subs")):
            for player in team.get(group) or []:
                position = player.get("positionId", player.get("usualPlayingPositionId"))
                _merge(result, _identifier(player["id"]), (started, position))
    return result


def _player_stats(player: Row) -> Row:
    stats: Row = {}
    for group in player.get("stats") or []:
        for item in (group.get("stats") or {}).values():
            column = PLAYER_STATS.get(item.get("key"))
            if column:
                value = to_number((item.get("stat") or {}).get("value"))
                if value is not None:
                    _merge(stats, column, value)
    return stats


def parse_players(props: Row) -> list[Row]:
    """Return observed appearances; unplayed or unmeasured minutes are excluded."""
    match_id = _identifier(props["general"]["matchId"])
    positions = _positions(props)
    rows = []
    for player in (props["content"].get("playerStats") or {}).values():
        stats = _player_stats(player)
        if not stats.get("minutes"):
            continue
        player_id = _identifier(player["id"])
        started, position = positions.get(player_id, (None, None))
        rows.append(
            {
                "match_id": match_id,
                "team_id": _identifier(player["teamId"]),
                "player_id": player_id,
                "player": player["name"],
                "is_goalkeeper": player.get("isGoalkeeper"),
                "started": started,
                "position_id": position,
                **{column: stats.get(column) for column in PLAYER_STATS.values()},
            }
        )
    return rows


def parse_shots(props: Row) -> list[Row]:
    """Preserve provider coordinates, period, situation and own-goal flags."""
    match_id = _identifier(props["general"]["matchId"])
    shots = (props["content"].get("shotmap") or {}).get("shots") or []
    rows = []
    for shot in shots:
        xg = to_number(shot.get("expectedGoals"))
        if xg is not None and xg > 1:
            raise ValueError("Shot xG cannot exceed one")
        rows.append(
            {
                "match_id": match_id,
                "shot_id": _identifier(shot["id"]),
                "team_id": _identifier(shot["teamId"]),
                "player_id": shot.get("playerId"),
                "minute": to_number(shot.get("min")),
                "added_minute": to_number(shot.get("minAdded")),
                "period": shot.get("period"),
                "xg": xg,
                "xgot": to_number(shot.get("expectedGoalsOnTarget")),
                "situation": shot.get("situation"),
                "outcome": shot.get("eventType"),
                "is_own_goal": shot.get("isOwnGoal"),
                "x": to_number(shot.get("x")),
                "y": to_number(shot.get("y")),
            }
        )
    return rows
