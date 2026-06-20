"""Resume Intelligence API — backs the Resume screen.

Pipeline: Upload → Extract → Parse → Analyze → Store, with versioning.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import CurrentUser
from app.core.responses import APIResponse
from app.features.dashboard.pipeline import refresh_dashboard
from app.features.resume.repository import ResumeAnalysisRepository, ResumeUploadRepository
from app.features.resume.schemas import ResumeAnalysisOut, ResumeUploadOut
from app.features.resume.service import ResumeIntelligenceService
from app.models.intelligence import ResumeAnalysis

router = APIRouter(prefix="/resume", tags=["Resume Intelligence"])


def _analysis_out(a: ResumeAnalysis) -> ResumeAnalysisOut:
    return ResumeAnalysisOut(
        id=a.id,
        resume_id=a.resume_id,
        status=a.status,
        ats=a.ats_score,
        keywords=a.keyword_score,
        impact=a.impact_score,
        formatting=a.formatting_score,
        matched=a.matched_keywords or [],
        missing=a.missing_keywords or [],
        recommendations=a.recommendations or [],
    )


@router.post("/upload", response_model=APIResponse[ResumeUploadOut])
async def upload_resume(
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
    file: Annotated[UploadFile, File(...)],
):
    content = await file.read()
    upload = await ResumeIntelligenceService(db).upload(
        user.id,
        filename=file.filename or "resume",
        content=content,
        content_type=file.content_type or "application/octet-stream",
    )
    return APIResponse(data=ResumeUploadOut.model_validate(upload))


@router.post("/analyze", response_model=APIResponse[ResumeAnalysisOut])
async def analyze_resume(
    user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
    target_role: Annotated[str, Form()] = "Software Engineer",
):
    analysis = await ResumeIntelligenceService(db).analyze(user.id, target_role=target_role)
    # Resume analysis records skills + ATS; the dashboard reads from the engine
    # outputs, so refresh them here to populate Readiness / Career GPS / Skill Gap.
    await refresh_dashboard(db, user.id)
    return APIResponse(data=_analysis_out(analysis))


@router.get("/analysis", response_model=APIResponse[ResumeAnalysisOut])
async def latest_analysis(user: CurrentUser, db: Annotated[AsyncSession, Depends(get_db)]):
    analysis = await ResumeAnalysisRepository(db).latest_for_user(user.id)
    if not analysis:
        from app.core.exceptions import NotFoundError

        raise NotFoundError("No resume analysis yet. Upload and analyze a resume first.")
    return APIResponse(data=_analysis_out(analysis))


@router.get("/uploads", response_model=APIResponse[list[ResumeUploadOut]])
async def list_uploads(user: CurrentUser, db: Annotated[AsyncSession, Depends(get_db)]):
    uploads = await ResumeUploadRepository(db).list(user_id=user.id)
    return APIResponse(data=[ResumeUploadOut.model_validate(u) for u in uploads])
