import asyncio
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select

from app.core.config import get_settings
from app.core.crypto import decrypt_secret
from app.core.storage import S3ObjectStorage
from app.db.session import get_sync_session_factory
from app.modules.ai_providers.models import AIProvider, WorkspaceProviderCredential
from app.modules.assets.models import Asset, AssetType
from app.modules.generation_jobs.models import GenerationJob, JobStatus, JobType
from app.providers.base import (
    AudioGenerationProvider,
    GenerationRequest,
    ImageGenerationProvider,
    LLMProvider,
)
from app.providers.factory import resolve_provider_adapter
from app.workers.celery_app import celery_app


@celery_app.task(name="creatorstudio.system.ping")
def system_ping() -> dict[str, str]:
    """Lightweight worker health verification task."""
    return {
        "status": "ok",
        "worker": "creatorstudio",
        "timestamp": datetime.now(UTC).isoformat(),
    }


@celery_app.task(name="creatorstudio.generation.run_job")
def run_generation_job(job_id: str) -> dict[str, str]:
    """Execute an asynchronous LLM or Image generation job via the configured provider adapter."""
    session_factory = get_sync_session_factory()
    job_uuid = UUID(job_id)

    with session_factory() as db:
        job = db.execute(
            select(GenerationJob).where(GenerationJob.id == job_uuid)
        ).scalar_one_or_none()
        if job is None:
            return {"status": "missing", "job_id": job_id}

        job.status = JobStatus.RUNNING.value
        job.started_at = datetime.now(UTC)
        job.error_message = None
        db.commit()

        try:
            payload = job.input_payload or {}
            provider_slug = str(payload["provider_slug"])
            model_key = str(payload["model_key"])
            prompt = str(payload["prompt"])
            parameters = dict(payload.get("parameters") or {})

            provider = db.execute(
                select(AIProvider).where(AIProvider.slug == provider_slug)
            ).scalar_one()

            api_key = ""
            if provider.requires_api_key:
                cred = db.execute(
                    select(WorkspaceProviderCredential).where(
                        WorkspaceProviderCredential.workspace_id == job.workspace_id,
                        WorkspaceProviderCredential.provider_id == provider.id,
                        WorkspaceProviderCredential.is_active.is_(True),
                    )
                ).scalar_one_or_none()
                if cred is None:
                    raise ValueError(f"Missing active API credential for '{provider_slug}'")
                api_key = decrypt_secret(cred.encrypted_api_key)

            adapter = resolve_provider_adapter(
                provider_slug=provider_slug,
                api_key=api_key,
                base_url=provider.base_url,
            )
            request = GenerationRequest(
                model_key=model_key,
                prompt=prompt,
                parameters=parameters,
                workspace_id=str(job.workspace_id),
                correlation_id=str(job.id),
            )

            if job.job_type == JobType.LLM.value and isinstance(adapter, LLMProvider):
                result = asyncio.run(adapter.generate_text(request))
                job.output_payload = {
                    "text": result.raw_metadata.get("text", ""),
                    "usage": result.usage,
                    "provider": provider_slug,
                    "model_key": model_key,
                }
            elif job.job_type in (JobType.IMAGE.value, JobType.AUDIO.value):
                if job.job_type == JobType.IMAGE.value and isinstance(
                    adapter, ImageGenerationProvider
                ):
                    result = asyncio.run(adapter.generate_image(request))
                    asset_type = AssetType.IMAGE.value
                    default_mime = "image/png"
                    default_ext = "png"
                elif job.job_type == JobType.AUDIO.value and isinstance(
                    adapter, AudioGenerationProvider
                ):
                    result = asyncio.run(adapter.generate_audio(request))
                    asset_type = AssetType.AUDIO.value
                    default_mime = "audio/wav"
                    default_ext = "wav"
                else:
                    raise ValueError(
                        f"Unsupported job_type '{job.job_type}' for provider '{provider_slug}'"
                    )

                artifact = result.artifacts[0]
                media_bytes: bytes = artifact["bytes"]
                mime_type = str(artifact.get("mime_type") or default_mime)
                if "mpeg" in mime_type or "mp3" in mime_type:
                    ext = "mp3"
                elif "jpeg" in mime_type:
                    ext = "jpg"
                elif "png" in mime_type:
                    ext = "png"
                else:
                    ext = default_ext

                storage = S3ObjectStorage()
                object_key = storage.build_object_key(
                    workspace_id=job.workspace_id,
                    project_id=job.project_id,
                    category=asset_type,
                    filename=f"generated-{job.id}.{ext}",
                    unique_prefix=True,
                )
                storage.put_bytes(
                    object_key=object_key,
                    data=media_bytes,
                    content_type=mime_type,
                )

                settings = get_settings()
                asset = Asset(
                    workspace_id=job.workspace_id,
                    project_id=job.project_id,
                    created_by_id=job.user_id,
                    name=f"{model_key}-{str(job.id)[:8]}.{ext}",
                    asset_type=asset_type,
                    mime_type=mime_type,
                    storage_bucket=settings.S3_BUCKET_NAME,
                    storage_key=object_key,
                    size_bytes=len(media_bytes),
                    metadata_json={
                        "generation_job_id": str(job.id),
                        "provider": provider_slug,
                        "model_key": model_key,
                        "prompt": prompt[:500],
                    },
                )
                db.add(asset)
                db.flush()

                job.output_payload = {
                    "asset_id": str(asset.id),
                    "storage_key": object_key,
                    "mime_type": mime_type,
                    "size_bytes": len(media_bytes),
                    "provider": provider_slug,
                    "model_key": model_key,
                }
            else:
                raise ValueError(
                    f"Unsupported job_type '{job.job_type}' for provider '{provider_slug}'"
                )

            job.status = JobStatus.COMPLETED.value
            job.completed_at = datetime.now(UTC)
            db.commit()
            return {"status": "completed", "job_id": job_id}

        except Exception as exc:  # noqa: BLE001 — record any provider/storage failure on the job row
            db.rollback()
            failed_job = db.execute(
                select(GenerationJob).where(GenerationJob.id == job_uuid)
            ).scalar_one_or_none()
            if failed_job is not None:
                failed_job.status = JobStatus.FAILED.value
                failed_job.error_message = str(exc)[:2000]
                failed_job.completed_at = datetime.now(UTC)
                db.commit()
            return {"status": "failed", "job_id": job_id, "error": str(exc)[:300]}
