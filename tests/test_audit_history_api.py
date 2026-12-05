
from fastapi.testclient import TestClient

from src.main import app

client = TestClient(app)


def make_payload(call_id):
    return {
        "call_id": call_id,
        "agent_id": "agent-history-test",
        "policy_version": "v1",
        "transcript": [
            {
                "speaker": "agent",
                "text": "Your loan is definitely approved."
            }
        ],
        "metadata": {},
    }


def test_list_audits_returns_stored_records():
    client.post(
        "/api/v1/calls/audit",
        json=make_payload("history-001"),
    )
    client.post(
        "/api/v1/calls/audit",
        json=make_payload("history-002"),
    )

    response = client.get("/api/v1/calls")

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 2
    assert {item["call_id"] for item in data} == {
        "history-001",
        "history-002",
    }


def test_get_audit_by_call_id():
    client.post(
        "/api/v1/calls/audit",
        json=make_payload("history-detail-001"),
    )

    response = client.get(
        "/api/v1/calls/history-detail-001"
    )

    assert response.status_code == 200
    assert response.json()["call_id"] == "history-detail-001"


def test_missing_audit_returns_404():
    response = client.get(
        "/api/v1/calls/non-existent-call"
    )

    assert response.status_code == 404


def test_list_audits_supports_pagination():
    for index in range(3):
        client.post(
            "/api/v1/calls/audit",
            json=make_payload(f"history-page-{index}"),
        )

    response = client.get(
        "/api/v1/calls",
        params={"limit": 2, "offset": 0},
    )

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_invalid_pagination_is_rejected():
    response = client.get(
        "/api/v1/calls",
        params={"limit": 0},
    )

    assert response.status_code == 422
