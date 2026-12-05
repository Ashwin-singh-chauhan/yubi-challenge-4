
import pytest

from src.services.audit_service import AuditService
from src.api import routes


@pytest.fixture(autouse=True)
def isolate_api_audit_database(tmp_path, monkeypatch):
    """
    Give every API test its own temporary SQLite database.

    This prevents records from previous tests from affecting
    API responses while preserving duplicate behaviour within
    an individual test.
    """
    monkeypatch.setenv("VOXGUARD_ENABLE_LLM", "false")

    test_service = AuditService(
        db_path=tmp_path / "api_test.db",
        llm_analyzer=None,
    )

    monkeypatch.setattr(
        routes,
        "audit_service",
        test_service,
    )
