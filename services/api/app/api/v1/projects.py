from __future__ import annotations

import uuid
from pathlib import Path

from database.schemas.models import Project, Workspace
from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.deps import get_db_session
from app.core.errors import NotFoundError
from app.schemas.common import ProjectCreateRequest, ProjectResponse

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("", response_model=list[ProjectResponse])
def list_projects(db: Session = Depends(get_db_session)) -> list[ProjectResponse]:
    projects = db.execute(select(Project).order_by(Project.created_at.desc())).scalars().all()
    return [
        ProjectResponse(
            id=p.id,
            workspace_id=p.workspace_id,
            title=p.title,
            description=p.description,
            language=p.language,
            default_voice_profile_id=p.default_voice_profile_id,
            storage_dir=p.storage_dir,
            status=p.status,
            created_at=p.created_at,
            updated_at=p.updated_at,
        )
        for p in projects
    ]


@router.post("", response_model=ProjectResponse, status_code=201)
def create_project(
    payload: ProjectCreateRequest,
    request: Request,
    db: Session = Depends(get_db_session),
) -> ProjectResponse:
    workspace = db.execute(select(Workspace).where(Workspace.is_default.is_(True))).scalar_one()
    project_id = str(uuid.uuid4())
    storage_paths = request.app.state.storage_paths
    project_dir: Path = storage_paths.projects / project_id
    for sub in ("scripts", "segments", "audio"):
        (project_dir / sub).mkdir(parents=True, exist_ok=True)

    project = Project(
        id=project_id,
        workspace_id=workspace.id,
        title=payload.title,
        description=payload.description,
        language=payload.language,
        default_voice_profile_id=payload.default_voice_profile_id,
        storage_dir=str(project_dir),
        status="active",
    )
    db.add(project)
    db.commit()
    db.refresh(project)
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


@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(project_id: str, db: Session = Depends(get_db_session)) -> ProjectResponse:
    project = db.execute(select(Project).where(Project.id == project_id)).scalar_one_or_none()
    if project is None:
        raise NotFoundError("Project", project_id)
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
