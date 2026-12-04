from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.v1.deps import get_db_session
from app.core.hardware import detect_hardware
from app.schemas.common import HardwareSummary, SystemStatusResponse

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
        phase="Phase 01 - Foundation & Architecture",
        status="ok" if db_ok else "degraded",
        local_only=settings.local_only,
        storage_root=str(storage_paths.root),
        database_connected=db_ok,
        hardware=HardwareSummary(**hw.to_dict()),
    )
