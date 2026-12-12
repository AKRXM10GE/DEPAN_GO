"""Public RSA key management for stateless RS256 JWT verification in api-service."""
import json
import os
from functools import lru_cache
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa


def _read_pem_from_env(value_var: str, path_var: str) -> str | None:
    raw = os.getenv(value_var)
    if raw:
        return raw.replace("\\n", "\n")
    file_path = os.getenv(path_var)
    if file_path:
        candidate = Path(file_path)
        if not candidate.is_absolute() and not candidate.exists():
            service_relative = Path(__file__).resolve().parent.parent.parent / file_path
            if service_relative.exists():
                candidate = service_relative
        return candidate.read_text(encoding="utf-8")
    return None


@lru_cache(maxsize=1)
def _get_dev_fallback_public_key() -> str:
    """Ephemeral RSA public key fallback only for local dev/test when env is unset."""
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")


def get_active_key_id() -> str:
    return os.getenv("JWT_KEY_ID", "depannego-key-1").strip() or "depannego-key-1"


def get_jwt_public_key() -> str:
    """Return the RSA public key used to verify tokens issued by auth-service."""
    env_public = _read_pem_from_env("JWT_PUBLIC_KEY", "JWT_PUBLIC_KEY_PATH")
    if env_public:
        return env_public
    if os.getenv("DJANGO_SETTINGS_MODULE") == "config.settings.prod":
        raise RuntimeError("JWT_PUBLIC_KEY or JWT_PUBLIC_KEY_PATH must be set in production.")
    return _get_dev_fallback_public_key()


def get_public_keys_by_kid() -> dict[str, str]:
    """Return active and retired public keys indexed by kid for rotation."""
    keys = {get_active_key_id(): get_jwt_public_key()}
    previous_raw = os.getenv("JWT_PREVIOUS_PUBLIC_KEYS_JSON", "").strip()
    if previous_raw:
        parsed = json.loads(previous_raw)
        if isinstance(parsed, dict):
            for kid, pem in parsed.items():
                if kid and pem:
                    keys[str(kid)] = str(pem).replace("\\n", "\n")
    return keys
