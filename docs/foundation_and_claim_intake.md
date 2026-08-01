# Insurance Claims AI — Foundation and Claim Intake

## Product boundary

This project does **not** implement a claims service. The tenant's claims
platform remains the system of record and owns claim lifecycle, policy rules,
payment and the final human decision. This service is a sidecar document
analysis capability. It receives a tenant-scoped external case reference, the
minimum treatment context required for analysis, and documents.

The service provides decision-support evidence only. `COMPLETE` means that the
required documents were identified with sufficient confidence; it never means
that a claim is approved, payable or medically valid.

## Primary capabilities

The first product priority is an end-to-end vertical slice for:

1. image and PDF quality validation;
2. health-document type classification;
3. document-specific field extraction with confidence and evidence;
4. versioned completeness rules based on treatment service type;
5. explicit missing, uncertain and low-quality results;
6. an auditable response to the tenant through polling and versioned events.

The initial treatment services are pharmacy, laboratory and imaging. Initial
document types are prescription, invoice, receipt, laboratory report and
imaging report.

## Processing flow

```text
Tenant claims service
  -> create AnalysisCase with external_case_id and treatment context
  -> register/upload tenant-scoped documents
  -> request asynchronous processing
  -> quality -> OCR -> classification -> extraction -> completeness
  -> poll the result or consume a versioned integration event
```

Terminal decision-support states are:

- `COMPLETE`: required documents have sufficient classification confidence.
- `INCOMPLETE`: one or more required document types are missing.
- `UNCERTAIN`: required evidence may exist but confidence is below threshold.
- `RESUBMISSION_REQUIRED`: document quality is insufficient.
- `MANUAL_REVIEW_REQUIRED`: automation cannot safely produce a firm result.
- `PROCESSING_FAILED`: a technical failure exhausted its retry policy.

## Architecture

The modular monolith uses four packages under `src/claims_ai`:

- `core`: framework-independent analysis entities, states and completeness rules.
- `apps`: use cases, ports, authorization and transaction orchestration.
- `infra`: PostgreSQL, MinIO, Redis/Dramatiq, OIDC, OCR and telemetry adapters.
- `api`: FastAPI schemas, dependencies, routers and error translation.

Dependencies point inward: `core <- apps <- infra/api`. Infrastructure is wired
only by API and worker composition roots. React/Next.js and a review UI are
explicitly deferred.

## API contract

- `POST /v1/analysis-cases`
- `GET /v1/analysis-cases/{analysis_id}`
- `POST /v1/analysis-cases/{analysis_id}/documents`
- `POST /v1/analysis-cases/{analysis_id}/documents/{document_id}/complete`
- `POST /v1/analysis-cases/{analysis_id}/process`
- `GET /v1/analysis-cases/{analysis_id}/result`
- `GET /v1/analysis-cases/{analysis_id}/documents`
- `GET /v1/analysis-cases/{analysis_id}/documents/{document_id}`
- `GET /v1/audit-events`

Writes require `Idempotency-Key`. Processing endpoints return `202 Accepted`.
Tenant and actor identity are derived only from validated OIDC claims. Outbound
notifications are written as `analysis.result.ready.v1` records to the internal
`claims_ai.integration_events` Redis Stream and carry the preconfigured
`integration_id`; arbitrary callback URLs are not accepted. Consumers retrieve
the full evidence from the result endpoint.

The result endpoint is an aggregate containing completeness plus every document
analysis. Every document analysis includes type and field confidence, evidence, provider/model
version and artifact checksum. Completeness results include the rule version,
required, identified, missing and uncertain types, plus stable reason codes.

## Data and model boundary

Dataset images and model artifacts are ignored by Git. Dataset manifests are
JSONL records containing `asset_id`, object path, SHA-256, source URL, license,
synthetic flag, document type, language, page count, labels and a source/template
grouping key. Only synthetic or demonstrably licensed public material is
accepted in this phase.

OCR, classification and extraction are ports. The initial concrete baseline is
Tesseract/OpenCV plus deterministic keyword/regular-expression logic. It is a
measurable baseline, not a production accuracy claim. DVC, MLflow and model
training remain deferred until the corpus and label coverage are reviewed.

## Operational and safety invariants

- PostgreSQL row-level security and repository filters isolate tenants.
- Uploads use server-generated object keys and remain quarantined until checked.
- Durable work uses a transactional outbox and idempotent Dramatiq consumers.
- Audit events are append-only; PII and document contents never enter telemetry.
- No output can approve, reject or calculate payment for a claim.
- Low-confidence or unsupported results route to uncertainty/manual review.
