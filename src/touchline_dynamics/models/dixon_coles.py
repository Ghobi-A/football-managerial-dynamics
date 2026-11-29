"""Dixon-Coles (1997) goal model with exponential time decay.

Home and away goals are Poisson with log-rates attack + defence (+ home), and a
correction ``rho`` adjusts the four low-scoring outcomes the independent model
mis-prices. ``rho = 0`` gives the independent Poisson model. Fitting uses only
matches before the forecast date, weighted by ``exp(-xi * days_ago)``.
"""

from __future__ import annotations

import numpy as np
from scipy.optimize import minimize
from scipy.stats import poisson

XI = 0.0019  # per-day decay; half-weight after about a year (Dixon & Coles' estimate)
MAX_GOALS = 10
RIDGE = 1.0  # L2 shrinkage of team parameters; stops divergence for teams with few matches


def _tau(x: np.ndarray, y: np.ndarray, lam: np.ndarray, mu: np.ndarray, rho: float) -> np.ndarray:
    """Low-score dependence correction factor."""
    tau = np.ones_like(lam)
    tau = np.where((x == 0) & (y == 0), 1 - lam * mu * rho, tau)
    tau = np.where((x == 0) & (y == 1), 1 + lam * rho, tau)
    tau = np.where((x == 1) & (y == 0), 1 + mu * rho, tau)
    tau = np.where((x == 1) & (y == 1), 1 - rho, tau)
    return np.clip(tau, 1e-10, None)


def fit(home: np.ndarray, away: np.ndarray, hg: np.ndarray, ag: np.ndarray, weights: np.ndarray,
        n_teams: int, use_rho: bool = True, start: np.ndarray | None = None) -> np.ndarray:  # fmt: skip
    """Weighted maximum likelihood; returns [attack(n), defence(n), home, rho]."""

    def negloglik(params: np.ndarray) -> float:
        att, dfn = params[:n_teams], params[n_teams : 2 * n_teams]
        home_adv, rho = params[-2], params[-1] if use_rho else 0.0
        lam = np.exp(att[home] + dfn[away] + home_adv)
        mu = np.exp(att[away] + dfn[home])
        ll = poisson.logpmf(hg, lam) + poisson.logpmf(ag, mu) + np.log(_tau(hg, ag, lam, mu, rho))
        penalty = 10 * att.sum() ** 2 + RIDGE * (att**2 + dfn**2).sum()  # sum-to-zero + shrinkage
        return -(weights * ll).sum() + penalty

    x0 = start if start is not None else np.r_[np.zeros(2 * n_teams), 0.25, -0.05]
    bounds = [(None, None)] * (2 * n_teams) + [(None, None), (-0.2, 0.2) if use_rho else (0, 0)]
    return minimize(negloglik, x0, method="L-BFGS-B", bounds=bounds).x


def outcome_probs(params: np.ndarray, n_teams: int, h: int, a: int) -> tuple[float, float, float]:
    """Home win, draw, away win probabilities for one fixture."""
    att, dfn, home_adv, rho = (
        params[:n_teams],
        params[n_teams : 2 * n_teams],
        params[-2],
        params[-1],
    )
    lam, mu = np.exp(att[h] + dfn[a] + home_adv), np.exp(att[a] + dfn[h])
    goals = np.arange(MAX_GOALS + 1)
    grid = np.outer(poisson.pmf(goals, lam), poisson.pmf(goals, mu))
    x, y = np.meshgrid(goals, goals, indexing="ij")
    grid *= _tau(x, y, np.full_like(grid, lam), np.full_like(grid, mu), rho)
    grid /= grid.sum()
    return float(np.tril(grid, -1).sum()), float(np.trace(grid)), float(np.triu(grid, 1).sum())
