
from unittest.mock import Mock

import pytest

from src.services.audit_service import AuditService
from src.models.schemas import (
    CallAuditRequest,
    Finding,
    Severity,
)


@pytest.fixture
def service(tmp_path):
    return AuditService(db_path=tmp_path / "integration_test.db")


def make_payload(call_id="integration-test-001"):
    return CallAuditRequest(
        call_id=call_id,
        agent_id="agent-demo-01",
        policy_version="v1",
        transcript=[
            {
                "speaker": "agent",
                "text": "Your loan is definitely approved."
            }
        ],
        metadata={},
    )


def make_llm_finding(
    evidence="Your loan is definitely approved.",
    category="misrepresentation",
    turn_index=0,
):
    return Finding(
        rule_id="LLM_SEMANTIC",
        category=category,
        severity=Severity.HIGH,
        confidence=0.90,
        speaker="agent",
        evidence=evidence,
        turn_index=turn_index,
        explanation="The agent makes an unsupported approval guarantee.",
        source="llm",
    )


def test_deterministic_findings_work_without_gemini(service):
    response = service.audit(make_payload())

    assert response.status == "completed"
    assert any(
        finding.rule_id == "UNAUTHORISED_GUARANTEE"
        for finding in response.findings
    )


def test_gemini_findings_are_merged(tmp_path):
    analyzer = Mock()
    analyzer.analyze.return_value = [
        make_llm_finding(
            category="contextual_misrepresentation"
        )
    ]

    service = AuditService(
        llm_analyzer=analyzer,
        db_path=tmp_path / "gemini_merge.db",
    )

    response = service.audit(make_payload())

    assert any(
        finding.source == "deterministic"
        for finding in response.findings
    )

    assert any(
        finding.source == "llm"
        for finding in response.findings
    )

    analyzer.analyze.assert_called_once()


def test_duplicate_findings_are_removed(tmp_path):
    analyzer = Mock()
    analyzer.analyze.return_value = [
        make_llm_finding(
            category="unauthorised_guarantee"
        )
    ]

    service = AuditService(
        llm_analyzer=analyzer,
        db_path=tmp_path / "deduplication.db",
    )

    response = service.audit(make_payload())

    matching = [
        finding
        for finding in response.findings
        if finding.turn_index == 0
        and finding.evidence.strip().casefold()
        == "your loan is definitely approved."
    ]

    assert len(matching) == 1


def test_gemini_exception_preserves_deterministic_findings(tmp_path):
    analyzer = Mock()
    analyzer.analyze.side_effect = RuntimeError(
        "Simulated Gemini outage"
    )

    service = AuditService(
        llm_analyzer=analyzer,
        db_path=tmp_path / "gemini_failure.db",
    )

    response = service.audit(make_payload())

    assert response.status == "completed"
    assert any(
        finding.rule_id == "UNAUTHORISED_GUARANTEE"
        for finding in response.findings
    )


def test_duplicate_request_is_not_audited_twice(tmp_path):
    analyzer = Mock()
    analyzer.analyze.return_value = []

    service = AuditService(
        llm_analyzer=analyzer,
        db_path=tmp_path / "duplicate_request.db",
    )
    payload = make_payload()

    first = service.audit(payload)
    second = service.audit(payload)

    assert first.status == "completed"
    assert second.status == "duplicate"

    # Duplicate requests must not trigger Gemini again.
    assert analyzer.analyze.call_count == 1


def test_same_call_id_with_different_payload_is_rejected(service):
    first_payload = make_payload("same-call-id")
    service.audit(first_payload)

    second_payload = make_payload("same-call-id")
    second_payload.agent_id = "different-agent"

    with pytest.raises(ValueError):
        service.audit(second_payload)
