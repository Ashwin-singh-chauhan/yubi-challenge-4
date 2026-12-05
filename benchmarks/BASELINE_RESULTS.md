
# VoxGuard AI - Baseline Performance Results

## Test Configuration

- Mode: Deterministic-only
- Gemini: Disabled
- Total audits: 100
- Execution: Sequential
- Environment: Local Windows development environment
- Measurement: Python time.perf_counter()
- Scope: In-process AuditService.audit()

## Results

| Metric | Result |
|---|---:|
| Total audits | 100 |
| Average latency | 0.090 ms |
| P50 latency | 0.072 ms |
| P95 latency | 0.207 ms |
| P99 latency | 0.388 ms |
| Minimum latency | 0.044 ms |
| Maximum latency | 0.783 ms |

## Interpretation

The deterministic audit pipeline demonstrated sub-millisecond
in-process latency across this 100-request sequential benchmark.

These results do not represent HTTP request latency,
concurrent throughput, or production-scale performance.

A separate concurrent benchmark is required.
