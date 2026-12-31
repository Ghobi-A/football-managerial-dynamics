"""Phase 5 pipeline: synthetic smoke run, Holdout B exclusion and table rendering."""

import json
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")  # LightGBM threads only add overhead on tiny data

import pandas as pd
import pytest

from tests.synthetic_league import build_football_data
from touchline_dynamics.pipeline import calibration_figures, model_card, phase5
from touchline_dynamics.pipeline.fetch_football_data import rows_before


def test_rows_before_drops_rows_from_first_december():
    text = "Date,HomeTeam\n30/11/2026,A\n01/12/2026,B\n02/12/2026,C\n"
    assert rows_before(text).splitlines() == ["Date,HomeTeam", "30/11/2026,A"]


@pytest.fixture(scope="module")
def smoke(tmp_path_factory):
    """Run the whole Phase 5 pipeline once on the synthetic league (SYNTHETIC numbers)."""
    root = tmp_path_factory.mktemp("phase5")
    build_football_data(root / "raw")
    result = phase5.run(root / "raw", root / "out")
    return root, result


def test_smoke_writes_results_and_curves(smoke):
    root, result = smoke
    saved = json.loads((root / "out/results.json").read_text())
    assert saved["holdout_a_status"] == "COMPROMISED"
    assert saved["bootstrap"] == {
        "draws": 2000,
        "seed": 42,
        "interval": "95% paired match bootstrap",
    }
    assert set(saved["holdout"]) == set(model_card.NAMES)
    curve = pd.read_csv(root / "out/reliability/market.csv")
    assert set(curve["class"]) == {"home", "draw", "away"} and len(curve) == 15


def test_smoke_never_stages_holdout_b(smoke):
    root, result = smoke
    raw = pd.read_csv(root / "raw/E0_2627.csv")
    staged = pd.read_csv(root / "out/staged_raw/E0_2627.csv")
    assert (pd.to_datetime(raw.Date, dayfirst=True) >= "2026-12-01").any()
    assert (pd.to_datetime(staged.Date, dayfirst=True) < phase5.HOLDOUT_A_END).all()
    holdout_a = len(pd.read_csv(root / "raw/E0_2526.csv")) + len(staged)
    assert result["holdout"]["market"]["n"] == holdout_a


def test_smoke_table_and_figure(smoke, tmp_path):
    root, result = smoke
    doc = f"intro\n{model_card.BEGIN}\nold\n{model_card.END}\ntail\n"
    rendered = model_card.render(doc, result)
    assert rendered.startswith("intro\n") and rendered.endswith("tail\n")
    assert rendered.count("\n| ") == 1 + len(model_card.NAMES)  # separator + one row per model
    assert model_card.render(rendered, result) == rendered
    assert model_card.diff(rendered, rendered) == ""
    assert "+| Market |" in model_card.diff(doc, rendered)
    path = calibration_figures.figure(result, tmp_path / "fig.png")
    assert path.stat().st_size > 0


def test_interval_formatting():
    assert model_card.interval([-0.0049, 0.0301]) == "[−0.005, +0.030]"
    assert model_card.interval([-0.0001, 0.0]) == "[+0.000, +0.000]"
    assert model_card.interval(None) == "—"
