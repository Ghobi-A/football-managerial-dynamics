"""Command-line entry point: ``python -m touchline_dynamics {demo,reproduce}``."""

import argparse
from pathlib import Path

from touchline_dynamics.models.expected_points import expected_points, outcome_probabilities


def demo() -> None:
    """Print a synthetic expected-points example (no real data)."""
    probs = outcome_probabilities(1.7, 1.2)
    print("Synthetic example only (not real match data)")
    print(f"W/D/L: {probs}; expected points: {expected_points(probs):.3f}")


def main() -> None:
    """Parse arguments and dispatch."""
    parser = argparse.ArgumentParser(description="Touchline Dynamics")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("demo")
    rep = sub.add_parser("reproduce", help="run the full analysis from data/raw")
    rep.add_argument("--raw", type=Path, default=Path("data/raw"))
    rep.add_argument("--run", type=Path, default=Path("data/processed/run-001"))
    rep.add_argument("--case", type=Path, default=Path("data/processed/case-001"))
    rep.add_argument("--config", type=Path, default=Path("configs/manchester_united.toml"))
    rep.add_argument("--team-id", default="10260")
    args = parser.parse_args()
    if args.command == "demo":
        demo()
        return
    from touchline_dynamics.pipeline.reproduce import Paths, reproduce

    reproduce(Paths(args.raw, args.run, args.case, args.config, args.team_id))


if __name__ == "__main__":
    main()
