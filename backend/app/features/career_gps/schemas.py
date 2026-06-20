"""Career GPS schemas (camelCase, chart-ready for the Career GPS screen)."""

from __future__ import annotations

from app.features.dashboard.schemas import CamelModel, PlacementProbabilityItem


class MilestoneItem(CamelModel):
    title: str
    eta_days: int
    done: bool = False


class CareerGPSOut(CamelModel):
    current_position: str | None = None
    target_position: str | None = None
    gap_percentage: float
    estimated_timeline_days: int
    recommended_actions: list[str] = []
    milestones: list[MilestoneItem] = []
    placement_probability: list[PlacementProbabilityItem] = []
    salary_current: str | None = None
    salary_projected: str | None = None
    salary_growth_pct: float | None = None
