from enum import StrEnum
from uuid import UUID

from sqlalchemy import ForeignKey, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import (
    Base,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
    WorkspaceScopedMixin,
)


class LedgerEntryType(StrEnum):
    GRANT = "grant"
    DEBIT = "debit"
    REFUND = "refund"


class WorkspaceCreditBalance(UUIDPrimaryKeyMixin, WorkspaceScopedMixin, TimestampMixin, Base):
    __tablename__ = "workspace_credit_balances"

    balance_credits: Mapped[int] = mapped_column(
        Integer, default=100, server_default="100", nullable=False
    )
    lifetime_granted: Mapped[int] = mapped_column(
        Integer, default=100, server_default="100", nullable=False
    )
    lifetime_spent: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0", nullable=False
    )


class CreditLedgerEntry(UUIDPrimaryKeyMixin, WorkspaceScopedMixin, TimestampMixin, Base):
    __tablename__ = "credit_ledger_entries"

    user_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    generation_job_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("generation_jobs.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    entry_type: Mapped[str] = mapped_column(String(24), nullable=False, index=True)
    amount_credits: Mapped[int] = mapped_column(Integer, nullable=False)
    balance_after: Mapped[int] = mapped_column(Integer, nullable=False)
    description: Mapped[str] = mapped_column(String(255), nullable=False)
