"""AI Project Generator schemas."""

from __future__ import annotations

import uuid

from app.features.dashboard.schemas import CamelModel
from app.models.enums import Difficulty


class ProjectOut(CamelModel):
    id: uuid.UUID
    title: str
    problem_statement: str | None = None
    impact: str | None = None
    features: list[str] = []
    tech_stack: list[str] = []
    deployment_plan: str | None = None
    difficulty: Difficulty
    estimated_duration: str | None = None
    is_saved: bool = False


class GenerateProjectsRequest(CamelModel):
    count: int = 3
    difficulty: Difficulty | None = None
