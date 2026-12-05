from __future__ import annotations

import shutil
import uuid
from pathlib import Path

from database.schemas.models import AuditLog, Project, VoiceProfile, Workspace
from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.deps import get_db_session
from app.core.errors import NotFoundError
from app.core.security import safe_resolve_within
from app.schemas.common import ProjectCreateRequest, ProjectResponse, ProjectUpdateRequest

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
        created_at=project.created_at,
        updated_at=project.updated_at,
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
