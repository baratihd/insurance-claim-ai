"""Request dependencies and application composition container."""

from dataclasses import dataclass
from typing import Annotated, cast
from uuid import UUID

from fastapi import Depends, Header, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from redis.asyncio import Redis

from claims_ai.apps.auth import Actor, Role
from claims_ai.apps.ports import TokenVerifier
from claims_ai.apps.services import AnalysisApplicationService
from claims_ai.core.errors import PermissionDenied
from claims_ai.core.models import TenantId
from claims_ai.infra.db.uow import SQLAlchemyUnitOfWorkFactory
from claims_ai.infra.object_store import MinioObjectStore
from claims_ai.infra.settings import Settings


@dataclass(slots=True)
class AppContainer:
    settings: Settings
    service: AnalysisApplicationService
    token_verifier: TokenVerifier
    uow_factory: SQLAlchemyUnitOfWorkFactory | None = None
    object_store: MinioObjectStore | None = None
    redis: Redis | None = None


def get_container(request: Request) -> AppContainer:
    return cast(AppContainer, request.app.state.container)


security = HTTPBearer(auto_error=False)


async def get_actor(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(security)],
    container: Annotated[AppContainer, Depends(get_container)],
    dev_tenant: Annotated[str | None, Header(alias="X-Dev-Tenant-ID")] = None,
    dev_actor: Annotated[str | None, Header(alias="X-Dev-Actor")] = None,
    dev_roles: Annotated[str | None, Header(alias="X-Dev-Roles")] = None,
) -> Actor:
    if container.settings.auth_disabled:
        try:
            roles = frozenset(
                Role(value.strip()) for value in (dev_roles or "tenant_admin").split(",")
            )
            return Actor(
                subject=dev_actor or "local-developer",
                tenant_id=TenantId(UUID(dev_tenant or "00000000-0000-0000-0000-000000000001")),
                roles=roles,
            )
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid dev identity"
            ) from exc
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Bearer token required"
        )
    try:
        return await container.token_verifier.verify(credentials.credentials)
    except PermissionDenied as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid bearer token"
        ) from exc


ActorDependency = Annotated[Actor, Depends(get_actor)]
ContainerDependency = Annotated[AppContainer, Depends(get_container)]
IdempotencyKey = Annotated[
    str,
    Header(alias="Idempotency-Key", min_length=8, max_length=200, pattern=r"^[A-Za-z0-9_.:-]+$"),
]
