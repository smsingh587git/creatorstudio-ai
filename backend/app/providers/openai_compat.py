import base64
from typing import Any

import httpx

from app.providers.base import (
    GenerationRequest,
    GenerationResult,
    ImageGenerationProvider,
    LLMProvider,
    ProviderCapabilities,
)


class OpenAIAdapter(LLMProvider, ImageGenerationProvider):
    """OpenAI REST adapter for text and image generation."""

    slug = "openai"
    display_name = "OpenAI"

    def __init__(self, api_key: str, base_url: str = "https://api.openai.com/v1") -> None:
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")

    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(modality="multimodal", supports_streaming=True)

    async def health_check(self) -> bool:
        return bool(self._api_key)

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }

    async def generate_text(self, request: GenerationRequest) -> GenerationResult:
        messages: list[dict[str, str]] = []
        system_instruction = request.parameters.get("system_instruction")
        if system_instruction:
            messages.append({"role": "system", "content": str(system_instruction)})
        messages.append({"role": "user", "content": request.prompt})

        payload: dict[str, Any] = {
            "model": request.model_key,
            "messages": messages,
        }
        async with httpx.AsyncClient(timeout=90.0) as client:
            response = await client.post(
                f"{self._base_url}/chat/completions",
                headers=self._headers(),
                json=payload,
            )
            response.raise_for_status()
            data = response.json()

        text = data["choices"][0]["message"]["content"]
        return GenerationResult(
            provider_slug=self.slug,
            model_key=request.model_key,
            status="completed",
            usage=data.get("usage", {}),
            raw_metadata={"text": text},
        )

    async def generate_image(self, request: GenerationRequest) -> GenerationResult:
        aspect_ratio = request.parameters.get("aspect_ratio", "1:1")
        size_map = {
            "1:1": "1024x1024",
            "16:9": "1536x1024",
            "9:16": "1024x1536",
        }
        payload: dict[str, Any] = {
            "model": request.model_key,
            "prompt": request.prompt,
            "size": size_map.get(str(aspect_ratio), "1024x1024"),
            "response_format": "b64_json",
        }
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{self._base_url}/images/generations",
                headers=self._headers(),
                json=payload,
            )
            response.raise_for_status()
            data = response.json()

        item = data["data"][0]
        image_bytes = base64.b64decode(item["b64_json"])
        return GenerationResult(
            provider_slug=self.slug,
            model_key=request.model_key,
            status="completed",
            artifacts=[{"bytes": image_bytes, "mime_type": "image/png"}],
            raw_metadata={"revised_prompt": item.get("revised_prompt")},
        )
