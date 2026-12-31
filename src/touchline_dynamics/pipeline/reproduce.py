"""Run the full analysis end to end, from raw snapshots to site data and the audit.

Each stage is the module's own ``run``/``main`` function, so this file adds no
statistics: it only orders the steps and checks prerequisites. Output
directories are recreated so a run never mixes old and new results.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from touchline_dynamics.pipeline import (
    analyze_case,
    benchmark,
    build_manifest,
    counterfactual_case,
    export_site,
    extended_case,
    falloff_case,
    fit_case,
    import_matches,
    physical_case,
    scenario_case,
    spatial_case,
    validate_case,
)

FOOTBALL_DATA = {"2025/2026": "E0_2526.csv", "2026/2027": "E0_2627.csv"}


@dataclass(frozen=True)
class Paths:
    """Locations used by a reproduction run."""

    raw: Path
    run: Path
    case: Path
    config: Path
    team: str
    site: Path = Path("site/data/case_study.json")
    audit: Path | None = Path("audit/reproduce.py")


def check_inputs(paths: Paths) -> None:
    """Fail with instructions when the private data are not present."""
    needed = [paths.raw / "fotmob" / "leagues", paths.raw / "football_data" / "E0_2526.csv"]
    missing = [str(p) for p in needed if not p.exists()]
    if missing:
        raise SystemExit(
            f"Missing {missing}. Restore data/raw from the private archive (data/README.md)."
        )


def stages(paths: Paths) -> list[tuple[str, object]]:
    """Ordered (name, zero-argument callable) pairs."""
    fd = paths.raw / "football_data"
    seasons = {season: fd / name for season, name in FOOTBALL_DATA.items()}
    bench_dir = paths.case.parent / "benchmark"
    return [
        ("manifest", lambda: build_manifest.build(paths.raw, seasons)),
        ("import", lambda: import_matches.import_matches(paths.raw / "manifest.json", paths.run)),
        ("phases", lambda: analyze_case.analyze(paths.run, paths.config, paths.case, paths.team)),
        ("segmented", lambda: fit_case.fit_case(paths.case, paths.config, paths.case / "longitudinal.json")),
        ("extended", lambda: extended_case.run(paths.run, paths.case, paths.config, paths.team)),
        ("validation", lambda: validate_case.run(paths.run, paths.case, paths.team)),
        ("physical", lambda: physical_case.run(paths.run, paths.case, paths.team)),
        ("spatial", lambda: spatial_case.run(paths.run, paths.case, paths.team, Path("reports/figures"))),
        ("counterfactual", lambda: counterfactual_case.run(paths.run, paths.case, paths.team)),
        ("falloff", lambda: falloff_case.run(paths.case, paths.team, Path("reports/figures"))),
        ("scenarios", lambda: scenario_case.run(paths.run, paths.case, paths.team)),
        ("benchmark", lambda: (bench_dir.mkdir(parents=True, exist_ok=True), benchmark.run(fd, bench_dir / "benchmark.json"))),
        ("site export", lambda: export_site.run(paths.run, paths.case, paths.team, paths.site)),
    ]  # fmt: skip


def reproduce(paths: Paths) -> None:
    """Recreate outputs and run every stage, then the independent audit."""
    check_inputs(paths)
    for directory in (paths.run, paths.case):
        shutil.rmtree(directory, ignore_errors=True)
    for name, step in stages(paths):
        print(f"[reproduce] {name}", flush=True)
        step()
    if paths.audit is not None:
        result = subprocess.run([sys.executable, str(paths.audit)], check=False)
        if result.returncode:
            raise SystemExit("Audit failed: see docs/audit/reproduction.md")
    summary = json.loads((paths.case / "validation.json").read_text())["shot_level"]
    print(f"[reproduce] done. Carrick 1-17 residual {summary['observed_residual']:+.2f}")
