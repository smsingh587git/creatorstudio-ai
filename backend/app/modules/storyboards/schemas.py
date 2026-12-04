from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class StoryboardSceneCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    visual_prompt: str = Field(default="", max_length=4000)
    narration_text: str | None = Field(default=None, max_length=4000)
    camera_notes: str | None = Field(default=None, max_length=255)
    duration_seconds: float = Field(default=4.0, gt=0.2, le=120.0)
    character_id: UUID | None = None


class StoryboardSceneUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    visual_prompt: str | None = Field(default=None, max_length=4000)
    narration_text: str | None = Field(default=None, max_length=4000)
    camera_notes: str | None = Field(default=None, max_length=255)
    duration_seconds: float | None = Field(default=None, gt=0.2, le=120.0)
    character_id: UUID | None = None
    image_asset_id: UUID | None = None
    audio_asset_id: UUID | None = None


class StoryboardSceneRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    storyboard_id: UUID
    scene_number: int
    title: str
    visual_prompt: str
    narration_text: str | None = None
    camera_notes: str | None = None
    duration_seconds: float
    character_id: UUID | None = None
    image_asset_id: UUID | None = None
    audio_asset_id: UUID | None = None
    image_url: str | None = None
    audio_url: str | None = None
    created_at: datetime


class StoryboardCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    concept: str | None = Field(default=None, max_length=4000)
    aspect_ratio: str = Field(default="16:9", pattern="^(1:1|16:9|9:16|3:4|4:3)$")
    project_id: UUID | None = None


class StoryboardRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    workspace_id: UUID
    project_id: UUID | None = None
    title: str
    concept: str | None = None
    aspect_ratio: str
    status: str
    scenes: list[StoryboardSceneRead] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
