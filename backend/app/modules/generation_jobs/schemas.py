from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class GenerationJobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    workspace_id: UUID
    project_id: UUID | None = None
    user_id: UUID | None = None
    ai_model_id: UUID | None = None
    job_type: str
    status: str
    celery_task_id: str | None = None
    input_payload: dict[str, Any]
    output_payload: dict[str, Any]
    error_message: str | None = None
    download_url: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime
