from app.modules.common import build_phase0_router

router = build_phase0_router(
    prefix="/llm",
    tag="LLM Integration",
    module_name="LLM Integration",
    description="Script writing, prompt expansion, and structured reasoning adapters.",
    include_execute_stub=True,
)
