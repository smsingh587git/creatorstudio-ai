import asyncio
import json
import re
from datetime import UTC, datetime
from uuid import UUID

import httpx
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.config import get_settings
from app.core.crypto import decrypt_secret
from app.core.storage import S3ObjectStorage
from app.db.session import get_sync_session_factory
from app.modules.ai_providers.models import AIProvider, WorkspaceProviderCredential
from app.modules.assets.models import Asset, AssetType
from app.modules.billing.service import refund_credits_for_failed_job_sync
from app.modules.generation_jobs.models import GenerationJob, JobStatus, JobType
from app.modules.storyboards.models import Storyboard, StoryboardScene
from app.modules.workflows.models import WorkflowRun
from app.providers.base import (
    AudioGenerationProvider,
    GenerationRequest,
    ImageGenerationProvider,
    LLMProvider,
    VideoGenerationProvider,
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


def _save_generated_asset(
    db,
    *,
    job: GenerationJob,
    storage: S3ObjectStorage,
    media_bytes: bytes,
    asset_type: str,
    mime_type: str,
    filename_stem: str,
    ext: str,
    metadata: dict,
) -> tuple[Asset, str]:
    object_key = storage.build_object_key(
        workspace_id=job.workspace_id,
        project_id=job.project_id,
        category=asset_type,
        filename=f"{filename_stem}-{job.id}.{ext}",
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
        name=f"{filename_stem}-{str(job.id)[:8]}.{ext}",
        asset_type=asset_type,
        mime_type=mime_type,
        storage_bucket=settings.S3_BUCKET_NAME,
        storage_key=object_key,
        size_bytes=len(media_bytes),
        metadata_json=metadata,
    )
    db.add(asset)
    db.flush()
    return asset, object_key


def _mark_job_failed(db, job_uuid: UUID, exc: Exception) -> dict[str, str]:
    db.rollback()
    failed_job = db.execute(
        select(GenerationJob).where(GenerationJob.id == job_uuid)
    ).scalar_one_or_none()
    if failed_job is not None:
        failed_job.status = JobStatus.FAILED.value
        failed_job.error_message = str(exc)[:2000]
        failed_job.completed_at = datetime.now(UTC)
        refund_credits_for_failed_job_sync(db, failed_job)
        db.commit()
    return {"status": "failed", "job_id": str(job_uuid), "error": str(exc)[:300]}


@celery_app.task(name="creatorstudio.generation.run_job")
def run_generation_job(job_id: str) -> dict[str, str]:
    """Execute an async LLM, Image, Audio, or Video generation job."""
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

            storage = S3ObjectStorage()
            first_frame_id = parameters.pop("first_frame_asset_id", None)
            if first_frame_id:
                frame_asset = db.execute(
                    select(Asset).where(
                        Asset.id == UUID(str(first_frame_id)),
                        Asset.workspace_id == job.workspace_id,
                    )
                ).scalar_one_or_none()
                if frame_asset is None:
                    raise ValueError("First frame asset not found in workspace")
                parameters["first_frame_bytes"] = storage.get_bytes(
                    object_key=frame_asset.storage_key
                )
                parameters["first_frame_mime"] = frame_asset.mime_type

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
            elif job.job_type in (
                JobType.IMAGE.value,
                JobType.AUDIO.value,
                JobType.VIDEO.value,
            ):
                if job.job_type == JobType.IMAGE.value and isinstance(
                    adapter, ImageGenerationProvider
                ):
                    result = asyncio.run(adapter.generate_image(request))
                    asset_type, default_mime, default_ext = AssetType.IMAGE.value, "image/png", "png"
                elif job.job_type == JobType.AUDIO.value and isinstance(
                    adapter, AudioGenerationProvider
                ):
                    result = asyncio.run(adapter.generate_audio(request))
                    asset_type, default_mime, default_ext = AssetType.AUDIO.value, "audio/wav", "wav"
                elif job.job_type == JobType.VIDEO.value and isinstance(
                    adapter, VideoGenerationProvider
                ):
                    result = asyncio.run(adapter.generate_video(request))
                    asset_type, default_mime, default_ext = AssetType.VIDEO.value, "video/mp4", "mp4"
                else:
                    raise ValueError(
                        f"Unsupported job_type '{job.job_type}' for provider '{provider_slug}'"
                    )

                artifact = result.artifacts[0]
                media_bytes: bytes = artifact["bytes"]
                mime_type = str(artifact.get("mime_type") or default_mime)
                if "mp4" in mime_type:
                    ext = "mp4"
                elif "mpeg" in mime_type or "mp3" in mime_type:
                    ext = "mp3"
                elif "jpeg" in mime_type:
                    ext = "jpg"
                elif "png" in mime_type:
                    ext = "png"
                else:
                    ext = default_ext

                asset, object_key = _save_generated_asset(
                    db,
                    job=job,
                    storage=storage,
                    media_bytes=media_bytes,
                    asset_type=asset_type,
                    mime_type=mime_type,
                    filename_stem=model_key,
                    ext=ext,
                    metadata={
                        "generation_job_id": str(job.id),
                        "provider": provider_slug,
                        "model_key": model_key,
                        "prompt": prompt[:500],
                    },
                )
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
            return _mark_job_failed(db, job_uuid, exc)


@celery_app.task(name="creatorstudio.rendering.storyboard")
def render_storyboard_job(job_id: str) -> dict[str, str]:
    """Render a workspace storyboard to MP4 via the Remotion Node.js media service."""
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
            storyboard_id = UUID(str(payload["storyboard_id"]))
            storyboard = db.execute(
                select(Storyboard)
                .options(selectinload(Storyboard.scenes))
                .where(
                    Storyboard.id == storyboard_id,
                    Storyboard.workspace_id == job.workspace_id,
                )
            ).scalar_one_or_none()
            if storyboard is None or not storyboard.scenes:
                raise ValueError("Storyboard not found or contains no scenes")

            asset_ids = [
                aid
                for scene in storyboard.scenes
                for aid in (scene.image_asset_id, scene.audio_asset_id)
                if aid is not None
            ]
            key_map: dict[UUID, str] = {}
            if asset_ids:
                rows = db.execute(
                    select(Asset.id, Asset.storage_key).where(Asset.id.in_(asset_ids))
                ).all()
                key_map = {aid: key for aid, key in rows}

            storage = S3ObjectStorage()
            scenes_payload = []
            for scene in storyboard.scenes:
                img_url = (
                    storage.create_presigned_download_url(
                        object_key=key_map[scene.image_asset_id],
                        internal=True,
                    )
                    if scene.image_asset_id and scene.image_asset_id in key_map
                    else None
                )
                audio_url = (
                    storage.create_presigned_download_url(
                        object_key=key_map[scene.audio_asset_id],
                        internal=True,
                    )
                    if scene.audio_asset_id and scene.audio_asset_id in key_map
                    else None
                )
                scenes_payload.append(
                    {
                        "sceneNumber": scene.scene_number,
                        "title": scene.title,
                        "visualPrompt": scene.visual_prompt,
                        "narrationText": scene.narration_text,
                        "durationSeconds": scene.duration_seconds,
                        "imageUrl": img_url,
                        "audioUrl": audio_url,
                    }
                )

            settings = get_settings()
            render_req = {
                "compositionId": "StoryboardComposition",
                "inputProps": {
                    "title": storyboard.title,
                    "aspectRatio": storyboard.aspect_ratio,
                    "fps": int(payload.get("fps") or 30),
                    "scenes": scenes_payload,
                },
            }
            with httpx.Client(timeout=300.0) as client:
                response = client.post(
                    f"{settings.REMOTION_SERVICE_URL.rstrip('/')}/render",
                    json=render_req,
                )
                response.raise_for_status()
                mp4_bytes = response.content

            asset, object_key = _save_generated_asset(
                db,
                job=job,
                storage=storage,
                media_bytes=mp4_bytes,
                asset_type=AssetType.VIDEO.value,
                mime_type="video/mp4",
                filename_stem="storyboard-render",
                ext="mp4",
                metadata={
                    "generation_job_id": str(job.id),
                    "storyboard_id": str(storyboard.id),
                    "engine": "remotion",
                },
            )
            job.output_payload = {
                "asset_id": str(asset.id),
                "storage_key": object_key,
                "mime_type": "video/mp4",
                "size_bytes": len(mp4_bytes),
                "engine": "remotion",
                "storyboard_id": str(storyboard.id),
            }
            job.status = JobStatus.COMPLETED.value
            job.completed_at = datetime.now(UTC)
            db.commit()
            return {"status": "completed", "job_id": job_id}

        except Exception as exc:  # noqa: BLE001 — record any render failure on the job row
            return _mark_job_failed(db, job_uuid, exc)


def _extract_scene_list(raw_text: str) -> list[dict]:
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\[.*\])\s*```", cleaned, flags=re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1)
    parsed = json.loads(cleaned)
    if not isinstance(parsed, list) or not parsed:
        raise ValueError("Workflow LLM output did not contain a non-empty JSON scene array")
    return parsed


@celery_app.task(name="creatorstudio.workflows.concept_to_storyboard")
def run_concept_to_storyboard_workflow(workflow_id: str) -> dict[str, str]:
    """Generate structured storyboard scenes from a creative concept via LLMProvider."""
    session_factory = get_sync_session_factory()
    wf_uuid = UUID(workflow_id)

    with session_factory() as db:
        workflow = db.execute(
            select(WorkflowRun).where(WorkflowRun.id == wf_uuid)
        ).scalar_one_or_none()
        if workflow is None:
            return {"status": "missing", "workflow_id": workflow_id}

        workflow.status = "running"
        workflow.started_at = datetime.now(UTC)
        workflow.error_message = None
        db.commit()

        try:
            payload = workflow.input_payload or {}
            provider_slug = str(payload["provider_slug"])
            model_key = str(payload["model_key"])
            title = str(payload["title"])
            concept = str(payload["concept"])
            scene_count = int(payload.get("scene_count") or 3)
            aspect_ratio = str(payload.get("aspect_ratio") or "16:9")

            provider = db.execute(
                select(AIProvider).where(AIProvider.slug == provider_slug)
            ).scalar_one()

            api_key = ""
            if provider.requires_api_key:
                cred = db.execute(
                    select(WorkspaceProviderCredential).where(
                        WorkspaceProviderCredential.workspace_id == workflow.workspace_id,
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
            if not isinstance(adapter, LLMProvider):
                raise TypeError(f"Provider '{provider_slug}' does not support LLM workflow planning")

            prompt = (
                f"Create a {scene_count}-scene storyboard for '{title}'.\n"
                f"Concept: {concept}\n"
                "Return ONLY a JSON array of scene objects with keys: "
                '"title", "visual_prompt", "narration_text", "duration_seconds" (number 2-10).'
            )
            result = asyncio.run(
                adapter.generate_text(
                    GenerationRequest(
                        model_key=model_key,
                        prompt=prompt,
                        parameters={
                            "system_instruction": "You are a concise film storyboard planner. Output strict JSON only."
                        },
                        workspace_id=str(workflow.workspace_id),
                        correlation_id=str(workflow.id),
                    )
                )
            )
            scenes_data = _extract_scene_list(str(result.raw_metadata.get("text") or ""))

            storyboard = Storyboard(
                workspace_id=workflow.workspace_id,
                project_id=workflow.project_id,
                created_by_id=workflow.user_id,
                title=title,
                concept=concept,
                aspect_ratio=aspect_ratio,
                status="draft",
            )
            db.add(storyboard)
            db.flush()

            for idx, item in enumerate(scenes_data[:scene_count], start=1):
                db.add(
                    StoryboardScene(
                        workspace_id=workflow.workspace_id,
                        storyboard_id=storyboard.id,
                        scene_number=idx,
                        title=str(item.get("title") or f"Scene {idx}")[:200],
                        visual_prompt=str(item.get("visual_prompt") or "")[:4000],
                        narration_text=(
                            str(item.get("narration_text"))[:4000]
                            if item.get("narration_text")
                            else None
                        ),
                        duration_seconds=max(1.0, min(float(item.get("duration_seconds") or 4.0), 30.0)),
                    )
                )

            workflow.storyboard_id = storyboard.id
            workflow.output_payload = {
                "storyboard_id": str(storyboard.id),
                "scene_count": min(len(scenes_data), scene_count),
            }
            workflow.status = "completed"
            workflow.completed_at = datetime.now(UTC)
            db.commit()
            return {"status": "completed", "workflow_id": workflow_id}

        except Exception as exc:  # noqa: BLE001 — record workflow failure cleanly
            db.rollback()
            failed = db.execute(
                select(WorkflowRun).where(WorkflowRun.id == wf_uuid)
            ).scalar_one_or_none()
            if failed is not None:
                failed.status = "failed"
                failed.error_message = str(exc)[:2000]
                failed.completed_at = datetime.now(UTC)
                db.commit()
            return {"status": "failed", "workflow_id": workflow_id, "error": str(exc)[:300]}
