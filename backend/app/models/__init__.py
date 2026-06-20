"""Aggregate model imports.

Importing this package registers every ORM class on ``Base.metadata`` so that
Alembic autogenerate and relationship resolution see the full schema. Add new
models to the relevant domain module and re-export them here.
"""

from app.core.database import Base
from app.models.application import (
    Application,
    ApplicationEvent,
    HiddenOpportunity,
    NetworkingHistory,
    NetworkingTemplate,
)
from app.models.career import (
    CareerGPS,
    CareerGPSSnapshot,
    JobReadinessScore,
    SkillGapAnalysis,
)
from app.models.intelligence import (
    GitHubProfile,
    GitHubSnapshot,
    LinkedInProfile,
    ResumeAnalysis,
    ResumeUpload,
)
from app.models.interview import (
    InterviewQuestion,
    InterviewResponse,
    MockInterview,
    ProjectRecommendation,
    RecruiterSimulation,
)
from app.models.market import MarketTrend, PlacementHeatmap, SalaryTrend
from app.models.profile import (
    Certification,
    Education,
    Experience,
    Project,
    Skill,
    UserSkill,
)
from app.models.roadmap import (
    Achievement,
    MissionProgress,
    Roadmap,
    RoadmapTask,
    UserAchievement,
    WeeklyMission,
)
from app.models.system import (
    AdminActivity,
    AIRequestLog,
    AuditLog,
    Notification,
)
from app.models.user import (
    AuthSession,
    OAuthAccount,
    Payment,
    Profile,
    Subscription,
    User,
)

__all__ = [
    "Base",
    # user
    "User",
    "Profile",
    "OAuthAccount",
    "AuthSession",
    "Subscription",
    "Payment",
    # profile
    "Skill",
    "UserSkill",
    "Education",
    "Experience",
    "Project",
    "Certification",
    # intelligence
    "ResumeUpload",
    "ResumeAnalysis",
    "GitHubProfile",
    "GitHubSnapshot",
    "LinkedInProfile",
    # career
    "CareerGPS",
    "CareerGPSSnapshot",
    "JobReadinessScore",
    "SkillGapAnalysis",
    # roadmap
    "Roadmap",
    "RoadmapTask",
    "WeeklyMission",
    "MissionProgress",
    "Achievement",
    "UserAchievement",
    # interview
    "RecruiterSimulation",
    "MockInterview",
    "InterviewQuestion",
    "InterviewResponse",
    "ProjectRecommendation",
    # application
    "Application",
    "ApplicationEvent",
    "HiddenOpportunity",
    "NetworkingTemplate",
    "NetworkingHistory",
    # market
    "MarketTrend",
    "SalaryTrend",
    "PlacementHeatmap",
    # system
    "Notification",
    "AuditLog",
    "AdminActivity",
    "AIRequestLog",
]
