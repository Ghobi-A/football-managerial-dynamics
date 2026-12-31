"""Fit transparent exploratory time-series models to case_matches.csv."""

import argparse
import csv
import json
import tomllib
from datetime import UTC, datetime
from pathlib import Path

from touchline_dynamics.research.longitudinal import fit_segmented, scan_change_points


def _numeric(row: dict, key: str) -> float | None:
    """Derived outcomes may be negative; provider measurements may not."""
    value = row.get(key)
    return None if value in ("", None) else float(value)


def _sample(rows: list[dict], outcome: str, baseline: str, full_spell: bool) -> list[dict]:
    return [
        row
        for row in rows
        if row["phase"] != "excluded"
        and (full_spell or row["season"] == baseline)
        and _numeric(row, outcome) is not None
        and _numeric(row, "prior_opponent_xgd") is not None
        and row.get("is_home") in ("True", "False")
    ]


def _fit_sample(
    rows: list[dict], outcome: str, baseline: str, full_spell: bool, intervention: datetime
) -> dict:
    sample = _sample(rows, outcome, baseline, full_spell)
    sample.sort(key=lambda row: datetime.fromisoformat(row["kickoff_utc"]))
    times = [datetime.fromisoformat(row["kickoff_utc"]) for row in sample]
    y = [_numeric(row, outcome) for row in sample]
    controls = {
        "home": [float(row["is_home"] == "True") for row in sample],
        "prior_opponent_xgd": [_numeric(row, "prior_opponent_xgd") for row in sample],
    }
    if full_spell:
        controls["later_season"] = [float(row["season"] != baseline) for row in sample]
    eligible = sum(
        row["phase"] != "excluded" and (full_spell or row["season"] == baseline) for row in rows
    )
    result = {"eligible_matches": eligible, "complete_cases": len(sample), "models": {}}
    for name, covariates in (("unadjusted_same_sample", {}), ("context_adjusted", controls)):
        try:
            result["models"][name] = {
                "segmented": fit_segmented(times, y, intervention, covariates),
                "change_point_scan": scan_change_points(times, y, covariates),
            }
        except ValueError as exc:
            result["models"][name] = {"not_fit": str(exc)}
    return result


def fit_case(case_dir: Path, config: Path, output: Path) -> dict:
    """Fit segmented models for each outcome and write them to ``output``."""
    with config.open("rb") as handle:
        study = tomllib.load(handle)["study"]
    intervention = datetime.fromisoformat(study["incoming_appointment_date"]).replace(tzinfo=UTC)
    with (case_dir / "case_matches.csv").open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        raise ValueError("No case matches")
    result = {
        "interpretation": "Associations only. HAC intervals are approximate in small samples.",
        "intervention": intervention.isoformat(),
        "outcomes": {},
    }
    for outcome in ("xgd", "npxgd", "physical_index"):
        result["outcomes"][outcome] = {
            label: _fit_sample(rows, outcome, study["baseline_season"], full, intervention)
            for label, full in (("same_season", False), ("full_spell", True))
        }
    with output.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, allow_nan=False)
    return result


def main() -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case_dir", type=Path)
    parser.add_argument("config", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(json.dumps(fit_case(args.case_dir, args.config, args.output), indent=2))


if __name__ == "__main__":
    main()
