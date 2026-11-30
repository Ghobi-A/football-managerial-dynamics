"""Elapsed-time terms for a single intervention."""

from datetime import datetime


def segmented_terms(kickoff: datetime, intervention: datetime) -> tuple[float, int, float]:
    """Centered elapsed days, post indicator and post-intervention slope term."""
    if kickoff.utcoffset() is None or intervention.utcoffset() is None:
        raise ValueError("Dates must be timezone aware")
    days = (kickoff - intervention).total_seconds() / 86400
    return days, int(days >= 0), max(days, 0.0)
