# Clinical Operations Learning POC

A local, zero-cost implementation of the architecture in the supplied brief. It integrates a transparent risk scorer, deterministic note structuring, conservative triage rules, claims validation, a multi-step EHR workflow, SQLite persistence, WebSocket vitals, and a single-page dashboard.

> Educational architecture exercise only. It is not a medical device, does not use real patient data, and must not guide care or billing.

## Architecture

```text
Browser dashboard
  |-- HTTP --> FastAPI routes --> domain services --> SQLite
  |-- WS ----> vitals simulator --> transparent risk scorer
                                  ^
Agent orchestrator --> chart / risk / guideline / lab / appointment tools
```

The important lesson is the boundary, not the brand name: each local component keeps a small contract that can later be replaced by Postgres, Kafka, a model service, a vector database, or an agent framework.

## Run on Windows PowerShell

```powershell
py -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000. Interactive API documentation is at http://127.0.0.1:8000/docs.

Run tests:

```powershell
.\.venv\Scripts\python -m pytest
```

## Suggested hands-on sequence

1. Trace `GET /risk/` from browser to route, service, and SQLite.
2. Watch `/ws/vitals` and compare request/response with server-pushed events.
3. Run the EHR agent and inspect its ordered tool trace plus database writes.
4. Change a domain rule and add a test before changing infrastructure.
5. Replace one adapter at a time (SQLite -> Postgres, simulator -> queue) while keeping route contracts stable.

## Deliberate POC substitutions

| Concern | Free learning implementation | Production direction |
|---|---|---|
| Data | SQLite + synthetic records | Governed clinical store/Postgres |
| Risk | Transparent fixed formula | Validated trained model + monitoring |
| GenAI | Deterministic formatter/rules | Approved model with evaluation and guardrails |
| Retrieval | In-memory sample guidance | Versioned authoritative corpus + vector search |
| Agent | Explicit Python orchestration | Durable workflow with approvals and audit trail |
| Streaming | WebSocket simulator | Kafka/managed event backbone |
| Identity | Omitted to avoid fake security | Real IdP, RBAC, audit logs |

Authentication is intentionally omitted: hard-coded passwords and home-grown JWTs teach unsafe patterns. Add auth only after the core flow is understood, using a real identity provider or a carefully isolated auth lab.
