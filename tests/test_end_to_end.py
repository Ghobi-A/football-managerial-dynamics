"""Run every analysis stage on the synthetic league and check invariants."""

import json
from pathlib import Path

import pandas as pd
import pytest

from tests.synthetic_league import UNITED, build
from touchline_dynamics.pipeline import (
    analyze_case,
    counterfactual_case,
    export_site,
    extended_case,
    falloff_case,
    fit_case,
    physical_case,
    scenario_case,
    spatial_case,
    validate_case,
)
from touchline_dynamics.research.match_state import validate_scores
from touchline_dynamics.research.validation import accounting_gap, decompose

CONFIG = Path("configs/manchester_united.toml")


@pytest.fixture(scope="module")
def outputs(tmp_path_factory):
    root = tmp_path_factory.mktemp("e2e")
    batch, case = root / "run", root / "case"
    build(batch)
    analyze_case.analyze(batch, CONFIG, case, UNITED)
    fit_case.fit_case(case, CONFIG, case / "longitudinal.json")
    extended_case.run(batch, case, CONFIG, UNITED)
    validate_case.run(batch, case, UNITED)
    physical_case.run(batch, case, UNITED)
    spatial_case.run(batch, case, UNITED, root / "figures")
    counterfactual_case.run(batch, case, UNITED)
    falloff_case.run(case, UNITED, root / "figures")
    scenario_case.run(batch, case, UNITED)
    export_site.run(batch, case, UNITED, root / "site.json")
    return batch, case, root


def test_every_stage_writes_its_output(outputs):
    _, case, root = outputs
    for name in ("summary.json", "longitudinal.json", "extended.json", "validation.json", "physical.json",
                 "spatial.json", "counterfactual.json", "scenarios.json", "falloff.json"):  # fmt: skip
        assert json.loads((case / name).read_text())
    assert (root / "figures" / "shot_maps_by_block.png").exists()
    site = json.loads((root / "site.json").read_text())
    assert {"phases", "validation", "physical", "spatial", "scenario_grid"} <= set(site)


def test_invariants_hold_on_synthetic_league(outputs):
    batch, case, _ = outputs
    ids = {"match_id": str, "team_id": str, "opponent_id": str}
    matches = pd.read_csv(batch / "match_team.csv", dtype=ids)
    shots = pd.read_csv(batch / "shots.csv", dtype=ids)
    assert validate_scores(shots, matches) == 1.0
    phases = pd.read_csv(case / "case_matches.csv", dtype=ids)
    united = matches[matches.team_id == UNITED].merge(
        phases[["match_id", "team_id", "phase"]], on=["match_id", "team_id"]
    )
    assert accounting_gap(decompose(united, shots, UNITED)).abs().max() < 1e-9
    validation = json.loads((case / "validation.json").read_text())
    assert 0 <= validation["shot_level"]["p_sim_ge_observed"] <= 1
    assert set(validation["by_block"]) == {"amorim_2526", "carrick_2526", "carrick_2627"}


def test_site_export_contains_no_match_level_rows(outputs):
    _, _, root = outputs
    text = (root / "site.json").read_text()
    assert "match_id" not in text and "player_id" not in text
