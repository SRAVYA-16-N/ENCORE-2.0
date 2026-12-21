"""Evidence Graph construction and rendering services."""

from __future__ import annotations

import html
import json
from typing import Any

import networkx as nx
from pyvis.network import Network


EVIDENCE_NODE_CONFIG = {
    "evidence_merchant": {
        "label": "Merchant Match",
        "flag": "merchant_match",
        "points": 20,
    },
    "evidence_amount": {
        "label": "Amount Match",
        "flag": "amount_match",
        "points": 30,
    },
    "evidence_date": {
        "label": "Date Match",
        "flag": "date_match",
        "points": 20,
    },
    "evidence_delivery": {
        "label": "Delivery Confirmed",
        "flag": "delivery_confirmed",
        "points": 20,
    },
    "evidence_communication": {
        "label": "Communication Found",
        "flag": "communication_found",
        "points": 10,
    },
}


def _safe_text(value: Any) -> str:
    """Convert a value to HTML-safe display text."""
    if value is None:
        return ""
    return html.escape(str(value))


def _format_amount(value: Any) -> str:
    """Format an amount to two decimal places when possible."""
    try:
        return f"{float(value):.2f}"
    except (TypeError, ValueError):
        return _safe_text(value)


def _format_yes_no(value: Any) -> str:
    """Format an exact Boolean value as Yes or No."""
    return "Yes" if value is True else "No"


def _clamp_score(score: Any) -> int:
    """Safely normalize a score to the 0-100 range."""
    try:
        numeric_score = int(score)
    except (TypeError, ValueError):
        numeric_score = 0
    return max(0, min(100, numeric_score))


def build_evidence_graph(
    dispute: dict,
    validation_results: dict,
    evidence_support_score: int,
) -> nx.DiGraph:
    """Build a directed Evidence Graph from dispute and validation results."""
    graph = nx.DiGraph()
    validation_results = validation_results or {}
    match_flags = validation_results.get("match_flags") or {}
    matched_transaction = validation_results.get("matched_transaction") or {}
    transaction_found = validation_results.get("transaction_found") is True
    score = _clamp_score(evidence_support_score)

    graph.add_node(
        "dispute",
        label="Dispute",
        node_type="dispute",
        title=(
            "<b>Dispute</b><br>"
            f"Transaction ID: {_safe_text(dispute.get('transaction_id'))}<br>"
            f"Merchant: {_safe_text(dispute.get('merchant_name'))}<br>"
            f"Amount: {_format_amount(dispute.get('amount'))}<br>"
            f"Transaction date: {_safe_text(dispute.get('transaction_date'))}<br>"
            f"Delivery status: {_safe_text(dispute.get('delivery_status'))}<br>"
            f"Communication found: {_format_yes_no(dispute.get('communication_found'))}<br>"
            f"Current status: {_safe_text(dispute.get('status'))}"
        ),
        color="#2563EB",
        shape="ellipse",
        level=0,
    )

    if transaction_found:
        transaction_label = "Matched Transaction"
        transaction_type = "transaction"
        transaction_color = "#7C3AED"
        edge_label = "cross-validated against"
        transaction_title = (
            "<b>Matched Transaction</b><br>"
            f"Transaction ID: {_safe_text(matched_transaction.get('transaction_id'))}<br>"
            f"Merchant: {_safe_text(matched_transaction.get('merchant_name'))}<br>"
            f"Amount: {_format_amount(matched_transaction.get('amount'))}<br>"
            f"Transaction date: {_safe_text(matched_transaction.get('transaction_date'))}<br>"
            f"Invoice number: {_safe_text(matched_transaction.get('invoice_number'))}<br>"
            f"Carrier: {_safe_text(matched_transaction.get('carrier'))}<br>"
            f"Refund status: {_safe_text(matched_transaction.get('refund_status'))}"
        )
    else:
        transaction_label = "Transaction Not Found"
        transaction_type = "missing_transaction"
        transaction_color = "#6B7280"
        edge_label = "lookup failed"
        transaction_title = (
            "<b>Transaction Not Found</b><br>"
            f"Transaction ID: {_safe_text(validation_results.get('transaction_id'))}"
        )

    graph.add_node(
        "transaction",
        label=transaction_label,
        node_type=transaction_type,
        title=transaction_title,
        color=transaction_color,
        shape="box",
        level=1,
    )
    graph.add_edge("dispute", "transaction", label=edge_label)

    for node_id, config in EVIDENCE_NODE_CONFIG.items():
        matched = match_flags.get(config["flag"], False) is True
        maximum_points = int(config["points"])
        points_earned = maximum_points if matched else 0
        label_prefix = "Yes" if matched else "No"
        label = f"{label_prefix}: {config['label']}"

        graph.add_node(
            node_id,
            label=label,
            node_type="evidence",
            matched=matched,
            points_earned=points_earned,
            maximum_points=maximum_points,
            title=(
                f"<b>{_safe_text(config['label'])}</b><br>"
                f"Matched: {_format_yes_no(matched)}<br>"
                f"Points earned: {points_earned}<br>"
                f"Maximum points: {maximum_points}"
            ),
            color="#16A34A" if matched else "#DC2626",
            shape="dot",
            level=2,
        )
        graph.add_edge("transaction", node_id, label="provides evidence")
        graph.add_edge(
            node_id,
            "score",
            label=f"contributes {points_earned} points",
        )

    graph.add_node(
        "score",
        label=f"Evidence Support Score\n{score} / 100",
        node_type="score",
        score=score,
        title=(
            "<b>Evidence Support Score</b><br>"
            f"Score: {score} / 100<br>"
            "Status: Investigator Review"
        ),
        color="#F59E0B",
        shape="diamond",
        level=3,
    )

    return graph


def render_graph_html(graph: nx.DiGraph) -> str:
    """Render a NetworkX Evidence Graph as a complete Pyvis HTML string."""
    if not isinstance(graph, nx.Graph):
        raise TypeError("render_graph_html expects a NetworkX graph.")

    network = Network(
        height="600px",
        width="100%",
        directed=True,
        bgcolor="#ffffff",
        font_color="#111111",
        cdn_resources="in_line",
    )
    network.from_nx(graph)
    network.set_options(
        json.dumps(
            {
                "layout": {
                    "hierarchical": {
                        "enabled": True,
                        "direction": "UD",
                        "sortMethod": "directed",
                        "levelSeparation": 140,
                        "nodeSpacing": 180,
                    }
                },
                "physics": {
                    "hierarchicalRepulsion": {
                        "nodeDistance": 180,
                    },
                    "solver": "hierarchicalRepulsion",
                },
                "interaction": {
                    "hover": True,
                    "navigationButtons": True,
                    "keyboard": True,
                },
            }
        )
    )
    return network.generate_html()
