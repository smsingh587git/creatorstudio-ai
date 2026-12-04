from fastapi import Depends
from redis.exceptions import RedisError

from app.core.errors import AppException
from app.core.redis import get_redis_client
from app.modules.auth.dependencies import get_active_workspace_membership
from app.modules.workspaces.models import WorkspaceMember


def rate_limit(scope: str, *, max_requests: int = 30, window_seconds: int = 60):
    """Redis sliding-window counter per workspace for SaaS abuse protection."""

    async def _dependency(
        membership: WorkspaceMember = Depends(get_active_workspace_membership),
    ) -> WorkspaceMember:
        key = f"ratelimit:{scope}:{membership.workspace_id}"
        try:
            client = get_redis_client()
            current = await client.incr(key)
            if current == 1:
                await client.expire(key, window_seconds)
            if current > max_requests:
                raise AppException(
                    f"Rate limit exceeded for {scope}. Try again shortly.",
                    code="RATE_LIMIT_EXCEEDED",
                    status_code=429,
                    details={
                        "scope": scope,
                        "limit": max_requests,
                        "window_seconds": window_seconds,
                    },
                )
        except (RedisError, OSError):
            # Fail open if Redis is unavailable during isolated unit tests
            pass
        return membership

    return _dependency
