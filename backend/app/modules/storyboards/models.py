from uuid import UUID

from sqlalchemy import Float, ForeignKey, Integer, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import (
    Base,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
    WorkspaceScopedMixin,
)


class Storyboard(UUIDPrimaryKeyMixin, WorkspaceScopedMixin, TimestampMixin, Base):
    __tablename__ = "storyboards"

    project_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    created_by_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    concept: Mapped[str | None] = mapped_column(Text, nullable=True)
    aspect_ratio: Mapped[str] = mapped_column(
        String(20), default="16:9", server_default="16:9", nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(32), default="draft", server_default="draft", nullable=False
    )

    scenes = relationship(
        "StoryboardScene",
        back_populates="storyboard",
        order_by="StoryboardScene.scene_number",
        cascade="all, delete-orphan",
    )


class StoryboardScene(UUIDPrimaryKeyMixin, WorkspaceScopedMixin, TimestampMixin, Base):
    __tablename__ = "storyboard_scenes"
    __table_args__ = (
        UniqueConstraint("storyboard_id", "scene_number", name="uq_storyboard_scenes_number"),
    )

    storyboard_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("storyboards.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    character_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("characters.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    image_asset_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("assets.id", ondelete="SET NULL"),
        nullable=True,
    )
    audio_asset_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("assets.id", ondelete="SET NULL"),
        nullable=True,
    )
    scene_number: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    visual_prompt: Mapped[str] = mapped_column(Text, default="", server_default="", nullable=False)
    narration_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    camera_notes: Mapped[str | None] = mapped_column(String(255), nullable=True)
    duration_seconds: Mapped[float] = mapped_column(
        Float, default=4.0, server_default="4.0", nullable=False
    )

    storyboard = relationship("Storyboard", back_populates="scenes")
