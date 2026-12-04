from app.modules.common import build_phase0_router

router = build_phase0_router(
    prefix="/rendering",
    tag="Rendering",
    module_name="Rendering",
    description="FFmpeg transcoding and Remotion Node.js video composition orchestration.",
    include_execute_stub=True,
)
