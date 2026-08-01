"""Measurable OpenCV/Tesseract baseline for the first document vertical slice."""

from __future__ import annotations

import hashlib
import re
import socket
import struct
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import cv2
import fitz
import magic
import numpy as np
import pytesseract
from minio import Minio
from PIL import Image

from claims_ai.core.errors import UnsupportedDocument, UploadValidationError
from claims_ai.core.models import (
    BoundingBox,
    DocumentAnalysis,
    DocumentType,
    ExtractedField,
)

MODEL_VERSION = "tesseract-keyword-baseline-0.1.0"
ARTIFACT_CHECKSUM = hashlib.sha256(MODEL_VERSION.encode()).hexdigest()
SUPPORTED_MIME = {
    "application/pdf",
    "image/jpeg",
    "image/png",
    "image/tiff",
}


class MalwareScanner(Protocol):
    def scan(self, path: Path) -> bool: ...


class FakeMalwareScanner:
    """Local/test-only scanner; settings forbid it in staging/production."""

    def scan(self, path: Path) -> bool:
        return path.is_file()


class ClamAVScanner:
    """ClamAV INSTREAM adapter for non-local deployments."""

    def __init__(self, host: str, port: int, timeout_seconds: float = 30.0) -> None:
        self._host = host
        self._port = port
        self._timeout_seconds = timeout_seconds

    def scan(self, path: Path) -> bool:
        with socket.create_connection(
            (self._host, self._port), timeout=self._timeout_seconds
        ) as connection:
            connection.sendall(b"zINSTREAM\0")
            with path.open("rb") as content:
                while chunk := content.read(1024 * 1024):
                    connection.sendall(struct.pack("!I", len(chunk)))
                    connection.sendall(chunk)
            connection.sendall(struct.pack("!I", 0))
            response = connection.recv(4096)
        return response.rstrip(b"\0").endswith(b"OK")


@dataclass(frozen=True, slots=True)
class ProcessedDocument:
    sha256: str
    media_type: str
    page_count: int
    analysis: DocumentAnalysis


class BaselineDocumentProcessor:
    def __init__(
        self,
        *,
        minio: Minio,
        bucket: str,
        malware_scanner: MalwareScanner,
        maximum_bytes: int,
        maximum_pages: int,
        maximum_pixels: int,
    ) -> None:
        self._minio = minio
        self._bucket = bucket
        self._malware_scanner = malware_scanner
        self._maximum_bytes = maximum_bytes
        self._maximum_pages = maximum_pages
        self._maximum_pixels = maximum_pixels

    def process(self, object_key: str) -> ProcessedDocument:
        with tempfile.NamedTemporaryFile(prefix="claims-ai-", delete=True) as temporary:
            digest = hashlib.sha256()
            size = 0
            response = self._minio.get_object(self._bucket, object_key)
            try:
                while chunk := response.read(1024 * 1024):
                    size += len(chunk)
                    if size > self._maximum_bytes:
                        raise UploadValidationError("Uploaded object exceeds maximum size")

                    digest.update(chunk)
                    temporary.write(chunk)
            finally:
                response.close()
                response.release_conn()

            temporary.flush()
            path = Path(temporary.name)
            if not self._malware_scanner.scan(path):
                raise UploadValidationError("Malware scanner rejected the document")

            media_type = str(magic.from_file(path, mime=True))
            if media_type not in SUPPORTED_MIME:
                raise UnsupportedDocument("Actual file type is not supported")

            pages = self._load_pages(path, media_type)
            texts: list[str] = []
            quality_scores: list[float] = []
            dimensions: list[tuple[int, int]] = []

            for page in pages:
                quality_scores.append(self._quality_score(page))
                height, width = page.shape[:2]
                dimensions.append((width, height))
                texts.append(pytesseract.image_to_string(page, lang="fas+eng"))

            quality = min(quality_scores, default=0.0)
            if quality < 0.25:
                raise UploadValidationError("Document quality is too low for safe analysis")

            joined_text = "\n".join(texts)
            document_type, confidence, reasons = classify_document(joined_text)
            fields = extract_fields(joined_text, dimensions[0] if dimensions else (0, 0))

            return ProcessedDocument(
                sha256=digest.hexdigest(),
                media_type=media_type,
                page_count=len(pages),
                analysis=DocumentAnalysis(
                    document_type=document_type,
                    classification_confidence=confidence,
                    fields=fields,
                    provider_name="tesseract-opencv",
                    model_version=MODEL_VERSION,
                    artifact_checksum=ARTIFACT_CHECKSUM,
                    quality_score=quality,
                    reason_codes=reasons,
                ),
            )

    def _load_pages(self, path: Path, media_type: str) -> list[np.ndarray]:
        if media_type == "application/pdf":
            pdf = fitz.open(path)
            try:
                if len(pdf) > self._maximum_pages:
                    raise UploadValidationError("PDF exceeds maximum page count")
                pages = []
                for pdf_page in pdf:
                    pixmap = pdf_page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5), alpha=False)
                    page = np.frombuffer(pixmap.samples, dtype=np.uint8).reshape(
                        pixmap.height, pixmap.width, pixmap.n
                    )
                    pages.append(cv2.cvtColor(page, cv2.COLOR_RGB2BGR))
                return pages
            finally:
                pdf.close()
        with Image.open(path) as image:
            width, height = image.size
            if width * height > self._maximum_pixels:
                raise UploadValidationError("Image exceeds maximum pixel count")
            frame_count = getattr(image, "n_frames", 1)
            if frame_count > self._maximum_pages:
                raise UploadValidationError("Image exceeds maximum frame count")
            pages = []
            for frame in range(frame_count):
                image.seek(frame)
                rgb = np.asarray(image.convert("RGB"))
                pages.append(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))
            return pages

    @staticmethod
    def _quality_score(page: np.ndarray) -> float:
        gray = cv2.cvtColor(page, cv2.COLOR_BGR2GRAY)
        blur = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        brightness = float(gray.mean())
        blur_score = min(blur / 250.0, 1.0)
        exposure_score = max(0.0, 1.0 - abs(brightness - 150.0) / 150.0)
        return round((blur_score * 0.7) + (exposure_score * 0.3), 4)


CLASSIFICATION_KEYWORDS: tuple[tuple[DocumentType, tuple[str, ...]], ...] = (
    (DocumentType.LABORATORY_REPORT, ("آزمایش", "laboratory", "lab result", "cbc")),
    (DocumentType.IMAGING_REPORT, ("رادیولوژی", "سونوگرافی", "ام آر آی", "radiology", "imaging")),
    (DocumentType.PRESCRIPTION, ("نسخه", "پزشک", "prescription", "dosage")),
    (DocumentType.RECEIPT, ("رسید", "پرداخت", "receipt", "paid")),
    (DocumentType.INVOICE, ("فاکتور", "صورتحساب", "invoice", "total amount")),
)


def classify_document(text: str) -> tuple[DocumentType, float, tuple[str, ...]]:
    normalized = text.casefold()
    scores = [
        (document_type, sum(keyword in normalized for keyword in keywords))
        for document_type, keywords in CLASSIFICATION_KEYWORDS
    ]
    document_type, score = max(scores, key=lambda item: item[1])
    if score == 0:
        return DocumentType.UNKNOWN, 0.2, ("NO_CLASSIFICATION_KEYWORD",)
    confidence = min(0.70 + (score * 0.10), 0.98)
    return document_type, confidence, ("KEYWORD_BASELINE_MATCH",)


PERSIAN_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
FIELD_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "invoice_number",
        re.compile(r"(?:invoice|factor|فاکتور|شماره)\s*[:#-]?\s*([A-Z0-9-]{3,})", re.I),
    ),
    ("total_amount", re.compile(r"(?:total|مبلغ\s*(?:کل)?)\s*[:#-]?\s*([\d,٬،]{3,})", re.I)),
    ("national_id", re.compile(r"\b(\d{10})\b")),
    ("date", re.compile(r"\b(\d{4}[/-]\d{1,2}[/-]\d{1,2})\b")),
)


def extract_fields(text: str, dimensions: tuple[int, int]) -> tuple[ExtractedField, ...]:
    normalized_text = text.translate(PERSIAN_DIGITS)
    width, height = dimensions
    fields: list[ExtractedField] = []
    for name, pattern in FIELD_PATTERNS:
        match = pattern.search(normalized_text)
        if match is None:
            continue
        raw = match.group(1)
        normalized: str | int = raw
        if name == "total_amount":
            normalized = int(re.sub(r"\D", "", raw))
        fields.append(
            ExtractedField(
                name=name,
                raw_value=raw,
                normalized_value=normalized,
                confidence=0.72,
                page_number=1,
                bounding_box=BoundingBox(0, 0, width, height),
                evidence="page_1_baseline_match",
            )
        )
    return tuple(fields)
