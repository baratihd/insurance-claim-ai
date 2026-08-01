"""Explicit public HTTP schemas."""

from __future__ import annotations

from datetime import date, datetime
from typing import Annotated, Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from claims_ai.core.models import (
    AnalysisCase,
    AnalysisResult,
    AuditEvent,
    BoundingBox,
    Document,
    DocumentAnalysis,
    DocumentStatus,
    DocumentType,
    TreatmentServiceType,
)

ExternalCaseId = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
]
IntegrationId = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_.:-]{1,100}$")]


class StrictSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CreateAnalysisCaseRequest(StrictSchema):
    external_case_id: ExternalCaseId
    service_types: Annotated[list[TreatmentServiceType], Field(min_length=1, max_length=3)]
    integration_id: IntegrationId | None = None
    contract_version: Annotated[str, StringConstraints(max_length=100)] | None = None
    service_date: date | None = None
    context: dict[str, str | int | float | bool | None] = Field(default_factory=dict)


class AnalysisResultResponse(StrictSchema):
    status: str
    rule_version: str
    required_document_types: list[DocumentType]
    identified_document_types: list[DocumentType]
    missing_document_types: list[DocumentType]
    uncertain_document_types: list[DocumentType]
    reason_codes: list[str]
    evaluated_at: datetime

    @classmethod
    def from_domain(cls, value: AnalysisResult) -> AnalysisResultResponse:
        return cls(
            status=value.status,
            rule_version=value.rule_version,
            required_document_types=list(value.required_document_types),
            identified_document_types=list(value.identified_document_types),
            missing_document_types=list(value.missing_document_types),
            uncertain_document_types=list(value.uncertain_document_types),
            reason_codes=list(value.reason_codes),
            evaluated_at=value.evaluated_at,
        )


class AnalysisCaseResponse(StrictSchema):
    id: UUID
    external_case_id: str
    service_types: list[TreatmentServiceType]
    integration_id: str | None
    contract_version: str | None
    service_date: date | None
    status: str
    result: AnalysisResultResponse | None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_domain(cls, value: AnalysisCase) -> AnalysisCaseResponse:
        return cls(
            id=value.id,
            external_case_id=value.external_case_id,
            service_types=list(value.service_types),
            integration_id=value.integration_id,
            contract_version=value.contract_version,
            service_date=value.service_date,
            status=value.status,
            result=AnalysisResultResponse.from_domain(value.result) if value.result else None,
            created_at=value.created_at,
            updated_at=value.updated_at,
        )


class RegisterDocumentRequest(StrictSchema):
    media_type: str
    size_bytes: Annotated[int, Field(gt=0)]


class PresignedUploadResponse(StrictSchema):
    url: str
    expires_at: datetime
    required_headers: dict[str, str]


class RegisterDocumentResponse(StrictSchema):
    document_id: UUID
    status: DocumentStatus
    upload: PresignedUploadResponse


class BoundingBoxResponse(StrictSchema):
    x1: int
    y1: int
    x2: int
    y2: int

    @classmethod
    def from_domain(cls, value: BoundingBox) -> BoundingBoxResponse:
        return cls(x1=value.x1, y1=value.y1, x2=value.x2, y2=value.y2)


class ExtractedFieldResponse(StrictSchema):
    name: str
    raw_value: str | None
    normalized_value: str | int | float | None
    confidence: float
    page_number: int
    bounding_box: BoundingBoxResponse | None
    evidence: str


class DocumentAnalysisResponse(StrictSchema):
    document_type: DocumentType
    classification_confidence: float
    fields: list[ExtractedFieldResponse]
    provider_name: str
    model_version: str
    artifact_checksum: str
    quality_score: float
    reason_codes: list[str]

    @classmethod
    def from_domain(cls, value: DocumentAnalysis) -> DocumentAnalysisResponse:
        return cls(
            document_type=value.document_type,
            classification_confidence=value.classification_confidence,
            fields=[
                ExtractedFieldResponse(
                    name=item.name,
                    raw_value=item.raw_value,
                    normalized_value=item.normalized_value,
                    confidence=item.confidence,
                    page_number=item.page_number,
                    bounding_box=(
                        BoundingBoxResponse.from_domain(item.bounding_box)
                        if item.bounding_box
                        else None
                    ),
                    evidence=item.evidence,
                )
                for item in value.fields
            ],
            provider_name=value.provider_name,
            model_version=value.model_version,
            artifact_checksum=value.artifact_checksum,
            quality_score=value.quality_score,
            reason_codes=list(value.reason_codes),
        )


class DocumentResponse(StrictSchema):
    id: UUID
    analysis_case_id: UUID
    declared_media_type: str
    declared_size_bytes: int
    status: DocumentStatus
    sha256: str | None
    actual_media_type: str | None
    page_count: int | None
    analysis: DocumentAnalysisResponse | None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_domain(cls, value: Document) -> DocumentResponse:
        return cls(
            id=value.id,
            analysis_case_id=value.analysis_case_id,
            declared_media_type=value.declared_media_type,
            declared_size_bytes=value.declared_size_bytes,
            status=value.status,
            sha256=value.sha256,
            actual_media_type=value.actual_media_type,
            page_count=value.page_count,
            analysis=DocumentAnalysisResponse.from_domain(value.analysis)
            if value.analysis
            else None,
            created_at=value.created_at,
            updated_at=value.updated_at,
        )


class AnalysisAggregateResponse(StrictSchema):
    analysis_case: AnalysisCaseResponse
    documents: list[DocumentResponse]


class AuditEventResponse(StrictSchema):
    id: UUID
    actor_id: str
    action: str
    aggregate_type: str
    aggregate_id: UUID
    trace_id: str
    metadata: dict[str, Any]
    occurred_at: datetime

    @classmethod
    def from_domain(cls, value: AuditEvent) -> AuditEventResponse:
        return cls(
            id=value.id,
            actor_id=value.actor_id,
            action=value.action,
            aggregate_type=value.aggregate_type,
            aggregate_id=value.aggregate_id,
            trace_id=value.trace_id,
            metadata=value.metadata,
            occurred_at=value.occurred_at,
        )


class AuditPageResponse(StrictSchema):
    items: list[AuditEventResponse]
    next_cursor: datetime | None


class ErrorBody(StrictSchema):
    code: str
    message: str
    details: dict[str, Any]
    trace_id: str


class ErrorResponse(StrictSchema):
    error: ErrorBody
