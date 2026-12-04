from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ConceptToStoryboardRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    concept: str = Field(min_length=5, max_length=4000)
    scene_count: int = Field(default=3, ge=2, le=6)
    aspect_ratio: str = Field(default="16:9", pattern="^(1:1|16:9|9:16|3:4|4:3)$")
    llm_model_key: str = Field(default="gemini-4-hydrogen", min_length=2, max_length=150)
    project_id: UUID | None = None


class WorkflowRunRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    workspace_id: UUID
    project_id: UUID | None = None
    storyboard_id: UUID | None = None
    name: str
    workflow_type: str
    status: str
    celery_task_id: str | None = None
    input_payload: dict[str, Any]
    output_payload: dict[str, Any]
    error_message: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime
