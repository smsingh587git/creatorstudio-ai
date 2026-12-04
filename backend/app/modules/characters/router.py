from uuid import UUID

from botocore.exceptions import BotoCoreError, ClientError
from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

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
from app.modules.characters.schemas import (
    CharacterCreate,
    CharacterRead,
    CharacterUpdate,
)
from app.modules.workspaces.models import WorkspaceMember, WorkspaceRole

router = APIRouter(prefix="/characters", tags=["Characters"])


async def _validate_asset(
    db: AsyncSession,
    *,
    asset_id: UUID | None,
    workspace_id: UUID,
) -> Asset | None:
    if asset_id is None:
        return None
    asset = (
        await db.execute(
            select(Asset).where(
                Asset.id == asset_id,
                Asset.workspace_id == workspace_id,
            )
        )
    ).scalar_one_or_none()
    if asset is None:
        raise NotFoundError("Reference asset not found in active workspace")
    return asset


def _to_character_read(
    character: Character,
    storage_key_by_asset: dict[UUID, str],
    storage: S3ObjectStorage,
) -> CharacterRead:
    data = CharacterRead.model_validate(character)
    if character.reference_asset_id and get_settings().S3_ACCESS_KEY_ID:
        key = storage_key_by_asset.get(character.reference_asset_id)
        if key:
            try:
                data.reference_image_url = storage.create_presigned_download_url(
                    object_key=key
                )
            except (BotoCoreError, ClientError):
                data.reference_image_url = None
    return data


@router.get("", response_model=list[CharacterRead])
async def list_characters(
    membership: WorkspaceMember = Depends(get_active_workspace_membership),
    db: AsyncSession = Depends(get_db),
) -> list[CharacterRead]:
    stmt = (
        select(Character)
        .where(Character.workspace_id == membership.workspace_id)
        .order_by(Character.updated_at.desc())
    )
    characters = (await db.execute(stmt)).scalars().all()
    asset_ids = [c.reference_asset_id for c in characters if c.reference_asset_id is not None]
    key_map: dict[UUID, str] = {}
    if asset_ids:
        rows = (
            await db.execute(
                select(Asset.id, Asset.storage_key).where(Asset.id.in_(asset_ids))
            )
        ).all()
        key_map = {aid: key for aid, key in rows}

    storage = S3ObjectStorage()
    return [_to_character_read(c, key_map, storage) for c in characters]


@router.post("", response_model=CharacterRead, status_code=status.HTTP_201_CREATED)
async def create_character(
    payload: CharacterCreate,
    membership: WorkspaceMember = Depends(
        require_workspace_roles(
            WorkspaceRole.OWNER,
            WorkspaceRole.ADMIN,
            WorkspaceRole.EDITOR,
        )
    ),
    db: AsyncSession = Depends(get_db),
) -> CharacterRead:
    asset = await _validate_asset(
        db,
        asset_id=payload.reference_asset_id,
        workspace_id=membership.workspace_id,
    )
    character = Character(
        workspace_id=membership.workspace_id,
        created_by_id=membership.user_id,
        name=payload.name.strip(),
        description=payload.description,
        visual_prompt=payload.visual_prompt.strip(),
        voice_name=payload.voice_name.strip() if payload.voice_name else None,
        reference_asset_id=payload.reference_asset_id,
        metadata_json={},
    )
    db.add(character)
    await db.commit()
    await db.refresh(character)

    key_map = {asset.id: asset.storage_key} if asset else {}
    return _to_character_read(character, key_map, S3ObjectStorage())


@router.patch("/{character_id}", response_model=CharacterRead)
async def update_character(
    character_id: UUID,
    payload: CharacterUpdate,
    membership: WorkspaceMember = Depends(
        require_workspace_roles(
            WorkspaceRole.OWNER,
            WorkspaceRole.ADMIN,
            WorkspaceRole.EDITOR,
        )
    ),
    db: AsyncSession = Depends(get_db),
) -> CharacterRead:
    character = (
        await db.execute(
            select(Character).where(
                Character.id == character_id,
                Character.workspace_id == membership.workspace_id,
            )
        )
    ).scalar_one_or_none()
    if character is None:
        raise NotFoundError("Character not found in active workspace")

    updates = payload.model_dump(exclude_unset=True)
    if "reference_asset_id" in updates:
        await _validate_asset(
            db,
            asset_id=updates["reference_asset_id"],
            workspace_id=membership.workspace_id,
        )
    for field, value in updates.items():
        if isinstance(value, str):
            value = value.strip()
        setattr(character, field, value)

    await db.commit()
    await db.refresh(character)

    key_map: dict[UUID, str] = {}
    if character.reference_asset_id:
        asset = await _validate_asset(
            db,
            asset_id=character.reference_asset_id,
            workspace_id=membership.workspace_id,
        )
        if asset:
            key_map[asset.id] = asset.storage_key
    return _to_character_read(character, key_map, S3ObjectStorage())


@router.delete("/{character_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_character(
    character_id: UUID,
    membership: WorkspaceMember = Depends(
        require_workspace_roles(
            WorkspaceRole.OWNER,
            WorkspaceRole.ADMIN,
            WorkspaceRole.EDITOR,
        )
    ),
    db: AsyncSession = Depends(get_db),
) -> Response:
    character = (
        await db.execute(
            select(Character).where(
                Character.id == character_id,
                Character.workspace_id == membership.workspace_id,
            )
        )
    ).scalar_one_or_none()
    if character is None:
        raise NotFoundError("Character not found in active workspace")

    await db.delete(character)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
