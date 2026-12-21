"""Manual investigator Resolution service for the ResolvAI Prototype."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


DECISION_STATUS_MAP = {
    "Approve": "Resolved — Approved",
    "Reject": "Resolved — Rejected",
    "Escalate": "Escalated for Senior Review",
}


def _clamp_score(score: Any) -> int:
    """Safely normalize a score to the 0-100 range."""
    try:
        numeric_score = int(score)
    except (TypeError, ValueError):
        numeric_score = 0

    return max(0, min(100, numeric_score))


def validate_resolution_input(
    decision: str,
    investigator_notes: str,
) -> tuple[bool, str]:
    """Validate a manual investigator Resolution decision and notes."""
    if decision not in DECISION_STATUS_MAP:
        return False, "Select a Resolution decision."

    notes = (investigator_notes or "").strip()
    if not notes:
        return False, "Investigator notes are required."

    if len("".join(notes.split())) < 10:
        return False, "Investigator notes must contain at least 10 characters."

    if len(notes) > 1000:
        return False, "Investigator notes must not exceed 1000 characters."

    return True, ""


def create_resolution_record(
    decision: str,
    investigator_notes: str,
    evidence_support_score: int,
) -> dict:
    """Create a JSON-serializable manual Resolution record."""
    return {
        "decision": decision,
        "status": DECISION_STATUS_MAP[decision],
        "investigator_notes": (investigator_notes or "").strip(),
        "evidence_support_score": _clamp_score(evidence_support_score),
        "resolved_at": datetime.now(timezone.utc).isoformat(),
    }
