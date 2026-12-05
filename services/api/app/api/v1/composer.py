from __future__ import annotations

import importlib.util
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path

from database.schemas.models import (
    AudioAsset,
    AudioClip,
    AudioTrack,
    ComposerProject,
    ExportJob,
    Project,
)
from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.deps import get_db_session
from app.core.errors import NotFoundError, OVEError
from app.core.security import safe_resolve_within
from app.schemas.common import (
    AudioClipCreateRequest,
    AudioClipSchema,
    AudioClipSplitRequest,
    AudioClipUpdateRequest,
    AudioTrackCreateRequest,
    AudioTrackSchema,
    AudioTrackUpdateRequest,
    ComposerExportRequest,
    ComposerProjectCreateRequest,
    ComposerProjectSchema,
    ComposerProjectUpdateRequest,
    ComposerStitchRequest,
    ExportJobSchema,
)

_COMPOSER_PATH = Path(__file__).resolve().parents[5] / "engines" / "audio-composer" / "composer.py"
if "ove_audio_composer_engine" not in sys.modules:
    _CSPEC = importlib.util.spec_from_file_location("ove_audio_composer_engine", _COMPOSER_PATH)
    assert _CSPEC is not None and _CSPEC.loader is not None
    _CMOD = importlib.util.module_from_spec(_CSPEC)
    sys.modules["ove_audio_composer_engine"] = _CMOD
    _CSPEC.loader.exec_module(_CMOD)
_COMPOSER = sys.modules["ove_audio_composer_engine"]

router = APIRouter(prefix="/composer", tags=["composer"])


def _serialize_clip(c: AudioClip) -> AudioClipSchema:
    return AudioClipSchema(
        id=c.id,
        track_id=c.track_id,
        audio_asset_id=c.audio_asset_id,
        segment_id=c.segment_id,
        start_ms=c.start_ms,
        duration_ms=c.duration_ms,
        trim_start_ms=c.trim_start_ms,
        trim_end_ms=c.trim_end_ms,
        fade_in_ms=c.fade_in_ms,
        fade_out_ms=c.fade_out_ms,
        gain_db=c.gain_db,
        created_at=c.created_at,
    )


def _serialize_track(db: Session, t: AudioTrack) -> AudioTrackSchema:
    clips = (
        db.execute(
            select(AudioClip)
            .where(AudioClip.track_id == t.id)
            .order_by(AudioClip.start_ms.asc(), AudioClip.created_at.asc())
        )
        .scalars()
        .all()
    )
    return AudioTrackSchema(
        id=t.id,
        composer_project_id=t.composer_project_id,
        name=t.name,
        track_type=t.track_type,
        order_index=t.order_index,
        volume_db=t.volume_db,
        pan=t.pan,
        is_muted=t.is_muted,
        is_solo=t.is_solo,
        fx_chain=dict(t.fx_chain or {}),
        automation=list(t.automation or []),
        clips=[_serialize_clip(c) for c in clips],
        created_at=t.created_at,
        updated_at=t.updated_at,
    )


def _serialize_composer(db: Session, cp: ComposerProject) -> ComposerProjectSchema:
    tracks = (
        db.execute(
            select(AudioTrack)
            .where(AudioTrack.composer_project_id == cp.id)
            .order_by(AudioTrack.order_index.asc(), AudioTrack.created_at.asc())
        )
        .scalars()
        .all()
    )
    return ComposerProjectSchema(
        id=cp.id,
        project_id=cp.project_id,
        title=cp.title,
        mode=cp.mode,
        master_sample_rate=cp.master_sample_rate,
        master_lufs_target=cp.master_lufs_target,
        timeline_state=dict(cp.timeline_state or {}),
        schema_version=cp.schema_version,
        autosaved_at=cp.autosaved_at,
        tracks=[_serialize_track(db, t) for t in tracks],
        created_at=cp.created_at,
        updated_at=cp.updated_at,
    )


@router.get("/projects", response_model=list[ComposerProjectSchema])
def list_composer_projects(
    project_id: str | None = Query(default=None),
    db: Session = Depends(get_db_session),
) -> list[ComposerProjectSchema]:
    stmt = select(ComposerProject)
    if project_id:
        stmt = stmt.where(ComposerProject.project_id == project_id)
    rows = db.execute(stmt.order_by(ComposerProject.created_at.desc())).scalars().all()
    return [_serialize_composer(db, r) for r in rows]


