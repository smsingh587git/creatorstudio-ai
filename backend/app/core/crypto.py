import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import get_settings


def _derive_fernet_key(secret: str) -> bytes:
    """Derive a deterministic 32-byte URL-safe Fernet key from the backend secret."""
    digest = hashlib.sha256(f"creatorstudio-provider-vault:{secret}".encode()).digest()
    return base64.urlsafe_b64encode(digest)


def encrypt_secret(plain_text: str) -> str:
    """Encrypt an external provider API key for server-side persistence."""
    settings = get_settings()
    fernet = Fernet(_derive_fernet_key(settings.SECRET_KEY))
    return fernet.encrypt(plain_text.encode("utf-8")).decode("utf-8")


def decrypt_secret(cipher_text: str) -> str:
    """Decrypt a stored provider API key strictly inside backend or worker processes."""
    settings = get_settings()
    fernet = Fernet(_derive_fernet_key(settings.SECRET_KEY))
    try:
        return fernet.decrypt(cipher_text.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:
        raise ValueError("Unable to decrypt provider credential with current SECRET_KEY") from exc


def mask_api_key(plain_text: str) -> str:
    """Produce a non-sensitive hint for UI display (never exposes the key)."""
    trimmed = plain_text.strip()
    if len(trimmed) <= 8:
        return "****"
    return f"{trimmed[:4]}...{trimmed[-4:]}"
