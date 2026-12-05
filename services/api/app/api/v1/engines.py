from __future__ import annotations

from database.schemas.models import ModelInstallation, ModelRecord
from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.deps import get_db_session
from app.core.errors import ConflictError, NotFoundError, NotImplementedPhaseError, OVEError
from app.core.hardware import detect_hardware
from app.schemas.common import EngineInfoResponse, EngineLoadRequest

router = APIRouter(prefix="/engines", tags=["engines"])


def _find_model(db: Session, engine_id: str) -> ModelRecord:
    model = db.execute(
        select(ModelRecord).where((ModelRecord.id == engine_id) | (ModelRecord.slug == engine_id))
    ).scalar_one_or_none()
    if model is None:
        raise NotFoundError("Engine", engine_id)
    return model


@router.get("", response_model=list[EngineInfoResponse])
def list_engines(
    request: Request,
    db: Session = Depends(get_db_session),
) -> list[EngineInfoResponse]:
    registry = request.app.state.model_registry
    storage_paths = request.app.state.storage_paths
    hw = detect_hardware(storage_paths.root)

    models = db.execute(select(ModelRecord).order_by(ModelRecord.name.asc())).scalars().all()
    results: list[EngineInfoResponse] = []
    for model in models:
        latest_install = (
            db.execute(
                select(ModelInstallation)
                .where(ModelInstallation.model_id == model.id)
                .order_by(ModelInstallation.updated_at.desc())
            )
            .scalars()
            .first()
        )

        state = registry.get_state(model.slug)
        warnings = list(state.warnings)
        if registry.has_adapter(model.slug) and not warnings:
            compat = registry.check_compatibility(
                model.slug, device="auto", total_ram_bytes=hw.total_ram_bytes
            )
            warnings = list(compat.get("warnings", []))

        install_status = latest_install.status if latest_install else "not_installed"
        error_msg = state.last_error or (latest_install.error_message if latest_install else None)

        capabilities = dict(model.capabilities or {})
        if registry.has_adapter(model.slug):
            capabilities = {**capabilities, **registry.get_adapter(model.slug).get_capabilities()}

        results.append(
            EngineInfoResponse(
                id=model.id,
                slug=model.slug,
                name=model.name,
                adapter_type=model.adapter_type,
                version=model.version,
                license_name=model.license_name,
                supported_languages=list(model.supported_languages or []),
                capabilities=capabilities,
                hardware_requirements=dict(model.hardware_requirements or {}),
                installation_status=install_status,
                runtime_status=state.runtime_status,
                active_device=state.active_device,
                compatibility_warnings=warnings,
                error_message=error_msg,
            )
        )
    return results


@router.post("/{engine_id}/install", status_code=202)
def install_engine(
    engine_id: str,
    request: Request,
    db: Session = Depends(get_db_session),
) -> dict:
    model = _find_model(db, engine_id)
    registry = request.app.state.model_registry
    manager = request.app.state.inference_manager

    if not registry.has_adapter(model.slug):
        raise NotImplementedPhaseError(
            f"Model downloader/adapter for '{model.name}'", "Phase 02+ (Pluggable Models)"
        )

    verification = registry.downloader.verify_installation(model.slug)
    if verification.valid:
        return {
            "status": "installed",
            "slug": model.slug,
            "message": f"{model.name} is already installed and verified.",
        }

    manager.submit_install(model.id, model.slug)
    return {
        "status": "downloading",
        "slug": model.slug,
        "message": f"Started background download and verification for {model.name}.",
    }


@router.post("/{engine_id}/load")
def load_engine(
    engine_id: str,
    payload: EngineLoadRequest,
    request: Request,
    db: Session = Depends(get_db_session),
) -> dict:
    model = _find_model(db, engine_id)
    registry = request.app.state.model_registry
    storage_paths = request.app.state.storage_paths

    if not registry.has_adapter(model.slug):
        raise NotImplementedPhaseError(
            f"Runtime adapter for '{model.name}'", "Phase 02+ (Pluggable Models)"
        )

    hw = detect_hardware(storage_paths.root)
    try:
        state = registry.load_model(
            model.slug,
            device=payload.device,
            total_ram_bytes=hw.total_ram_bytes,
        )
        return {
            "slug": model.slug,
            "runtime_status": state.runtime_status,
            "active_device": state.active_device,
            "warnings": state.warnings,
        }
    except FileNotFoundError as exc:
        raise ConflictError(str(exc), {"slug": model.slug}) from exc
    except Exception as exc:
        raise OVEError(
            code="MODEL_LOAD_FAILED",
            message=f"Failed to load '{model.name}': {exc}",
            status_code=500,
            details={"slug": model.slug},
        ) from exc


@router.post("/{engine_id}/unload")
def unload_engine(
    engine_id: str,
    request: Request,
    db: Session = Depends(get_db_session),
) -> dict:
    model = _find_model(db, engine_id)
    registry = request.app.state.model_registry

    if not registry.has_adapter(model.slug):
        raise NotImplementedPhaseError(
            f"Runtime adapter for '{model.name}'", "Phase 02+ (Pluggable Models)"
        )

    state = registry.unload_model(model.slug)
    return {
        "slug": model.slug,
        "runtime_status": state.runtime_status,
    }
