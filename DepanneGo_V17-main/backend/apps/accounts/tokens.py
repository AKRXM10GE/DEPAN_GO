"""RS256 token backend and claim helpers for DepanneGo."""
import jwt
from rest_framework_simplejwt.backends import TokenBackend
from rest_framework_simplejwt.exceptions import TokenBackendError
from rest_framework_simplejwt.tokens import RefreshToken

from .keys import get_active_key_id, get_public_keys_by_kid


class DepanneGoTokenBackend(TokenBackend):
    """TokenBackend that includes `kid` in JWT headers and resolves keys by `kid`."""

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
        kid = header.get("kid")
        if kid:
            pem = get_public_keys_by_kid().get(kid)
            if pem:
                return self._prepare_key(pem)
        return super().get_verifying_key(token)


class DepanneGoRefreshToken(RefreshToken):
    """RefreshToken carrying required microservice claims (`sub`, `user_id`, `role`)."""

    @classmethod
    def for_user(cls, user):
        token = super().for_user(user)
        user_id_str = str(user.id)
        token["sub"] = user_id_str
        token["user_id"] = user_id_str
        token["role"] = user.role
        return token


def issue_tokens_for_user(user) -> dict[str, str]:
    refresh = DepanneGoRefreshToken.for_user(user)
    return {
        "access": str(refresh.access_token),
        "refresh": str(refresh),
    }
