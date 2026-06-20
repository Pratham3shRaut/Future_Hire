"""Resume Intelligence service: upload → extract → analyze.

Analysis is AI-first (via the gateway) with a deterministic heuristic fallback
so the pipeline always produces a usable ATS score, even with no AI keys
configured (local/CI/demo).
"""

from __future__ import annotations

import re
import uuid

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.gateway import ai_gateway
from app.core.exceptions import NotFoundError
from app.features.resume import parser
from app.features.resume.repository import (
    ResumeAnalysisRepository,
    ResumeUploadRepository,
)
from app.models.enums import AnalysisStatus, ProficiencyLevel, SkillCategory
from app.models.intelligence import ResumeAnalysis, ResumeUpload
from app.models.profile import Skill, UserSkill
from app.shared.storage import new_key, storage

logger = structlog.get_logger("resume.service")

MAX_RESUME_BYTES = 5 * 1024 * 1024

# Keyword → skill category, so persisted resume skills land on the right radar
# axis (Frontend / Backend / Database / Cloud / …). First substring match wins.
_CATEGORY_RULES: list[tuple[tuple[str, ...], SkillCategory]] = [
    (("react", "next", "vue", "angular", "html", "css", "tailwind", "frontend"), SkillCategory.FRONTEND),
    (("postgres", "mysql", "mongo", "redis", "sql", "database", "dynamodb"), SkillCategory.DATABASE),
    (("aws", "gcp", "azure", "cloud"), SkillCategory.CLOUD),
    (("docker", "kubernetes", "terraform", "ci/cd", "jenkins", "git", "devops", "ansible"), SkillCategory.DEVOPS),
    (("data structure", "algorithm", "dsa"), SkillCategory.DSA),
    (("system design", "kafka", "rabbitmq", "distributed"), SkillCategory.SYSTEM_DESIGN),
    (("machine learning", "tensorflow", "pytorch", "data science", "nlp", "llm"), SkillCategory.DATA_AI),
    (("fastapi", "django", "flask", "spring", "node", "rest", "graphql", "microservice", "api", "backend"), SkillCategory.BACKEND),
    (("python", "java", "javascript", "typescript", "golang", "rust", "c++", "c#", "kotlin"), SkillCategory.BACKEND),
]


def _categorize(name: str) -> SkillCategory:
    key = name.lower()
    for subs, cat in _CATEGORY_RULES:
        if any(s in key for s in subs):
            return cat
    return SkillCategory.OTHER


