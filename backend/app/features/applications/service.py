"""Job Application Tracker service — real CRUD over the user's applications,
with stage-transition history. No AI, no fabricated data.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.features.applications.schemas import ApplicationCreate, ApplicationUpdate
from app.models.application import Application, ApplicationEvent
from app.models.enums import ApplicationStage


class ApplicationService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_for_user(self, user_id: uuid.UUID) -> list[Application]:
        rows = (
            (
                await self.session.execute(
                    select(Application)
                    .where(Application.user_id == user_id, Application.is_deleted.is_(False))
                    .order_by(
                        Application.stage, Application.order_index, Application.created_at.desc()
                    )
                )
            )
            .scalars()
            .all()
        )
        return list(rows)

    async def get(self, user_id: uuid.UUID, app_id: uuid.UUID) -> Application:
        app = await self.session.scalar(
            select(Application).where(
                Application.id == app_id,
                Application.user_id == user_id,
                Application.is_deleted.is_(False),
            )
        )
        if not app:
            raise NotFoundError("Application not found.")
        return app

    async def create(self, user_id: uuid.UUID, payload: ApplicationCreate) -> Application:
        app = Application(
            user_id=user_id,
            company=payload.company,
            role=payload.role,
            stage=payload.stage,
            salary=payload.salary,
            location=payload.location,
            job_url=payload.job_url,
            fit_score=payload.fit_score,
            notes=payload.notes,
            applied_at=datetime.now(UTC)
            if payload.stage
            in (ApplicationStage.APPLIED, ApplicationStage.INTERVIEWING, ApplicationStage.OFFER)
            else None,
        )
        self.session.add(app)
        await self.session.flush()
        self.session.add(
            ApplicationEvent(application_id=app.id, to_stage=app.stage.value, note="created")
        )
        await self.session.commit()
        return app

    async def update(
        self, user_id: uuid.UUID, app_id: uuid.UUID, payload: ApplicationUpdate
    ) -> Application:
        app = await self.get(user_id, app_id)
        prev_stage = app.stage
        data = payload.model_dump(exclude_unset=True)
        for key, value in data.items():
            setattr(app, key, value)

        if "stage" in data and payload.stage and payload.stage != prev_stage:
            if (
                payload.stage
                in (
                    ApplicationStage.APPLIED,
                    ApplicationStage.INTERVIEWING,
                    ApplicationStage.OFFER,
                )
                and app.applied_at is None
            ):
                app.applied_at = datetime.now(UTC)
            self.session.add(
                ApplicationEvent(
                    application_id=app.id,
                    from_stage=prev_stage.value,
                    to_stage=payload.stage.value,
                )
            )
        await self.session.commit()
        return app

    async def delete(self, user_id: uuid.UUID, app_id: uuid.UUID) -> None:
        app = await self.get(user_id, app_id)
        app.is_deleted = True
        app.deleted_at = datetime.now(UTC)
        await self.session.commit()
