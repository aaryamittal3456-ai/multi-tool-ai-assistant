"""
interview_questions.py
-----------------------
Feature logic for the Interview Question Generator tool.

Same pattern as resume_analyzer.py: structured JSON output from the LLM,
parsed into a typed result the UI can render cleanly.
"""

import json
from dataclasses import dataclass, field
from typing import Optional

from core.llm_provider import generate

SYSTEM_PROMPT = """You are an expert technical interviewer and career coach
who writes realistic, role-specific interview questions -- never generic
filler questions like "tell me about yourself" unless specifically asked for
behavioral questions. Questions should reflect what a real interviewer for
this exact role would actually ask. You always respond with valid JSON
matching the requested schema, and nothing else."""

QUESTIONS_PROMPT_TEMPLATE = """Generate interview questions for this role.

ROLE / JOB TITLE: {role}
{job_context}
QUESTION TYPE: {question_type}
DIFFICULTY: {difficulty}
NUMBER OF QUESTIONS: {num_questions}

Return ONLY a JSON object with this exact structure (no markdown fences, no commentary):
{{
  "questions": [
    {{
      "question": "<the interview question>",
      "category": "<e.g. Technical, Behavioral, System Design, Coding>",
      "why_asked": "<1 sentence on what the interviewer is really evaluating>",
      "tip": "<1-2 sentence tip on how to structure a strong answer>"
    }}
  ]
}}
"""


@dataclass
class InterviewQuestion:
    question: str
    category: str = ""
    why_asked: str = ""
    tip: str = ""


@dataclass
class InterviewQuestionSet:
    questions: list[InterviewQuestion] = field(default_factory=list)


def generate_interview_questions(
    role: str,
    job_description: Optional[str] = None,
    question_type: str = "Mixed (Technical + Behavioral)",
    difficulty: str = "Mid-level",
    num_questions: int = 8,
    provider: str = "gemini",
) -> InterviewQuestionSet:
    """
    Generate a set of interview questions tailored to a role.

    Args:
        role: Job title, e.g. "Backend Engineer" or "Data Analyst".
        job_description: Optional job posting text to tailor questions against.
        question_type: e.g. "Technical", "Behavioral", "Mixed (Technical + Behavioral)", "System Design"
        difficulty: e.g. "Entry-level", "Mid-level", "Senior"
        num_questions: How many questions to generate.
        provider: Which LLM provider to use.

    Returns:
        InterviewQuestionSet with structured questions.

    Raises:
        LLMError: if the underlying API call fails.
        ValueError: if the model's response isn't valid JSON, or role is empty.
    """
    if not role or not role.strip():
        raise ValueError("role is empty -- specify a job title to generate questions for.")

    job_context = (
        f"JOB DESCRIPTION (tailor questions to this specific posting):\n\"\"\"\n{job_description}\n\"\"\"\n"
        if job_description
        else ""
    )

    prompt = QUESTIONS_PROMPT_TEMPLATE.format(
        role=role.strip(),
        job_context=job_context,
        question_type=question_type,
        difficulty=difficulty,
        num_questions=num_questions,
    )

    raw_response = generate(prompt=prompt, provider=provider, system=SYSTEM_PROMPT, temperature=0.7)
    cleaned = _strip_json_fences(raw_response)

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as e:
        raise ValueError(f"Model did not return valid JSON: {e}\nRaw output:\n{raw_response}")

    questions = [
        InterviewQuestion(
            question=q.get("question", ""),
            category=q.get("category", ""),
            why_asked=q.get("why_asked", ""),
            tip=q.get("tip", ""),
        )
        for q in data.get("questions", [])
    ]

    return InterviewQuestionSet(questions=questions)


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