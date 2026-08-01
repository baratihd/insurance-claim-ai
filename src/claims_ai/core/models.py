"""Domain entities for document analysis, not claim adjudication."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from enum import StrEnum
from typing import Any, NewType
from uuid import UUID, uuid4

from claims_ai.core.errors import InvalidStateTransition

TenantId = NewType("TenantId", UUID)
AnalysisCaseId = NewType("AnalysisCaseId", UUID)
DocumentId = NewType("DocumentId", UUID)


def utc_now() -> datetime:
    return datetime.now(UTC)


class TreatmentServiceType(StrEnum):
    PHARMACY = "pharmacy"
    LABORATORY = "laboratory"
    IMAGING = "imaging"


class DocumentType(StrEnum):
    PRESCRIPTION = "prescription"
    INVOICE = "invoice"
    RECEIPT = "receipt"
    LABORATORY_REPORT = "laboratory_report"
    IMAGING_REPORT = "imaging_report"
    UNKNOWN = "unknown"


class AnalysisStatus(StrEnum):
    RECEIVED = "received"
    PROCESSING = "processing"
    COMPLETE = "complete"
    INCOMPLETE = "incomplete"
    UNCERTAIN = "uncertain"
    RESUBMISSION_REQUIRED = "resubmission_required"
    MANUAL_REVIEW_REQUIRED = "manual_review_required"
    PROCESSING_FAILED = "processing_failed"


class DocumentStatus(StrEnum):
    AWAITING_UPLOAD = "awaiting_upload"
    QUARANTINED = "quarantined"
    PROCESSING = "processing"
    READY_FOR_PROCESSING = "ready_for_processing"
    ANALYZED = "analyzed"
    QUALITY_FAILED = "quality_failed"
    VALIDATION_FAILED = "validation_failed"
    PROCESSING_FAILED = "processing_failed"


@dataclass(frozen=True, slots=True)
class BoundingBox:
    x1: int
    y1: int
    x2: int
    y2: int


@dataclass(frozen=True, slots=True)
class ExtractedField:
    name: str
    raw_value: str | None
    normalized_value: str | int | float | None
    confidence: float
    page_number: int
    bounding_box: BoundingBox | None
    evidence: str


@dataclass(frozen=True, slots=True)
class DocumentAnalysis:
    document_type: DocumentType
    classification_confidence: float
    fields: tuple[ExtractedField, ...]
    provider_name: str
    model_version: str
    artifact_checksum: str
    quality_score: float
    reason_codes: tuple[str, ...] = ()


@dataclass(slots=True)
class Document:
    id: DocumentId
    tenant_id: TenantId
    analysis_case_id: AnalysisCaseId
    object_key: str
    declared_media_type: str
    declared_size_bytes: int
    status: DocumentStatus = DocumentStatus.AWAITING_UPLOAD
    sha256: str | None = None
    actual_media_type: str | None = None
    page_count: int | None = None
    analysis: DocumentAnalysis | None = None
    created_at: datetime = field(default_factory=utc_now)
    updated_at: datetime = field(default_factory=utc_now)

    def confirm_upload(self) -> None:
        if self.status is DocumentStatus.AWAITING_UPLOAD:
            self.status = DocumentStatus.QUARANTINED
            self.updated_at = utc_now()
        elif self.status is not DocumentStatus.QUARANTINED:
            raise InvalidStateTransition(f"Cannot confirm upload from {self.status}")

    def start_processing(self) -> None:
        if self.status not in {DocumentStatus.QUARANTINED, DocumentStatus.READY_FOR_PROCESSING}:
            raise InvalidStateTransition(f"Cannot process document from {self.status}")
        self.status = DocumentStatus.PROCESSING
        self.updated_at = utc_now()

    def mark_validated(self, *, sha256: str, media_type: str, page_count: int) -> None:
        if self.status is not DocumentStatus.PROCESSING:
            raise InvalidStateTransition(f"Cannot validate document from {self.status}")
        self.sha256 = sha256
        self.actual_media_type = media_type
        self.page_count = page_count
        self.status = DocumentStatus.READY_FOR_PROCESSING
        self.updated_at = utc_now()

    def record_analysis(self, analysis: DocumentAnalysis) -> None:
        if self.status not in {DocumentStatus.PROCESSING, DocumentStatus.READY_FOR_PROCESSING}:
            raise InvalidStateTransition(f"Cannot record analysis from {self.status}")
        self.analysis = analysis
        self.status = DocumentStatus.ANALYZED
        self.updated_at = utc_now()

    def mark_quality_failed(self) -> None:
        if self.status not in {DocumentStatus.QUARANTINED, DocumentStatus.PROCESSING}:
            raise InvalidStateTransition(f"Cannot mark quality failure from {self.status}")
        self.status = DocumentStatus.QUALITY_FAILED
        self.updated_at = utc_now()

    def mark_processing_failed(self) -> None:
        if self.status not in {
            DocumentStatus.QUARANTINED,
            DocumentStatus.PROCESSING,
            DocumentStatus.READY_FOR_PROCESSING,
        }:
            raise InvalidStateTransition(f"Cannot mark processing failure from {self.status}")
        self.status = DocumentStatus.PROCESSING_FAILED
        self.updated_at = utc_now()


@dataclass(frozen=True, slots=True)
class AnalysisResult:
    status: AnalysisStatus
    rule_version: str
    required_document_types: tuple[DocumentType, ...]
    identified_document_types: tuple[DocumentType, ...]
    missing_document_types: tuple[DocumentType, ...]
    uncertain_document_types: tuple[DocumentType, ...]
    reason_codes: tuple[str, ...]
    evaluated_at: datetime = field(default_factory=utc_now)


@dataclass(slots=True)
class AnalysisCase:
    id: AnalysisCaseId
    tenant_id: TenantId
    external_case_id: str
    service_types: tuple[TreatmentServiceType, ...]
    integration_id: str | None = None
    contract_version: str | None = None
    service_date: date | None = None
    context: dict[str, str | int | float | bool | None] = field(default_factory=dict)
    status: AnalysisStatus = AnalysisStatus.RECEIVED
    result: AnalysisResult | None = None
    created_at: datetime = field(default_factory=utc_now)
    updated_at: datetime = field(default_factory=utc_now)

    @classmethod
    def create(
        cls,
        *,
        tenant_id: TenantId,
        external_case_id: str,
        service_types: tuple[TreatmentServiceType, ...],
        integration_id: str | None = None,
        contract_version: str | None = None,
        service_date: date | None = None,
        context: dict[str, str | int | float | bool | None] | None = None,
    ) -> AnalysisCase:
        return cls(
            id=AnalysisCaseId(uuid4()),
            tenant_id=tenant_id,
            external_case_id=external_case_id,
            service_types=service_types,
            integration_id=integration_id,
            contract_version=contract_version,
            service_date=service_date,
            context=context or {},
        )

    def start_processing(self) -> None:
        if self.status not in {
            AnalysisStatus.RECEIVED,
            AnalysisStatus.INCOMPLETE,
            AnalysisStatus.UNCERTAIN,
            AnalysisStatus.RESUBMISSION_REQUIRED,
            AnalysisStatus.PROCESSING_FAILED,
        }:
            raise InvalidStateTransition(f"Cannot process analysis case from {self.status}")
        self.status = AnalysisStatus.PROCESSING
        self.updated_at = utc_now()

    def record_result(self, result: AnalysisResult) -> None:
        if self.status is not AnalysisStatus.PROCESSING:
            raise InvalidStateTransition(f"Cannot record result from {self.status}")
        self.result = result
        self.status = result.status
        self.updated_at = utc_now()


@dataclass(frozen=True, slots=True)
class AuditEvent:
    id: UUID
    tenant_id: TenantId
    actor_id: str
    action: str
    aggregate_type: str
    aggregate_id: UUID
    trace_id: str
    metadata: dict[str, Any]
    occurred_at: datetime = field(default_factory=utc_now)

    @classmethod
    def create(
        cls,
        *,
        tenant_id: TenantId,
        actor_id: str,
        action: str,
        aggregate_type: str,
        aggregate_id: UUID,
        trace_id: str,
        metadata: dict[str, Any] | None = None,
    ) -> AuditEvent:
        return cls(
            id=uuid4(),
            tenant_id=tenant_id,
            actor_id=actor_id,
            action=action,
            aggregate_type=aggregate_type,
            aggregate_id=aggregate_id,
            trace_id=trace_id,
            metadata=metadata or {},
        )
