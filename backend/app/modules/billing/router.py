from app.modules.common import build_phase0_router

router = build_phase0_router(
    prefix="/billing",
    tag="Billing",
    module_name="Billing",
    description="SaaS plans, workspace credit ledger, and usage metering.",
)
