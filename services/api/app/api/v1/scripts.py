from __future__ import annotations

import csv
import importlib.util
import io
import sys
import uuid
from pathlib import Path

from database.schemas.models import (
    AudioAsset,
    GenerationJob,
    Project,
    PronunciationRule,
    Script,
    ScriptSegment,
)
from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import PlainTextResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.deps import get_db_session
from app.api.v1.voices import _ensure_voice_consent_authorized
from app.core.errors import ConflictError, NotFoundError
from app.core.security import safe_resolve_within
from app.schemas.common import (
    JobStatusResponse,
    ScriptCreateRequest,
    ScriptDetailResponse,
    ScriptImportRequest,
    ScriptMergeRequest,
    ScriptSegmentResponse,
    SegmentUpdateRequest,
)

_NORMALIZER_PATH = (
    Path(__file__).resolve().parents[5] / "engines" / "indonesian-nlp" / "normalizer.py"
)
if "ove_id_normalizer" not in sys.modules:
    _NSPEC = importlib.util.spec_from_file_location("ove_id_normalizer", _NORMALIZER_PATH)
    assert _NSPEC is not None and _NSPEC.loader is not None
    _NMOD = importlib.util.module_from_spec(_NSPEC)
    sys.modules["ove_id_normalizer"] = _NMOD
    _NSPEC.loader.exec_module(_NMOD)
_NORM = sys.modules["ove_id_normalizer"]

_PIPELINE_PATH = Path(__file__).resolve().parents[5] / "engines" / "indonesian-nlp" / "pipeline.py"
if "ove_id_pipeline" not in sys.modules:
    _PSPEC = importlib.util.spec_from_file_location("ove_id_pipeline", _PIPELINE_PATH)
    assert _PSPEC is not None and _PSPEC.loader is not None
    _PMOD = importlib.util.module_from_spec(_PSPEC)
    sys.modules["ove_id_pipeline"] = _PMOD
    _PSPEC.loader.exec_module(_PMOD)
_PIPE = sys.modules["ove_id_pipeline"]

_MERGER_PATH = Path(__file__).resolve().parents[5] / "engines" / "audio-composer" / "merger.py"
if "ove_audio_merger" not in sys.modules:
    _MSPEC = importlib.util.spec_from_file_location("ove_audio_merger", _MERGER_PATH)
    assert _MSPEC is not None and _MSPEC.loader is not None
    _MMOD = importlib.util.module_from_spec(_MSPEC)
    sys.modules["ove_audio_merger"] = _MMOD
    _MSPEC.loader.exec_module(_MMOD)
_MERGER = sys.modules["ove_audio_merger"]

scripts_router = APIRouter(tags=["scripts"])


def _load_custom_rules(
    db: Session, language: str = "id-ID", project_id: str | None = None
) -> list[dict[str, str]]:
    rules = (
        db.execute(
            select(PronunciationRule).where(
                PronunciationRule.is_enabled.is_(True),
                PronunciationRule.language == language,
                PronunciationRule.verification_status == "verified",
            )
        )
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
            "project_id": r.project_id or "",
        }
        for r in rules
        if r.project_id is None or (project_id is not None and r.project_id == project_id)
    ]


def _semantic_chunk_sentences(sentences: list[str], max_chars: int = 280) -> list[str]:
    chunks: list[str] = []
    current: list[str] = []
    current_len = 0
    for sentence in sentences:
        s = sentence.strip()
        if not s:
            continue
        if current and (current_len + len(s) + 1) > max_chars:
            chunks.append(" ".join(current))
            current = [s]
            current_len = len(s)
        else:
            current.append(s)
            current_len += len(s) + (1 if current_len > 0 else 0)
    if current:
        chunks.append(" ".join(current))
    return chunks


