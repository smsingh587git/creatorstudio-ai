from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class AssetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    workspace_id: UUID
    project_id: UUID | None = None
    name: str
    asset_type: str
    mime_type: str
    storage_bucket: str
    storage_key: str
    size_bytes: int
    metadata_json: dict[str, Any]
    created_at: datetime
