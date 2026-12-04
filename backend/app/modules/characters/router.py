from app.modules.common import build_phase0_router

router = build_phase0_router(
    prefix="/characters",
    tag="Characters",
    module_name="Characters",
    description="Consistent character identity, reference sheets, and voice profiles.",
)
