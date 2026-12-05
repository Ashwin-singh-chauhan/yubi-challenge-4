
from fastapi import APIRouter, HTTPException, Query

from src.models.schemas import CallAuditRequest, CallAuditResponse
from src.services.audit_service import audit_service

router = APIRouter(tags=["audits"])


@router.post(
    "/calls/audit",
    response_model=CallAuditResponse,
)
def audit_call(payload: CallAuditRequest):
    try:
        return audit_service.audit(payload)
    except ValueError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc


@router.get(
    "/calls",
    response_model=list[CallAuditResponse],
)
def list_calls(
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
):
    """
    Retrieve stored call audits.

    Results are ordered newest first.
    """
    return audit_service.list_audits(
        limit=limit,
        offset=offset,
    )


@router.get(
    "/calls/{call_id}",
    response_model=CallAuditResponse,
)
def get_call(call_id: str):
    """Retrieve one stored audit by call ID."""
    result = audit_service.get_audit(call_id)

    if result is None:
        raise HTTPException(
            status_code=404,
            detail=f"No audit found for call_id: {call_id}",
        )

    return result


@router.get("/metrics/summary")
def metrics_summary():
    return audit_service.summary()
