from uuid import UUID

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.errors import AppException, NotFoundError
from app.core.rate_limit import rate_limit
from app.db.session import get_db
from app.modules.auth.dependencies import require_workspace_roles
from app.modules.billing.service import reserve_credits_for_job
from app.modules.generation_jobs.models import GenerationJob, JobStatus, JobType
from app.modules.generation_jobs.schemas import GenerationJobRead
from app.modules.storyboards.models import Storyboard
from app.modules.workspaces.models import WorkspaceMember, WorkspaceRole
from app.workers.tasks import render_storyboard_job

router = APIRouter(prefix="/rendering", tags=["Rendering"])


class RenderExecuteRequest(BaseModel):
    storyboard_id: UUID
    fps: int = 30


@router.get("/status")
async def rendering_status(
    membership: WorkspaceMember = Depends(
        require_workspace_roles(
            WorkspaceRole.OWNER,
            WorkspaceRole.ADMIN,
            WorkspaceRole.EDITOR,
            WorkspaceRole.VIEWER,
        )
    ),
) -> dict[str, object]:
    return {
        "module": "Rendering",
        "workspace_id": str(membership.workspace_id),
        "phase": 4,
        "status": "enabled",
        "execution_enabled": True,
    }


@router.post("/execute", response_model=GenerationJobRead, status_code=status.HTTP_202_ACCEPTED)
async def execute_storyboard_render(
    payload: RenderExecuteRequest,
    membership: WorkspaceMember = Depends(
        require_workspace_roles(
            WorkspaceRole.OWNER,
            WorkspaceRole.ADMIN,
            WorkspaceRole.EDITOR,
        )
    ),
    _: WorkspaceMember = Depends(rate_limit("rendering", max_requests=20, window_seconds=60)),
    db: AsyncSession = Depends(get_db),
) -> GenerationJobRead:
    storyboard = (
        await db.execute(
            select(Storyboard)
            .options(selectinload(Storyboard.scenes))
            .where(
                Storyboard.id == payload.storyboard_id,
                Storyboard.workspace_id == membership.workspace_id,
            )
        )
    ).scalar_one_or_none()
    if storyboard is None:
        raise NotFoundError("Storyboard not found in active workspace")

    if not storyboard.scenes:
        raise AppException(
            "Add at least one scene to the storyboard before rendering MP4.",
            code="STORYBOARD_EMPTY",
            status_code=400,
        )

    job = GenerationJob(
        workspace_id=membership.workspace_id,
        project_id=storyboard.project_id,
        user_id=membership.user_id,
        ai_model_id=None,
        job_type=JobType.RENDER.value,
        status=JobStatus.QUEUED.value,
        input_payload={
            "storyboard_id": str(storyboard.id),
            "title": storyboard.title,
            "aspect_ratio": storyboard.aspect_ratio,
            "fps": max(24, min(payload.fps, 60)),
        },
        output_payload={},
    )
    db.add(job)
    await db.flush()

    await reserve_credits_for_job(
        db,
        workspace_id=membership.workspace_id,
        user_id=membership.user_id,
        job_id=job.id,
        job_type=JobType.RENDER.value,
        description=f"Remotion storyboard render ({storyboard.title})",
    )

    async_result = render_storyboard_job.delay(str(job.id))
    job.celery_task_id = async_result.id
    await db.commit()
    await db.refresh(job)
    return GenerationJobRead.model_validate(job)
