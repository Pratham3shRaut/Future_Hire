"""Dashboard response schemas — camelCase to match the frontend mock-data
contract (see frontend `src/lib/mock-data.ts`).

A single `/dashboard` payload powers every widget on the main dashboard so the
SPA makes one request on load.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel


class CamelModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class UserWidget(CamelModel):
    name: str
    initials: str
    email: str
    level: int
    xp: int
    xp_to_next: int
    streak: int
    target_role: str | None = None
    expected_salary: str | None = None


class ReadinessWidget(CamelModel):
    score: int
    delta: int
    level: str
    days_to_target: int | None = None
    top_percentile: float | None = None


class PlacementProbabilityItem(CamelModel):
    role: str
    value: int
    color: str


class SalaryWidget(CamelModel):
    current: str | None = None
    projected: str | None = None
    growth: float | None = None


class SkillRadarItem(CamelModel):
    skill: str
    you: int
    peers: int | None = None  # real cohort average; null when no cohort yet


class RoadmapTaskItem(CamelModel):
    name: str
    duration: str | None = None
    priority: str


class RoadmapWeek(CamelModel):
    week: str
    title: str
    status: str
    tasks: list[RoadmapTaskItem]


class MissionItem(CamelModel):
    id: int | str
    name: str
    xp: int
    progress: int


class AchievementItem(CamelModel):
    name: str
    unlocked: bool


class DashboardResponse(CamelModel):
    user: UserWidget
    readiness: ReadinessWidget
    placement_probability: list[PlacementProbabilityItem]
    salary: SalaryWidget
    skill_radar: list[SkillRadarItem]
    roadmap: list[RoadmapWeek]
    missions: list[MissionItem]
    achievements: list[AchievementItem]
