"""Job Application Tracker schemas (Kanban board)."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import Field

from app.features.dashboard.schemas import CamelModel
from app.models.enums import ApplicationStage


class ApplicationCreate(CamelModel):
    company: str = Field(min_length=1, max_length=255)
    role: str = Field(min_length=1, max_length=255)
    stage: ApplicationStage = ApplicationStage.WISHLIST
    salary: str | None = None
    location: str | None = None
    job_url: str | None = None
    fit_score: float | None = Field(default=None, ge=0, le=100)
    notes: str | None = None


class ApplicationUpdate(CamelModel):
    company: str | None = None
    role: str | None = None
    stage: ApplicationStage | None = None
    salary: str | None = None
    location: str | None = None
    job_url: str | None = None
    fit_score: float | None = Field(default=None, ge=0, le=100)
    interview_stage: str | None = None
    offer_deadline: str | None = None
    rejection_reason: str | None = None
    notes: str | None = None
    order_index: int | None = None


class ApplicationOut(CamelModel):
    id: uuid.UUID
    company: str
    role: str
    stage: ApplicationStage
    salary: str | None = None
    location: str | None = None
    job_url: str | None = None
    fit_score: float | None = None
    interview_stage: str | None = None
    offer_deadline: str | None = None
    rejection_reason: str | None = None
    notes: str | None = None
    order_index: int
    applied_at: datetime | None = None
    created_at: datetime


class ApplicationBoard(CamelModel):
    wishlist: list[ApplicationOut] = []
    applied: list[ApplicationOut] = []
    interviewing: list[ApplicationOut] = []
    offer: list[ApplicationOut] = []
    rejected: list[ApplicationOut] = []
    counts: dict[str, int] = {}
