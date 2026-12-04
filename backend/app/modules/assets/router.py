from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.modules.assets.models import Asset
from app.modules.assets.schemas import AssetRead
from app.modules.auth.dependencies import get_active_workspace_membership
from app.modules.workspaces.models import WorkspaceMember

router = APIRouter(prefix="/assets", tags=["Assets"])


@router.get("", response_model=list[AssetRead])
async def list_assets(
    membership: WorkspaceMember = Depends(get_active_workspace_membership),
    db: AsyncSession = Depends(get_db),
) -> list[AssetRead]:
    stmt = (
        select(Asset)
        .where(Asset.workspace_id == membership.workspace_id)
        .order_by(Asset.created_at.desc())
        .limit(50)
    )
    assets = (await db.execute(stmt)).scalars().all()
    return [AssetRead.model_validate(item) for item in assets]
