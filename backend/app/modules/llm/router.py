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

router = APIRouter(prefix="/llm", tags=["LLM Integration"])


class LLMExecuteRequest(BaseModel):
    model_key: str = Field(default="gemini-4-hydrogen", min_length=2, max_length=150)
    prompt: str = Field(min_length=1, max_length=20_000)
    system_instruction: str | None = Field(default=None, max_length=4000)
    project_id: UUID | None = None


@router.get("/status")
async def llm_status(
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
        "module": "LLM Integration",
        "workspace_id": str(membership.workspace_id),
        "phase": 2,
        "status": "enabled",
        "execution_enabled": True,
    }


@router.post("/execute", response_model=GenerationJobRead, status_code=status.HTTP_202_ACCEPTED)
async def execute_llm_generation(
    payload: LLMExecuteRequest,
    membership: WorkspaceMember = Depends(
        require_workspace_roles(
            WorkspaceRole.OWNER,
            WorkspaceRole.ADMIN,
            WorkspaceRole.EDITOR,
        )
    ),
    _: WorkspaceMember = Depends(rate_limit("llm", max_requests=30, window_seconds=60)),
    db: AsyncSession = Depends(get_db),
) -> GenerationJobRead:
    parameters = {}
    if payload.system_instruction:
        parameters["system_instruction"] = payload.system_instruction.strip()

    job = await enqueue_generation_job(
        db,
        membership=membership,
        job_type=JobType.LLM.value,
        model_key=payload.model_key,
        prompt=payload.prompt.strip(),
        parameters=parameters,
        project_id=payload.project_id,
    )
    return GenerationJobRead.model_validate(job)
