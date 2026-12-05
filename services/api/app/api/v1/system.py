from __future__ import annotations

import zipfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from database.schemas.models import AuditLog, GenerationJob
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
        phase="Phase 12 - Testing, QA & Release",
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


@router.get("/telemetry")
def get_telemetry(request: Request, db: Session = Depends(get_db_session)) -> dict[str, Any]:
    storage_paths = request.app.state.storage_paths
    hw = detect_hardware(storage_paths.root).to_dict()
    recent_jobs = (
        db.execute(
            select(GenerationJob)
            .where(GenerationJob.status == "completed")
            .order_by(GenerationJob.completed_at.desc())
            .limit(10)
        )
        .scalars()
        .all()
    )
    return {
        "hardware": hw,
        "completed_jobs_sampled": len(recent_jobs),
        "recent_routes": [j.execution_route for j in recent_jobs],
    }


@router.post("/backup", status_code=201)
def create_workspace_backup(
    request: Request,
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    storage_paths = request.app.state.storage_paths
    backups_dir: Path = storage_paths.backups
    backups_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
    archive_path = backups_dir / f"ove_backup_{stamp}.zip"

    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        db_file = storage_paths.database / "ove.db"
        if db_file.exists():
            zf.write(db_file, arcname="database/ove.db")
        for sub in (storage_paths.voices, storage_paths.projects):
            if sub.exists():
                for item in sub.rglob("*"):
                    if item.is_file():
                        zf.write(item, arcname=str(item.relative_to(storage_paths.root)))

    db.add(
        AuditLog(
            action="workspace.backup_created",
            resource_type="backup",
            resource_id=archive_path.name,
            details={"size_bytes": archive_path.stat().st_size},
        )
    )
    db.commit()

    return {
        "filename": archive_path.name,
        "path": str(archive_path),
        "size_bytes": archive_path.stat().st_size,
    }


@router.get("/backups")
def list_workspace_backups(request: Request) -> list[dict[str, Any]]:
    backups_dir: Path = request.app.state.storage_paths.backups
    if not backups_dir.exists():
        return []
    files = sorted(backups_dir.glob("ove_backup_*.zip"), reverse=True)
    return [{"filename": f.name, "size_bytes": f.stat().st_size} for f in files]


def _dir_size_bytes(path: Path) -> int:
    if not path.exists():
        return 0
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file())


@router.get("/storage")
def get_storage_usage(request: Request) -> dict[str, int]:
    sp = request.app.state.storage_paths
    return {
        "models_bytes": _dir_size_bytes(sp.models),
        "cache_bytes": _dir_size_bytes(sp.cache),
        "voices_bytes": _dir_size_bytes(sp.voices),
        "projects_bytes": _dir_size_bytes(sp.projects),
        "backups_bytes": _dir_size_bytes(sp.backups),
        "database_bytes": _dir_size_bytes(sp.database),
    }


@router.delete("/cache")
def clear_workspace_cache(
    request: Request, db: Session = Depends(get_db_session)
) -> dict[str, int]:
    cache_dir: Path = request.app.state.storage_paths.cache
    removed_files = 0
    reclaimed_bytes = 0
    if cache_dir.exists():
        for item in list(cache_dir.iterdir()):
            if item.is_file():
                reclaimed_bytes += item.stat().st_size
                item.unlink(missing_ok=True)
                removed_files += 1
    db.add(
        AuditLog(
            action="workspace.cache_cleared",
            resource_type="cache",
            details={"removed_files": removed_files, "reclaimed_bytes": reclaimed_bytes},
        )
    )
    db.commit()
    return {"removed_files": removed_files, "reclaimed_bytes": reclaimed_bytes}


@router.get("/diagnostics")
def get_system_diagnostics(
    request: Request,
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    from database.schemas.models import ModelRecord, Project, VoiceProfile

    settings = request.app.state.settings
    sp = request.app.state.storage_paths
    hw = detect_hardware(sp.root).to_dict()
    models_count = len(db.execute(select(ModelRecord)).scalars().all())
    voices_count = len(db.execute(select(VoiceProfile)).scalars().all())
    projects_count = len(db.execute(select(Project)).scalars().all())
    jobs_count = len(db.execute(select(GenerationJob)).scalars().all())
    return {
        "generated_at": datetime.now(UTC).isoformat(),
        "app_name": settings.app_name,
        "version": settings.app_version,
        "environment": settings.env,
        "local_only": settings.local_only,
        "hardware": hw,
        "storage": get_storage_usage(request),
        "counts": {
            "models": models_count,
            "voices": voices_count,
            "projects": projects_count,
            "jobs": jobs_count,
        },
    }
