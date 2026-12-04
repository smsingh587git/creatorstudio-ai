import asyncio
from uuid import UUID

from botocore.exceptions import BotoCoreError, ClientError
from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.errors import ExternalServiceError, ForbiddenError, NotFoundError
from app.core.storage import S3ObjectStorage
from app.db.session import get_db
from app.modules.assets.models import Asset
from app.modules.assets.schemas import (
    AssetCreate,
    AssetRead,
    AssetUploadUrlRequest,
    AssetUploadUrlResponse,
)
from app.modules.auth.dependencies import (
    get_active_workspace_membership,
    require_workspace_roles,
)
from app.modules.projects.models import Project
from app.modules.workspaces.models import WorkspaceMember, WorkspaceRole

router = APIRouter(prefix="/assets", tags=["Assets"])


def _to_asset_read(asset: Asset, storage: S3ObjectStorage) -> AssetRead:
    data = AssetRead.model_validate(asset)
    if get_settings().S3_ACCESS_KEY_ID:
        try:
            data.download_url = storage.create_presigned_download_url(
                object_key=asset.storage_key
            )
        except (BotoCoreError, ClientError):
            data.download_url = None
    return data


async def _verify_project_in_workspace(
    db: AsyncSession,
    *,
    project_id: UUID | None,
    workspace_id: UUID,
) -> None:
    if project_id is None:
        return
    stmt = select(Project.id).where(
        Project.id == project_id,
        Project.workspace_id == workspace_id,
    )
    if (await db.execute(stmt)).scalar_one_or_none() is None:
        raise NotFoundError("Project not found in active workspace")


@router.post("/upload-url", response_model=AssetUploadUrlResponse)
async def create_asset_upload_url(
    payload: AssetUploadUrlRequest,
    membership: WorkspaceMember = Depends(
        require_workspace_roles(
            WorkspaceRole.OWNER,
            WorkspaceRole.ADMIN,
            WorkspaceRole.EDITOR,
        )
    ),
    db: AsyncSession = Depends(get_db),
) -> AssetUploadUrlResponse:
    await _verify_project_in_workspace(
        db, project_id=payload.project_id, workspace_id=membership.workspace_id
    )
    storage = S3ObjectStorage()
    object_key = storage.build_object_key(
        workspace_id=membership.workspace_id,
        project_id=payload.project_id,
        category=payload.asset_type,
        filename=payload.filename,
        unique_prefix=True,
    )
    try:
        await asyncio.to_thread(storage.ensure_bucket_exists)
        target = storage.create_presigned_upload_url(
            object_key=object_key,
            content_type=payload.mime_type,
        )
    except (BotoCoreError, ClientError, OSError) as exc:
        raise ExternalServiceError(
            "Object storage service is unavailable for upload initialization",
            details=str(exc),
        ) from exc

    return AssetUploadUrlResponse(
        upload_url=target.upload_url,
        storage_key=target.object_key,
        bucket=target.bucket,
        expires_in_seconds=target.expires_in_seconds,
    )


@router.post("", response_model=AssetRead, status_code=status.HTTP_201_CREATED)
async def register_asset(
    payload: AssetCreate,
    membership: WorkspaceMember = Depends(
        require_workspace_roles(
            WorkspaceRole.OWNER,
            WorkspaceRole.ADMIN,
            WorkspaceRole.EDITOR,
        )
    ),
    db: AsyncSession = Depends(get_db),
) -> AssetRead:
    expected_prefix = f"workspaces/{membership.workspace_id}/"
    if not payload.storage_key.startswith(expected_prefix):
        raise ForbiddenError("Storage key does not belong to the active workspace")

    await _verify_project_in_workspace(
        db, project_id=payload.project_id, workspace_id=membership.workspace_id
    )

    settings = get_settings()
    asset = Asset(
        workspace_id=membership.workspace_id,
        project_id=payload.project_id,
        created_by_id=membership.user_id,
        name=payload.name.strip(),
        asset_type=payload.asset_type,
        mime_type=payload.mime_type,
        storage_bucket=settings.S3_BUCKET_NAME,
        storage_key=payload.storage_key,
        size_bytes=payload.size_bytes,
        metadata_json=payload.metadata_json,
    )
    db.add(asset)
    await db.commit()
    await db.refresh(asset)
    return _to_asset_read(asset, S3ObjectStorage(settings))


@router.get("", response_model=list[AssetRead])
async def list_assets(
    asset_type: str | None = Query(default=None),
    project_id: UUID | None = Query(default=None),
    membership: WorkspaceMember = Depends(get_active_workspace_membership),
    db: AsyncSession = Depends(get_db),
) -> list[AssetRead]:
    stmt = select(Asset).where(Asset.workspace_id == membership.workspace_id)
    if asset_type:
        stmt = stmt.where(Asset.asset_type == asset_type)
    if project_id:
        stmt = stmt.where(Asset.project_id == project_id)
    stmt = stmt.order_by(Asset.created_at.desc()).limit(50)

    assets = (await db.execute(stmt)).scalars().all()
    storage = S3ObjectStorage()
    return [_to_asset_read(item, storage) for item in assets]


@router.delete("/{asset_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_asset(
    asset_id: UUID,
    membership: WorkspaceMember = Depends(
        require_workspace_roles(
            WorkspaceRole.OWNER,
            WorkspaceRole.ADMIN,
            WorkspaceRole.EDITOR,
        )
    ),
    db: AsyncSession = Depends(get_db),
) -> Response:
    stmt = select(Asset).where(
        Asset.id == asset_id,
        Asset.workspace_id == membership.workspace_id,
    )
    asset = (await db.execute(stmt)).scalar_one_or_none()
    if asset is None:
        raise NotFoundError("Asset not found in active workspace")

    storage = S3ObjectStorage()
    try:
        await asyncio.to_thread(storage.delete_object, object_key=asset.storage_key)
    except (BotoCoreError, ClientError, OSError):
        pass

    await db.delete(asset)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
