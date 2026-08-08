"""
voice.py
--------
Voice I/O: speech-to-text (faster-whisper) and text-to-speech (gTTS).

Two more genuinely distinct AI technologies from the rest of the app:
    - faster-whisper runs OpenAI's Whisper speech-recognition model LOCALLY
      (no API key, no per-request cost) -- a different model architecture
      entirely from the text LLMs and embeddings used elsewhere.
    - gTTS wraps Google Translate's text-to-speech voice synthesis, again
      with no API key required.
"""

import io
import tempfile
from pathlib import Path
from typing import Optional

from faster_whisper import WhisperModel
from gtts import gTTS

# "base" is a good speed/accuracy tradeoff for a demo app running on CPU.
# Options (smallest/fastest -> largest/most accurate): tiny, base, small, medium, large-v3
WHISPER_MODEL_SIZE = "base"

_whisper_model: Optional[WhisperModel] = None


class VoiceError(Exception):
    pass


def _get_whisper_model() -> WhisperModel:
    """Lazy-load the Whisper model once and reuse it (avoids reloading per request)."""
    global _whisper_model
    if _whisper_model is None:
        # compute_type="int8" keeps it fast and lightweight on CPU-only machines.
        _whisper_model = WhisperModel(WHISPER_MODEL_SIZE, device="cpu", compute_type="int8")
    return _whisper_model


def transcribe_audio(audio_bytes: bytes, filename_hint: str = "audio.wav") -> str:
    """
    Transcribe speech in an audio clip to text using Whisper (runs locally).

    Args:
        audio_bytes: Raw audio bytes (wav/mp3/m4a/etc -- ffmpeg handles format detection).
        filename_hint: Original filename, used only to pick a matching temp file suffix.

    Returns:
        The transcribed text.

    Raises:
        VoiceError: if transcription fails.
    """
    if not audio_bytes:
        raise VoiceError("No audio data received.")

    suffix = Path(filename_hint).suffix or ".wav"

    try:
        # faster-whisper needs a file path (or numpy array) -- writing to a temp
        # file is the simplest reliable path for arbitrary uploaded audio formats.
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
            tmp.write(audio_bytes)
            tmp_path = tmp.name

        model = _get_whisper_model()
        segments, _info = model.transcribe(tmp_path, beam_size=5)
        text = " ".join(segment.text.strip() for segment in segments)
        return text.strip()
    except Exception as e:
        raise VoiceError(f"Transcription failed: {e}")
    finally:
        Path(tmp_path).unlink(missing_ok=True)  # clean up the temp file either way


def text_to_speech(text: str, lang: str = "en") -> bytes:
    """
    Convert text to spoken audio (MP3 bytes) using gTTS.

    Args:
        text: The text to speak.
        lang: Language code (e.g. "en", "hi", "es").

    Returns:
        MP3 audio as raw bytes.

    Raises:
        VoiceError: if synthesis fails.
    """
    if not text or not text.strip():
        raise VoiceError("No text provided to speak.")

    try:
        tts = gTTS(text=text.strip(), lang=lang)
        buffer = io.BytesIO()
        tts.write_to_fp(buffer)
        buffer.seek(0)
        return buffer.read()
    except Exception as e:
        raise VoiceError(f"Text-to-speech failed: {e}")