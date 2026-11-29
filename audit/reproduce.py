"""Independent reproduction of headline numbers from the validated CSVs.

Deliberately avoids importing ``touchline_dynamics.research``: every value is
recomputed with plain numpy/pandas/scipy and compared with the pipeline JSON.
Writes ``docs/audit/reproduction.md`` and exits non-zero on any mismatch.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import poisson

BATCH, CASE = Path("data/processed/run-001"), Path("data/processed/case-001")
TEAM = "10260"
IDS = {"match_id": str, "team_id": str, "opponent_id": str}
TOL, MC_TOL = 1e-6, 2e-3


def poisson_xpts(a: float, b: float) -> float:
    """3 P(win) + P(draw) from independent Poisson goal counts."""
    g = np.arange(30)
    grid = np.outer(poisson.pmf(g, a), poisson.pmf(g, b))
    return 3 * np.tril(grid, -1).sum() + np.trace(grid)


def bernoulli_dist(xg: list[float]) -> np.ndarray:
    """Goal distribution by polynomial multiplication of (1 - p + p z)."""
    dist = np.array([1.0])
    for p in xg:
        dist = np.convolve(dist, [1 - p, p])
    return dist


def shot_probs(ours: list[float], theirs: list[float]) -> np.ndarray:
    """W/D/L from two shot lists."""
    grid = np.outer(bernoulli_dist(ours), bernoulli_dist(theirs))
    return np.array([np.tril(grid, -1).sum(), np.trace(grid), np.triu(grid, 1).sum()])


def load() -> tuple[pd.DataFrame, pd.DataFrame]:
    """United case rows with phases, and all shots."""
    m = pd.read_csv(BATCH / "match_team.csv", dtype=IDS)
    s = pd.read_csv(BATCH / "shots.csv", dtype=IDS)
    ph = pd.read_csv(CASE / "case_matches.csv", dtype=IDS)[["match_id", "team_id", "phase"]]
    case = m[m.team_id == TEAM].merge(ph, on=["match_id", "team_id"])
    case = case[case.phase != "excluded"].sort_values("kickoff_utc")
    case["points"] = np.where(
        case.goals_for > case.goals_against, 3, np.where(case.goals_for == case.goals_against, 1, 0)
    )
    return case, s


def checks() -> list[tuple[str, float, float, float]]:
    """(name, reproduced, reported, tolerance) for each headline number."""
    case, shots = load()
    ext = json.loads((CASE / "extended.json").read_text())
    val = json.loads((CASE / "validation.json").read_text())
    spa = json.loads((CASE / "spatial.json").read_text())
    out = []
    for phase in ("outgoing_baseline", "incoming_1_5", "post_preseason_1_7"):
        rows = case[case.phase == phase]
        xp = np.mean([poisson_xpts(a, b) for a, b in zip(rows.xg, rows.opp_xg)])
        out.append(
            (
                f"{phase} points/match",
                rows.points.mean(),
                ext["phases"][phase]["points"]["mean"],
                TOL,
            )
        )
        out.append((f"{phase} Poisson xPts/match", xp, ext["phases"][phase]["xpts"]["mean"], TOL))
    honey = case[case.phase.str.startswith("incoming")]
    pois = sum(p - poisson_xpts(a, b) for p, a, b in zip(honey.points, honey.xg, honey.opp_xg))
    out.append(("Carrick 1-17 residual (Poisson)", pois, val["poisson_residual"], TOL))
    valid = shots[~shots.is_own_goal.astype(bool)].dropna(subset=["xg"])
    probs = []
    for r in honey.itertuples():
        g = valid[valid.match_id == r.match_id]
        probs.append(shot_probs(list(g[g.team_id == TEAM].xg), list(g[g.team_id != TEAM].xg)))
    probs = np.array(probs)
    xpts = probs[:, 0] * 3 + probs[:, 1]
    resid = honey.points.sum() - xpts.sum()
    out.append(
        ("Carrick 1-17 residual (shot-level)", resid, val["shot_level"]["observed_residual"], TOL)
    )
    rng = np.random.default_rng(7)  # different seed on purpose: checks MC stability
    u = rng.random((20000, len(probs)))
    sim = (3 * (u < probs[:, 0]) + ((u >= probs[:, 0]) & (u < probs[:, 0] + probs[:, 1]))).sum(
        axis=1
    ) - xpts.sum()
    out.append(
        (
            "P(replay residual >= observed)",
            (sim >= resid).mean(),
            val["shot_level"]["p_sim_ge_observed"],
            MC_TOL,
        )
    )
    blocks = {
        "amorim_2526": case.phase == "outgoing_baseline",
        "carrick_2627": case.phase.str.startswith("post"),
    }
    for name, mask in blocks.items():
        ids = case[mask].match_id
        conceded = valid[valid.match_id.isin(ids) & (valid.team_id != TEAM)]
        depth, y = 105 - conceded.x, conceded.y
        central = (depth <= 16.5) & (depth > 5.5) & y.between(24.84, 43.16)
        value = conceded[central].xg.sum() / mask.sum()
        out.append(
            (
                f"{name} central-box xGA/match",
                value,
                spa["blocks"][name]["defence"]["central_box"]["xg_pm"],
                5e-4,
            )
        )
    bench = np.load("data/processed/benchmark/benchmark.npz")
    bj = json.loads(Path("data/processed/benchmark/benchmark.json").read_text())
    for model in ("market", "elo_logit", "dixon_coles"):
        p = bench[model]
        ll = -np.log(p[np.arange(len(bench["y"])), bench["y"]]).mean()
        out.append((f"holdout log loss {model}", ll, bj["holdout"][model]["log_loss"], TOL))
    return out


def main() -> None:
    """Run checks, write the report, exit 1 on failure."""
    rows, failed = [], 0
    for name, got, reported, tol in checks():
        ok = abs(got - reported) <= tol
        failed += not ok
        rows.append(
            f"| {name} | {got:.6f} | {reported:.6f} | {tol:g} | {'pass' if ok else 'FAIL'} |"
        )
    head = "# Independent reproduction\n\nGenerated by `python audit/reproduce.py`. Spatial values are rounded to 3 d.p. in the pipeline JSON; tolerance reflects that.\n\n| Quantity | Reproduced | Reported | Tolerance | Result |\n|---|---|---|---|---|\n"
    Path("docs/audit/reproduction.md").write_text(head + "\n".join(rows) + "\n")
    print("\n".join(rows))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
