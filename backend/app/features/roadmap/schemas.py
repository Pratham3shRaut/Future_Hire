"""Roadmap schemas (camelCase) — timeline cards for the Roadmap screen."""

from __future__ import annotations

import uuid

from app.features.dashboard.schemas import CamelModel, RoadmapWeek


class RoadmapOut(CamelModel):
    id: uuid.UUID
    title: str
    horizon: str
    target_role: str | None = None
    progress_pct: float
    estimated_outcome: str | None = None
    weeks: list[RoadmapWeek]


class TaskToggleRequest(CamelModel):
    completed: bool = True
