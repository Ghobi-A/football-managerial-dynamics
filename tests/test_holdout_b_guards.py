"""score_future_holdout.py must refuse to run early or on changed model code.

Every test works on temporary copies; the real frozen files and spec are only read.
"""

import json
import shutil
from pathlib import Path

import pandas as pd
import pytest

from touchline_dynamics.pipeline import score_future_holdout as sfh
from touchline_dynamics.pipeline.verify_frozen import mismatches

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "docs/models/frozen_spec.json"


def _season(raw: Path, n: int) -> None:
    """A synthetic E0_2627.csv with ``n`` rows (contents irrelevant to the guards)."""
    raw.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"HomeTeam": ["Club A"] * n, "AwayTeam": ["Club B"] * n}).to_csv(
        raw / "E0_2627.csv", index=False
    )


def _frozen_copy(tmp_path: Path) -> Path:
    """Copy the spec and each frozen file into ``tmp_path`` with the same relative paths."""
    for rel in json.loads(SPEC.read_text())["sha256"]:
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / rel, tmp_path / rel)
    (tmp_path / "docs/models").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(SPEC, tmp_path / "docs/models/frozen_spec.json")
    return tmp_path


def test_refuses_before_season_end(tmp_path, monkeypatch):
    monkeypatch.chdir(_frozen_copy(tmp_path))
    _season(tmp_path / "raw", sfh.SEASON_MATCHES - 1)
    with pytest.raises(SystemExit, match="Holdout not complete"):
        sfh.check_guards(tmp_path / "raw")


def test_refuses_on_hash_mismatch(tmp_path, monkeypatch):
    root = _frozen_copy(tmp_path)
    monkeypatch.chdir(root)
    _season(root / "raw", sfh.SEASON_MATCHES)
    sfh.check_guards(root / "raw")  # the untouched copy passes both guards
    elo = root / "src/touchline_dynamics/models/elo.py"
    elo.write_text(elo.read_text() + "\n# edited\n")
    with pytest.raises(SystemExit, match="Model code changed"):
        sfh.check_guards(root / "raw")


def test_verify_frozen_matches_real_tree_and_flags_edits(tmp_path):
    assert mismatches(SPEC, ROOT) == []
    root = _frozen_copy(tmp_path)
    (root / "src/touchline_dynamics/pipeline/benchmark.py").write_text("changed\n")
    bad = mismatches(root / "docs/models/frozen_spec.json", root)
    assert len(bad) == 1 and bad[0].startswith("src/touchline_dynamics/pipeline/benchmark.py")
