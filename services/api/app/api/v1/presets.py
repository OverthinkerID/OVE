from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from typing import Any

from database.schemas.models import DirectionProfile, Project, VoicePreset
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.deps import get_db_session
from app.core.errors import ConflictError, NotFoundError
from app.schemas.common import (
    DirectionPlanResponse,
    DirectionProfileCreateRequest,
    DirectionProfileSchema,
    DirectionProfileUpdateRequest,
    DirectionTimelineUpdateRequest,
    DirectionTimelineValidateRequest,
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
resolve_timeline_plan = _DIRECTOR.resolve_timeline_plan
DELIVERY_STYLES = _DIRECTOR.DELIVERY_STYLES
EMOTION_DESCRIPTORS = _DIRECTOR.EMOTION_DESCRIPTORS
MODEL_DIRECTION_CAPABILITIES = _DIRECTOR.MODEL_DIRECTION_CAPABILITIES

presets_router = APIRouter(prefix="/presets", tags=["presets"])
direction_router = APIRouter(prefix="/direction", tags=["direction"])


def _serialize_direction_profile(p: DirectionProfile) -> DirectionProfileSchema:
    return DirectionProfileSchema(
        id=p.id,
        project_id=p.project_id,
        name=p.name,
        style=p.style,
        emotion=p.emotion,
        speaking_rate=p.speaking_rate,
        intensity=p.intensity,
        pause_ms=p.pause_ms,
        emphasis=p.emphasis,
        timeline_cues=list(p.timeline_cues or []),
        schema_version=p.schema_version,
        created_at=p.created_at,
        updated_at=p.updated_at,
    )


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


@direction_router.get("/capabilities")
def get_direction_capabilities() -> dict[str, Any]:
    return {
        "styles": list(DELIVERY_STYLES.keys()),
        "emotions": list(EMOTION_DESCRIPTORS.keys()),
        "models": MODEL_DIRECTION_CAPABILITIES,
    }


@direction_router.post("/validate", response_model=DirectionPlanResponse)
def validate_direction(payload: DirectionValidateRequest) -> DirectionPlanResponse:
    plan = resolve_direction_plan(payload.model_slug, payload.settings.model_dump())
    return DirectionPlanResponse(**plan.to_dict())


@direction_router.get("/profiles", response_model=list[DirectionProfileSchema])
def list_direction_profiles(
    project_id: str | None = Query(default=None),
    db: Session = Depends(get_db_session),
) -> list[DirectionProfileSchema]:
    stmt = select(DirectionProfile)
    if project_id:
        stmt = stmt.where(DirectionProfile.project_id == project_id)
    rows = db.execute(stmt.order_by(DirectionProfile.created_at.desc())).scalars().all()
    return [_serialize_direction_profile(r) for r in rows]


@direction_router.post("/profiles", response_model=DirectionProfileSchema, status_code=201)
def create_direction_profile(
    payload: DirectionProfileCreateRequest,
    db: Session = Depends(get_db_session),
) -> DirectionProfileSchema:
    if payload.project_id:
        proj = db.execute(
            select(Project).where(Project.id == payload.project_id)
        ).scalar_one_or_none()
        if proj is None:
            raise NotFoundError("Project", payload.project_id)

    profile = DirectionProfile(
        project_id=payload.project_id,
        name=payload.name.strip(),
        style=payload.style,
        emotion=payload.emotion,
        speaking_rate=payload.speaking_rate,
        intensity=payload.intensity,
        pause_ms=payload.pause_ms,
        emphasis=payload.emphasis,
        timeline_cues=list(payload.timeline_cues),
        schema_version="1.0.0",
    )
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return _serialize_direction_profile(profile)


@direction_router.patch("/profiles/{profile_id}", response_model=DirectionProfileSchema)
def update_direction_profile(
    profile_id: str,
    payload: DirectionProfileUpdateRequest,
    db: Session = Depends(get_db_session),
) -> DirectionProfileSchema:
    profile = db.execute(
        select(DirectionProfile).where(DirectionProfile.id == profile_id)
    ).scalar_one_or_none()
    if profile is None:
        raise NotFoundError("DirectionProfile", profile_id)

    if payload.name is not None:
        profile.name = payload.name.strip()
    if payload.style is not None:
        profile.style = payload.style
    if payload.emotion is not None:
        profile.emotion = payload.emotion
    if payload.speaking_rate is not None:
        profile.speaking_rate = payload.speaking_rate
    if payload.intensity is not None:
        profile.intensity = payload.intensity
    if payload.pause_ms is not None:
        profile.pause_ms = payload.pause_ms
    if payload.emphasis is not None:
        profile.emphasis = payload.emphasis
    if payload.timeline_cues is not None:
        profile.timeline_cues = list(payload.timeline_cues)

    db.commit()
    db.refresh(profile)
    return _serialize_direction_profile(profile)


@direction_router.delete("/profiles/{profile_id}", status_code=204)
def delete_direction_profile(profile_id: str, db: Session = Depends(get_db_session)) -> None:
    profile = db.execute(
        select(DirectionProfile).where(DirectionProfile.id == profile_id)
    ).scalar_one_or_none()
    if profile is None:
        raise NotFoundError("DirectionProfile", profile_id)
    db.delete(profile)
    db.commit()


@direction_router.post("/timeline/validate")
def validate_direction_timeline(payload: DirectionTimelineValidateRequest) -> dict[str, Any]:
    return dict(
        resolve_timeline_plan(
            payload.model_slug,
            payload.base_settings.model_dump(),
            [c.model_dump() for c in payload.timeline_cues],
        )
    )


@direction_router.put("/profiles/{profile_id}/timeline", response_model=DirectionProfileSchema)
def update_direction_profile_timeline(
    profile_id: str,
    payload: DirectionTimelineUpdateRequest,
    db: Session = Depends(get_db_session),
) -> DirectionProfileSchema:
    profile = db.execute(
        select(DirectionProfile).where(DirectionProfile.id == profile_id)
    ).scalar_one_or_none()
    if profile is None:
        raise NotFoundError("DirectionProfile", profile_id)

    sorted_cues = sorted(
        [c.model_dump() for c in payload.timeline_cues],
        key=lambda c: (
            int(c["segment_index"]) if c.get("segment_index") is not None else 0,
            int(c.get("at_ms", 0)),
        ),
    )
    profile.timeline_cues = sorted_cues
    db.commit()
    db.refresh(profile)
    return _serialize_direction_profile(profile)
