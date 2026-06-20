"""Job Application Tracker API — backs the Kanban board screen."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import CurrentUser
from app.core.responses import APIResponse
from app.features.applications.schemas import (
    ApplicationBoard,
    ApplicationCreate,
    ApplicationOut,
    ApplicationUpdate,
)
from app.features.applications.service import ApplicationService
from app.models.application import Application
from app.models.enums import ApplicationStage

router = APIRouter(prefix="/applications", tags=["Application Tracker"])

_STAGE_KEY = {
    ApplicationStage.WISHLIST: "wishlist",
    ApplicationStage.APPLIED: "applied",
    ApplicationStage.INTERVIEWING: "interviewing",
    ApplicationStage.OFFER: "offer",
    ApplicationStage.REJECTED: "rejected",
}


def _svc(db: Annotated[AsyncSession, Depends(get_db)]) -> ApplicationService:
    return ApplicationService(db)


Svc = Annotated[ApplicationService, Depends(_svc)]


def _out(a: Application) -> ApplicationOut:
    return ApplicationOut.model_validate(a, from_attributes=True)


@router.get("/board", response_model=APIResponse[ApplicationBoard])
async def get_board(user: CurrentUser, svc: Svc):
    apps = await svc.list_for_user(user.id)
    board = ApplicationBoard()
    buckets = {key: getattr(board, key) for key in _STAGE_KEY.values()}
    for a in apps:
        buckets[_STAGE_KEY[a.stage]].append(_out(a))
    board.counts = {key: len(buckets[key]) for key in buckets}
    return APIResponse(data=board)


@router.get("", response_model=APIResponse[list[ApplicationOut]])
async def list_applications(user: CurrentUser, svc: Svc):
    apps = await svc.list_for_user(user.id)
    return APIResponse(data=[_out(a) for a in apps])


@router.post("", response_model=APIResponse[ApplicationOut], status_code=status.HTTP_201_CREATED)
async def create_application(payload: ApplicationCreate, user: CurrentUser, svc: Svc):
    app = await svc.create(user.id, payload)
    return APIResponse(data=_out(app))


@router.patch("/{app_id}", response_model=APIResponse[ApplicationOut])
async def update_application(
    app_id: uuid.UUID, payload: ApplicationUpdate, user: CurrentUser, svc: Svc
):
    app = await svc.update(user.id, app_id, payload)
    return APIResponse(data=_out(app))


@router.delete("/{app_id}")
async def delete_application(app_id: uuid.UUID, user: CurrentUser, svc: Svc):
    await svc.delete(user.id, app_id)
    return APIResponse(data={"detail": "Application removed."})
