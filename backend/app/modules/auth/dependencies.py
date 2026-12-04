from uuid import UUID

from fastapi import Depends, Header
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ForbiddenError, UnauthorizedError
from app.core.security import decode_access_token
from app.db.session import get_db
from app.modules.users.models import User
from app.modules.workspaces.models import WorkspaceMember, WorkspaceRole

_bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise UnauthorizedError("Missing bearer authentication token")

    payload = decode_access_token(credentials.credentials)
    try:
        user_id = UUID(str(payload["sub"]))
    except ValueError as exc:
        raise UnauthorizedError("Invalid token subject") from exc

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None or not user.is_active:
        raise UnauthorizedError("User account not found or inactive")
    return user


async def get_active_workspace_membership(
    x_workspace_id: UUID = Header(..., alias="X-Workspace-ID"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> WorkspaceMember:
    """Enforce workspace-level multi-tenancy by verifying user membership."""
    result = await db.execute(
        select(WorkspaceMember).where(
            WorkspaceMember.workspace_id == x_workspace_id,
            WorkspaceMember.user_id == current_user.id,
        )
    )
    membership = result.scalar_one_or_none()
    if membership is None:
        raise ForbiddenError("User does not belong to the requested workspace")
    return membership


def require_workspace_roles(*allowed_roles: WorkspaceRole):
    allowed_values = {role.value for role in allowed_roles}

    async def _role_dependency(
        membership: WorkspaceMember = Depends(get_active_workspace_membership),
    ) -> WorkspaceMember:
        if membership.role not in allowed_values:
            raise ForbiddenError(
                f"Workspace role '{membership.role}' lacks permission for this action"
            )
        return membership

    return _role_dependency
