"""Evidence Support Score calculation service."""

from __future__ import annotations

from typing import Any


SCORING_RULES = [
    ("Amount match", "amount_match", 30),
    ("Merchant match", "merchant_match", 20),
    ("Date match", "date_match", 20),
    ("Delivery confirmed", "delivery_confirmed", 20),
    ("Communication found", "communication_found", 10),
]


def calculate_evidence_support_score(match_flags: dict) -> tuple[int, list[dict]]:
    """Calculate the fixed additive Evidence Support Score."""
    breakdown: list[dict[str, Any]] = []

    for evidence, flag_name, maximum_points in SCORING_RULES:
        matched = match_flags.get(flag_name, False) is True
        points_earned = maximum_points if matched else 0
        breakdown.append(
            {
                "evidence": evidence,
                "matched": matched,
                "points_earned": points_earned,
                "maximum_points": maximum_points,
            }
        )

    total_score = sum(row["points_earned"] for row in breakdown)
    total_score = max(0, min(100, total_score))
    return total_score, breakdown
