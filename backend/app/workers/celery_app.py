"""Celery application — async background processing.

Queues:
  * ``ai``           — heavy LLM analyses (resume, GPS, readiness, interviews)
  * ``notifications`` — email/push delivery, reminders
  * ``default``      — everything else (snapshots, recompute jobs)

Beat schedules the recurring reminders and weekly mission generation.
"""

from __future__ import annotations

from celery import Celery
from celery.schedules import crontab

from app.core.config import settings

celery_app = Celery(
    "futurehire",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=[
        "app.workers.tasks.onboarding",
        "app.workers.tasks.notifications",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    task_default_queue="default",
    task_routes={
        "app.workers.tasks.onboarding.*": {"queue": "ai"},
        "app.workers.tasks.notifications.*": {"queue": "notifications"},
    },
    timezone="UTC",
)

celery_app.conf.beat_schedule = {
    "weekly-mission-generation": {
        "task": "app.workers.tasks.notifications.generate_weekly_missions",
        "schedule": crontab(day_of_week="mon", hour=6, minute=0),
    },
    "daily-roadmap-reminders": {
        "task": "app.workers.tasks.notifications.send_roadmap_reminders",
        "schedule": crontab(hour=9, minute=0),
    },
}
