from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class AIModelRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    provider_id: UUID
    model_key: str
    display_name: str
    modality: str
    capabilities_json: dict[str, Any]
    is_active: bool


class AIProviderRead(BaseModel):
    """Public-safe provider metadata — never exposes credentials or API keys."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    slug: str
    name: str
    provider_type: str
    base_url: str | None = None
    is_enabled: bool
    requires_api_key: bool
    config_schema_json: dict[str, Any]