def _serialize_segment(db: Session, seg: ScriptSegment) -> ScriptSegmentResponse:
    latest_asset = (
        db.execute(
            select(AudioAsset)
            .join(GenerationJob, AudioAsset.generation_job_id == GenerationJob.id)
            .where(
                GenerationJob.segment_id == seg.id,
                GenerationJob.status == "completed",
            )
            .order_by(AudioAsset.created_at.desc())
        )
        .scalars()
        .first()
    )
    return ScriptSegmentResponse(
        id=seg.id,
        script_id=seg.script_id,
        scene_index=seg.scene_index,
        segment_index=seg.segment_index,
        voice_profile_id=seg.voice_profile_id,
        text=seg.text,
        normalized_text=seg.normalized_text,
        direction_settings=dict(seg.direction_settings or {}),
        status=seg.status,
        duration_seconds=seg.duration_seconds,
        audio_asset_id=latest_asset.id if latest_asset else None,
        audio_url=f"/api/v1/audio/{latest_asset.id}/file" if latest_asset else None,
        created_at=seg.created_at,
        updated_at=seg.updated_at,
    )


def _serialize_script(db: Session, script: Script) -> ScriptDetailResponse:
    segments = (
        db.execute(
            select(ScriptSegment)
            .where(ScriptSegment.script_id == script.id)
            .order_by(ScriptSegment.scene_index.asc(), ScriptSegment.segment_index.asc())
        )
        .scalars()
        .all()
    )
    return ScriptDetailResponse(
        id=script.id,
        project_id=script.project_id,
        title=script.title,
        raw_text=script.raw_text,
        normalized_text=script.normalized_text,
        version=script.version,
        segments=[_serialize_segment(db, s) for s in segments],
        created_at=script.created_at,
        updated_at=script.updated_at,
    )


@scripts_router.post(
    "/projects/{project_id}/scripts", response_model=ScriptDetailResponse, status_code=201
)
def create_script(
    project_id: str,
    payload: ScriptCreateRequest,
    db: Session = Depends(get_db_session),
) -> ScriptDetailResponse:
    project = db.execute(select(Project).where(Project.id == project_id)).scalar_one_or_none()
    if project is None:
        raise NotFoundError("Project", project_id)

    custom_rules = _load_custom_rules(db, language=project.language, project_id=project.id)
    full_pipe = _PIPE.run_indonesian_nlp_pipeline(
        payload.raw_text, custom_rules=custom_rules, project_id=project.id
    )
    script = Script(
        project_id=project.id,
        title=payload.title.strip(),
        raw_text=payload.raw_text.strip(),
        normalized_text=full_pipe.final_tts_text,
        version=1,
    )
    db.add(script)
    db.flush()

    voice_id = payload.voice_profile_id or project.default_voice_profile_id
    direction_dict = payload.direction_settings.model_dump() if payload.direction_settings else {}

    paragraphs = _NORM.segment_paragraphs(payload.raw_text)
    for scene_idx, para in enumerate(paragraphs):
        sentences = _NORM.segment_sentences(para)
        chunks = _semantic_chunk_sentences(sentences, max_chars=payload.max_chars_per_segment)
        for seg_idx, chunk_text in enumerate(chunks):
            seg_pipe = _PIPE.run_indonesian_nlp_pipeline(
                chunk_text, custom_rules=custom_rules, project_id=project.id
            )
            db.add(
                ScriptSegment(
                    script_id=script.id,
                    scene_index=scene_idx,
                    segment_index=seg_idx,
                    voice_profile_id=voice_id,
                    text=chunk_text,
                    normalized_text=seg_pipe.final_tts_text,
                    direction_settings=direction_dict,
                    status="pending",
                )
            )

    db.commit()
    db.refresh(script)
    return _serialize_script(db, script)