class ResumeIntelligenceService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.uploads = ResumeUploadRepository(session)
        self.analyses = ResumeAnalysisRepository(session)

    async def upload(
        self, user_id: uuid.UUID, *, filename: str, content: bytes, content_type: str
    ) -> ResumeUpload:
        if len(content) > MAX_RESUME_BYTES:
            from app.core.exceptions import ValidationError

            raise ValidationError("Resume exceeds 5 MB limit.")

        file_type = parser.detect_file_type(filename)
        text = parser.extract_text(content, file_type)
        key = new_key(user_id, "resumes", filename)
        await storage.put(key, content, content_type)

        await self.uploads.clear_primary(user_id)
        upload = await self.uploads.create(
            user_id=user_id,
            version=await self.uploads.next_version(user_id),
            is_primary=True,
            file_name=filename,
            file_type=file_type,
            file_size_bytes=len(content),
            s3_key=key,
            extracted_text=text,
        )
        await self.session.commit()
        logger.info("resume_uploaded", user_id=str(user_id), version=upload.version)
        return upload

    async def analyze(
        self, user_id: uuid.UUID, *, target_role: str, resume_id: uuid.UUID | None = None
    ) -> ResumeAnalysis:
        upload = (
            await self.uploads.get(resume_id) if resume_id else await self.uploads.latest(user_id)
        )
        if not upload:
            raise NotFoundError("No resume uploaded yet.")

        analysis = await self.analyses.create(
            resume_id=upload.id,
            user_id=user_id,
            status=AnalysisStatus.PROCESSING,
        )
        try:
            scored = await self._score(upload.extracted_text or "", target_role)
        except Exception as exc:
            logger.warning("resume_ai_failed_using_heuristic", error=str(exc))
            scored = self._heuristic(upload.extracted_text or "")

        await self.analyses.update(
            analysis,
            status=AnalysisStatus.COMPLETED,
            ats_score=scored["ats_score"],
            keyword_score=scored["keyword_score"],
            impact_score=scored["impact_score"],
            formatting_score=scored["formatting_score"],
            matched_keywords=scored["matched_keywords"],
            missing_keywords=scored["missing_keywords"],
            recommendations=scored["recommendations"],
        )
        # Persist the matched skills onto the user's profile so the Skill Gap,
        # radar, and Job Readiness engines actually see them (previously the
        # resume's skills were never recorded → match always 0%).
        await self._persist_skills(user_id, scored["matched_keywords"])
        await self.session.commit()
        return analysis

    async def _persist_skills(self, user_id: uuid.UUID, names: list[str]) -> None:
        seen: set[str] = set()
        for raw in names or []:
            name = str(raw).strip()
            if not name or len(name) > 60:
                continue
            slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
            if not slug or slug in seen:
                continue
            seen.add(slug)

            skill = await self.session.scalar(select(Skill).where(Skill.slug == slug))
            if skill is None:
                skill = Skill(name=name, slug=slug, category=_categorize(name))
                self.session.add(skill)
                await self.session.flush()

            link = await self.session.scalar(
                select(UserSkill).where(
                    UserSkill.user_id == user_id, UserSkill.skill_id == skill.id
                )
            )
            if link is None:
                self.session.add(
                    UserSkill(
                        user_id=user_id,
                        skill_id=skill.id,
                        proficiency=ProficiencyLevel.INTERMEDIATE,
                        score=70.0,
                        source="resume",
                    )
                )
            else:
                link.is_deleted = False
                link.source = "resume"
                if link.score < 70.0:
                    link.score = 70.0

    # ------------------------------------------------------------------ #
    async def _score(self, text: str, target_role: str) -> dict:
        if not ai_gateway.providers:
            return self._heuristic(text)
        result = await ai_gateway.complete_template(
            "resume_analysis",
            feature="resume_analysis",
            target_role=target_role,
            resume_text=text[:8000],
        )
        data = result.json()
        return {
            "ats_score": float(data.get("ats_score", 0)),
            "keyword_score": float(data.get("keyword_score", 0)),
            "impact_score": float(data.get("impact_score", 0)),
            "formatting_score": float(data.get("formatting_score", 0)),
            "matched_keywords": data.get("matched_keywords", []),
            "missing_keywords": data.get("missing_keywords", []),
            "recommendations": data.get("recommendations", []),
        }

    @staticmethod
    def _heuristic(text: str) -> dict:
        skills = parser.extract_skills(text)
        quantified = parser.count_quantified_bullets(text)
        word_count = len(text.split())

        keyword_score = min(100.0, len(skills) * 6.0)
        impact_score = min(100.0, quantified * 12.0)
        formatting_score = 90.0 if 250 <= word_count <= 900 else 60.0
        ats = round(0.45 * keyword_score + 0.30 * impact_score + 0.25 * formatting_score, 1)

        # Recommendations are derived purely from measurable resume features.
        # `missing_keywords` requires role knowledge → only the AI path fills it;
        # the offline path leaves it empty rather than fabricating a generic list.
        recs = []
        if quantified < 3:
            recs.append("Quantify more bullets with metrics (%, latency, scale).")
        if word_count < 250:
            recs.append("Resume looks thin — expand project impact and responsibilities.")
        if len(skills) < 5:
            recs.append("Surface more concrete technologies you've worked with.")
        return {
            "ats_score": ats,
            "keyword_score": round(keyword_score, 1),
            "impact_score": round(impact_score, 1),
            "formatting_score": formatting_score,
            "matched_keywords": [s.title() for s in skills],
            "missing_keywords": [],
            "recommendations": recs,
        }
