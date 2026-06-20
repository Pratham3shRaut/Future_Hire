"""Resume text extraction for PDF / DOCX / TXT.

Pure functions so they are trivial to unit-test and safe to run inside Celery.
"""

from __future__ import annotations

import io
import re

from app.core.exceptions import ValidationError
from app.models.enums import ResumeFileType

_EXT_MAP = {
    "pdf": ResumeFileType.PDF,
    "docx": ResumeFileType.DOCX,
    "txt": ResumeFileType.TXT,
}

# Lightweight skill lexicon for heuristic keyword extraction (extended over time).
SKILL_LEXICON = {
    "python",
    "java",
    "javascript",
    "typescript",
    "go",
    "rust",
    "c++",
    "react",
    "next.js",
    "node",
    "fastapi",
    "django",
    "flask",
    "spring",
    "postgresql",
    "mysql",
    "mongodb",
    "redis",
    "docker",
    "kubernetes",
    "aws",
    "gcp",
    "azure",
    "graphql",
    "rest",
    "kafka",
    "rabbitmq",
    "terraform",
    "ci/cd",
    "git",
    "system design",
    "data structures",
    "algorithms",
    "machine learning",
    "tensorflow",
    "pytorch",
    "sql",
    "html",
    "css",
    "tailwind",
    "microservices",
}


def detect_file_type(filename: str) -> ResumeFileType:
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in _EXT_MAP:
        raise ValidationError(f"Unsupported resume format '.{ext}'. Use PDF, DOCX, or TXT.")
    return _EXT_MAP[ext]


def extract_text(data: bytes, file_type: ResumeFileType) -> str:
    if file_type is ResumeFileType.TXT:
        return data.decode("utf-8", errors="ignore")
    if file_type is ResumeFileType.PDF:
        return _extract_pdf(data)
    if file_type is ResumeFileType.DOCX:
        return _extract_docx(data)
    raise ValidationError("Unsupported file type.")


def _extract_pdf(data: bytes) -> str:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(data))
    return "\n".join(page.extract_text() or "" for page in reader.pages).strip()


def _extract_docx(data: bytes) -> str:
    from docx import Document

    doc = Document(io.BytesIO(data))
    return "\n".join(p.text for p in doc.paragraphs).strip()


def extract_skills(text: str) -> list[str]:
    """Heuristic skill extraction — used as fallback when AI is unavailable."""
    lowered = text.lower()
    found = {skill for skill in SKILL_LEXICON if skill in lowered}
    return sorted(found)


def count_quantified_bullets(text: str) -> int:
    """Bullets containing a metric (%, numbers) — a strong resume-impact signal."""
    bullets = re.findall(r"(?:^|\n)\s*[-•*]\s*(.+)", text)
    return sum(1 for b in bullets if re.search(r"\d|%", b))
