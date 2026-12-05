from __future__ import annotations

import importlib.util
import sys
import uuid
from pathlib import Path

from database.schemas.models import (
    AudioAsset,
    GenerationJob,
    Project,
    PronunciationRule,
    VoiceProfile,
)
from fastapi import APIRouter, Depends, File, Form, Query, Request, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.deps import get_db_session
from app.api.v1.voices import _ensure_voice_consent_authorized, _read_upload_chunked
from app.core.errors import ConflictError, NotFoundError, OVEError
from app.core.security import safe_resolve_within, sanitize_filename
from app.schemas.common import (
    AudioAssetResponse,
    AudioEditRequest,
    AudioMergeRequest,
    GenerationCreateRequest,
    JobStatusResponse,
    PronunciationRuleCreateRequest,
    PronunciationRuleResponse,
    PronunciationRuleUpdateRequest,
    PronunciationTestRequest,
)

_EDITOR_PATH = Path(__file__).resolve().parents[5] / "engines" / "audio-composer" / "editor.py"
if "ove_audio_editor" not in sys.modules:
    _ESPEC = importlib.util.spec_from_file_location("ove_audio_editor", _EDITOR_PATH)
    assert _ESPEC is not None and _ESPEC.loader is not None
    _EMOD = importlib.util.module_from_spec(_ESPEC)
    sys.modules["ove_audio_editor"] = _EMOD
    _ESPEC.loader.exec_module(_EMOD)
_EDITOR = sys.modules["ove_audio_editor"]

_MERGER_PATH = Path(__file__).resolve().parents[5] / "engines" / "audio-composer" / "merger.py"
if "ove_audio_merger" not in sys.modules:
    _MSPEC = importlib.util.spec_from_file_location("ove_audio_merger", _MERGER_PATH)
    assert _MSPEC is not None and _MSPEC.loader is not None
    _MMOD = importlib.util.module_from_spec(_MSPEC)
    sys.modules["ove_audio_merger"] = _MMOD
    _MSPEC.loader.exec_module(_MMOD)
_MERGER = sys.modules["ove_audio_merger"]

generations_router = APIRouter(tags=["generations"])
audio_router = APIRouter(prefix="/audio", tags=["audio"])
pronunciation_router = APIRouter(prefix="/pronunciation", tags=["pronunciation"])

_MEDIA_TYPES = {
    "wav": "audio/wav",
    "flac": "audio/flac",
    "mp3": "audio/mpeg",
}


def _serialize_asset(asset: AudioAsset) -> AudioAssetResponse:
    return AudioAssetResponse(
        id=asset.id,
        project_id=asset.project_id,
        generation_job_id=asset.generation_job_id,
        asset_type=asset.asset_type,
        audio_format=asset.audio_format,
        sample_rate=asset.sample_rate,
        channels=asset.channels,
        duration_seconds=asset.duration_seconds,
        size_bytes=asset.size_bytes,
        file_url=f"/api/v1/audio/{asset.id}/file",
        created_at=asset.created_at,
    )


@generations_router.post("/generations", response_model=JobStatusResponse, status_code=202)
def create_generation(
    payload: GenerationCreateRequest,
    request: Request,
    db: Session = Depends(get_db_session),
) -> JobStatusResponse:
    if payload.voice_profile_id:
        voice = db.execute(
            select(VoiceProfile).where(VoiceProfile.id == payload.voice_profile_id)
        ).scalar_one_or_none()
        if voice is None:
            raise NotFoundError("VoiceProfile", payload.voice_profile_id)
        _ensure_voice_consent_authorized(db, payload.voice_profile_id)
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
            profile_id=payload.profile_id,
            execution_route=payload.execution_route,
        )
    except PermissionError as exc:
        raise OVEError(
            code="PRIVACY_POLICY_BLOCKED",
            message=str(exc),
            status_code=403,
            details={"execution_route": payload.execution_route},
        ) from exc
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


