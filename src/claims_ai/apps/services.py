"""Application orchestration for tenant-provided analysis inputs."""

from __future__ import annotations

import hashlib
from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import uuid4

from claims_ai.apps.auth import Actor, Role
from claims_ai.apps.dto import CreateAnalysisCase, RegisterDocument
from claims_ai.apps.ports import (
    IdempotencyEntry,
    ObjectStore,
    OutboxEntry,
    PresignedUpload,
    UnitOfWorkFactory,
)
from claims_ai.core.errors import IdempotencyConflict, ResourceNotFound, UnsupportedDocument
from claims_ai.core.models import (
    AnalysisCase,
    AnalysisCaseId,
    AuditEvent,
    Document,
    DocumentId,
)

ALLOWED_MEDIA_TYPES = frozenset({"application/pdf", "image/jpeg", "image/png", "image/tiff"})


class AnalysisApplicationService:
    def __init__(
        self,
        *,
        uow_factory: UnitOfWorkFactory,
        object_store: ObjectStore,
        maximum_upload_bytes: int = 50 * 1024 * 1024,
        upload_expiry_seconds: int = 900,
    ) -> None:
        self._uow_factory = uow_factory
        self._object_store = object_store
        self._maximum_upload_bytes = maximum_upload_bytes
        self._upload_expiry_seconds = upload_expiry_seconds

    async def create_case(
        self,
        *,
        actor: Actor,
        command: CreateAnalysisCase,
        idempotency_key: str,
        request_hash: str,
        trace_id: str,
    ) -> AnalysisCase:
        actor.require_any_role(Role.CLAIM_SUBMITTER, Role.TENANT_ADMIN)
        operation = "analysis_case.create"
        async with self._uow_factory(actor.tenant_id) as uow:
            replay = await uow.idempotency.get(actor.subject, operation, idempotency_key)
            if replay is not None:
                self._validate_replay(replay.request_hash, request_hash)
                existing = await uow.cases.get(AnalysisCaseId(replay.resource_id))
                if existing is None:
                    raise ResourceNotFound("Idempotent analysis case no longer exists")
                return existing

            existing_external = await uow.cases.get_by_external_id(command.external_case_id)
            if existing_external is not None:
                raise IdempotencyConflict("external_case_id already exists for this tenant")
            analysis_case = AnalysisCase.create(
                tenant_id=actor.tenant_id,
                external_case_id=command.external_case_id,
                service_types=command.service_types,
                integration_id=command.integration_id,
                contract_version=command.contract_version,
                service_date=command.service_date,
                context=command.context,
            )
            await uow.cases.add(analysis_case)
            await uow.audits.append(
                AuditEvent.create(
                    tenant_id=actor.tenant_id,
                    actor_id=actor.subject,
                    action="analysis_case.created",
                    aggregate_type="analysis_case",
                    aggregate_id=analysis_case.id,
                    trace_id=trace_id,
                    metadata={"service_types": [str(item) for item in command.service_types]},
                )
            )
            await uow.idempotency.add(
                IdempotencyEntry(
                    tenant_id=actor.tenant_id,
                    actor_id=actor.subject,
                    operation=operation,
                    key=idempotency_key,
                    request_hash=request_hash,
                    resource_type="analysis_case",
                    resource_id=analysis_case.id,
                    created_at=datetime.now(UTC),
                )
            )
            return analysis_case

    async def get_case(self, *, actor: Actor, analysis_case_id: AnalysisCaseId) -> AnalysisCase:
        actor.require_any_role(
            Role.CLAIM_SUBMITTER, Role.CLAIM_REVIEWER, Role.TENANT_ADMIN, Role.AUDITOR
        )
        async with self._uow_factory(actor.tenant_id) as uow:
            analysis_case = await uow.cases.get(analysis_case_id)
            if analysis_case is None:
                raise ResourceNotFound("Analysis case was not found")
            return analysis_case

    async def register_document(
        self,
        *,
        actor: Actor,
        analysis_case_id: AnalysisCaseId,
        command: RegisterDocument,
        idempotency_key: str,
        request_hash: str,
        trace_id: str,
    ) -> tuple[Document, PresignedUpload]:
        actor.require_any_role(Role.CLAIM_SUBMITTER, Role.TENANT_ADMIN)
        self._validate_upload_declaration(command)
        operation = f"document.register:{analysis_case_id}"
        async with self._uow_factory(actor.tenant_id) as uow:
            replay = await uow.idempotency.get(actor.subject, operation, idempotency_key)
            if replay is not None:
                self._validate_replay(replay.request_hash, request_hash)
                document = await uow.documents.get(DocumentId(replay.resource_id))
                if document is None:
                    raise ResourceNotFound("Idempotent document no longer exists")
            else:
                analysis_case = await uow.cases.get(analysis_case_id)
                if analysis_case is None:
                    raise ResourceNotFound("Analysis case was not found")
                document_id = DocumentId(uuid4())
                object_key = (
                    f"tenants/{actor.tenant_id}/cases/{analysis_case_id}/documents/{document_id}"
                )
                document = Document(
                    id=document_id,
                    tenant_id=actor.tenant_id,
                    analysis_case_id=analysis_case_id,
                    object_key=object_key,
                    declared_media_type=command.declared_media_type,
                    declared_size_bytes=command.declared_size_bytes,
                )
                await uow.documents.add(document)
                await uow.audits.append(
                    AuditEvent.create(
                        tenant_id=actor.tenant_id,
                        actor_id=actor.subject,
                        action="document.upload_registered",
                        aggregate_type="document",
                        aggregate_id=document.id,
                        trace_id=trace_id,
                        metadata={"declared_media_type": command.declared_media_type},
                    )
                )
                await uow.idempotency.add(
                    IdempotencyEntry(
                        tenant_id=actor.tenant_id,
                        actor_id=actor.subject,
                        operation=operation,
                        key=idempotency_key,
                        request_hash=request_hash,
                        resource_type="document",
                        resource_id=document.id,
                        created_at=datetime.now(UTC),
                    )
                )
        upload = await self._object_store.create_upload(
            object_key=document.object_key,
            media_type=document.declared_media_type,
            expires_seconds=self._upload_expiry_seconds,
        )
        return document, upload

    async def complete_upload(
        self,
        *,
        actor: Actor,
        analysis_case_id: AnalysisCaseId,
        document_id: DocumentId,
        idempotency_key: str,
        request_hash: str,
        trace_id: str,
    ) -> Document:
        actor.require_any_role(Role.CLAIM_SUBMITTER, Role.TENANT_ADMIN)
        operation = f"document.complete:{document_id}"
        async with self._uow_factory(actor.tenant_id) as uow:
            replay = await uow.idempotency.get(actor.subject, operation, idempotency_key)
            if replay is not None:
                self._validate_replay(replay.request_hash, request_hash)
                document = await uow.documents.get(document_id)
                if document is None:
                    raise ResourceNotFound("Document was not found")
                return document
            document = await uow.documents.get(document_id)
            if document is None or document.analysis_case_id != analysis_case_id:
                raise ResourceNotFound("Document was not found")
            document.confirm_upload()
            await uow.documents.update(document)
            await uow.outbox.add(
                OutboxEntry(
                    id=uuid4(),
                    tenant_id=actor.tenant_id,
                    topic="document.validation.requested.v1",
                    aggregate_id=document.id,
                    payload={"document_id": str(document.id)},
                    created_at=datetime.now(UTC),
                )
            )
            await uow.audits.append(
                AuditEvent.create(
                    tenant_id=actor.tenant_id,
                    actor_id=actor.subject,
                    action="document.upload_completed",
                    aggregate_type="document",
                    aggregate_id=document.id,
                    trace_id=trace_id,
                )
            )
            await uow.idempotency.add(
                IdempotencyEntry(
                    tenant_id=actor.tenant_id,
                    actor_id=actor.subject,
                    operation=operation,
                    key=idempotency_key,
                    request_hash=request_hash,
                    resource_type="document",
                    resource_id=document.id,
                    created_at=datetime.now(UTC),
                )
            )
            return document

    async def request_processing(
        self,
        *,
        actor: Actor,
        analysis_case_id: AnalysisCaseId,
        idempotency_key: str,
        request_hash: str,
        trace_id: str,
    ) -> AnalysisCase:
        actor.require_any_role(Role.CLAIM_SUBMITTER, Role.TENANT_ADMIN)
        operation = f"analysis_case.process:{analysis_case_id}"
        async with self._uow_factory(actor.tenant_id) as uow:
            replay = await uow.idempotency.get(actor.subject, operation, idempotency_key)
            if replay is not None:
                self._validate_replay(replay.request_hash, request_hash)
                existing = await uow.cases.get(analysis_case_id)
                if existing is None:
                    raise ResourceNotFound("Analysis case was not found")
                return existing
            analysis_case = await uow.cases.get(analysis_case_id)
            if analysis_case is None:
                raise ResourceNotFound("Analysis case was not found")
            analysis_case.start_processing()
            await uow.cases.update(analysis_case)
            await uow.outbox.add(
                OutboxEntry(
                    id=uuid4(),
                    tenant_id=actor.tenant_id,
                    topic="analysis.processing.requested.v1",
                    aggregate_id=analysis_case.id,
                    payload={"analysis_case_id": str(analysis_case.id)},
                    created_at=datetime.now(UTC),
                )
            )
            await uow.audits.append(
                AuditEvent.create(
                    tenant_id=actor.tenant_id,
                    actor_id=actor.subject,
                    action="analysis_case.processing_requested",
                    aggregate_type="analysis_case",
                    aggregate_id=analysis_case.id,
                    trace_id=trace_id,
                )
            )
            await uow.idempotency.add(
                IdempotencyEntry(
                    tenant_id=actor.tenant_id,
                    actor_id=actor.subject,
                    operation=operation,
                    key=idempotency_key,
                    request_hash=request_hash,
                    resource_type="analysis_case",
                    resource_id=analysis_case.id,
                    created_at=datetime.now(UTC),
                )
            )
            return analysis_case

    async def get_document(
        self, *, actor: Actor, analysis_case_id: AnalysisCaseId, document_id: DocumentId
    ) -> Document:
        actor.require_any_role(
            Role.CLAIM_SUBMITTER, Role.CLAIM_REVIEWER, Role.TENANT_ADMIN, Role.AUDITOR
        )
        async with self._uow_factory(actor.tenant_id) as uow:
            document = await uow.documents.get(document_id)
            if document is None or document.analysis_case_id != analysis_case_id:
                raise ResourceNotFound("Document was not found")
            return document

    async def list_documents(
        self, *, actor: Actor, analysis_case_id: AnalysisCaseId
    ) -> Sequence[Document]:
        actor.require_any_role(
            Role.CLAIM_SUBMITTER, Role.CLAIM_REVIEWER, Role.TENANT_ADMIN, Role.AUDITOR
        )
        async with self._uow_factory(actor.tenant_id) as uow:
            if await uow.cases.get(analysis_case_id) is None:
                raise ResourceNotFound("Analysis case was not found")
            return await uow.documents.list_for_case(analysis_case_id)

    async def list_audit_events(
        self, *, actor: Actor, cursor: datetime | None, limit: int
    ) -> Sequence[AuditEvent]:
        actor.require_any_role(Role.AUDITOR, Role.TENANT_ADMIN)
        async with self._uow_factory(actor.tenant_id) as uow:
            return await uow.audits.list_events(cursor=cursor, limit=limit)

    @staticmethod
    def hash_request(body: bytes) -> str:
        return hashlib.sha256(body).hexdigest()

    @staticmethod
    def _validate_replay(previous_hash: str, current_hash: str) -> None:
        if previous_hash != current_hash:
            raise IdempotencyConflict("Idempotency-Key was reused with a different request")

    def _validate_upload_declaration(self, command: RegisterDocument) -> None:
        if command.declared_media_type not in ALLOWED_MEDIA_TYPES:
            raise UnsupportedDocument("Declared media type is not supported")
        if command.declared_size_bytes <= 0 or (
            command.declared_size_bytes > self._maximum_upload_bytes
        ):
            raise UnsupportedDocument("Declared document size is outside the allowed range")
