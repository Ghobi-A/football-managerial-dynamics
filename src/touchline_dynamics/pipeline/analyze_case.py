"""Run reproducible descriptive analysis on a validated local import."""

import argparse
import csv
import json
import tomllib
from dataclasses import asdict
from datetime import UTC, date, datetime
from pathlib import Path

from touchline_dynamics.research.match_metrics import (
    league_reference,
    match_metrics,
    phase_summary,
    prior_opponent_xgd,
)
from touchline_dynamics.research.phases import CaseStudy, assign_phases
from touchline_dynamics.research.player_comparison import compare_players


def _read_csv(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def analyze(batch: Path, config: Path, output: Path, team_id: str) -> dict:
    """Refuse partial fixture batches; emit descriptive outputs, not causal findings."""
    audit = json.loads((batch / "coverage.json").read_text(encoding="utf-8"))
    if audit["partial"] or audit["imported_matches"] != audit["expected_matches"]:
        raise ValueError("Complete fixture inventory required for phase numbering")
    with config.open("rb") as handle:
        study = tomllib.load(handle)["study"]
    case = CaseStudy(
        team_id,
        study["baseline_season"],
        study["outgoing_manager"],
        study["incoming_manager"],
        date.fromisoformat(study["transition_date"]),
        date.fromisoformat(study["incoming_appointment_date"]),
        date.fromisoformat(study["analysis_cutoff"]),
    )
    league = _read_csv(batch / "match_team.csv")
    players = _read_csv(batch / "player_match.csv")
    if len(league) != audit["rows"]["match_team"] or len(players) != audit["rows"]["player_match"]:
        raise ValueError("Table counts differ from import audit")
    if len({(r["match_id"], r["team_id"]) for r in league}) != len(league):
        raise ValueError("Duplicate match-team rows")
    cutoff = datetime.combine(case.departure, datetime.min.time(), tzinfo=UTC)
    reference = league_reference(league, case.baseline_season, cutoff)
    matches = assign_phases(league, case)
    if not matches:
        raise ValueError("Case-study team not present")
    metrics = [
        {
            **match_metrics(row, reference),
            "prior_opponent_xgd": prior_opponent_xgd(row, league),
        }
        for row in matches
    ]
    before = {"outgoing_baseline"}
    after = {"post_preseason_1_7", "post_preseason_8_plus"}
    paired = compare_players(players, matches, before, after)
    result = {
        "input_manifest_sha256": audit["manifest_sha256"],
        "physical_reference": asdict(reference),
        "excluded_matches": sum(r["phase"] == "excluded" for r in matches),
        "phase_summaries": phase_summary(metrics),
        "player_metric_contrasts": len(paired),
        "interpretation": "Descriptive comparisons only; no causal or fitness claims.",
    }
    output.mkdir(parents=True, exist_ok=False)
    _write_csv(output / "case_matches.csv", metrics)
    _write_csv(output / "matched_players.csv", paired)
    (output / "summary.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def main() -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("batch", type=Path)
    parser.add_argument("config", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--team-id", required=True)
    args = parser.parse_args()
    print(json.dumps(analyze(args.batch, args.config, args.output, args.team_id), indent=2))


if __name__ == "__main__":
    main()
