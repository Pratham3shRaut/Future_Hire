"""Skill Gap engine — current vs required skills for the target role.

No fabricated peer numbers: the ``peers`` series is the *real* average score of
other users in the cohort, per skill category. With no cohort yet, ``peers`` is
null (the radar shows only the user). ``difficulty`` comes from the skill
catalog. AI (via the gateway) enriches the analysis when a key is configured.
"""

from __future__ import annotations

import re
import uuid

import structlog
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.gateway import ai_gateway
from app.core.exceptions import NotFoundError
from app.models.career import SkillGapAnalysis
from app.models.enums import SkillCategory
from app.models.profile import Skill, UserSkill
from app.models.user import User
from app.shared.profile_context import build_profile_context

logger = structlog.get_logger("skill_gap.service")

# Canonical radar axes shown on the dashboard + skill-gap screens.
RADAR_AXES: list[tuple[str, SkillCategory]] = [
    ("Frontend", SkillCategory.FRONTEND),
    ("Backend", SkillCategory.BACKEND),
    ("DSA", SkillCategory.DSA),
    ("System Design", SkillCategory.SYSTEM_DESIGN),
    ("Cloud", SkillCategory.CLOUD),
    ("Communication", SkillCategory.COMMUNICATION),
]


class SkillGapService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def generate(self, user: User) -> SkillGapAnalysis:
        ctx = await build_profile_context(self.session, user)
        radar = await self._radar(user.id)
        difficulty = await self._category_difficulty()
        try:
            data = await self._ai(user, ctx, radar, difficulty)
        except Exception as exc:
            logger.warning("skill_gap_ai_failed_using_heuristic", error=str(exc))
            data = self._heuristic(
                ctx.target_role, radar, difficulty, ctx.skills, ctx.missing_keywords
            )

        analysis = SkillGapAnalysis(
            user_id=user.id,
            target_role=ctx.target_role,
            radar=data["radar"],
            gaps=data["gaps"],
            current_skills=data["current_skills"],
            missing_skills=data["missing_skills"],
            overall_match_pct=data["overall_match_pct"],
            summary=data["summary"],
        )
        self.session.add(analysis)
        await self.session.commit()
        logger.info("skill_gap_generated", user_id=str(user.id), match=analysis.overall_match_pct)
        return analysis

    async def latest(self, user_id: uuid.UUID) -> SkillGapAnalysis:
        row = await self.session.scalar(
            select(SkillGapAnalysis)
            .where(SkillGapAnalysis.user_id == user_id, SkillGapAnalysis.is_deleted.is_(False))
            .order_by(SkillGapAnalysis.created_at.desc())
        )
        if not row:
            raise NotFoundError("Skill gap analysis not generated yet.")
        return row

    # ------------------------------------------------------------------ #
    async def _radar(self, user_id: uuid.UUID) -> list[dict]:
        you_by_cat = await self._avg_scores_by_category(user_id=user_id)
        peers_by_cat = await self._avg_scores_by_category(exclude_user_id=user_id)
        radar = []
        for label, category in RADAR_AXES:
            you = round(you_by_cat.get(category, 0.0))
            peers = peers_by_cat.get(category)
            radar.append(
                {"skill": label, "you": you, "peers": round(peers) if peers is not None else None}
            )
        return radar

    async def _avg_scores_by_category(
        self, *, user_id: uuid.UUID | None = None, exclude_user_id: uuid.UUID | None = None
    ) -> dict[SkillCategory, float]:
        stmt = (
            select(Skill.category, func.avg(UserSkill.score))
            .join(Skill, Skill.id == UserSkill.skill_id)
            .where(UserSkill.is_deleted.is_(False))
            .group_by(Skill.category)
        )
        if user_id is not None:
            stmt = stmt.where(UserSkill.user_id == user_id)
        if exclude_user_id is not None:
            stmt = stmt.where(UserSkill.user_id != exclude_user_id)
        rows = (await self.session.execute(stmt)).all()
        return {cat: float(avg) for cat, avg in rows if avg is not None}

    async def _category_difficulty(self) -> dict[str, int]:
        """Average learning difficulty per category, from the real skill catalog."""
        rows = (
            await self.session.execute(
                select(Skill.category, func.avg(Skill.learning_difficulty))
                .where(Skill.is_deleted.is_(False))
                .group_by(Skill.category)
            )
        ).all()
        label_for = {cat: label for label, cat in RADAR_AXES}
        return {
            label_for[cat]: round(float(avg))
            for cat, avg in rows
            if avg is not None and cat in label_for
        }

    async def _ai(self, user: User, ctx, radar: list[dict], difficulty: dict[str, int]) -> dict:
        if not ai_gateway.providers:
            return self._heuristic(
                ctx.target_role, radar, difficulty, ctx.skills, ctx.missing_keywords
            )
        result = await ai_gateway.complete_template(
            "skill_gap",
            feature="skill_gap",
            user_id=user.id,
            target_role=ctx.target_role,
            current_skills=", ".join(ctx.skills) or "none",
        )
        d = result.json()
        base = self._heuristic(ctx.target_role, radar, difficulty, ctx.skills, ctx.missing_keywords)
        return {
            # Keep the real `you`/`peers` radar; let AI fill richer gap reasoning.
            "radar": base["radar"],
            "gaps": d.get("gaps") or base["gaps"],
            "current_skills": ctx.skills,
            "missing_skills": d.get("missing_skills") or base["missing_skills"],
            "overall_match_pct": float(d.get("overall_match_pct", base["overall_match_pct"])),
            "summary": d.get("summary") or base["summary"],
        }

    @staticmethod
    def _heuristic(
        target_role: str,
        radar: list[dict],
        difficulty: dict[str, int],
        skills: list[str],
        missing: list[str],
    ) -> dict:
        gaps = []
        for axis in radar:
            peers = axis["peers"]
            if peers is None:  # no cohort baseline → cannot assert a gap
                continue
            deficit = peers - axis["you"]
            if deficit <= 0:
                continue
            priority = "high" if deficit >= 25 else "med" if deficit >= 10 else "low"
            gaps.append(
                {
                    "skill": axis["skill"],
                    "importance": min(100, peers),
                    "difficulty": difficulty.get(axis["skill"]),
                    "learning_hours": int(deficit * 2),
                    "priority": priority,
                }
            )
        gaps.sort(key=lambda g: g["importance"], reverse=True)
        match = round(sum(a["you"] for a in radar) / (len(radar) or 1), 1)
        if gaps:
            summary = (
                f"You match {match}% of the typical {target_role} profile. "
                f"Biggest opportunity: {gaps[0]['skill']}."
            )
        elif any(a["peers"] is not None for a in radar):
            summary = f"You're at or above your cohort across tracked skills for {target_role}."
        else:
            summary = f"Add skills to your profile to benchmark against {target_role} peers."
        return {
            "radar": radar,
            "gaps": gaps,
            "current_skills": skills,
            "missing_skills": missing or [g["skill"] for g in gaps[:4]],
            "overall_match_pct": match,
            "summary": summary,
        }


