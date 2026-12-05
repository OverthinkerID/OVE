from __future__ import annotations

import importlib.util
import json
import shutil
import sys
import tempfile
import uuid
from pathlib import Path

from database.schemas.models import (
    AudioAsset,
    AuditLog,
    GenerationJob,
    ModelInstallation,
    ModelRecord,
    VoiceConsent,
    VoiceProfile,
    VoiceReference,
    Workspace,
)
from fastapi import APIRouter, Depends, File, Form, Query, Request, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.deps import get_db_session
from app.core.errors import ConflictError, NotFoundError, OVEError
from app.core.security import safe_resolve_within, sanitize_filename, validate_upload_bytes
from app.schemas.common import (
    AudioAnalysisResponse,
    JobStatusResponse,
    VoiceConsentSummary,
    VoiceConsentUpdateRequest,
    VoiceIdentityEvaluationRequest,
    VoiceIdentityEvaluationResponse,
    VoicePreviewRequest,
    VoiceProfileResponse,
    VoiceReferenceSummary,
    VoiceUpdateRequest,
)

_ANALYZER_PATH = Path(__file__).resolve().parents[5] / "engines" / "voice-cloning" / "analyzer.py"
_SPEC = importlib.util.spec_from_file_location("ove_voice_analyzer", _ANALYZER_PATH)
assert _SPEC is not None and _SPEC.loader is not None
_ANALYZER = importlib.util.module_from_spec(_SPEC)
sys.modules["ove_voice_analyzer"] = _ANALYZER
_SPEC.loader.exec_module(_ANALYZER)

_IDENTITY_PATH = Path(__file__).resolve().parents[5] / "engines" / "voice-cloning" / "identity.py"
_ISPEC = importlib.util.spec_from_file_location("ove_voice_identity", _IDENTITY_PATH)
assert _ISPEC is not None and _ISPEC.loader is not None
_IDENTITY = importlib.util.module_from_spec(_ISPEC)
sys.modules["ove_voice_identity"] = _IDENTITY
_ISPEC.loader.exec_module(_IDENTITY)

AudioValidationError = _ANALYZER.AudioValidationError
analyze_audio_file = _ANALYZER.analyze_audio_file
prepare_reference_audio = _ANALYZER.prepare_reference_audio
evaluate_speaker_identity = _IDENTITY.evaluate_speaker_identity

router = APIRouter(prefix="/voices", tags=["voices"])


def _evaluate_compatibility(db: Session, profile: VoiceProfile) -> tuple[bool, list[str]]:
    notes: list[str] = []
    model = db.execute(
        select(ModelRecord).where(ModelRecord.slug == profile.model_slug)
    ).scalar_one_or_none()
    if model is None:
        return False, [f"Target model '{profile.model_slug}' is not registered in this studio."]

    supported_langs = list(model.supported_languages or [])
    if supported_langs and profile.language not in supported_langs:
        return False, [
            f"Language '{profile.language}' is not supported by {model.name} "
            f"(supported: {', '.join(supported_langs)})."
        ]

    install = (
        db.execute(
            select(ModelInstallation)
            .where(ModelInstallation.model_id == model.id)
            .order_by(ModelInstallation.updated_at.desc())
        )
        .scalars()
        .first()
    )
    if install is None or install.status != "installed":
        notes.append(f"{model.name} is compatible but not installed yet.")

    return True, notes


