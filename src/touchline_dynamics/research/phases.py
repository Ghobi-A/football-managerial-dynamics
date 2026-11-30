"""Assign pre-specified managerial phases using recorded coaches, not results."""

import unicodedata
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

Row = dict[str, Any]


def coach_key(name: str | None) -> str:
    """Normalize accents and case while preserving the name tokens."""
    normalized = unicodedata.normalize("NFKD", name or "")
    return " ".join(
        "".join(c for c in normalized if not unicodedata.combining(c)).casefold().split()
    )


@dataclass(frozen=True)
class CaseStudy:
    """Manager timeline and team that define the case-study phases."""

    team_id: str
    baseline_season: str
    outgoing_manager: str
    incoming_manager: str
    departure: date
    appointment: date
    cutoff: date

    def __post_init__(self) -> None:
        if not self.departure <= self.appointment <= self.cutoff:
            raise ValueError("Invalid manager timeline")
        if not self.team_id or not coach_key(self.outgoing_manager):
            raise ValueError("Missing team or manager")
        if not coach_key(self.incoming_manager):
            raise ValueError("Missing incoming manager")
        if coach_key(self.incoming_manager) == coach_key(self.outgoing_manager):
            raise ValueError("Managers must differ")


def assign_phases(rows: list[Row], study: CaseStudy) -> list[Row]:  # noqa: C901 - phase rules, fully tested
    """Assign disjoint match phases and an overlapping final-ten baseline flag.

    The caller must supply a complete fixture inventory. Coach mismatches and
    unknown coaches are retained as excluded rather than silently attributed.
    """
    matches = sorted(
        (r for r in rows if str(r["team_id"]) == study.team_id),
        key=lambda r: datetime.fromisoformat(r["kickoff_utc"]),
    )
    if len({r["match_id"] for r in matches}) != len(matches):
        raise ValueError("Duplicate case-study match")
    outgoing = coach_key(study.outgoing_manager)
    incoming = coach_key(study.incoming_manager)
    old_matches, same_season, later_season = [], [], []
    result = []
    for row in matches:
        day = datetime.fromisoformat(row["kickoff_utc"]).date()
        if day > study.cutoff:
            continue
        coach = coach_key(row.get("coach"))
        phase = "excluded"
        reason = "outside_primary_comparison"
        if row["season"] == study.baseline_season and day < study.departure:
            if coach == outgoing:
                phase, reason = "outgoing_baseline", ""
            else:
                reason = "unexpected_or_unknown_outgoing_coach"
        elif study.departure <= day < study.appointment:
            reason = "interim_period"
        elif study.appointment <= day <= study.cutoff:
            if coach != incoming:
                reason = "unexpected_or_unknown_incoming_coach"
            elif row["season"] == study.baseline_season:
                same_season.append(row["match_id"])
                n = len(same_season)
                phase = (
                    "incoming_1_5" if n <= 5 else "incoming_6_10" if n <= 10 else "incoming_11_plus"
                )
                reason = ""
            else:
                later_season.append(row["match_id"])
                phase = "post_preseason_1_7" if len(later_season) <= 7 else "post_preseason_8_plus"
                reason = ""
        if phase == "outgoing_baseline":
            old_matches.append(row["match_id"])
        result.append({**row, "phase": phase, "exclusion_reason": reason})
    final_ten = set(old_matches[-10:])
    return [{**row, "outgoing_final_ten": row["match_id"] in final_ten} for row in result]
