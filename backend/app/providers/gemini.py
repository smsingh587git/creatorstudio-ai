import asyncio
import base64
from typing import Any

from google import genai

from app.providers.base import (
    AudioGenerationProvider,
    GenerationRequest,
    GenerationResult,
    ImageGenerationProvider,
    LLMProvider,
    ProviderCapabilities,
)


class GeminiMultimodalAdapter(LLMProvider, ImageGenerationProvider, AudioGenerationProvider):
    """Google Gemini adapter using the official google-genai Interactions API."""

    slug = "google-gemini"
    display_name = "Google Gemini"

    def __init__(self, api_key: str) -> None:
        self._api_key = api_key

    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(modality="multimodal", supports_streaming=True)

    async def health_check(self) -> bool:
        return bool(self._api_key)

    def _create_interaction(self, *, api_version: str | None = None, **kwargs: Any):
        http_options = {"api_version": api_version} if api_version else None
        client = genai.Client(api_key=self._api_key, http_options=http_options)
        return client.interactions.create(**kwargs)

    async def generate_text(self, request: GenerationRequest) -> GenerationResult:
        kwargs: dict[str, Any] = {
            "model": request.model_key,
            "input": request.prompt,
            "store": False,
        }
        system_instruction = request.parameters.get("system_instruction")
        if system_instruction:
            kwargs["system_instruction"] = str(system_instruction)

        interaction = await asyncio.to_thread(self._create_interaction, **kwargs)
        usage_dict: dict[str, Any] = {}
        if getattr(interaction, "usage", None) is not None:
            usage_dict = {
                "total_tokens": getattr(interaction.usage, "total_tokens", None),
                "input_tokens": getattr(interaction.usage, "total_input_tokens", None),
                "output_tokens": getattr(interaction.usage, "total_output_tokens", None),
            }

        return GenerationResult(
            provider_slug=self.slug,
            model_key=request.model_key,
            status=str(getattr(interaction, "status", "completed")),
            external_job_id=getattr(interaction, "id", None),
            usage=usage_dict,
            raw_metadata={"text": interaction.output_text or ""},
        )

    async def generate_image(self, request: GenerationRequest) -> GenerationResult:
        aspect_ratio = request.parameters.get("aspect_ratio")
        prompt_text = request.prompt
        if aspect_ratio:
            prompt_text = f"{request.prompt}\n\nAspect ratio: {aspect_ratio}."

        interaction = await asyncio.to_thread(
            self._create_interaction,
            model=request.model_key,
            input=prompt_text,
            store=False,
        )

        output_image = getattr(interaction, "output_image", None)
        if output_image is None or not getattr(output_image, "data", None):
            raise RuntimeError("Gemini interaction completed without output_image data")

        image_bytes = base64.b64decode(output_image.data)
        mime_type = getattr(output_image, "mime_type", None) or "image/png"
        return GenerationResult(
            provider_slug=self.slug,
            model_key=request.model_key,
            status=str(getattr(interaction, "status", "completed")),
            external_job_id=getattr(interaction, "id", None),
            artifacts=[{"bytes": image_bytes, "mime_type": mime_type}],
        )

    async def generate_audio(self, request: GenerationRequest) -> GenerationResult:
        if request.model_key.startswith("lyria"):
            interaction = await asyncio.to_thread(
                self._create_interaction,
                model=request.model_key,
                input=request.prompt,
                store=False,
            )
        else:
            voice = str(request.parameters.get("voice") or "Kore")
            style = request.parameters.get("style")
            text_block: dict[str, Any] = {"type": "text", "text": request.prompt}
            if style:
                text_block["annotations"] = [
                    {"type": "speech_metadata", "style": str(style)}
                ]
            interaction = await asyncio.to_thread(
                self._create_interaction,
                api_version="v1beta",
                model=request.model_key,
                input=[{"type": "user_input", "content": [text_block]}],
                response_format={"type": "audio"},
                generation_config={"speech_config": [{"voice": voice}]},
                store=False,
            )

        output_audio = getattr(interaction, "output_audio", None)
        if output_audio is None or not getattr(output_audio, "data", None):
            raise RuntimeError("Gemini interaction completed without output_audio data")

        audio_bytes = base64.b64decode(output_audio.data)
        mime_type = getattr(output_audio, "mime_type", None) or "audio/wav"
        return GenerationResult(
            provider_slug=self.slug,
            model_key=request.model_key,
            status=str(getattr(interaction, "status", "completed")),
            external_job_id=getattr(interaction, "id", None),
            artifacts=[{"bytes": audio_bytes, "mime_type": mime_type}],
        )
