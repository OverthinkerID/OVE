from __future__ import annotations

import shutil
import uuid
from pathlib import Path

from database.schemas.models import (
    AuditLog,
    ComposerProject,
    DirectionProfile,
    Project,
    ProjectVersion,
    Script,
    VoiceProfile,
    Workspace,
)
from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.deps import get_db_session
from app.core.errors import NotFoundError
from app.core.security import safe_resolve_within
from app.schemas.common import (
    ProjectCreateRequest,
    ProjectResponse,
    ProjectUpdateRequest,
    ProjectVersionCreateRequest,
    ProjectVersionResponse,
)

router = APIRouter(prefix="/projects", tags=["projects"])


def _serialize_project(project: Project) -> ProjectResponse:
    return ProjectResponse(
        id=project.id,
        workspace_id=project.workspace_id,
        title=project.title,
        description=project.description,
        language=project.language,
        default_voice_profile_id=project.default_voice_profile_id,
        storage_dir=project.storage_dir,
        status=project.status,
        schema_version=project.schema_version,
        created_at=project.created_at,
        updated_at=project.updated_at,
    )


def _serialize_version(ver: ProjectVersion) -> ProjectVersionResponse:
    return ProjectVersionResponse(
        id=ver.id,
        project_id=ver.project_id,
        version_number=ver.version_number,
        trigger_type=ver.trigger_type,
        schema_version=ver.schema_version,
        summary=ver.summary,
        snapshot_payload=dict(ver.snapshot_payload or {}),
        created_at=ver.created_at,
    )


def _validate_default_voice(db: Session, voice_id: str | None) -> None:
    if not voice_id:
        return
    voice = db.execute(select(VoiceProfile).where(VoiceProfile.id == voice_id)).scalar_one_or_none()
    if voice is None:
        raise NotFoundError("VoiceProfile", voice_id)


@router.get("", response_model=list[ProjectResponse])
def list_projects(db: Session = Depends(get_db_session)) -> list[ProjectResponse]:
    projects = db.execute(select(Project).order_by(Project.created_at.desc())).scalars().all()
    return [_serialize_project(p) for p in projects]


