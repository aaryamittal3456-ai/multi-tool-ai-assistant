"""
content_writer.py
------------------
Feature logic for the Email Writer and LinkedIn Post Generator tools.

Both are thin wrappers around generate() with carefully designed prompt
templates -- no structured JSON output needed here, unlike resume_analyzer.py,
since the desired output IS prose.
"""

from core.llm_provider import generate

EMAIL_SYSTEM_PROMPT = """You are an expert professional communications writer.
You write clear, concise emails that get to the point quickly, match the
requested tone exactly, and never use generic filler phrases like "I hope
this email finds you well" unless the user's tone explicitly calls for
formality. You return ONLY the email itself -- no preamble, no "Here's your
email:", no explanation. If a subject line is appropriate, include it as the
first line prefixed with "Subject: "."""

EMAIL_PROMPT_TEMPLATE = """Write an email based on this request:

REQUEST: {request}

TONE: {tone}
LENGTH: {length}

Write only the email (with a Subject: line if appropriate). No commentary before or after."""


LINKEDIN_SYSTEM_PROMPT = """You are a professional LinkedIn content writer who
understands what makes posts get engagement without sounding like engagement
bait. You avoid clichés like "I'm humbled to announce" or excessive emoji use
unless the requested tone calls for it. You write in short paragraphs (1-3
sentences each) with line breaks for readability, since that's how LinkedIn
posts are actually read. You return ONLY the post text -- no preamble, no
explanation, no hashtag spam (3-5 relevant hashtags at the end maximum, only
if appropriate for the topic)."""

LINKEDIN_PROMPT_TEMPLATE = """Write a LinkedIn post based on this request:

REQUEST: {request}

TONE: {tone}
LENGTH: {length}

Write only the post text. No commentary before or after."""


def write_email(
    request: str,
    tone: str = "Professional",
    length: str = "Medium",
    provider: str = "gemini",
) -> str:
    """
    Generate an email based on a plain-language request.

    Args:
        request: What the email needs to say/accomplish, in the user's own words.
        tone: e.g. "Professional", "Friendly", "Formal", "Direct/Brief", "Apologetic"
        length: e.g. "Short", "Medium", "Long"
        provider: Which LLM provider to use.

    Returns:
        The generated email text (including a Subject line if appropriate).
    """
    if not request or not request.strip():
        raise ValueError("request is empty -- describe what the email should say.")

    prompt = EMAIL_PROMPT_TEMPLATE.format(request=request.strip(), tone=tone, length=length)
    return generate(prompt=prompt, provider=provider, system=EMAIL_SYSTEM_PROMPT, temperature=0.7)


def write_linkedin_post(
    request: str,
    tone: str = "Professional",
    length: str = "Medium",
    provider: str = "gemini",
) -> str:
    """
    Generate a LinkedIn post based on a plain-language request.

    Args:
        request: What the post should be about, in the user's own words.
        tone: e.g. "Professional", "Casual", "Inspirational", "Thought Leadership"
        length: e.g. "Short", "Medium", "Long"
        provider: Which LLM provider to use.

    Returns:
        The generated post text.
    """
    if not request or not request.strip():
        raise ValueError("request is empty -- describe what the post should be about.")

    prompt = LINKEDIN_PROMPT_TEMPLATE.format(request=request.strip(), tone=tone, length=length)
    return generate(prompt=prompt, provider=provider, system=LINKEDIN_SYSTEM_PROMPT, temperature=0.8)