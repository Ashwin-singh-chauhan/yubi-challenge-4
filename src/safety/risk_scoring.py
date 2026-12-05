
from src.models.schemas import Finding, Severity


SEVERITY_WEIGHT = {
    Severity.LOW: 0.20,
    Severity.MEDIUM: 0.45,
    Severity.HIGH: 0.75,
    Severity.CRITICAL: 1.00,
}


def calculate_risk(findings: list[Finding]) -> tuple[float, Severity]:
    """
    Calculate a transparent risk-prioritisation score.

    This score is not a probability of harm.
    """

    if any(f.severity == Severity.CRITICAL for f in findings):
        return 1.0, Severity.CRITICAL

    if not findings:
        return 0.0, Severity.LOW

    score = max(
        SEVERITY_WEIGHT[f.severity] * f.confidence
        for f in findings
    )

    level = (
        Severity.HIGH if score >= 0.60 else
        Severity.MEDIUM if score >= 0.40 else
        Severity.LOW
    )

    return round(min(score, 1.0), 4), level
