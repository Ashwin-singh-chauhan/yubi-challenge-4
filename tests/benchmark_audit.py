
import statistics
import time

from src.models.schemas import CallAuditRequest
from src.services.audit_service import AuditService


def make_payload(index):
    return CallAuditRequest(
        call_id=f"benchmark-call-{index}",
        agent_id="benchmark-agent",
        policy_version="v1",
        transcript=[
            {
                "speaker": "user",
                "text": "Will my loan be approved?"
            },
            {
                "speaker": "agent",
                "text": "Your loan is definitely approved."
            },
            {
                "speaker": "user",
                "text": "Can I speak to a human?"
            },
        ],
        metadata={},
    )


def run_benchmark(total_requests=100):
    service = AuditService()
    latencies = []

    for index in range(total_requests):
        payload = make_payload(index)

        started = time.perf_counter()
        response = service.audit(payload)
        elapsed_ms = (time.perf_counter() - started) * 1000

        latencies.append(elapsed_ms)

        assert response.status == "completed"

    sorted_latencies = sorted(latencies)

    p50 = statistics.median(sorted_latencies)
    p95 = sorted_latencies[
        int(0.95 * (len(sorted_latencies) - 1))
    ]
    p99 = sorted_latencies[
        int(0.99 * (len(sorted_latencies) - 1))
    ]

    print("\n===== VOXGUARD PERFORMANCE REPORT =====")
    print(f"Total audits: {total_requests}")
    print(f"Average latency: {statistics.mean(latencies):.3f} ms")
    print(f"Median latency (P50): {p50:.3f} ms")
    print(f"P95 latency: {p95:.3f} ms")
    print(f"P99 latency: {p99:.3f} ms")
    print(f"Minimum latency: {min(latencies):.3f} ms")
    print(f"Maximum latency: {max(latencies):.3f} ms")
    print("========================================")


if __name__ == "__main__":
    run_benchmark(100)
