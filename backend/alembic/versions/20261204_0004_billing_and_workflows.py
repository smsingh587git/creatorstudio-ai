"""Add billing credit ledger and workflow_runs tables

Revision ID: 20261204_0004
Revises: 20261204_0003
Create Date: 2026-12-04 13:42:00
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20261204_0004"
down_revision: Union[str, Sequence[str], None] = "20261204_0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

json_type = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")


def upgrade() -> None:
    op.create_table(
        "workspace_credit_balances",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("workspace_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("balance_credits", sa.Integer(), server_default="100", nullable=False),
        sa.Column("lifetime_granted", sa.Integer(), server_default="100", nullable=False),
        sa.Column("lifetime_spent", sa.Integer(), server_default="0", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], name=op.f("fk_workspace_credit_balances_workspace_id_workspaces"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_workspace_credit_balances")),
        sa.UniqueConstraint("workspace_id", name=op.f("uq_workspace_credit_balances_workspace_id")),
    )
    op.create_index(op.f("ix_workspace_credit_balances_workspace_id"), "workspace_credit_balances", ["workspace_id"], unique=True)

    op.create_table(
        "credit_ledger_entries",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("workspace_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("user_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("generation_job_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("entry_type", sa.String(length=24), nullable=False),
        sa.Column("amount_credits", sa.Integer(), nullable=False),
        sa.Column("balance_after", sa.Integer(), nullable=False),
        sa.Column("description", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["generation_job_id"], ["generation_jobs.id"], name=op.f("fk_credit_ledger_entries_generation_job_id_generation_jobs"), ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_credit_ledger_entries_user_id_users"), ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], name=op.f("fk_credit_ledger_entries_workspace_id_workspaces"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_credit_ledger_entries")),
    )
    op.create_index(op.f("ix_credit_ledger_entries_workspace_id"), "credit_ledger_entries", ["workspace_id"], unique=False)
    op.create_index(op.f("ix_credit_ledger_entries_user_id"), "credit_ledger_entries", ["user_id"], unique=False)
    op.create_index(op.f("ix_credit_ledger_entries_generation_job_id"), "credit_ledger_entries", ["generation_job_id"], unique=False)
    op.create_index(op.f("ix_credit_ledger_entries_entry_type"), "credit_ledger_entries", ["entry_type"], unique=False)

    op.create_table(
        "workflow_runs",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("workspace_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("project_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("user_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("storyboard_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("workflow_type", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=32), server_default="queued", nullable=False),
        sa.Column("celery_task_id", sa.String(length=255), nullable=True),
        sa.Column("input_payload", json_type, nullable=False),
        sa.Column("output_payload", json_type, nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], name=op.f("fk_workflow_runs_project_id_projects"), ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["storyboard_id"], ["storyboards.id"], name=op.f("fk_workflow_runs_storyboard_id_storyboards"), ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_workflow_runs_user_id_users"), ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], name=op.f("fk_workflow_runs_workspace_id_workspaces"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_workflow_runs")),
    )
    op.create_index(op.f("ix_workflow_runs_workspace_id"), "workflow_runs", ["workspace_id"], unique=False)
    op.create_index(op.f("ix_workflow_runs_project_id"), "workflow_runs", ["project_id"], unique=False)
    op.create_index(op.f("ix_workflow_runs_user_id"), "workflow_runs", ["user_id"], unique=False)
    op.create_index(op.f("ix_workflow_runs_storyboard_id"), "workflow_runs", ["storyboard_id"], unique=False)
    op.create_index(op.f("ix_workflow_runs_workflow_type"), "workflow_runs", ["workflow_type"], unique=False)
    op.create_index(op.f("ix_workflow_runs_status"), "workflow_runs", ["status"], unique=False)
    op.create_index(op.f("ix_workflow_runs_celery_task_id"), "workflow_runs", ["celery_task_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_workflow_runs_celery_task_id"), table_name="workflow_runs")
    op.drop_index(op.f("ix_workflow_runs_status"), table_name="workflow_runs")
    op.drop_index(op.f("ix_workflow_runs_workflow_type"), table_name="workflow_runs")
    op.drop_index(op.f("ix_workflow_runs_storyboard_id"), table_name="workflow_runs")
    op.drop_index(op.f("ix_workflow_runs_user_id"), table_name="workflow_runs")
    op.drop_index(op.f("ix_workflow_runs_project_id"), table_name="workflow_runs")
    op.drop_index(op.f("ix_workflow_runs_workspace_id"), table_name="workflow_runs")
    op.drop_table("workflow_runs")

    op.drop_index(op.f("ix_credit_ledger_entries_entry_type"), table_name="credit_ledger_entries")
    op.drop_index(op.f("ix_credit_ledger_entries_generation_job_id"), table_name="credit_ledger_entries")
    op.drop_index(op.f("ix_credit_ledger_entries_user_id"), table_name="credit_ledger_entries")
    op.drop_index(op.f("ix_credit_ledger_entries_workspace_id"), table_name="credit_ledger_entries")
    op.drop_table("credit_ledger_entries")

    op.drop_index(op.f("ix_workspace_credit_balances_workspace_id"), table_name="workspace_credit_balances")
    op.drop_table("workspace_credit_balances")