@router.post("/projects", response_model=ComposerProjectSchema, status_code=201)
def create_composer_project(
    payload: ComposerProjectCreateRequest,
    db: Session = Depends(get_db_session),
) -> ComposerProjectSchema:
    if payload.project_id:
        proj = db.execute(
            select(Project).where(Project.id == payload.project_id)
        ).scalar_one_or_none()
        if proj is None:
            raise NotFoundError("Project", payload.project_id)

    cp = ComposerProject(
        project_id=payload.project_id,
        title=payload.title.strip(),
        mode=payload.mode,
        master_sample_rate=payload.master_sample_rate,
        master_lufs_target=payload.master_lufs_target,
        autosaved_at=datetime.now(UTC),
    )
    db.add(cp)
    db.flush()

    default_track = AudioTrack(
        composer_project_id=cp.id,
        name="Narration",
        track_type="narration",
        order_index=0,
    )
    db.add(default_track)
    db.commit()
    db.refresh(cp)
    return _serialize_composer(db, cp)


@router.get("/projects/{composer_id}", response_model=ComposerProjectSchema)
def get_composer_project(
    composer_id: str,
    db: Session = Depends(get_db_session),
) -> ComposerProjectSchema:
    cp = db.execute(
        select(ComposerProject).where(ComposerProject.id == composer_id)
    ).scalar_one_or_none()
    if cp is None:
        raise NotFoundError("ComposerProject", composer_id)
    return _serialize_composer(db, cp)


@router.patch("/projects/{composer_id}", response_model=ComposerProjectSchema)
def update_composer_project(
    composer_id: str,
    payload: ComposerProjectUpdateRequest,
    db: Session = Depends(get_db_session),
) -> ComposerProjectSchema:
    cp = db.execute(
        select(ComposerProject).where(ComposerProject.id == composer_id)
    ).scalar_one_or_none()
    if cp is None:
        raise NotFoundError("ComposerProject", composer_id)

    if payload.title is not None:
        cp.title = payload.title.strip()
    if payload.mode is not None:
        cp.mode = payload.mode
    if payload.master_sample_rate is not None:
        cp.master_sample_rate = payload.master_sample_rate
    if payload.master_lufs_target is not None:
        cp.master_lufs_target = payload.master_lufs_target
    if payload.timeline_state is not None:
        cp.timeline_state = dict(payload.timeline_state)
    cp.autosaved_at = datetime.now(UTC)

    db.commit()
    db.refresh(cp)
    return _serialize_composer(db, cp)


@router.post("/projects/{composer_id}/tracks", response_model=AudioTrackSchema, status_code=201)
def add_composer_track(
    composer_id: str,
    payload: AudioTrackCreateRequest,
    db: Session = Depends(get_db_session),
) -> AudioTrackSchema:
    cp = db.execute(
        select(ComposerProject).where(ComposerProject.id == composer_id)
    ).scalar_one_or_none()
    if cp is None:
        raise NotFoundError("ComposerProject", composer_id)

    existing_count = len(
        db.execute(select(AudioTrack).where(AudioTrack.composer_project_id == composer_id))
        .scalars()
        .all()
    )
    track = AudioTrack(
        composer_project_id=composer_id,
        name=payload.name.strip(),
        track_type=payload.track_type,
        order_index=payload.order_index if payload.order_index is not None else existing_count,
        volume_db=payload.volume_db,
        pan=payload.pan,
    )
    db.add(track)
    cp.autosaved_at = datetime.now(UTC)
    db.commit()
    db.refresh(track)
    return _serialize_track(db, track)


@router.patch("/tracks/{track_id}", response_model=AudioTrackSchema)
def update_composer_track(
    track_id: str,
    payload: AudioTrackUpdateRequest,
    db: Session = Depends(get_db_session),
) -> AudioTrackSchema:
    track = db.execute(select(AudioTrack).where(AudioTrack.id == track_id)).scalar_one_or_none()
    if track is None:
        raise NotFoundError("AudioTrack", track_id)

    if payload.name is not None:
        track.name = payload.name.strip()
    if payload.order_index is not None:
        track.order_index = payload.order_index
    if payload.volume_db is not None:
        track.volume_db = payload.volume_db
    if payload.pan is not None:
        track.pan = payload.pan
    if payload.is_muted is not None:
        track.is_muted = payload.is_muted
    if payload.is_solo is not None:
        track.is_solo = payload.is_solo
    if payload.fx_chain is not None:
        track.fx_chain = dict(payload.fx_chain)
    if payload.automation is not None:
        track.automation = list(payload.automation)

    db.commit()
    db.refresh(track)
    return _serialize_track(db, track)