def _as_int(v, default):
    """Coerce AI/heuristic output (floats, "40 hours", "80%") to int."""
    if v is None:
        return default
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, (int, float)):
        return int(round(v))
    if isinstance(v, str):
        m = re.search(r"-?\d+(?:\.\d+)?", v)
        if m:
            return int(round(float(m.group())))
    return default


_PRIORITY_IMPORTANCE = {"high": 85, "med": 55, "medium": 55, "low": 30}


def _clean_gap(g: dict) -> dict:
    """Make a stored gap row safe for the strict GapRow schema, since AI output
    for importance/learning_hours/difficulty is not guaranteed to be integers."""
    priority = str(g.get("priority") or "med")
    # AI often returns priority but not a numeric importance; derive one so the
    # Skill Gap bars vary instead of all defaulting to a flat 50.
    fallback_importance = _PRIORITY_IMPORTANCE.get(priority.strip().lower(), 50)
    importance = max(0, min(100, _as_int(g.get("importance"), fallback_importance)))
    learning_hours = max(0, _as_int(g.get("learning_hours"), 0))
    difficulty = _as_int(g.get("difficulty"), None) if g.get("difficulty") is not None else None
    if difficulty is not None:
        difficulty = max(1, min(5, difficulty))
    return {
        "skill": str(g.get("skill", "")),
        "importance": importance,
        "difficulty": difficulty,
        "learning_hours": learning_hours,
        "priority": priority,
    }


def to_out(a: SkillGapAnalysis):
    from app.features.skill_gap.schemas import GapRow, SkillGapOut, SkillRadarItem

    return SkillGapOut(
        target_role=a.target_role,
        radar=[SkillRadarItem(**r) for r in (a.radar or [])],
        gaps=[GapRow(**_clean_gap(g)) for g in (a.gaps or [])],
        current_skills=a.current_skills or [],
        missing_skills=a.missing_skills or [],
        overall_match_pct=a.overall_match_pct,
        summary=a.summary,
    )
