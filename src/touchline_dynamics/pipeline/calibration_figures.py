"""Holdout A reliability diagrams: the market against the best learned model, per class.

Reads the quantile-bin reliability curves already in ``results.json``; no new
statistics are computed. "Best learned" is the non-market, non-base-rate model
with the lowest Holdout A log loss. Holdout A is COMPROMISED (see model cards).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from touchline_dynamics.pipeline.model_card import NAMES  # noqa: E402

REFERENCE = ("market", "base_rate")
CLASSES = ("home", "draw", "away")
COLOURS = {"market": "#1d4e6e", "learned": "#c2410c"}  # matches the falloff figure
FILENAME = "holdout_a_reliability.png"


def best_learned(result: dict) -> str:
    """Learned model with the lowest Holdout A log loss."""
    hold = result["holdout"]
    return min((k for k in hold if k not in REFERENCE), key=lambda k: hold[k]["log_loss"])


def figure(result: dict, path: Path) -> Path:
    """Three panels (home, draw, away), observed frequency against mean forecast."""
    curves = result["holdout_reliability"]
    learned = best_learned(result)
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.6), sharey=True)
    for ax, cls in zip(axes, CLASSES, strict=True):
        ax.plot([0, 1], [0, 1], color="grey", lw=0.5)
        for model, colour in (("market", COLOURS["market"]), (learned, COLOURS["learned"])):
            fc, obs = zip(*curves[model][cls], strict=True)
            ax.plot(fc, obs, marker="o", color=colour, label=NAMES.get(model, model))
        ax.set_title(f"{cls.capitalize()} (5 quantile bins)", fontsize=10)
        ax.set_xlabel("Mean forecast probability")
        ax.set_xlim(0, 0.85)
        ax.set_ylim(0, 0.85)
    axes[0].set_ylabel("Observed frequency")
    axes[0].legend(fontsize=8, frameon=False)
    n = result["holdout"]["market"]["n"]
    fig.suptitle(f"Holdout A reliability, n = {n} (COMPROMISED holdout)", fontsize=10)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def main() -> None:
    """CLI: ``calibration_figures RESULTS_JSON FIGURES_DIR``."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    parser.add_argument("figures", type=Path)
    args = parser.parse_args()
    figure(json.loads(args.results.read_text()), args.figures / FILENAME)


if __name__ == "__main__":
    main()
