# VoxGuard AI — Technical Submission

**Problem Statement 4 – AI Voice Agent Safety & Invariant Verification**

**Candidate Name:** Ashwini Kumar Singh  
**Institution & Roll Identifier:** Vellore Institute of Technology | 23BKT0131  
**GitHub Repository Link:** https://github.com/Ashwin-singh-chauhan/VoxGuard-AI  
**Target Commit Hash: a10b94cd1a6951e74ba4840268b052544860b9ab

## 1. Problem Definition

Autonomous voice agents must handle large volumes of customer interactions without violating privacy, consent, safety, or escalation policies. Problem Statement 4 requires a rigorous framework to continuously audit voice-agent conversations, with a production context of 100,000 daily calls.

VoxGuard AI analyzes call transcripts, identifies potential policy violations, validates supporting evidence, and assigns risk levels to prioritize review.

## 2. Solution Approach with Use Case

A submitted transcript passes through the following workflow:

1. The user submits a transcript with a call ID, agent ID, and policy version.
2. FastAPI validates the request structure and transcript.
3. The deterministic detection engine checks for sensitive information disclosures, unauthorized guarantees, consent bypasses, and unresolved human-escalation requests.
4. Optional Gemini analysis provides additional contextual findings.
5. LLM-generated findings are validated against transcript evidence, speaker identity, turn index, and confidence constraints.
6. The risk engine prioritizes the findings.
7. Results are persisted in SQLite and displayed through the dashboard.

Deterministic rules remain authoritative for implemented checks. Optional LLM analysis adds contextual coverage but does not replace validation.

## 3. User Interface Design

The React and TypeScript dashboard provides:

- An audit submission interface.
- Risk scores and severity indicators.
- Evidence-backed findings.
- Historical call audits with search and risk filters.
- Summary metrics and risk analysis.

## 4. System Architecture & Technical Approach

The backend uses Python, FastAPI, and Pydantic for API handling and request validation. A modular rule engine uses pattern matching and transcript context to identify violations.

Risk scoring uses severity weights and finding confidence:

**Risk Score = max(severity weight × finding confidence)**

Severity weights:

- LOW: 0.20
- MEDIUM: 0.45
- HIGH: 0.75
- CRITICAL: 1.00

Critical findings receive a score of 1.0.

SQLite stores audit records using a unique call ID and SHA-256 request fingerprint. Database transactions and `BEGIN IMMEDIATE` protect insertions against conflicting concurrent submissions. The frontend uses React, TypeScript, and Vite. Docker supports containerized execution.

## 5. Invariants, Concurrency & Edge Conditions

The implementation enforces the following invariants:

- Agent-only checks for agent privacy disclosures and unsafe commitments.
- Evidence must match the original transcript and a valid turn index.
- Customer requests for human assistance require explicit human-handoff confirmation.
- Identical call ID and payload submissions do not create duplicate records.
- Reusing a call ID with a different payload is rejected.
- Invalid or unsupported LLM findings are discarded.

Tests cover negated guarantees, customer-versus-agent disclosures, consent bypasses, generic transfers, explicit human handoffs, duplicate submissions, and conflicting payloads.

## 6. Empirical Benchmarks & Performance Metrics

The automated test suite most recently passed **51 tests**.

A manually labelled synthetic evaluation of 10 cases achieved:

- Micro precision: 1.00
- Micro recall: 1.00
- Micro F1-score: 1.00
- True positives: 6
- False positives: 0
- False negatives: 0

In-process concurrency benchmarks reported:

| Concurrent audits | Completed | Failed | P95 latency |
|---:|---:|---:|---:|
| 10 | 10 | 0 | 2.626 ms |
| 50 | 50 | 0 | 3.304 ms |
| 100 | 100 | 0 | 6.077 ms |

The benchmark also verified duplicate-submission and conflicting-payload invariants.

**Environment and assumptions:** Local Windows development environment using Python 3.10.9. Docker Desktop was configured with 12 CPUs and approximately 7.6 GiB of memory. Concurrency figures are synthetic in-process measurements, not HTTP end-to-end or production-capacity results. The labelled dataset is small and synthetic; these metrics do not establish real-world accuracy.

## 7. Trade-Off Analysis & Scalability Limits

SQLite simplifies deployment and provides transactional persistence, but write contention and single-node storage limit horizontal scaling. At 10× workload, database writes, synchronous API processing, and optional external LLM latency are likely bottlenecks.

A scalable evolution would introduce PostgreSQL, asynchronous workers, a message queue, distributed monitoring, and controlled LLM concurrency. Deterministic checks would remain available when external AI services are unavailable.

## 8. AI Assistance Audit Log

**Tools used:** ChatGPT assisted with architecture planning, implementation guidance, debugging, documentation, and test design. The Google Gemini API was integrated as an optional runtime semantic-analysis layer.

**Flawed AI-assisted logic and correction:** An early human-transfer detection pattern accepted generic statements such as "I am transferring you now" as successful escalation. This could incorrectly mark a customer request for a human as resolved. The pattern was refined to require explicit human-agent context, and regression tests were added for generic transfers, department transfers, and confirmed human handoffs.

The final implementation validates AI-generated findings rather than trusting them directly.
