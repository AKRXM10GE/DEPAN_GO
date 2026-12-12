"""Reusable stateless RS256 JWT authentication (no User model / DB dependency)."""
from dataclasses import dataclass

import jwt
from django.conf import settings
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed

from .keys import get_public_keys_by_kid
from .replica import get_or_create_user_replica_from_claims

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


@dataclass(frozen=True)
class StatelessUser:
    """In-memory authenticated principal populated strictly from verified JWT claims."""

    user_id: str
    role: str
    email: str = ""
    full_name: str = ""
    phone: str = ""
    is_authenticated: bool = True
    is_active: bool = True

    @property
    def id(self) -> str:
        return self.user_id

    @property
    def pk(self) -> str:
        return self.user_id


def validate_stateless_jwt(
    token: str,
    *,
    public_keys_by_kid: dict[str, str] | None = None,
    issuer: str | None = None,
    audience: str | None = None,
    accepted_algorithms: tuple[str, ...] = ("RS256",),
) -> dict:
    """Verify RS256 signature, `kid`, expiration, issuer, audience, and required claims."""
    if not token:
        raise AuthenticationFailed("Missing JWT token.")

    keys_map = public_keys_by_kid if public_keys_by_kid is not None else get_public_keys_by_kid()
    expected_issuer = issuer if issuer is not None else settings.SIMPLE_JWT.get("ISSUER")
    expected_audience = audience if audience is not None else settings.SIMPLE_JWT.get("AUDIENCE")

    try:
        header = jwt.get_unverified_header(token)
    except jwt.InvalidTokenError as exc:
        raise AuthenticationFailed("Invalid JWT header.") from exc

    alg = header.get("alg")
    if alg not in accepted_algorithms:
        raise AuthenticationFailed("Unsupported JWT signing algorithm.")

    kid = header.get("kid")
    if not kid or kid not in keys_map:
        raise AuthenticationFailed("Unknown or missing JWT key identifier (kid).")

    verifying_key = keys_map[kid]

    try:
        payload = jwt.decode(
            token,
            verifying_key,
            algorithms=list(accepted_algorithms),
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
    except jwt.ExpiredSignatureError as exc:
        raise AuthenticationFailed("Access token has expired.") from exc
    except jwt.InvalidIssuerError as exc:
        raise AuthenticationFailed("Invalid token issuer.") from exc
    except jwt.InvalidAudienceError as exc:
        raise AuthenticationFailed("Invalid token audience.") from exc
    except jwt.InvalidTokenError as exc:
        raise AuthenticationFailed("Invalid JWT token.") from exc

    return payload


def _authenticate_bearer_payload(request, keyword: bytes = b"Bearer") -> dict | None:
    auth = get_authorization_header(request).split()
    if not auth:
        return None
    if auth[0].lower() != keyword.lower():
        return None
    if len(auth) != 2:
        raise AuthenticationFailed("Invalid Authorization header format.")
    return validate_stateless_jwt(auth[1].decode("utf-8"))


class _BaseBearerJWTAuthentication(BaseAuthentication):
    keyword = b"Bearer"

    def authenticate_header(self, request):
        return 'Bearer realm="api"'

    def _get_verified_payload(self, request) -> dict | None:
        return _authenticate_bearer_payload(request, self.keyword)


class StatelessJWTAuthentication(_BaseBearerJWTAuthentication):
    """Purely stateless DRF authentication class returning an in-memory StatelessUser."""

    def authenticate(self, request):
        payload = self._get_verified_payload(request)
        if payload is None:
            return None
        principal = StatelessUser(
            user_id=str(payload["user_id"]),
            role=str(payload["role"]),
            email=str(payload.get("email", "")),
            full_name=str(payload.get("full_name", "")),
            phone=str(payload.get("phone", "")),
        )
        return (principal, payload)


class ReplicaStatelessJWTAuthentication(_BaseBearerJWTAuthentication):
    """Verify RS256 JWT without auth_db, lazily creating missing User replicas."""

    def authenticate(self, request):
        payload = self._get_verified_payload(request)
        if payload is None:
            return None
        user = get_or_create_user_replica_from_claims(payload)
        if not user.is_active:
            raise AuthenticationFailed("User account is inactive.")
        return (user, payload)
