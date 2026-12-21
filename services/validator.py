"""Dispute validation service for mock transaction cross-checks."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any


def _normalize_text(value: Any) -> str:
    """Normalize text for exact, case-insensitive comparison."""
    return " ".join(str(value).strip().lower().split())


def _to_decimal(value: Any) -> Decimal | None:
    """Safely convert a value to a decimal amount."""
    if value is None:
        return None

    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None


def _to_date(value: Any) -> date | None:
    """Safely normalize supported date representations to ``date``."""
    if value is None:
        return None

    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    if isinstance(value, str):
        try:
            return date.fromisoformat(value.strip())
        except ValueError:
            try:
                return datetime.fromisoformat(value.strip()).date()
            except ValueError:
                return None

    return None


def _empty_validation_result(transaction_id: Any) -> dict[str, Any]:
    """Return a safe validation result when no transaction is found."""
    return {
        "transaction_found": False,
        "transaction_id": transaction_id,
        "matched_transaction": None,
        "match_flags": {
            "merchant_match": False,
            "amount_match": False,
            "date_match": False,
            "delivery_confirmed": False,
            "communication_found": False,
        },
    }


def validate_dispute(dispute: dict, transactions: dict) -> dict:
    """Validate a submitted dispute against the mock transaction dataset."""
    transaction_id = dispute.get("transaction_id")
    transaction = transactions.get(transaction_id)

    if transaction is None:
        return _empty_validation_result(transaction_id)

    dispute_amount = _to_decimal(dispute.get("amount"))
    transaction_amount = _to_decimal(transaction.get("amount"))
    dispute_date = _to_date(dispute.get("transaction_date"))
    transaction_date = _to_date(transaction.get("transaction_date"))

    amount_match = (
        dispute_amount is not None
        and transaction_amount is not None
        and abs(dispute_amount - transaction_amount) <= Decimal("0.01")
    )
    date_match = (
        dispute_date is not None
        and transaction_date is not None
        and dispute_date == transaction_date
    )

    match_flags = {
        "merchant_match": _normalize_text(dispute.get("merchant_name")) == _normalize_text(
            transaction.get("merchant_name")
        ),
        "amount_match": amount_match,
        "date_match": date_match,
        "delivery_confirmed": _normalize_text(dispute.get("delivery_status"))
        == "delivered",
        "communication_found": bool(dispute.get("communication_found", False)),
    }

    return {
        "transaction_found": True,
        "transaction_id": transaction_id,
        "matched_transaction": dict(transaction),
        "match_flags": match_flags,
    }
