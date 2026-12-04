from uuid import UUID

from botocore.exceptions import BotoCoreError, ClientError
from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import get_settings
from app.core.errors import NotFoundError
from app.core.storage import S3ObjectStorage
from app.db.session import get_db
from app.modules.assets.models import Asset
from app.modules.auth.dependencies import (
    get_active_workspace_membership,
    require_workspace_roles,
)
from app.modules.characters.models import Character
from app.modules.projects.models import Project
from app.modules.storyboards.models import Storyboard, StoryboardScene
from app.modules.storyboards.schemas import (
    StoryboardCreate,
    StoryboardRead,
    StoryboardSceneCreate,
    StoryboardSceneRead,
    StoryboardSceneUpdate,
)
from app.modules.workspaces.models import WorkspaceMember, WorkspaceRole

router = APIRouter(prefix="/storyboards", tags=["Storyboards"])


async def _load_asset_keys(db: AsyncSession, asset_ids: list[UUID]) -> dict[UUID, str]:
    if not asset_ids:
        return {}
    rows = (
        await db.execute(select(Asset.id, Asset.storage_key).where(Asset.id.in_(asset_ids)))
    ).all()
    return {aid: key for aid, key in rows}


def _sign_or_none(
    storage: S3ObjectStorage,
    asset_id: UUID | None,
    key_map: dict[UUID, str],
) -> str | None:
    if asset_id is None or not get_settings().S3_ACCESS_KEY_ID:
        return None
    key = key_map.get(asset_id)
    if not key:
        return None
    try:
        return storage.create_presigned_download_url(object_key=key)
    except (BotoCoreError, ClientError):
        return None


def _serialize_scene(
    scene: StoryboardScene,
    key_map: dict[UUID, str],
    storage: S3ObjectStorage,
) -> StoryboardSceneRead:
    data = StoryboardSceneRead.model_validate(scene)
    data.image_url = _sign_or_none(storage, scene.image_asset_id, key_map)
    data.audio_url = _sign_or_none(storage, scene.audio_asset_id, key_map)
    return data


async def _serialize_storyboard(db: AsyncSession, storyboard: Storyboard) -> StoryboardRead:
    asset_ids: list[UUID] = []
    for scene in storyboard.scenes:
        if scene.image_asset_id:
            asset_ids.append(scene.image_asset_id)
        if scene.audio_asset_id:
            asset_ids.append(scene.audio_asset_id)
    key_map = await _load_asset_keys(db, asset_ids)
    storage = S3ObjectStorage()

    sb = StoryboardRead.model_validate(storyboard, from_attributes=True)
    sb.scenes = [_serialize_scene(s, key_map, storage) for s in storyboard.scenes]
    return sb


async def _verify_workspace_fk(
    db: AsyncSession,
    *,
    workspace_id: UUID,
    project_id: UUID | None = None,
    character_id: UUID | None = None,
    asset_ids: list[UUID | None] = (),
) -> None:
    if project_id is not None:
        ok = (
            await db.execute(
                select(Project.id).where(
                    Project.id == project_id,
                    Project.workspace_id == workspace_id,
                )
            )
        ).scalar_one_or_none()
        if ok is None:
            raise NotFoundError("Project not found in active workspace")
    if character_id is not None:
        ok = (
            await db.execute(
                select(Character.id).where(
                    Character.id == character_id,
                    Character.workspace_id == workspace_id,
                )
            )
        ).scalar_one_or_none()
        if ok is None:
            raise NotFoundError("Character not found in active workspace")
    for aid in asset_ids:
        if aid is not None:
            ok = (
                await db.execute(
                    select(Asset.id).where(
                        Asset.id == aid,
                        Asset.workspace_id == workspace_id,
                    )
                )
            ).scalar_one_or_none()
            if ok is None:
                raise NotFoundError("Asset not found in active workspace")


@router.get("", response_model=list[StoryboardRead])
async def list_storyboards(
    membership: WorkspaceMember = Depends(get_active_workspace_membership),
    db: AsyncSession = Depends(get_db),
) -> list[StoryboardRead]:
    stmt = (
        select(Storyboard)
        .options(selectinload(Storyboard.scenes))
        .where(Storyboard.workspace_id == membership.workspace_id)
        .order_by(Storyboard.updated_at.desc())
    )
    items = (await db.execute(stmt)).scalars().all()
    return [await _serialize_storyboard(db, item) for item in items]


@router.post("", response_model=StoryboardRead, status_code=status.HTTP_201_CREATED)
async def create_storyboard(
    payload: StoryboardCreate,
    membership: WorkspaceMember = Depends(
        require_workspace_roles(
            WorkspaceRole.OWNER,
            WorkspaceRole.ADMIN,
            WorkspaceRole.EDITOR,
        )
    ),
    db: AsyncSession = Depends(get_db),
) -> StoryboardRead:
    await _verify_workspace_fk(
        db, workspace_id=membership.workspace_id, project_id=payload.project_id
    )
    storyboard = Storyboard(
        workspace_id=membership.workspace_id,
        project_id=payload.project_id,
        created_by_id=membership.user_id,
        title=payload.title.strip(),
        concept=payload.concept,
        aspect_ratio=payload.aspect_ratio,
    )
    db.add(storyboard)
    await db.commit()

    loaded = (
        await db.execute(
            select(Storyboard)
            .options(selectinload(Storyboard.scenes))
            .where(Storyboard.id == storyboard.id)
        )
    ).scalar_one()
    return await _serialize_storyboard(db, loaded)


