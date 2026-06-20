"""Versioned prompt-template registry.

Each feature references a template by name; the gateway never hard-codes prompts.
Templates use ``str.format`` placeholders and declare whether JSON output is
expected so the gateway can request structured mode.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class PromptTemplate:
    name: str
    version: int
    system: str
    user: str
    json_output: bool = True

    def render_user(self, **kwargs: object) -> str:
        return self.user.format(**kwargs)


REGISTRY: dict[str, PromptTemplate] = {}


def register(template: PromptTemplate) -> PromptTemplate:
    REGISTRY[template.name] = template
    return template


def get(name: str) -> PromptTemplate:
    if name not in REGISTRY:
        raise KeyError(f"Unknown prompt template: {name}")
    return REGISTRY[name]


# --------------------------------------------------------------------------- #
# Core templates (extend per feature)
# --------------------------------------------------------------------------- #
register(
    PromptTemplate(
        name="resume_analysis",
        version=1,
        system=(
            "You are an expert technical recruiter and ATS system. Analyze resumes "
            "for engineering students and return strict JSON only."
        ),
        user=(
            "Target role: {target_role}\n\nResume text:\n'''{resume_text}'''\n\n"
            "Return JSON with keys: ats_score (0-100), keyword_score, impact_score, "
            "formatting_score, matched_keywords (array), missing_keywords (array), "
            "recommendations (array of short strings)."
        ),
    )
)

register(
    PromptTemplate(
        name="skill_gap",
        version=1,
        system=(
            "You are a career coach for software engineers. Compare a student's "
            "skills against a target role. Return strict JSON only."
        ),
        user=(
            "Target role: {target_role}\nCurrent skills: {current_skills}\n\n"
            "Return JSON with keys: radar (array of {{skill, you, peers}}), "
            "gaps (array of {{skill, importance, difficulty, learning_hours, priority}}), "
            "missing_skills (array), overall_match_pct (0-100), summary (string)."
        ),
    )
)

register(
    PromptTemplate(
        name="career_gps",
        version=1,
        system=(
            "You are an AI career navigator. Given a student's profile and a target "
            "role, map their current position to the target. Return strict JSON only."
        ),
        user=(
            "Profile summary: {profile_summary}\nTarget role: {target_role}\n"
            "Expected salary (student-stated): {expected_salary}\n\n"
            "Return JSON: current_position, target_position, gap_percentage (0-100), "
            "estimated_timeline_days, recommended_actions (array), "
            "milestones (array of {{title, eta_days, done}}), "
            "placement_probability (array of {{role, value}} 0-100 for the target "
            "role and 2-3 adjacent roles), salary_current (string range or null if "
            "unknown), salary_projected (string range), salary_growth_pct (number or null)."
        ),
    )
)

register(
    PromptTemplate(
        name="recruiter_simulation",
        version=1,
        system=(
            "You role-play as a {mode} recruiter screening a candidate. Be honest and "
            "specific. Return strict JSON only."
        ),
        user=(
            "Candidate profile: {profile_summary}\n\nReturn JSON: persona_company, tone, "
            "hire_probability (0-100), strengths (array), weaknesses (array), "
            "risk_factors (array), suggestions (string)."
        ),
    )
)

register(
    PromptTemplate(
        name="project_generator",
        version=1,
        system="You design portfolio projects that impress recruiters. JSON only.",
        user=(
            "Target role: {target_role}. Skills to showcase: {skills}. Difficulty: "
            "{difficulty}.\n\nReturn JSON: title, problem_statement, impact, features "
            "(array), tech_stack (array), database_design (object), api_architecture "
            "(object), deployment_plan (string), estimated_duration (string)."
        ),
    )
)

register(
    PromptTemplate(
        name="roadmap_generator",
        version=1,
        system=(
            "You are a career coach. Build a focused weekly study/build plan for an "
            "engineering student. Return strict JSON only."
        ),
        user=(
            "Target role: {target_role}\nKnown skill gaps: {gaps}\n"
            "Resume gaps: {missing}\nHorizon: {weeks} weeks.\n\n"
            "Return JSON: weeks (array, one per week, each "
            "{{title, status: 'in_progress'|'upcoming', tasks: array of "
            "{{name, duration, priority: 'high'|'med'|'low'}}}}). Week 1 status "
            "'in_progress', the rest 'upcoming'. Tasks must be specific to the gaps."
        ),
    )
)

register(
    PromptTemplate(
        name="interview_question_gen",
        version=1,
        system="You are a senior interviewer. Generate questions. JSON only.",
        user=(
            "Type: {interview_type}. Topic: {topic}. Difficulty: {difficulty}. "
            "Count: {count}.\n\nReturn JSON: questions (array of {{prompt, category, "
            "expected_points}})."
        ),
    )
)

register(
    PromptTemplate(
        name="interview_grade",
        version=1,
        system="You grade interview answers fairly and specifically. JSON only.",
        user=(
            "Question: {question}\nAnswer: {answer}\n\nReturn JSON: score (0-100), "
            "feedback (string)."
        ),
    )
)

register(
    PromptTemplate(
        name="market_intelligence",
        version=1,
        system=(
            "You are a tech labor-market analyst. Give realistic current estimates "
            "for the Indian/global engineering job market. Return strict JSON only."
        ),
        user=(
            "Target role: {target_role}. Region: {region}.\n\n"
            "Return JSON: trending_skills (array of {{name, demand (0-100), "
            "growth (string like '+41%')}}), salary_trend (array of 6 recent months "
            "{{month (3-letter), entry (LPA number), mid (LPA number), senior (LPA "
            "number)}}), insights (array of short strings)."
        ),
    )
)

register(
    PromptTemplate(
        name="networking_message",
        version=1,
        system="You write concise, high-conversion professional outreach. JSON only.",
        user=(
            "Type: {template_type}. Recipient: {recipient}. Context: {context}.\n\n"
            "Return JSON: subject, body, variables (array of placeholder names)."
        ),
    )
)
