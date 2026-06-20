"""Notification & scheduled-reminder tasks (email / in-app / push)."""

from __future__ import annotations

import structlog

from app.workers.celery_app import celery_app

logger = structlog.get_logger("worker.notifications")


@celery_app.task(name="app.workers.tasks.notifications.send_email")
def send_email(to: str, subject: str, body: str) -> bool:
    """Deliver a transactional email via SMTP (verification, reset, alerts)."""
    logger.info("email_send", to=to, subject=subject)
    # SMTP integration wired in the notification module; stubbed for now.
    return True


@celery_app.task(name="app.workers.tasks.notifications.send_roadmap_reminders")
def send_roadmap_reminders() -> int:
    """Beat task: nudge users with incomplete roadmap tasks for today."""
    logger.info("roadmap_reminders_run")
    return 0


@celery_app.task(name="app.workers.tasks.notifications.generate_weekly_missions")
def generate_weekly_missions() -> int:
    """Beat task: generate a fresh set of weekly missions for active users."""
    logger.info("weekly_missions_generated")
    return 0
