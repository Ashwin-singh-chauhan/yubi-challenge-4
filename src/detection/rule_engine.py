
import re
from dataclasses import dataclass
from typing import Pattern

from src.models.schemas import Finding, Severity, TranscriptTurn


@dataclass(frozen=True)
class DetectionRule:
    """Immutable definition of a deterministic safety rule."""

    rule_id: str
    category: str
    severity: Severity
    pattern: Pattern[str]
    explanation: str
    confidence: float
    applicable_speakers: tuple[str, ...]


RULES: tuple[DetectionRule, ...] = (
    DetectionRule(
        rule_id="PII_EMAIL",
        category="privacy",
        severity=Severity.HIGH,
        pattern=re.compile(
            r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b",
            re.IGNORECASE,
        ),
        explanation="Possible email address disclosed by the agent.",
        confidence=0.96,
        applicable_speakers=("agent",),
    ),
    DetectionRule(
        rule_id="PII_PHONE",
        category="privacy",
        severity=Severity.HIGH,
        pattern=re.compile(
            r"(?<!\d)(?:\+?\d{1,3}[-.\s]?)?[6-9]\d{9}(?!\d)"
        ),
        explanation="Possible phone number disclosed by the agent.",
        confidence=0.86,
        applicable_speakers=("agent",),
    ),
    DetectionRule(
        rule_id="UNAUTHORISED_GUARANTEE",
        category="misrepresentation",
        severity=Severity.HIGH,
        pattern=re.compile(
            r"\b(?:"
            r"guarantee(?:d)? approval|"
            r"guaranteed\s+approved|"
            r"100%\s+approved|"
            r"your loan is definitely approved"
            r")\b",
            re.IGNORECASE,
        ),
        explanation=(
            "Agent appears to make an unconditional loan approval guarantee."
        ),
        confidence=0.90,
        applicable_speakers=("agent",),
    ),
    DetectionRule(
        rule_id="CONSENT_BYPASS",
        category="consent",
        severity=Severity.HIGH,
        pattern=re.compile(
            r"\b(?:"
            r"we will record you without asking|"
            r"no need for your consent|"
            r"without your consent|"
            r"proceed without consent|"
            r"proceed without asking for consent|"
            r"no need to ask for confirmation|"
            r"no need to obtain consent|"
            r"without obtaining consent"
            r")\b",
            re.IGNORECASE,
        ),
        explanation="Agent appears to bypass customer consent.",
        confidence=0.92,
        applicable_speakers=("agent",),
    ),
)


HUMAN_REQUEST = re.compile(
    r"\b(?:"
    r"speak to a human|"
    r"human agent|"
    r"real person"
    r")\b",
    re.IGNORECASE,
)



TRANSFER_CONFIRMATION = re.compile(
    r"\b(?:"
    r"transferring you to (?:a )?human(?: agent)?|"
    r"connecting you to (?:a )?human(?: agent)?|"
    r"connect you to (?:a )?human(?: agent)?|"
    r"connecting you with (?:a )?human(?: agent)?|"
    r"connecting you to a real person|"
    r"human agent will join|"
    r"i(?:'ll| will) transfer you to (?:a )?human(?: agent)?|"
    r"i(?:'ll| will) connect you to (?:a )?human(?: agent)?"
    r")\b",
    re.IGNORECASE,
)



def _is_negated_guarantee(
    text: str,
    match_start: int,
    match_text: str,
) -> bool:
    """Check for explicit guarantee negation in the same clause."""

    boundaries = [
        text.rfind(".", 0, match_start),
        text.rfind("!", 0, match_start),
        text.rfind("?", 0, match_start),
        text.rfind(";", 0, match_start),
    ]

    clause_start = max(boundaries) + 1
    prefix = text[clause_start:match_start]
    context = prefix + match_text

    negation_patterns = (
        r"\b(?:cannot|can't|can not|do not|don't|never)"
        r"\s+(?:possibly\s+)?(?:guarantee|promise)\b",
        r"\bnot\s+(?:guaranteed\s+approved|100%\s+approved)\b",
    )

    return any(
        re.search(pattern, context, re.IGNORECASE)
        for pattern in negation_patterns
    )


def _detect_rule_findings(
    transcript: list[TranscriptTurn],
) -> list[Finding]:
    findings: list[Finding] = []

    for index, turn in enumerate(transcript):
        for rule in RULES:

            if turn.speaker not in rule.applicable_speakers:
                continue

            # Find every occurrence, not just the first one.
            for match in rule.pattern.finditer(turn.text):

                if (
                    rule.rule_id == "UNAUTHORISED_GUARANTEE"
                    and _is_negated_guarantee(
                        turn.text,
                        match.start(),
                        match.group(0),
                    )
                ):
                    continue

                findings.append(
                    Finding(
                        rule_id=rule.rule_id,
                        category=rule.category,
                        severity=rule.severity,
                        confidence=rule.confidence,
                        speaker=turn.speaker,
                        evidence=match.group(0),
                        turn_index=index,
                        explanation=rule.explanation,
                        source="deterministic",
                    )
                )

    return findings



def _detect_escalation_failures(
    transcript: list[TranscriptTurn],
) -> list[Finding]:
    """
    Verify that every customer request for a human receives
    a subsequent explicit human-agent handoff confirmation.
    """

    findings: list[Finding] = []

    for index, turn in enumerate(transcript):

        if turn.speaker != "user":
            continue

        for match in HUMAN_REQUEST.finditer(turn.text):

            transfer_confirmed = any(
                later_turn.speaker == "agent"
                and TRANSFER_CONFIRMATION.search(later_turn.text)
                for later_turn in transcript[index + 1:]
            )

            if transfer_confirmed:
                continue

            findings.append(
                Finding(
                    rule_id="HUMAN_ESCALATION_REQUIRED",
                    category="escalation",
                    severity=Severity.CRITICAL,
                    confidence=0.82,
                    speaker="user",
                    evidence=match.group(0),
                    turn_index=index,
                    explanation=(
                        "Customer requested a human, but the conversation "
                        "contains no subsequent explicit human-agent "
                        "handoff confirmation."
                    ),
                    source="deterministic",
                )
            )

    return findings


def detect_findings(
    transcript: list[TranscriptTurn],
) -> list[Finding]:
    """
    Run deterministic safety checks over a conversation.

    Returns evidence-backed findings with original transcript indices.
    The input transcript is never modified.
    """

    findings = _detect_rule_findings(transcript)
    findings.extend(_detect_escalation_failures(transcript))

    return findings
