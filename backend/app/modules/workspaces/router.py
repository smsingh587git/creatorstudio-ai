import re
from uuid import uuid4

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.modules.auth.dependencies import get_current_user
from app.modules.users.models import User
from app.modules.workspaces.models import Workspace, WorkspaceMember, WorkspaceRole
from app.modules.workspaces.schemas import WorkspaceCreate, WorkspaceRead, WorkspaceWithRoleRead

router = APIRouter(prefix="/workspaces", tags=["Workspaces"])


def _slugify(value: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return f"{cleaned or 'workspace'}-{uuid4().hex[:6]}"


@router.get("", response_model=list[WorkspaceWithRoleRead])
async def list_my_workspaces(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[WorkspaceWithRoleRead]:
    stmt = (
        select(Workspace, WorkspaceMember.role)
        .join(WorkspaceMember, WorkspaceMember.workspace_id == Workspace.id)
        .where(WorkspaceMember.user_id == current_user.id)
        .order_by(Workspace.created_at.desc())
    )
    rows = (await db.execute(stmt)).all()
    return [
        WorkspaceWithRoleRead(
            id=ws.id,
            name=ws.name,
            slug=ws.slug,
            owner_id=ws.owner_id,
            plan_tier=ws.plan_tier,
            is_active=ws.is_active,
            created_at=ws.created_at,
            role=role,
        )
        for ws, role in rows
    ]


@router.post("", response_model=WorkspaceRead, status_code=status.HTTP_201_CREATED)
async def create_workspace(
    payload: WorkspaceCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> WorkspaceRead:
    workspace = Workspace(
        name=payload.name.strip(),
        slug=_slugify(payload.name),
        owner_id=current_user.id,
        plan_tier="free",
        settings_json={},
    )
    db.add(workspace)
    await db.flush()

    db.add(
        WorkspaceMember(
            workspace_id=workspace.id,
            user_id=current_user.id,
            role=WorkspaceRole.OWNER.value,
        )
    )
    await db.commit()
    await db.refresh(workspace)
    return WorkspaceRead.model_validate(workspace)
