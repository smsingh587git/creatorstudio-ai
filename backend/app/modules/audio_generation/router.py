from app.modules.common import build_phase0_router

router = build_phase0_router(
    prefix="/audio-generation",
    tag="Audio Generation",
    module_name="Audio Generation",
    description="Voiceover, TTS, and AI music generation pipeline.",
    include_execute_stub=True,
)
