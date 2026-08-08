"""
llm_provider.py
----------------
Provider-agnostic LLM layer.

Every AI feature in the app (Resume Analyzer, Email Writer, Quiz Generator,
etc.) calls generate() instead of talking to Gemini/OpenAI directly. This
means:
  - Swapping providers = changing one config value, not rewriting features.
  - Each feature module stays clean: it just writes a prompt and reads text back.
  - Adding a new provider (e.g. Claude, Groq) later only touches this file.

Usage:
    from core.llm_provider import generate

    response = generate(
        prompt="Summarize this text: ...",
        provider="gemini",          # or "openai"
        system="You are a helpful assistant.",
        temperature=0.7,
    )
"""

import os
from dataclasses import dataclass
from typing import Optional

# --------------------------------------------------------------------------
# Config: which providers are available, and their default models.
# API keys are read from environment variables (set via .env / Streamlit secrets).
# --------------------------------------------------------------------------

DEFAULT_PROVIDER = os.getenv("DEFAULT_LLM_PROVIDER", "gemini")

MODEL_DEFAULTS = {
    "gemini": "gemini-flash-latest",
    "openai": "gpt-4o-mini",
}
def get_available_providers() -> list[str]:
    """
    Return only the providers that actually have an API key configured.

    Used to populate the provider dropdown in the UI so users never see an
    option that's guaranteed to fail -- the underlying provider-agnostic
    architecture still supports both, this just keeps the UI honest about
    what's usable right now.
    """
    available = []
    if os.getenv("GEMINI_API_KEY"):
        available.append("gemini")
    if os.getenv("OPENAI_API_KEY"):
        available.append("openai")
    return available or ["gemini"]  # fall back so the UI never shows an empty dropdown

@dataclass
class LLMResponse:
    text: str
    provider: str
    model: str
    raw: Optional[dict] = None


class LLMError(Exception):
    """Raised when a provider call fails, so UI code can show a clean message."""
    pass


# --------------------------------------------------------------------------
# Provider-specific callers. Each one takes the same inputs and returns
# an LLMResponse, so the public generate() function can treat them identically.
# --------------------------------------------------------------------------

def _call_gemini(prompt: str, system: Optional[str], temperature: float, model: str) -> LLMResponse:
    from google import genai
    from google.genai import types

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise LLMError("GEMINI_API_KEY is not set. Add it to your .env file.")

    client = genai.Client(api_key=api_key)

    try:
        result = client.models.generate_content(
            model=model,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=system,
                temperature=temperature,
            ),
        )
        return LLMResponse(text=result.text, provider="gemini", model=model)
    except Exception as e:
        raise LLMError(f"Gemini request failed: {e}")


def _call_openai(prompt: str, system: Optional[str], temperature: float, model: str) -> LLMResponse:
    from openai import OpenAI

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise LLMError("OPENAI_API_KEY is not set. Add it to your .env file.")

    client = OpenAI(api_key=api_key)

    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    try:
        result = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
        )
        return LLMResponse(text=result.choices[0].message.content, provider="openai", model=model)
    except Exception as e:
        raise LLMError(f"OpenAI request failed: {e}")


_PROVIDERS = {
    "gemini": _call_gemini,
    "openai": _call_openai,
}


# --------------------------------------------------------------------------
# Public API
# --------------------------------------------------------------------------

def generate(
    prompt: str,
    provider: str = DEFAULT_PROVIDER,
    system: Optional[str] = None,
    temperature: float = 0.7,
    model: Optional[str] = None,
) -> str:
    """
    Generate text from the given prompt using the specified provider.

    Args:
        prompt: The user-facing prompt / instruction.
        provider: "gemini" or "openai". Defaults to DEFAULT_LLM_PROVIDER env var.
        system: Optional system instruction (persona, constraints, output format).
        temperature: Sampling temperature (0 = deterministic, 1 = creative).
        model: Override the default model for the chosen provider.

    Returns:
        The generated text as a plain string.

    Raises:
        LLMError: if the provider is unknown or the API call fails.
    """
    if provider not in _PROVIDERS:
        raise LLMError(f"Unknown provider '{provider}'. Available: {list(_PROVIDERS.keys())}")

    resolved_model = model or MODEL_DEFAULTS[provider]
    response = _PROVIDERS[provider](prompt, system, temperature, resolved_model)
    return response.text


def generate_with_fallback(
    prompt: str,
    providers: list[str] = ("gemini", "openai"),
    system: Optional[str] = None,
    temperature: float = 0.7,
) -> str:
    """
    Try providers in order; if one fails (missing key, rate limit, outage),
    fall back to the next. Useful for a resilient demo during interviews.
    """
    last_error = None
    for provider in providers:
        try:
            return generate(prompt, provider=provider, system=system, temperature=temperature)
        except LLMError as e:
            last_error = e
            continue
    raise LLMError(f"All providers failed. Last error: {last_error}")
