from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True, slots=True)
class ProviderCapabilities:
    modality: str
    supports_async_webhook: bool = False
    supports_streaming: bool = False
    max_concurrent_jobs: int = 5
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class GenerationRequest:
    model_key: str
    prompt: str
    parameters: dict[str, Any] = field(default_factory=dict)
    workspace_id: str | None = None
    correlation_id: str | None = None


@dataclass(frozen=True, slots=True)
class GenerationResult:
    provider_slug: str
    model_key: str
    status: str
    external_job_id: str | None = None
    artifacts: list[dict[str, Any]] = field(default_factory=list)
    usage: dict[str, Any] = field(default_factory=dict)
    raw_metadata: dict[str, Any] = field(default_factory=dict)


class BaseAIProvider(ABC):
    """Base contract every external AI provider adapter must implement."""

    slug: str
    display_name: str

    @abstractmethod
    def capabilities(self) -> ProviderCapabilities:
        """Describe supported features without making network calls."""

    @abstractmethod
    async def health_check(self) -> bool:
        """Verify provider reachability/configuration."""


class ImageGenerationProvider(BaseAIProvider, ABC):
    @abstractmethod
    async def generate_image(self, request: GenerationRequest) -> GenerationResult:
        """Submit or execute an image generation request."""


class VideoGenerationProvider(BaseAIProvider, ABC):
    @abstractmethod
    async def generate_video(self, request: GenerationRequest) -> GenerationResult:
        """Submit a video generation request."""


class AudioGenerationProvider(BaseAIProvider, ABC):
    @abstractmethod
    async def generate_audio(self, request: GenerationRequest) -> GenerationResult:
        """Submit a voiceover, TTS, or music generation request."""


class LLMProvider(BaseAIProvider, ABC):
    @abstractmethod
    async def generate_text(self, request: GenerationRequest) -> GenerationResult:
        """Generate structured or unstructured text via an LLM."""


class ProviderRegistry:
    """In-process registry mapping provider slugs to adapter instances."""

    def __init__(self) -> None:
        self._providers: dict[str, BaseAIProvider] = {}

    def register(self, provider: BaseAIProvider) -> None:
        self._providers[provider.slug] = provider

    def get(self, slug: str) -> BaseAIProvider | None:
        return self._providers.get(slug)

    def list_slugs(self) -> list[str]:
        return sorted(self._providers.keys())
