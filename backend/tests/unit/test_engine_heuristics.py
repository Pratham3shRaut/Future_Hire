"""Unit tests for the engines' deterministic heuristic fallbacks (no DB / no AI)."""

from __future__ import annotations

import pytest

from app.features.resume import parser
from app.features.resume.service import ResumeIntelligenceService
from app.features.skill_gap.service import SkillGapService

pytestmark = pytest.mark.unit

RESUME = """Jane Dev
- Built a React app, cut load time by 40%
- Shipped FastAPI service handling 2000 req/sec
Skills: Python, React, FastAPI, PostgreSQL, Docker
"""


def test_parser_extracts_known_skills():
    skills = parser.extract_skills(RESUME)
    assert "python" in skills
    assert "react" in skills
    assert "fastapi" in skills


def test_parser_counts_quantified_bullets():
    assert parser.count_quantified_bullets(RESUME) == 2


def test_detect_file_type_rejects_unknown():
    from app.core.exceptions import ValidationError

    with pytest.raises(ValidationError):
        parser.detect_file_type("resume.pages")


def test_resume_heuristic_scores_within_bounds():
    scored = ResumeIntelligenceService._heuristic(RESUME)
    for key in ("ats_score", "keyword_score", "impact_score", "formatting_score"):
        assert 0 <= scored[key] <= 100
    assert isinstance(scored["missing_keywords"], list)
    assert scored["recommendations"]


def test_skill_gap_heuristic_builds_gaps_from_real_cohort_peers():
    radar = [
        {"skill": "Frontend", "you": 80, "peers": 65},      # ahead → no gap
        {"skill": "System Design", "you": 20, "peers": 55},  # behind → high-priority gap
        {"skill": "Cloud", "you": 0, "peers": None},         # no cohort → cannot assert a gap
    ]
    difficulty = {"System Design": 5}
    out = SkillGapService._heuristic("Backend Engineer", radar, difficulty, ["Python"], [])
    gap_skills = {g["skill"] for g in out["gaps"]}
    assert "System Design" in gap_skills
    assert "Frontend" not in gap_skills
    assert "Cloud" not in gap_skills  # null peers → never fabricated into a gap
    assert out["gaps"][0]["priority"] == "high"
    assert out["gaps"][0]["difficulty"] == 5
    assert 0 <= out["overall_match_pct"] <= 100
