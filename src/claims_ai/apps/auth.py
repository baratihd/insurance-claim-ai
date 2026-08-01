"""Authentication result and application authorization policy."""

from dataclasses import dataclass
from enum import StrEnum

from claims_ai.core.errors import PermissionDenied
from claims_ai.core.models import TenantId


class Role(StrEnum):
    CLAIM_SUBMITTER = "claim_submitter"
    CLAIM_REVIEWER = "claim_reviewer"
    TENANT_ADMIN = "tenant_admin"
    AUDITOR = "auditor"


@dataclass(frozen=True, slots=True)
class Actor:
    subject: str
    tenant_id: TenantId
    roles: frozenset[Role]
    scopes: frozenset[str] = frozenset()

    def require_any_role(self, *allowed: Role) -> None:
        if not self.roles.intersection(allowed):
            raise PermissionDenied("The actor is not permitted to perform this operation")
