"""Add workspace_provider_credentials table

Revision ID: 20261204_0002
Revises: 20261203_0001
Create Date: 2026-12-04 12:18:00
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20261204_0002"
down_revision: Union[str, Sequence[str], None] = "20261203_0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "workspace_provider_credentials",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("workspace_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("provider_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("created_by_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("encrypted_api_key", sa.Text(), nullable=False),
        sa.Column("key_hint", sa.String(length=32), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], name=op.f("fk_workspace_provider_credentials_created_by_id_users"), ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["provider_id"], ["ai_providers.id"], name=op.f("fk_workspace_provider_credentials_provider_id_ai_providers"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], name=op.f("fk_workspace_provider_credentials_workspace_id_workspaces"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_workspace_provider_credentials")),
        sa.UniqueConstraint("workspace_id", "provider_id", name="uq_workspace_provider_credentials_ws_provider"),
    )
    op.create_index(
        op.f("ix_workspace_provider_credentials_workspace_id"),
        "workspace_provider_credentials",
        ["workspace_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_workspace_provider_credentials_provider_id"),
        "workspace_provider_credentials",
        ["provider_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_workspace_provider_credentials_provider_id"), table_name="workspace_provider_credentials")
    op.drop_index(op.f("ix_workspace_provider_credentials_workspace_id"), table_name="workspace_provider_credentials")
    op.drop_table("workspace_provider_credentials")
