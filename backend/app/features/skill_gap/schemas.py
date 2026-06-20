"""Skill Gap schemas (camelCase) — radar + gap rows for the Skill Gap screen."""

from __future__ import annotations

from app.features.dashboard.schemas import CamelModel, SkillRadarItem


class GapRow(CamelModel):
    skill: str
    importance: int  # 0-100
    difficulty: int | None = None  # 1-5, from the skill catalog; null if unknown
    learning_hours: int
    priority: str  # high | med | low


class SkillGapOut(CamelModel):
    target_role: str
    radar: list[SkillRadarItem]
    gaps: list[GapRow]
    current_skills: list[str] = []
    missing_skills: list[str] = []
    overall_match_pct: float
    summary: str | None = None
