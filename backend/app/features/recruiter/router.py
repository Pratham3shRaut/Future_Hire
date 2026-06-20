"""Recruiter Simulation API — AI screens the user as a Startup / MNC / FAANG
recruiter. No fabricated scores: requires an AI key.
"""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.gateway import ai_gateway
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.exceptions import BusinessRuleError
from app.core.responses import APIResponse
from app.features.auth.repository import UserRepository
from app.features.dashboard.schemas import CamelModel
from app.models.enums import RecruiterMode
from app.models.interview import RecruiterSimulation
from app.models.user import User
from app.shared.profile_context import build_profile_context

router = APIRouter(prefix="/recruiter", tags=["Recruiter Simulation"])

_MODE_LABEL = {
    RecruiterMode.STARTUP: "Startup Recruiter",
    RecruiterMode.MNC: "MNC Recruiter",
    RecruiterMode.FAANG: "FAANG Recruiter",
}


class RecruiterOut(CamelModel):
    id: uuid.UUID
    mode: RecruiterMode
    type: str
    company: str | None = None
    tone: str | None = None
    hire_probability: float
    strengths: list[str] = []
    weaknesses: list[str] = []
    risk_factors: list[str] = []
    suggestions: str | None = None


def _out(s: RecruiterSimulation) -> RecruiterOut:
    return RecruiterOut(
        id=s.id,
        mode=s.mode,
        type=_MODE_LABEL.get(s.mode, s.mode.value),
        company=s.persona_company,
        tone=s.tone,
        hire_probability=s.hire_probability,
        strengths=s.strengths or [],
        weaknesses=s.weaknesses or [],
        risk_factors=s.risk_factors or [],
        suggestions=s.suggestions,
    )


@router.get("", response_model=APIResponse[list[RecruiterOut]])
async def list_simulations(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    rows = (
        (
            await db.execute(
                select(RecruiterSimulation)
                .where(
                    RecruiterSimulation.user_id == user.id,
                    RecruiterSimulation.is_deleted.is_(False),
                )
                .order_by(RecruiterSimulation.created_at.desc())
                .limit(10)
            )
        )
        .scalars()
        .all()
    )
    return APIResponse(data=[_out(s) for s in rows])


@router.post("/simulate", response_model=APIResponse[RecruiterOut])
async def simulate(
    mode: RecruiterMode,
    db: Annotated[AsyncSession, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
):
    if not ai_gateway.providers:
        raise BusinessRuleError(
            "Recruiter simulation needs an AI key. Add GEMINI_API_KEY to enable it."
        )
    full = await UserRepository(db).get_with_profile(user.id) or user
    ctx = await build_profile_context(db, full)
    result = await ai_gateway.complete_template(
        "recruiter_simulation",
        feature="recruiter_simulation",
        user_id=user.id,
        mode=_MODE_LABEL[mode],
        profile_summary=ctx.summary(),
    )
    d = result.json()
    sim = RecruiterSimulation(
        user_id=user.id,
        mode=mode,
        persona_company=d.get("persona_company"),
        tone=d.get("tone"),
        hire_probability=float(d.get("hire_probability", 0)),
        strengths=d.get("strengths"),
        weaknesses=d.get("weaknesses"),
        risk_factors=d.get("risk_factors"),
        suggestions=d.get("suggestions"),
        raw_ai_response=d,
    )
    db.add(sim)
    await db.commit()
    return APIResponse(data=_out(sim))
