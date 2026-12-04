from app.modules.common import build_phase0_router

router = build_phase0_router(
    prefix="/image-generation",
    tag="Image Generation",
    module_name="Image Generation",
    description="Provider-abstracted image generation pipeline.",
    include_execute_stub=True,
)
