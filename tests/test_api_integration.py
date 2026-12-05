
from fastapi.testclient import TestClient

from src.main import app


client = TestClient(app)


def make_payload(call_id, agent_id="agent-api-test"):
    return {
        "call_id": call_id,
        "agent_id": agent_id,
        "policy_version": "v1",
        "transcript": [
            {
                "speaker": "agent",
                "text": "Your loan is definitely approved."
            }
        ],
        "metadata": {}
    }


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200


def test_audit_endpoint_returns_finding():
    response = client.post(
        "/api/v1/calls/audit",
        json=make_payload("api-integration-001")
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "completed"
    assert data["call_id"] == "api-integration-001"
    assert len(data["findings"]) >= 1
    assert data["findings"][0]["rule_id"] == "UNAUTHORISED_GUARANTEE"


def test_duplicate_audit_endpoint():
    payload = make_payload("api-integration-002")

    first = client.post(
        "/api/v1/calls/audit",
        json=payload
    )

    second = client.post(
        "/api/v1/calls/audit",
        json=payload
    )

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["status"] == "completed"
    assert second.json()["status"] == "duplicate"


def test_conflicting_payload_returns_client_error():
    first = client.post(
        "/api/v1/calls/audit",
        json=make_payload("api-integration-003", "agent-one")
    )

    second = client.post(
        "/api/v1/calls/audit",
        json=make_payload("api-integration-003", "agent-two")
    )

    assert first.status_code == 200
    assert second.status_code in (400, 409)


def test_metrics_summary_endpoint():
    response = client.get("/api/v1/metrics/summary")

    assert response.status_code == 200

    data = response.json()

    assert "total_calls_audited" in data
    assert "calls_with_findings" in data
    assert "compliance_rate_percent" in data
