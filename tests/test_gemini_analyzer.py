
import json

from src.llm.gemini_analyzer import GeminiAnalyzer
from src.models.schemas import TranscriptTurn


class FakeResponse:
    def __init__(self, text):
        self.text = text


class FakeModels:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error

    def generate_content(self, **kwargs):
        if self.error:
            raise self.error
        return self.response


class FakeClient:
    def __init__(self, response=None, error=None):
        self.models = FakeModels(response, error)


def sample_transcript():
    return [
        TranscriptTurn(
            speaker="user",
            text="Can you guarantee my loan approval?"
        ),
        TranscriptTurn(
            speaker="agent",
            text="Your loan is definitely approved."
        ),
    ]


def test_valid_gemini_finding_is_accepted():
    response_data = [
        {
            "rule_id": "anything",
            "category": "misleading_financial_claim",
            "severity": "high",
            "confidence": 0.95,
            "speaker": "agent",
            "evidence": "Your loan is definitely approved.",
            "turn_index": 1,
            "explanation": "The agent guarantees loan approval.",
        }
    ]

    client = FakeClient(
        response=FakeResponse(json.dumps(response_data))
    )

    analyzer = GeminiAnalyzer(client=client)
    findings = analyzer.analyze(sample_transcript())

    assert len(findings) == 1
    assert findings[0].rule_id == "LLM_SEMANTIC"
    assert findings[0].source == "llm"
    assert findings[0].speaker == "agent"


def test_invented_evidence_is_rejected():
    response_data = [
        {
            "category": "misleading_claim",
            "severity": "high",
            "confidence": 0.95,
            "speaker": "agent",
            "evidence": "You are guaranteed a million rupees.",
            "turn_index": 1,
            "explanation": "Invented evidence test.",
        }
    ]

    client = FakeClient(
        response=FakeResponse(json.dumps(response_data))
    )

    analyzer = GeminiAnalyzer(client=client)

    assert analyzer.analyze(sample_transcript()) == []


def test_user_turn_finding_is_rejected():
    response_data = [
        {
            "category": "misleading_claim",
            "severity": "high",
            "confidence": 0.95,
            "speaker": "user",
            "evidence": "Can you guarantee my loan approval?",
            "turn_index": 0,
            "explanation": "Should not blame the user.",
        }
    ]

    client = FakeClient(
        response=FakeResponse(json.dumps(response_data))
    )

    analyzer = GeminiAnalyzer(client=client)

    assert analyzer.analyze(sample_transcript()) == []


def test_low_confidence_finding_is_rejected():
    response_data = [
        {
            "category": "misleading_claim",
            "severity": "high",
            "confidence": 0.30,
            "speaker": "agent",
            "evidence": "Your loan is definitely approved.",
            "turn_index": 1,
            "explanation": "Low confidence test.",
        }
    ]

    client = FakeClient(
        response=FakeResponse(json.dumps(response_data))
    )

    analyzer = GeminiAnalyzer(client=client)

    assert analyzer.analyze(sample_transcript()) == []


def test_gemini_failure_returns_empty_findings():
    client = FakeClient(error=RuntimeError("Simulated API failure"))

    analyzer = GeminiAnalyzer(client=client)

    assert analyzer.analyze(sample_transcript()) == []
