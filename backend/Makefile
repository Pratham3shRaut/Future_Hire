.PHONY: help install dev run worker beat lint format typecheck test migrate revision up down logs

help:
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN{FS=":.*?## "}{printf "\033[36m%-14s\033[0m %s\n", $$1, $$2}'

install: ## Install runtime + dev dependencies
	pip install -r requirements-dev.txt

run: ## Run API locally (reload)
	uvicorn app.main:app --reload --port 8000

worker: ## Run a Celery worker
	celery -A app.workers.celery_app worker --loglevel=INFO -Q default,ai,notifications

beat: ## Run Celery beat
	celery -A app.workers.celery_app beat --loglevel=INFO

lint: ## Ruff lint
	ruff check app tests

format: ## Ruff format
	ruff format app tests

typecheck: ## mypy
	mypy app

test-db: ## Start a throwaway Postgres for the test suite (port 5433)
	docker run -d --rm --name fh-test-pg \
		-e POSTGRES_USER=futurehire -e POSTGRES_PASSWORD=futurehire -e POSTGRES_DB=futurehire \
		-p 127.0.0.1:5433:5432 postgres:16-alpine
	@sleep 4 && docker exec fh-test-pg psql -U futurehire -d futurehire -c "CREATE DATABASE futurehire_test;" || true

test: ## Run the test suite with coverage (needs `make test-db` or TEST_DATABASE_URL)
	TEST_DATABASE_URL=postgresql+asyncpg://futurehire:futurehire@127.0.0.1:5433/futurehire_test pytest

test-unit: ## Fast unit tests only (no services)
	pytest -m unit

migrate: ## Apply migrations
	alembic upgrade head

revision: ## Autogenerate a migration (make revision m="message")
	alembic revision --autogenerate -m "$(m)"

up: ## Start full stack
	docker compose up --build -d

down: ## Stop stack
	docker compose down

logs: ## Tail API logs
	docker compose logs -f api
