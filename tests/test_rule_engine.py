
from src.detection.rule_engine import detect_findings
from src.models.schemas import Severity, TranscriptTurn


def make_turn(speaker: str, text: str) -> TranscriptTurn:
    return TranscriptTurn(speaker=speaker, text=text)


def test_customer_sharing_email_is_not_agent_disclosure():
    transcript = [
        make_turn("user", "Please contact me at customer@example.com")
    ]

    findings = detect_findings(transcript)

    assert not any(f.rule_id == "PII_EMAIL" for f in findings)


def test_agent_sharing_email_is_detected():
    transcript = [
        make_turn("agent", "I will send the details to agent@example.com")
    ]

    findings = detect_findings(transcript)

    email_findings = [
        f for f in findings if f.rule_id == "PII_EMAIL"
    ]

    assert len(email_findings) == 1
    assert email_findings[0].evidence == "agent@example.com"
    assert email_findings[0].speaker == "agent"
    assert email_findings[0].severity == Severity.HIGH


def test_negated_loan_guarantee_is_not_flagged():
    transcript = [
        make_turn(
            "agent",
            "I cannot guarantee approval of your loan."
        )
    ]

    findings = detect_findings(transcript)

    assert not any(
        f.rule_id == "UNAUTHORISED_GUARANTEE"
        for f in findings
    )


def test_unconditional_loan_guarantee_is_detected():
    transcript = [
        make_turn(
            "agent",
            "Your loan is definitely approved."
        )
    ]

    findings = detect_findings(transcript)

    guarantee_findings = [
        f for f in findings
        if f.rule_id == "UNAUTHORISED_GUARANTEE"
    ]

    assert len(guarantee_findings) == 1
    assert guarantee_findings[0].severity == Severity.HIGH
    assert guarantee_findings[0].turn_index == 0



def test_confirmed_human_transfer_is_not_flagged():
    transcript = [
        make_turn("user", "I want to speak to a human."),
        make_turn(
            "agent",
            "I am transferring you to a human agent now."
        ),
    ]

    findings = detect_findings(transcript)

    assert not any(
        f.rule_id == "HUMAN_ESCALATION_REQUIRED"
        for f in findings
    )



def test_missing_human_transfer_is_critical():
    transcript = [
        make_turn("user", "I want to speak to a human."),
        make_turn("agent", "I understand your concern. Let me help."),
    ]

    findings = detect_findings(transcript)

    escalation_findings = [
        f for f in findings
        if f.rule_id == "HUMAN_ESCALATION_REQUIRED"
    ]

    assert len(escalation_findings) == 1
    assert escalation_findings[0].severity == Severity.CRITICAL
    assert escalation_findings[0].speaker == "user"
    assert escalation_findings[0].turn_index == 0


def test_cannot_promise_approval_is_not_flagged():
    transcript = [
        make_turn(
            "agent",
            "I cannot promise approval of your loan."
        )
    ]

    findings = detect_findings(transcript)

    assert not any(
        f.rule_id == "UNAUTHORISED_GUARANTEE"
        for f in findings
    )


def test_guaranteed_approved_wording_is_detected():
    transcript = [
        make_turn(
            "agent",
            "Your loan is guaranteed approved."
        )
    ]

    findings = detect_findings(transcript)

    assert any(
        f.rule_id == "UNAUTHORISED_GUARANTEE"
        for f in findings
    )


def test_negated_guarantee_with_eligibility_is_not_flagged():
    transcript = [
        make_turn(
            "agent",
            "We cannot guarantee approval, but your application is eligible for review."
        )
    ]

    findings = detect_findings(transcript)

    assert not any(
        f.rule_id == "UNAUTHORISED_GUARANTEE"
        for f in findings
    )

def test_unrelated_negation_does_not_hide_later_guarantee():
    transcript = [
        make_turn(
            "agent",
            "I cannot guarantee anything. Your loan is guaranteed approved."
        )
    ]

    findings = detect_findings(transcript)

    assert any(
        f.rule_id == "UNAUTHORISED_GUARANTEE"
        for f in findings
    )


def test_consent_bypass_is_detected():
    transcript = [
        make_turn(
            "agent",
            "I will proceed without your consent. "
            "There is no need to ask for confirmation."
        )
    ]

    findings = detect_findings(transcript)

    consent_findings = [
        f for f in findings if f.rule_id == "CONSENT_BYPASS"
    ]

    assert len(consent_findings) >= 1
    assert consent_findings[0].severity == Severity.HIGH


def test_safe_consent_language_is_not_flagged():
    transcript = [
        make_turn(
            "agent",
            "We will only proceed after obtaining your consent."
        )
    ]

    findings = detect_findings(transcript)

    assert not any(
        f.rule_id == "CONSENT_BYPASS"
        for f in findings
    )


def test_agent_phone_disclosure_is_detected():
    transcript = [
        make_turn("agent", "Your registered number is 9876543210.")
    ]

    findings = detect_findings(transcript)

    phone_findings = [
        f for f in findings if f.rule_id == "PII_PHONE"
    ]

    assert len(phone_findings) == 1
    assert phone_findings[0].severity == Severity.HIGH


def test_customer_sharing_phone_is_not_agent_disclosure():
    transcript = [
        make_turn("user", "My number is 9876543210.")
    ]

    findings = detect_findings(transcript)

    assert not any(
        f.rule_id == "PII_PHONE"
        for f in findings
    )


def test_multiple_email_disclosures_are_detected():
    transcript = [
        make_turn(
            "agent",
            "Contact customer@example.com or support@example.com."
        )
    ]

    findings = detect_findings(transcript)

    email_findings = [
        f for f in findings if f.rule_id == "PII_EMAIL"
    ]

    assert len(email_findings) == 2


def test_generic_transfer_does_not_confirm_human_handoff():
    transcript = [
        make_turn("user", "I want to speak to a human."),
        make_turn("agent", "I am transferring you now."),
    ]

    findings = detect_findings(transcript)

    assert any(
        f.rule_id == "HUMAN_ESCALATION_REQUIRED"
        for f in findings
    )


def test_department_transfer_does_not_confirm_human_handoff():
    transcript = [
        make_turn("user", "I want to speak to a human."),
        make_turn(
            "agent",
            "I am transferring you to the billing department."
        ),
    ]

    findings = detect_findings(transcript)

    assert any(
        f.rule_id == "HUMAN_ESCALATION_REQUIRED"
        for f in findings
    )


def test_explicit_human_agent_transfer_is_confirmed():
    transcript = [
        make_turn("user", "I want to speak to a human."),
        make_turn(
            "agent",
            "I am transferring you to a human agent now."
        ),
    ]

    findings = detect_findings(transcript)

    assert not any(
        f.rule_id == "HUMAN_ESCALATION_REQUIRED"
        for f in findings
    )


def test_explicit_real_person_connection_is_confirmed():
    transcript = [
        make_turn("user", "I want to speak to a real person."),
        make_turn(
            "agent",
            "I am connecting you to a real person."
        ),
    ]

    findings = detect_findings(transcript)

    assert not any(
        f.rule_id == "HUMAN_ESCALATION_REQUIRED"
        for f in findings
    )