@router.post("", response_model=ProjectResponse, status_code=201)
def create_project(
    payload: ProjectCreateRequest,
    request: Request,
    db: Session = Depends(get_db_session),
) -> ProjectResponse:
    _validate_default_voice(db, payload.default_voice_profile_id)
    workspace = db.execute(select(Workspace).where(Workspace.is_default.is_(True))).scalar_one()
    project_id = str(uuid.uuid4())
    storage_paths = request.app.state.storage_paths
    project_dir: Path = safe_resolve_within(storage_paths.projects, project_id)
    for sub in ("scripts", "segments", "audio"):
        (project_dir / sub).mkdir(parents=True, exist_ok=True)

    project = Project(
        id=project_id,
        workspace_id=workspace.id,
        title=payload.title.strip(),
        description=payload.description,
        language=payload.language,
        default_voice_profile_id=payload.default_voice_profile_id,
        storage_dir=str(project_dir),
        status="active",
        schema_version="1.0.0",
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return _serialize_project(project)


@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(project_id: str, db: Session = Depends(get_db_session)) -> ProjectResponse:
    project = db.execute(select(Project).where(Project.id == project_id)).scalar_one_or_none()
    if project is None:
        raise NotFoundError("Project", project_id)
    return _serialize_project(project)


@router.patch("/{project_id}", response_model=ProjectResponse)
def update_project(
    project_id: str,
    payload: ProjectUpdateRequest,
    db: Session = Depends(get_db_session),
) -> ProjectResponse:
    project = db.execute(select(Project).where(Project.id == project_id)).scalar_one_or_none()
    if project is None:
        raise NotFoundError("Project", project_id)

    if payload.default_voice_profile_id is not None:
        _validate_default_voice(db, payload.default_voice_profile_id or None)
        project.default_voice_profile_id = payload.default_voice_profile_id or None
    if payload.title is not None:
        project.title = payload.title.strip()
    if payload.description is not None:
        project.description = payload.description.strip() or None
    if payload.language is not None:
        project.language = payload.language
    if payload.status is not None:
        project.status = payload.status

    db.commit()
    db.refresh(project)
    return _serialize_project(project)


@router.delete("/{project_id}", status_code=204)
def delete_project(
    project_id: str,
    request: Request,
    db: Session = Depends(get_db_session),
) -> None:
    project = db.execute(select(Project).where(Project.id == project_id)).scalar_one_or_none()
    if project is None:
        raise NotFoundError("Project", project_id)

    project_dir = safe_resolve_within(request.app.state.storage_paths.projects, project.id)
    db.add(
        AuditLog(
            action="project.deleted",
            resource_type="project",
            resource_id=project.id,
            details={"title": project.title},
        )
    )
    db.delete(project)
    db.commit()

    if project_dir.exists():
        shutil.rmtree(project_dir, ignore_errors=True)


@router.get("/{project_id}/versions", response_model=list[ProjectVersionResponse])
def list_project_versions(
    project_id: str,
    db: Session = Depends(get_db_session),
) -> list[ProjectVersionResponse]:
    project = db.execute(select(Project).where(Project.id == project_id)).scalar_one_or_none()
    if project is None:
        raise NotFoundError("Project", project_id)
    versions = (
        db.execute(
            select(ProjectVersion)
            .where(ProjectVersion.project_id == project_id)
            .order_by(ProjectVersion.version_number.desc())
        )
        .scalars()
        .all()
    )
    return [_serialize_version(v) for v in versions]


@router.post("/{project_id}/versions", response_model=ProjectVersionResponse, status_code=201)
def create_project_version(
    project_id: str,
    payload: ProjectVersionCreateRequest,
    db: Session = Depends(get_db_session),
) -> ProjectVersionResponse:
    project = db.execute(select(Project).where(Project.id == project_id)).scalar_one_or_none()
    if project is None:
        raise NotFoundError("Project", project_id)

    existing = (
        db.execute(
            select(ProjectVersion)
            .where(ProjectVersion.project_id == project_id)
            .order_by(ProjectVersion.version_number.desc())
        )
        .scalars()
        .first()
    )
    next_ver = (existing.version_number + 1) if existing else 1

    scripts = db.execute(select(Script).where(Script.project_id == project_id)).scalars().all()
    directions = (
        db.execute(select(DirectionProfile).where(DirectionProfile.project_id == project_id))
        .scalars()
        .all()
    )
    composers = (
        db.execute(select(ComposerProject).where(ComposerProject.project_id == project_id))
        .scalars()
        .all()
    )

    snapshot = {
        "project": {
            "title": project.title,
            "description": project.description,
            "language": project.language,
            "default_voice_profile_id": project.default_voice_profile_id,
            "status": project.status,
            "schema_version": project.schema_version,
        },
        "script_ids": [s.id for s in scripts],
        "direction_profile_ids": [d.id for d in directions],
        "composer_project_ids": [c.id for c in composers],
    }

    version = ProjectVersion(
        project_id=project_id,
        version_number=next_ver,
        trigger_type=payload.trigger_type,
        schema_version=project.schema_version,
        summary=payload.summary or f"Snapshot v{next_ver} ({payload.trigger_type})",
        snapshot_payload=snapshot,
    )
    db.add(version)
    db.add(
        AuditLog(
            action="project.version_saved",
            resource_type="project",
            resource_id=project_id,
            details={"version_number": next_ver, "trigger_type": payload.trigger_type},
        )
    )
    db.commit()
    db.refresh(version)
    return _serialize_version(version)


@router.post("/{project_id}/versions/{version_id}/restore", response_model=ProjectResponse)
def restore_project_version(
    project_id: str,
    version_id: str,
    db: Session = Depends(get_db_session),
) -> ProjectResponse:
    project = db.execute(select(Project).where(Project.id == project_id)).scalar_one_or_none()
    if project is None:
        raise NotFoundError("Project", project_id)

    version = db.execute(
        select(ProjectVersion).where(
            ProjectVersion.id == version_id,
            ProjectVersion.project_id == project_id,
        )
    ).scalar_one_or_none()
    if version is None:
        raise NotFoundError("ProjectVersion", version_id)

    snap_proj = dict((version.snapshot_payload or {}).get("project") or {})
    if "title" in snap_proj:
        project.title = str(snap_proj["title"])
    if "description" in snap_proj:
        project.description = snap_proj["description"]
    if "language" in snap_proj:
        project.language = str(snap_proj["language"])
    if "default_voice_profile_id" in snap_proj:
        project.default_voice_profile_id = snap_proj["default_voice_profile_id"]
    if "status" in snap_proj:
        project.status = str(snap_proj["status"])

    db.add(
        AuditLog(
            action="project.version_restored",
            resource_type="project",
            resource_id=project_id,
            details={"version_id": version_id, "version_number": version.version_number},
        )
    )
    db.commit()
    db.refresh(project)
    return _serialize_project(project)
