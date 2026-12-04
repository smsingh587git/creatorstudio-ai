from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    project_type: str = Field(default="multi_modal", max_length=50)
    aspect_ratio: str = Field(default="16:9", max_length=20)


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    project_type: str | None = Field(default=None, max_length=50)
    status: str | None = Field(default=None, pattern="^(draft|active|archived)$")
    aspect_ratio: str | None = Field(default=None, max_length=20)


class ProjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    workspace_id: UUID
    created_by_id: UUID | None = None
    name: str
    description: str | None = None
    project_type: str
    status: str
    aspect_ratio: str
    metadata_json: dict[str, Any]
    created_at: datetime
    updated_at: datetime
