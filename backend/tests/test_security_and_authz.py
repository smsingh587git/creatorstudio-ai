import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.config import Settings
from app.core.crypto import decrypt_secret, encrypt_secret, mask_api_key
from app.core.errors import UnauthorizedError
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_password_hashing_and_verification() -> None:
    raw = "StrongStudioPass#2026"
    hashed = hash_password(raw)
    assert hashed != raw
    assert hashed.startswith("$argon2")
    assert verify_password(raw, hashed) is True
    assert verify_password("wrong-password", hashed) is False


def test_jwt_roundtrip_and_invalid_rejection() -> None:
    token = create_access_token("user-123")
    payload = decode_access_token(token)
    assert payload["sub"] == "user-123"
    assert payload["type"] == "access"

    with pytest.raises(UnauthorizedError):
        decode_access_token("invalid.jwt.token")


def test_production_settings_enforce_security_guards() -> None:
    with pytest.raises(ValidationError):
        Settings(ENVIRONMENT="production", DEBUG=True, SECRET_KEY="a" * 40)

    with pytest.raises(ValidationError):
        Settings(
            ENVIRONMENT="production",
            DEBUG=False,
            SECRET_KEY="change-me-to-a-secure-random-secret-key-at-least-32-chars",
        )

    prod = Settings(
        ENVIRONMENT="production",
        DEBUG=False,
        SECRET_KEY="x" * 48,
    )
    assert prod.is_production is True


def test_workspace_routes_require_authentication(client: TestClient) -> None:
    response = client.get(
        "/api/v1/projects",
        headers={"X-Workspace-ID": "00000000-0000-0000-0000-000000000001"},
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"

    cred_res = client.get(
        "/api/v1/ai-providers/credentials",
        headers={"X-Workspace-ID": "00000000-0000-0000-0000-000000000001"},
    )
    assert cred_res.status_code == 401

    char_res = client.get(
        "/api/v1/characters",
        headers={"X-Workspace-ID": "00000000-0000-0000-0000-000000000001"},
    )
    assert char_res.status_code == 401

    sb_res = client.get(
        "/api/v1/storyboards",
        headers={"X-Workspace-ID": "00000000-0000-0000-0000-000000000001"},
    )
    assert sb_res.status_code == 401

    vid_res = client.post(
        "/api/v1/video-generation/execute",
        json={"prompt": "test"},
        headers={"X-Workspace-ID": "00000000-0000-0000-0000-000000000001"},
    )
    assert vid_res.status_code == 401

    render_res = client.post(
        "/api/v1/rendering/execute",
        json={"storyboard_id": "00000000-0000-0000-0000-000000000001"},
        headers={"X-Workspace-ID": "00000000-0000-0000-0000-000000000001"},
    )
    assert render_res.status_code == 401

    billing_res = client.get(
        "/api/v1/billing/summary",
        headers={"X-Workspace-ID": "00000000-0000-0000-0000-000000000001"},
    )
    assert billing_res.status_code == 401

    wf_res = client.get(
        "/api/v1/workflows",
        headers={"X-Workspace-ID": "00000000-0000-0000-0000-000000000001"},
    )
    assert wf_res.status_code == 401


def test_provider_secret_encryption_roundtrip_and_masking() -> None:
    raw_key = "AIzaSyExampleKey1234567890"
    encrypted = encrypt_secret(raw_key)
    assert encrypted != raw_key
    assert raw_key not in encrypted
    assert decrypt_secret(encrypted) == raw_key
    assert mask_api_key(raw_key) == "AIza...7890"
    assert mask_api_key("short") == "****"
