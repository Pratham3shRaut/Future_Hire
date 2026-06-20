"""Mock Interview service — AI generates questions and grades answers.

Scores are real (averaged from per-answer AI grades). Anything we cannot
measure (e.g. a separate communication score) is left null rather than invented.
Requires an AI key.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.ai.gateway import ai_gateway
from app.core.exceptions import BusinessRuleError, NotFoundError
from app.features.interviews.schemas import StartInterviewRequest
from app.models.enums import InterviewStatus
from app.models.interview import InterviewQuestion, InterviewResponse, MockInterview

logger = structlog.get_logger("interviews.service")


class InterviewService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def start(self, user_id: uuid.UUID, req: StartInterviewRequest) -> MockInterview:
        if not ai_gateway.providers:
            raise BusinessRuleError(
                "Mock interviews need an AI key. Add GEMINI_API_KEY to enable them."
            )
        result = await ai_gateway.complete_template(
            "interview_question_gen",
            feature="interview_question_gen",
            user_id=user_id,
            interview_type=req.interview_type.value,
            topic=req.topic or req.interview_type.value,
            difficulty=req.difficulty.value,
            count=req.question_count,
        )
        questions = result.json().get("questions", [])
        if not questions:
            raise BusinessRuleError("AI did not return any questions; try again.")

        interview = MockInterview(
            user_id=user_id,
            interview_type=req.interview_type,
            topic=req.topic,
            difficulty=req.difficulty,
            status=InterviewStatus.IN_PROGRESS,
            started_at=datetime.now(UTC),
        )
        self.session.add(interview)
        await self.session.flush()
        for i, q in enumerate(questions):
            self.session.add(
                InterviewQuestion(
                    interview_id=interview.id,
                    order_index=i,
                    prompt=q.get("prompt", ""),
                    category=q.get("category"),
                    expected_points=q.get("expected_points"),
                )
            )
        await self.session.commit()
        return await self.get(user_id, interview.id)

    async def answer(
        self, user_id: uuid.UUID, interview_id: uuid.UUID, question_id: uuid.UUID, text: str
    ) -> InterviewResponse:
        interview = await self.get(user_id, interview_id)
        question = next((q for q in interview.questions if q.id == question_id), None)
        if question is None:
            raise NotFoundError("Question not found in this interview.")

        score: float | None = None
        feedback: str | None = None
        if ai_gateway.providers:
            graded = await ai_gateway.complete_template(
                "interview_grade",
                feature="interview_grade",
                user_id=user_id,
                question=question.prompt,
                answer=text,
            )
            d = graded.json()
            score = float(d.get("score", 0))
            feedback = d.get("feedback")

        existing = await self.session.scalar(
            select(InterviewResponse).where(
                InterviewResponse.question_id == question_id,
                InterviewResponse.is_deleted.is_(False),
            )
        )
        if existing:
            existing.answer_text, existing.score, existing.feedback = text, score, feedback
            response = existing
        else:
            response = InterviewResponse(
                question_id=question_id,
                user_id=user_id,
                answer_text=text,
                score=score,
                feedback=feedback,
            )
            self.session.add(response)
        await self.session.commit()
        return response

    async def complete(self, user_id: uuid.UUID, interview_id: uuid.UUID) -> MockInterview:
        interview = await self.get(user_id, interview_id)
        scores = [
            q.response.score
            for q in interview.questions
            if q.response and q.response.score is not None
        ]
        overall = round(sum(scores) / len(scores), 1) if scores else None
        interview.overall_score = overall
        interview.technical_score = overall  # graded dimension we actually measured
        interview.overall_rating = _rating(overall)
        interview.status = InterviewStatus.COMPLETED
        interview.completed_at = datetime.now(UTC)
        if interview.started_at:
            interview.duration_seconds = int(
                (interview.completed_at - interview.started_at).total_seconds()
            )
        await self.session.commit()
        return await self.get(user_id, interview_id)

    async def get(self, user_id: uuid.UUID, interview_id: uuid.UUID) -> MockInterview:
        interview = await self.session.scalar(
            select(MockInterview)
            .where(
                MockInterview.id == interview_id,
                MockInterview.user_id == user_id,
                MockInterview.is_deleted.is_(False),
            )
            .options(selectinload(MockInterview.questions).selectinload(InterviewQuestion.response))
        )
        if not interview:
            raise NotFoundError("Interview not found.")
        return interview

    async def history(self, user_id: uuid.UUID) -> list[MockInterview]:
        rows = (
            (
                await self.session.execute(
                    select(MockInterview)
                    .where(MockInterview.user_id == user_id, MockInterview.is_deleted.is_(False))
                    .order_by(MockInterview.created_at.desc())
                    .limit(25)
                )
            )
            .scalars()
            .all()
        )
        return list(rows)


def _rating(score: float | None) -> str | None:
    if score is None:
        return None
    if score >= 80:
        return "Strong"
    if score >= 60:
        return "Solid"
    return "Needs work"
