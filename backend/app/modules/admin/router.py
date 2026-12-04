from app.modules.common import build_phase0_router

router = build_phase0_router(
    prefix="/admin",
    tag="Administration",
    module_name="Administration",
    description="Platform administration, provider governance, and system controls.",
)
