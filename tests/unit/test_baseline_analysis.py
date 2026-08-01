from claims_ai.core.models import DocumentType
from claims_ai.infra.document_analysis import classify_document, extract_fields


def test_classifier_recognizes_persian_prescription() -> None:
    document_type, confidence, reasons = classify_document("نسخه پزشک و مقدار مصرف دارو")

    assert document_type is DocumentType.PRESCRIPTION
    assert confidence >= 0.8
    assert reasons == ("KEYWORD_BASELINE_MATCH",)


def test_extractor_normalizes_persian_amount_digits() -> None:
    fields = extract_fields("مبلغ کل: \u06f1\u06f2\u06f5,\u06f0\u06f0\u06f0", (1000, 800))

    total = next(item for item in fields if item.name == "total_amount")
    assert total.normalized_value == 125000
    assert total.bounding_box is not None
