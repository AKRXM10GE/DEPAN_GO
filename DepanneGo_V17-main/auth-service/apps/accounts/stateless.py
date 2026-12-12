"""Stateless RS256 JWT validation helper."""
import jwt
from django.conf import settings
from rest_framework.exceptions import AuthenticationFailed

from .keys import get_public_keys_by_kid

REQUIRED_CLAIMS = (
    "sub",
    "user_id",
    "role",
    "email",
    "full_name",
    "phone",
    "iss",
    "aud",
    "iat",
    "exp",
    "jti",
)


def validate_stateless_jwt(token: str) -> dict:
    if not token:
        raise AuthenticationFailed("Missing JWT token.")

    keys_map = get_public_keys_by_kid()
    expected_issuer = settings.SIMPLE_JWT.get("ISSUER")
    expected_audience = settings.SIMPLE_JWT.get("AUDIENCE")

    try:
        header = jwt.get_unverified_header(token)
    except jwt.InvalidTokenError as exc:
        raise AuthenticationFailed("Invalid JWT header.") from exc

    if header.get("alg") != "RS256":
        raise AuthenticationFailed("Unsupported JWT signing algorithm.")
    kid = header.get("kid")
    if not kid or kid not in keys_map:
        raise AuthenticationFailed("Unknown or missing JWT key identifier (kid).")

    try:
        return jwt.decode(
            token,
            keys_map[kid],
            algorithms=["RS256"],
            issuer=expected_issuer,
            audience=expected_audience,
            options={
                "require": list(REQUIRED_CLAIMS),
                "verify_signature": True,
                "verify_exp": True,
                "verify_iss": expected_issuer is not None,
                "verify_aud": expected_audience is not None,
            },
        )
    except jwt.InvalidTokenError as exc:
        raise AuthenticationFailed("Invalid JWT token.") from exc
