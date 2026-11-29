"""Bayesian single change-point detection for a shift in mean.

The model does not know when the manager changed. For every possible split of
the series it compares "one mean before, another after" with "one mean
throughout", integrating the unknown means and variance out analytically
(normal-inverse-gamma prior). If the data place the change somewhere other
than the dismissal, that is evidence against a simple manager story.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import lgamma, log, pi

import numpy as np


@dataclass(frozen=True)
class ChangePointResult:
    """Posterior over change locations and evidence for any change at all."""

    posterior: np.ndarray  # P(change after index i | a change happened)
    candidates: np.ndarray  # index i: last observation of the first segment
    prob_change: float  # P(a change exists), prior 0.5

    @property
    def most_likely(self) -> int:
        """Index of the last observation before the most probable change."""
        return int(self.candidates[int(np.argmax(self.posterior))])


def log_marginal(values: np.ndarray, prior_mean: float, prior_var: float) -> float:
    """Log marginal likelihood of a segment under a weak conjugate prior.

    Prior: mean ~ N(prior_mean, sigma^2 / kappa), sigma^2 ~ InvGamma(a, b) with
    kappa = 0.1, a = 1 and b = prior_var, i.e. roughly one pseudo-observation.
    """
    kappa, a, b = 0.1, 1.0, prior_var
    n = len(values)
    mean = values.mean()
    kappa_n = kappa + n
    a_n = a + n / 2
    spread = ((values - mean) ** 2).sum()
    b_n = b + 0.5 * spread + kappa * n * (mean - prior_mean) ** 2 / (2 * kappa_n)
    return (
        lgamma(a_n)
        - lgamma(a)
        + a * log(b)
        - a_n * log(b_n)
        + 0.5 * (log(kappa) - log(kappa_n))
        - n / 2 * log(2 * pi)
    )


def detect_change(values: np.ndarray, min_segment: int = 4) -> ChangePointResult:
    """Posterior over a single mean shift, requiring ``min_segment`` points each side."""
    values = np.asarray(values, dtype=float)
    if len(values) < 2 * min_segment:
        raise ValueError("Series too short for the requested minimum segment")
    prior_mean, prior_var = float(values.mean()), float(values.var())
    candidates = np.arange(min_segment - 1, len(values) - min_segment)
    log_evidence = np.array(
        [
            log_marginal(values[: i + 1], prior_mean, prior_var)
            + log_marginal(values[i + 1 :], prior_mean, prior_var)
            for i in candidates
        ]
    )
    peak = log_evidence.max()
    weights = np.exp(log_evidence - peak)
    log_change = peak + log(weights.mean())  # uniform prior over locations
    log_none = log_marginal(values, prior_mean, prior_var)
    prob_change = 1 / (1 + np.exp(log_none - log_change))
    return ChangePointResult(weights / weights.sum(), candidates, float(prob_change))
