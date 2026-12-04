from app.modules.common import build_phase0_router

router = build_phase0_router(
    prefix="/workflows",
    tag="Workflows",
    module_name="Workflows",
    description="Multi-step creative DAG pipelines orchestrating LLM, media, and rendering tasks.",
)
