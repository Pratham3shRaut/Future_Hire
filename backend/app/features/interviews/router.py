"""Mock Interview Center API."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import CurrentUser
from app.core.responses import APIResponse
from app.features.interviews.schemas import (
    AnswerRequest,
    InterviewOut,
    InterviewSummary,
    QuestionOut,
    StartInterviewRequest,
)
from app.features.interviews.service import InterviewService
from app.models.interview import MockInterview

router = APIRouter(prefix="/interviews", tags=["Mock Interviews"])


def _svc(db: Annotated[AsyncSession, Depends(get_db)]) -> InterviewService:
    return InterviewService(db)


Svc = Annotated[InterviewService, Depends(_svc)]


def _out(iv: MockInterview) -> InterviewOut:
    return InterviewOut(
        id=iv.id,
        interview_type=iv.interview_type,
        topic=iv.topic,
        difficulty=iv.difficulty,
        status=iv.status,
        overall_score=iv.overall_score,
        technical_score=iv.technical_score,
        communication_score=iv.communication_score,
        overall_rating=iv.overall_rating,
        feedback=iv.feedback,
        duration_seconds=iv.duration_seconds,
        created_at=iv.created_at,
        questions=[
            QuestionOut(
                id=q.id,
                order_index=q.order_index,
                prompt=q.prompt,
                category=q.category,
                answered=q.response is not None,
                score=q.response.score if q.response else None,
                feedback=q.response.feedback if q.response else None,
            )
            for q in sorted(iv.questions, key=lambda q: q.order_index)
        ],
    )


@router.get("", response_model=APIResponse[list[InterviewSummary]])
async def history(user: CurrentUser, svc: Svc):
    rows = await svc.history(user.id)
    return APIResponse(
        data=[
            InterviewSummary(
                id=iv.id,
                type=f"{iv.interview_type.value} — {iv.topic}"
                if iv.topic
                else iv.interview_type.value,
                score=iv.overall_score,
                status=iv.status,
                created_at=iv.created_at,
                duration_seconds=iv.duration_seconds,
            )
            for iv in rows
        ]
    )


@router.post(
    "/start", response_model=APIResponse[InterviewOut], status_code=status.HTTP_201_CREATED
)
async def start_interview(payload: StartInterviewRequest, user: CurrentUser, svc: Svc):
    interview = await svc.start(user.id, payload)
    return APIResponse(data=_out(interview))


@router.get("/{interview_id}", response_model=APIResponse[InterviewOut])
async def get_interview(interview_id: uuid.UUID, user: CurrentUser, svc: Svc):
    return APIResponse(data=_out(await svc.get(user.id, interview_id)))


@router.post("/{interview_id}/answer", response_model=APIResponse[QuestionOut])
async def answer_question(
    interview_id: uuid.UUID, payload: AnswerRequest, user: CurrentUser, svc: Svc
):
    resp = await svc.answer(user.id, interview_id, payload.question_id, payload.answer_text)
    return APIResponse(
        data=QuestionOut(
            id=payload.question_id,
            order_index=0,
            prompt="",
            answered=True,
            score=resp.score,
            feedback=resp.feedback,
        )
    )


@router.post("/{interview_id}/complete", response_model=APIResponse[InterviewOut])
async def complete_interview(interview_id: uuid.UUID, user: CurrentUser, svc: Svc):
    return APIResponse(data=_out(await svc.complete(user.id, interview_id)))
