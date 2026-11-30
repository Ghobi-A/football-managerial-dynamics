"""Expected points from goal-scoring distributions."""

from math import exp, isclose, isfinite


def _poisson(rate: float, tolerance: float = 1e-12) -> list[float]:
    if not isfinite(rate) or not 0 <= rate <= 30:
        raise ValueError("Expected goal rate must be finite and between 0 and 30")
    probs = [exp(-rate)]
    cumulative = probs[0]
    while cumulative < 1 - tolerance:
        probs.append(probs[-1] * rate / len(probs))
        cumulative += probs[-1]
    return [p / cumulative for p in probs]


def outcome_probabilities(rate_for: float, rate_against: float) -> tuple[float, float, float]:
    """Independent Poisson W/D/L probabilities; rates may be forecast or realised xG."""
    home, away = _poisson(rate_for), _poisson(rate_against)
    win = draw = loss = 0.0
    for i, p in enumerate(home):
        for j, q in enumerate(away):
            if i > j:
                win += p * q
            elif i == j:
                draw += p * q
            else:
                loss += p * q
    return win, draw, loss


def expected_points(probs: tuple[float, float, float]) -> float:
    """Return 3 * P(win) + P(draw) after validating the probabilities."""
    if (
        len(probs) != 3
        or any(not isfinite(p) or p < 0 or p > 1 for p in probs)
        or not isclose(sum(probs), 1.0, abs_tol=1e-9)
    ):
        raise ValueError("Expected normalized W/D/L probabilities")
    return 3 * probs[0] + probs[1]


def goal_distribution(shot_xg: list[float]) -> list[float]:
    """Exact goal-count distribution from independent shots (Poisson-binomial).

    Keeps the difference between ten 0.1 xG shots and one 1.0 xG chance, which a
    Poisson on the match total discards.
    """
    distribution = [1.0]
    for xg in shot_xg:
        if not isfinite(xg) or not 0 <= xg <= 1:
            raise ValueError("Shot xG must be a probability")
        longer = [0.0] * (len(distribution) + 1)
        for goals, probability in enumerate(distribution):
            longer[goals] += probability * (1 - xg)
            longer[goals + 1] += probability * xg
        distribution = longer
    return distribution


def shot_outcome_probabilities(
    shots_for: list[float], shots_against: list[float]
) -> tuple[float, float, float]:
    """W/D/L probabilities from each team's shot-level xG values."""
    ours, theirs = goal_distribution(shots_for), goal_distribution(shots_against)
    win = draw = 0.0
    for i, p in enumerate(ours):
        for j, q in enumerate(theirs):
            if i > j:
                win += p * q
            elif i == j:
                draw += p * q
    return win, draw, max(0.0, 1.0 - win - draw)
