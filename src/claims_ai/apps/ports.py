"""Ports owned by the application layer."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from claims_ai.apps.auth import Actor
from claims_ai.core.models import (
    AnalysisCase,
    AnalysisCaseId,
    AuditEvent,
    Document,
    DocumentId,
    TenantId,
)


@dataclass(frozen=True, slots=True)
class IdempotencyEntry:
    tenant_id: TenantId
    actor_id: str
    operation: str
    key: str
    request_hash: str
    resource_type: str
    resource_id: UUID
    created_at: datetime


@dataclass(frozen=True, slots=True)
class OutboxEntry:
    id: UUID
    tenant_id: TenantId
    topic: str
    aggregate_id: UUID
    payload: dict[str, str]
    created_at: datetime


class AnalysisCaseRepository(Protocol):
    async def add(self, analysis_case: AnalysisCase) -> None: ...
    async def get(self, analysis_case_id: AnalysisCaseId) -> AnalysisCase | None: ...
    async def get_for_update(self, analysis_case_id: AnalysisCaseId) -> AnalysisCase | None: ...
    async def get_by_external_id(self, external_case_id: str) -> AnalysisCase | None: ...
    async def update(self, analysis_case: AnalysisCase) -> None: ...


class DocumentRepository(Protocol):
    async def add(self, document: Document) -> None: ...
    async def get(self, document_id: DocumentId) -> Document | None: ...
    async def list_for_case(self, analysis_case_id: AnalysisCaseId) -> Sequence[Document]: ...
    async def update(self, document: Document) -> None: ...


class AuditRepository(Protocol):
    async def append(self, event: AuditEvent) -> None: ...
    async def list_events(self, *, cursor: datetime | None, limit: int) -> Sequence[AuditEvent]: ...


class IdempotencyRepository(Protocol):
    async def get(self, actor_id: str, operation: str, key: str) -> IdempotencyEntry | None: ...
    async def add(self, entry: IdempotencyEntry) -> None: ...


class OutboxRepository(Protocol):
    async def add(self, entry: OutboxEntry) -> None: ...


class UnitOfWork(Protocol):
    cases: AnalysisCaseRepository
    documents: DocumentRepository
    audits: AuditRepository
    idempotency: IdempotencyRepository
    outbox: OutboxRepository

    async def __aenter__(self) -> UnitOfWork: ...
    async def __aexit__(self, exc_type: object, exc: object, tb: object) -> None: ...


UnitOfWorkFactory = Callable[[TenantId], UnitOfWork]


@dataclass(frozen=True, slots=True)
class PresignedUpload:
    url: str
    expires_at: datetime
    required_headers: dict[str, str]


class ObjectStore(Protocol):
    async def create_upload(
        self, *, object_key: str, media_type: str, expires_seconds: int
    ) -> PresignedUpload: ...

    async def is_ready(self) -> bool: ...


class TokenVerifier(Protocol):
    async def verify(self, token: str) -> Actor: ...