@generations_router.get("/jobs", response_model=list[JobStatusResponse])
def list_jobs(
    limit: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db_session),
) -> list[JobStatusResponse]:
    jobs = (
        db.execute(select(GenerationJob).order_by(GenerationJob.created_at.desc()).limit(limit))
        .scalars()
        .all()
    )
    results: list[JobStatusResponse] = []
    for job in jobs:
        asset = (
            db.execute(select(AudioAsset).where(AudioAsset.generation_job_id == job.id))
            .scalars()
            .first()
        )
        results.append(
            JobStatusResponse(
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
        )
    return results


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


@generations_router.post("/jobs/{job_id}/cancel", response_model=JobStatusResponse)
def cancel_job(job_id: str, request: Request) -> JobStatusResponse:
    manager = request.app.state.inference_manager
    try:
        job = manager.cancel_job(job_id)
    except KeyError as exc:
        raise NotFoundError("GenerationJob", job_id) from exc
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


@generations_router.post("/jobs/{job_id}/retry", response_model=JobStatusResponse, status_code=202)
def retry_job(job_id: str, request: Request) -> JobStatusResponse:
    manager = request.app.state.inference_manager
    try:
        job = manager.retry_job(job_id)
    except KeyError as exc:
        raise NotFoundError("GenerationJob", job_id) from exc
    except RuntimeError as exc:
        raise ConflictError(str(exc), {"job_id": job_id}) from exc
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


@audio_router.get("", response_model=list[AudioAssetResponse])
def list_audio_assets(
    project_id: str | None = Query(default=None),
    db: Session = Depends(get_db_session),
) -> list[AudioAssetResponse]:
    stmt = select(AudioAsset)
    if project_id:
        stmt = stmt.where(AudioAsset.project_id == project_id)
    assets = db.execute(stmt.order_by(AudioAsset.created_at.desc())).scalars().all()
    return [_serialize_asset(a) for a in assets]


@audio_router.get("/{audio_id}", response_model=AudioAssetResponse)
def get_audio_asset(audio_id: str, db: Session = Depends(get_db_session)) -> AudioAssetResponse:
    asset = db.execute(select(AudioAsset).where(AudioAsset.id == audio_id)).scalar_one_or_none()
    if asset is None:
        raise NotFoundError("AudioAsset", audio_id)
    return _serialize_asset(asset)


@audio_router.get("/{audio_id}/file")
def stream_audio_file(
    audio_id: str,
    request: Request,
    db: Session = Depends(get_db_session),
) -> FileResponse:
    asset = db.execute(select(AudioAsset).where(AudioAsset.id == audio_id)).scalar_one_or_none()
    if asset is None:
        raise NotFoundError("AudioAsset", audio_id)
    path = safe_resolve_within(request.app.state.storage_paths.root, asset.storage_path)
    if not path.exists():
        raise NotFoundError("AudioFile", audio_id)
    media_type = _MEDIA_TYPES.get(asset.audio_format.lower(), "application/octet-stream")
    return FileResponse(path=str(path), media_type=media_type, filename=path.name)


@audio_router.delete("/{audio_id}", status_code=204)
def delete_audio_asset(
    audio_id: str,
    request: Request,
    db: Session = Depends(get_db_session),
) -> None:
    from database.schemas.models import AuditLog

    asset = db.execute(select(AudioAsset).where(AudioAsset.id == audio_id)).scalar_one_or_none()
    if asset is None:
        raise NotFoundError("AudioAsset", audio_id)

    storage_paths = request.app.state.storage_paths
    resolved = safe_resolve_within(storage_paths.root, asset.storage_path)
    if resolved.exists():
        resolved.unlink(missing_ok=True)
    prov_path = resolved.with_suffix(resolved.suffix + ".provenance.json")
    if prov_path.exists():
        prov_path.unlink(missing_ok=True)

    db.add(
        AuditLog(
            action="audio_asset.deleted",
            resource_type="audio_asset",
            resource_id=audio_id,
            details={"asset_type": asset.asset_type},
        )
    )
    db.delete(asset)
    db.commit()


@audio_router.post("/{audio_id}/edit", response_model=AudioAssetResponse, status_code=201)
def edit_and_export_audio(
    audio_id: str,
    payload: AudioEditRequest,
    request: Request,
    db: Session = Depends(get_db_session),
) -> AudioAssetResponse:
    source = db.execute(select(AudioAsset).where(AudioAsset.id == audio_id)).scalar_one_or_none()
    if source is None:
        raise NotFoundError("AudioAsset", audio_id)

    new_id = str(uuid.uuid4())
    ext = payload.output_format.lower().strip()
    storage_paths = request.app.state.storage_paths
    if source.project_id:
        target_dir = storage_paths.projects / source.project_id / "audio"
    else:
        target_dir = storage_paths.exports
    out_path = target_dir / f"edited_{new_id}.{ext}"

    resolved_source = safe_resolve_within(storage_paths.root, source.storage_path)
    try:
        meta = _EDITOR.process_and_export_audio(
            source_path=resolved_source,
            output_path=out_path,
            output_format=ext,
            trim_start_ms=payload.trim_start_ms,
            trim_end_ms=payload.trim_end_ms,
            gain_db=payload.gain_db,
            fade_in_ms=payload.fade_in_ms,
            fade_out_ms=payload.fade_out_ms,
            leading_silence_ms=payload.leading_silence_ms,
            trailing_silence_ms=payload.trailing_silence_ms,
            normalize_loudness=payload.normalize_loudness,
            target_lufs=payload.target_lufs,
            embed_provenance=payload.embed_provenance,
        )
    except ValueError as exc:
        raise OVEError(code="INVALID_EDIT_PARAMS", message=str(exc), status_code=422) from exc

    edited_asset = AudioAsset(
        id=new_id,
        project_id=source.project_id,
        generation_job_id=source.generation_job_id,
        asset_type="edited_export",
        storage_path=str(out_path),
        audio_format=str(meta["audio_format"]),
        sample_rate=int(meta["sample_rate"]),
        channels=1,
        duration_seconds=float(meta["duration_seconds"]),
        size_bytes=int(meta["size_bytes"]),
    )
    db.add(edited_asset)
    db.commit()
    db.refresh(edited_asset)
    return _serialize_asset(edited_asset)


@audio_router.post("/merge", response_model=AudioAssetResponse, status_code=201)
def merge_audio(
    payload: AudioMergeRequest,
    request: Request,
    db: Session = Depends(get_db_session),
) -> AudioAssetResponse:
    storage_paths = request.app.state.storage_paths
    if payload.project_id:
        proj = db.execute(
            select(Project).where(Project.id == payload.project_id)
        ).scalar_one_or_none()
        if proj is None:
            raise NotFoundError("Project", payload.project_id)
    input_paths: list[Path] = []
    for asset_id in payload.asset_ids:
        asset = db.execute(select(AudioAsset).where(AudioAsset.id == asset_id)).scalar_one_or_none()
        if asset is None:
            raise NotFoundError("AudioAsset", asset_id)
        p = safe_resolve_within(storage_paths.root, asset.storage_path)
        if not p.exists():
            raise NotFoundError("AudioFile", asset_id)
        input_paths.append(p)

    new_id = str(uuid.uuid4())
    ext = payload.output_format.lower().strip()
    if payload.project_id:
        target_dir = storage_paths.projects / payload.project_id / "audio"
    else:
        target_dir = storage_paths.exports

    temp_wav = storage_paths.cache / f"merge_{new_id}.wav"
    out_path = target_dir / f"merged_{new_id}.{ext}"

    try:
        _MERGER.merge_wav_files(
            input_paths, temp_wav, pause_ms=payload.pause_ms, target_sample_rate=48000
        )
        meta = _EDITOR.process_and_export_audio(
            source_path=temp_wav,
            output_path=out_path,
            output_format=ext,
        )
    except ValueError as exc:
        raise OVEError(code="INVALID_MERGE_PARAMS", message=str(exc), status_code=422) from exc
    finally:
        if temp_wav.exists():
            temp_wav.unlink(missing_ok=True)

    merged_asset = AudioAsset(
        id=new_id,
        project_id=payload.project_id,
        generation_job_id=None,
        asset_type="merged_export",
        storage_path=str(out_path),
        audio_format=str(meta["audio_format"]),
        sample_rate=int(meta["sample_rate"]),
        channels=1,
        duration_seconds=float(meta["duration_seconds"]),
        size_bytes=int(meta["size_bytes"]),
    )
    db.add(merged_asset)
    db.commit()
    db.refresh(merged_asset)
    return _serialize_asset(merged_asset)


@audio_router.post("/{audio_id}/mix-bgm", response_model=AudioAssetResponse, status_code=201)
async def mix_audio_with_bgm(
    audio_id: str,
    request: Request,
    bgm_file: UploadFile = File(...),
    bgm_gain_db: float = Form(default=-14.0),
    ducking_db: float = Form(default=-8.0),
    output_format: str = Form(default="wav"),
    db: Session = Depends(get_db_session),
) -> AudioAssetResponse:
    source = db.execute(select(AudioAsset).where(AudioAsset.id == audio_id)).scalar_one_or_none()
    if source is None:
        raise NotFoundError("AudioAsset", audio_id)

    storage_paths = request.app.state.storage_paths
    resolved_source = safe_resolve_within(storage_paths.root, source.storage_path)
    if not resolved_source.exists():
        raise NotFoundError("AudioFile", audio_id)

    filename = sanitize_filename(bgm_file.filename, fallback="bgm.wav")
    suffix = Path(filename).suffix.lower() or ".wav"
    raw_bgm = await _read_upload_chunked(
        bgm_file, request.app.state.settings.max_upload_bytes, filename
    )

    new_id = str(uuid.uuid4())
    ext = output_format.lower().strip()
    target_dir = (
        storage_paths.projects / source.project_id / "audio"
        if source.project_id
        else storage_paths.exports
    )
    temp_bgm = storage_paths.cache / f"bgm_{new_id}{suffix}"
    out_path = target_dir / f"bgm_mix_{new_id}.{ext}"

    try:
        temp_bgm.parent.mkdir(parents=True, exist_ok=True)
        temp_bgm.write_bytes(raw_bgm)
        meta = _EDITOR.mix_narration_with_bgm(
            narration_path=resolved_source,
            bgm_path=temp_bgm,
            output_path=out_path,
            bgm_gain_db=bgm_gain_db,
            ducking_db=ducking_db,
            output_format=ext,
        )
    except ValueError as exc:
        raise OVEError(code="INVALID_MIX_PARAMS", message=str(exc), status_code=422) from exc
    finally:
        if temp_bgm.exists():
            temp_bgm.unlink(missing_ok=True)

    mixed_asset = AudioAsset(
        id=new_id,
        project_id=source.project_id,
        generation_job_id=source.generation_job_id,
        asset_type="bgm_mix_export",
        storage_path=str(out_path),
        audio_format=str(meta["audio_format"]),
        sample_rate=int(meta["sample_rate"]),
        channels=1,
        duration_seconds=float(meta["duration_seconds"]),
        size_bytes=int(meta["size_bytes"]),
    )
    db.add(mixed_asset)
    db.commit()
    db.refresh(mixed_asset)
    return _serialize_asset(mixed_asset)


def _serialize_pronunciation_rule(r: PronunciationRule) -> PronunciationRuleResponse:
    return PronunciationRuleResponse(
        id=r.id,
        pattern=r.pattern,
        replacement=r.replacement,
        rule_type=r.rule_type,
        language=r.language,
        category=r.category,
        source=r.source,
        verification_status=r.verification_status,
        variants=list(r.variants or []),
        context_before=list(r.context_before or []),
        context_after=list(r.context_after or []),
        project_id=r.project_id,
        is_enabled=r.is_enabled,
        notes=r.notes,
        created_at=r.created_at,
        updated_at=r.updated_at,
    )


@pronunciation_router.get("", response_model=list[PronunciationRuleResponse])
def list_pronunciation_rules(
    q: str | None = Query(default=None),
    category: str | None = Query(default=None),
    project_id: str | None = Query(default=None),
    verification_status: str | None = Query(default=None),
    db: Session = Depends(get_db_session),
) -> list[PronunciationRuleResponse]:
    stmt = select(PronunciationRule)
    if category:
        stmt = stmt.where(PronunciationRule.category == category)
    if project_id:
        stmt = stmt.where(PronunciationRule.project_id == project_id)
    if verification_status:
        stmt = stmt.where(PronunciationRule.verification_status == verification_status)
    rules = db.execute(stmt.order_by(PronunciationRule.pattern.asc())).scalars().all()
    if q and q.strip():
        needle = q.strip().lower()
        rules = [
            r
            for r in rules
            if needle in r.pattern.lower()
            or needle in r.replacement.lower()
            or needle in (r.notes or "").lower()
        ]
    return [_serialize_pronunciation_rule(r) for r in rules]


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
        existing.category = payload.category
        existing.source = payload.source
        existing.verification_status = payload.verification_status
        existing.variants = list(payload.variants)
        existing.context_before = list(payload.context_before)
        existing.context_after = list(payload.context_after)
        existing.project_id = payload.project_id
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
            category=payload.category,
            source=payload.source,
            verification_status=payload.verification_status,
            variants=list(payload.variants),
            context_before=list(payload.context_before),
            context_after=list(payload.context_after),
            project_id=payload.project_id,
            is_enabled=payload.is_enabled,
            notes=payload.notes,
        )
        db.add(rule)
        db.commit()
        db.refresh(rule)

    return _serialize_pronunciation_rule(rule)