@scripts_router.post(
    "/projects/{project_id}/scripts/import",
    response_model=ScriptDetailResponse,
    status_code=201,
)
def import_script(
    project_id: str,
    payload: ScriptImportRequest,
    db: Session = Depends(get_db_session),
) -> ScriptDetailResponse:
    project = db.execute(select(Project).where(Project.id == project_id)).scalar_one_or_none()
    if project is None:
        raise NotFoundError("Project", project_id)

    custom_rules = _load_custom_rules(db, language=project.language, project_id=project.id)
    default_voice = payload.voice_profile_id or project.default_voice_profile_id

    parsed_items: list[tuple[int, int, str, str | None]] = []
    if payload.source_format == "csv":
        reader = csv.DictReader(io.StringIO(payload.content.strip()))
        for idx, row in enumerate(reader):
            line_text = (row.get("text") or "").strip()
            if not line_text:
                continue
            scene_val = int(row.get("scene") or 0)
            row_voice = (row.get("voice_profile_id") or "").strip() or default_voice
            parsed_items.append((scene_val, idx, line_text, row_voice))
    else:
        scene_idx = 0
        seg_idx = 0
        for raw_line in payload.content.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            if line.startswith("#"):
                if seg_idx > 0:
                    scene_idx += 1
                    seg_idx = 0
                continue
            parsed_items.append((scene_idx, seg_idx, line, default_voice))
            seg_idx += 1

    if not parsed_items:
        raise ConflictError("No valid script lines found in imported content.")

    combined_raw = "\n".join(item[2] for item in parsed_items)
    full_pipe = _PIPE.run_indonesian_nlp_pipeline(
        combined_raw, custom_rules=custom_rules, project_id=project.id
    )
    script = Script(
        project_id=project.id,
        title=payload.title.strip(),
        raw_text=combined_raw,
        normalized_text=full_pipe.final_tts_text,
        version=1,
    )
    db.add(script)
    db.flush()

    for scene_i, seg_i, text_val, v_id in parsed_items:
        seg_pipe = _PIPE.run_indonesian_nlp_pipeline(
            text_val, custom_rules=custom_rules, project_id=project.id
        )
        db.add(
            ScriptSegment(
                script_id=script.id,
                scene_index=scene_i,
                segment_index=seg_i,
                voice_profile_id=v_id,
                text=text_val,
                normalized_text=seg_pipe.final_tts_text,
                direction_settings={},
                status="pending",
            )
        )

    db.commit()
    db.refresh(script)
    return _serialize_script(db, script)


@scripts_router.get("/projects/{project_id}/scripts", response_model=list[ScriptDetailResponse])
def list_project_scripts(
    project_id: str,
    db: Session = Depends(get_db_session),
) -> list[ScriptDetailResponse]:
    scripts = (
        db.execute(
            select(Script).where(Script.project_id == project_id).order_by(Script.created_at.desc())
        )
        .scalars()
        .all()
    )
    return [_serialize_script(db, s) for s in scripts]


@scripts_router.get("/scripts/{script_id}", response_model=ScriptDetailResponse)
def get_script(script_id: str, db: Session = Depends(get_db_session)) -> ScriptDetailResponse:
    script = db.execute(select(Script).where(Script.id == script_id)).scalar_one_or_none()
    if script is None:
        raise NotFoundError("Script", script_id)
    return _serialize_script(db, script)


def _format_ts(seconds: float, vtt: bool = False) -> str:
    ms_total = max(0, int(round(seconds * 1000)))
    hrs = ms_total // 3600000
    mins = (ms_total % 3600000) // 60000
    secs = (ms_total % 60000) // 1000
    ms = ms_total % 1000
    sep = "." if vtt else ","
    return f"{hrs:02d}:{mins:02d}:{secs:02d}{sep}{ms:03d}"


@scripts_router.get("/scripts/{script_id}/subtitles", response_class=PlainTextResponse)
def export_script_subtitles(
    script_id: str,
    format: str = Query(default="srt", pattern="^(srt|vtt)$"),
    pause_ms: int = Query(default=200, ge=0, le=3000),
    db: Session = Depends(get_db_session),
) -> PlainTextResponse:
    script = db.execute(select(Script).where(Script.id == script_id)).scalar_one_or_none()
    if script is None:
        raise NotFoundError("Script", script_id)

    segments = (
        db.execute(
            select(ScriptSegment)
            .where(ScriptSegment.script_id == script.id)
            .order_by(ScriptSegment.scene_index.asc(), ScriptSegment.segment_index.asc())
        )
        .scalars()
        .all()
    )
    is_vtt = format == "vtt"
    lines: list[str] = ["WEBVTT", ""] if is_vtt else []
    cursor = 0.0
    pause_sec = pause_ms / 1000.0

    for idx, seg in enumerate(segments, start=1):
        dur = (
            float(seg.duration_seconds) if seg.duration_seconds else max(1.0, len(seg.text) / 14.0)
        )
        start_ts = _format_ts(cursor, vtt=is_vtt)
        end_ts = _format_ts(cursor + dur, vtt=is_vtt)
        if not is_vtt:
            lines.append(str(idx))
        lines.append(f"{start_ts} --> {end_ts}")
        lines.append(seg.text)
        lines.append("")
        cursor += dur + pause_sec

    media_type = "text/vtt; charset=utf-8" if is_vtt else "application/x-subrip; charset=utf-8"
    return PlainTextResponse("\n".join(lines), media_type=media_type)


