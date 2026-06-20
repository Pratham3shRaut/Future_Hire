"""Dashboard analysis pipeline.

Chains the three engines that populate the dashboard widgets — Skill Gap →
Career GPS → Job Readiness — in dependency order. Uploading/analyzing a resume
records skills and an ATS score, but the dashboard reads from these engine
outputs; without running them the dashboard stays at zero. This orchestrator is
the single entry point that refreshes them.

Each engine is best-effort: a failure in one is logged and does not abort the
rest, so a partial dashboard still beats a blank one.
"""

from __future__ import annotations

import uuid

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.features.auth.repository import UserRepository
from app.features.career_gps.service import CareerGPSService
from app.features.readiness.service import JobReadinessService
from app.features.skill_gap.service import SkillGapService

logger = structlog.get_logger("dashboard.pipeline")


async def refresh_dashboard(session: AsyncSession, user_id: uuid.UUID) -> None:
    """Recompute the engines behind the dashboard for ``user_id``.

    Order matters: Career GPS reads nothing from the others, Job Readiness
    reads Career GPS (for days-to-target), and Skill Gap feeds the radar — so
    we run Skill Gap and Career GPS first, then readiness last.
    """
    user = await UserRepository(session).get_with_profile(user_id)
    if user is None:
        logger.warning("dashboard_refresh_no_user", user_id=str(user_id))
        return

    for label, run in (
        ("skill_gap", lambda: SkillGapService(session).generate(user)),
        ("career_gps", lambda: CareerGPSService(session).generate(user)),
        ("readiness", lambda: JobReadinessService(session).compute(user_id)),
    ):
        try:
            await run()
        except Exception as exc:  # noqa: BLE001 — best-effort; one failure can't abort the rest
            logger.warning("dashboard_refresh_engine_failed", engine=label, error=str(exc))

    logger.info("dashboard_refreshed", user_id=str(user_id))
