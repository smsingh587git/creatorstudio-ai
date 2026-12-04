from uuid import UUID

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import NotFoundError
from app.db.session import get_db
from app.modules.auth.dependencies import (
    get_active_workspace_membership,
    require_workspace_roles,
)
from app.modules.projects.models import Project, ProjectStatus
from app.modules.projects.schemas import ProjectCreate, ProjectRead, ProjectUpdate
from app.modules.workspaces.models import WorkspaceMember, WorkspaceRole

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.get("", response_model=list[ProjectRead])
async def list_projects(
    membership: WorkspaceMember = Depends(get_active_workspace_membership),
    db: AsyncSession = Depends(get_db),
) -> list[ProjectRead]:
    stmt = (
        select(Project)
        .where(Project.workspace_id == membership.workspace_id)
        .order_by(Project.updated_at.desc())
    )
    projects = (await db.execute(stmt)).scalars().all()
    return [ProjectRead.model_validate(item) for item in projects]


@router.post("", response_model=ProjectRead, status_code=status.HTTP_201_CREATED)
async def create_project(
    payload: ProjectCreate,
    membership: WorkspaceMember = Depends(
        require_workspace_roles(
            WorkspaceRole.OWNER,
            WorkspaceRole.ADMIN,
            WorkspaceRole.EDITOR,
        )
    ),
    db: AsyncSession = Depends(get_db),
) -> ProjectRead:
    project = Project(
        workspace_id=membership.workspace_id,
        created_by_id=membership.user_id,
        name=payload.name.strip(),
        description=payload.description,
        project_type=payload.project_type,
        status=ProjectStatus.DRAFT.value,
        aspect_ratio=payload.aspect_ratio,
        metadata_json={},
    )
    db.add(project)
    await db.commit()
    await db.refresh(project)
    return ProjectRead.model_validate(project)


@router.get("/{project_id}", response_model=ProjectRead)
async def get_project(
    project_id: UUID,
    membership: WorkspaceMember = Depends(get_active_workspace_membership),
    db: AsyncSession = Depends(get_db),
) -> ProjectRead:
    stmt = select(Project).where(
        Project.id == project_id,
        Project.workspace_id == membership.workspace_id,
    )
    project = (await db.execute(stmt)).scalar_one_or_none()
    if project is None:
        raise NotFoundError("Project not found in active workspace")
    return ProjectRead.model_validate(project)


@router.patch("/{project_id}", response_model=ProjectRead)
async def update_project(
    project_id: UUID,
    payload: ProjectUpdate,
    membership: WorkspaceMember = Depends(
        require_workspace_roles(
            WorkspaceRole.OWNER,
            WorkspaceRole.ADMIN,
            WorkspaceRole.EDITOR,
        )
    ),
    db: AsyncSession = Depends(get_db),
) -> ProjectRead:
    stmt = select(Project).where(
        Project.id == project_id,
        Project.workspace_id == membership.workspace_id,
    )
    project = (await db.execute(stmt)).scalar_one_or_none()
    if project is None:
        raise NotFoundError("Project not found in active workspace")

    for field_name, value in payload.model_dump(exclude_unset=True).items():
        if field_name == "name" and isinstance(value, str):
            value = value.strip()
        setattr(project, field_name, value)

    await db.commit()
    await db.refresh(project)
    return ProjectRead.model_validate(project)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: UUID,
    membership: WorkspaceMember = Depends(
        require_workspace_roles(WorkspaceRole.OWNER, WorkspaceRole.ADMIN)
    ),
    db: AsyncSession = Depends(get_db),
) -> Response:
    stmt = select(Project).where(
        Project.id == project_id,
        Project.workspace_id == membership.workspace_id,
    )
    project = (await db.execute(stmt)).scalar_one_or_none()
    if project is None:
        raise NotFoundError("Project not found in active workspace")

    await db.delete(project)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
