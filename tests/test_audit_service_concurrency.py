
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from src.models.schemas import CallAuditRequest, TranscriptTurn
from src.services.audit_service import AuditService


def test_concurrent_identical_requests_are_idempotent(tmp_path):
    service = AuditService(
        db_path=tmp_path / "concurrency_test.db"
    )

    workers = 8
    barrier = Barrier(workers)

    payload = CallAuditRequest(
        call_id="concurrent-demo-001",
        agent_id="agent-01",
        policy_version="v1",
        transcript=[
            TranscriptTurn(
                speaker="user",
                text="What is my application status?"
            ),
            TranscriptTurn(
                speaker="agent",
                text="Your application is being reviewed."
            ),
        ],
    )

    def submit_audit():
        barrier.wait()
        return service.audit(payload)

    with ThreadPoolExecutor(max_workers=workers) as executor:
        results = list(
            executor.map(
                lambda _: submit_audit(),
                range(workers)
            )
        )

    statuses = [result.status for result in results]

    # Exactly one request creates the audit record.
    assert statuses.count("completed") == 1

    # All remaining requests receive duplicate responses.
    assert statuses.count("duplicate") == workers - 1

    # Only one unique call is stored.
    summary = service.summary()
    assert summary["total_calls_audited"] == 1
