from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class AssetUploadUrlRequest(BaseModel):
    filename: str = Field(min_length=1, max_length=255)
    asset_type: str = Field(pattern="^(image|video|audio|document|composition)$")
    mime_type: str = Field(min_length=3, max_length=120)
    size_bytes: int = Field(ge=0, le=500_000_000)
    project_id: UUID | None = None


class AssetUploadUrlResponse(BaseModel):
    upload_url: str
    storage_key: str
    bucket: str
    expires_in_seconds: int


class AssetCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    asset_type: str = Field(pattern="^(image|video|audio|document|composition)$")
    mime_type: str = Field(min_length=3, max_length=120)
    storage_key: str = Field(min_length=5, max_length=1024)
    size_bytes: int = Field(ge=0, le=500_000_000)
    project_id: UUID | None = None
    metadata_json: dict[str, Any] = Field(default_factory=dict)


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
    download_url: str | None = None
    created_at: datetime
