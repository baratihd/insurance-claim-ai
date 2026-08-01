"""Versioned HTTP routes for tenant integrations."""

import json
from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Request, status

from claims_ai.api.dependencies import ActorDependency, ContainerDependency, IdempotencyKey
from claims_ai.api.schemas import (
    AnalysisAggregateResponse,
    AnalysisCaseResponse,
    AuditEventResponse,
    AuditPageResponse,
    CreateAnalysisCaseRequest,
    DocumentResponse,
    PresignedUploadResponse,
    RegisterDocumentRequest,
    RegisterDocumentResponse,
)
from claims_ai.apps.dto import CreateAnalysisCase, RegisterDocument
from claims_ai.core.models import AnalysisCaseId, DocumentId

router = APIRouter(prefix="/v1")


def _request_hash(container: ContainerDependency, value: object) -> str:
    body = json.dumps(value, sort_keys=True, separators=(",", ":"), default=str).encode()
    return container.service.hash_request(body)


@router.post(
    "/analysis-cases", response_model=AnalysisCaseResponse, status_code=status.HTTP_201_CREATED
)
async def create_analysis_case(
    request: CreateAnalysisCaseRequest,
    http_request: Request,
    actor: ActorDependency,
    container: ContainerDependency,
    idempotency_key: IdempotencyKey,
) -> AnalysisCaseResponse:
    analysis_case = await container.service.create_case(
        actor=actor,
        command=CreateAnalysisCase(
            external_case_id=request.external_case_id,
            service_types=tuple(request.service_types),
            integration_id=request.integration_id,
            contract_version=request.contract_version,
            service_date=request.service_date,
            context=request.context,
        ),
        idempotency_key=idempotency_key,
        request_hash=_request_hash(container, request.model_dump(mode="json")),
        trace_id=http_request.state.trace_id,
    )
    return AnalysisCaseResponse.from_domain(analysis_case)


@router.get("/analysis-cases/{analysis_case_id}", response_model=AnalysisCaseResponse)
async def get_analysis_case(
    analysis_case_id: UUID, actor: ActorDependency, container: ContainerDependency
) -> AnalysisCaseResponse:
    item = await container.service.get_case(
        actor=actor, analysis_case_id=AnalysisCaseId(analysis_case_id)
    )
    return AnalysisCaseResponse.from_domain(item)


@router.post(
    "/analysis-cases/{analysis_case_id}/documents",
    response_model=RegisterDocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register_document(
    analysis_case_id: UUID,
    request: RegisterDocumentRequest,
    http_request: Request,
    actor: ActorDependency,
    container: ContainerDependency,
    idempotency_key: IdempotencyKey,
) -> RegisterDocumentResponse:
    document, upload = await container.service.register_document(
        actor=actor,
        analysis_case_id=AnalysisCaseId(analysis_case_id),
        command=RegisterDocument(
            declared_media_type=request.media_type,
            declared_size_bytes=request.size_bytes,
        ),
        idempotency_key=idempotency_key,
        request_hash=_request_hash(container, request.model_dump(mode="json")),
        trace_id=http_request.state.trace_id,
    )
    return RegisterDocumentResponse(
        document_id=document.id,
        status=document.status,
        upload=PresignedUploadResponse(
            url=upload.url,
            expires_at=upload.expires_at,
            required_headers=upload.required_headers,
        ),
    )


@router.post(
    "/analysis-cases/{analysis_case_id}/documents/{document_id}/complete",
    response_model=DocumentResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def complete_document_upload(
    analysis_case_id: UUID,
    document_id: UUID,
    http_request: Request,
    actor: ActorDependency,
    container: ContainerDependency,
    idempotency_key: IdempotencyKey,
) -> DocumentResponse:
    document = await container.service.complete_upload(
        actor=actor,
        analysis_case_id=AnalysisCaseId(analysis_case_id),
        document_id=DocumentId(document_id),
        idempotency_key=idempotency_key,
        request_hash=_request_hash(container, {}),
        trace_id=http_request.state.trace_id,
    )
    return DocumentResponse.from_domain(document)


@router.post(
    "/analysis-cases/{analysis_case_id}/process",
    response_model=AnalysisCaseResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def process_analysis_case(
    analysis_case_id: UUID,
    http_request: Request,
    actor: ActorDependency,
    container: ContainerDependency,
    idempotency_key: IdempotencyKey,
) -> AnalysisCaseResponse:
    item = await container.service.request_processing(
        actor=actor,
        analysis_case_id=AnalysisCaseId(analysis_case_id),
        idempotency_key=idempotency_key,
        request_hash=_request_hash(container, {}),
        trace_id=http_request.state.trace_id,
    )
    return AnalysisCaseResponse.from_domain(item)


@router.get("/analysis-cases/{analysis_case_id}/result", response_model=AnalysisAggregateResponse)
async def get_analysis_result(
    analysis_case_id: UUID, actor: ActorDependency, container: ContainerDependency
) -> AnalysisAggregateResponse:
    item = await container.service.get_case(
        actor=actor, analysis_case_id=AnalysisCaseId(analysis_case_id)
    )
    documents = await container.service.list_documents(
        actor=actor, analysis_case_id=AnalysisCaseId(analysis_case_id)
    )
    return AnalysisAggregateResponse(
        analysis_case=AnalysisCaseResponse.from_domain(item),
        documents=[DocumentResponse.from_domain(document) for document in documents],
    )


@router.get("/analysis-cases/{analysis_case_id}/documents", response_model=list[DocumentResponse])
async def list_documents(
    analysis_case_id: UUID, actor: ActorDependency, container: ContainerDependency
) -> list[DocumentResponse]:
    documents = await container.service.list_documents(
        actor=actor, analysis_case_id=AnalysisCaseId(analysis_case_id)
    )
    return [DocumentResponse.from_domain(document) for document in documents]


@router.get(
    "/analysis-cases/{analysis_case_id}/documents/{document_id}",
    response_model=DocumentResponse,
)
async def get_document(
    analysis_case_id: UUID,
    document_id: UUID,
    actor: ActorDependency,
    container: ContainerDependency,
) -> DocumentResponse:
    item = await container.service.get_document(
        actor=actor,
        analysis_case_id=AnalysisCaseId(analysis_case_id),
        document_id=DocumentId(document_id),
    )
    return DocumentResponse.from_domain(item)


@router.get("/audit-events", response_model=AuditPageResponse)
async def list_audit_events(
    actor: ActorDependency,
    container: ContainerDependency,
    cursor: datetime | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> AuditPageResponse:
    events = await container.service.list_audit_events(actor=actor, cursor=cursor, limit=limit)
    return AuditPageResponse(
        items=[AuditEventResponse.from_domain(item) for item in events],
        next_cursor=events[-1].occurred_at if len(events) == limit else None,
    )