@pronunciation_router.patch("/{rule_id}", response_model=PronunciationRuleResponse)
def update_pronunciation_rule(
    rule_id: str,
    payload: PronunciationRuleUpdateRequest,
    db: Session = Depends(get_db_session),
) -> PronunciationRuleResponse:
    rule = db.execute(
        select(PronunciationRule).where(PronunciationRule.id == rule_id)
    ).scalar_one_or_none()
    if rule is None:
        raise NotFoundError("PronunciationRule", rule_id)

    for field_name in (
        "replacement",
        "rule_type",
        "category",
        "source",
        "verification_status",
        "project_id",
        "is_enabled",
        "notes",
    ):
        val = getattr(payload, field_name)
        if val is not None:
            setattr(rule, field_name, val)

    if payload.variants is not None:
        rule.variants = list(payload.variants)
    if payload.context_before is not None:
        rule.context_before = list(payload.context_before)
    if payload.context_after is not None:
        rule.context_after = list(payload.context_after)

    db.commit()
    db.refresh(rule)
    return _serialize_pronunciation_rule(rule)


@pronunciation_router.post("/test")
def test_pronunciation_rules(
    payload: PronunciationTestRequest,
    db: Session = Depends(get_db_session),
) -> dict[str, object]:
    repo_root = Path(__file__).resolve().parents[5]
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))
    from engines.olie import run_olie_pipeline

    rows = (
        db.execute(
            select(PronunciationRule).where(
                PronunciationRule.is_enabled.is_(True),
                PronunciationRule.language == payload.language,
            )
        )
        .scalars()
        .all()
    )
    custom_rules = [
        {
            "pattern": r.pattern,
            "replacement": r.replacement,
            "rule_type": r.rule_type,
            "language": r.language,
            "category": r.category,
            "source": r.source,
            "verification_status": r.verification_status,
            "variants": list(r.variants or []),
            "context_before": list(r.context_before or []),
            "context_after": list(r.context_after or []),
            "project_id": r.project_id,
            "is_enabled": r.is_enabled,
            "notes": r.notes,
        }
        for r in rows
    ]
    res = run_olie_pipeline(
        payload.text,
        language=payload.language,
        custom_rules=custom_rules,
        project_id=payload.project_id,
    )
    return dict(res.to_dict())


