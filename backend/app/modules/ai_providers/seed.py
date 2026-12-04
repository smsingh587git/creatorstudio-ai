from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.ai_providers.models import AIModel, AIProvider

_DEFAULT_PROVIDERS = [
    {
        "slug": "google-gemini",
        "name": "Google Gemini",
        "provider_type": "multimodal",
        "base_url": "https://generativelanguage.googleapis.com",
        "requires_api_key": True,
        "models": [
            ("gemini-2.5-flash", "Gemini 2.5 Flash", "llm", {"streaming": True}),
            ("imagen-3", "Imagen 3", "image", {"aspect_ratios": ["1:1", "16:9", "9:16"]}),
        ],
    },
    {
        "slug": "openai",
        "name": "OpenAI",
        "provider_type": "multimodal",
        "base_url": "https://api.openai.com/v1",
        "requires_api_key": True,
        "models": [
            ("gpt-4o", "GPT-4o", "llm", {"streaming": True}),
            ("gpt-image-1", "GPT Image 1", "image", {"sizes": ["1024x1024", "1536x1024"]}),
        ],
    },
    {
        "slug": "elevenlabs",
        "name": "ElevenLabs",
        "provider_type": "audio",
        "base_url": "https://api.elevenlabs.io/v1",
        "requires_api_key": True,
        "models": [
            ("eleven_multilingual_v2", "Multilingual v2 TTS", "audio", {"voice_cloning": True}),
        ],
    },
    {
        "slug": "remotion-local",
        "name": "Remotion Composition Engine",
        "provider_type": "video",
        "base_url": "http://media:3100",
        "requires_api_key": False,
        "models": [
            ("remotion-v4", "Remotion v4 Renderer", "video", {"fps": [24, 30, 60]}),
        ],
    },
]


async def seed_default_ai_providers(db: AsyncSession) -> None:
    """Idempotently populate the public-safe AI provider and model catalog."""
    for entry in _DEFAULT_PROVIDERS:
        stmt = select(AIProvider).where(AIProvider.slug == entry["slug"])
        provider = (await db.execute(stmt)).scalar_one_or_none()
        if provider is None:
            provider = AIProvider(
                slug=entry["slug"],
                name=entry["name"],
                provider_type=entry["provider_type"],
                base_url=entry["base_url"],
                is_enabled=True,
                requires_api_key=entry["requires_api_key"],
                config_schema_json={},
            )
            db.add(provider)
            await db.flush()

        for model_key, display_name, modality, capabilities in entry["models"]:
            m_stmt = select(AIModel).where(
                AIModel.provider_id == provider.id,
                AIModel.model_key == model_key,
            )
            if (await db.execute(m_stmt)).scalar_one_or_none() is None:
                db.add(
                    AIModel(
                        provider_id=provider.id,
                        model_key=model_key,
                        display_name=display_name,
                        modality=modality,
                        capabilities_json=capabilities,
                        is_active=True,
                    )
                )

    await db.commit()
