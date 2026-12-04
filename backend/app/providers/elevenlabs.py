import httpx

from app.providers.base import (
    AudioGenerationProvider,
    GenerationRequest,
    GenerationResult,
    ProviderCapabilities,
)


class ElevenLabsAdapter(AudioGenerationProvider):
    """ElevenLabs REST adapter for neural speech synthesis."""

    slug = "elevenlabs"
    display_name = "ElevenLabs"

    def __init__(self, api_key: str, base_url: str = "https://api.elevenlabs.io/v1") -> None:
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")

    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(modality="audio")

    async def health_check(self) -> bool:
        return bool(self._api_key)

    async def generate_audio(self, request: GenerationRequest) -> GenerationResult:
        voice_id = str(request.parameters.get("voice") or "21m00Tcm4TlvDq8ikWAM")
        async with httpx.AsyncClient(timeout=90.0) as client:
            response = await client.post(
                f"{self._base_url}/text-to-speech/{voice_id}",
                headers={
                    "xi-api-key": self._api_key,
                    "Content-Type": "application/json",
                    "Accept": "audio/mpeg",
                },
                json={
                    "text": request.prompt,
                    "model_id": request.model_key,
                },
            )
            response.raise_for_status()
            audio_bytes = response.content

        return GenerationResult(
            provider_slug=self.slug,
            model_key=request.model_key,
            status="completed",
            artifacts=[{"bytes": audio_bytes, "mime_type": "audio/mpeg"}],
        )
