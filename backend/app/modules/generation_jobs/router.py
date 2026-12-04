from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.modules.auth.dependencies import get_active_workspace_membership
from app.modules.generation_jobs.models import GenerationJob
from app.modules.generation_jobs.schemas import GenerationJobRead
from app.modules.workspaces.models import WorkspaceMember

router = APIRouter(prefix="/generation-jobs", tags=["Generation Jobs"])


@router.get("", response_model=list[GenerationJobRead])
async def list_generation_jobs(
    membership: WorkspaceMember = Depends(get_active_workspace_membership),
    db: AsyncSession = Depends(get_db),
) -> list[GenerationJobRead]:
    stmt = (
        select(GenerationJob)
        .where(GenerationJob.workspace_id == membership.workspace_id)
        .order_by(GenerationJob.created_at.desc())
        .limit(50)
    )
    jobs = (await db.execute(stmt)).scalars().all()
    return [GenerationJobRead.model_validate(item) for item in jobs]
