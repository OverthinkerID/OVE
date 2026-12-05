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
from app.schemas.common import (
    AuditLogEntryResponse,
    HardwareSummary,
    QualityEvaluationRequest,
    SystemStatusResponse,
)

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


@router.post("/evaluate-quality")
def evaluate_system_quality_endpoint(
    payload: QualityEvaluationRequest,
    request: Request,
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    import importlib.util
    import sys

    from database.schemas.models import AudioAsset, VoiceReference
    from fastapi import HTTPException

    evaluator_path = (
        Path(__file__).resolve().parents[5] / "engines" / "quality-evaluation" / "evaluator.py"
    )
    if "ove_quality_evaluator" not in sys.modules:
        spec = importlib.util.spec_from_file_location("ove_quality_evaluator", evaluator_path)
        assert spec is not None and spec.loader is not None
        mod = importlib.util.module_from_spec(spec)
        sys.modules["ove_quality_evaluator"] = mod
        spec.loader.exec_module(mod)
    evaluator = sys.modules["ove_quality_evaluator"]

    audio_path: Path | None = None
    if payload.audio_asset_id:
        asset = db.execute(
            select(AudioAsset).where(AudioAsset.id == payload.audio_asset_id)
        ).scalar_one_or_none()
        if asset is None:
            raise HTTPException(
                status_code=404,
                detail={"code": "ASSET_NOT_FOUND", "message": "Audio asset not found."},
            )
        audio_path = Path(asset.storage_path)

    reference_path: Path | None = None
    if payload.reference_voice_id:
        ref = (
            db.execute(
                select(VoiceReference)
                .where(VoiceReference.voice_profile_id == payload.reference_voice_id)
                .order_by(VoiceReference.is_primary.desc(), VoiceReference.created_at.desc())
            )
            .scalars()
            .first()
        )
        if ref is None:
            raise HTTPException(
                status_code=404,
                detail={"code": "VOICE_REF_NOT_FOUND", "message": "Voice reference not found."},
            )
        reference_path = Path(ref.storage_path)

    jobs = db.execute(select(GenerationJob)).scalars().all()
    route_counts: dict[str, int] = {}
    for j in jobs:
        key = str(j.execution_route or "local")
        route_counts[key] = route_counts.get(key, 0) + 1

    runtime_metrics = {
        "local_only": request.app.state.inference_manager.hybrid_config.local_only,
        "total_jobs": len(jobs),
        "completed_jobs": sum(1 for j in jobs if j.status == "completed"),
        "route_counts": route_counts,
    }
    return dict(
        evaluator.evaluate_system_quality(
            audio_path=audio_path,
            reference_path=reference_path,
            include_nlp_eval=payload.include_nlp_eval,
            runtime_metrics=runtime_metrics,
        )
    )


@router.get("/release-readiness")
def get_release_readiness(
    request: Request,
    db: Session = Depends(get_db_session),
) -> dict[str, Any]:
    from database.schemas.models import AudioAsset, ModelRecord, Project, VoiceProfile

    settings = request.app.state.settings
    sp = request.app.state.storage_paths
    hybrid_cfg = request.app.state.inference_manager.hybrid_config
    registry = request.app.state.model_registry

    db_ok = False
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False

    storage_ok = all(
        p.exists() and p.is_dir()
        for p in (sp.root, sp.database, sp.models, sp.voices, sp.projects, sp.exports)
    )
    registered_models = [m.slug for m in db.execute(select(ModelRecord)).scalars().all()]
    loaded_models = [
        slug
        for slug, st in registry._states.items()  # noqa: SLF001
        if st.runtime_status == "loaded"
    ]
    cloud_tls_ok = (not hybrid_cfg.cloud_endpoint) or hybrid_cfg.cloud_endpoint.startswith(
        "https://"
    )

    checks = {
        "database_connected": db_ok,
        "storage_layout_ready": storage_ok,
        "cloud_tls_valid": cloud_tls_ok,
        "models_registered": len(registered_models) > 0,
    }
    return {
        "version": settings.app_version,
        "ready": all(checks.values()),
        "checks": checks,
        "privacy": {
            "local_only": hybrid_cfg.local_only,
            "allow_cloud_upload": hybrid_cfg.allow_cloud_upload,
            "has_cloud_token": bool(hybrid_cfg.cloud_auth_token),
        },
        "models": {
            "registered": registered_models,
            "loaded": loaded_models,
        },
        "counts": {
            "projects": len(db.execute(select(Project)).scalars().all()),
            "voices": len(db.execute(select(VoiceProfile)).scalars().all()),
            "audio_assets": len(db.execute(select(AudioAsset)).scalars().all()),
            "audit_logs": len(db.execute(select(AuditLog)).scalars().all()),
        },
    }
