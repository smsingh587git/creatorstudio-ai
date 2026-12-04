from uuid import UUID

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import NotFoundError
from app.core.rate_limit import rate_limit
from app.db.session import get_db
from app.modules.assets.models import Asset
from app.modules.auth.dependencies import require_workspace_roles
from app.modules.generation_jobs.models import JobType
from app.modules.generation_jobs.schemas import GenerationJobRead
from app.modules.generation_jobs.service import enqueue_generation_job
from app.modules.workspaces.models import WorkspaceMember, WorkspaceRole

router = APIRouter(prefix="/video-generation", tags=["Video Generation"])


class VideoExecuteRequest(BaseModel):
    model_key: str = Field(default="gemini-omni-1.2-flash", min_length=2, max_length=150)
    prompt: str = Field(min_length=1, max_length=8000)
    aspect_ratio: str = Field(default="16:9", pattern="^(16:9|9:16)$")
    duration_seconds: int = Field(default=10, ge=3, le=15)
    resolution: str = Field(default="720p", pattern="^(360p|720p|1080p)$")
    first_frame_asset_id: UUID | None = None
    project_id: UUID | None = None


@router.get("/status")
async def video_generation_status(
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
        "module": "Video Generation",
        "workspace_id": str(membership.workspace_id),
        "phase": 4,
        "status": "enabled",
        "execution_enabled": True,
    }


@router.post("/execute", response_model=GenerationJobRead, status_code=status.HTTP_202_ACCEPTED)
async def execute_video_generation(
    payload: VideoExecuteRequest,
    membership: WorkspaceMember = Depends(
        require_workspace_roles(
            WorkspaceRole.OWNER,
            WorkspaceRole.ADMIN,
            WorkspaceRole.EDITOR,
        )
    ),
    _: WorkspaceMember = Depends(rate_limit("video_generation", max_requests=15, window_seconds=60)),
    db: AsyncSession = Depends(get_db),
) -> GenerationJobRead:
    parameters: dict[str, object] = {
        "aspect_ratio": payload.aspect_ratio,
        "duration_seconds": payload.duration_seconds,
        "resolution": payload.resolution,
    }
    if payload.first_frame_asset_id is not None:
        asset_ok = (
            await db.execute(
                select(Asset.id).where(
                    Asset.id == payload.first_frame_asset_id,
                    Asset.workspace_id == membership.workspace_id,
                )
            )
        ).scalar_one_or_none()
        if asset_ok is None:
            raise NotFoundError("First frame asset not found in active workspace")
        parameters["first_frame_asset_id"] = str(payload.first_frame_asset_id)

    job = await enqueue_generation_job(
        db,
        membership=membership,
        job_type=JobType.VIDEO.value,
        model_key=payload.model_key,
        prompt=payload.prompt.strip(),
        parameters=parameters,
        project_id=payload.project_id,
    )
    return GenerationJobRead.model_validate(job)
