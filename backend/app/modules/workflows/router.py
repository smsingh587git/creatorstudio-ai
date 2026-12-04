from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppException, NotFoundError
from app.core.rate_limit import rate_limit
from app.db.session import get_db
from app.modules.ai_providers.models import (
    AIModel,
    AIProvider,
    WorkspaceProviderCredential,
)
from app.modules.auth.dependencies import (
    get_active_workspace_membership,
    require_workspace_roles,
)
from app.modules.projects.models import Project
from app.modules.workflows.models import WorkflowRun
from app.modules.workflows.schemas import ConceptToStoryboardRequest, WorkflowRunRead
from app.modules.workspaces.models import WorkspaceMember, WorkspaceRole
from app.workers.tasks import run_concept_to_storyboard_workflow

router = APIRouter(prefix="/workflows", tags=["Workflows"])


@router.get("/status")
async def workflows_status(
    membership: WorkspaceMember = Depends(get_active_workspace_membership),
) -> dict[str, object]:
    return {
        "module": "Workflows",
        "workspace_id": str(membership.workspace_id),
        "phase": 5,
        "status": "enabled",
        "execution_enabled": True,
    }


@router.get("", response_model=list[WorkflowRunRead])
async def list_workflows(
    membership: WorkspaceMember = Depends(get_active_workspace_membership),
    db: AsyncSession = Depends(get_db),
) -> list[WorkflowRunRead]:
    stmt = (
        select(WorkflowRun)
        .where(WorkflowRun.workspace_id == membership.workspace_id)
        .order_by(WorkflowRun.created_at.desc())
        .limit(30)
    )
    items = (await db.execute(stmt)).scalars().all()
    return [WorkflowRunRead.model_validate(item) for item in items]


@router.get("/{workflow_id}", response_model=WorkflowRunRead)
async def get_workflow(
    workflow_id: UUID,
    membership: WorkspaceMember = Depends(get_active_workspace_membership),
    db: AsyncSession = Depends(get_db),
) -> WorkflowRunRead:
    workflow = (
        await db.execute(
            select(WorkflowRun).where(
                WorkflowRun.id == workflow_id,
                WorkflowRun.workspace_id == membership.workspace_id,
            )
        )
    ).scalar_one_or_none()
    if workflow is None:
        raise NotFoundError("Workflow run not found in active workspace")
    return WorkflowRunRead.model_validate(workflow)


@router.post(
    "/concept-to-storyboard",
    response_model=WorkflowRunRead,
    status_code=status.HTTP_202_ACCEPTED,
)
async def launch_concept_to_storyboard_workflow(
    payload: ConceptToStoryboardRequest,
    membership: WorkspaceMember = Depends(
        require_workspace_roles(
            WorkspaceRole.OWNER,
            WorkspaceRole.ADMIN,
            WorkspaceRole.EDITOR,
        )
    ),
    _: WorkspaceMember = Depends(rate_limit("workflows", max_requests=15, window_seconds=60)),
    db: AsyncSession = Depends(get_db),
) -> WorkflowRunRead:
    model_row = (
        await db.execute(
            select(AIModel, AIProvider)
            .join(AIProvider, AIModel.provider_id == AIProvider.id)
            .where(
                AIModel.model_key == payload.llm_model_key,
                AIModel.modality == "llm",
                AIModel.is_active.is_(True),
                AIProvider.is_enabled.is_(True),
            )
        )
    ).first()
    if model_row is None:
        raise NotFoundError(f"Active LLM model '{payload.llm_model_key}' not found")
    ai_model, provider = model_row

    if payload.project_id is not None:
        proj_ok = (
            await db.execute(
                select(Project.id).where(
                    Project.id == payload.project_id,
                    Project.workspace_id == membership.workspace_id,
                )
            )
        ).scalar_one_or_none()
        if proj_ok is None:
            raise NotFoundError("Project not found in active workspace")

    if provider.requires_api_key:
        cred_ok = (
            await db.execute(
                select(WorkspaceProviderCredential.id).where(
                    WorkspaceProviderCredential.workspace_id == membership.workspace_id,
                    WorkspaceProviderCredential.provider_id == provider.id,
                    WorkspaceProviderCredential.is_active.is_(True),
                )
            )
        ).scalar_one_or_none()
        if cred_ok is None:
            raise AppException(
                f"Configure an API key for provider '{provider.slug}' in Settings before running this workflow.",
                code="PROVIDER_KEY_MISSING",
                status_code=400,
                details={"provider_slug": provider.slug},
            )

    workflow = WorkflowRun(
        workspace_id=membership.workspace_id,
        project_id=payload.project_id,
        user_id=membership.user_id,
        name=payload.title.strip(),
        workflow_type="concept_to_storyboard",
        status="queued",
        input_payload={
            "title": payload.title.strip(),
            "concept": payload.concept.strip(),
            "scene_count": payload.scene_count,
            "aspect_ratio": payload.aspect_ratio,
            "provider_slug": provider.slug,
            "model_key": ai_model.model_key,
        },
        output_payload={},
    )
    db.add(workflow)
    await db.flush()

    async_result = run_concept_to_storyboard_workflow.delay(str(workflow.id))
    workflow.celery_task_id = async_result.id
    await db.commit()
    await db.refresh(workflow)
    return WorkflowRunRead.model_validate(workflow)
