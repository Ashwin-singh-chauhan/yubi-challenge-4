
import math
import statistics
import time

from concurrent.futures import ThreadPoolExecutor, as_completed

from src.models.schemas import CallAuditRequest
from src.services.audit_service import AuditService


def make_payload(call_id):
    return CallAuditRequest(
        call_id=call_id,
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


def percentile(values, percentile_value):
    ordered = sorted(values)
    index = max(
        0,
        math.ceil(percentile_value * len(ordered)) - 1
    )
    return ordered[index]


def run_unique_audits(worker_count):
    service = AuditService()

    latencies = []
    completed = 0
    failed = 0

    started = time.perf_counter()

    with ThreadPoolExecutor(max_workers=worker_count) as executor:
        futures = {}

        for index in range(worker_count):
            payload = make_payload(
                f"concurrent-{worker_count}-{index}"
            )

            submitted_at = time.perf_counter()

            future = executor.submit(
                service.audit,
                payload
            )

            futures[future] = submitted_at

        for future in as_completed(futures):
            try:
                response = future.result()

                elapsed_ms = (
                    time.perf_counter() - futures[future]
                ) * 1000

                latencies.append(elapsed_ms)

                if response.status == "completed":
                    completed += 1
                else:
                    failed += 1

            except Exception as error:
                failed += 1
                print("Audit error:", error)

    total_time = time.perf_counter() - started

    throughput = (
        completed / total_time
        if total_time > 0
        else 0
    )

    print(f"\n--- {worker_count} concurrent workers ---")
    print(f"Completed audits: {completed}")
    print(f"Failed/unexpected audits: {failed}")
    print(f"Total wall time: {total_time:.4f} seconds")
    print(f"Throughput: {throughput:.2f} audits/second")

    if latencies:
        print(
            f"Average latency: "
            f"{statistics.mean(latencies):.3f} ms"
        )
        print(
            f"P50 latency: "
            f"{percentile(latencies, 0.50):.3f} ms"
        )
        print(
            f"P95 latency: "
            f"{percentile(latencies, 0.95):.3f} ms"
        )
        print(
            f"P99 latency: "
            f"{percentile(latencies, 0.99):.3f} ms"
        )

    return completed, failed


def run_duplicate_race():
    service = AuditService()
    worker_count = 20

    payload = make_payload("same-concurrent-call")

    started = time.perf_counter()

    with ThreadPoolExecutor(max_workers=worker_count) as executor:
        futures = [
            executor.submit(service.audit, payload)
            for _ in range(worker_count)
        ]

        responses = [
            future.result()
            for future in as_completed(futures)
        ]

    elapsed_ms = (time.perf_counter() - started) * 1000

    completed = sum(
        response.status == "completed"
        for response in responses
    )

    duplicates = sum(
        response.status == "duplicate"
        for response in responses
    )

    print("\n--- Duplicate-call concurrency test ---")
    print(f"Submitted requests: {worker_count}")
    print(f"Completed: {completed}")
    print(f"Duplicates: {duplicates}")
    print(f"Elapsed time: {elapsed_ms:.3f} ms")

    assert completed == 1, (
        f"Expected 1 completed audit, got {completed}"
    )

    assert duplicates == worker_count - 1, (
        f"Expected {worker_count - 1} duplicates, "
        f"got {duplicates}"
    )

    print("Duplicate-call invariant: PASSED")


def run_conflicting_payload_race():
    service = AuditService()
    worker_count = 20

    payloads = [
        make_payload("conflicting-call")
        for _ in range(worker_count)
    ]

    # Make every payload different while keeping the same call_id.
    for index, payload in enumerate(payloads):
        payload.agent_id = f"agent-{index}"

    accepted = 0
    rejected = 0
    unexpected = 0

    with ThreadPoolExecutor(max_workers=worker_count) as executor:
        futures = [
            executor.submit(service.audit, payload)
            for payload in payloads
        ]

        for future in as_completed(futures):
            try:
                response = future.result()

                if response.status == "completed":
                    accepted += 1
                else:
                    unexpected += 1

            except ValueError:
                rejected += 1

            except Exception as error:
                unexpected += 1
                print("Unexpected error:", error)

    print("\n--- Conflicting-payload concurrency test ---")
    print(f"Submitted requests: {worker_count}")
    print(f"Accepted: {accepted}")
    print(f"Rejected: {rejected}")
    print(f"Unexpected outcomes: {unexpected}")

    assert accepted == 1, (
        f"Expected exactly 1 accepted request, got {accepted}"
    )

    assert rejected == worker_count - 1, (
        f"Expected 19 rejected requests, got {rejected}"
    )

    assert unexpected == 0

    print("Conflicting-payload invariant: PASSED")


if __name__ == "__main__":
    print("===== VOXGUARD CONCURRENCY BENCHMARK =====")

    for workers in (10, 50, 100):
        completed, failed = run_unique_audits(workers)

        assert completed == workers
        assert failed == 0

    run_duplicate_race()
    run_conflicting_payload_race()

    print("\n===== BENCHMARK COMPLETED =====")
