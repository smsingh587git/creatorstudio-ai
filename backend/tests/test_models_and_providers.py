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
    from app.providers.mock_studio import MockStudioAdapter
    from app.providers.openai_compat import OpenAIAdapter
    from app.providers.pollinations import PollinationsImageAdapter

    pollinations = resolve_provider_adapter(provider_slug="pollinations-free", api_key="")
    mock_studio = resolve_provider_adapter(provider_slug="mock-studio", api_key="")
    gemini = resolve_provider_adapter(provider_slug="google-gemini", api_key="test-key")
    openai = resolve_provider_adapter(provider_slug="openai", api_key="test-key")
    elevenlabs = resolve_provider_adapter(provider_slug="elevenlabs", api_key="test-key")
    assert isinstance(pollinations, PollinationsImageAdapter)
    assert isinstance(mock_studio, MockStudioAdapter)
    assert isinstance(gemini, GeminiMultimodalAdapter)
    assert isinstance(openai, OpenAIAdapter)
    assert isinstance(elevenlabs, ElevenLabsAdapter)

    try:
        resolve_provider_adapter(provider_slug="unknown-vendor", api_key="test-key")
        raise AssertionError("Expected AppException for unsupported provider")
    except AppException as exc:
        assert exc.status_code == 501


async def test_mock_studio_multimodal_outputs() -> None:
    import json
    import shutil

    from app.providers.mock_studio import MockStudioAdapter

    adapter = MockStudioAdapter()
    assert await adapter.health_check() is True

    llm_res = await adapter.generate_text(
        GenerationRequest(
            model_key="mock-llm-free",
            prompt="Write a 3-scene storyboard for 'Neon City'. Concept: A lone runner crosses neon rooftops.",
            parameters={"system_instruction": "Output strict JSON only."},
        )
    )
    scenes = json.loads(llm_res.raw_metadata["text"])
    assert len(scenes) == 3
    assert {"title", "visual_prompt", "narration_text", "duration_seconds"} <= set(scenes[0].keys())

    img_res = await adapter.generate_image(
        GenerationRequest(
            model_key="mock-image-free",
            prompt="Cyberpunk skyline at dusk",
            parameters={"aspect_ratio": "16:9"},
        )
    )
    assert img_res.artifacts[0]["mime_type"] == "image/png"
    assert img_res.artifacts[0]["bytes"][:8] == b"\x89PNG\r\n\x1a\n"

    audio_res = await adapter.generate_audio(
        GenerationRequest(
            model_key="mock-tts-free",
            prompt="Welcome to CreatorStudio AI.",
            parameters={"voice": "Kore"},
        )
    )
    assert audio_res.artifacts[0]["mime_type"] == "audio/wav"
    assert audio_res.artifacts[0]["bytes"][:4] == b"RIFF"

    if shutil.which("ffmpeg"):
        video_res = await adapter.generate_video(
            GenerationRequest(
                model_key="mock-video-free",
                prompt="Neon drone flyover",
                parameters={"aspect_ratio": "16:9", "duration_seconds": 2},
            )
        )
        assert video_res.artifacts[0]["mime_type"] == "video/mp4"
        assert b"ftyp" in video_res.artifacts[0]["bytes"][:64]


async def test_pollinations_adapter_builds_request_and_parses_image(monkeypatch) -> None:
    import httpx

    from app.providers.pollinations import PollinationsImageAdapter

    captured: dict[str, str] = {}

    class _MockAsyncClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args) -> None:
            return None

        async def get(self, url: str, params=None):
            captured["url"] = url
            captured["model"] = str((params or {}).get("model", ""))
            return httpx.Response(
                status_code=200,
                content=b"\xff\xd8\xff\xe0fake-jpeg-data",
                headers={"content-type": "image/jpeg"},
            )

    monkeypatch.setattr(httpx, "AsyncClient", _MockAsyncClient)

    adapter = PollinationsImageAdapter()
    res = await adapter.generate_image(
        GenerationRequest(
            model_key="pollinations-free-image",
            prompt="Cinematic boy portrait",
            parameters={"aspect_ratio": "16:9", "seed": 42},
        )
    )
    assert res.artifacts[0]["mime_type"] == "image/jpeg"
    assert res.artifacts[0]["bytes"].startswith(b"\xff\xd8\xff")
    assert "Cinematic%20boy%20portrait" in captured["url"]
    assert captured["model"] == ""

    flux_res = await adapter.generate_image(
        GenerationRequest(
            model_key="pollinations-flux",
            prompt="Cinematic boy",
            parameters={"aspect_ratio": "1:1", "seed": 7},
        )
    )
    assert flux_res.status == "completed"
    assert captured["model"] == "flux"
