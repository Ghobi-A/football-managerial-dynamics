"""A small seeded synthetic league in the canonical import format (no real data).

Twenty teams, a double round robin in "2025/26" and a single one in "2026/27". Team "10260"
changes coach on the dates in ``configs/manchester_united.toml`` so every
pipeline stage has the phases it expects. Goals are derived from shot outcomes,
so score reconstruction and goal accounting hold by construction.
"""

from __future__ import annotations

import csv
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import numpy as np

TEAMS = [str(10260 + i) for i in range(20)]
UNITED = "10260"
POSITIONS = [11, 32, 34, 36, 38, 64, 66, 83, 85, 87, 115]
PHYSICAL = ("distance_m", "running_m", "sprinting_m", "sprint_count")
TEAM_STATS = (
    "possession", "xg", "xg_open_play", "xg_set_play", "npxg", "xgot", "shots", "shots_on_target",
    "big_chances", "touches_opp_box", "passes", "accurate_passes", "opp_half_passes", "tackles",
    "interceptions", "clearances", "fouls", "duels_won", "red_cards", *PHYSICAL,
    "xg_h1", "distance_m_h1", "running_m_h1", "sprinting_m_h1", "sprint_count_h1",
    "xg_h2", "distance_m_h2", "running_m_h2", "sprinting_m_h2", "sprint_count_h2",
)  # fmt: skip