@scripts_router.patch("/segments/{segment_id}", response_model=ScriptSegmentResponse)
def update_segment(
    segment_id: str,
    payload: SegmentUpdateRequest,
    db: Session = Depends(get_db_session),
) -> ScriptSegmentResponse:
    seg = db.execute(
        select(ScriptSegment).where(ScriptSegment.id == segment_id)
    ).scalar_one_or_none()
    if seg is None:
        raise NotFoundError("ScriptSegment", segment_id)

    script = db.execute(select(Script).where(Script.id == seg.script_id)).scalar_one()
    project = db.execute(select(Project).where(Project.id == script.project_id)).scalar_one()

    if payload.text is not None and payload.text.strip() != seg.text:
        custom_rules = _load_custom_rules(db, language=project.language, project_id=project.id)
        seg.text = payload.text.strip()
        seg.normalized_text = _PIPE.run_indonesian_nlp_pipeline(
            seg.text, custom_rules=custom_rules, project_id=project.id
        ).final_tts_text
        seg.status = "pending"
    if payload.voice_profile_id is not None:
        seg.voice_profile_id = payload.voice_profile_id or None
    if payload.direction_settings is not None:
        seg.direction_settings = payload.direction_settings.model_dump()

    db.commit()
    db.refresh(seg)
    return _serialize_segment(db, seg)


@scripts_router.post(
    "/segments/{segment_id}/generate", response_model=JobStatusResponse, status_code=202
)
def regenerate_segment(
    segment_id: str,
    request: Request,
    model_slug: str = "voxcpm-2",
    db: Session = Depends(get_db_session),
) -> JobStatusResponse:
    seg = db.execute(
        select(ScriptSegment).where(ScriptSegment.id == segment_id)
    ).scalar_one_or_none()
    if seg is None:
        raise NotFoundError("ScriptSegment", segment_id)
    if seg.voice_profile_id:
        _ensure_voice_consent_authorized(db, seg.voice_profile_id)

    script = db.execute(select(Script).where(Script.id == seg.script_id)).scalar_one()
    manager = request.app.state.inference_manager
    try:
        job = manager.submit_generation(
            model_slug=model_slug,
            text=seg.text,
            project_id=script.project_id,
            segment_id=seg.id,
            voice_profile_id=seg.voice_profile_id,
            direction_settings=dict(seg.direction_settings or {}) or None,
        )
    except RuntimeError as exc:
        raise ConflictError(str(exc), {"segment_id": segment_id, "model_slug": model_slug}) from exc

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


