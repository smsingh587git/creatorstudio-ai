from uuid import UUID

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


def test_celery_app_and_ping_task() -> None:
    assert "creatorstudio.system.ping" in celery_app.tasks
    result = system_ping()
    assert result["status"] == "ok"
    assert result["worker"] == "creatorstudio"
