from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from app.core.errors import AppException
from app.modules.billing.models import (
    CreditLedgerEntry,
    LedgerEntryType,
    WorkspaceCreditBalance,
)
from app.modules.generation_jobs.models import GenerationJob

STARTER_GRANT_CREDITS = 100

JOB_CREDIT_COSTS: dict[str, int] = {
    "llm": 1,
    "image": 5,
    "audio": 3,
    "video": 20,
    "render": 10,
}


def cost_for_job_type(job_type: str) -> int:
    return JOB_CREDIT_COSTS.get(job_type, 1)


async def ensure_workspace_balance(
    db: AsyncSession,
    *,
    workspace_id: UUID,
    user_id: UUID | None = None,
) -> WorkspaceCreditBalance:
    balance = (
        await db.execute(
            select(WorkspaceCreditBalance).where(
                WorkspaceCreditBalance.workspace_id == workspace_id
            )
        )
    ).scalar_one_or_none()
    if balance is not None:
        return balance

    balance = WorkspaceCreditBalance(
        workspace_id=workspace_id,
        balance_credits=STARTER_GRANT_CREDITS,
        lifetime_granted=STARTER_GRANT_CREDITS,
        lifetime_spent=0,
    )
    db.add(balance)
    await db.flush()
    db.add(
        CreditLedgerEntry(
            workspace_id=workspace_id,
            user_id=user_id,
            entry_type=LedgerEntryType.GRANT.value,
            amount_credits=STARTER_GRANT_CREDITS,
            balance_after=STARTER_GRANT_CREDITS,
            description="Starter workspace credit grant",
        )
    )
    await db.flush()
    return balance


async def reserve_credits_for_job(
    db: AsyncSession,
    *,
    workspace_id: UUID,
    user_id: UUID | None,
    job_id: UUID | None,
    job_type: str,
    description: str | None = None,
) -> int:
    """Atomically reserve credits for a queued job or workflow."""
    cost = cost_for_job_type(job_type)
    await ensure_workspace_balance(db, workspace_id=workspace_id, user_id=user_id)

    balance = (
        await db.execute(
            select(WorkspaceCreditBalance)
            .where(WorkspaceCreditBalance.workspace_id == workspace_id)
            .with_for_update()
        )
    ).scalar_one()

    if balance.balance_credits < cost:
        raise AppException(
            f"Insufficient credits: requires {cost}, available {balance.balance_credits}.",
            code="INSUFFICIENT_CREDITS",
            status_code=402,
            details={
                "required": cost,
                "available": balance.balance_credits,
                "job_type": job_type,
            },
        )

    balance.balance_credits -= cost
    balance.lifetime_spent += cost
    db.add(
        CreditLedgerEntry(
            workspace_id=workspace_id,
            user_id=user_id,
            generation_job_id=job_id,
            entry_type=LedgerEntryType.DEBIT.value,
            amount_credits=-cost,
            balance_after=balance.balance_credits,
            description=description or f"Reserved {cost} credits for {job_type} job",
        )
    )
    await db.flush()
    return cost


def refund_credits_for_failed_job_sync(db: Session, job: GenerationJob) -> int:
    """Idempotently refund reserved credits inside Celery worker when a job fails."""
    existing_refund = db.execute(
        select(CreditLedgerEntry.id).where(
            CreditLedgerEntry.generation_job_id == job.id,
            CreditLedgerEntry.entry_type == LedgerEntryType.REFUND.value,
        )
    ).scalar_one_or_none()
    if existing_refund is not None:
        return 0

    debit_entry = db.execute(
        select(CreditLedgerEntry).where(
            CreditLedgerEntry.generation_job_id == job.id,
            CreditLedgerEntry.entry_type == LedgerEntryType.DEBIT.value,
        )
    ).scalar_one_or_none()
    if debit_entry is None:
        return 0

    refund_amount = abs(debit_entry.amount_credits)
    balance = db.execute(
        select(WorkspaceCreditBalance)
        .where(WorkspaceCreditBalance.workspace_id == job.workspace_id)
        .with_for_update()
    ).scalar_one_or_none()
    if balance is None:
        return 0

    balance.balance_credits += refund_amount
    balance.lifetime_spent = max(0, balance.lifetime_spent - refund_amount)
    db.add(
        CreditLedgerEntry(
            workspace_id=job.workspace_id,
            user_id=job.user_id,
            generation_job_id=job.id,
            entry_type=LedgerEntryType.REFUND.value,
            amount_credits=refund_amount,
            balance_after=balance.balance_credits,
            description=f"Automatic refund for failed {job.job_type} job",
        )
    )
    return refund_amount
