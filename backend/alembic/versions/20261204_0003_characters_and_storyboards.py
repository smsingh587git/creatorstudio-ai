"""Add characters, storyboards, and storyboard_scenes tables

Revision ID: 20261204_0003
Revises: 20261204_0002
Create Date: 2026-12-04 13:24:00
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20261204_0003"
down_revision: Union[str, Sequence[str], None] = "20261204_0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

json_type = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")


def upgrade() -> None:
    op.create_table(
        "characters",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("workspace_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("created_by_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("reference_asset_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("visual_prompt", sa.Text(), server_default="", nullable=False),
        sa.Column("voice_name", sa.String(length=80), nullable=True),
        sa.Column("metadata_json", json_type, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], name=op.f("fk_characters_created_by_id_users"), ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["reference_asset_id"], ["assets.id"], name=op.f("fk_characters_reference_asset_id_assets"), ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], name=op.f("fk_characters_workspace_id_workspaces"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_characters")),
    )
    op.create_index(op.f("ix_characters_workspace_id"), "characters", ["workspace_id"], unique=False)
    op.create_index(op.f("ix_characters_created_by_id"), "characters", ["created_by_id"], unique=False)
    op.create_index(op.f("ix_characters_reference_asset_id"), "characters", ["reference_asset_id"], unique=False)

    op.create_table(
        "storyboards",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("workspace_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("project_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("created_by_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("concept", sa.Text(), nullable=True),
        sa.Column("aspect_ratio", sa.String(length=20), server_default="16:9", nullable=False),
        sa.Column("status", sa.String(length=32), server_default="draft", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], name=op.f("fk_storyboards_created_by_id_users"), ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], name=op.f("fk_storyboards_project_id_projects"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], name=op.f("fk_storyboards_workspace_id_workspaces"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_storyboards")),
    )
    op.create_index(op.f("ix_storyboards_workspace_id"), "storyboards", ["workspace_id"], unique=False)
    op.create_index(op.f("ix_storyboards_project_id"), "storyboards", ["project_id"], unique=False)
    op.create_index(op.f("ix_storyboards_created_by_id"), "storyboards", ["created_by_id"], unique=False)

    op.create_table(
        "storyboard_scenes",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("workspace_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("storyboard_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("character_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("image_asset_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("audio_asset_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("scene_number", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("visual_prompt", sa.Text(), server_default="", nullable=False),
        sa.Column("narration_text", sa.Text(), nullable=True),
        sa.Column("camera_notes", sa.String(length=255), nullable=True),
        sa.Column("duration_seconds", sa.Float(), server_default="4.0", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["audio_asset_id"], ["assets.id"], name=op.f("fk_storyboard_scenes_audio_asset_id_assets"), ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["character_id"], ["characters.id"], name=op.f("fk_storyboard_scenes_character_id_characters"), ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["image_asset_id"], ["assets.id"], name=op.f("fk_storyboard_scenes_image_asset_id_assets"), ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["storyboard_id"], ["storyboards.id"], name=op.f("fk_storyboard_scenes_storyboard_id_storyboards"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], name=op.f("fk_storyboard_scenes_workspace_id_workspaces"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_storyboard_scenes")),
        sa.UniqueConstraint("storyboard_id", "scene_number", name="uq_storyboard_scenes_number"),
    )
    op.create_index(op.f("ix_storyboard_scenes_workspace_id"), "storyboard_scenes", ["workspace_id"], unique=False)
    op.create_index(op.f("ix_storyboard_scenes_storyboard_id"), "storyboard_scenes", ["storyboard_id"], unique=False)
    op.create_index(op.f("ix_storyboard_scenes_character_id"), "storyboard_scenes", ["character_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_storyboard_scenes_character_id"), table_name="storyboard_scenes")
    op.drop_index(op.f("ix_storyboard_scenes_storyboard_id"), table_name="storyboard_scenes")
    op.drop_index(op.f("ix_storyboard_scenes_workspace_id"), table_name="storyboard_scenes")
    op.drop_table("storyboard_scenes")

    op.drop_index(op.f("ix_storyboards_created_by_id"), table_name="storyboards")
    op.drop_index(op.f("ix_storyboards_project_id"), table_name="storyboards")
    op.drop_index(op.f("ix_storyboards_workspace_id"), table_name="storyboards")
    op.drop_table("storyboards")

    op.drop_index(op.f("ix_characters_reference_asset_id"), table_name="characters")
    op.drop_index(op.f("ix_characters_created_by_id"), table_name="characters")
    op.drop_index(op.f("ix_characters_workspace_id"), table_name="characters")
    op.drop_table("characters")
