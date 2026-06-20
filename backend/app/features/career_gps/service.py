"""Career GPS engine — maps a student's current position to their target role.

AI-first via the gateway. The deterministic fallback derives everything it can
from the user's *real* signals (resume/GitHub/skills + their stated expected
salary) and returns ``null``/empty for anything it cannot honestly compute —
no fabricated salary bands or placement numbers.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.gateway import ai_gateway
from app.core.exceptions import NotFoundError
from app.features.career_gps.schemas import CareerGPSOut
from app.models.career import CareerGPS, CareerGPSSnapshot
from app.models.user import User
from app.shared.profile_context import ProfileContext, build_profile_context

logger = structlog.get_logger("career_gps.service")

_PLACEMENT_COLORS = [
    "var(--color-success)",
    "var(--color-primary)",
    "var(--color-accent)",
    "var(--color-warning)",
]


class CareerGPSService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def generate(self, user: User) -> CareerGPS:
        ctx = await build_profile_context(self.session, user)
        try:
            data = await self._ai(ctx)
        except Exception as exc:
            logger.warning("career_gps_ai_failed_using_heuristic", error=str(exc))
            data = self._heuristic(ctx)

        gps = await self.session.scalar(
            select(CareerGPS).where(CareerGPS.user_id == user.id, CareerGPS.is_deleted.is_(False))
        )
        if gps is None:
            gps = CareerGPS(user_id=user.id)
            self.session.add(gps)

        for key, value in data.items():
            setattr(gps, key, value)
        await self.session.flush()

        self.session.add(
            CareerGPSSnapshot(
                career_gps_id=gps.id,
                user_id=user.id,
                captured_at=datetime.now(UTC),
                gap_percentage=gps.gap_percentage,
                payload=data,
            )
        )
        await self.session.commit()
        logger.info("career_gps_generated", user_id=str(user.id), gap=gps.gap_percentage)
        return gps

    async def get(self, user_id: uuid.UUID) -> CareerGPS:
        gps = await self.session.scalar(
            select(CareerGPS).where(CareerGPS.user_id == user_id, CareerGPS.is_deleted.is_(False))
        )
        if not gps:
            raise NotFoundError("Career GPS not generated yet.")
        return gps

    # ------------------------------------------------------------------ #
    async def _ai(self, ctx: ProfileContext) -> dict:
        if not ai_gateway.providers:
            return self._heuristic(ctx)
        result = await ai_gateway.complete_template(
            "career_gps",
            feature="career_gps",
            user_id=ctx.user_id,
            profile_summary=ctx.summary(),
            target_role=ctx.target_role,
            expected_salary=ctx.expected_salary or "unspecified",
        )
        d = result.json()
        base = self._heuristic(ctx)

        placement = d.get("placement_probability")
        if placement:
            placement = [
                {
                    "role": p["role"],
                    "value": int(p.get("value", 0)),
                    "color": _PLACEMENT_COLORS[i % 4],
                }
                for i, p in enumerate(placement)
            ]
        return {
            "current_position": d.get("current_position", base["current_position"]),
            "target_position": d.get("target_position", ctx.target_role),
            "gap_percentage": float(d.get("gap_percentage", base["gap_percentage"])),
            "estimated_timeline_days": int(
                d.get("estimated_timeline_days", base["estimated_timeline_days"])
            ),
            "recommended_actions": d.get("recommended_actions") or base["recommended_actions"],
            "milestones": d.get("milestones") or base["milestones"],
            "placement_probability": placement or base["placement_probability"],
            "salary_current": d.get("salary_current") or base["salary_current"],
            "salary_projected": d.get("salary_projected") or base["salary_projected"],
            "salary_growth_pct": d.get("salary_growth_pct", base["salary_growth_pct"]),
        }

    @staticmethod
    def _readiness(ctx: ProfileContext) -> float | None:
        """Average of the *available* real signals, or None if we have none."""
        signals: list[float] = []
        if ctx.resume_ats is not None:
            signals.append(ctx.resume_ats)
        if ctx.github_health is not None:
            signals.append(ctx.github_health)
        if ctx.skills:
            signals.append(min(100.0, len(ctx.skills) * 8.0))
        return round(sum(signals) / len(signals), 1) if signals else None

    def _heuristic(self, ctx: ProfileContext) -> dict:
        readiness = self._readiness(ctx)
        gap = round(100.0 - readiness, 1) if readiness is not None else 0.0
        timeline = int(max(14, min(180, gap * 1.6))) if readiness is not None else 0

        # Only assert a placement number for the target role, and only when we
        # have a real readiness signal to base it on.
        placement = (
            [{"role": ctx.target_role, "value": int(readiness), "color": _PLACEMENT_COLORS[0]}]
            if readiness is not None
            else []
        )
        # Actions come strictly from real resume gaps; no generic filler.
        actions = [f"Close gap on: {kw}" for kw in ctx.missing_keywords[:5]]
        milestones = (
            [
                {
                    "title": f"Interview-ready for {ctx.target_role}",
                    "eta_days": timeline,
                    "done": False,
                }
            ]
            if timeline
            else []
        )
        return {
            "current_position": f"Aspiring {ctx.target_role}",
            "target_position": ctx.target_role,
            "gap_percentage": gap,
            "estimated_timeline_days": timeline,
            "recommended_actions": actions,
            "milestones": milestones,
            "placement_probability": placement,
            "salary_current": None,  # unknown — never fabricated
            "salary_projected": ctx.expected_salary,  # real user input only
            "salary_growth_pct": None,
        }


def gps_to_out(gps: CareerGPS) -> CareerGPSOut:
    return CareerGPSOut(
        current_position=gps.current_position,
        target_position=gps.target_position,
        gap_percentage=gps.gap_percentage,
        estimated_timeline_days=gps.estimated_timeline_days,
        recommended_actions=gps.recommended_actions or [],
        milestones=gps.milestones or [],
        placement_probability=gps.placement_probability or [],
        salary_current=gps.salary_current,
        salary_projected=gps.salary_projected,
        salary_growth_pct=gps.salary_growth_pct,
    )
