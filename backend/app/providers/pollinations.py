import random
from typing import Any
from urllib.parse import quote

import httpx

from app.providers.base import (
    GenerationRequest,
    GenerationResult,
    ImageGenerationProvider,
    ProviderCapabilities,
)

_POLLINATIONS_DIMENSIONS: dict[str, tuple[int, int]] = {
    "1:1": (768, 768),
    "16:9": (1024, 576),
    "9:16": (576, 1024),
    "4:3": (896, 672),
    "3:4": (672, 896),
}


class PollinationsImageAdapter(ImageGenerationProvider):
    """Free online AI image provider powered by Pollinations public endpoints."""

    slug = "pollinations-free"
    display_name = "Pollinations AI (Free Real Images)"

    def __init__(self, base_url: str = "https://image.pollinations.ai") -> None:
        self._base_url = base_url.rstrip("/")

    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(modality="image", supports_streaming=False)

    async def health_check(self) -> bool:
        return True

    async def generate_image(self, request: GenerationRequest) -> GenerationResult:
        aspect_ratio = str(request.parameters.get("aspect_ratio") or "1:1")
        width, height = _POLLINATIONS_DIMENSIONS.get(aspect_ratio, (768, 768))
        seed = int(request.parameters.get("seed") or random.randint(1, 2_147_483_647))

        params: dict[str, Any] = {
            "width": width,
            "height": height,
            "nologo": "true",
            "seed": seed,
        }
        if request.model_key == "pollinations-flux":
            params["model"] = "flux"

        encoded_prompt = quote(request.prompt.strip(), safe="")
        url = f"{self._base_url}/prompt/{encoded_prompt}"

        async with httpx.AsyncClient(timeout=120.0, follow_redirects=True) as client:
            response = await client.get(url, params=params)

        if response.status_code >= 400:
            detail = response.text[:250].strip()
            raise RuntimeError(
                f"Pollinations image request failed ({response.status_code}): {detail}"
            )

        content_type = response.headers.get("content-type", "").split(";")[0].strip().lower()
        if not content_type.startswith("image/") or not response.content:
            raise RuntimeError(
                f"Pollinations returned non-image response ({content_type or 'unknown'})"
            )

        return GenerationResult(
            provider_slug=self.slug,
            model_key=request.model_key,
            status="completed",
            external_job_id=f"pollinations-{seed}",
            artifacts=[{"bytes": response.content, "mime_type": content_type}],
            raw_metadata={"width": width, "height": height, "seed": seed},
        )
