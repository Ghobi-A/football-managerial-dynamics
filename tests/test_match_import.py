import gzip
import hashlib
import json

import pytest

from touchline_dynamics.pipeline.import_matches import import_matches
from touchline_dynamics.sources.fotmob.parse import parse_match_teams, parse_players, to_number


def payload():
    stats = [
        {"key": "expected_goals", "stats": [1.5, 0.9]},
        {"key": "physical_metrics_distance_covered", "stats": [110000, 112000]},
        {"key": "physical_metrics_running", "stats": [24000, 25000]},
        {"key": "physical_metrics_sprinting", "stats": [2000, 2500]},
        {"key": "physical_metrics_number_of_sprints", "stats": [100, 120]},
    ]
    return {
        "general": {"matchId": 1, "matchTimeUTCDate": "2026-01-01T15:00:00Z"},
        "header": {
            "teams": [{"id": 10, "name": "A", "score": 1}, {"id": 20, "name": "B", "score": 0}],
        },
        "content": {
            "stats": {"Periods": {"All": {"stats": [{"stats": stats}]}}},
            "playerStats": {
                "p": {
                    "id": 101,
                    "teamId": 10,
                    "name": "Synthetic player",
                    "stats": [
                        {"stats": {"minutes": {"key": "minutes_played", "stat": {"value": 90}}}}
                    ],
                }
            },
            "shotmap": {"shots": [{"id": 2, "teamId": 10, "expectedGoals": 0.3}]},
        },
    }


def manifest(tmp_path):
    raw = gzip.compress(json.dumps(payload()).encode())
    (tmp_path / "1.json.gz").write_bytes(raw)
    doc = {
        "source": "fotmob",
        "permission_reference": "synthetic fixture only",
        "expected_completed_match_ids": ["1"],
        "matches": [
            {
                "match_id": "1",
                "path": "1.json.gz",
                "sha256": hashlib.sha256(raw).hexdigest(),
                "retrieved_at": "2026-01-02T00:00:00Z",
                "finished": True,
                "season": "2025/26",
            }
        ],
    }
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(doc))
    return path, doc


def test_reciprocity_and_missing_halves():
    a, b = parse_match_teams(payload())
    assert a["team_id"] == b["opponent_id"]
    assert a["xg"] == b["opp_xg"]
    assert a["sprint_count"] == 100
    assert a["distance_m_h1"] is None
    assert parse_players(payload())[0]["distance_m"] is None


def test_numeric():
    assert to_number("443 (83%)") == 443
    assert to_number("59%") == 59
    with pytest.raises(ValueError):
        to_number("12 nonsense")


def test_batch(tmp_path):
    path, _ = manifest(tmp_path)
    output = tmp_path / "out"
    result = import_matches(path, output)
    assert result["rows"] == {"match_team": 2, "player_match": 1, "shots": 1}
    assert result["coverage_by_season"]["2025/26"]["complete_physical_rows"] == 2
    assert (output / "coverage.json").exists()


def test_partial_is_explicit(tmp_path):
    path, doc = manifest(tmp_path)
    doc["expected_completed_match_ids"].append("2")
    path.write_text(json.dumps(doc))
    with pytest.raises(ValueError, match="Missing"):
        import_matches(path, tmp_path / "out")
    result = import_matches(path, tmp_path / "partial", allow_partial=True)
    assert result["missing_match_ids"] == ["2"]


def test_hash_mismatch(tmp_path):
    path, doc = manifest(tmp_path)
    doc["matches"][0]["sha256"] = "bad"
    path.write_text(json.dumps(doc))
    with pytest.raises(ValueError, match="hash mismatch"):
        import_matches(path, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_orphan_shot(tmp_path):
    path, doc = manifest(tmp_path)
    p = payload()
    p["content"]["shotmap"]["shots"][0]["teamId"] = 99
    raw = gzip.compress(json.dumps(p).encode())
    (tmp_path / "1.json.gz").write_bytes(raw)
    doc["matches"][0]["sha256"] = hashlib.sha256(raw).hexdigest()
    path.write_text(json.dumps(doc))
    with pytest.raises(ValueError, match="Orphan"):
        import_matches(path, tmp_path / "out")
