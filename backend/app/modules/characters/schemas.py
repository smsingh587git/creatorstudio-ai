from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class CharacterCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=2000)
    visual_prompt: str = Field(default="", max_length=4000)
    voice_name: str | None = Field(default=None, max_length=80)
    reference_asset_id: UUID | None = None


class CharacterUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=2000)
    visual_prompt: str | None = Field(default=None, max_length=4000)
    voice_name: str | None = Field(default=None, max_length=80)
    reference_asset_id: UUID | None = None


class CharacterRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    workspace_id: UUID
    created_by_id: UUID | None = None
    reference_asset_id: UUID | None = None
    reference_image_url: str | None = None
    name: str
    description: str | None = None
    visual_prompt: str
    voice_name: str | None = None
    metadata_json: dict[str, Any]
    created_at: datetime
    updated_at: datetime