@router.get("/{storyboard_id}", response_model=StoryboardRead)
async def get_storyboard(
    storyboard_id: UUID,
    membership: WorkspaceMember = Depends(get_active_workspace_membership),
    db: AsyncSession = Depends(get_db),
) -> StoryboardRead:
    storyboard = (
        await db.execute(
            select(Storyboard)
            .options(selectinload(Storyboard.scenes))
            .where(
                Storyboard.id == storyboard_id,
                Storyboard.workspace_id == membership.workspace_id,
            )
        )
    ).scalar_one_or_none()
    if storyboard is None:
        raise NotFoundError("Storyboard not found in active workspace")
    return await _serialize_storyboard(db, storyboard)


@router.delete("/{storyboard_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_storyboard(
    storyboard_id: UUID,
    membership: WorkspaceMember = Depends(
        require_workspace_roles(
            WorkspaceRole.OWNER,
            WorkspaceRole.ADMIN,
            WorkspaceRole.EDITOR,
        )
    ),
    db: AsyncSession = Depends(get_db),
) -> Response:
    storyboard = (
        await db.execute(
            select(Storyboard).where(
                Storyboard.id == storyboard_id,
                Storyboard.workspace_id == membership.workspace_id,
            )
        )
    ).scalar_one_or_none()
    if storyboard is None:
        raise NotFoundError("Storyboard not found in active workspace")
    await db.delete(storyboard)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{storyboard_id}/scenes",
    response_model=StoryboardSceneRead,
    status_code=status.HTTP_201_CREATED,
)
async def add_storyboard_scene(
    storyboard_id: UUID,
    payload: StoryboardSceneCreate,
    membership: WorkspaceMember = Depends(
        require_workspace_roles(
            WorkspaceRole.OWNER,
            WorkspaceRole.ADMIN,
            WorkspaceRole.EDITOR,
        )
    ),
    db: AsyncSession = Depends(get_db),
) -> StoryboardSceneRead:
    storyboard = (
        await db.execute(
            select(Storyboard).where(
                Storyboard.id == storyboard_id,
                Storyboard.workspace_id == membership.workspace_id,
            )
        )
    ).scalar_one_or_none()
    if storyboard is None:
        raise NotFoundError("Storyboard not found in active workspace")

    await _verify_workspace_fk(
        db, workspace_id=membership.workspace_id, character_id=payload.character_id
    )

    max_num = (
        await db.execute(
            select(func.coalesce(func.max(StoryboardScene.scene_number), 0)).where(
                StoryboardScene.storyboard_id == storyboard.id
            )
        )
    ).scalar_one()

    scene = StoryboardScene(
        workspace_id=membership.workspace_id,
        storyboard_id=storyboard.id,
        scene_number=int(max_num) + 1,
        title=payload.title.strip(),
        visual_prompt=payload.visual_prompt.strip(),
        narration_text=payload.narration_text.strip() if payload.narration_text else None,
        camera_notes=payload.camera_notes.strip() if payload.camera_notes else None,
        duration_seconds=payload.duration_seconds,
        character_id=payload.character_id,
    )
    db.add(scene)
    await db.commit()
    await db.refresh(scene)
    return _serialize_scene(scene, {}, S3ObjectStorage())


@router.patch("/{storyboard_id}/scenes/{scene_id}", response_model=StoryboardSceneRead)
async def update_storyboard_scene(
    storyboard_id: UUID,
    scene_id: UUID,
    payload: StoryboardSceneUpdate,
    membership: WorkspaceMember = Depends(
        require_workspace_roles(
            WorkspaceRole.OWNER,
            WorkspaceRole.ADMIN,
            WorkspaceRole.EDITOR,
        )
    ),
    db: AsyncSession = Depends(get_db),
) -> StoryboardSceneRead:
    scene = (
        await db.execute(
            select(StoryboardScene).where(
                StoryboardScene.id == scene_id,
                StoryboardScene.storyboard_id == storyboard_id,
                StoryboardScene.workspace_id == membership.workspace_id,
            )
        )
    ).scalar_one_or_none()
    if scene is None:
        raise NotFoundError("Storyboard scene not found in active workspace")

    updates = payload.model_dump(exclude_unset=True)
    await _verify_workspace_fk(
        db,
        workspace_id=membership.workspace_id,
        character_id=updates.get("character_id"),
        asset_ids=[updates.get("image_asset_id"), updates.get("audio_asset_id")],
    )
    for field, value in updates.items():
        if isinstance(value, str):
            value = value.strip()
        setattr(scene, field, value)

    await db.commit()
    await db.refresh(scene)

    asset_ids = [
        aid for aid in (scene.image_asset_id, scene.audio_asset_id) if aid is not None
    ]
    key_map = await _load_asset_keys(db, asset_ids)
    return _serialize_scene(scene, key_map, S3ObjectStorage())


@router.delete(
    "/{storyboard_id}/scenes/{scene_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_storyboard_scene(
    storyboard_id: UUID,
    scene_id: UUID,
    membership: WorkspaceMember = Depends(
        require_workspace_roles(
            WorkspaceRole.OWNER,
            WorkspaceRole.ADMIN,
            WorkspaceRole.EDITOR,
        )
    ),
    db: AsyncSession = Depends(get_db),
) -> Response:
    scene = (
        await db.execute(
            select(StoryboardScene).where(
                StoryboardScene.id == scene_id,
                StoryboardScene.storyboard_id == storyboard_id,
                StoryboardScene.workspace_id == membership.workspace_id,
            )
        )
    ).scalar_one_or_none()
    if scene is None:
        raise NotFoundError("Storyboard scene not found in active workspace")
    await db.delete(scene)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