@router.post("/tracks/{track_id}/clips", response_model=AudioClipSchema, status_code=201)
def add_composer_clip(
    track_id: str,
    payload: AudioClipCreateRequest,
    db: Session = Depends(get_db_session),
) -> AudioClipSchema:
    track = db.execute(select(AudioTrack).where(AudioTrack.id == track_id)).scalar_one_or_none()
    if track is None:
        raise NotFoundError("AudioTrack", track_id)

    asset = db.execute(
        select(AudioAsset).where(AudioAsset.id == payload.audio_asset_id)
    ).scalar_one_or_none()
    if asset is None:
        raise NotFoundError("AudioAsset", payload.audio_asset_id)

    asset_ms = max(1, int(round(asset.duration_seconds * 1000)))
    end_ms = min(asset_ms, payload.trim_end_ms) if payload.trim_end_ms else asset_ms
    dur_ms = max(1, end_ms - payload.trim_start_ms)

    if payload.start_ms is not None:
        start_ms = payload.start_ms
    else:
        existing_clips = (
            db.execute(select(AudioClip).where(AudioClip.track_id == track_id)).scalars().all()
        )
        start_ms = max((c.start_ms + c.duration_ms for c in existing_clips), default=0)

    clip = AudioClip(
        track_id=track_id,
        audio_asset_id=asset.id,
        segment_id=payload.segment_id,
        start_ms=start_ms,
        duration_ms=dur_ms,
        trim_start_ms=payload.trim_start_ms,
        trim_end_ms=payload.trim_end_ms,
        fade_in_ms=payload.fade_in_ms,
        fade_out_ms=payload.fade_out_ms,
        gain_db=payload.gain_db,
    )
    db.add(clip)
    db.commit()
    db.refresh(clip)
    return _serialize_clip(clip)


@router.patch("/clips/{clip_id}", response_model=AudioClipSchema)
def update_composer_clip(
    clip_id: str,
    payload: AudioClipUpdateRequest,
    db: Session = Depends(get_db_session),
) -> AudioClipSchema:
    clip = db.execute(select(AudioClip).where(AudioClip.id == clip_id)).scalar_one_or_none()
    if clip is None:
        raise NotFoundError("AudioClip", clip_id)

    if payload.start_ms is not None:
        clip.start_ms = payload.start_ms
    if payload.trim_start_ms is not None:
        clip.trim_start_ms = payload.trim_start_ms
    if payload.trim_end_ms is not None:
        clip.trim_end_ms = payload.trim_end_ms
    if payload.fade_in_ms is not None:
        clip.fade_in_ms = payload.fade_in_ms
    if payload.fade_out_ms is not None:
        clip.fade_out_ms = payload.fade_out_ms
    if payload.gain_db is not None:
        clip.gain_db = payload.gain_db

    db.commit()
    db.refresh(clip)
    return _serialize_clip(clip)


@router.delete("/clips/{clip_id}", status_code=204)
def delete_composer_clip(clip_id: str, db: Session = Depends(get_db_session)) -> None:
    clip = db.execute(select(AudioClip).where(AudioClip.id == clip_id)).scalar_one_or_none()
    if clip is None:
        raise NotFoundError("AudioClip", clip_id)
    db.delete(clip)
    db.commit()


@router.post("/clips/{clip_id}/split", response_model=list[AudioClipSchema], status_code=201)
def split_composer_clip(
    clip_id: str,
    payload: AudioClipSplitRequest,
    db: Session = Depends(get_db_session),
) -> list[AudioClipSchema]:
    clip = db.execute(select(AudioClip).where(AudioClip.id == clip_id)).scalar_one_or_none()
    if clip is None:
        raise NotFoundError("AudioClip", clip_id)

    offset = payload.split_offset_ms
    if offset >= clip.duration_ms:
        raise OVEError(
            code="INVALID_SPLIT_OFFSET",
            message=(
                f"split_offset_ms ({offset}) must be less than clip duration ({clip.duration_ms})."
            ),
            status_code=422,
        )

    orig_trim_end = clip.trim_end_ms
    split_point_in_asset = clip.trim_start_ms + offset
    second_duration = clip.duration_ms - offset

    clip.duration_ms = offset
    clip.trim_end_ms = split_point_in_asset

    second = AudioClip(
        track_id=clip.track_id,
        audio_asset_id=clip.audio_asset_id,
        segment_id=clip.segment_id,
        start_ms=clip.start_ms + offset,
        duration_ms=second_duration,
        trim_start_ms=split_point_in_asset,
        trim_end_ms=orig_trim_end,
        fade_in_ms=0,
        fade_out_ms=clip.fade_out_ms,
        gain_db=clip.gain_db,
    )
    clip.fade_out_ms = 0
    db.add(second)
    db.commit()
    db.refresh(clip)
    db.refresh(second)
    return [_serialize_clip(clip), _serialize_clip(second)]


