"""Read and validate the minimal canonical match CSV."""

import csv
from datetime import datetime
from pathlib import Path

from touchline_dynamics.data.schema import MatchTeam


def _optional_float(row: dict, key: str) -> float | None:
    return float(row[key]) if row.get(key) not in (None, "") else None


def read_match_csv(path: Path) -> list[MatchTeam]:
    """Read the minimal canonical CSV; source adapters are a later milestone."""
    records = []
    seen = set()
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        required = {"match_id", "team_id", "opponent_id", "kickoff", "goals_for", "goals_against"}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError("Missing canonical CSV columns")
        for row in reader:
            record = MatchTeam(
                match_id=row["match_id"],
                team_id=row["team_id"],
                opponent_id=row["opponent_id"],
                kickoff=datetime.fromisoformat(row["kickoff"]),
                goals_for=int(row["goals_for"]),
                goals_against=int(row["goals_against"]),
                xg_for=_optional_float(row, "xg_for"),
                xg_against=_optional_float(row, "xg_against"),
            )
            key = (record.match_id, record.team_id)
            if key in seen:
                raise ValueError(f"Duplicate match-team row: {key}")
            seen.add(key)
            records.append(record)
    return sorted(records, key=lambda record: record.kickoff)
