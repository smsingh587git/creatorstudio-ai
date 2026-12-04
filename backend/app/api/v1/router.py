from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, status
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.core.redis import check_redis_health
from app.db.session import check_postgres_health
from app.modules.admin.router import router as admin_router
from app.modules.ai_providers.router import router as ai_providers_router
from app.modules.assets.router import router as assets_router
from app.modules.audio_generation.router import router as audio_generation_router
from app.modules.auth.router import router as auth_router
from app.modules.billing.router import router as billing_router
from app.modules.characters.router import router as characters_router
from app.modules.generation_jobs.router import router as generation_jobs_router
from app.modules.image_generation.router import router as image_generation_router
from app.modules.llm.router import router as llm_router
from app.modules.projects.router import router as projects_router
from app.modules.rendering.router import router as rendering_router
from app.modules.storyboards.router import router as storyboards_router
from app.modules.users.router import router as users_router
from app.modules.video_generation.router import router as video_generation_router
from app.modules.workflows.router import router as workflows_router
from app.modules.workspaces.router import router as workspaces_router

api_v1_router = APIRouter()


@api_v1_router.get("/health", tags=["System"])
async def health_check() -> JSONResponse:
    settings = get_settings()
    postgres = await check_postgres_health()
    redis = await check_redis_health()

    all_healthy = postgres["status"] == "ok" and redis["status"] == "ok"
    payload: dict[str, Any] = {
        "status": "ok" if all_healthy else "degraded",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
        "timestamp": datetime.now(UTC).isoformat(),
        "checks": {
            "postgresql": postgres,
            "redis": redis,
        },
    }
    http_status = status.HTTP_200_OK if all_healthy else status.HTTP_503_SERVICE_UNAVAILABLE
    return JSONResponse(status_code=http_status, content=payload)


api_v1_router.include_router(auth_router)
api_v1_router.include_router(users_router)
api_v1_router.include_router(workspaces_router)
api_v1_router.include_router(projects_router)
api_v1_router.include_router(assets_router)
api_v1_router.include_router(characters_router)
api_v1_router.include_router(ai_providers_router)
api_v1_router.include_router(image_generation_router)
api_v1_router.include_router(video_generation_router)
api_v1_router.include_router(audio_generation_router)
api_v1_router.include_router(llm_router)
api_v1_router.include_router(generation_jobs_router)
api_v1_router.include_router(workflows_router)
api_v1_router.include_router(storyboards_router)
api_v1_router.include_router(rendering_router)
api_v1_router.include_router(billing_router)
api_v1_router.include_router(admin_router)
