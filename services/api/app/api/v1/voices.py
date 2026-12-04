from __future__ import annotations

from database.schemas.models import VoiceProfile, Workspace
from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.deps import get_db_session
from app.core.errors import NotFoundError, NotImplementedPhaseError
from app.schemas.common import VoiceCreateRequest, VoiceProfileResponse

router = APIRouter(prefix="/voices", tags=["voices"])


@router.get("", response_model=list[VoiceProfileResponse])
def list_voices(db: Session = Depends(get_db_session)) -> list[VoiceProfileResponse]:
    profiles = (
        db.execute(
            select(VoiceProfile)
            .where(VoiceProfile.is_archived.is_(False))
            .order_by(VoiceProfile.created_at.desc())
        )
        .scalars()
        .all()
    )
    return [
        VoiceProfileResponse(
            id=p.id,
            workspace_id=p.workspace_id,
            name=p.name,
            description=p.description,
            language=p.language,
            category=p.category,
            model_slug=p.model_slug,
            compatibility_metadata=dict(p.compatibility_metadata or {}),
            is_archived=p.is_archived,
            created_at=p.created_at,
            updated_at=p.updated_at,
        )
        for p in profiles
    ]


@router.post("", response_model=VoiceProfileResponse, status_code=201)
def create_voice(
    payload: VoiceCreateRequest,
    db: Session = Depends(get_db_session),
) -> VoiceProfileResponse:
    workspace = db.execute(select(Workspace).where(Workspace.is_default.is_(True))).scalar_one()
    profile = VoiceProfile(
        workspace_id=workspace.id,
        name=payload.name,
        description=payload.description,
        language=payload.language,
        category=payload.category,
        model_slug=payload.model_slug,
        compatibility_metadata={"requires_reference_audio": True, "phase": "phase_01_metadata"},
    )
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return VoiceProfileResponse(
        id=profile.id,
        workspace_id=profile.workspace_id,
        name=profile.name,
        description=profile.description,
        language=profile.language,
        category=profile.category,
        model_slug=profile.model_slug,
        compatibility_metadata=dict(profile.compatibility_metadata or {}),
        is_archived=profile.is_archived,
        created_at=profile.created_at,
        updated_at=profile.updated_at,
    )


@router.get("/{voice_id}", response_model=VoiceProfileResponse)
def get_voice(voice_id: str, db: Session = Depends(get_db_session)) -> VoiceProfileResponse:
    profile = db.execute(
        select(VoiceProfile).where(VoiceProfile.id == voice_id)
    ).scalar_one_or_none()
    if profile is None:
        raise NotFoundError("VoiceProfile", voice_id)
    return VoiceProfileResponse(
        id=profile.id,
        workspace_id=profile.workspace_id,
        name=profile.name,
        description=profile.description,
        language=profile.language,
        category=profile.category,
        model_slug=profile.model_slug,
        compatibility_metadata=dict(profile.compatibility_metadata or {}),
        is_archived=profile.is_archived,
        created_at=profile.created_at,
        updated_at=profile.updated_at,
    )


@router.delete("/{voice_id}", status_code=204)
def delete_voice(voice_id: str, db: Session = Depends(get_db_session)) -> None:
    profile = db.execute(
        select(VoiceProfile).where(VoiceProfile.id == voice_id)
    ).scalar_one_or_none()
    if profile is None:
        raise NotFoundError("VoiceProfile", voice_id)
    db.delete(profile)
    db.commit()


@router.post("/analyze")
def analyze_voice_reference(_request: Request) -> dict:
    raise NotImplementedPhaseError("Audio reference analysis", "Phase 03 (Voice Cloning Core)")


@router.post("/{voice_id}/preview")
def preview_voice(voice_id: str, db: Session = Depends(get_db_session)) -> dict:
    profile = db.execute(
        select(VoiceProfile).where(VoiceProfile.id == voice_id)
    ).scalar_one_or_none()
    if profile is None:
        raise NotFoundError("VoiceProfile", voice_id)
    raise NotImplementedPhaseError(
        "Cloned voice preview synthesis", "Phase 03 (Voice Cloning Core)"
    )
