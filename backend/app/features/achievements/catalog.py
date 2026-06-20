"""Achievement catalog — real product definitions (reference data, not user data).

Each entry has a machine-readable ``criteria`` of the form
``{"metric": <name>, "gte": <threshold>}`` evaluated against the user's *actual*
activity. This is the single source of truth; the DB catalog is upserted from it.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class AchievementDef:
    code: str
    name: str
    description: str
    icon: str
    xp_reward: int
    metric: str
    gte: float


CATALOG: list[AchievementDef] = [
    AchievementDef(
        "first_resume",
        "First Resume Upload",
        "Upload your first resume.",
        "file",
        50,
        "resume_uploads",
        1,
    ),
    AchievementDef(
        "skill_collector",
        "Skill Collector",
        "Track 10+ skills on your profile.",
        "sparkles",
        75,
        "skills",
        10,
    ),
    AchievementDef(
        "ten_applications",
        "10 Applications",
        "Apply to 10 roles.",
        "briefcase",
        100,
        "applications",
        10,
    ),
    AchievementDef(
        "fifty_applications",
        "50 Applications",
        "Apply to 50 roles.",
        "briefcase",
        300,
        "applications",
        50,
    ),
    AchievementDef(
        "first_interview",
        "First Interview",
        "Complete a mock interview.",
        "mic",
        100,
        "interviews_completed",
        1,
    ),
    AchievementDef(
        "interview_master",
        "Interview Master",
        "Complete 5 mock interviews.",
        "trophy",
        250,
        "interviews_completed",
        5,
    ),
    AchievementDef(
        "roadmap_complete",
        "Roadmap Completed",
        "Finish an active roadmap.",
        "map",
        400,
        "roadmap_progress",
        100,
    ),
    AchievementDef(
        "first_offer", "First Offer", "Land your first offer.", "award", 500, "offers", 1
    ),
    AchievementDef(
        "streak_7", "7-Day Streak", "Stay active 7 days.", "flame", 70, "streak_days", 7
    ),
    AchievementDef(
        "streak_30", "30-Day Streak", "Stay active 30 days.", "flame", 300, "streak_days", 30
    ),
]