@router.post("/projects/{composer_id}/stitch", response_model=ComposerProjectSchema)
def stitch_composer_clips(
    composer_id: str,
    payload: ComposerStitchRequest,
    db: Session = Depends(get_db_session),
) -> ComposerProjectSchema:
    cp = db.execute(
        select(ComposerProject).where(ComposerProject.id == composer_id)
    ).scalar_one_or_none()
    if cp is None:
        raise NotFoundError("ComposerProject", composer_id)

    tracks = (
        db.execute(
            select(AudioTrack)
            .where(AudioTrack.composer_project_id == composer_id)
            .order_by(AudioTrack.order_index.asc())
        )
        .scalars()
        .all()
    )
    if not tracks:
        raise NotFoundError("AudioTrack", composer_id)

    target_track = next((t for t in tracks if t.id == payload.track_id), None) or tracks[0]
    clips = (
        db.execute(
            select(AudioClip)
            .where(AudioClip.track_id == target_track.id)
            .order_by(AudioClip.start_ms.asc(), AudioClip.created_at.asc())
        )
        .scalars()
        .all()
    )
    clip_map = {c.id: c for c in clips}
    ordered = (
        [clip_map[cid] for cid in payload.clip_ids if cid in clip_map]
        if payload.clip_ids
        else clips
    )

    cursor_ms = 0
    for c in ordered:
        c.start_ms = cursor_ms
        cursor_ms += max(1, c.duration_ms) + payload.silence_gap_ms

    cp.autosaved_at = datetime.now(UTC)
    db.commit()
    db.refresh(cp)
    return _serialize_composer(db, cp)


@router.post("/projects/{composer_id}/export", response_model=ExportJobSchema, status_code=201)
def export_composer_project(
    composer_id: str,
    payload: ComposerExportRequest,
    request: Request,
    db: Session = Depends(get_db_session),
) -> ExportJobSchema:
    cp = db.execute(
        select(ComposerProject).where(ComposerProject.id == composer_id)
    ).scalar_one_or_none()
    if cp is None:
        raise NotFoundError("ComposerProject", composer_id)

    storage_paths = request.app.state.storage_paths
    tracks = (
        db.execute(
            select(AudioTrack)
            .where(AudioTrack.composer_project_id == composer_id)
            .order_by(AudioTrack.order_index.asc())
        )
        .scalars()
        .all()
    )

    track_specs = []
    for t in tracks:
        clips = (
            db.execute(
                select(AudioClip)
                .where(AudioClip.track_id == t.id)
                .order_by(AudioClip.start_ms.asc())
            )
            .scalars()
            .all()
        )
        clip_specs = []
        for c in clips:
            asset = db.execute(
                select(AudioAsset).where(AudioAsset.id == c.audio_asset_id)
            ).scalar_one_or_none()
            if asset is None:
                continue
            src = safe_resolve_within(storage_paths.root, asset.storage_path)
            clip_specs.append(
                _COMPOSER.ClipSpec(
                    clip_id=c.id,
                    source_path=src,
                    start_ms=c.start_ms,
                    trim_start_ms=c.trim_start_ms,
                    trim_end_ms=c.trim_end_ms,
                    fade_in_ms=c.fade_in_ms,
                    fade_out_ms=c.fade_out_ms,
                    gain_db=c.gain_db,
                )
            )
        track_specs.append(
            _COMPOSER.TrackSpec(
                track_id=t.id,
                name=t.name,
                track_type=t.track_type,
                volume_db=t.volume_db,
                pan=t.pan,
                is_muted=t.is_muted,
                is_solo=t.is_solo,
                fx_chain=dict(t.fx_chain or {}),
                automation=list(t.automation or []),
                clips=clip_specs,
            )
        )

    out_asset_id = str(uuid.uuid4())
    ext = payload.output_format.lower().strip()
    target_dir = (
        storage_paths.projects / cp.project_id / "audio" if cp.project_id else storage_paths.exports
    )
    out_path = target_dir / f"composer_{out_asset_id}.{ext}"

    try:
        render_meta = _COMPOSER.render_composer_project(
            track_specs,
            out_path,
            output_format=ext,
            target_sample_rate=cp.master_sample_rate,
            leading_silence_ms=payload.leading_silence_ms,
            trailing_silence_ms=payload.trailing_silence_ms,
            master_lufs_target=cp.master_lufs_target if payload.normalize_loudness else None,
            export_scope=payload.export_scope,
            per_track_dir=target_dir,
        )
    except ValueError as exc:
        raise OVEError(code="INVALID_COMPOSER_EXPORT", message=str(exc), status_code=422) from exc

    asset = AudioAsset(
        id=out_asset_id,
        project_id=cp.project_id,
        generation_job_id=None,
        asset_type="composer_mix_export",
        storage_path=str(out_path),
        audio_format=str(render_meta["audio_format"]),
        sample_rate=int(render_meta["sample_rate"]),
        channels=1,
        duration_seconds=float(render_meta["duration_seconds"]),
        size_bytes=int(render_meta["size_bytes"]),
    )
    db.add(asset)
    output_asset_ids = [out_asset_id]

    for pt in render_meta.get("per_track_outputs", []):
        pt_id = str(uuid.uuid4())
        pt_asset = AudioAsset(
            id=pt_id,
            project_id=cp.project_id,
            generation_job_id=None,
            asset_type="composer_track_export",
            storage_path=str(pt["path"]),
            audio_format=str(render_meta["audio_format"]),
            sample_rate=int(render_meta["sample_rate"]),
            channels=1,
            duration_seconds=float(pt["duration_seconds"]),
            size_bytes=int(pt["size_bytes"]),
        )
        db.add(pt_asset)
        output_asset_ids.append(pt_id)

    export_job = ExportJob(
        project_id=cp.project_id,
        composer_project_id=cp.id,
        export_scope=payload.export_scope,
        output_format=ext,
        status="completed",
        output_asset_ids=output_asset_ids,
        loudness_report=dict(render_meta["loudness_report"]),
        completed_at=datetime.now(UTC),
    )
    db.add(export_job)
    db.commit()
    db.refresh(export_job)

    return ExportJobSchema(
        id=export_job.id,
        project_id=export_job.project_id,
        composer_project_id=export_job.composer_project_id,
        export_scope=export_job.export_scope,
        output_format=export_job.output_format,
        status=export_job.status,
        output_asset_ids=list(export_job.output_asset_ids or []),
        loudness_report=dict(export_job.loudness_report or {}),
        error_message=export_job.error_message,
        created_at=export_job.created_at,
        completed_at=export_job.completed_at,
    )


