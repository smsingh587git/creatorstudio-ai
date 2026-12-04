from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.ai_providers.models import AIModel, AIProvider

_DEPRECATED_MODEL_KEYS = ("gemini-2.5-flash", "imagen-3")

_DEFAULT_PROVIDERS = [
    {
        "slug": "google-gemini",
        "name": "Google Gemini",
        "provider_type": "multimodal",
        "base_url": "https://generativelanguage.googleapis.com",
        "requires_api_key": True,
        "models": [
            ("gemini-4-hydrogen", "Gemini 4 Hydrogen", "llm", {"streaming": True}),
            ("gemini-4-argon", "Gemini 4 Argon", "llm", {"streaming": True}),
            ("gemini-nano-banana-2.1", "Gemini Nano Banana 2.1", "image", {"aspect_ratios": ["1:1", "16:9", "9:16"]}),
            ("gemini-3-pro-image", "Gemini 3 Pro Image", "image", {"aspect_ratios": ["1:1", "16:9", "9:16"]}),
            ("gemini-3.8-flash-tts", "Gemini 3.8 Flash TTS", "audio", {"voices": ["Kore", "Puck", "Charon", "Aoede"]}),
            ("gemini-3.8-flash-lite-tts", "Gemini 3.8 Flash-Lite TTS", "audio", {"voices": ["Kore", "Puck", "Charon", "Aoede"]}),
            ("lyria-3.5", "Lyria 3.5 Music", "audio", {"music": True}),
            ("gemini-omni-1.2-flash", "Gemini Omni 1.2 Flash", "video", {"durations": [3, 15], "resolutions": ["360p", "720p", "1080p", "4k"]}),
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
    await db.execute(
        update(AIModel)
        .where(AIModel.model_key.in_(_DEPRECATED_MODEL_KEYS))
        .values(is_active=False)
    )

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
            existing_model = (await db.execute(m_stmt)).scalar_one_or_none()
            if existing_model is None:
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
            else:
                existing_model.is_active = True

    await db.commit()
