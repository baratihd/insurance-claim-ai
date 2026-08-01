# Insurance Claims AI

A privacy-first sidecar service for understanding health-claim documents. The
tenant remains the system of record for claims; this service receives only the
context and documents required to classify documents, extract their fields and
evaluate whether the document set is complete.

## Quick start

Requirements: Docker with Compose, or Python 3.12 and `uv`.

```bash
cp .env.sample .env
docker compose up -d postgres redis minio minio-init keycloak otel-collector
docker compose run --rm migrate
docker compose up --build api worker dispatcher
```

OpenAPI is available at `http://localhost:8000/docs`. The implementation and
integration contract are documented in
[`docs/foundation_and_claim_intake.md`](docs/foundation_and_claim_intake.md).

Useful local commands:

```bash
make install
make quality
make test
make run
```

No real health data, downloaded dataset assets or model artifacts may be
committed to this repository.
