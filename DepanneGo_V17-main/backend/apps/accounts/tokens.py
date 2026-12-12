"""RS256 token backend and claim helpers for DepanneGo."""
import jwt
from rest_framework_simplejwt.backends import TokenBackend
from rest_framework_simplejwt.exceptions import TokenBackendError
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

from .keys import (
    get_active_key_id,
    get_jwt_private_key,
    get_jwt_public_key,
    get_public_keys_by_kid,
)


class DepanneGoTokenBackend(TokenBackend):
    """TokenBackend that signs with RS256 + `kid` and strictly rejects non-RS256 tokens."""

    def encode(self, payload: dict) -> str:
        jwt_payload = payload.copy()
        if self.audience is not None:
            jwt_payload["aud"] = self.audience
        if self.issuer is not None:
            jwt_payload["iss"] = self.issuer

        token = jwt.encode(
            jwt_payload,
            self.prepared_signing_key,
            algorithm=self.algorithm,
            headers={"kid": get_active_key_id()},
            json_encoder=self.json_encoder,
        )
        if isinstance(token, bytes):
            return token.decode("utf-8")
        return token

    def get_verifying_key(self, token):
        if self.algorithm.startswith("HS"):
            return self.prepared_signing_key
        try:
            header = jwt.get_unverified_header(token)
        except jwt.InvalidTokenError as exc:
            raise TokenBackendError("Token header is invalid.") from exc
        if header.get("alg") != self.algorithm:
            raise TokenBackendError("Unsupported JWT signing algorithm.")
        kid = header.get("kid")
        if not kid:
            raise TokenBackendError("Missing JWT key identifier (kid).")
        pem = get_public_keys_by_kid().get(kid)
        if not pem:
            raise TokenBackendError("Unknown JWT key identifier (kid).")
        return self._prepare_key(pem)


def build_depannego_token_backend() -> DepanneGoTokenBackend:
    signing_key = api_settings.SIGNING_KEY or get_jwt_private_key()
    verifying_key = api_settings.VERIFYING_KEY or get_jwt_public_key()
    return DepanneGoTokenBackend(
        algorithm="RS256",
        signing_key=signing_key,
        verifying_key=verifying_key,
        audience=api_settings.AUDIENCE,
        issuer=api_settings.ISSUER,
        jwk_url=api_settings.JWK_URL,
        leeway=api_settings.LEEWAY,
        json_encoder=api_settings.JSON_ENCODER,
    )


class DepanneGoTokenMixin:
    @property
    def token_backend(self):
        if self._token_backend is None:
            self._token_backend = build_depannego_token_backend()
        return self._token_backend


class DepanneGoAccessToken(DepanneGoTokenMixin, AccessToken):
    """RS256 AccessToken using DepanneGoTokenBackend (`kid`, `iss`, `aud`)."""


class DepanneGoRefreshToken(DepanneGoTokenMixin, RefreshToken):
    """RS256 RefreshToken carrying required microservice claims."""

    access_token_class = DepanneGoAccessToken

    @classmethod
    def for_user(cls, user):
        token = super().for_user(user)
        populate_user_claims(token, user)
        return token


def populate_user_claims(token, user) -> None:
    user_id_str = str(user.id)
    token["sub"] = user_id_str
    token["user_id"] = user_id_str
    token["role"] = user.role
    token["email"] = user.email
    token["full_name"] = user.full_name
    token["phone"] = user.phone or ""


def issue_tokens_for_user(user) -> dict[str, str]:
    refresh = DepanneGoRefreshToken.for_user(user)
    return {
        "access": str(refresh.access_token),
        "refresh": str(refresh),
    }
