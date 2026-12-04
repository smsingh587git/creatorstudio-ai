from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import PurePosixPath
from uuid import UUID

import boto3
from botocore.client import Config

from app.core.config import Settings, get_settings


@dataclass(frozen=True, slots=True)
class PresignedUploadTarget:
    upload_url: str
    object_key: str
    bucket: str


class ObjectStorageInterface(ABC):
    """Abstraction over S3-compatible object storage providers."""

    @abstractmethod
    def build_object_key(
        self,
        *,
        workspace_id: UUID,
        category: str,
        filename: str,
        project_id: UUID | None = None,
    ) -> str:
        """Generate a workspace-isolated object storage key."""

    @abstractmethod
    def create_presigned_upload_url(
        self,
        *,
        object_key: str,
        content_type: str,
        expires_in_seconds: int = 900,
    ) -> PresignedUploadTarget:
        """Create a short-lived presigned PUT URL without exposing storage credentials."""


class S3ObjectStorage(ObjectStorageInterface):
    """S3 / MinIO / Cloudflare R2 compatible object storage implementation."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()

    def _client(self):
        return boto3.client(
            "s3",
            endpoint_url=self._settings.S3_ENDPOINT_URL,
            aws_access_key_id=self._settings.S3_ACCESS_KEY_ID,
            aws_secret_access_key=self._settings.S3_SECRET_ACCESS_KEY,
            region_name=self._settings.S3_REGION,
            use_ssl=self._settings.S3_USE_SSL,
            config=Config(signature_version="s3v4"),
        )

    def build_object_key(
        self,
        *,
        workspace_id: UUID,
        category: str,
        filename: str,
        project_id: UUID | None = None,
    ) -> str:
        safe_name = PurePosixPath(filename).name
        if project_id is not None:
            return f"workspaces/{workspace_id}/projects/{project_id}/{category}/{safe_name}"
        return f"workspaces/{workspace_id}/{category}/{safe_name}"

    def create_presigned_upload_url(
        self,
        *,
        object_key: str,
        content_type: str,
        expires_in_seconds: int = 900,
    ) -> PresignedUploadTarget:
        client = self._client()
        url = client.generate_presigned_url(
            ClientMethod="put_object",
            Params={
                "Bucket": self._settings.S3_BUCKET_NAME,
                "Key": object_key,
                "ContentType": content_type,
            },
            ExpiresIn=expires_in_seconds,
        )
        return PresignedUploadTarget(
            upload_url=url,
            object_key=object_key,
            bucket=self._settings.S3_BUCKET_NAME,
        )
