"""
resume_analyzer.py
-------------------
Feature logic for the Resume Analyzer tool.

Kept separate from the Streamlit UI (pages/resume_analyzer.py) so the
prompt engineering and parsing logic can be unit-tested and reused
(e.g. from a CLI or an n8n-style webhook) without importing Streamlit.
"""

import json
from dataclasses import dataclass, field
from typing import Optional

from core.llm_provider import generate, LLMError

SYSTEM_PROMPT = """You are an expert technical recruiter and resume coach with
15 years of experience reviewing resumes for software engineering and data
roles. You give direct, specific, actionable feedback -- never generic
platitudes like "add more action verbs" without saying exactly which line
and what verb. You always respond with valid JSON matching the requested
schema, and nothing else."""

ANALYSIS_PROMPT_TEMPLATE = """Analyze the following resume text.

RESUME:
\"\"\"
{resume_text}
\"\"\"

{job_context}

Return ONLY a JSON object with this exact structure (no markdown fences, no commentary):
{{
  "overall_score": <integer 0-100>,
  "summary": "<2-3 sentence overall impression>",
  "strengths": ["<specific strength 1>", "<specific strength 2>", ...],
  "weaknesses": ["<specific weakness 1>", "<specific weakness 2>", ...],
  "line_edits": [
    {{"original": "<exact line from resume>", "suggested": "<improved version>", "reason": "<why>"}}
  ],
  "missing_keywords": ["<keyword the resume should include>", ...],
  "ats_notes": "<1-2 sentences on ATS/formatting compatibility>"
}}
"""


@dataclass
class ResumeAnalysis:
    overall_score: int
    summary: str
    strengths: list[str] = field(default_factory=list)
    weaknesses: list[str] = field(default_factory=list)
    line_edits: list[dict] = field(default_factory=list)
    missing_keywords: list[str] = field(default_factory=list)
    ats_notes: str = ""


def analyze_resume(
    resume_text: str,
    job_description: Optional[str] = None,
    provider: str = "gemini",
) -> ResumeAnalysis:
    """
    Analyze resume text and return structured feedback.

    Args:
        resume_text: Extracted plain text of the resume (from PDF/DOCX).
        job_description: Optional job posting text to tailor feedback against.
        provider: Which LLM provider to use.

    Returns:
        ResumeAnalysis with score, strengths, weaknesses, line edits, etc.

    Raises:
        LLMError: if the underlying API call fails.
        ValueError: if the model's response isn't valid JSON.
    """
    if not resume_text or not resume_text.strip():
        raise ValueError("resume_text is empty -- nothing to analyze.")

    job_context = (
        f"Compare it against this target job description and weight feedback "
        f"toward relevance for this role:\n\"\"\"\n{job_description}\n\"\"\""
        if job_description
        else "No specific job description was provided -- give general best-practice feedback."
    )

    prompt = ANALYSIS_PROMPT_TEMPLATE.format(
        resume_text=resume_text.strip(),
        job_context=job_context,
    )

    raw_response = generate(
        prompt=prompt,
        provider=provider,
        system=SYSTEM_PROMPT,
        temperature=0.4,  # lower temp: we want consistent, grounded feedback
    )

    cleaned = _strip_json_fences(raw_response)

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as e:
        raise ValueError(f"Model did not return valid JSON: {e}\nRaw output:\n{raw_response}")

    return ResumeAnalysis(
        overall_score=int(data.get("overall_score", 0)),
        summary=data.get("summary", ""),
        strengths=data.get("strengths", []),
        weaknesses=data.get("weaknesses", []),
        line_edits=data.get("line_edits", []),
        missing_keywords=data.get("missing_keywords", []),
        ats_notes=data.get("ats_notes", ""),
    )


def _strip_json_fences(text: str) -> str:
    """Models sometimes wrap JSON in ```json ... ``` even when told not to."""
    text = text.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        lines = lines[1:] if lines[0].startswith("```") else lines
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines)
    return text.strip()
