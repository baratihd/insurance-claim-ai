"""Deterministic in-memory adapters for unit/API tests and local examples."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

from claims_ai.apps.ports import IdempotencyEntry, OutboxEntry, PresignedUpload, UnitOfWork
from claims_ai.core.models import (
    AnalysisCase,
    AnalysisCaseId,
    AuditEvent,
    Document,
    DocumentId,
    TenantId,
)


@dataclass(slots=True)
class MemoryState:
    cases: dict[AnalysisCaseId, AnalysisCase] = field(default_factory=dict)
    documents: dict[DocumentId, Document] = field(default_factory=dict)
    audits: list[AuditEvent] = field(default_factory=list)
    idempotency: list[IdempotencyEntry] = field(default_factory=list)
    outbox: list[OutboxEntry] = field(default_factory=list)


class MemoryCaseRepository:
    def __init__(self, state: MemoryState, tenant_id: TenantId) -> None:
        self.state, self.tenant_id = state, tenant_id

    async def add(self, item: AnalysisCase) -> None:
        self.state.cases[item.id] = item

    async def get(self, item_id: AnalysisCaseId) -> AnalysisCase | None:
        item = self.state.cases.get(item_id)
        return item if item and item.tenant_id == self.tenant_id else None

    async def get_for_update(self, item_id: AnalysisCaseId) -> AnalysisCase | None:
        return await self.get(item_id)

    async def get_by_external_id(self, external_case_id: str) -> AnalysisCase | None:
        return next(
            (
                item
                for item in self.state.cases.values()
                if item.tenant_id == self.tenant_id and item.external_case_id == external_case_id
            ),
            None,
        )

    async def update(self, item: AnalysisCase) -> None:
        self.state.cases[item.id] = item


class MemoryDocumentRepository:
    def __init__(self, state: MemoryState, tenant_id: TenantId) -> None:
        self.state, self.tenant_id = state, tenant_id

    async def add(self, item: Document) -> None:
        self.state.documents[item.id] = item

    async def get(self, item_id: DocumentId) -> Document | None:
        item = self.state.documents.get(item_id)
        return item if item and item.tenant_id == self.tenant_id else None

    async def list_for_case(self, analysis_case_id: AnalysisCaseId) -> Sequence[Document]:
        return [
            item
            for item in self.state.documents.values()
            if item.tenant_id == self.tenant_id and item.analysis_case_id == analysis_case_id
        ]

    async def update(self, item: Document) -> None:
        self.state.documents[item.id] = item


class MemoryAuditRepository:
    def __init__(self, state: MemoryState, tenant_id: TenantId) -> None:
        self.state, self.tenant_id = state, tenant_id

    async def append(self, event: AuditEvent) -> None:
        self.state.audits.append(event)

    async def list_events(self, *, cursor: datetime | None, limit: int) -> Sequence[AuditEvent]:
        items = [item for item in self.state.audits if item.tenant_id == self.tenant_id]
        if cursor:
            items = [item for item in items if item.occurred_at < cursor]
        return sorted(items, key=lambda item: item.occurred_at, reverse=True)[:limit]


class MemoryIdempotencyRepository:
    def __init__(self, state: MemoryState, tenant_id: TenantId) -> None:
        self.state, self.tenant_id = state, tenant_id

    async def get(self, actor_id: str, operation: str, key: str) -> IdempotencyEntry | None:
        return next(
            (
                item
                for item in self.state.idempotency
                if item.tenant_id == self.tenant_id
                and item.actor_id == actor_id
                and item.operation == operation
                and item.key == key
            ),
            None,
        )

    async def add(self, entry: IdempotencyEntry) -> None:
        self.state.idempotency.append(entry)


class MemoryOutboxRepository:
    def __init__(self, state: MemoryState, tenant_id: TenantId) -> None:
        self.state, self.tenant_id = state, tenant_id

    async def add(self, entry: OutboxEntry) -> None:
        self.state.outbox.append(entry)


class MemoryUnitOfWork(UnitOfWork):
    def __init__(self, state: MemoryState, tenant_id: TenantId) -> None:
        self.cases = MemoryCaseRepository(state, tenant_id)
        self.documents = MemoryDocumentRepository(state, tenant_id)
        self.audits = MemoryAuditRepository(state, tenant_id)
        self.idempotency = MemoryIdempotencyRepository(state, tenant_id)
        self.outbox = MemoryOutboxRepository(state, tenant_id)

    async def __aenter__(self) -> MemoryUnitOfWork:
        return self

    async def __aexit__(self, exc_type: object, exc: object, tb: object) -> None:
        return None


class MemoryUnitOfWorkFactory:
    def __init__(self, state: MemoryState | None = None) -> None:
        self.state = state or MemoryState()

    def __call__(self, tenant_id: TenantId) -> MemoryUnitOfWork:
        return MemoryUnitOfWork(self.state, tenant_id)


class FakeObjectStore:
    async def create_upload(
        self, *, object_key: str, media_type: str, expires_seconds: int
    ) -> PresignedUpload:
        return PresignedUpload(
            url=f"https://object-store.invalid/{object_key}",
            expires_at=datetime.now(UTC) + timedelta(seconds=expires_seconds),
            required_headers={"Content-Type": media_type},
        )

    async def is_ready(self) -> bool:
        return True
