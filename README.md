
# ResCrew AI

**A multi-agent decision-support prototype for disaster report analysis, resource matching and human-reviewed coordination.**

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![DeepSeek](https://img.shields.io/badge/LLM-DeepSeek-536DFE?style=flat-square)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white)
![Pydantic](https://img.shields.io/badge/Pydantic-Validation-E92063?style=flat-square)
![pytest](https://img.shields.io/badge/Testing-pytest-0A9EDC?style=flat-square)

**Team Recursive Regret | IIT Mandi Himshikhar Summer Programme, 2026**

[Architecture](#system-architecture) ·
[Installation](#getting-started) ·
[Testing](#testing) ·
[Limitations](#limitations)

---

## Overview

During disasters, requests for assistance may arrive as unstructured text containing incomplete locations, uncertain quantities and varying levels of urgency.

ResCrew AI explores how specialised AI agents, deterministic matching algorithms and human review can transform these reports into structured, actionable information.

The system extracts resource requirements, evaluates the extracted information, retrieves suitable resource candidates and drafts coordination messages for volunteers, organisations and citizens.

Rather than relying entirely on LLM-generated decisions, ResCrew combines model-based interpretation with deterministic filtering, weighted scoring, schema validation and fallback mechanisms.

The project was developed collaboratively by Team Recursive Regret during the Agentic AI track of the IIT Mandi Himshikhar Summer Programme in 2026.

> **Project status:** Academic prototype for research and demonstration. Not intended for operational emergency response.

---

## Engineering Highlights

| Component | Implementation |
|---|---|
| Agent orchestration | Custom Python workflow coordinating specialised agents |
| Information extraction | DeepSeek function calling and Pydantic validation |
| Resource retrieval | SQLite-backed resource catalogue |
| Resource ranking | Deterministic filtering and weighted scoring |
| LLM-assisted selection | Optional selection among retrieved resource candidates |
| Reflection | Structured model-based review of extracted information |
| Fault tolerance | Rule-based extraction and templated coordination fallbacks |
| Human review | Editable coordination messages and approval controls |
| Observability | Execution logs, confidence values, errors and latency |
| Evaluation | CSV export for manual assessment |
| Testing | pytest unit tests for guardrails and matching |

---

## System Architecture

```mermaid
flowchart TD
    A[Unstructured Report] --> B[Input Validation]
    B --> C{Input Accepted?}

    C -->|No| D[Reject Input]
    C -->|Yes| E[Extraction Agent]

    E --> F{Valid LLM Output?}
    F -->|Yes| G[Structured Need]
    F -->|No| H[Rule-Based Extraction]
    H --> G

    G --> I{Low Confidence?}
    I -->|Retry Limit Not Reached| E
    I -->|Continue| J[Optional Reflection Review]

    J --> K[SQLite Session Memory]
    K --> L[Resource Retrieval]

    L --> M[Deterministic Filtering]
    M --> N[Weighted Resource Scoring]
    N --> O[Optional LLM-Assisted Selection]

    O --> P[Coordination Agent]

    P --> Q{Valid Coordination Output?}
    Q -->|Yes| R[Draft Messages]
    Q -->|No| S[Templated Fallback]
    S --> R

    R --> T[Streamlit Review Queue]
    T --> U[Human Review and Simulated Approval]

    R --> V[Execution Logging]
    V --> W[CSV Evaluation Export]
```

### Architectural approach

The system uses a central workflow orchestrator rather than independently operating agents.

Each agent has a defined responsibility and communicates through structured Python objects or validated data dictionaries.

This separates language understanding from resource selection and makes the matching logic easier to inspect, test and reproduce.

---

## Agent Responsibilities

### 1. Extraction Agent

The extraction agent converts a natural-language disaster report into a structured representation.

Extracted fields include:

- Primary resource requirement
- Estimated quantity
- Reported location
- Urgency level
- Summary
- Confidence score

The agent uses DeepSeek function calling to obtain structured output, which is validated against the `ExtractedNeed` Pydantic schema.

If the model is unavailable or returns unusable output, a deterministic extractor uses keyword matching, quantity extraction and location heuristics.

Low-confidence results can trigger bounded extraction retries.

**Implementation:** [`extraction_agent.py`](src/agents/extraction_agent.py)

### 2. Reflection Agent

The reflection agent performs an optional model-based review of extracted information.

Its output schema includes:

- Completeness score
- Safety score
- Confidence score
- Hallucination risk
- Missing information
- Review decision
- Additional notes

Reflection failures are treated as non-fatal by the workflow.

In the current implementation, the review result is not yet used as a mandatory gate for downstream resource matching or coordination.

**Implementation:** [`reflection_agent.py`](src/agents/reflection_agent.py)

### 3. Matching Agent

The matching agent retrieves resource records from SQLite and applies deterministic selection criteria before optionally consulting the LLM.

The process consists of:

1. Estimating coordinates for the reported location.
2. Filtering resources by type and availability.
3. Excluding candidates outside the configured search radius.
4. Computing a weighted matching score.
5. Ranking and retaining the highest-scoring candidates.
6. Optionally allowing the LLM to select among those candidates.

If the LLM does not provide a usable selection, the highest-ranked deterministic candidate is retained.

**Implementation:** [`matching_agent.py`](src/agents/matching_agent.py)

### 4. Coordination Agent

The coordination agent generates draft messages for:

- Volunteers
- NGOs or coordinating organisations
- Citizens reporting a need

Generated responses are validated against the `CoordinationOutput` schema.

If the API is unavailable or the generated response cannot be parsed or validated, the system produces templated messages and marks the coordination output as incomplete.

These messages are intended for human inspection, not automatic delivery.

**Implementation:** [`coordination_agent.py`](src/agents/coordination_agent.py)

---

## Resource Matching Algorithm

Resource selection is deliberately separated from unconstrained language generation.

### Hard filters

A candidate resource must:

- Match the requested resource category.
- Be marked as available.
- Fall within the configured search radius.

The default search radius is **50 km**.

### Weighted scoring

The matching engine combines geographical proximity and quantity suitability.

```math
S = (0.6P + 0.4Q) \times U
```

Where:

- `P` represents the proximity score.
- `Q` represents the quantity-fit score.
- `U` represents an urgency multiplier.

The proximity score is derived from geographical distance using the Haversine formula.

The quantity-fit component penalises insufficient supply and excessive allocation.

The default configuration retains up to five ranked candidates.

The urgency multiplier adjusts absolute scores. Because urgency is constant for a given request, this multiplier does not independently change the relative ranking of candidates for that request.

The LLM can optionally choose among the retrieved candidates but cannot introduce an arbitrary resource identifier outside that candidate set.

### Implementation

- [`filters.py`](src/matching/filters.py)
- [`scoring.py`](src/matching/scoring.py)
- [`matcher.py`](src/matching/matcher.py)

---

## Reliability and Fallback Design

ResCrew AI includes several mechanisms intended to reduce dependence on successful LLM responses.

| Scenario | Implemented behaviour |
|---|---|
| Empty report | Rejected by input validation |
| Excessively long report | Rejected by the configured input-length limit |
| Recognised prompt-injection patterns | Rejected by heuristic guardrails |
| Missing LLM credentials | Rule-based extraction and coordination fallbacks |
| Invalid extraction payload | Deterministic extraction |
| Low extraction confidence | Bounded retry loop |
| No eligible resource | Unmatched result |
| Invalid LLM resource selection | Retain highest-ranked deterministic candidate |
| Malformed coordination response | Templated message generation |
| Reflection failure | Record error and continue processing |

Fallback extraction uses a deliberately reduced confidence score to distinguish heuristic results from higher-confidence model outputs.

These mechanisms improve resilience but do not constitute a guarantee of operational safety or uninterrupted availability.

---

## Human-in-the-Loop Review

The Streamlit application provides three main screens.

### Submit a need

Accepts natural-language reports and displays extracted information, urgency, resource matches and drafted coordination messages.

### Dashboard

Displays submitted cases, summary metrics and urgency-based filtering.

### Review queue

Allows a reviewer to:

- Inspect pending or incomplete cases.
- Review proposed resource matches.
- Edit generated coordination messages.
- Approve a case or return it for further review.

Approval changes the case status within the application session. The prototype does not actually send messages or dispatch emergency resources.

---

## Data and Persistence

The repository contains sample resource records, need records and disaster-related text data.

The backend uses SQLite for:

- Resource storage
- Session-level memory
- Similar-need detection
- Pipeline execution logs

A frontend session separately maintains submitted cases and review status using Streamlit session state.

Execution logs can include:

- Original input
- Extracted resource category
- Urgency
- Confidence
- Match status
- Fallback usage
- Execution time
- Recorded errors

The evaluation export also includes blank fields for human review and notes.

The supplied datasets are intended for development and evaluation. They must not be treated as verified, live emergency resource inventories.

---

## Technology Stack

| Layer | Technology |
|---|---|
| Application | Python |
| Agent orchestration | Custom Python workflow |
| LLM integration | DeepSeek OpenAI-compatible HTTP API |
| Data validation | Pydantic |
| User interface | Streamlit |
| Database | SQLite |
| Data processing | pandas |
| HTTP requests | requests |
| Environment configuration | python-dotenv |
| Testing | pytest |

---

## Getting Started

### Prerequisites

- Python 3.11 or a compatible Python environment
- Git
- DeepSeek API credentials for live LLM functionality

The project includes deterministic fallback mechanisms for extraction, resource selection and coordination.

### 1. Clone the repository

```bash
git clone https://github.com/divyabhanu-rana/ResCrew-AI.git
cd ResCrew-AI
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Linux or macOS:

```bash
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Linux or macOS:

```bash
cp .env.example .env
```

For live model functionality, configure:

```env
DEEPSEEK_API_KEY=your_actual_api_key
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat

APP_ENV=development
LOG_LEVEL=INFO

DISASTER_AGENT_MAX_RETRIES=2
DISASTER_AGENT_CONFIDENCE_THRESHOLD=0.6
```

To explore deterministic fallback behaviour, leave the API key empty:

```env
DEEPSEEK_API_KEY=
```

Do not leave the placeholder API key from `.env.example` unchanged, as a non-empty placeholder may activate the live-mode configuration.

The current reflection implementation may still attempt an external request without valid credentials. Therefore, the fallback configuration should not be interpreted as a guarantee of fully offline operation.

Never commit API credentials or private `.env` files.

### 5. Launch the application

```bash
streamlit run streamlit_app.py
```

Open:

http://localhost:8501

If the frontend displays a mock-pipeline warning, the integrated backend has not loaded successfully. Mock outputs are intended solely for interface development and demonstration.

---

## Example Workflow

Submit the following synthetic report:

```text
We urgently need drinking water for 40 people near Mandi.
```

The system attempts to:

1. Identify drinking water as the requested resource category.
2. Extract the estimated quantity and reported location.
3. Classify the urgency.
4. Retrieve available matching resource records.
5. Rank eligible candidates.
6. Generate draft coordination messages.
7. Present the case for human review.

Actual outputs depend on model responses, the configured resource dataset and whether fallback mechanisms are activated.

No real emergency resources are contacted.

---

## Testing

Run the existing unit tests from the repository root:

```bash
python -m pytest tests/ -v
```

The repository currently includes nine unit test functions across two test files.

| Test file | Coverage |
|---|---|
| `tests/test_agents.py` | Input validation, prompt-injection pattern rejection and fallback extraction |
| `tests/test_matching.py` | Resource filtering, distance-based ranking and quantity-fit scoring |

The tests are designed to exercise deterministic components without requiring live LLM credentials.

These tests do not establish end-to-end reliability, real-world matching accuracy or emergency response effectiveness.

### Manual evaluation scenarios

| Scenario | Expected behaviour |
|---|---|
| Valid report with known location | Structured extraction and candidate retrieval |
| Empty input | Validation failure |
| Incomplete report | Heuristic defaults, reduced confidence or review where applicable |
| Unavailable LLM | Deterministic or templated fallback |
| Incorrect resource category | Candidate excluded |
| Resource outside search radius | Candidate excluded |
| Invalid coordination JSON | Templated fallback |

These are suggested evaluation cases rather than measured accuracy results.

---

## Exporting an Evaluation Sheet

The backend provides a CSV export utility for reviewing recorded pipeline runs.

After generating some application logs, run the following from the repository root:

```bash
python -c "from src.database.sqlite_db import DisasterDB; from src.database.logger import export_eval_sheet; print(export_eval_sheet(DisasterDB()))"
```

By default, the evaluation sheet is written to:

```text
data/logs_eval.csv
```

Reviewers can annotate the `human_review` and `notes` columns to support manual assessment of extraction and matching behaviour.

Do not export or publish sensitive personal information contained in reports.

---

## Repository Structure

```text
ResCrew-AI/
├── app/
│   ├── main.py
│   ├── pages.py
│   ├── components.py
│   └── styles.py
├── src/
│   ├── agents/
│   │   ├── extraction_agent.py
│   │   ├── reflection_agent.py
│   │   ├── matching_agent.py
│   │   └── coordination_agent.py
│   ├── database/
│   ├── matching/
│   ├── models/
│   ├── prompts/
│   ├── tools/
│   ├── utils/
│   ├── config.py
│   ├── controller.py
│   └── workflow.py
├── data/
├── docs/
├── tests/
├── streamlit_app.py
├── requirements.txt
├── .env.example
└── README.md
```

### Key entry points

- [`streamlit_app.py`](streamlit_app.py) — application entry point.
- [`src/controller.py`](src/controller.py) — frontend/backend integration.
- [`src/workflow.py`](src/workflow.py) — agent orchestration.
- [`src/models/schemas.py`](src/models/schemas.py) — structured data contracts.
- [`src/utils/guardrails.py`](src/utils/guardrails.py) — validation and extraction fallback logic.
- [`src/database/logger.py`](src/database/logger.py) — execution logging and evaluation export.

---

## Limitations

ResCrew AI is an academic decision-support prototype.

- Resource availability is based on the local dataset rather than live operational information.
- Location resolution uses simplified geocoding.
- Distance-derived arrival estimates are not based on actual traffic or route conditions.
- LLM-generated urgency and confidence values are not independently calibrated.
- Reflection results are not yet enforced as a downstream approval gate.
- Prompt-injection checks are limited heuristic rules.
- A successful extraction does not necessarily indicate successful matching or coordination.
- The recorded fallback flag currently tracks extraction fallback rather than all fallback stages.
- Frontend approval status is session-based and does not trigger real dispatch.
- The frontend retains a mock pipeline for development.
- Authentication, authorisation and production-grade privacy controls are not implemented.
- Real-world response accuracy and operational effectiveness have not been systematically validated.

Raw reports may be stored locally and transmitted to the configured LLM provider. Use synthetic or appropriately anonymised data when demonstrating the system.

This application must not be used as a substitute for official emergency response channels or qualified human decision-makers.

---

## Future Work

- Enforce reflection decisions within the main workflow.
- Improve propagation of validation errors and fallback status.
- Add comprehensive offline integration tests.
- Replace simplified geocoding with verified location services.
- Calibrate confidence and urgency classification.
- Evaluate extraction against manually labelled reports.
- Persist human review and approval decisions.
- Introduce authentication and privacy controls.
- Benchmark latency, matching accuracy and fallback behaviour.
- Develop a resource allocation algorithm for competing requests.

---

## Technical Documentation

- [Project technical report](docs/report.md)
- [Coordination and frontend development notes](docs/README_coordination_frontend.md)

Some development notes describe earlier integration stages. Refer to the current source code and root README for the implemented workflow.

## Team and Acknowledgements

Developed collaboratively by **Team Recursive Regret** during the **IIT Mandi Himshikhar Summer Programme, 2026 — Agentic AI Track**.

The project explores the integration of structured LLM generation, deterministic algorithms and human review within a disaster-relief decision-support workflow.

**Contributors:** [GitHub contributors](https://github.com/divyabhanu-rana/ResCrew-AI/graphs/contributors)

---

*AI-assisted interpretation. Deterministic matching. Human-reviewed decisions.*
