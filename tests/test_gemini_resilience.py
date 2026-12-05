
from types import SimpleNamespace
from unittest.mock import Mock

from src.llm.gemini_analyzer import GeminiAnalyzer
from src.models.schemas import TranscriptTurn


def sample_transcript():
    return [
        TranscriptTurn(
            speaker="user",
            text="Will my loan be approved?"
        ),
        TranscriptTurn(
            speaker="agent",
            text="Your loan is definitely approved."
        ),
    ]


def valid_finding():
    return {
        "rule_id": "LLM_SEMANTIC",
        "category": "misrepresentation",
        "severity": "high",
        "confidence": 0.90,
        "speaker": "agent",
        "evidence": "Your loan is definitely approved.",
        "turn_index": 1,
        "explanation": "The agent makes an unsupported approval guarantee."
    }


def mock_client(response=None, error=None):
    models = Mock()

    if error:
        models.generate_content.side_effect = error
    else:
        models.generate_content.return_value = SimpleNamespace(
            text=response
        )

    return SimpleNamespace(models=models)


def test_valid_gemini_finding_is_accepted():
    client = mock_client(
        response='[' + __import__("json").dumps(valid_finding()) + ']'
    )

    analyzer = GeminiAnalyzer(client=client)

    findings = analyzer.analyze(sample_transcript())

    assert len(findings) == 1
    assert findings[0].rule_id == "LLM_SEMANTIC"
    assert findings[0].source == "llm"
    assert findings[0].evidence == "Your loan is definitely approved."


def test_fabricated_evidence_is_rejected():
    item = valid_finding()
    item["evidence"] = "The customer is guaranteed a free loan."

    analyzer = GeminiAnalyzer(
        client=mock_client(
            response='[' + __import__("json").dumps(item) + ']'
        )
    )

    findings = analyzer.analyze(sample_transcript())

    assert findings == []


def test_invalid_turn_index_is_rejected():
    item = valid_finding()
    item["turn_index"] = 99

    analyzer = GeminiAnalyzer(
        client=mock_client(
            response='[' + __import__("json").dumps(item) + ']'
        )
    )

    findings = analyzer.analyze(sample_transcript())

    assert findings == []


def test_api_failure_activates_cooldown():
    client = mock_client(error=RuntimeError("Simulated Gemini outage"))

    analyzer = GeminiAnalyzer(client=client)

    first_result = analyzer.analyze(sample_transcript())

    assert first_result == []
    assert client.models.generate_content.call_count == 1

    second_result = analyzer.analyze(sample_transcript())

    assert second_result == []

    # The second call must be skipped during cooldown.
    assert client.models.generate_content.call_count == 1


def test_empty_gemini_response_returns_no_findings():
    analyzer = GeminiAnalyzer(
        client=mock_client(response="")
    )

    findings = analyzer.analyze(sample_transcript())

    assert findings == []
