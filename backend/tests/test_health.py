from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient


def test_liveness_health(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "CreatorStudio AI"
    assert "X-Request-ID" in response.headers


def test_v1_health_ok_when_dependencies_healthy(client: TestClient) -> None:
    with (
        patch(
            "app.api.v1.router.check_postgres_health",
            new=AsyncMock(return_value={"status": "ok", "latency_ms": 1.2}),
        ),
        patch(
            "app.api.v1.router.check_redis_health",
            new=AsyncMock(return_value={"status": "ok", "latency_ms": 0.8}),
        ),
    ):
        response = client.get("/api/v1/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["checks"]["postgresql"]["status"] == "ok"
    assert body["checks"]["redis"]["status"] == "ok"


def test_v1_health_returns_503_when_dependency_fails(client: TestClient) -> None:
    with (
        patch(
            "app.api.v1.router.check_postgres_health",
            new=AsyncMock(return_value={"status": "error", "latency_ms": 2.0, "detail": "down"}),
        ),
        patch(
            "app.api.v1.router.check_redis_health",
            new=AsyncMock(return_value={"status": "ok", "latency_ms": 0.5}),
        ),
    ):
        response = client.get("/api/v1/health")

    assert response.status_code == 503
    assert response.json()["status"] == "degraded"


def test_structured_validation_error_envelope(client: TestClient) -> None:
    response = client.post("/api/v1/auth/login", json={"email": "not-an-email"})
    assert response.status_code == 422
    body = response.json()
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert body["error"]["request_id"]
