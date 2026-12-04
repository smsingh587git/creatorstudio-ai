from uuid import UUID

from botocore.exceptions import BotoCoreError, ClientError
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.errors import NotFoundError
from app.core.storage import S3ObjectStorage
from app.db.session import get_db
from app.modules.auth.dependencies import get_active_workspace_membership
from app.modules.generation_jobs.models import GenerationJob
from app.modules.generation_jobs.schemas import GenerationJobRead
from app.modules.workspaces.models import WorkspaceMember

router = APIRouter(prefix="/generation-jobs", tags=["Generation Jobs"])


def _to_job_read(job: GenerationJob, storage: S3ObjectStorage) -> GenerationJobRead:
    data = GenerationJobRead.model_validate(job)
    storage_key = (job.output_payload or {}).get("storage_key")
    if storage_key and get_settings().S3_ACCESS_KEY_ID:
        try:
            data.download_url = storage.create_presigned_download_url(
                object_key=str(storage_key)
            )
        except (BotoCoreError, ClientError):
            data.download_url = None
    return data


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
    storage = S3ObjectStorage()
    return [_to_job_read(item, storage) for item in jobs]


@router.get("/{job_id}", response_model=GenerationJobRead)
async def get_generation_job(
    job_id: UUID,
    membership: WorkspaceMember = Depends(get_active_workspace_membership),
    db: AsyncSession = Depends(get_db),
) -> GenerationJobRead:
    stmt = select(GenerationJob).where(
        GenerationJob.id == job_id,
        GenerationJob.workspace_id == membership.workspace_id,
    )
    job = (await db.execute(stmt)).scalar_one_or_none()
    if job is None:
        raise NotFoundError("Generation job not found in active workspace")
    return _to_job_read(job, S3ObjectStorage())
