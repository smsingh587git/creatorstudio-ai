from datetime import UTC, datetime

from app.workers.celery_app import celery_app


@celery_app.task(name="creatorstudio.system.ping")
def system_ping() -> dict[str, str]:
    """Lightweight worker health verification task."""
    return {
        "status": "ok",
        "worker": "creatorstudio",
        "timestamp": datetime.now(UTC).isoformat(),
    }
