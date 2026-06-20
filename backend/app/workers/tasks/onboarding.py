"""Onboarding background pipeline.

When a user finishes onboarding, the API enqueues `run_onboarding_pipeline`,
which fans out the heavy AI analyses (resume, GitHub, Career GPS, Job Readiness,
Skill Gap, initial Roadmap) so the dashboard is populated without blocking the
request. Each step is idempotent and safe to retry.

The concrete engine implementations land in Phases 3-5; the orchestration shape
is defined here so the wiring is real from day one.
"""

from __future__ import annotations

import asyncio
import uuid

import structlog

from app.workers.celery_app import celery_app

logger = structlog.get_logger("worker.onboarding")


@celery_app.task(
    name="app.workers.tasks.onboarding.run_onboarding_pipeline",
    bind=True,
    max_retries=3,
    default_retry_delay=30,
)
def run_onboarding_pipeline(self, user_id: str) -> dict:
    """Synchronous Celery entrypoint that drives the async pipeline."""
    from app.features.onboarding.pipeline import run_pipeline

    try:
        return asyncio.run(run_pipeline(uuid.UUID(user_id)))
    except Exception as exc:  # pragma: no cover - retry path
        logger.exception("onboarding_pipeline_failed", user_id=user_id)
        raise self.retry(exc=exc) from exc
