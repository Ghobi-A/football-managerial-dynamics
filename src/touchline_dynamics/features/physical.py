"""Exploratory physical output, not physiological fitness."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from math import isfinite
from statistics import mean, stdev

METRICS = ("distance_m", "running_m", "sprinting_m", "sprint_count")
DEFAULT_WEIGHTS = (0.20, 0.30, 0.25, 0.25)


@dataclass(frozen=True)
class PhysicalOutput:
    """Team or player physical output for one match (metres and counts)."""

    distance_m: float | None
    running_m: float | None
    sprinting_m: float | None
    sprint_count: float | None

    def __post_init__(self) -> None:
        for value in self.values():
            if value is not None and (not isfinite(value) or value < 0):
                raise ValueError("Physical metrics must be finite and nonnegative")

    def values(self) -> tuple[float | None, ...]:
        """Return the metrics in canonical order."""
        return (self.distance_m, self.running_m, self.sprinting_m, self.sprint_count)

    def per90(self, minutes: float, minimum: float = 30) -> "PhysicalOutput | None":
        """Normalize additive player metrics; do not scale top speed."""
        if not isfinite(minutes) or minutes < 0 or not 0 < minimum <= 90:
            raise ValueError("Invalid minutes or minimum")
        if minutes < minimum:
            return None
        return PhysicalOutput(*(None if x is None else x * 90 / minutes for x in self.values()))


@dataclass(frozen=True)
class PhysicalReference:
    """League reference means and scales used to z-score physical output."""

    means: tuple[float, ...]
    scales: tuple[float, ...]
    size: int

    def __post_init__(self) -> None:
        if len(self.means) != 4 or len(self.scales) != 4 or self.size < 2:
            raise ValueError("Reference must contain four metrics and at least two rows")
        if any(not isfinite(x) for x in self.means):
            raise ValueError("Reference means must be finite")
        if any(not isfinite(x) or x <= 0 for x in self.scales):
            raise ValueError("Reference metrics must have positive finite variance")


def fit_reference(rows: Sequence[PhysicalOutput]) -> PhysicalReference:
    """Fit complete-case reference; caller must freeze cohort before scoring."""
    complete = [r.values() for r in rows if None not in r.values()]
    if len(complete) < 2:
        raise ValueError("Insufficient complete reference rows")
    columns = list(zip(*complete, strict=False))
    return PhysicalReference(
        tuple(mean(c) for c in columns), tuple(stdev(c) for c in columns), len(complete)
    )


def physical_score(
    row: PhysicalOutput,
    reference: PhysicalReference,
    weights: Mapping[str, float] | None = None,
) -> float | None:
    """Score complete rows only; missing data must remain visible."""
    if weights is not None and set(weights) != set(METRICS):
        raise ValueError("Weights must name exactly the four physical metrics")
    w = DEFAULT_WEIGHTS if weights is None else tuple(weights[k] for k in METRICS)
    if any(not isfinite(x) or x < 0 for x in w) or abs(sum(w) - 1) > 1e-9:
        raise ValueError("Weights must be nonnegative and sum to one")
    values = row.values()
    if None in values:
        return None
    z = [(x - m) / s for x, m, s in zip(values, reference.means, reference.scales, strict=False)]
    return 50 + 10 * sum(a * b for a, b in zip(w, z, strict=False))
