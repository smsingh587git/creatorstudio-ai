from uuid import UUID

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.rate_limit import rate_limit
from app.db.session import get_db
from app.modules.auth.dependencies import require_workspace_roles
from app.modules.generation_jobs.models import JobType
from app.modules.generation_jobs.schemas import GenerationJobRead
from app.modules.generation_jobs.service import enqueue_generation_job
from app.modules.workspaces.models import WorkspaceMember, WorkspaceRole

router = APIRouter(prefix="/image-generation", tags=["Image Generation"])


class ImageExecuteRequest(BaseModel):
    model_key: str = Field(default="gemini-nano-banana-2.1", min_length=2, max_length=150)
    prompt: str = Field(min_length=1, max_length=8000)
    aspect_ratio: str = Field(default="1:1", pattern="^(1:1|16:9|9:16|3:4|4:3)$")
    project_id: UUID | None = None


@router.get("/status")
async def image_generation_status(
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
        "module": "Image Generation",
        "workspace_id": str(membership.workspace_id),
        "phase": 2,
        "status": "enabled",
        "execution_enabled": True,
    }


@router.post("/execute", response_model=GenerationJobRead, status_code=status.HTTP_202_ACCEPTED)
async def execute_image_generation(
    payload: ImageExecuteRequest,
    membership: WorkspaceMember = Depends(
        require_workspace_roles(
            WorkspaceRole.OWNER,
            WorkspaceRole.ADMIN,
            WorkspaceRole.EDITOR,
        )
    ),
    _: WorkspaceMember = Depends(rate_limit("image_generation", max_requests=25, window_seconds=60)),
    db: AsyncSession = Depends(get_db),
) -> GenerationJobRead:
    job = await enqueue_generation_job(
        db,
        membership=membership,
        job_type=JobType.IMAGE.value,
        model_key=payload.model_key,
        prompt=payload.prompt.strip(),
        parameters={"aspect_ratio": payload.aspect_ratio},
        project_id=payload.project_id,
    )
    return GenerationJobRead.model_validate(job)
