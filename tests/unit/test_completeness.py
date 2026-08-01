from uuid import uuid4

import pytest

from claims_ai.core.completeness import evaluate_completeness
from claims_ai.core.errors import InvalidStateTransition
from claims_ai.core.models import (
    AnalysisStatus,
    Document,
    DocumentAnalysis,
    DocumentId,
    DocumentStatus,
    DocumentType,
    TenantId,
    TreatmentServiceType,
)


def document(document_type: DocumentType, confidence: float = 0.95) -> Document:
    item = Document(
        id=DocumentId(uuid4()),
        tenant_id=TenantId(uuid4()),
        analysis_case_id=uuid4(),  # type: ignore[arg-type]
        object_key=f"test/{uuid4()}",
        declared_media_type="image/png",
        declared_size_bytes=100,
        status=DocumentStatus.READY_FOR_PROCESSING,
    )
    item.record_analysis(
        DocumentAnalysis(
            document_type=document_type,
            classification_confidence=confidence,
            fields=(),
            provider_name="fake",
            model_version="1",
            artifact_checksum="0" * 64,
            quality_score=1,
        )
    )
    return item


def test_pharmacy_case_is_complete_with_prescription_and_invoice() -> None:
    result = evaluate_completeness(
        [TreatmentServiceType.PHARMACY],
        [document(DocumentType.PRESCRIPTION), document(DocumentType.INVOICE)],
    )

    assert result.status is AnalysisStatus.COMPLETE
    assert result.missing_document_types == ()


def test_required_low_confidence_document_is_uncertain() -> None:
    result = evaluate_completeness(
        [TreatmentServiceType.PHARMACY],
        [document(DocumentType.PRESCRIPTION, 0.5), document(DocumentType.INVOICE)],
    )

    assert result.status is AnalysisStatus.UNCERTAIN
    assert result.uncertain_document_types == (DocumentType.PRESCRIPTION,)


def test_missing_report_is_reported_for_laboratory() -> None:
    result = evaluate_completeness(
        [TreatmentServiceType.LABORATORY],
        [document(DocumentType.PRESCRIPTION), document(DocumentType.INVOICE)],
    )

    assert result.status is AnalysisStatus.INCOMPLETE
    assert result.missing_document_types == (DocumentType.LABORATORY_REPORT,)


def test_unknown_document_makes_missing_requirements_uncertain() -> None:
    result = evaluate_completeness(
        [TreatmentServiceType.PHARMACY],
        [document(DocumentType.UNKNOWN, 0.2)],
    )

    assert result.status is AnalysisStatus.UNCERTAIN
    assert result.missing_document_types == ()
    assert set(result.uncertain_document_types) == {
        DocumentType.PRESCRIPTION,
        DocumentType.INVOICE,
    }


def test_invalid_document_transition_is_rejected() -> None:
    item = document(DocumentType.INVOICE)

    with pytest.raises(InvalidStateTransition):
        item.confirm_upload()
