"""Domain enumerations shared across models and schemas.

Stored in Postgres as native enums via ``SQLEnum(..., native_enum=True)`` at
the column level. Python uses ``StrEnum`` so values serialize cleanly to JSON.
"""

from __future__ import annotations

from enum import StrEnum


class UserRole(StrEnum):
    STUDENT = "student"
    MENTOR = "mentor"
    RECRUITER = "recruiter"
    ADMIN = "admin"
    SUPER_ADMIN = "super_admin"


class UserStatus(StrEnum):
    PENDING = "pending"  # registered, email not verified
    ACTIVE = "active"
    SUSPENDED = "suspended"
    DEACTIVATED = "deactivated"


class OnboardingStatus(StrEnum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    ANALYZING = "analyzing"  # background jobs running
    COMPLETED = "completed"


class SkillCategory(StrEnum):
    FRONTEND = "frontend"
    BACKEND = "backend"
    DSA = "dsa"
    SYSTEM_DESIGN = "system_design"
    CLOUD = "cloud"
    DATABASE = "database"
    DEVOPS = "devops"
    MOBILE = "mobile"
    DATA_AI = "data_ai"
    COMMUNICATION = "communication"
    OTHER = "other"


class ProficiencyLevel(StrEnum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    EXPERT = "expert"


class Difficulty(StrEnum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class Priority(StrEnum):
    LOW = "low"
    MED = "med"
    HIGH = "high"


class TaskStatus(StrEnum):
    UPCOMING = "upcoming"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    SKIPPED = "skipped"


class RoadmapHorizon(StrEnum):
    THIRTY_DAY = "30_day"
    SIXTY_DAY = "60_day"
    NINETY_DAY = "90_day"


class MissionStatus(StrEnum):
    ACTIVE = "active"
    COMPLETED = "completed"
    EXPIRED = "expired"


class ResumeFileType(StrEnum):
    PDF = "pdf"
    DOCX = "docx"
    TXT = "txt"


class AnalysisStatus(StrEnum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class RecruiterMode(StrEnum):
    STARTUP = "startup"
    MNC = "mnc"
    FAANG = "faang"


class InterviewType(StrEnum):
    TECHNICAL = "technical"
    BEHAVIORAL = "behavioral"
    HR = "hr"
    SYSTEM_DESIGN = "system_design"


class InterviewStatus(StrEnum):
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    ABANDONED = "abandoned"


class ApplicationStage(StrEnum):
    WISHLIST = "wishlist"
    APPLIED = "applied"
    INTERVIEWING = "interviewing"
    OFFER = "offer"
    REJECTED = "rejected"


class NetworkingTemplateType(StrEnum):
    LINKEDIN_MESSAGE = "linkedin_message"
    COLD_EMAIL = "cold_email"
    REFERRAL_REQUEST = "referral_request"
    FOLLOW_UP = "follow_up"


class NotificationChannel(StrEnum):
    IN_APP = "in_app"
    EMAIL = "email"
    PUSH = "push"


class NotificationType(StrEnum):
    ROADMAP_REMINDER = "roadmap_reminder"
    MISSION_REMINDER = "mission_reminder"
    INTERVIEW_REMINDER = "interview_reminder"
    ACHIEVEMENT_UNLOCKED = "achievement_unlocked"
    SYSTEM = "system"


class SubscriptionPlan(StrEnum):
    FREE = "free"
    PRO = "pro"
    PREMIUM = "premium"


class SubscriptionStatus(StrEnum):
    ACTIVE = "active"
    PAST_DUE = "past_due"
    CANCELED = "canceled"
    TRIALING = "trialing"


class PaymentStatus(StrEnum):
    PENDING = "pending"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    REFUNDED = "refunded"


class AIProvider(StrEnum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    OPENROUTER = "openrouter"
    GOOGLE = "google"


class AIRequestStatus(StrEnum):
    SUCCESS = "success"
    CACHED = "cached"
    FAILED = "failed"
    FALLBACK = "fallback"
