from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.errors import ForbiddenError
from app.db.session import get_db
from app.modules.auth.dependencies import (
    get_active_workspace_membership,
    get_current_user,
    require_workspace_roles,
)
from app.modules.billing.models import (
    CreditLedgerEntry,
    LedgerEntryType,
    WorkspaceCreditBalance,
)
from app.modules.billing.schemas import (
    BillingSummaryRead,
    CreditLedgerEntryRead,
    CreditTopUpRequest,
)
from app.modules.billing.service import JOB_CREDIT_COSTS, ensure_workspace_balance
from app.modules.users.models import User
from app.modules.workspaces.models import Workspace, WorkspaceMember, WorkspaceRole

router = APIRouter(prefix="/billing", tags=["Billing"])


@router.get("/summary", response_model=BillingSummaryRead)
async def get_billing_summary(
    membership: WorkspaceMember = Depends(get_active_workspace_membership),
    db: AsyncSession = Depends(get_db),
) -> BillingSummaryRead:
    balance = await ensure_workspace_balance(
        db, workspace_id=membership.workspace_id, user_id=membership.user_id
    )
    await db.commit()
    await db.refresh(balance)

    workspace = (
        await db.execute(
            select(Workspace).where(Workspace.id == membership.workspace_id)
        )
    ).scalar_one()

    entries = (
        await db.execute(
            select(CreditLedgerEntry)
            .where(CreditLedgerEntry.workspace_id == membership.workspace_id)
            .order_by(CreditLedgerEntry.created_at.desc())
            .limit(25)
        )
    ).scalars().all()

    return BillingSummaryRead(
        workspace_id=membership.workspace_id,
        plan_tier=workspace.plan_tier,
        balance_credits=balance.balance_credits,
        lifetime_granted=balance.lifetime_granted,
        lifetime_spent=balance.lifetime_spent,
        cost_schedule=JOB_CREDIT_COSTS,
        recent_entries=[CreditLedgerEntryRead.model_validate(e) for e in entries],
    )


@router.post(
    "/topup",
    response_model=BillingSummaryRead,
    status_code=status.HTTP_200_OK,
)
async def topup_workspace_credits(
    payload: CreditTopUpRequest,
    current_user: User = Depends(get_current_user),
    membership: WorkspaceMember = Depends(
        require_workspace_roles(WorkspaceRole.OWNER, WorkspaceRole.ADMIN)
    ),
    db: AsyncSession = Depends(get_db),
) -> BillingSummaryRead:
    settings = get_settings()
    if settings.is_production and not current_user.is_superuser:
        raise ForbiddenError(
            "Direct credit top-ups in production require billing webhook or superuser authorization"
        )

    await ensure_workspace_balance(
        db, workspace_id=membership.workspace_id, user_id=membership.user_id
    )
    balance = (
        await db.execute(
            select(WorkspaceCreditBalance)
            .where(WorkspaceCreditBalance.workspace_id == membership.workspace_id)
            .with_for_update()
        )
    ).scalar_one()
    balance.balance_credits += payload.amount_credits
    balance.lifetime_granted += payload.amount_credits
    db.add(
        CreditLedgerEntry(
            workspace_id=membership.workspace_id,
            user_id=membership.user_id,
            entry_type=LedgerEntryType.GRANT.value,
            amount_credits=payload.amount_credits,
            balance_after=balance.balance_credits,
            description=payload.reason.strip(),
        )
    )
    await db.commit()
    return await get_billing_summary(membership=membership, db=db)
