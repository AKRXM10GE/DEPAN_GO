"""RSA key management and RFC 7517 JWKS serialization for RS256 JWTs."""
import base64
import json
import os
from functools import lru_cache
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa


def _int_to_base64url(value: int) -> str:
    byte_length = max(1, (value.bit_length() + 7) // 8)
    raw = value.to_bytes(byte_length, "big")
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _read_pem_from_env(value_var: str, path_var: str) -> str | None:
    raw = os.getenv(value_var)
    if raw:
        return raw.replace("\\n", "\n")
    file_path = os.getenv(path_var)
    if file_path:
        candidate = Path(file_path)
        if not candidate.is_absolute() and not candidate.exists():
            backend_relative = Path(__file__).resolve().parent.parent.parent / file_path
            if backend_relative.exists():
                candidate = backend_relative
        return candidate.read_text(encoding="utf-8")
    return None


@lru_cache(maxsize=1)
def _get_or_create_dev_keypair() -> tuple[str, str]:
    """Generate an ephemeral in-memory 2048-bit RSA keypair for dev/test when env keys are unset."""
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode("utf-8")
    public_pem = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")
    return private_pem, public_pem


def get_active_key_id() -> str:
    return os.getenv("JWT_KEY_ID", "depannego-key-1").strip() or "depannego-key-1"


def get_jwt_private_key() -> str:
    env_private = _read_pem_from_env("JWT_PRIVATE_KEY", "JWT_PRIVATE_KEY_PATH")
    if env_private:
        return env_private
    if os.getenv("DJANGO_SETTINGS_MODULE") == "config.settings.prod":
        raise RuntimeError("JWT_PRIVATE_KEY or JWT_PRIVATE_KEY_PATH must be set in production.")
    private_pem, _ = _get_or_create_dev_keypair()
    return private_pem


def get_jwt_public_key() -> str:
    env_public = _read_pem_from_env("JWT_PUBLIC_KEY", "JWT_PUBLIC_KEY_PATH")
    if env_public:
        return env_public
    env_private = _read_pem_from_env("JWT_PRIVATE_KEY", "JWT_PRIVATE_KEY_PATH")
    if env_private:
        priv = serialization.load_pem_private_key(env_private.encode("utf-8"), password=None)
        return priv.public_key().public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        ).decode("utf-8")
    if os.getenv("DJANGO_SETTINGS_MODULE") == "config.settings.prod":
        raise RuntimeError("JWT_PUBLIC_KEY or JWT_PUBLIC_KEY_PATH must be set in production.")
    _, public_pem = _get_or_create_dev_keypair()
    return public_pem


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


def public_pem_to_jwk(public_pem: str, kid: str) -> dict:
    """Serialize an RSA public key PEM into an RFC 7517 JWK dict (public fields only)."""
    pub_key = serialization.load_pem_public_key(public_pem.encode("utf-8"))
    numbers = pub_key.public_numbers()
    return {
        "kty": "RSA",
        "use": "sig",
        "alg": "RS256",
        "kid": kid,
        "n": _int_to_base64url(numbers.n),
        "e": _int_to_base64url(numbers.e),
    }


def get_jwks_payload() -> dict:
    return {
        "keys": [
            public_pem_to_jwk(pem, kid=kid)
            for kid, pem in get_public_keys_by_kid().items()
        ]
    }
