from __future__ import annotations

from database.schemas.models import AuditLog
from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.api.v1.deps import get_db_session
from app.core.hardware import detect_hardware
from app.schemas.common import AuditLogEntryResponse, HardwareSummary, SystemStatusResponse

router = APIRouter(prefix="/system", tags=["system"])


@router.get("/status", response_model=SystemStatusResponse)
def get_system_status(
    request: Request,
    db: Session = Depends(get_db_session),
) -> SystemStatusResponse:
    settings = request.app.state.settings
    storage_paths = request.app.state.storage_paths

    db_ok = False
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False

    hw = detect_hardware(storage_paths.root)
    return SystemStatusResponse(
        app_name=settings.app_name,
        version=settings.app_version,
        environment=settings.env,
        phase="Phase 11 - Security, Privacy & Hardening",
        status="ok" if db_ok else "degraded",
        local_only=settings.local_only,
        storage_root=str(storage_paths.root),
        database_connected=db_ok,
        hardware=HardwareSummary(**hw.to_dict()),
    )


@router.get("/audit-logs", response_model=list[AuditLogEntryResponse])
def list_audit_logs(
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db_session),
) -> list[AuditLogEntryResponse]:
    rows = (
        db.execute(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit))
        .scalars()
        .all()
    )
    return [
        AuditLogEntryResponse(
            id=row.id,
            actor_id=row.actor_id,
            action=row.action,
            resource_type=row.resource_type,
            resource_id=row.resource_id,
            details=dict(row.details or {}),
            created_at=row.created_at,
        )
        for row in rows
    ]
