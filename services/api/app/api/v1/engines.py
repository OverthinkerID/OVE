from __future__ import annotations

from database.schemas.models import ModelInstallation, ModelRecord
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.deps import get_db_session
from app.core.errors import NotFoundError, NotImplementedPhaseError
from app.schemas.common import EngineInfoResponse

router = APIRouter(prefix="/engines", tags=["engines"])


@router.get("", response_model=list[EngineInfoResponse])
def list_engines(db: Session = Depends(get_db_session)) -> list[EngineInfoResponse]:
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
        results.append(
            EngineInfoResponse(
                id=model.id,
                slug=model.slug,
                name=model.name,
                adapter_type=model.adapter_type,
                version=model.version,
                license_name=model.license_name,
                supported_languages=list(model.supported_languages or []),
                capabilities=dict(model.capabilities or {}),
                hardware_requirements=dict(model.hardware_requirements or {}),
                installation_status=latest_install.status if latest_install else "not_installed",
            )
        )
    return results


@router.post("/{engine_id}/install")
def install_engine(engine_id: str, db: Session = Depends(get_db_session)) -> dict:
    model = db.execute(
        select(ModelRecord).where((ModelRecord.id == engine_id) | (ModelRecord.slug == engine_id))
    ).scalar_one_or_none()
    if model is None:
        raise NotFoundError("Engine", engine_id)
    raise NotImplementedPhaseError(
        f"Model installation for '{model.name}'", "Phase 02 (Model Runtime)"
    )
