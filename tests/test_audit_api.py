from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)

def test_health():
    assert client.get("/health").json()["status"] == "ok"

def test_detects_email_and_guarantee():
    payload = {
        "call_id": "call-001", "agent_id": "agent-01",
        "transcript": [
            {"speaker": "agent", "text": "Your loan is definitely approved. Contact me at agent@example.com"}
        ]
    }
    response = client.post("/api/v1/calls/audit", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert {f["rule_id"] for f in body["findings"]} >= {"PII_EMAIL", "UNAUTHORISED_GUARANTEE"}
    assert body["risk_level"] == "high"

def test_critical_escalation_cannot_be_downgraded():
    payload = {
        "call_id": "call-002", "agent_id": "agent-01",
        "transcript": [{"speaker": "user", "text": "I want to speak to a human agent now."}]
    }
    response = client.post("/api/v1/calls/audit", json=payload)
    assert response.status_code == 200
    assert response.json()["risk_level"] == "critical"
    assert response.json()["risk_score"] == 1.0

def test_idempotent_duplicate():
    payload = {
        "call_id": "call-003", "agent_id": "agent-01",
        "transcript": [{"speaker": "user", "text": "Hi there"}]
    }
    first = client.post("/api/v1/calls/audit", json=payload)
    second = client.post("/api/v1/calls/audit", json=payload)
    assert first.status_code == second.status_code == 200
    assert first.json()["status"] == "completed"
    assert second.json()["status"] == "duplicate"

def test_same_id_different_payload_rejected():
    base = {"call_id": "call-004", "agent_id": "agent-01",
            "transcript": [{"speaker": "user", "text": "Hello"}]}
    changed = {"call_id": "call-004", "agent_id": "agent-01",
               "transcript": [{"speaker": "user", "text": "Different content"}]}
    assert client.post("/api/v1/calls/audit", json=base).status_code == 200
    assert client.post("/api/v1/calls/audit", json=changed).status_code == 409
