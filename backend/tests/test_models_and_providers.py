from uuid import UUID

from app.core.config import Settings
from app.core.storage import S3ObjectStorage
from app.providers.base import (
    GenerationRequest,
    GenerationResult,
    ImageGenerationProvider,
    ProviderCapabilities,
    ProviderRegistry,
)
from app.workers.celery_app import celery_app
from app.workers.tasks import system_ping


class _StubContractProvider(ImageGenerationProvider):
    slug = "contract-stub"
    display_name = "Contract Stub"

    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(modality="image")

    async def health_check(self) -> bool:
        return True

    async def generate_image(self, request: GenerationRequest) -> GenerationResult:
        return GenerationResult(
            provider_slug=self.slug,
            model_key=request.model_key,
            status="contract_only",
        )


def test_provider_registry_and_abstraction() -> None:
    registry = ProviderRegistry()
    provider = _StubContractProvider()
    registry.register(provider)

    assert registry.list_slugs() == ["contract-stub"]
    assert registry.get("contract-stub") is provider
    assert provider.capabilities().modality == "image"


def test_s3_object_key_workspace_isolation() -> None:
    storage = S3ObjectStorage()
    ws_id = UUID("11111111-1111-1111-1111-111111111111")
    project_id = UUID("22222222-2222-2222-2222-222222222222")

    key = storage.build_object_key(
        workspace_id=ws_id,
        project_id=project_id,
        category="images",
        filename="../../evil/path/frame.png",
    )
    assert key == f"workspaces/{ws_id}/projects/{project_id}/images/frame.png"

    unique_key = storage.build_object_key(
        workspace_id=ws_id,
        category="image",
        filename="hero shot.png",
        unique_prefix=True,
    )
    assert unique_key.startswith(f"workspaces/{ws_id}/image/")
    assert unique_key.endswith("-hero_shot.png")


def test_s3_presigned_url_uses_public_endpoint() -> None:
    settings = Settings(
        S3_ENDPOINT_URL="http://s3:9000",
        S3_PUBLIC_ENDPOINT_URL="http://localhost:9000",
        S3_ACCESS_KEY_ID="test-access",
        S3_SECRET_ACCESS_KEY="test-secret",
        S3_BUCKET_NAME="creatorstudio-assets",
    )
    storage = S3ObjectStorage(settings)
    target = storage.create_presigned_upload_url(
        object_key="workspaces/ws1/image/demo.png",
        content_type="image/png",
    )
    assert target.upload_url.startswith("http://localhost:9000/creatorstudio-assets/")
    assert target.bucket == "creatorstudio-assets"


def test_celery_app_and_ping_task() -> None:
    from app.modules.billing.service import cost_for_job_type

    assert "creatorstudio.system.ping" in celery_app.tasks
    assert "creatorstudio.generation.run_job" in celery_app.tasks
    assert "creatorstudio.rendering.storyboard" in celery_app.tasks
    assert "creatorstudio.workflows.concept_to_storyboard" in celery_app.tasks
    assert cost_for_job_type("llm") == 1
    assert cost_for_job_type("video") == 20
    assert cost_for_job_type("render") == 10
    result = system_ping()
    assert result["status"] == "ok"
    assert result["worker"] == "creatorstudio"


def test_provider_factory_resolution() -> None:
    from app.core.errors import AppException
    from app.providers.elevenlabs import ElevenLabsAdapter
    from app.providers.factory import resolve_provider_adapter
    from app.providers.gemini import GeminiMultimodalAdapter
    from app.providers.openai_compat import OpenAIAdapter

    gemini = resolve_provider_adapter(provider_slug="google-gemini", api_key="test-key")
    openai = resolve_provider_adapter(provider_slug="openai", api_key="test-key")
    elevenlabs = resolve_provider_adapter(provider_slug="elevenlabs", api_key="test-key")
    assert isinstance(gemini, GeminiMultimodalAdapter)
    assert isinstance(openai, OpenAIAdapter)
    assert isinstance(elevenlabs, ElevenLabsAdapter)

    try:
        resolve_provider_adapter(provider_slug="unknown-vendor", api_key="test-key")
        raise AssertionError("Expected AppException for unsupported provider")
    except AppException as exc:
        assert exc.status_code == 501
