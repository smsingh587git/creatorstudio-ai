from app.modules.common import build_phase0_router

router = build_phase0_router(
    prefix="/storyboards",
    tag="Storyboards",
    module_name="Storyboards",
    description="Scene-by-scene shot planning, narration sync, and visual continuity.",
)
