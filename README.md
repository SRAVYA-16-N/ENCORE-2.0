# ENCORE-2.0
# ResolvAI Prototype

## Description

ResolvAI Prototype is a Streamlit-based dispute investigation demo that supports:

- Dispute submission
- Mock transaction lookup
- Cross-validation
- Evidence Support Score
- Interactive Evidence Graph
- Hardcoded rule-based explanation
- Investigator Review workflow
- Manual investigator Resolution
- Approve, Reject, and Escalate decisions
- In-memory Resolution record

No external AI API or API key is required. The explanation engine does not score, approve, reject, or resolve cases.

The system never automatically resolves a case. Resolution records exist only in Streamlit session state and are lost when the application session ends. Only the latest in-memory Resolution is retained.

## Tech Stack

- Python
- Streamlit
- NetworkX
- Pyvis

## Project Structure

```text
ResolvAI-Prototype/
|
+-- app.py
+-- requirements.txt
+-- README.md
+-- .gitignore
|
+-- assets/
|   +-- .gitkeep
|
+-- data/
|   +-- __init__.py
|   +-- mock_transactions.py
|
+-- services/
|   +-- __init__.py
|   +-- validator.py
|   +-- scoring.py
|   +-- graph_builder.py
|   +-- gemini_service.py
|
+-- temp/
    +-- .gitkeep
```

## Installation

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it on Windows:

```bash
.venv\Scripts\activate
```

Activate it on macOS/Linux:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run the application:

```bash
python -m streamlit run app.py
```

## Current Status

Milestone 6 completed: manual Investigator Resolution workflow.

## Future Milestones

- Optional audit history
- Optional persistent storage
