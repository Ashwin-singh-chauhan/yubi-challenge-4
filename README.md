# VoxGuard AI

**AI Voice Agent Safety & Invariant Verification Platform**

VoxGuard AI is a safety auditing platform for autonomous voice-agent conversations. It analyzes call transcripts to identify privacy disclosures, unsafe commitments, consent violations, and failures to escalate customer requests to a human agent.

The platform combines deterministic, evidence-backed detection rules with an optional Gemini-powered semantic analysis layer. Findings are prioritized using an invariant-aware risk scoring system and stored in SQLite for historical analysis.

## Key Features

- **Privacy detection:** Identifies agent disclosures of email addresses and phone numbers.
- **Unsafe commitment detection:** Flags unauthorized loan or approval guarantees.
- **Consent verification:** Detects attempts to proceed without required consent.
- **Human escalation verification:** Detects unresolved requests to speak to a human.
- **Evidence-backed findings:** Each finding includes the relevant transcript evidence and turn index.
- **Risk prioritization:** Assigns LOW, MEDIUM, HIGH, or CRITICAL risk levels.
- **Persistent audit history:** Stores audit results in SQLite.
- **Idempotent auditing:** Prevents duplicate call IDs from creating conflicting audit records.
- **Optional semantic analysis:** Supports Gemini-powered analysis with deterministic fallback.
- **Dashboard:** Displays audit results, historical calls, and summary metrics.

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, FastAPI |
| Frontend | React, TypeScript, Vite |
| Validation | Pydantic |
| Database | SQLite |
| AI integration | Google Gemini API (optional) |
| Testing | Pytest, HTTPX |
| Deployment | Docker, Docker Compose |

## Architecture

1. **API Layer:** Accepts and validates transcript audit requests.
2. **Detection Engine:** Runs deterministic safety and compliance checks.
3. **Semantic Analysis:** Optionally uses Gemini for contextual analysis.
4. **Evidence Validation:** Validates evidence, speaker identity, turn index, and confidence.
5. **Risk Scoring:** Calculates risk based on finding severity and confidence.
6. **Audit Persistence:** Stores results using SQLite transactions.
7. **Dashboard:** Presents findings, risk summaries, and historical audit records.

## Project Structure

```text
voxguard-ai/
├── src/
│   ├── api/
│   ├── detection/
│   ├── models/
│   ├── safety/
│   ├── services/
│   └── main.py
├── frontend/
│   └── src/
├── tests/
├── benchmarks/
├── data/
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── README.md
└── SUBMISSION.md
```

## Run Locally

### 1. Clone the repository

```bash
git clone https://github.com/Ashwin-singh-chauhan/VoxGuard-AI.git
cd VoxGuard-AI
```

### 2. Set up the backend

```bash
python -m venv .venv
```

Windows CMD:

```cmd
.venv\Scripts\activate.bat
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Start the backend:

```bash
python -m uvicorn src.main:app --reload
```

Backend documentation:

`http://127.0.0.1:8000/docs`

### 3. Start the frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the Vite URL displayed in the terminal, usually:

`http://localhost:5173`

## Optional Gemini Integration

Gemini semantic analysis is optional. The deterministic detection engine works without an API key.

Create a `.env` file in the project root using `.env.example` as a reference. Configure the Gemini API key and enable the integration using the environment settings supported by the application.

Never commit `.env` or expose API keys in the repository.

If Gemini is unavailable or times out, the application falls back to deterministic findings.

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Health check |
| POST | `/api/v1/calls/audit` | Audit a call transcript |
| GET | `/api/v1/calls` | Retrieve audit history |
| GET | `/api/v1/calls/{call_id}` | Retrieve an individual audit |
| GET | `/api/v1/metrics/summary` | Retrieve dashboard metrics |

## Run Tests

From the project root:

```bash
python -m pytest -v
```

## Detection Evaluation

Run the labelled synthetic evaluation dataset:

```bash
python benchmarks/evaluate_detection.py
```

The evaluation reports per-rule precision, recall, and F1 score.

The current evaluation dataset contains 10 manually labelled synthetic cases. Its results should not be interpreted as real-world production accuracy.

## Concurrency Benchmark

Run:

```bash
python benchmarks/benchmark_concurrency.py
```

This benchmark evaluates concurrent audit submissions, duplicate handling, and conflicting payload behavior. Results are synthetic in-process measurements, not production capacity guarantees.

## Docker

Build and start the backend:

```bash
docker compose up --build
```

Check the health endpoint:

`http://localhost:8000/health`

## Design Principles and Invariants

- Only agent utterances are considered for agent privacy disclosures and unsafe commitments.
- Findings must contain evidence grounded in the original transcript.
- Evidence turn indices must refer to valid transcript turns.
- A customer request for human assistance must be explicitly fulfilled by a human handoff confirmation.
- Repeated submissions with the same call ID and payload must not create duplicate audit records.
- Reusing a call ID with a different payload must be rejected.
- Optional LLM output is validated before being accepted.

## Limitations

- Detection rules cover a defined set of safety scenarios and do not constitute a complete compliance policy.
- Evaluation uses a small synthetic dataset and requires broader real-world validation.
- SQLite is suitable for the current prototype but is not a substitute for a distributed production database.
- Gemini analysis depends on external API availability, latency, and rate limits.
- Concurrency benchmark results are environment-specific and should not be treated as production throughput claims.

## Author

**Ashwin Singh Chauhan**

GitHub: https://github.com/Ashwin-singh-chauhan/VoxGuard-AI