@router.post("/projects/{composer_id}/meter")
def meter_composer_project(
    composer_id: str,
    request: Request,
    db: Session = Depends(get_db_session),
) -> dict[str, float]:
    cp = db.execute(
        select(ComposerProject).where(ComposerProject.id == composer_id)
    ).scalar_one_or_none()
    if cp is None:
        raise NotFoundError("ComposerProject", composer_id)

    storage_paths = request.app.state.storage_paths
    tracks = (
        db.execute(
            select(AudioTrack)
            .where(AudioTrack.composer_project_id == composer_id)
            .order_by(AudioTrack.order_index.asc())
        )
        .scalars()
        .all()
    )
    track_specs = []
    for t in tracks:
        clips = (
            db.execute(
                select(AudioClip)
                .where(AudioClip.track_id == t.id)
                .order_by(AudioClip.start_ms.asc())
            )
            .scalars()
            .all()
        )
        clip_specs = []
        for c in clips:
            asset = db.execute(
                select(AudioAsset).where(AudioAsset.id == c.audio_asset_id)
            ).scalar_one_or_none()
            if asset is None:
                continue
            src = safe_resolve_within(storage_paths.root, asset.storage_path)
            clip_specs.append(
                _COMPOSER.ClipSpec(
                    clip_id=c.id,
                    source_path=src,
                    start_ms=c.start_ms,
                    trim_start_ms=c.trim_start_ms,
                    trim_end_ms=c.trim_end_ms,
                    fade_in_ms=c.fade_in_ms,
                    fade_out_ms=c.fade_out_ms,
                    gain_db=c.gain_db,
                )
            )
        track_specs.append(
            _COMPOSER.TrackSpec(
                track_id=t.id,
                name=t.name,
                track_type=t.track_type,
                volume_db=t.volume_db,
                pan=t.pan,
                is_muted=t.is_muted,
                is_solo=t.is_solo,
                fx_chain=dict(t.fx_chain or {}),
                automation=list(t.automation or []),
                clips=clip_specs,
            )
        )

    try:
        _mix, _track_bufs, loudness = _COMPOSER.render_composer_buffers(
            track_specs,
            target_sample_rate=cp.master_sample_rate,
        )
    except ValueError as exc:
        raise OVEError(code="INVALID_COMPOSER_METER", message=str(exc), status_code=422) from exc
    return dict(loudness)
