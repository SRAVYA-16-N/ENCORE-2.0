"""Streamlit application shell for the ResolvAI Prototype."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

import streamlit as st
import streamlit.components.v1 as components

from data.mock_transactions import MOCK_TRANSACTIONS
from services.gemini_service import generate_case_explanation
from services.graph_builder import build_evidence_graph, render_graph_html
from services.resolution_service import (
    create_resolution_record,
    validate_resolution_input,
)
from services.scoring import calculate_evidence_support_score
from services.validator import validate_dispute


def initialize_session_state() -> None:
    """Initialize session state keys required by the application shell."""
    defaults = {
        "current_dispute": None,
        "validation_results": None,
        "evidence_support_score": 0,
        "score_breakdown": [],
        "case_status": "No Active Case",
        "explanation": None,
        "explanation_source": None,
        "resolution_record": None,
        "resolution_decision": None,
        "investigator_notes": "",
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def get_merchant_options() -> list[str]:
    """Return merchant options for the New Dispute form."""
    merchants = {
        transaction["merchant_name"]
        for transaction in MOCK_TRANSACTIONS.values()
    }
    return [""] + sorted(merchants)


def get_transaction_id_options() -> list[str]:
    """Return transaction ID options for the New Dispute form."""
    return [""] + sorted(MOCK_TRANSACTIONS.keys())


def build_dispute_payload(
    transaction_id: str,
    merchant_name: str,
    amount: float,
    transaction_date: date,
    delivery_status: str,
    communication_found: bool,
) -> dict[str, Any]:
    """Build a structured dispute payload from submitted form values."""
    return {
        "transaction_id": transaction_id,
        "merchant_name": merchant_name,
        "amount": amount,
        "transaction_date": transaction_date.isoformat(),
        "delivery_status": delivery_status,
        "communication_found": communication_found,
        "submitted_at": datetime.now().isoformat(timespec="seconds"),
        "status": "Investigator Review",
    }


def validate_dispute_form(
    transaction_id: str,
    merchant_name: str,
    amount: float,
    transaction_date: date | None,
) -> list[str]:
    """Return basic form validation errors for required dispute fields."""
    errors = []

    if not transaction_id:
        errors.append("Transaction ID must be selected.")

    if not merchant_name:
        errors.append("Merchant must be selected.")

    if amount <= 0:
        errors.append("Amount must be greater than 0.")

    if transaction_date is None:
        errors.append("Transaction date must be entered.")

    return errors


def render_new_dispute_form() -> None:
    """Render the New Dispute form and store submitted cases in session state."""
    st.header("New Dispute")

    with st.form("new_dispute_form"):
        transaction_id = st.selectbox("Transaction ID", get_transaction_id_options())
        merchant_name = st.selectbox("Merchant Name", get_merchant_options())
        amount = st.number_input("Amount", min_value=0.0, step=0.01, format="%.2f")
        transaction_date = st.date_input("Transaction Date", value=None)
        delivery_status = st.selectbox(
            "Delivery Status",
            ["Delivered", "In Transit", "Delayed", "Cancelled"],
        )
        communication_choice = st.radio("Communication Found", ["Yes", "No"])

        submitted = st.form_submit_button("Submit Dispute")

    if not submitted:
        return

    validation_errors = validate_dispute_form(
        transaction_id=transaction_id,
        merchant_name=merchant_name,
        amount=amount,
        transaction_date=transaction_date,
    )

    if validation_errors:
        for error in validation_errors:
            st.error(error)
        return

    dispute_payload = build_dispute_payload(
        transaction_id=transaction_id,
        merchant_name=merchant_name,
        amount=amount,
        transaction_date=transaction_date,
        delivery_status=delivery_status,
        communication_found=communication_choice == "Yes",
    )
    validation_results = validate_dispute(dispute_payload, MOCK_TRANSACTIONS)
    score, breakdown = calculate_evidence_support_score(
        validation_results.get("match_flags", {})
    )

    st.session_state.current_dispute = dispute_payload
    st.session_state.validation_results = validation_results
    st.session_state.evidence_support_score = score
    st.session_state.score_breakdown = breakdown
    st.session_state.case_status = "Investigator Review"
    st.session_state.explanation = None
    st.session_state.explanation_source = None
    st.session_state.resolution_record = None
    st.session_state.resolution_decision = None
    st.session_state.investigator_notes = ""
    st.success("Dispute submitted successfully.")


def format_dispute_for_display(dispute: dict[str, Any]) -> list[dict[str, str]]:
    """Format a submitted dispute for Investigator Console display."""
    return [
        {"Field": "Transaction ID", "Value": str(dispute.get("transaction_id", ""))},
        {"Field": "Merchant", "Value": str(dispute.get("merchant_name", ""))},
        {"Field": "Amount", "Value": f"{float(dispute.get('amount', 0)):.2f}"},
        {
            "Field": "Transaction Date",
            "Value": str(dispute.get("transaction_date", "")),
        },
        {
            "Field": "Delivery Status",
            "Value": str(dispute.get("delivery_status", "")),
        },
        {
            "Field": "Communication Found",
            "Value": "Yes" if dispute.get("communication_found") is True else "No",
        },
        {"Field": "Submitted Time", "Value": str(dispute.get("submitted_at", ""))},
    ]


def format_yes_no(value: Any) -> str:
    """Format a truthy value as a deterministic Yes/No string."""
    return "Yes" if value is True else "No"


def build_validation_display_rows(
    validation_results: dict | None,
) -> list[dict[str, str]]:
    """Build readable cross-validation display rows."""
    if not validation_results:
        validation_results = {}

    match_flags = validation_results.get("match_flags") or {}
    return [
        {
            "Check": "Transaction found",
            "Result": format_yes_no(validation_results.get("transaction_found")),
        },
        {
            "Check": "Merchant match",
            "Result": format_yes_no(match_flags.get("merchant_match")),
        },
        {
            "Check": "Amount match",
            "Result": format_yes_no(match_flags.get("amount_match")),
        },
        {
            "Check": "Date match",
            "Result": format_yes_no(match_flags.get("date_match")),
        },
        {
            "Check": "Delivery confirmed",
            "Result": format_yes_no(match_flags.get("delivery_confirmed")),
        },
        {
            "Check": "Communication found",
            "Result": format_yes_no(match_flags.get("communication_found")),
        },
    ]


def build_score_display_rows(score_breakdown: list[dict]) -> list[dict[str, Any]]:
    """Build readable Evidence Support Score breakdown rows."""
    return [
        {
            "Evidence": row.get("evidence", ""),
            "Matched": format_yes_no(row.get("matched")),
            "Points Earned": row.get("points_earned", 0),
            "Maximum Points": row.get("maximum_points", 0),
        }
        for row in score_breakdown
    ]


def render_placeholder_section(title: str, milestone: int) -> None:
    """Render a future milestone placeholder section."""
    st.subheader(title)
    st.info(f"Will be implemented in Milestone {milestone}.")


def render_evidence_graph_section(
    dispute: dict[str, Any],
    validation_results: dict | None,
    evidence_support_score: int,
) -> None:
    """Render the interactive Evidence Graph section."""
    st.subheader("Evidence Graph")
    st.caption(
        "Interactive visualization of the dispute, transaction, evidence checks, "
        "and Evidence Support Score."
    )

    if not validation_results:
        st.warning(
            "Evidence Graph cannot be generated because validation results are unavailable."
        )
        return

    try:
        evidence_graph = build_evidence_graph(
            dispute=dispute,
            validation_results=validation_results,
            evidence_support_score=evidence_support_score,
        )
        graph_html = render_graph_html(evidence_graph)
    except Exception:
        st.warning("Evidence Graph could not be rendered.")
        return

    components.html(
        graph_html,
        height=620,
        scrolling=True,
    )


def render_explanation_section(
    dispute: dict[str, Any],
    validation_results: dict | None,
    evidence_support_score: int,
    score_breakdown: list[dict],
) -> None:
    """Render the local explanation generation section."""
    st.subheader("Explanation")

    if st.button("Generate Explanation", key="generate_explanation_button"):
        if not dispute:
            st.warning("No dispute is available for explanation generation.")
        elif not validation_results:
            st.warning(
                "Explanation cannot be generated because validation results are unavailable."
            )
        else:
            explanation, source = generate_case_explanation(
                dispute=dispute,
                validation_results=validation_results,
                evidence_support_score=evidence_support_score,
                score_breakdown=score_breakdown,
            )
            st.session_state.explanation = explanation
            st.session_state.explanation_source = source

    if st.session_state.explanation:
        st.markdown(st.session_state.explanation)
        st.caption(f"Explanation source: {st.session_state.explanation_source}")
    else:
        st.info("No explanation has been generated yet.")


def _resolution_success_message(decision: str) -> str:
    """Return a neutral investigator-attributed Resolution message."""
    messages = {
        "Approve": "The investigator approved the dispute.",
        "Reject": "The investigator rejected the dispute.",
        "Escalate": "The case was escalated for Senior Review.",
    }
    return messages.get(decision, "Resolution recorded successfully.")


def render_resolution_summary(resolution_record: dict[str, Any]) -> None:
    """Render the latest manual Resolution record."""
    st.success("Resolution recorded successfully.")
    st.write(f"Decision: {resolution_record.get('decision', '')}")
    st.write(f"Status: {resolution_record.get('status', '')}")
    st.write(
        "Evidence Support Score at Resolution: "
        f"{resolution_record.get('evidence_support_score', 0)} / 100"
    )
    st.write(f"Resolved at: {resolution_record.get('resolved_at', '')}")
    st.markdown("Investigator notes:")
    st.text(resolution_record.get("investigator_notes", ""))


def render_resolution_section(
    current_dispute: dict[str, Any],
    validation_results: dict | None,
    evidence_support_score: int | None,
) -> None:
    """Render the manual investigator Resolution workflow."""
    st.subheader("Resolution")

    with st.form("resolution_form"):
        decision = st.radio(
            "Investigator decision",
            options=["Approve", "Reject", "Escalate"],
            index=None,
        )
        investigator_notes = st.text_area(
            "Investigator notes",
            value=st.session_state.investigator_notes,
            max_chars=1000,
            placeholder=(
                "Document the evidence reviewed and the reason for this Resolution."
            ),
        )
        confirm_resolution = st.checkbox(
            "I confirm that this is a manual investigator decision."
        )
        submit_resolution = st.form_submit_button("Confirm Resolution")

    if submit_resolution:
        if not current_dispute:
            st.warning("No dispute is available for Resolution.")
        elif not validation_results:
            st.warning("Resolution cannot be recorded because validation results are unavailable.")
        elif evidence_support_score is None:
            st.warning(
                "Resolution cannot be recorded because the Evidence Support Score is unavailable."
            )
        elif not confirm_resolution:
            st.error("Confirm that this is a manual investigator decision.")
        else:
            is_valid, validation_message = validate_resolution_input(
                decision=decision,
                investigator_notes=investigator_notes,
            )
            if not is_valid:
                st.error(validation_message)
            else:
                resolution_record = create_resolution_record(
                    decision=decision,
                    investigator_notes=investigator_notes,
                    evidence_support_score=evidence_support_score,
                )
                st.session_state.resolution_record = resolution_record
                st.session_state.resolution_decision = decision
                st.session_state.investigator_notes = (
                    resolution_record["investigator_notes"]
                )
                st.session_state.case_status = resolution_record["status"]
                st.success(_resolution_success_message(decision))

    if st.session_state.resolution_record:
        render_resolution_summary(st.session_state.resolution_record)
    else:
        st.info("No Resolution has been recorded yet.")


def render_investigator_console() -> None:
    """Render submitted dispute details and future milestone placeholders."""
    st.header("Investigator Console")

    current_dispute = st.session_state.current_dispute
    if current_dispute is None:
        st.info("No dispute has been submitted yet.")
        return

    st.subheader("Current Status")
    st.success(st.session_state.case_status)

    st.subheader("Submitted Dispute")
    st.table(format_dispute_for_display(current_dispute))

    st.subheader("Cross-Validation Results")
    st.table(build_validation_display_rows(st.session_state.validation_results))

    st.subheader("Evidence Support Score")
    score = int(st.session_state.evidence_support_score or 0)
    score = max(0, min(100, score))
    st.metric("Total", f"{score} / 100")
    st.progress(score / 100)
    score_rows = build_score_display_rows(st.session_state.score_breakdown or [])
    if score_rows:
        st.table(score_rows)
    else:
        st.info("No score breakdown is available.")

    render_evidence_graph_section(
        dispute=current_dispute,
        validation_results=st.session_state.validation_results,
        evidence_support_score=score,
    )
    render_explanation_section(
        dispute=current_dispute,
        validation_results=st.session_state.validation_results,
        evidence_support_score=score,
        score_breakdown=st.session_state.score_breakdown or [],
    )
    render_resolution_section(
        current_dispute=current_dispute,
        validation_results=st.session_state.validation_results,
        evidence_support_score=st.session_state.evidence_support_score,
    )


def main() -> None:
    """Render the ResolvAI Prototype Streamlit application."""
    st.set_page_config(page_title="ResolvAI Prototype", layout="wide")
    initialize_session_state()

    st.title("ResolvAI Prototype")
    st.caption("A dispute investigation demo for guided case review.")

    new_dispute_tab, investigator_console_tab = st.tabs(
        ["New Dispute", "Investigator Console"]
    )

    with new_dispute_tab:
        render_new_dispute_form()

    with investigator_console_tab:
        render_investigator_console()


if __name__ == "__main__":
    main()
