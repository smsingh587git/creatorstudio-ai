from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.modules.ai_providers.models import AIModel, AIProvider
from app.modules.ai_providers.schemas import AIModelRead, AIProviderRead
from app.modules.auth.dependencies import get_current_user
from app.modules.users.models import User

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
