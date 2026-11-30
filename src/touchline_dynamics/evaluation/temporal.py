"""Chronological cross-validation splits."""

from collections.abc import Iterator, Sequence
from datetime import datetime


def expanding_splits(
    kickoffs: Sequence[datetime], min_train_groups: int, test_groups: int = 1
) -> Iterator[tuple[list[int], list[int]]]:
    """Expanding splits keeping equal kickoffs together; groups are unique times."""
    if min_train_groups < 1 or test_groups < 1:
        raise ValueError("Group counts must be positive")
    if any(t.utcoffset() is None for t in kickoffs):
        raise ValueError("Kickoffs must be timezone aware")
    times = sorted(set(kickoffs))
    for start in range(min_train_groups, len(times), test_groups):
        train_times = set(times[:start])
        test_times = set(times[start : start + test_groups])
        yield (
            [i for i, t in enumerate(kickoffs) if t in train_times],
            [i for i, t in enumerate(kickoffs) if t in test_times],
        )
