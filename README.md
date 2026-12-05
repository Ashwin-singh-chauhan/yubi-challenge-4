# VoxGuard AI

**AI Voice Agent Safety & Invariant Verification Platform**  
Selected challenge: **Problem Statement 4 – AI Voice Agent Safety & Invariant Verification**

VoxGuard audits voice-agent transcripts for privacy leaks, unsafe commitments, consent issues and escalation failures. The starter implementation uses deterministic, evidence-backed checks; an LLM adapter will be added as a separate, non-authoritative semantic layer.

## Architecture (starter)
1. FastAPI ingestion and schema validation
2. Deterministic policy/rule engine
3. Invariant-aware risk prioritisation
4. Idempotent audit service
5. Audit API and summary metrics

The current starter stores results in process memory. This is for the first implementation milestone only; PostgreSQL persistence and Redis-backed workers are planned next.

## Run locally
Requires Python 3.11.

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn src.main:app --reload
```

Open `http://127.0.0.1:8000/docs`.

## Run tests
```bash
pytest -q
```

## Run with Docker
```bash
docker compose up --build
```

## API
- `GET /health`
- `POST /api/v1/calls/audit`
- `GET /api/v1/metrics/summary`

Example request:
```json
{
  "call_id": "demo-101",
  "agent_id": "agent-01",
  "policy_version": "v1",
  "transcript": [
    {"speaker": "agent", "text": "Your loan is definitely approved."}
  ]
}
```

## Current limitations
- In-memory storage is not durable and does not coordinate across multiple API processes.
- Detection patterns are a baseline, not a complete compliance policy.
- No LLM call is made yet; semantic analysis is the next milestone.
- Performance and detection quality must be measured on a labelled test set before making claims.
