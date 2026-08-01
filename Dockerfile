FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim AS builder
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy
WORKDIR /app
COPY pyproject.toml uv.lock* README.md ./
COPY src ./src
RUN uv sync --frozen --no-dev --no-editable || uv sync --no-dev --no-editable

FROM python:3.12-slim-bookworm AS runtime
RUN apt-get update \
    && apt-get install --no-install-recommends -y libgl1 libglib2.0-0 libmagic1 tesseract-ocr tesseract-ocr-fas \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --system claims \
    && useradd --system --gid claims --home-dir /app claims
WORKDIR /app
COPY --from=builder /app/.venv /app/.venv
COPY alembic.ini ./
COPY alembic ./alembic
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
USER claims
CMD ["uvicorn", "claims_ai.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
