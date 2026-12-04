from fastapi import APIRouter, Depends

from app.core.errors import PhaseNotImplementedError
from app.modules.auth.dependencies import get_active_workspace_membership
from app.modules.workspaces.models import WorkspaceMember


def build_phase0_router(
    *,
    prefix: str,
    tag: str,
    module_name: str,
    description: str,
    include_execute_stub: bool = False,
) -> APIRouter:
    """Create a Phase 0 module boundary router without fake execution responses."""
    router = APIRouter(prefix=prefix, tags=[tag])

    @router.get("/status")
    async def module_status(
        membership: WorkspaceMember = Depends(get_active_workspace_membership),
    ) -> dict[str, object]:
        return {
            "module": module_name,
            "workspace_id": str(membership.workspace_id),
            "phase": 0,
            "status": "foundation_ready",
            "execution_enabled": False,
            "description": description,
        }

    if include_execute_stub:

        @router.post("/execute", status_code=501)
        async def execute_not_enabled(
            _: WorkspaceMember = Depends(get_active_workspace_membership),
        ) -> None:
            raise PhaseNotImplementedError(module_name)

    return router
