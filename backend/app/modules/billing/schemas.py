from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class CreditLedgerEntryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    generation_job_id: UUID | None = None
    entry_type: str
    amount_credits: int
    balance_after: int
    description: str
    created_at: datetime


class BillingSummaryRead(BaseModel):
    workspace_id: UUID
    plan_tier: str
    balance_credits: int
    lifetime_granted: int
    lifetime_spent: int
    cost_schedule: dict[str, int]
    recent_entries: list[CreditLedgerEntryRead]


class CreditTopUpRequest(BaseModel):
    amount_credits: int = Field(ge=1, le=10_000)
    reason: str = Field(default="Development credit top-up", max_length=200)
