from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppException, NotFoundError
from app.modules.ai_providers.models import (
    AIModel,
    AIProvider,
    WorkspaceProviderCredential,
)
from app.modules.billing.service import reserve_credits_for_job
from app.modules.generation_jobs.models import GenerationJob, JobStatus
from app.modules.projects.models import Project
from app.modules.workspaces.models import WorkspaceMember
from app.workers.tasks import run_generation_job


async def enqueue_generation_job(
    db: AsyncSession,
    *,
    membership: WorkspaceMember,
    job_type: str,
    model_key: str,
    prompt: str,
    parameters: dict[str, Any],
    project_id: UUID | None = None,
) -> GenerationJob:
    """Validate model, workspace project, and credentials, then enqueue a Celery generation job."""
    stmt = (
        select(AIModel, AIProvider)
        .join(AIProvider, AIModel.provider_id == AIProvider.id)
        .where(
            AIModel.model_key == model_key,
            AIModel.modality == job_type,
            AIModel.is_active.is_(True),
            AIProvider.is_enabled.is_(True),
        )
    )
    row = (await db.execute(stmt)).first()
    if row is None:
        raise NotFoundError(f"Active '{job_type}' model '{model_key}' not found in catalog")

    ai_model, provider = row

    if project_id is not None:
        proj_exists = (
            await db.execute(
                select(Project.id).where(
                    Project.id == project_id,
                    Project.workspace_id == membership.workspace_id,
                )
            )
        ).scalar_one_or_none()
        if proj_exists is None:
            raise NotFoundError("Project not found in active workspace")

    if provider.requires_api_key:
        cred = (
            await db.execute(
                select(WorkspaceProviderCredential.id).where(
                    WorkspaceProviderCredential.workspace_id == membership.workspace_id,
                    WorkspaceProviderCredential.provider_id == provider.id,
                    WorkspaceProviderCredential.is_active.is_(True),
                )
            )
        ).scalar_one_or_none()
        if cred is None:
            raise AppException(
                f"Configure an API key for provider '{provider.slug}' in Settings before running generation.",
                code="PROVIDER_KEY_MISSING",
                status_code=400,
                details={"provider_slug": provider.slug},
            )

    job = GenerationJob(
        workspace_id=membership.workspace_id,
        project_id=project_id,
        user_id=membership.user_id,
        ai_model_id=ai_model.id,
        job_type=job_type,
        status=JobStatus.QUEUED.value,
        input_payload={
            "provider_slug": provider.slug,
            "model_key": ai_model.model_key,
            "prompt": prompt,
            "parameters": parameters,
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
        job_type=job_type,
        description=f"{job_type.upper()} generation ({model_key})",
    )

    async_result = run_generation_job.delay(str(job.id))
    job.celery_task_id = async_result.id
    await db.commit()
    await db.refresh(job)
    return job
