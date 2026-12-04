from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

from database.schemas.models import VoicePreset
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.deps import get_db_session
from app.core.errors import ConflictError, NotFoundError
from app.schemas.common import (
    DirectionPlanResponse,
    DirectionValidateRequest,
    VoicePresetCreateRequest,
    VoicePresetResponse,
)

_DIRECTOR_PATH = Path(__file__).resolve().parents[5] / "engines" / "voice-direction" / "director.py"
_SPEC = importlib.util.spec_from_file_location("ove_voice_director", _DIRECTOR_PATH)
assert _SPEC is not None and _SPEC.loader is not None
_DIRECTOR = importlib.util.module_from_spec(_SPEC)
sys.modules["ove_voice_director"] = _DIRECTOR
_SPEC.loader.exec_module(_DIRECTOR)

resolve_direction_plan = _DIRECTOR.resolve_direction_plan

presets_router = APIRouter(prefix="/presets", tags=["presets"])
direction_router = APIRouter(prefix="/direction", tags=["direction"])


@presets_router.get("", response_model=list[VoicePresetResponse])
def list_presets(db: Session = Depends(get_db_session)) -> list[VoicePresetResponse]:
    rows = (
        db.execute(
            select(VoicePreset).order_by(VoicePreset.is_system.desc(), VoicePreset.name.asc())
        )
        .scalars()
        .all()
    )
    return [
        VoicePresetResponse(
            id=r.id,
            name=r.name,
            style=r.style,
            parameters=dict(r.parameters or {}),
            is_system=r.is_system,
            created_at=r.created_at,
        )
        for r in rows
    ]


@presets_router.post("", response_model=VoicePresetResponse, status_code=201)
def create_preset(
    payload: VoicePresetCreateRequest,
    db: Session = Depends(get_db_session),
) -> VoicePresetResponse:
    existing = db.execute(
        select(VoicePreset).where(VoicePreset.name == payload.name.strip())
    ).scalar_one_or_none()
    if existing is not None:
        raise ConflictError(f"Preset '{payload.name}' already exists.")

    preset = VoicePreset(
        name=payload.name.strip(),
        style=payload.style,
        parameters=payload.parameters.model_dump(),
        is_system=False,
    )
    db.add(preset)
    db.commit()
    db.refresh(preset)
    return VoicePresetResponse(
        id=preset.id,
        name=preset.name,
        style=preset.style,
        parameters=dict(preset.parameters or {}),
        is_system=preset.is_system,
        created_at=preset.created_at,
    )


@presets_router.delete("/{preset_id}", status_code=204)
def delete_preset(preset_id: str, db: Session = Depends(get_db_session)) -> None:
    preset = db.execute(select(VoicePreset).where(VoicePreset.id == preset_id)).scalar_one_or_none()
    if preset is None:
        raise NotFoundError("VoicePreset", preset_id)
    if preset.is_system:
        raise ConflictError("System presets cannot be deleted.")
    db.delete(preset)
    db.commit()


@direction_router.post("/validate", response_model=DirectionPlanResponse)
def validate_direction(payload: DirectionValidateRequest) -> DirectionPlanResponse:
    plan = resolve_direction_plan(payload.model_slug, payload.settings.model_dump())
    return DirectionPlanResponse(**plan.to_dict())
