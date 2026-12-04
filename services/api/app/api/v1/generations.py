from __future__ import annotations

from pathlib import Path

from database.schemas.models import AudioAsset, GenerationJob, PronunciationRule
from fastapi import APIRouter, Depends, Request
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.deps import get_db_session
from app.core.errors import ConflictError, NotFoundError, NotImplementedPhaseError
from app.schemas.common import (
    AudioMergeRequest,
    GenerationCreateRequest,
    JobStatusResponse,
    PronunciationRuleCreateRequest,
    PronunciationRuleResponse,
)

generations_router = APIRouter(tags=["generations"])
audio_router = APIRouter(prefix="/audio", tags=["audio"])
pronunciation_router = APIRouter(prefix="/pronunciation", tags=["pronunciation"])


@generations_router.post("/generations", response_model=JobStatusResponse, status_code=202)
def create_generation(
    payload: GenerationCreateRequest,
    request: Request,
) -> JobStatusResponse:
    manager = request.app.state.inference_manager
    try:
        job = manager.submit_generation(
            model_slug=payload.model_slug,
            text=payload.text,
            project_id=payload.project_id,
            voice_profile_id=payload.voice_profile_id,
            voice_design_prompt=payload.voice_design_prompt,
            direction_settings=(
                payload.direction_settings.model_dump() if payload.direction_settings else None
            ),
            cfg_value=payload.cfg_value,
            inference_timesteps=payload.inference_timesteps,
            seed=payload.seed,
            normalize_indonesian=payload.normalize_indonesian,
        )
    except RuntimeError as exc:
        raise ConflictError(str(exc), {"model_slug": payload.model_slug}) from exc

    return JobStatusResponse(
        id=job.id,
        project_id=job.project_id,
        voice_profile_id=job.voice_profile_id,
        model_slug=job.model_slug,
        execution_route=job.execution_route,
        status=job.status,
        progress_percent=job.progress_percent,
        audio_asset_id=None,
        error_message=job.error_message,
        created_at=job.created_at,
    )


@generations_router.get("/jobs/{job_id}", response_model=JobStatusResponse)
def get_job(job_id: str, db: Session = Depends(get_db_session)) -> JobStatusResponse:
    job = db.execute(select(GenerationJob).where(GenerationJob.id == job_id)).scalar_one_or_none()
    if job is None:
        raise NotFoundError("GenerationJob", job_id)
    asset = (
        db.execute(select(AudioAsset).where(AudioAsset.generation_job_id == job.id))
        .scalars()
        .first()
    )
    return JobStatusResponse(
        id=job.id,
        project_id=job.project_id,
        voice_profile_id=job.voice_profile_id,
        model_slug=job.model_slug,
        execution_route=job.execution_route,
        status=job.status,
        progress_percent=job.progress_percent,
        audio_asset_id=asset.id if asset else None,
        error_message=job.error_message,
        created_at=job.created_at,
    )


@generations_router.post("/jobs/{job_id}/cancel")
def cancel_job(job_id: str, db: Session = Depends(get_db_session)) -> dict:
    job = db.execute(select(GenerationJob).where(GenerationJob.id == job_id)).scalar_one_or_none()
    if job is None:
        raise NotFoundError("GenerationJob", job_id)
    raise NotImplementedPhaseError("Background job cancellation", "Phase 07 / Phase 09")


@audio_router.get("/{audio_id}")
def get_audio_asset(audio_id: str, db: Session = Depends(get_db_session)) -> dict:
    asset = db.execute(select(AudioAsset).where(AudioAsset.id == audio_id)).scalar_one_or_none()
    if asset is None:
        raise NotFoundError("AudioAsset", audio_id)
    return {
        "id": asset.id,
        "project_id": asset.project_id,
        "asset_type": asset.asset_type,
        "audio_format": asset.audio_format,
        "sample_rate": asset.sample_rate,
        "channels": asset.channels,
        "duration_seconds": asset.duration_seconds,
        "size_bytes": asset.size_bytes,
        "file_url": f"/api/v1/audio/{asset.id}/file",
    }


@audio_router.get("/{audio_id}/file")
def stream_audio_file(audio_id: str, db: Session = Depends(get_db_session)) -> FileResponse:
    asset = db.execute(select(AudioAsset).where(AudioAsset.id == audio_id)).scalar_one_or_none()
    if asset is None:
        raise NotFoundError("AudioAsset", audio_id)
    path = Path(asset.storage_path)
    if not path.exists():
        raise NotFoundError("AudioFile", audio_id)
    media_type = "audio/wav" if asset.audio_format == "wav" else "application/octet-stream"
    return FileResponse(path=str(path), media_type=media_type, filename=path.name)


@audio_router.post("/merge")
def merge_audio(_payload: AudioMergeRequest) -> dict:
    raise NotImplementedPhaseError(
        "Audio merging and production", "Phase 08 (Audio Production Studio)"
    )


@pronunciation_router.get("", response_model=list[PronunciationRuleResponse])
def list_pronunciation_rules(
    db: Session = Depends(get_db_session),
) -> list[PronunciationRuleResponse]:
    rules = (
        db.execute(select(PronunciationRule).order_by(PronunciationRule.pattern.asc()))
        .scalars()
        .all()
    )
    return [
        PronunciationRuleResponse(
            id=r.id,
            pattern=r.pattern,
            replacement=r.replacement,
            rule_type=r.rule_type,
            language=r.language,
            is_enabled=r.is_enabled,
            notes=r.notes,
            created_at=r.created_at,
            updated_at=r.updated_at,
        )
        for r in rules
    ]


@pronunciation_router.post("", response_model=PronunciationRuleResponse, status_code=201)
def create_pronunciation_rule(
    payload: PronunciationRuleCreateRequest,
    db: Session = Depends(get_db_session),
) -> PronunciationRuleResponse:
    existing = db.execute(
        select(PronunciationRule).where(
            PronunciationRule.pattern == payload.pattern,
            PronunciationRule.language == payload.language,
        )
    ).scalar_one_or_none()
    if existing is not None:
        existing.replacement = payload.replacement
        existing.rule_type = payload.rule_type
        existing.is_enabled = payload.is_enabled
        existing.notes = payload.notes
        db.commit()
        db.refresh(existing)
        rule = existing
    else:
        rule = PronunciationRule(
            pattern=payload.pattern,
            replacement=payload.replacement,
            rule_type=payload.rule_type,
            language=payload.language,
            is_enabled=payload.is_enabled,
            notes=payload.notes,
        )
        db.add(rule)
        db.commit()
        db.refresh(rule)

    return PronunciationRuleResponse(
        id=rule.id,
        pattern=rule.pattern,
        replacement=rule.replacement,
        rule_type=rule.rule_type,
        language=rule.language,
        is_enabled=rule.is_enabled,
        notes=rule.notes,
        created_at=rule.created_at,
        updated_at=rule.updated_at,
    )


@pronunciation_router.delete("/{rule_id}", status_code=204)
def delete_pronunciation_rule(rule_id: str, db: Session = Depends(get_db_session)) -> None:
    rule = db.execute(
        select(PronunciationRule).where(PronunciationRule.id == rule_id)
    ).scalar_one_or_none()
    if rule is None:
        raise NotFoundError("PronunciationRule", rule_id)
    db.delete(rule)
    db.commit()