def _round_robin(teams: list[str]) -> list[list[tuple[str, str]]]:
    """Circle-method single round robin."""
    rot, rounds = teams[:], []
    for r in range(len(teams) - 1):
        pairs = [(rot[i], rot[-1 - i]) for i in range(len(teams) // 2)]
        rounds.append([(a, b) if r % 2 else (b, a) for a, b in pairs])
        rot = [rot[0], rot[-1], *rot[1:-1]]
    return rounds


def _coach(team: str, kickoff: datetime) -> str:
    """United's coach timeline mirrors the case study; others keep one coach."""
    if team != UNITED:
        return f"Coach {team}"
    day = kickoff.date().isoformat()
    if day < "2026-01-05":
        return "Ruben Amorim"
    if day < "2026-01-13":
        return "Darren Fletcher"
    return "Michael Carrick" if day <= "2026-11-12" else "Next Coach"


def _shots(rng: np.random.Generator, match_id: str, team: str) -> list[dict]:
    """Shots with xG, xGOT, zone-like coordinates and an outcome."""
    rows = []
    for k in range(int(rng.integers(6, 18))):
        xg = float(np.clip(rng.beta(1.2, 9), 0.01, 0.95))
        penalty = k == 0 and rng.random() < 0.08
        xg = 0.79 if penalty else xg
        on_target = rng.random() < 0.4
        goal = on_target and rng.random() < min(0.95, xg * 2.2)
        outcome = "Goal" if goal else "AttemptSaved" if on_target else "Miss"
        rows.append(
            {
                "match_id": match_id, "shot_id": f"{match_id}-{team}-{k}", "team_id": team, "player_id": f"{team}-p{k % 11}",
                "minute": int(rng.integers(1, 95)), "added_minute": "", "period": "FirstHalf" if k % 2 else "SecondHalf",
                "xg": round(xg, 4), "xgot": round(min(0.99, xg * 1.4), 4) if on_target else 0.0,
                "situation": "Penalty" if penalty else rng.choice(["RegularPlay", "FromCorner", "FastBreak", "SetPiece"]),
                "outcome": outcome, "is_own_goal": False,
                "x": round(float(rng.uniform(80, 104)), 2), "y": round(float(rng.uniform(10, 58)), 2),
            }
        )  # fmt: skip
    return rows


def _side(rng: np.random.Generator, shots: list[dict]) -> dict:
    """Team stats consistent with its shots."""
    xg = sum(s["xg"] for s in shots)
    pen = sum(s["xg"] for s in shots if s["situation"] == "Penalty")
    halves = {f"{m}_h{h}": float(rng.normal(base / 2, base / 40)) for h in (1, 2) for m, base in
              (("distance_m", 112000), ("running_m", 22000), ("sprinting_m", 2200), ("sprint_count", 105))}  # fmt: skip
    row = {
        "possession": float(rng.uniform(35, 65)), "xg": round(xg, 3), "xg_open_play": round(xg - pen, 3),
        "xg_set_play": 0.0, "npxg": round(xg - pen, 3), "xgot": round(sum(s["xgot"] for s in shots), 3),
        "shots": len(shots), "shots_on_target": sum(s["outcome"] != "Miss" for s in shots), "big_chances": 1,
        "touches_opp_box": int(rng.integers(15, 40)), "passes": int(rng.integers(350, 600)), "accurate_passes": 0,
        "opp_half_passes": 150, "tackles": 15, "interceptions": 10, "clearances": 15, "fouls": 11, "duels_won": 50,
        "red_cards": 0, "xg_h1": round(xg / 2, 3), "xg_h2": round(xg / 2, 3), **halves,
    }  # fmt: skip
    row["accurate_passes"] = int(row["passes"] * 0.82)
    for m in PHYSICAL:
        row[m] = row[f"{m}_h1"] + row[f"{m}_h2"]
    return row


def _players(rng: np.random.Generator, match_id: str, team: str) -> list[dict]:
    """Eleven starters and two substitutes with per-player running."""
    rows = []
    for k in range(13):
        start = k < 11
        minutes = (
            90
            if start and k < 9
            else int(rng.integers(60, 90))
            if start
            else int(rng.integers(5, 30))
        )
        rows.append(
            {
                "match_id": match_id, "team_id": team, "player_id": f"{team}-p{k}", "player": f"Player {team}-{k}",
                "is_goalkeeper": k == 0, "started": start, "position_id": POSITIONS[k % 11],
                "distance_m": round(float(rng.normal(10500, 600)) * minutes / 90), "running_m": round(float(rng.normal(2100, 250)) * minutes / 90),
                "sprinting_m": round(float(rng.normal(220, 50)) * minutes / 90), "sprint_count": round(float(rng.normal(11, 3)) * minutes / 90),
                "minutes": minutes, "rating": 6.8, "top_speed_kmh": 31.0, "touches": 50, "defensive_actions": 5,
                "recoveries": 4, "duels_won": 4, "duels_lost": 4,
            }
        )  # fmt: skip
    return rows


def _fixtures() -> list[tuple[str, int, datetime, str, str]]:
    """(season, round, kickoff, home, away) for both seasons."""
    single = _round_robin(TEAMS)
    out = []
    for season, start, cycles in (
        ("2025/26", datetime(2025, 8, 16, 15, tzinfo=UTC), 2),
        ("2026/27", datetime(2026, 8, 22, 15, tzinfo=UTC), 1),
    ):
        rounds = [
            r if c % 2 == 0 else [(b, a) for a, b in r] for c in range(cycles) for r in single
        ]
        for i, pairs in enumerate(rounds):
            for home, away in pairs:
                out.append((season, i + 1, start + timedelta(days=7 * i), home, away))
    return out  # fmt: skip


def build(batch: Path, seed: int = 0) -> None:
    """Write match_team.csv, player_match.csv, shots.csv and coverage.json to ``batch``."""
    rng = np.random.default_rng(seed)
    teams_rows, players, shots = [], [], []
    for n, (season, rnd, kickoff, home, away) in enumerate(_fixtures()):
        match_id = str(900000 + n)
        side_shots = {t: _shots(rng, match_id, t) for t in (home, away)}
        stats = {t: _side(rng, side_shots[t]) for t in (home, away)}
        goals = {t: sum(s["outcome"] == "Goal" for s in side_shots[t]) for t in (home, away)}
        for team, opp, is_home in ((home, away, True), (away, home, False)):
            row = {"match_id": match_id, "kickoff_utc": kickoff.isoformat(), "round": rnd, "team_id": team,
                   "team": "Manchester United" if team == UNITED else f"Team {team}", "opponent_id": opp,
                   "opponent": f"Team {opp}", "is_home": is_home, "coach": _coach(team, kickoff), "formation": "4-2-3-1",
                   "goals_for": goals[team], "goals_against": goals[opp], **stats[team],
                   **{f"opp_{k}": v for k, v in stats[opp].items()}, "season": season, "source": "synthetic",
                   "snapshot_sha256": "0" * 64, "retrieved_at": "2026-11-29T00:00:00+00:00"}  # fmt: skip
            teams_rows.append(row)
            players += [{**p, "season": season} for p in _players(rng, match_id, team)]
        shots += [{**s, "season": season} for t in (home, away) for s in side_shots[t]]
    batch.mkdir(parents=True, exist_ok=True)
    for name, rows in (("match_team", teams_rows), ("player_match", players), ("shots", shots)):
        with (batch / f"{name}.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    matches = len(teams_rows) // 2
    coverage = {"manifest_sha256": "synthetic", "expected_matches": matches, "imported_matches": matches, "partial": False,
                "rows": {"match_team": len(teams_rows), "player_match": len(players), "shots": len(shots)}}  # fmt: skip
    (batch / "coverage.json").write_text(json.dumps(coverage))


# --- Synthetic Football-Data.co.uk files for the Phase 5 benchmark smoke run ----------------
FD_TEAMS = [f"Club {c}" for c in "ABCDEFGH"]
FD_SEASONS = ["1617", "1718", "1819", "1920", "2021", "2122", "2223", "2324", "2425", "2526", "2627"]  # fmt: skip


def _fd_rows(rng: np.random.Generator, season: str, strength: dict[str, float]) -> list[dict]:
    """Double round robin, one round a week from 1 August; 2026/27 runs past 1 December."""
    first = _round_robin(FD_TEAMS)
    rounds = first + [[(a, h) for h, a in rnd] for rnd in first]
    start = datetime(2000 + int(season[:2]), 8 + (season == "2627") * 2, 1)
    rows = []
    for r, rnd in enumerate(rounds):
        for home, away in rnd:
            date = start + timedelta(days=7 * r + int(rng.integers(0, 3)))  # varied rest days
            lam_h, lam_a = np.exp(0.3 + strength[home] - strength[away]), np.exp(strength[away] - strength[home])  # fmt: skip
            hg, ag = int(rng.poisson(lam_h)), int(rng.poisson(lam_a))
            p = np.array([lam_h, 0.9, lam_a]) / (lam_h + 0.9 + lam_a)
            odds = np.round(1 / (p * 1.04 * rng.uniform(0.95, 1.05, 3)), 2)
            hs, as_ = int(rng.integers(5, 20)), int(rng.integers(3, 16))
            rows.append({"Div": "E0", "Date": date.strftime("%d/%m/%Y"), "HomeTeam": home, "AwayTeam": away,
                         "FTHG": hg, "FTAG": ag, "HS": hs, "AS": as_, "HST": hs // 3, "AST": as_ // 3,
                         "PSCH": odds[0], "PSCD": odds[1], "PSCA": odds[2]})  # fmt: skip
    return rows


def build_football_data(raw: Path, seed: int = 0) -> None:
    """Write ``E0_<season>.csv`` for every benchmark season (synthetic, eight clubs).

    The 2026/27 file deliberately contains rows on and after 1 December 2026, so
    tests can check that the Phase 5 pipeline never reads Holdout B rows.
    """
    rng = np.random.default_rng(seed)
    strength = {t: float(s) for t, s in zip(FD_TEAMS, rng.normal(0, 0.3, len(FD_TEAMS)), strict=True)}  # fmt: skip
    raw.mkdir(parents=True, exist_ok=True)
    for season in FD_SEASONS:
        rows = _fd_rows(rng, season, strength)
        with (raw / f"E0_{season}.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
