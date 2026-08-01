"""Tenant-scoped SQLAlchemy repository implementations."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from claims_ai.apps.ports import IdempotencyEntry, OutboxEntry
from claims_ai.core.models import (
    AnalysisCase,
    AnalysisCaseId,
    AnalysisResult,
    AnalysisStatus,
    AuditEvent,
    BoundingBox,
    Document,
    DocumentAnalysis,
    DocumentId,
    DocumentStatus,
    DocumentType,
    ExtractedField,
    TenantId,
    TreatmentServiceType,
)
from claims_ai.infra.db.models import (
    AnalysisCaseRow,
    AuditEventRow,
    DocumentRow,
    IdempotencyRow,
    OutboxRow,
)


def _result_to_dict(result: AnalysisResult | None) -> dict[str, Any] | None:
    if result is None:
        return None
    return {
        "status": result.status,
        "rule_version": result.rule_version,
        "required_document_types": list(result.required_document_types),
        "identified_document_types": list(result.identified_document_types),
        "missing_document_types": list(result.missing_document_types),
        "uncertain_document_types": list(result.uncertain_document_types),
        "reason_codes": list(result.reason_codes),
        "evaluated_at": result.evaluated_at.isoformat(),
    }


def _result_from_dict(value: dict[str, Any] | None) -> AnalysisResult | None:
    if value is None:
        return None
    return AnalysisResult(
        status=AnalysisStatus(value["status"]),
        rule_version=str(value["rule_version"]),
        required_document_types=tuple(
            DocumentType(item) for item in value["required_document_types"]
        ),
        identified_document_types=tuple(
            DocumentType(item) for item in value["identified_document_types"]
        ),
        missing_document_types=tuple(
            DocumentType(item) for item in value["missing_document_types"]
        ),
        uncertain_document_types=tuple(
            DocumentType(item) for item in value["uncertain_document_types"]
        ),
        reason_codes=tuple(str(item) for item in value["reason_codes"]),
        evaluated_at=datetime.fromisoformat(value["evaluated_at"]),
    )


def _analysis_to_dict(analysis: DocumentAnalysis | None) -> dict[str, Any] | None:
    if analysis is None:
        return None
    return {
        "document_type": analysis.document_type,
        "classification_confidence": analysis.classification_confidence,
        "fields": [
            {
                "name": item.name,
                "raw_value": item.raw_value,
                "normalized_value": item.normalized_value,
                "confidence": item.confidence,
                "page_number": item.page_number,
                "bounding_box": (
                    [
                        item.bounding_box.x1,
                        item.bounding_box.y1,
                        item.bounding_box.x2,
                        item.bounding_box.y2,
                    ]
                    if item.bounding_box
                    else None
                ),
                "evidence": item.evidence,
            }
            for item in analysis.fields
        ],
        "provider_name": analysis.provider_name,
        "model_version": analysis.model_version,
        "artifact_checksum": analysis.artifact_checksum,
        "quality_score": analysis.quality_score,
        "reason_codes": list(analysis.reason_codes),
    }


def _analysis_from_dict(value: dict[str, Any] | None) -> DocumentAnalysis | None:
    if value is None:
        return None
    fields = []
    for raw_field in value["fields"]:
        bbox = raw_field["bounding_box"]
        fields.append(
            ExtractedField(
                name=str(raw_field["name"]),
                raw_value=raw_field["raw_value"],
                normalized_value=raw_field["normalized_value"],
                confidence=float(raw_field["confidence"]),
                page_number=int(raw_field["page_number"]),
                bounding_box=BoundingBox(*bbox) if bbox else None,
                evidence=str(raw_field["evidence"]),
            )
        )
    return DocumentAnalysis(
        document_type=DocumentType(value["document_type"]),
        classification_confidence=float(value["classification_confidence"]),
        fields=tuple(fields),
        provider_name=str(value["provider_name"]),
        model_version=str(value["model_version"]),
        artifact_checksum=str(value["artifact_checksum"]),
        quality_score=float(value["quality_score"]),
        reason_codes=tuple(str(item) for item in value["reason_codes"]),
    )


class SQLAnalysisCaseRepository:
    def __init__(self, session: AsyncSession, tenant_id: TenantId) -> None:
        self._session = session
        self._tenant_id = tenant_id

    async def add(self, analysis_case: AnalysisCase) -> None:
        self._session.add(self._to_row(analysis_case))

    async def get(self, analysis_case_id: AnalysisCaseId) -> AnalysisCase | None:
        row = await self._session.scalar(
            select(AnalysisCaseRow).where(
                AnalysisCaseRow.id == analysis_case_id,
                AnalysisCaseRow.tenant_id == self._tenant_id,
            )
        )
        return self._from_row(row) if row else None

    async def get_for_update(self, analysis_case_id: AnalysisCaseId) -> AnalysisCase | None:
        row = await self._session.scalar(
            select(AnalysisCaseRow)
            .where(
                AnalysisCaseRow.id == analysis_case_id,
                AnalysisCaseRow.tenant_id == self._tenant_id,
            )
            .with_for_update()
        )
        return self._from_row(row) if row else None

    async def get_by_external_id(self, external_case_id: str) -> AnalysisCase | None:
        row = await self._session.scalar(
            select(AnalysisCaseRow).where(
                AnalysisCaseRow.external_case_id == external_case_id,
                AnalysisCaseRow.tenant_id == self._tenant_id,
            )
        )
        return self._from_row(row) if row else None

    async def update(self, analysis_case: AnalysisCase) -> None:
        row = await self._session.get(AnalysisCaseRow, analysis_case.id)
        if row is not None:
            row.status = analysis_case.status
            row.result = _result_to_dict(analysis_case.result)
            row.updated_at = analysis_case.updated_at

    @staticmethod
    def _to_row(item: AnalysisCase) -> AnalysisCaseRow:
        return AnalysisCaseRow(
            id=item.id,
            tenant_id=item.tenant_id,
            external_case_id=item.external_case_id,
            service_types=list(item.service_types),
            integration_id=item.integration_id,
            contract_version=item.contract_version,
            service_date=item.service_date,
            context=item.context,
            status=item.status,
            result=_result_to_dict(item.result),
            created_at=item.created_at,
            updated_at=item.updated_at,
        )

    @staticmethod
    def _from_row(row: AnalysisCaseRow) -> AnalysisCase:
        return AnalysisCase(
            id=AnalysisCaseId(row.id),
            tenant_id=TenantId(row.tenant_id),
            external_case_id=row.external_case_id,
            service_types=tuple(TreatmentServiceType(item) for item in row.service_types),
            integration_id=row.integration_id,
            contract_version=row.contract_version,
            service_date=row.service_date,
            context=row.context,
            status=AnalysisStatus(row.status),
            result=_result_from_dict(row.result),
            created_at=row.created_at,
            updated_at=row.updated_at,
        )


class SQLDocumentRepository:
    def __init__(self, session: AsyncSession, tenant_id: TenantId) -> None:
        self._session = session
        self._tenant_id = tenant_id

    async def add(self, document: Document) -> None:
        self._session.add(self._to_row(document))

    async def get(self, document_id: DocumentId) -> Document | None:
        row = await self._session.scalar(
            select(DocumentRow).where(
                DocumentRow.id == document_id, DocumentRow.tenant_id == self._tenant_id
            )
        )
        return self._from_row(row) if row else None

    async def list_for_case(self, analysis_case_id: AnalysisCaseId) -> list[Document]:
        rows = (
            await self._session.scalars(
                select(DocumentRow).where(
                    DocumentRow.analysis_case_id == analysis_case_id,
                    DocumentRow.tenant_id == self._tenant_id,
                )
            )
        ).all()
        return [self._from_row(row) for row in rows]

    async def update(self, document: Document) -> None:
        row = await self._session.get(DocumentRow, document.id)
        if row is not None:
            row.status = document.status
            row.sha256 = document.sha256
            row.actual_media_type = document.actual_media_type
            row.page_count = document.page_count
            row.analysis = _analysis_to_dict(document.analysis)
            row.updated_at = document.updated_at

    @staticmethod
    def _to_row(item: Document) -> DocumentRow:
        return DocumentRow(
            id=item.id,
            tenant_id=item.tenant_id,
            analysis_case_id=item.analysis_case_id,
            object_key=item.object_key,
            declared_media_type=item.declared_media_type,
            declared_size_bytes=item.declared_size_bytes,
            status=item.status,
            sha256=item.sha256,
            actual_media_type=item.actual_media_type,
            page_count=item.page_count,
            analysis=_analysis_to_dict(item.analysis),
            created_at=item.created_at,
            updated_at=item.updated_at,
        )

    @staticmethod
    def _from_row(row: DocumentRow) -> Document:
        return Document(
            id=DocumentId(row.id),
            tenant_id=TenantId(row.tenant_id),
            analysis_case_id=AnalysisCaseId(row.analysis_case_id),
            object_key=row.object_key,
            declared_media_type=row.declared_media_type,
            declared_size_bytes=row.declared_size_bytes,
            status=DocumentStatus(row.status),
            sha256=row.sha256,
            actual_media_type=row.actual_media_type,
            page_count=row.page_count,
            analysis=_analysis_from_dict(row.analysis),
            created_at=row.created_at,
            updated_at=row.updated_at,
        )


class SQLAuditRepository:
    def __init__(self, session: AsyncSession, tenant_id: TenantId) -> None:
        self._session = session
        self._tenant_id = tenant_id

    async def append(self, event: AuditEvent) -> None:
        self._session.add(
            AuditEventRow(
                id=event.id,
                tenant_id=event.tenant_id,
                actor_id=event.actor_id,
                action=event.action,
                aggregate_type=event.aggregate_type,
                aggregate_id=event.aggregate_id,
                trace_id=event.trace_id,
                event_metadata=event.metadata,
                occurred_at=event.occurred_at,
            )
        )

    async def list_events(self, *, cursor: datetime | None, limit: int) -> list[AuditEvent]:
        statement = select(AuditEventRow).where(AuditEventRow.tenant_id == self._tenant_id)
        if cursor is not None:
            statement = statement.where(AuditEventRow.occurred_at < cursor)
        rows = (
            await self._session.scalars(
                statement.order_by(AuditEventRow.occurred_at.desc()).limit(limit)
            )
        ).all()
        return [
            AuditEvent(
                id=row.id,
                tenant_id=TenantId(row.tenant_id),
                actor_id=row.actor_id,
                action=row.action,
                aggregate_type=row.aggregate_type,
                aggregate_id=row.aggregate_id,
                trace_id=row.trace_id,
                metadata=row.event_metadata,
                occurred_at=row.occurred_at,
            )
            for row in rows
        ]


class SQLIdempotencyRepository:
    def __init__(self, session: AsyncSession, tenant_id: TenantId) -> None:
        self._session = session
        self._tenant_id = tenant_id

    async def get(self, actor_id: str, operation: str, key: str) -> IdempotencyEntry | None:
        row = await self._session.scalar(
            select(IdempotencyRow).where(
                IdempotencyRow.tenant_id == self._tenant_id,
                IdempotencyRow.actor_id == actor_id,
                IdempotencyRow.operation == operation,
                IdempotencyRow.key == key,
            )
        )
        if row is None:
            return None
        return IdempotencyEntry(
            tenant_id=TenantId(row.tenant_id),
            actor_id=row.actor_id,
            operation=row.operation,
            key=row.key,
            request_hash=row.request_hash,
            resource_type=row.resource_type,
            resource_id=row.resource_id,
            created_at=row.created_at,
        )

    async def add(self, entry: IdempotencyEntry) -> None:
        self._session.add(
            IdempotencyRow(
                id=uuid4(),
                tenant_id=entry.tenant_id,
                actor_id=entry.actor_id,
                operation=entry.operation,
                key=entry.key,
                request_hash=entry.request_hash,
                resource_type=entry.resource_type,
                resource_id=entry.resource_id,
                created_at=entry.created_at,
            )
        )


class SQLOutboxRepository:
    def __init__(self, session: AsyncSession, tenant_id: TenantId) -> None:
        self._session = session
        self._tenant_id = tenant_id

    async def add(self, entry: OutboxEntry) -> None:
        self._session.add(
            OutboxRow(
                id=entry.id,
                tenant_id=entry.tenant_id,
                topic=entry.topic,
                aggregate_id=entry.aggregate_id,
                payload=entry.payload,
                created_at=entry.created_at,
            )
        )