def _serialize_voice(db: Session, profile: VoiceProfile) -> VoiceProfileResponse:
    refs = (
        db.execute(
            select(VoiceReference)
            .where(VoiceReference.voice_profile_id == profile.id)
            .order_by(VoiceReference.is_primary.desc(), VoiceReference.created_at.desc())
        )
        .scalars()
        .all()
    )
    consent = (
        db.execute(
            select(VoiceConsent)
            .where(VoiceConsent.voice_profile_id == profile.id)
            .order_by(VoiceConsent.recorded_at.desc())
        )
        .scalars()
        .first()
    )
    latest_preview = (
        db.execute(
            select(AudioAsset)
            .join(GenerationJob, AudioAsset.generation_job_id == GenerationJob.id)
            .where(
                GenerationJob.voice_profile_id == profile.id,
                GenerationJob.status == "completed",
            )
            .order_by(AudioAsset.created_at.desc())
        )
        .scalars()
        .first()
    )

    is_compatible, compat_notes = _evaluate_compatibility(db, profile)

    return VoiceProfileResponse(
        id=profile.id,
        workspace_id=profile.workspace_id,
        name=profile.name,
        description=profile.description,
        language=profile.language,
        category=profile.category,
        model_slug=profile.model_slug,
        compatibility_metadata=dict(profile.compatibility_metadata or {}),
        is_model_compatible=is_compatible,
        compatibility_notes=compat_notes,
        is_archived=profile.is_archived,
        references=[
            VoiceReferenceSummary(
                id=r.id,
                original_filename=r.original_filename,
                audio_format=r.audio_format,
                sample_rate=r.sample_rate,
                duration_seconds=r.duration_seconds,
                transcript=r.transcript,
                quality_metrics=dict(r.quality_metrics or {}),
                is_primary=r.is_primary,
                reference_audio_url=(
                    f"/api/v1/voices/{profile.id}/reference"
                    if r.is_primary
                    else f"/api/v1/voices/{profile.id}/reference?ref_id={r.id}"
                ),
            )
            for r in refs
        ],
        consent=(
            VoiceConsentSummary(
                speaker_name=consent.speaker_name,
                consent_status=consent.consent_status,
                consent_scope=consent.consent_scope,
                notes=consent.notes,
                recorded_at=consent.recorded_at,
            )
            if consent
            else None
        ),
        latest_preview_audio_id=latest_preview.id if latest_preview else None,
        latest_preview_url=(f"/api/v1/audio/{latest_preview.id}/file" if latest_preview else None),
        created_at=profile.created_at,
        updated_at=profile.updated_at,
    )


@router.get("", response_model=list[VoiceProfileResponse])
def list_voices(
    q: str | None = Query(default=None),
    language: str | None = Query(default=None),
    category: str | None = Query(default=None),
    include_archived: bool = Query(default=False),
    db: Session = Depends(get_db_session),
) -> list[VoiceProfileResponse]:
    stmt = select(VoiceProfile)
    if not include_archived:
        stmt = stmt.where(VoiceProfile.is_archived.is_(False))
    if language:
        stmt = stmt.where(VoiceProfile.language == language)
    if category:
        stmt = stmt.where(VoiceProfile.category == category)
    profiles = db.execute(stmt.order_by(VoiceProfile.created_at.desc())).scalars().all()

    if q and q.strip():
        needle = q.strip().lower()
        profiles = [
            p
            for p in profiles
            if needle in p.name.lower()
            or needle in (p.description or "").lower()
            or needle in (p.category or "").lower()
        ]

    return [_serialize_voice(db, p) for p in profiles]


async def _read_upload_chunked(file: UploadFile, max_bytes: int, filename: str) -> bytes:
    buf = bytearray()
    chunk_size = 1024 * 1024
    while True:
        chunk = await file.read(chunk_size)
        if not chunk:
            break
        buf.extend(chunk)
        if len(buf) > max_bytes:
            raise OVEError(
                code="PAYLOAD_TOO_LARGE",
                message=f"Uploaded file '{filename}' exceeds limit of {max_bytes} bytes.",
                status_code=413,
            )
    raw = bytes(buf)
    validate_upload_bytes(raw, max_bytes, filename)
    return raw


