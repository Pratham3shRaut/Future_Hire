"""Resume Intelligence schemas (camelCase to match the frontend resume screen)."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import ConfigDict
from pydantic.alias_generators import to_camel

from app.features.dashboard.schemas import CamelModel
from app.models.enums import AnalysisStatus


class ResumeUploadOut(CamelModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)

    id: uuid.UUID
    version: int
    is_primary: bool
    file_name: str
    file_type: str
    created_at: datetime


class ResumeAnalysisOut(CamelModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)

    id: uuid.UUID
    resume_id: uuid.UUID
    status: AnalysisStatus
    ats: float | None = None
    keywords: float | None = None
    impact: float | None = None
    formatting: float | None = None
    matched: list[str] = []
    missing: list[str] = []
    recommendations: list[str] = []
