"""Mock Interview schemas."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import Field

from app.features.dashboard.schemas import CamelModel
from app.models.enums import Difficulty, InterviewStatus, InterviewType


class StartInterviewRequest(CamelModel):
    interview_type: InterviewType
    topic: str | None = None
    difficulty: Difficulty = Difficulty.MEDIUM
    question_count: int = Field(default=5, ge=1, le=10)


class AnswerRequest(CamelModel):
    question_id: uuid.UUID
    answer_text: str = Field(min_length=1)


class QuestionOut(CamelModel):
    id: uuid.UUID
    order_index: int
    prompt: str
    category: str | None = None
    answered: bool = False
    score: float | None = None
    feedback: str | None = None


class InterviewOut(CamelModel):
    id: uuid.UUID
    interview_type: InterviewType
    topic: str | None = None
    difficulty: Difficulty
    status: InterviewStatus
    overall_score: float | None = None
    technical_score: float | None = None
    communication_score: float | None = None
    overall_rating: str | None = None
    feedback: str | None = None
    duration_seconds: int | None = None
    created_at: datetime
    questions: list[QuestionOut] = []


class InterviewSummary(CamelModel):
    id: uuid.UUID
    type: str
    score: float | None = None
    status: InterviewStatus
    created_at: datetime
    duration_seconds: int | None = None
