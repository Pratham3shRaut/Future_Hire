"""Job Application Tracker (Kanban) + AI Networking Assistant + Hidden
Opportunities.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy import (
    Enum as SQLEnum,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import AppModel
from app.models.enums import ApplicationStage, NetworkingTemplateType

if TYPE_CHECKING:
    pass


class Application(AppModel):
    """A single job application card on the Kanban board."""

    __tablename__ = "applications"

    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    company: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(255), nullable=False)
    stage: Mapped[ApplicationStage] = mapped_column(
        SQLEnum(ApplicationStage, name="application_stage"),
        default=ApplicationStage.WISHLIST,
        nullable=False,
        index=True,
    )
    salary: Mapped[str | None] = mapped_column(String(64))
    location: Mapped[str | None] = mapped_column(String(160))
    job_url: Mapped[str | None] = mapped_column(String(512))
    fit_score: Mapped[float | None] = mapped_column(Float)  # 0-100 AI match
    order_index: Mapped[int] = mapped_column(Integer, default=0)  # order within column

    # Stage-specific fields the frontend surfaces
    interview_stage: Mapped[str | None] = mapped_column(String(120))  # "Round 2 of 4"
    offer_deadline: Mapped[str | None] = mapped_column(String(64))
    rejection_reason: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)
    documents: Mapped[list | None] = mapped_column(JSONB)  # [{name, s3_key}]
    applied_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    events: Mapped[list[ApplicationEvent]] = relationship(
        back_populates="application", cascade="all, delete-orphan"
    )


class ApplicationEvent(AppModel):
    """Audit trail of stage transitions / notes for an application."""

    __tablename__ = "application_events"

    application_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("applications.id", ondelete="CASCADE"), index=True
    )
    from_stage: Mapped[str | None] = mapped_column(String(32))
    to_stage: Mapped[str | None] = mapped_column(String(32))
    note: Mapped[str | None] = mapped_column(Text)

    application: Mapped[Application] = relationship(back_populates="events")


class HiddenOpportunity(AppModel):
    """Surfaced 'hidden' role the user hasn't applied to yet (not on big boards)."""

    __tablename__ = "hidden_opportunities"

    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    company: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(255), nullable=False)
    source: Mapped[str | None] = mapped_column(String(120))  # "angellist", "referral"
    salary: Mapped[str | None] = mapped_column(String(64))
    fit_score: Mapped[float | None] = mapped_column(Float)
    why_hidden: Mapped[str | None] = mapped_column(Text)
    job_url: Mapped[str | None] = mapped_column(String(512))
    is_dismissed: Mapped[bool] = mapped_column(Boolean, default=False)


class NetworkingTemplate(AppModel):
    """AI-generated outreach message (LinkedIn / cold email / referral / follow-up)."""

    __tablename__ = "networking_templates"

    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    template_type: Mapped[NetworkingTemplateType] = mapped_column(
        SQLEnum(NetworkingTemplateType, name="networking_template_type"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    subject: Mapped[str | None] = mapped_column(String(255))
    body: Mapped[str] = mapped_column(Text, nullable=False)
    variables: Mapped[list | None] = mapped_column(JSONB)  # placeholders to fill
    is_favorite: Mapped[bool] = mapped_column(Boolean, default=False)

    history: Mapped[list[NetworkingHistory]] = relationship(
        back_populates="template", cascade="all, delete-orphan"
    )


class NetworkingHistory(AppModel):
    """Record of an outreach message actually sent."""

    __tablename__ = "networking_history"

    template_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("networking_templates.id", ondelete="SET NULL")
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    recipient_name: Mapped[str | None] = mapped_column(String(160))
    recipient_company: Mapped[str | None] = mapped_column(String(160))
    channel: Mapped[str | None] = mapped_column(String(48))
    sent_content: Mapped[str | None] = mapped_column(Text)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    got_response: Mapped[bool] = mapped_column(Boolean, default=False)

    template: Mapped[NetworkingTemplate | None] = relationship(back_populates="history")
