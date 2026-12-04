from app.modules.common import build_phase0_router

router = build_phase0_router(
    prefix="/video-generation",
    tag="Video Generation",
    module_name="Video Generation",
    description="Provider-abstracted text/image-to-video generation pipeline.",
    include_execute_stub=True,
)