def _queue_segments(
    db: Session,
    script: Script,
    statuses_to_run: set[str],
    model_slug: str,
    request: Request,
) -> list[JobStatusResponse]:
    segments = (
        db.execute(
            select(ScriptSegment)
            .where(ScriptSegment.script_id == script.id)
            .order_by(ScriptSegment.scene_index.asc(), ScriptSegment.segment_index.asc())
        )
        .scalars()
        .all()
    )
    manager = request.app.state.inference_manager
    jobs: list[JobStatusResponse] = []
    for seg in segments:
        if seg.status not in statuses_to_run:
            continue
        if seg.voice_profile_id:
            _ensure_voice_consent_authorized(db, seg.voice_profile_id)
        try:
            job = manager.submit_generation(
                model_slug=model_slug,
                text=seg.text,
                project_id=script.project_id,
                segment_id=seg.id,
                voice_profile_id=seg.voice_profile_id,
                direction_settings=dict(seg.direction_settings or {}) or None,
            )
            jobs.append(
                JobStatusResponse(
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
            )
        except RuntimeError as exc:
            msg = exc.args[0] if exc.args else str(exc)
            raise ConflictError(msg, {"script_id": script.id}) from exc
    return jobs


@scripts_router.post(
    "/scripts/{script_id}/generate", response_model=list[JobStatusResponse], status_code=202
)
def generate_script_segments(
    script_id: str,
    request: Request,
    model_slug: str = "voxcpm-2",
    force: bool = False,
    db: Session = Depends(get_db_session),
) -> list[JobStatusResponse]:
    script = db.execute(select(Script).where(Script.id == script_id)).scalar_one_or_none()
    if script is None:
        raise NotFoundError("Script", script_id)
    targets = {"pending", "failed", "completed"} if force else {"pending", "failed"}
    return _queue_segments(db, script, targets, model_slug, request)


@scripts_router.post(
    "/scripts/{script_id}/recover", response_model=list[JobStatusResponse], status_code=202
)
def recover_failed_segments(
    script_id: str,
    request: Request,
    model_slug: str = "voxcpm-2",
    db: Session = Depends(get_db_session),
) -> list[JobStatusResponse]:
    script = db.execute(select(Script).where(Script.id == script_id)).scalar_one_or_none()
    if script is None:
        raise NotFoundError("Script", script_id)
    return _queue_segments(db, script, {"failed", "pending"}, model_slug, request)


@scripts_router.post("/scripts/{script_id}/merge")
def merge_script_audio(
    script_id: str,
    payload: ScriptMergeRequest,
    request: Request,
    db: Session = Depends(get_db_session),
) -> dict:
    script = db.execute(select(Script).where(Script.id == script_id)).scalar_one_or_none()
    if script is None:
        raise NotFoundError("Script", script_id)

    segments = (
        db.execute(
            select(ScriptSegment)
            .where(ScriptSegment.script_id == script.id)
            .order_by(ScriptSegment.scene_index.asc(), ScriptSegment.segment_index.asc())
        )
        .scalars()
        .all()
    )
    if not segments:
        raise ConflictError("Script has no segments to merge.")

    storage_paths = request.app.state.storage_paths
    input_paths: list[Path] = []
    for seg in segments:
        if seg.status != "completed":
            raise ConflictError(
                f"Segment {seg.scene_index}.{seg.segment_index} is '{seg.status}', not completed."
            )
        asset = (
            db.execute(
                select(AudioAsset)
                .join(GenerationJob, AudioAsset.generation_job_id == GenerationJob.id)
                .where(
                    GenerationJob.segment_id == seg.id,
                    GenerationJob.status == "completed",
                )
                .order_by(AudioAsset.created_at.desc())
            )
            .scalars()
            .first()
        )
        if asset is None:
            raise ConflictError(
                f"Missing audio asset for segment {seg.scene_index}.{seg.segment_index}."
            )
        resolved = safe_resolve_within(storage_paths.root, asset.storage_path)
        if not resolved.exists():
            raise ConflictError(
                f"Missing audio asset for segment {seg.scene_index}.{seg.segment_index}."
            )
        input_paths.append(resolved)

    asset_id = str(uuid.uuid4())
    out_path = safe_resolve_within(
        storage_paths.projects,
        f"{script.project_id}/audio/merged_{asset_id}.wav",
    )

    merged_meta = _MERGER.merge_wav_files(
        input_paths, out_path, pause_ms=payload.pause_ms, target_sample_rate=48000
    )

    merged_asset = AudioAsset(
        id=asset_id,
        project_id=script.project_id,
        generation_job_id=None,
        asset_type="merged_narration",
        storage_path=str(out_path),
        audio_format="wav",
        sample_rate=int(merged_meta["sample_rate"]),
        channels=1,
        duration_seconds=float(merged_meta["duration_seconds"]),
        size_bytes=int(merged_meta["size_bytes"]),
    )
    db.add(merged_asset)
    db.commit()

    return {
        "audio_asset_id": merged_asset.id,
        "audio_url": f"/api/v1/audio/{merged_asset.id}/file",
        "segment_count": len(input_paths),
        "duration_seconds": merged_asset.duration_seconds,
        "sample_rate": merged_asset.sample_rate,
    }
