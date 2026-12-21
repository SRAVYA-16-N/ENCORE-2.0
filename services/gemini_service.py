"""Local deterministic explanation engine for the ResolvAI Prototype.

This prototype uses hardcoded rule-based explanations instead of Gemini,
external AI services, API keys, or network calls.
"""

from __future__ import annotations

from typing import Any


EXPLANATION_SOURCE = "Hardcoded rule engine"

EVIDENCE_LABELS = {
    "merchant_match": "Merchant match",
    "amount_match": "Amount match",
    "date_match": "Transaction date match",
    "delivery_confirmed": "Delivery confirmed",
    "communication_found": "Communication found",
}


def _clamp_score(score: Any) -> int:
    """Safely normalize the supplied Evidence Support Score."""
    try:
        numeric_score = int(score)
    except (TypeError, ValueError):
        numeric_score = 0

    return max(0, min(100, numeric_score))


def _format_amount(value: Any) -> str:
    """Format a numeric amount to two decimal places when possible."""
    try:
        return f"{float(value):.2f}"
    except (TypeError, ValueError):
        return ""


def _safe_text(value: Any) -> str:
    """Return a clean text value without displaying missing data as None."""
    if value is None:
        return ""

    return str(value).strip()


def _build_context_sentence(dispute: dict) -> str:
    """Build a short dispute context sentence from available fields."""
    transaction_id = _safe_text(dispute.get("transaction_id"))
    merchant_name = _safe_text(dispute.get("merchant_name"))
    amount = _format_amount(dispute.get("amount"))

    parts = []
    if transaction_id:
        parts.append(f"Transaction {transaction_id}")
    if merchant_name:
        parts.append(f"for {merchant_name}")
    if amount:
        parts.append(f"with disputed amount {amount}")

    if not parts:
        return ""

    return " ".join(parts) + "."


def _build_score_summary(score: int) -> str:
    """Return deterministic explanation wording for a score range."""
    if score == 100:
        return "All configured evidence checks passed for this dispute."
    if 70 <= score <= 99:
        return (
            "Most configured evidence checks support the submitted dispute, "
            "but one or more checks require investigator attention."
        )
    if 40 <= score <= 69:
        return (
            "The available evidence is mixed. Some checks support the submitted "
            "dispute, while other checks did not pass."
        )
    if 1 <= score <= 39:
        return "Only limited supporting evidence was identified for the submitted dispute."

    return "None of the configured evidence checks passed for the submitted dispute."


def _build_evidence_lists(match_flags: dict) -> tuple[list[str], list[str]]:
    """Split configured evidence labels into matched and unmatched groups."""
    matched_evidence = []
    unmatched_evidence = []

    for flag_name, label in EVIDENCE_LABELS.items():
        if match_flags.get(flag_name, False) is True:
            matched_evidence.append(label)
        else:
            unmatched_evidence.append(label)

    return matched_evidence, unmatched_evidence


def _format_bullets(items: list[str], empty_message: str) -> str:
    """Format a Markdown bullet list or fallback message."""
    if not items:
        return empty_message

    return "\n".join(f"- {item}" for item in items)


def generate_case_explanation(
    dispute: dict,
    validation_results: dict,
    evidence_support_score: int,
    score_breakdown: list[dict],
) -> tuple[str, str]:
    """Generate a local investigator-facing explanation for a dispute case."""
    del score_breakdown

    dispute = dispute or {}
    validation_results = validation_results or {}
    match_flags = validation_results.get("match_flags") or {}
    score = _clamp_score(evidence_support_score)

    matched_evidence, unmatched_evidence = _build_evidence_lists(match_flags)
    context_sentence = _build_context_sentence(dispute)
    score_summary = _build_score_summary(score)

    if validation_results.get("transaction_found", False) is True:
        transaction_lookup = (
            "The selected transaction ID was found in the mock transaction records."
        )
    else:
        transaction_lookup = (
            "The selected transaction ID was not found in the mock transaction records."
        )

    supporting_text = _format_bullets(
        matched_evidence,
        "All configured evidence checks passed."
        if not unmatched_evidence
        else "No configured evidence checks passed.",
    )
    unmatched_text = _format_bullets(
        unmatched_evidence,
        "No configured evidence checks failed.",
    )

    context_line = f"\n\n{context_sentence}" if context_sentence else ""
    explanation = (
        "### Case Summary\n\n"
        f"The submitted dispute received an Evidence Support Score of {score} / 100."
        f"{context_line}\n\n"
        f"{score_summary}\n\n"
        "### Supporting Evidence\n\n"
        f"{supporting_text}\n\n"
        "### Unmatched or Unavailable Evidence\n\n"
        f"{unmatched_text}\n\n"
        "### Transaction Lookup\n\n"
        f"{transaction_lookup}\n\n"
        "### Investigator Review\n\n"
        "The Evidence Support Score is an evidence summary only. The case remains "
        "under Investigator Review and requires a manual investigator decision."
    )

    return explanation, EXPLANATION_SOURCE
