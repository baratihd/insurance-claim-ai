"""Idempotent worker entry points."""

from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime
from uuid import UUID, uuid4

import dramatiq

from claims_ai.apps.ports import OutboxEntry, UnitOfWork
from claims_ai.core.completeness import evaluate_completeness
from claims_ai.core.errors import UploadValidationError
from claims_ai.core.models import (
    AnalysisCaseId,
    AnalysisStatus,
    AuditEvent,
    DocumentId,
    DocumentStatus,
    TenantId,
)
from claims_ai.infra.db.uow import SQLAlchemyUnitOfWorkFactory
from claims_ai.infra.document_analysis import (
    BaselineDocumentProcessor,
    ClamAVScanner,
    FakeMalwareScanner,
    MalwareScanner,
)
from claims_ai.infra.object_store import MinioObjectStore
from claims_ai.infra.queue.broker import broker as broker
from claims_ai.infra.settings import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()
uow_factory = SQLAlchemyUnitOfWorkFactory(settings.database_url, use_null_pool=True)
object_store = MinioObjectStore(
    endpoint=settings.minio_endpoint,
    access_key=settings.minio_access_key.get_secret_value(),
    secret_key=settings.minio_secret_key.get_secret_value(),
    secure=settings.minio_secure,
    bucket=settings.minio_bucket,
)
malware_scanner: MalwareScanner = (
    FakeMalwareScanner()
    if settings.fake_malware_scanner
    else ClamAVScanner(settings.clamav_host, settings.clamav_port)
)
processor = BaselineDocumentProcessor(
    minio=object_store.client,
    bucket=object_store.bucket,
    malware_scanner=malware_scanner,
    maximum_bytes=settings.maximum_upload_bytes,
    maximum_pages=settings.maximum_pdf_pages,
    maximum_pixels=settings.maximum_image_pixels,
)


@dramatiq.actor(max_retries=3, min_backoff=1000, max_backoff=30000)
def validate_document(message_id: str, tenant_id: str, document_id: str) -> None:
    asyncio.run(
        _validate_document(
            UUID(message_id), TenantId(UUID(tenant_id)), DocumentId(UUID(document_id))
        )
    )


async def _validate_document(
    message_id: UUID, tenant_id: TenantId, document_id: DocumentId
) -> None:
    del message_id
    async with uow_factory(tenant_id) as uow:
        document = await uow.documents.get(document_id)
        if document is None:
            return
        if document.status is DocumentStatus.ANALYZED:
            return
        document.start_processing()
        await uow.documents.update(document)

    try:
        processed = await asyncio.to_thread(processor.process, document.object_key)
    except UploadValidationError as exc:
        async with uow_factory(tenant_id) as uow:
            failed = await uow.documents.get(document_id)
            if failed is not None and failed.status is DocumentStatus.PROCESSING:
                failed.mark_quality_failed()
                await uow.documents.update(failed)
                await uow.audits.append(
                    AuditEvent.create(
                        tenant_id=tenant_id,
                        actor_id="system:document-worker",
                        action="document.validation_failed",
                        aggregate_type="document",
                        aggregate_id=document_id,
                        trace_id="worker",
                        metadata={"reason_code": exc.code},
                    )
                )
                await _finalize_case_if_ready(uow, tenant_id, failed.analysis_case_id)
        return
    except Exception:
        logger.exception({"event": "document.processing_failed", "document_id": str(document_id)})
        async with uow_factory(tenant_id) as uow:
            failed = await uow.documents.get(document_id)
            if failed is not None and failed.status is DocumentStatus.PROCESSING:
                failed.mark_processing_failed()
                await uow.documents.update(failed)
                await _finalize_case_if_ready(uow, tenant_id, failed.analysis_case_id)
        raise

    async with uow_factory(tenant_id) as uow:
        current = await uow.documents.get(document_id)
        if current is None or current.status is DocumentStatus.ANALYZED:
            return
        current.mark_validated(
            sha256=processed.sha256,
            media_type=processed.media_type,
            page_count=processed.page_count,
        )
        current.record_analysis(processed.analysis)
        await uow.documents.update(current)
        await uow.audits.append(
            AuditEvent.create(
                tenant_id=tenant_id,
                actor_id="system:document-worker",
                action="document.analyzed",
                aggregate_type="document",
                aggregate_id=document_id,
                trace_id="worker",
                metadata={
                    "document_type": processed.analysis.document_type,
                    "model_version": processed.analysis.model_version,
                },
            )
        )
        await _finalize_case_if_ready(uow, tenant_id, current.analysis_case_id)


@dramatiq.actor(max_retries=8, min_backoff=2000, max_backoff=60000)
def process_analysis_case(message_id: str, tenant_id: str, analysis_case_id: str) -> None:
    asyncio.run(
        _process_analysis_case(
            UUID(message_id), TenantId(UUID(tenant_id)), AnalysisCaseId(UUID(analysis_case_id))
        )
    )


async def _process_analysis_case(
    message_id: UUID, tenant_id: TenantId, analysis_case_id: AnalysisCaseId
) -> None:
    del message_id
    async with uow_factory(tenant_id) as uow:
        await _finalize_case_if_ready(uow, tenant_id, analysis_case_id)


async def _finalize_case_if_ready(
    uow: UnitOfWork, tenant_id: TenantId, analysis_case_id: AnalysisCaseId
) -> bool:
    analysis_case = await uow.cases.get_for_update(analysis_case_id)
    if analysis_case is None or analysis_case.result is not None:
        return False
    if analysis_case.status is not AnalysisStatus.PROCESSING:
        return False
    documents = await uow.documents.list_for_case(analysis_case_id)
    pending = {
        DocumentStatus.AWAITING_UPLOAD,
        DocumentStatus.QUARANTINED,
        DocumentStatus.PROCESSING,
        DocumentStatus.READY_FOR_PROCESSING,
    }
    if any(document.status in pending for document in documents):
        return False
    result = evaluate_completeness(analysis_case.service_types, documents)
    analysis_case.record_result(result)
    await uow.cases.update(analysis_case)
    await uow.audits.append(
        AuditEvent.create(
            tenant_id=tenant_id,
            actor_id="system:analysis-worker",
            action="analysis_case.completed",
            aggregate_type="analysis_case",
            aggregate_id=analysis_case_id,
            trace_id="worker",
            metadata={"status": result.status, "rule_version": result.rule_version},
        )
    )
    await uow.outbox.add(
        OutboxEntry(
            id=uuid4(),
            tenant_id=tenant_id,
            topic="analysis.result.ready.v1",
            aggregate_id=analysis_case_id,
            payload={
                "analysis_case_id": str(analysis_case_id),
                "external_case_id": analysis_case.external_case_id,
                "integration_id": analysis_case.integration_id or "",
                "status": str(result.status),
                "rule_version": result.rule_version,
            },
            created_at=datetime.now(UTC),
        )
    )
    return True
