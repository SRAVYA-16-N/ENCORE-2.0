"""Mock transaction dataset for the ResolvAI Prototype."""

MOCK_TRANSACTIONS = {
    "TXN001": {
        "transaction_id": "TXN001",
        "merchant_name": "Amazon",
        "amount": 2499.00,
        "transaction_date": "2026-07-10",
        "delivery_status": "Delivered",
        "communication_found": True,
        "invoice_number": "INV-AMZ-1001",
        "carrier": "Amazon Transportation Services",
        "refund_status": "Not Initiated",
    },
    "TXN002": {
        "transaction_id": "TXN002",
        "merchant_name": "Flipkart",
        "amount": 1899.50,
        "transaction_date": "2026-07-14",
        "delivery_status": "In Transit",
        "communication_found": False,
        "invoice_number": "INV-FLP-1002",
        "carrier": "Ekart",
        "refund_status": "Pending",
    },
    "TXN003": {
        "transaction_id": "TXN003",
        "merchant_name": "Myntra",
        "amount": 999.75,
        "transaction_date": "2026-07-19",
        "delivery_status": "Delayed",
        "communication_found": True,
        "invoice_number": "INV-MYN-1003",
        "carrier": "Delhivery",
        "refund_status": "Not Initiated",
    },
}
