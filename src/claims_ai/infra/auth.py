"""OIDC JWT verification adapter."""

import asyncio
from typing import Any
from uuid import UUID

import jwt
from jwt import PyJWKClient

from claims_ai.apps.auth import Actor, Role
from claims_ai.core.errors import PermissionDenied
from claims_ai.core.models import TenantId


class OIDCTokenVerifier:
    def __init__(self, *, issuer: str, audience: str, algorithms: tuple[str, ...]) -> None:
        self._issuer = issuer.rstrip("/")
        self._audience = audience
        self._algorithms = algorithms
        self._jwks = PyJWKClient(f"{self._issuer}/protocol/openid-connect/certs", cache_keys=True)

    async def verify(self, token: str) -> Actor:
        try:
            payload = await asyncio.to_thread(self._decode, token)
            subject = str(payload["sub"])
            tenant_id = TenantId(UUID(str(payload["tenant_id"])))
            raw_roles = payload.get("realm_access", {}).get("roles", [])
            roles = frozenset(Role(role) for role in raw_roles if role in set(Role))
            scopes = frozenset(str(payload.get("scope", "")).split())
            if not roles:
                raise PermissionDenied("Token has no supported role")
            return Actor(subject=subject, tenant_id=tenant_id, roles=roles, scopes=scopes)
        except PermissionDenied:
            raise
        except (jwt.PyJWTError, KeyError, TypeError, ValueError) as exc:
            raise PermissionDenied("Token is invalid") from exc

    def _decode(self, token: str) -> dict[str, Any]:
        signing_key = self._jwks.get_signing_key_from_jwt(token)
        decoded: dict[str, Any] = jwt.decode(
            token,
            signing_key.key,
            algorithms=list(self._algorithms),
            audience=self._audience,
            issuer=self._issuer,
            options={"require": ["exp", "iat", "sub", "tenant_id"]},
        )
        return decoded
