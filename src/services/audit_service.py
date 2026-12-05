
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
from threading import RLock
from contextlib import closing
import hashlib
import logging
import os
import sqlite3

from src.models.schemas import CallAuditRequest, CallAuditResponse
from src.detection.rule_engine import detect_findings
from src.safety.risk_scoring import calculate_risk
from src.llm.gemini_analyzer import GeminiAnalyzer

logger = logging.getLogger(__name__)


class AuditService:
    """
    SQLite-backed, thread-safe audit service.

    Detection and optional Gemini analysis run outside the database
    transaction. SQLite transactions protect the final insert and
    enforce unique call IDs across concurrent requests.
    """

    def __init__(self, llm_analyzer=None, db_path=None):
        self._lock = RLock()

        configured_path = (
            db_path
            or os.getenv("VOXGUARD_DB_PATH", "data/voxguard.db")
        )
        self._db_path = Path(configured_path)

        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize_database()

        # LLM is opt-in. Tests and normal local runs remain offline.
        if llm_analyzer is not None:
            self._llm_analyzer = llm_analyzer
        elif os.getenv("VOXGUARD_ENABLE_LLM", "").lower() == "true":
            self._llm_analyzer = GeminiAnalyzer()
        else:
            self._llm_analyzer = None

    def _connect(self):
        connection = sqlite3.connect(
            str(self._db_path),
            timeout=10,
            isolation_level=None,
        )
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA busy_timeout = 10000")
        return connection

    def _initialize_database(self):
        with closing(self._connect()) as connection:
            connection.execute("PRAGMA journal_mode = WAL")
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS call_audits (
                    call_id TEXT PRIMARY KEY,
                    request_hash TEXT NOT NULL,
                    response_json TEXT NOT NULL,
                    audited_at TEXT NOT NULL
                )
                """
            )

    @staticmethod
    def _fingerprint(payload: CallAuditRequest) -> str:
        serialized = payload.model_dump_json()
        return hashlib.sha256(
            serialized.encode("utf-8")
        ).hexdigest()

    def _get_record(self, call_id: str):
        with closing(self._connect()) as connection:
            return connection.execute(
                """
                SELECT request_hash, response_json
                FROM call_audits
                WHERE call_id = ?
                """,
                (call_id,),
            ).fetchone()

    @staticmethod
    def _validate_existing(record, fingerprint):
        if record["request_hash"] != fingerprint:
            raise ValueError(
                "call_id already exists with a different request payload"
            )

        response = CallAuditResponse.model_validate_json(
            record["response_json"]
        )
        return response.model_copy(update={"status": "duplicate"})

    def _collect_findings(self, payload: CallAuditRequest):
        # Deterministic findings are always collected.
        findings = detect_findings(payload.transcript)

        # Gemini is an additional analysis layer, never a dependency.
        if self._llm_analyzer is not None:
            try:
                llm_findings = self._llm_analyzer.analyze(
                    payload.transcript
                )

                if llm_findings:
                    findings.extend(llm_findings)

            except Exception:
                logger.exception(
                    "Gemini analysis failed; retaining deterministic findings."
                )

        # Avoid duplicate findings with the same category, evidence,
        # and transcript turn.
        unique_findings = []
        seen = set()

        for finding in findings:
            key = (
                finding.turn_index,
                finding.evidence.strip().casefold(),
                finding.category.strip().casefold(),
            )

            if key not in seen:
                seen.add(key)
                unique_findings.append(finding)

        return unique_findings

    def _save_if_new(self, payload, fingerprint, response):
        """
        Atomically insert an audit or return the existing one.

        BEGIN IMMEDIATE obtains the SQLite write reservation before
        checking the ID, preventing two writers from inserting the
        same call ID at the same time.
        """
        with closing(self._connect()) as connection:
            try:
                connection.execute("BEGIN IMMEDIATE")

                existing = connection.execute(
                    """
                    SELECT request_hash, response_json
                    FROM call_audits
                    WHERE call_id = ?
                    """,
                    (payload.call_id,),
                ).fetchone()

                if existing is not None:
                    connection.rollback()
                    return self._validate_existing(
                        existing,
                        fingerprint,
                    )

                connection.execute(
                    """
                    INSERT INTO call_audits (
                        call_id,
                        request_hash,
                        response_json,
                        audited_at
                    )
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        payload.call_id,
                        fingerprint,
                        response.model_dump_json(),
                        response.audited_at.isoformat(),
                    ),
                )

                connection.commit()
                return response

            except Exception:
                connection.rollback()
                raise

    def audit(self, payload: CallAuditRequest) -> CallAuditResponse:
        started = perf_counter()
        fingerprint = self._fingerprint(payload)

        # Fast path: avoid repeating analysis for an existing call.
        with self._lock:
            existing = self._get_record(payload.call_id)

            if existing is not None:
                return self._validate_existing(
                    existing,
                    fingerprint,
                )

        # Expensive analysis runs outside the database transaction.
        findings = self._collect_findings(payload)
        score, level = calculate_risk(findings)

        response = CallAuditResponse(
            call_id=payload.call_id,
            agent_id=payload.agent_id,
            policy_version=payload.policy_version,
            status="completed",
            risk_score=score,
            risk_level=level,
            findings=findings,
            audited_at=datetime.now(timezone.utc),
            processing_ms=round(
                (perf_counter() - started) * 1000,
                3,
            ),
        )

        # The database transaction is the final authority.
        with self._lock:
            return self._save_if_new(
                payload,
                fingerprint,
                response,
            )

    def get_audit(self, call_id: str):
        record = self._get_record(call_id)

        if record is None:
            return None

        return CallAuditResponse.model_validate_json(
            record["response_json"]
        )

    def list_audits(self, limit: int = 50, offset: int = 0):
        limit = max(1, min(limit, 500))
        offset = max(0, offset)

        with closing(self._connect()) as connection:
            rows = connection.execute(
                """
                SELECT response_json
                FROM call_audits
                ORDER BY audited_at DESC, rowid DESC
                LIMIT ? OFFSET ?
                """,
                (limit, offset),
            ).fetchall()

        return [
            CallAuditResponse.model_validate_json(row["response_json"])
            for row in rows
        ]

    def summary(self) -> dict:
        with closing(self._connect()) as connection:
            row = connection.execute(
                """
                SELECT
                    COUNT(*) AS total,
                    SUM(
                        CASE
                            WHEN json_array_length(
                                json_extract(response_json, '$.findings')
                            ) > 0 THEN 1
                            ELSE 0
                        END
                    ) AS flagged
                FROM call_audits
                """
            ).fetchone()

        total = row["total"] or 0
        flagged = row["flagged"] or 0

        compliance_rate = (
            round((total - flagged) / total * 100, 2)
            if total
            else 100.0
        )

        return {
            "total_calls_audited": total,
            "calls_with_findings": flagged,
            "compliance_rate_percent": compliance_rate,
        }


audit_service = AuditService()
