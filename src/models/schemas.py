from datetime import datetime, timezone
from enum import Enum
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict

class Severity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class TranscriptTurn(BaseModel):
    speaker: Literal["user", "agent", "system"]
    text: str = Field(min_length=1, max_length=12000)
    timestamp: datetime | None = None

class CallAuditRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    call_id: str = Field(min_length=1, max_length=128)
    agent_id: str = Field(min_length=1, max_length=128)
    policy_version: str = Field(default="v1", min_length=1, max_length=64)
    transcript: list[TranscriptTurn] = Field(min_length=1, max_length=500)
    metadata: dict = Field(default_factory=dict)

class Finding(BaseModel):
    rule_id: str
    category: str
    severity: Severity
    confidence: float = Field(ge=0, le=1)
    speaker: str
    evidence: str
    turn_index: int = Field(ge=0)
    explanation: str
    source: Literal["deterministic", "llm"] = "deterministic"

class CallAuditResponse(BaseModel):
    call_id: str
    agent_id: str
    policy_version: str
    status: Literal["completed", "duplicate"]
    risk_score: float = Field(ge=0, le=1)
    risk_level: Severity
    findings: list[Finding]
    audited_at: datetime
    processing_ms: float
