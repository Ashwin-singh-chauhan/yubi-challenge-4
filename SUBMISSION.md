# VoxGuard AI — Technical Submission

## 1. Problem Definition

Autonomous voice agents can unintentionally disclose personal information, make unauthorised commitments, bypass consent, or fail to escalate conversations when users request human assistance. VoxGuard AI addresses these risks by auditing voice-agent transcripts against explicit safety invariants and producing evidence-backed findings.

## 2. Solution Approach and Use Case

VoxGuard accepts a conversation transcript through a FastAPI endpoint and evaluates it using deterministic detection rules. Optional Gemini analysis provides supplementary contextual findings. The system validates findings, calculates a risk score, and stores the audit result for future retrieval.

**Example use case:** A loan-support voice agent tells a customer, "Your loan is definitely approved." VoxGuard identifies this as an unauthorised guarantee, records the exact transcript evidence, and assigns an appropriate risk level.

The React dashboard allows reviewers to submit audits, inspect findings, search historical calls, and view risk metrics.

## 3. System Architecture and Technical Approach

The system consists of:

- **Frontend:** React, TypeScript, and Vite dashboard.
- **API layer:** FastAPI endpoints with Pydantic request validation.
- **Detection engine:** Deterministic rules for email and phone disclosure, unauthorised guarantees, consent bypasses, and failed human escalation.
- **Semantic layer:** Optional Gemini analysis. LLM findings undergo validation and remain supplementary.
- **Risk engine:** Calculates risk scores using finding severity and confidence.
- **Persistence:** SQLite stores audit responses and request fingerprints.
- **Testing:** Pytest, labelled evaluation cases, and custom concurrency benchmarks.

## 4. Invariants, Concurrency and Edge Conditions

VoxGuard enforces the following invariants:

1. Only agent disclosures trigger agent-side PII rules; customer-provided contact details are not automatically classified as agent leaks.
2. A guarantee must be distinguished from a negated guarantee, such as "I cannot guarantee approval."
3. A generic department transfer does not satisfy a human-escalation request. Explicit human handoff confirmation is required.
4. Every finding must contain valid transcript evidence and a valid turn index.
5. Repeating an identical call ID and payload must not create another audit record.
6. Reusing a call ID with a different payload must be rejected.

SQLite transactions, `BEGIN IMMEDIATE`, request fingerprints, and database constraints protect persistence and duplicate-call behaviour. Detection runs outside the database write transaction to avoid holding database locks during analysis.

## 5. Empirical Benchmarks and Performance Metrics

A manually labelled synthetic evaluation dataset contained 10 test cases covering the implemented rules.

- Evaluation cases matched expected rule IDs: 10/10.
- Micro precision: 1.000.
- Micro recall: 1.000.
- Micro F1: 1.000.
- True positives: 6; false positives: 0; false negatives: 0.

A local in-process concurrency benchmark reported:

| Workers | Completed | Throughput | P95 latency |
|---:|---:|---:|---:|
| 10 | 10 | 3,474 audits/s | 2.626 ms |
| 50 | 50 | 9,998 audits/s | 3.304 ms |
| 100 | 100 | 12,952 audits/s | 6.077 ms |

Duplicate-call and conflicting-payload concurrency tests both passed: 20 identical requests produced one stored audit, while 20 conflicting requests resulted in one accepted request and 19 rejections.

These are local synthetic measurements, not production-capacity claims. The evaluation dataset is small and does not establish real-world accuracy.

## 6. Trade-Off Analysis and Scalability Limits

Deterministic rules provide explainability, predictable execution, and low latency, but pattern-based detection cannot cover every contextual violation. Gemini can improve contextual coverage but introduces network latency, availability dependencies, and variable responses. Therefore, its output is supplementary and validated.

SQLite simplifies deployment and provides transactional persistence, but a larger distributed deployment may require PostgreSQL and a dedicated asynchronous processing architecture. The current benchmarks do not measure network-level API throughput or production workloads.

## 7. AI Assistance Audit Log

AI assistance was used during implementation and debugging. One concrete issue involved an overly broad human-transfer confirmation pattern.

- **Flawed assumption:** An AI-assisted regex treated the phrase "I am transferring you now" as confirmation of a human handoff.
- **Technical diagnosis:** The phrase does not identify the transfer recipient. A transfer to another department could incorrectly satisfy the human-escalation invariant.
- **Correction:** The pattern was refined to require explicit human context, such as "transferring you to a human" or "connecting you to a human agent." Regression tests were added for generic transfers, department transfers, and explicit human handoffs.
- **Verification:** The relevant rule-engine tests passed after the correction.

AI assistance was also used for code drafting and documentation. Implementation decisions, test results, and benchmark claims were checked against the running project.
