"""Deterministic, versioned treatment-document completeness policy."""

from collections.abc import Iterable

from claims_ai.core.models import (
    AnalysisResult,
    AnalysisStatus,
    Document,
    DocumentStatus,
    DocumentType,
    TreatmentServiceType,
)

RULE_VERSION = "health-completeness-1.0.0"
MIN_CLASSIFICATION_CONFIDENCE = 0.80

REQUIRED_DOCUMENTS: dict[TreatmentServiceType, frozenset[DocumentType]] = {
    TreatmentServiceType.PHARMACY: frozenset({DocumentType.PRESCRIPTION, DocumentType.INVOICE}),
    TreatmentServiceType.LABORATORY: frozenset(
        {DocumentType.PRESCRIPTION, DocumentType.INVOICE, DocumentType.LABORATORY_REPORT}
    ),
    TreatmentServiceType.IMAGING: frozenset(
        {DocumentType.PRESCRIPTION, DocumentType.INVOICE, DocumentType.IMAGING_REPORT}
    ),
}


def evaluate_completeness(
    service_types: Iterable[TreatmentServiceType],
    documents: Iterable[Document],
) -> AnalysisResult:
    required: set[DocumentType] = set()
    for service_type in service_types:
        required.update(REQUIRED_DOCUMENTS[service_type])

    identified: set[DocumentType] = set()
    uncertain: set[DocumentType] = set()
    quality_failed = False
    processing_failed = False
    unknown_evidence = False
    for document in documents:
        if document.status is DocumentStatus.QUALITY_FAILED:
            quality_failed = True
        if document.status in {
            DocumentStatus.PROCESSING_FAILED,
            DocumentStatus.VALIDATION_FAILED,
        }:
            processing_failed = True
        if document.analysis is None:
            continue
        document_type = document.analysis.document_type
        if document_type is DocumentType.UNKNOWN:
            unknown_evidence = True
            continue
        if document.analysis.classification_confidence >= MIN_CLASSIFICATION_CONFIDENCE:
            identified.add(document_type)
        else:
            uncertain.add(document_type)

    missing = required - identified - uncertain
    required_uncertain = required & uncertain
    if unknown_evidence and missing:
        required_uncertain.update(missing)
        missing.clear()
    if processing_failed:
        status = AnalysisStatus.MANUAL_REVIEW_REQUIRED
        reasons = ("DOCUMENT_PROCESSING_FAILED",)
    elif quality_failed:
        status = AnalysisStatus.RESUBMISSION_REQUIRED
        reasons = ("DOCUMENT_QUALITY_INSUFFICIENT",)
    elif required_uncertain:
        status = AnalysisStatus.UNCERTAIN
        reasons = ("REQUIRED_DOCUMENT_CLASSIFICATION_UNCERTAIN",)
    elif missing:
        status = AnalysisStatus.INCOMPLETE
        reasons = ("REQUIRED_DOCUMENTS_MISSING",)
    else:
        status = AnalysisStatus.COMPLETE
        reasons = ("REQUIRED_DOCUMENTS_IDENTIFIED",)

    return AnalysisResult(
        status=status,
        rule_version=RULE_VERSION,
        required_document_types=tuple(sorted(required, key=str)),
        identified_document_types=tuple(sorted(identified, key=str)),
        missing_document_types=tuple(sorted(missing, key=str)),
        uncertain_document_types=tuple(sorted(required_uncertain, key=str)),
        reason_codes=reasons,
    )
