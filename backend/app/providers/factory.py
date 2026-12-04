from app.core.errors import AppException
from app.providers.base import BaseAIProvider
from app.providers.elevenlabs import ElevenLabsAdapter
from app.providers.gemini import GeminiMultimodalAdapter
from app.providers.mock_studio import MockStudioAdapter
from app.providers.openai_compat import OpenAIAdapter
from app.providers.pollinations import PollinationsImageAdapter


def resolve_provider_adapter(
    *,
    provider_slug: str,
    api_key: str,
    base_url: str | None = None,
) -> BaseAIProvider:
    """Resolve a concrete provider adapter from a catalog provider slug."""
    if provider_slug == "pollinations-free":
        return PollinationsImageAdapter(
            base_url=base_url or "https://image.pollinations.ai",
        )
    if provider_slug == "mock-studio":
        return MockStudioAdapter()
    if provider_slug == "google-gemini":
        return GeminiMultimodalAdapter(api_key=api_key)
    if provider_slug == "openai":
        return OpenAIAdapter(
            api_key=api_key,
            base_url=base_url or "https://api.openai.com/v1",
        )
    if provider_slug == "elevenlabs":
        return ElevenLabsAdapter(
            api_key=api_key,
            base_url=base_url or "https://api.elevenlabs.io/v1",
        )
    raise AppException(
        f"Provider adapter for '{provider_slug}' is not implemented in Phase 2",
        code="PROVIDER_NOT_SUPPORTED",
        status_code=501,
    )
