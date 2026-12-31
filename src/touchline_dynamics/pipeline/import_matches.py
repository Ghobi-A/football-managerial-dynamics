"""Validate and import a manifest of permitted local match exports."""

import argparse
import csv
import gzip
import hashlib
import json
import tempfile
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

from touchline_dynamics.features.physical import METRICS
from touchline_dynamics.sources.fotmob.parse import (
    HALF_STATS,
    PLAYER_STATS,
    TEAM_STATS,
    parse_match_teams,
    parse_players,
    parse_shots,
)

PROVENANCE = ["season", "source", "snapshot_sha256", "retrieved_at"]
STATS = list(TEAM_STATS.values()) + [
    f"{stem}_{half}" for half in ("h1", "h2") for stem in TEAM_STATS.values() if stem in HALF_STATS
]
COLUMNS = {
    "match_team": [
        "match_id",
        "kickoff_utc",
        "round",
        "team_id",
        "team",
        "opponent_id",
        "opponent",
        "is_home",
        "coach",
        "formation",
        "goals_for",
        "goals_against",
        *STATS,
        *(f"opp_{s}" for s in STATS),
    ],
    "player_match": [
        "match_id",
        "team_id",
        "player_id",
        "player",
        "is_goalkeeper",
        "started",
        "position_id",
        *PLAYER_STATS.values(),
    ],
    "shots": [
        "match_id",
        "shot_id",
        "team_id",
        "player_id",
        "minute",
        "added_minute",
        "period",
        "xg",
        "xgot",
        "situation",
        "outcome",
        "is_own_goal",
        "x",
        "y",
    ],
}


def _load_snapshot(root: Path, entry: dict) -> dict:
    path = (root / entry["path"]).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError("Snapshot path escapes manifest directory")
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != entry["sha256"]:
        raise ValueError(f"Snapshot hash mismatch: {path.name}")
    payload = json.loads(gzip.decompress(raw) if path.suffix == ".gz" else raw)
    if "props" in payload:
        payload = payload["props"]["pageProps"]
    if str(payload["general"]["matchId"]) != str(entry["match_id"]):
        raise ValueError("Manifest and payload match IDs differ")
    status = payload["header"].get("status") or {}
    if status.get("finished") is False or status.get("cancelled"):
        raise ValueError("Fixture not completed")
    return payload


def _unique(rows: list[dict], keys: tuple[str, ...]) -> None:
    seen = set()
    for row in rows:
        key = tuple(row[k] for k in keys)
        if key in seen:
            raise ValueError(f"Duplicate row: {key}")
        seen.add(key)


def _parse(payload: dict) -> dict[str, list[dict]]:
    teams = parse_match_teams(payload)
    players = parse_players(payload)
    shots = parse_shots(payload)
    valid = {row["team_id"] for row in teams}
    if any(row["team_id"] not in valid for row in players + shots):
        raise ValueError("Orphan player or shot team")
    _unique(players, ("match_id", "player_id"))
    _unique(shots, ("match_id", "shot_id"))
    return {"match_team": teams, "player_match": players, "shots": shots}


def _coverage(rows: dict[str, list[dict]]) -> dict[str, Any]:
    counts: dict[str, Counter] = {}
    for row in rows["match_team"]:
        group = counts.setdefault(row["season"], Counter())
        group["team_rows"] += 1
        group["complete_physical_rows"] += int(all(row[k] is not None for k in METRICS))
        group["complete_xg_rows"] += int(row["xg"] is not None and row["opp_xg"] is not None)
        group["known_coach_rows"] += int(bool(row["coach"]))
    for row in rows["player_match"]:
        group = counts[row["season"]]
        group["player_rows"] += 1
        group["complete_player_physical_rows"] += int(all(row[k] is not None for k in METRICS))
    return {season: dict(count) for season, count in sorted(counts.items())}


def _manifest(path: Path, allow_partial: bool) -> tuple[dict, list[str]]:
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if manifest.get("source") != "fotmob" or not manifest.get("permission_reference"):
        raise ValueError("Declare source and documented permission reference")
    entries = manifest["matches"]
    expected = [str(x) for x in manifest["expected_completed_match_ids"]]
    if not expected or len(expected) != len(set(expected)):
        raise ValueError("Expected completed match IDs must be nonempty and unique")
    actual = [str(e["match_id"]) for e in entries]
    if not actual or len(actual) != len(set(actual)) or not set(actual) <= set(expected):
        raise ValueError("Snapshot IDs must be nonempty, unique and expected")
    missing = sorted(set(expected) - set(actual))
    if missing and not allow_partial:
        raise ValueError(f"Missing {len(missing)} expected matches; use --allow-partial explicitly")
    return manifest, missing


def import_matches(manifest_path: Path, output: Path, allow_partial: bool = False) -> dict:
    """Fail closed on corrupt snapshots; publish only a validated complete batch."""
    manifest, missing = _manifest(manifest_path, allow_partial)
    rows: dict[str, list[dict]] = {name: [] for name in COLUMNS}
    for entry in manifest["matches"]:
        retrieved = datetime.fromisoformat(entry["retrieved_at"])
        if retrieved.utcoffset() is None or entry.get("finished") is not True:
            raise ValueError("Require timezone-aware retrieval and verified completed match")
        if not entry.get("season"):
            raise ValueError("Missing season")
        payload = _load_snapshot(manifest_path.parent, entry)
        for table, records in _parse(payload).items():
            for record in records:
                rows[table].append(
                    {
                        **record,
                        "season": entry["season"],
                        "source": manifest["source"],
                        "snapshot_sha256": entry["sha256"],
                        "retrieved_at": retrieved.isoformat(),
                    }
                )
    report = {
        "schema_version": 1,
        "manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
        "expected_matches": len(manifest["expected_completed_match_ids"]),
        "imported_matches": len(manifest["matches"]),
        "missing_match_ids": missing,
        "partial": bool(missing),
        "rows": {name: len(records) for name, records in rows.items()},
        "coverage_by_season": _coverage(rows),
    }
    if output.exists():
        raise FileExistsError("Use a new output directory for each snapshot")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        staging = Path(temp) / "batch"
        staging.mkdir()
        for table, records in rows.items():
            with (staging / f"{table}.csv").open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=COLUMNS[table] + PROVENANCE)
                writer.writeheader()
                writer.writerows(records)
        (staging / "coverage.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        staging.rename(output)
    return report


def main() -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--allow-partial", action="store_true")
    args = parser.parse_args()
    print(json.dumps(import_matches(args.manifest, args.output, args.allow_partial), indent=2))


if __name__ == "__main__":
    main()
