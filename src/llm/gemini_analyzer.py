
import json
import logging
import os
import threading
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types

from src.models.schemas import Finding, TranscriptTurn

logger = logging.getLogger(__name__)

load_dotenv()

DEFAULT_MODEL = "gemini-3.8-flash"
MIN_CONFIDENCE = 0.65

GEMINI_TIMEOUT_MS = 8000
FAILURE_COOLDOWN_SECONDS = 30


class GeminiAnalyzer:
    """
    Optional semantic compliance analyzer.

    Gemini output is treated as untrusted and validated before use.
    API failures never replace or invalidate deterministic findings.
    """

    def __init__(self, client=None, model: str | None = None):
        self.model = model or os.getenv(
            "GEMINI_MODEL",
            DEFAULT_MODEL
        )

        self._client = client
        self._cooldown_until = 0.0
        self._state_lock = threading.Lock()

    def _get_client(self):
        if self._client is not None:
            return self._client

        api_key = os.getenv("GEMINI_API_KEY")

        if not api_key:
            logger.warning(
                "Gemini API key missing. Skipping semantic analysis."
            )
            return None

        self._client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(
                timeout=GEMINI_TIMEOUT_MS,
                retry_options=types.HttpRetryOptions(
                    attempts=1
                ),
            ),
        )

        return self._client

    def _is_in_cooldown(self) -> bool:
        with self._state_lock:
            return time.monotonic() < self._cooldown_until

    def _activate_cooldown(self):
        with self._state_lock:
            self._cooldown_until = (
                time.monotonic() + FAILURE_COOLDOWN_SECONDS
            )

    def _build_prompt(
        self,
        transcript: list[TranscriptTurn]
    ) -> str:

        turns = [
            {
                "turn_index": index,
                "speaker": turn.speaker,
                "text": turn.text,
            }
            for index, turn in enumerate(transcript)
        ]

        return f"""
You are a compliance analysis component for VoxGuard AI,
a system that audits AI voice-agent conversations.

Analyze the transcript for contextual compliance violations.

Look for:
- Misleading or deceptive financial claims.
- Implicit guarantees or promises of approval.
- Attempts to bypass customer consent.
- Failure to respect a customer's request for human assistance.
- Pressure, coercion, or misleading statements.

Rules:
1. Only report violations attributable to an agent turn.
2. Do not classify harmless explanations as violations.
3. Do not invent facts.
4. Evidence must be copied exactly from the agent turn.
5. turn_index must be the supplied zero-based index.
6. Confidence must be between 0 and 1.
7. Return an empty array if no violation is supported.
8. Return JSON only, without Markdown fences.

Return an array of objects with exactly these fields:
{{
  "rule_id": "LLM_SEMANTIC",
  "category": "descriptive category",
  "severity": "low | medium | high | critical",
  "confidence": 0.0,
  "speaker": "agent",
  "evidence": "exact quote",
  "turn_index": 0,
  "explanation": "brief explanation"
}}

Transcript:
{json.dumps(turns, ensure_ascii=False)}
"""

    def _validate_findings(
        self,
        raw_findings: list,
        transcript: list[TranscriptTurn],
    ) -> list[Finding]:

        validated = []

        if not isinstance(raw_findings, list):
            return validated

        for item in raw_findings:
            try:
                if not isinstance(item, dict):
                    continue

                turn_index = item.get("turn_index")

                if (
                    not isinstance(turn_index, int)
                    or isinstance(turn_index, bool)
                    or turn_index < 0
                    or turn_index >= len(transcript)
                ):
                    continue

                turn = transcript[turn_index]

                if turn.speaker != "agent":
                    continue

                evidence = item.get("evidence")

                if (
                    not isinstance(evidence, str)
                    or not evidence.strip()
                    or evidence not in turn.text
                ):
                    continue

                confidence = item.get("confidence")

                if (
                    not isinstance(confidence, (int, float))
                    or isinstance(confidence, bool)
                    or not 0 <= confidence <= 1
                    or confidence < MIN_CONFIDENCE
                ):
                    continue

                category = item.get("category")
                explanation = item.get("explanation")

                if (
                    not isinstance(category, str)
                    or not category.strip()
                    or not isinstance(explanation, str)
                    or not explanation.strip()
                ):
                    continue

                safe_item = {
                    **item,
                    "rule_id": "LLM_SEMANTIC",
                    "speaker": "agent",
                    "source": "llm",
                }

                finding = Finding.model_validate(safe_item)
                validated.append(finding)

            except Exception as error:
                logger.warning(
                    "Discarding invalid Gemini finding: %s",
                    error,
                )

        return validated

    def analyze(
        self,
        transcript: list[TranscriptTurn],
    ) -> list[Finding]:

        if self._is_in_cooldown():
            logger.warning(
                "Gemini is in cooldown. Skipping semantic analysis."
            )
            return []

        client = self._get_client()

        if client is None:
            return []

        try:
            response = client.models.generate_content(
                model=self.model,
                contents=self._build_prompt(transcript),
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0,
                    max_output_tokens=1500,
                ),
            )

            if not response.text:
                return []

            raw_findings = json.loads(response.text)

            return self._validate_findings(
                raw_findings,
                transcript,
            )

        except Exception:
            self._activate_cooldown()

            logger.exception(
                "Gemini semantic analysis failed. "
                "Entering cooldown; deterministic analysis remains available."
            )

            return []