@pronunciation_router.delete("/{rule_id}", status_code=204)
def delete_pronunciation_rule(rule_id: str, db: Session = Depends(get_db_session)) -> None:
    rule = db.execute(
        select(PronunciationRule).where(PronunciationRule.id == rule_id)
    ).scalar_one_or_none()
    if rule is None:
        raise NotFoundError("PronunciationRule", rule_id)
    db.delete(rule)
    db.commit()


@pronunciation_router.get("/export")
def export_pronunciation_rules(db: Session = Depends(get_db_session)) -> list[dict[str, object]]:
    rules = (
        db.execute(select(PronunciationRule).order_by(PronunciationRule.pattern.asc()))
        .scalars()
        .all()
    )
    return [
        {
            "pattern": r.pattern,
            "replacement": r.replacement,
            "rule_type": r.rule_type,
            "language": r.language,
            "category": r.category,
            "source": r.source,
            "verification_status": r.verification_status,
            "variants": list(r.variants or []),
            "context_before": list(r.context_before or []),
            "context_after": list(r.context_after or []),
            "project_id": r.project_id,
            "is_enabled": r.is_enabled,
            "notes": r.notes,
        }
        for r in rules
    ]


@pronunciation_router.post("/import", status_code=201)
def import_pronunciation_rules(
    items: list[PronunciationRuleCreateRequest],
    db: Session = Depends(get_db_session),
) -> dict[str, int]:
    imported = 0
    updated = 0
    for item in items:
        existing = db.execute(
            select(PronunciationRule).where(
                PronunciationRule.pattern == item.pattern,
                PronunciationRule.language == item.language,
            )
        ).scalar_one_or_none()
        if existing is not None:
            existing.replacement = item.replacement
            existing.rule_type = item.rule_type
            existing.category = item.category
            existing.source = item.source
            existing.verification_status = item.verification_status
            existing.variants = list(item.variants)
            existing.context_before = list(item.context_before)
            existing.context_after = list(item.context_after)
            existing.project_id = item.project_id
            existing.is_enabled = item.is_enabled
            existing.notes = item.notes
            updated += 1
        else:
            db.add(
                PronunciationRule(
                    pattern=item.pattern,
                    replacement=item.replacement,
                    rule_type=item.rule_type,
                    language=item.language,
                    category=item.category,
                    source=item.source,
                    verification_status=item.verification_status,
                    variants=list(item.variants),
                    context_before=list(item.context_before),
                    context_after=list(item.context_after),
                    project_id=item.project_id,
                    is_enabled=item.is_enabled,
                    notes=item.notes,
                )
            )
            imported += 1
    db.commit()
    return {"imported": imported, "updated": updated}