@router.post("/analyze", response_model=AudioAnalysisResponse)
async def analyze_voice_reference(
    request: Request,
    file: UploadFile = File(...),
) -> AudioAnalysisResponse:
    filename = sanitize_filename(file.filename, fallback="upload.wav")
    suffix = Path(filename).suffix.lower()
    raw = await _read_upload_chunked(file, request.app.state.settings.max_upload_bytes, filename)

    with tempfile.NamedTemporaryFile(suffix=suffix, delete=True) as tmp:
        tmp.write(raw)
        tmp.flush()
        try:
            analysis = analyze_audio_file(Path(tmp.name), original_filename=filename)
        except AudioValidationError as exc:
            raise OVEError(
                code="INVALID_AUDIO",
                message=str(exc),
                status_code=422,
                details={"filename": filename},
            ) from exc

    return AudioAnalysisResponse(**analysis.to_dict())


@router.post("", response_model=VoiceProfileResponse, status_code=201)
async def create_voice(
    request: Request,
    file: UploadFile = File(...),
    name: str = Form(...),
    description: str | None = Form(default=None),
    language: str = Form(default="id-ID"),
    category: str | None = Form(default="Narration"),
    model_slug: str = Form(default="voxcpm-2"),
    transcript: str | None = Form(default=None),
    speaker_name: str = Form(default="Authorized Speaker"),
    consent_status: str = Form(default="authorized"),
    consent_scope: str = Form(default="local_synthesis"),
    consent_notes: str | None = Form(default=None),
    enhance: bool = Form(default=False),
    db: Session = Depends(get_db_session),
) -> VoiceProfileResponse:
    if consent_status != "authorized":
        raise OVEError(
            code="CONSENT_REQUIRED",
            message="Voice cloning requires explicit speaker authorization.",
            status_code=403,
        )

    clean_name = name.strip()
    if not clean_name:
        raise OVEError(
            code="VALIDATION_ERROR",
            message="Voice profile name cannot be empty.",
            status_code=422,
        )

    filename = sanitize_filename(file.filename, fallback="reference.wav")
    suffix = Path(filename).suffix.lower()
    raw = await _read_upload_chunked(file, request.app.state.settings.max_upload_bytes, filename)

    voice_id = str(uuid.uuid4())
    storage_paths = request.app.state.storage_paths
    voice_dir: Path = safe_resolve_within(storage_paths.voices, voice_id)
    voice_dir.mkdir(parents=True, exist_ok=True)
    raw_path = voice_dir / f"original{suffix}"
    ref_wav_path = voice_dir / "reference.wav"

    try:
        raw_path.write_bytes(raw)
        analysis = analyze_audio_file(raw_path, original_filename=filename)
        prepared = prepare_reference_audio(
            raw_path, ref_wav_path, target_sample_rate=16000, enhance=enhance
        )
    except AudioValidationError as exc:
        shutil.rmtree(voice_dir, ignore_errors=True)
        raise OVEError(
            code="INVALID_AUDIO",
            message=str(exc),
            status_code=422,
            details={"filename": filename},
        ) from exc
    except Exception as exc:
        shutil.rmtree(voice_dir, ignore_errors=True)
        raise OVEError(
            code="REFERENCE_PREPARATION_FAILED",
            message=f"Failed to prepare reference audio: {exc}",
            status_code=500,
        ) from exc

    workspace = db.execute(select(Workspace).where(Workspace.is_default.is_(True))).scalar_one()

    profile = VoiceProfile(
        id=voice_id,
        workspace_id=workspace.id,
        name=clean_name,
        description=description.strip() if description else None,
        language=language,
        category=category,
        model_slug=model_slug,
        compatibility_metadata={
            "conditioning_mode": "reference_audio_and_transcript"
            if transcript
            else "reference_audio",
            "prepared_sample_rate": prepared["sample_rate"],
        },
    )
    db.add(profile)
    db.flush()

    reference = VoiceReference(
        voice_profile_id=profile.id,
        storage_path=str(ref_wav_path),
        original_filename=filename,
        audio_format="wav",
        sample_rate=int(prepared["sample_rate"]),
        duration_seconds=float(prepared["duration_seconds"]),
        transcript=transcript.strip() if transcript and transcript.strip() else None,
        quality_metrics=analysis.to_dict(),
        is_primary=True,
    )
    consent = VoiceConsent(
        voice_profile_id=profile.id,
        speaker_name=speaker_name.strip() or clean_name,
        consent_status=consent_status,
        consent_scope=consent_scope,
        notes=consent_notes,
    )
    audit = AuditLog(
        actor_id=workspace.owner_id,
        action="voice_profile.created",
        resource_type="voice_profile",
        resource_id=profile.id,
        details={"model_slug": model_slug, "consent_status": consent_status},
    )
    db.add_all([reference, consent, audit])

    metadata_file = voice_dir / "metadata.json"
    metadata_file.write_text(
        json.dumps(
            {
                "voice_id": profile.id,
                "name": profile.name,
                "language": profile.language,
                "model_slug": profile.model_slug,
                "consent_status": consent_status,
                "speaker_name": consent.speaker_name,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    db.commit()
    db.refresh(profile)
    return _serialize_voice(db, profile)


@router.get("/{voice_id}", response_model=VoiceProfileResponse)
def get_voice(voice_id: str, db: Session = Depends(get_db_session)) -> VoiceProfileResponse:
    profile = db.execute(
        select(VoiceProfile).where(VoiceProfile.id == voice_id)
    ).scalar_one_or_none()
    if profile is None:
        raise NotFoundError("VoiceProfile", voice_id)
    return _serialize_voice(db, profile)


@router.patch("/{voice_id}", response_model=VoiceProfileResponse)
def update_voice(
    voice_id: str,
    payload: VoiceUpdateRequest,
    db: Session = Depends(get_db_session),
) -> VoiceProfileResponse:
    profile = db.execute(
        select(VoiceProfile).where(VoiceProfile.id == voice_id)
    ).scalar_one_or_none()
    if profile is None:
        raise NotFoundError("VoiceProfile", voice_id)

    if payload.name is not None:
        cleaned = payload.name.strip()
        if not cleaned:
            raise OVEError(
                code="VALIDATION_ERROR",
                message="Voice profile name cannot be empty.",
                status_code=422,
            )
        profile.name = cleaned
    if payload.description is not None:
        profile.description = payload.description.strip() or None
    if payload.language is not None:
        profile.language = payload.language
    if payload.category is not None:
        profile.category = payload.category.strip() or None
    if payload.model_slug is not None:
        profile.model_slug = payload.model_slug
    if payload.is_archived is not None:
        profile.is_archived = payload.is_archived

    if payload.transcript is not None:
        ref = (
            db.execute(
                select(VoiceReference)
                .where(VoiceReference.voice_profile_id == profile.id)
                .order_by(VoiceReference.is_primary.desc(), VoiceReference.created_at.desc())
            )
            .scalars()
            .first()
        )
        if ref is not None:
            ref.transcript = payload.transcript.strip() or None

    db.add(
        AuditLog(
            action="voice_profile.updated",
            resource_type="voice_profile",
            resource_id=profile.id,
            details={"fields": list(payload.model_dump(exclude_none=True).keys())},
        )
    )
    db.commit()
    db.refresh(profile)
    return _serialize_voice(db, profile)


def _ensure_voice_consent_authorized(db: Session, voice_id: str) -> None:
    consent = (
        db.execute(
            select(VoiceConsent)
            .where(VoiceConsent.voice_profile_id == voice_id)
            .order_by(VoiceConsent.recorded_at.desc())
        )
        .scalars()
        .first()
    )
    if consent is None or consent.consent_status != "authorized":
        raise OVEError(
            code="CONSENT_REVOKED",
            message="Voice synthesis is blocked because speaker consent is not authorized.",
            status_code=403,
        )


@router.patch("/{voice_id}/consent", response_model=VoiceProfileResponse)
def update_voice_consent(
    voice_id: str,
    payload: VoiceConsentUpdateRequest,
    db: Session = Depends(get_db_session),
) -> VoiceProfileResponse:
    profile = db.execute(
        select(VoiceProfile).where(VoiceProfile.id == voice_id)
    ).scalar_one_or_none()
    if profile is None:
        raise NotFoundError("VoiceProfile", voice_id)

    consent = (
        db.execute(
            select(VoiceConsent)
            .where(VoiceConsent.voice_profile_id == profile.id)
            .order_by(VoiceConsent.recorded_at.desc())
        )
        .scalars()
        .first()
    )
    if consent is None:
        consent = VoiceConsent(
            voice_profile_id=profile.id,
            speaker_name=profile.name,
            consent_status=payload.consent_status,
            consent_scope=payload.consent_scope,
            notes=payload.notes,
        )
        db.add(consent)
    else:
        consent.consent_status = payload.consent_status
        consent.consent_scope = payload.consent_scope
        if payload.notes is not None:
            consent.notes = payload.notes

    db.add(
        AuditLog(
            action="voice_consent.updated",
            resource_type="voice_profile",
            resource_id=profile.id,
            details={
                "consent_status": payload.consent_status,
                "consent_scope": payload.consent_scope,
            },
        )
    )
    db.commit()
    db.refresh(profile)
    return _serialize_voice(db, profile)


@router.get("/{voice_id}/reference")
def get_voice_reference_audio(
    voice_id: str,
    request: Request,
    ref_id: str | None = Query(default=None),
    db: Session = Depends(get_db_session),
) -> FileResponse:
    if ref_id:
        ref = db.execute(
            select(VoiceReference).where(
                VoiceReference.id == ref_id,
                VoiceReference.voice_profile_id == voice_id,
            )
        ).scalar_one_or_none()
    else:
        ref = (
            db.execute(
                select(VoiceReference)
                .where(VoiceReference.voice_profile_id == voice_id)
                .order_by(VoiceReference.is_primary.desc(), VoiceReference.created_at.desc())
            )
            .scalars()
            .first()
        )
    if ref is None:
        raise NotFoundError("VoiceReference", ref_id or voice_id)
    resolved = safe_resolve_within(request.app.state.storage_paths.voices, ref.storage_path)
    if not resolved.exists():
        raise NotFoundError("VoiceReference", ref_id or voice_id)
    return FileResponse(path=resolved, media_type="audio/wav", filename=resolved.name)


@router.post("/{voice_id}/references", response_model=VoiceProfileResponse, status_code=201)
async def add_voice_reference(
    voice_id: str,
    request: Request,
    file: UploadFile = File(...),
    transcript: str | None = Form(default=None),
    set_primary: bool = Form(default=False),
    enhance: bool = Form(default=False),
    db: Session = Depends(get_db_session),
) -> VoiceProfileResponse:
    profile = db.execute(
        select(VoiceProfile).where(VoiceProfile.id == voice_id)
    ).scalar_one_or_none()
    if profile is None:
        raise NotFoundError("VoiceProfile", voice_id)

    filename = sanitize_filename(file.filename, fallback="reference.wav")
    suffix = Path(filename).suffix.lower()
    raw = await _read_upload_chunked(file, request.app.state.settings.max_upload_bytes, filename)

    ref_id = str(uuid.uuid4())
    storage_paths = request.app.state.storage_paths
    voice_dir: Path = safe_resolve_within(storage_paths.voices, voice_id)
    voice_dir.mkdir(parents=True, exist_ok=True)
    raw_path = voice_dir / f"original_{ref_id}{suffix}"
    ref_wav_path = voice_dir / f"reference_{ref_id}.wav"

    try:
        raw_path.write_bytes(raw)
        analysis = analyze_audio_file(raw_path, original_filename=filename)
        prepared = prepare_reference_audio(
            raw_path, ref_wav_path, target_sample_rate=16000, enhance=enhance
        )
    except AudioValidationError as exc:
        raw_path.unlink(missing_ok=True)
        ref_wav_path.unlink(missing_ok=True)
        raise OVEError(
            code="INVALID_AUDIO",
            message=str(exc),
            status_code=422,
            details={"filename": filename},
        ) from exc

    if set_primary:
        existing_refs = (
            db.execute(select(VoiceReference).where(VoiceReference.voice_profile_id == voice_id))
            .scalars()
            .all()
        )
        for existing in existing_refs:
            existing.is_primary = False

    new_ref = VoiceReference(
        id=ref_id,
        voice_profile_id=voice_id,
        storage_path=str(ref_wav_path),
        original_filename=filename,
        audio_format="wav",
        sample_rate=int(prepared["sample_rate"]),
        duration_seconds=float(prepared["duration_seconds"]),
        transcript=transcript.strip() if transcript and transcript.strip() else None,
        quality_metrics=analysis.to_dict(),
        is_primary=set_primary,
    )
    db.add(new_ref)
    db.add(
        AuditLog(
            action="voice_reference.added",
            resource_type="voice_profile",
            resource_id=voice_id,
            details={"ref_id": ref_id, "set_primary": set_primary},
        )
    )
    db.commit()
    db.refresh(profile)
    return _serialize_voice(db, profile)


@router.patch("/{voice_id}/references/{ref_id}/primary", response_model=VoiceProfileResponse)
def set_primary_voice_reference(
    voice_id: str,
    ref_id: str,
    db: Session = Depends(get_db_session),
) -> VoiceProfileResponse:
    profile = db.execute(
        select(VoiceProfile).where(VoiceProfile.id == voice_id)
    ).scalar_one_or_none()
    if profile is None:
        raise NotFoundError("VoiceProfile", voice_id)

    refs = (
        db.execute(select(VoiceReference).where(VoiceReference.voice_profile_id == voice_id))
        .scalars()
        .all()
    )
    target = next((r for r in refs if r.id == ref_id), None)
    if target is None:
        raise NotFoundError("VoiceReference", ref_id)

    for r in refs:
        r.is_primary = r.id == ref_id

    db.add(
        AuditLog(
            action="voice_reference.primary_changed",
            resource_type="voice_profile",
            resource_id=voice_id,
            details={"ref_id": ref_id},
        )
    )
    db.commit()
    db.refresh(profile)
    return _serialize_voice(db, profile)


@router.delete("/{voice_id}/references/{ref_id}", status_code=204)
def delete_voice_reference(
    voice_id: str,
    ref_id: str,
    request: Request,
    db: Session = Depends(get_db_session),
) -> None:
    refs = (
        db.execute(select(VoiceReference).where(VoiceReference.voice_profile_id == voice_id))
        .scalars()
        .all()
    )
    target = next((r for r in refs if r.id == ref_id), None)
    if target is None:
        raise NotFoundError("VoiceReference", ref_id)
    if len(refs) <= 1:
        raise ConflictError(
            "Cannot delete the sole remaining reference audio for a voice profile.",
            {"voice_id": voice_id, "ref_id": ref_id},
        )

    resolved = safe_resolve_within(request.app.state.storage_paths.voices, target.storage_path)
    if target.is_primary:
        fallback = next(r for r in refs if r.id != ref_id)
        fallback.is_primary = True

    db.add(
        AuditLog(
            action="voice_reference.deleted",
            resource_type="voice_profile",
            resource_id=voice_id,
            details={"ref_id": ref_id},
        )
    )
    db.delete(target)
    db.commit()

    if resolved.exists():
        resolved.unlink(missing_ok=True)


@router.delete("/{voice_id}", status_code=204)
def delete_voice(
    voice_id: str,
    request: Request,
    db: Session = Depends(get_db_session),
) -> None:
    profile = db.execute(
        select(VoiceProfile).where(VoiceProfile.id == voice_id)
    ).scalar_one_or_none()
    if profile is None:
        raise NotFoundError("VoiceProfile", voice_id)

    storage_paths = request.app.state.storage_paths
    voice_dir: Path = safe_resolve_within(storage_paths.voices, voice_id)

    db.add(
        AuditLog(
            action="voice_profile.deleted",
            resource_type="voice_profile",
            resource_id=voice_id,
            details={"name": profile.name},
        )
    )
    db.delete(profile)
    db.commit()

    if voice_dir.exists():
        shutil.rmtree(voice_dir, ignore_errors=True)


@router.post("/{voice_id}/preview", response_model=JobStatusResponse, status_code=202)
def preview_voice(
    voice_id: str,
    payload: VoicePreviewRequest,
    request: Request,
    db: Session = Depends(get_db_session),
) -> JobStatusResponse:
    profile = db.execute(
        select(VoiceProfile).where(VoiceProfile.id == voice_id)
    ).scalar_one_or_none()
    if profile is None:
        raise NotFoundError("VoiceProfile", voice_id)
    _ensure_voice_consent_authorized(db, voice_id)

    manager = request.app.state.inference_manager
    model_slug = payload.model_slug or profile.model_slug
    try:
        job = manager.submit_generation(
            model_slug=model_slug,
            text=payload.text,
            voice_profile_id=profile.id,
        )
    except RuntimeError as exc:
        raise ConflictError(str(exc), {"voice_id": voice_id, "model_slug": model_slug}) from exc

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


@router.post("/{voice_id}/evaluate-identity", response_model=VoiceIdentityEvaluationResponse)
def evaluate_voice_identity(
    voice_id: str,
    payload: VoiceIdentityEvaluationRequest,
    request: Request,
    db: Session = Depends(get_db_session),
) -> VoiceIdentityEvaluationResponse:
    profile = db.execute(
        select(VoiceProfile).where(VoiceProfile.id == voice_id)
    ).scalar_one_or_none()
    if profile is None:
        raise NotFoundError("VoiceProfile", voice_id)

    ref = (
        db.execute(
            select(VoiceReference)
            .where(VoiceReference.voice_profile_id == voice_id)
            .order_by(VoiceReference.is_primary.desc(), VoiceReference.created_at.desc())
        )
        .scalars()
        .first()
    )
    if ref is None:
        raise NotFoundError("VoiceReference", voice_id)

    storage_paths = request.app.state.storage_paths
    ref_path = safe_resolve_within(storage_paths.voices, ref.storage_path)
    if not ref_path.exists():
        raise NotFoundError("VoiceReference", voice_id)

    if payload.audio_asset_id:
        asset = db.execute(
            select(AudioAsset).where(AudioAsset.id == payload.audio_asset_id)
        ).scalar_one_or_none()
    else:
        asset = (
            db.execute(
                select(AudioAsset)
                .join(GenerationJob, AudioAsset.generation_job_id == GenerationJob.id)
                .where(
                    GenerationJob.voice_profile_id == voice_id,
                    GenerationJob.status == "completed",
                )
                .order_by(AudioAsset.created_at.desc())
            )
            .scalars()
            .first()
        )
    if asset is None:
        raise NotFoundError("AudioAsset", payload.audio_asset_id or "latest_preview")

    cand_path = safe_resolve_within(storage_paths.root, asset.storage_path)
    if not cand_path.exists():
        raise NotFoundError("AudioFile", asset.id)

    result = evaluate_speaker_identity(ref_path, cand_path)
    db.add(
        AuditLog(
            action="voice_identity.evaluated",
            resource_type="voice_profile",
            resource_id=voice_id,
            details={
                "audio_asset_id": asset.id,
                "similarity_score": result.similarity_score,
                "verdict": result.verdict,
            },
        )
    )
    db.commit()

    return VoiceIdentityEvaluationResponse(
        voice_profile_id=voice_id,
        audio_asset_id=asset.id,
        similarity_score=result.similarity_score,
        spectral_similarity=result.spectral_similarity,
        pitch_proximity=result.pitch_proximity,
        verdict=result.verdict,
        details=result.details,
    )
