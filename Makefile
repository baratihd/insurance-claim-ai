.PHONY: install format lint typecheck quality test run worker migrate compose-up compose-down lock

install:
	uv sync --all-groups

format:
	uv run ruff format .
	uv run ruff check --fix .

lint:
	uv run ruff format --check .
	uv run ruff check .

typecheck:
	uv run mypy

quality: lint typecheck test

test:
	uv run pytest --cov --cov-report=term-missing -m "not integration and not e2e"

run:
	uv run uvicorn claims_ai.api.main:app --reload

worker:
	uv run dramatiq claims_ai.infra.queue.actors

migrate:
	uv run alembic upgrade head

compose-up:
	docker compose up --build -d

compose-down:
	docker compose down

lock:
	uv lock
