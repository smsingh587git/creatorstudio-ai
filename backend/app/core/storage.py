from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import PurePosixPath
from uuid import UUID, uuid4

import boto3
from botocore.client import Config
from botocore.exceptions import ClientError

from app.core.config import Settings, get_settings


@dataclass(frozen=True, slots=True)
class PresignedUploadTarget:
    upload_url: str
    object_key: str
    bucket: str
    expires_in_seconds: int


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
        unique_prefix: bool = False,
    ) -> str:
        """Generate a workspace-isolated object storage key."""

    @abstractmethod
    def ensure_bucket_exists(self) -> None:
        """Ensure the configured storage bucket exists and allows browser uploads."""

    @abstractmethod
    def create_presigned_upload_url(
        self,
        *,
        object_key: str,
        content_type: str,
        expires_in_seconds: int = 900,
    ) -> PresignedUploadTarget:
        """Create a short-lived presigned PUT URL without exposing storage credentials."""

    @abstractmethod
    def create_presigned_download_url(
        self,
        *,
        object_key: str,
        expires_in_seconds: int = 900,
        internal: bool = False,
    ) -> str:
        """Create a short-lived presigned GET URL for private asset preview/download."""

    @abstractmethod
    def get_bytes(self, *, object_key: str) -> bytes:
        """Download raw bytes from object storage inside backend/worker."""

    @abstractmethod
    def delete_object(self, *, object_key: str) -> None:
        """Delete an object from storage."""

    @abstractmethod
    def put_bytes(
        self,
        *,
        object_key: str,
        data: bytes,
        content_type: str,
    ) -> None:
        """Upload raw bytes directly from backend/worker into object storage."""


class S3ObjectStorage(ObjectStorageInterface):
    """S3 / RustFS / Cloudflare R2 compatible object storage implementation."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()

    def _client(self, *, public: bool = False):
        endpoint = (
            self._settings.S3_PUBLIC_ENDPOINT_URL or self._settings.S3_ENDPOINT_URL
            if public
            else self._settings.S3_ENDPOINT_URL
        )
        return boto3.client(
            "s3",
            endpoint_url=endpoint,
            aws_access_key_id=self._settings.S3_ACCESS_KEY_ID,
            aws_secret_access_key=self._settings.S3_SECRET_ACCESS_KEY,
            region_name=self._settings.S3_REGION,
            use_ssl=self._settings.S3_USE_SSL,
            config=Config(signature_version="s3v4", s3={"addressing_style": "path"}),
        )

    def build_object_key(
        self,
        *,
        workspace_id: UUID,
        category: str,
        filename: str,
        project_id: UUID | None = None,
        unique_prefix: bool = False,
    ) -> str:
        safe_name = PurePosixPath(filename).name.replace(" ", "_") or "file"
        leaf = f"{uuid4().hex[:8]}-{safe_name}" if unique_prefix else safe_name
        if project_id is not None:
            return f"workspaces/{workspace_id}/projects/{project_id}/{category}/{leaf}"
        return f"workspaces/{workspace_id}/{category}/{leaf}"

    def ensure_bucket_exists(self) -> None:
        client = self._client(public=False)
        bucket = self._settings.S3_BUCKET_NAME
        try:
            client.head_bucket(Bucket=bucket)
        except ClientError:
            client.create_bucket(Bucket=bucket)

        cors_rules = {
            "CORSRules": [
                {
                    "AllowedHeaders": ["*"],
                    "AllowedMethods": ["GET", "PUT", "HEAD"],
                    "AllowedOrigins": self._settings.CORS_ORIGINS or ["*"],
                    "ExposeHeaders": ["ETag"],
                    "MaxAgeSeconds": 3600,
                }
            ]
        }
        try:
            client.put_bucket_cors(Bucket=bucket, CORSConfiguration=cors_rules)
        except ClientError:
            # Some S3-compatible servers ignore or restrict programmatic CORS configuration
            pass

    def create_presigned_upload_url(
        self,
        *,
        object_key: str,
        content_type: str,
        expires_in_seconds: int = 900,
    ) -> PresignedUploadTarget:
        client = self._client(public=True)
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
            expires_in_seconds=expires_in_seconds,
        )

    def create_presigned_download_url(
        self,
        *,
        object_key: str,
        expires_in_seconds: int = 900,
        internal: bool = False,
    ) -> str:
        client = self._client(public=not internal)
        return client.generate_presigned_url(
            ClientMethod="get_object",
            Params={
                "Bucket": self._settings.S3_BUCKET_NAME,
                "Key": object_key,
            },
            ExpiresIn=expires_in_seconds,
        )

    def get_bytes(self, *, object_key: str) -> bytes:
        client = self._client(public=False)
        obj = client.get_object(Bucket=self._settings.S3_BUCKET_NAME, Key=object_key)
        return obj["Body"].read()

    def delete_object(self, *, object_key: str) -> None:
        client = self._client(public=False)
        client.delete_object(Bucket=self._settings.S3_BUCKET_NAME, Key=object_key)

    def put_bytes(
        self,
        *,
        object_key: str,
        data: bytes,
        content_type: str,
    ) -> None:
        self.ensure_bucket_exists()
        client = self._client(public=False)
        client.put_object(
            Bucket=self._settings.S3_BUCKET_NAME,
            Key=object_key,
            Body=data,
            ContentType=content_type,
        )
