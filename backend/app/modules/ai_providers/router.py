from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.crypto import encrypt_secret, mask_api_key
from app.core.errors import NotFoundError
from app.db.session import get_db
from app.modules.ai_providers.models import (
    AIModel,
    AIProvider,
    WorkspaceProviderCredential,
)
from app.modules.ai_providers.schemas import (
    AIModelRead,
    AIProviderRead,
    ProviderCredentialStatusRead,
    ProviderCredentialUpsert,
)
from app.modules.auth.dependencies import (
    get_active_workspace_membership,
    get_current_user,
    require_workspace_roles,
)
from app.modules.users.models import User
from app.modules.workspaces.models import WorkspaceMember, WorkspaceRole

router = APIRouter(prefix="/ai-providers", tags=["AI Providers"])


@router.get("", response_model=list[AIProviderRead])
async def list_providers(
    _: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[AIProviderRead]:
    stmt = select(AIProvider).order_by(AIProvider.name.asc())
    providers = (await db.execute(stmt)).scalars().all()
    return [AIProviderRead.model_validate(item) for item in providers]


@router.get("/models", response_model=list[AIModelRead])
async def list_models(
    _: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[AIModelRead]:
    stmt = select(AIModel).where(AIModel.is_active.is_(True)).order_by(AIModel.display_name.asc())
    models = (await db.execute(stmt)).scalars().all()
    return [AIModelRead.model_validate(item) for item in models]


@router.get("/credentials", response_model=list[ProviderCredentialStatusRead])
async def list_workspace_credential_statuses(
    membership: WorkspaceMember = Depends(get_active_workspace_membership),
    db: AsyncSession = Depends(get_db),
) -> list[ProviderCredentialStatusRead]:
    providers = (
        await db.execute(select(AIProvider).order_by(AIProvider.name.asc()))
    ).scalars().all()
    creds = (
        await db.execute(
            select(WorkspaceProviderCredential).where(
                WorkspaceProviderCredential.workspace_id == membership.workspace_id,
                WorkspaceProviderCredential.is_active.is_(True),
            )
        )
    ).scalars().all()
    cred_by_provider = {cred.provider_id: cred for cred in creds}

    results: list[ProviderCredentialStatusRead] = []
    for provider in providers:
        cred = cred_by_provider.get(provider.id)
        results.append(
            ProviderCredentialStatusRead(
                provider_id=provider.id,
                provider_slug=provider.slug,
                provider_name=provider.name,
                requires_api_key=provider.requires_api_key,
                is_configured=cred is not None or not provider.requires_api_key,
                key_hint=cred.key_hint if cred else None,
                updated_at=cred.updated_at if cred else None,
            )
        )
    return results


@router.put("/credentials/{provider_slug}", response_model=ProviderCredentialStatusRead)
async def upsert_workspace_credential(
    provider_slug: str,
    payload: ProviderCredentialUpsert,
    membership: WorkspaceMember = Depends(
        require_workspace_roles(WorkspaceRole.OWNER, WorkspaceRole.ADMIN)
    ),
    db: AsyncSession = Depends(get_db),
) -> ProviderCredentialStatusRead:
    provider = (
        await db.execute(select(AIProvider).where(AIProvider.slug == provider_slug))
    ).scalar_one_or_none()
    if provider is None:
        raise NotFoundError(f"Unknown AI provider '{provider_slug}'")

    clean_key = payload.api_key.strip()
    encrypted = encrypt_secret(clean_key)
    hint = mask_api_key(clean_key)

    cred = (
        await db.execute(
            select(WorkspaceProviderCredential).where(
                WorkspaceProviderCredential.workspace_id == membership.workspace_id,
                WorkspaceProviderCredential.provider_id == provider.id,
            )
        )
    ).scalar_one_or_none()

    if cred is None:
        cred = WorkspaceProviderCredential(
            workspace_id=membership.workspace_id,
            provider_id=provider.id,
            created_by_id=membership.user_id,
            encrypted_api_key=encrypted,
            key_hint=hint,
            is_active=True,
        )
        db.add(cred)
    else:
        cred.encrypted_api_key = encrypted
        cred.key_hint = hint
        cred.is_active = True

    await db.commit()
    await db.refresh(cred)

    return ProviderCredentialStatusRead(
        provider_id=provider.id,
        provider_slug=provider.slug,
        provider_name=provider.name,
        requires_api_key=provider.requires_api_key,
        is_configured=True,
        key_hint=cred.key_hint,
        updated_at=cred.updated_at,
    )


@router.delete("/credentials/{provider_slug}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_workspace_credential(
    provider_slug: str,
    membership: WorkspaceMember = Depends(
        require_workspace_roles(WorkspaceRole.OWNER, WorkspaceRole.ADMIN)
    ),
    db: AsyncSession = Depends(get_db),
) -> Response:
    provider = (
        await db.execute(select(AIProvider).where(AIProvider.slug == provider_slug))
    ).scalar_one_or_none()
    if provider is None:
        raise NotFoundError(f"Unknown AI provider '{provider_slug}'")

    cred = (
        await db.execute(
            select(WorkspaceProviderCredential).where(
                WorkspaceProviderCredential.workspace_id == membership.workspace_id,
                WorkspaceProviderCredential.provider_id == provider.id,
            )
        )
    ).scalar_one_or_none()
    if cred is not None:
        await db.delete(cred)
        await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
