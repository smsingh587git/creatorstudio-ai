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

router = APIRouter(prefix="/audio-generation", tags=["Audio Generation"])


class AudioExecuteRequest(BaseModel):
    model_key: str = Field(default="gemini-3.8-flash-tts", min_length=2, max_length=150)
    prompt: str = Field(min_length=1, max_length=8000)
    voice: str | None = Field(default="Kore", max_length=120)
    style: str | None = Field(default=None, max_length=300)
    project_id: UUID | None = None


@router.get("/status")
async def audio_generation_status(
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
        "module": "Audio Generation",
        "workspace_id": str(membership.workspace_id),
        "phase": 3,
        "status": "enabled",
        "execution_enabled": True,
    }


@router.post("/execute", response_model=GenerationJobRead, status_code=status.HTTP_202_ACCEPTED)
async def execute_audio_generation(
    payload: AudioExecuteRequest,
    membership: WorkspaceMember = Depends(
        require_workspace_roles(
            WorkspaceRole.OWNER,
            WorkspaceRole.ADMIN,
            WorkspaceRole.EDITOR,
        )
    ),
    _: WorkspaceMember = Depends(rate_limit("audio_generation", max_requests=25, window_seconds=60)),
    db: AsyncSession = Depends(get_db),
) -> GenerationJobRead:
    parameters: dict[str, str] = {}
    if payload.voice:
        parameters["voice"] = payload.voice.strip()
    if payload.style:
        parameters["style"] = payload.style.strip()

    job = await enqueue_generation_job(
        db,
        membership=membership,
        job_type=JobType.AUDIO.value,
        model_key=payload.model_key,
        prompt=payload.prompt.strip(),
        parameters=parameters,
        project_id=payload.project_id,
    )
    return GenerationJobRead.model_validate(job)
