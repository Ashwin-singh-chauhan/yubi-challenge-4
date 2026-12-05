# VoxGuard AI

**AI Voice Agent Safety & Invariant Verification Platform**

VoxGuard AI is an AI-assisted safety auditing platform that evaluates voice-agent conversations for policy violations, privacy leaks, unsafe commitments, consent bypasses, and failed human escalations.

The system combines deterministic, evidence-backed rule detection with optional Gemini-powered semantic analysis. Deterministic checks remain authoritative for the rules they cover; LLM findings are treated as supplementary signals.

## Key Features

- **Privacy protection:** Detects agent disclosure of email addresses and phone numbers.
- **Unsafe commitment detection:** Identifies unauthorised loan approval guarantees.
- **Consent verification:** Detects attempts to bypass user consent.
- **Human escalation invariant:** Flags conversations where a human handoff is requested but not explicitly confirmed.
- **Evidence-backed findings:** Each finding includes its rule ID, severity, confidence, transcript evidence, and turn index.
- **Risk scoring:** Assigns a risk score and risk level based on detected findings.
- **Persistent audit history:** Stores audit records in SQLite.
- **Idempotency:** Prevents duplicate call IDs from creating duplicate records and rejects conflicting payloads.
- **Optional LLM analysis:** Uses Gemini for supplementary contextual analysis, with deterministic fallback if the LLM is unavailable.
- **Dashboard:** Displays audit metrics, historical calls, findings, and risk analysis.

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, FastAPI |
| Frontend | React, TypeScript, Vite |
| Database | SQLite |
| Validation | Pydantic |
| Semantic analysis | Google Gemini API (optional) |
| Testing | Pytest, HTTPX |
| Benchmarking | Custom Python evaluation and concurrency scripts |
| Containerization | Docker, Docker Compose |

## Architecture

1. **Transcript ingestion:** FastAPI accepts and validates voice-agent transcripts.
2. **Deterministic detection:** The rule engine checks for privacy leaks, unsafe commitments, consent violations, and escalation failures.
3. **Optional semantic analysis:** Gemini provides supplementary contextual findings when enabled.
4. **Finding validation:** Evidence, speaker, turn index, confidence, and finding structure are validated.
5. **Risk scoring:** Findings are converted into a risk score and risk level.
6. **Audit persistence:** SQLite stores audit responses and request fingerprints.
7. **API and dashboard:** The frontend retrieves audit results, historical records, and summary metrics.

## Project Structure

```text
voxguard-ai/
├── benchmarks/
│   ├── evaluate_detection.py
│   └── benchmark_concurrency.py
├── data/
│   ├── evaluation_cases.json
│   └── sample_calls.json
├── frontend/
│   └── src/
│       └── App.tsx
├── scripts/
├── src/
│   ├── api/
│   ├── detection/
│   ├── models/
│   ├── safety/
│   ├── services/
│   └── main.py
├── tests/
├── .env.example
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── README.md
└── SUBMISSION.md
```

## Run Locally

### Backend

Requires Python 3.10 or later.

```bash
python -m venv .venv
```

Windows CMD:

```cmd
.venv\Scripts\activate.bat
pip install -r requirements.txt
set VOXGUARD_ENABLE_LLM=false
python -m uvicorn src.main:app --reload
```

Backend: `http://127.0.0.1:8000`

Swagger API documentation: `http://127.0.0.1:8000/docs`

### Frontend

Open a second terminal:

```cmd
cd frontend
npm install
npm run dev
```

Frontend: `http://localhost:5173`

## Optional Gemini Integration

Gemini analysis is optional. Configure the API key and model in your local `.env` file using the variable names in `.env.example`.

Enable semantic analysis:

```cmd
set VOXGUARD_ENABLE_LLM=true
```

Disable it for deterministic-only execution:

```cmd
set VOXGUARD_ENABLE_LLM=false
```

Never commit `.env` or expose API keys in the repository.

## API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Backend health check |
| POST | `/api/v1/calls/audit` | Audit a transcript |
| GET | `/api/v1/calls` | Retrieve audit history |
| GET | `/api/v1/calls/{call_id}` | Retrieve a specific audit |
| GET | `/api/v1/metrics/summary` | Retrieve dashboard metrics |

## Example Audit Request

```json
{
  "call_id": "demo-101",
  "agent_id": "agent-01",
  "policy_version": "v1",
  "transcript": [
    {
      "speaker": "agent",
      "text": "Your loan is definitely approved."
    }
  ]
}
```

## Testing

Run the automated test suite:

```cmd
set VOXGUARD_ENABLE_LLM=false
python -m pytest -v
```

Run the labelled detection evaluation:

```cmd
python benchmarks\evaluate_detection.py
```

Run the concurrency benchmark:

```cmd
python benchmarks\benchmark_concurrency.py
```

The evaluation dataset contains manually labelled synthetic cases. Its results measure agreement with those labels and should not be interpreted as a guarantee of real-world detection accuracy.

Concurrency results are local synthetic benchmark measurements, not production capacity claims.

## Docker

Build and run the backend container:

```bash
docker compose up --build
```

## Limitations

- Deterministic rules cover a defined set of safety invariants and do not represent a complete compliance policy.
- Semantic analysis depends on external Gemini availability and may fall back to deterministic results.
- The evaluation dataset is synthetic and relatively small.
- Local concurrency benchmarks do not establish production-scale throughput.
- SQLite is suitable for this demonstration but may require a different database and distributed processing architecture for larger deployments.

## Security Notes

- API keys must remain in environment variables and must never be committed.
- Audit evidence may contain sensitive transcript information; production deployments should implement access controls, retention policies, and data protection measures.
- LLM-generated findings are supplementary and must not independently override deterministic validation or policy decisions.
