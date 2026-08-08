"""
4_Voice.py
----------
Streamlit page for Voice Input (speech-to-text) and Voice Output (text-to-speech).
"""

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

import streamlit as st
from core.voice import transcribe_audio, text_to_speech, VoiceError
from core.llm_provider import generate, LLMError

st.set_page_config(page_title="Voice I/O", page_icon="🎙️", layout="wide")

st.title("🎙️ Voice Input & Output")

from core.llm_provider import get_available_providers
provider = st.sidebar.selectbox("AI Provider", get_available_providers(), index=0)

stt_tab, tts_tab = st.tabs(["🎤 Speech to Text", "🔊 Text to Speech"])

# --------------------------------------------------------------------------
# Speech to Text
# --------------------------------------------------------------------------
with stt_tab:
    st.caption("Record or upload audio -- transcribed locally with Whisper (no API key needed).")

    audio_value = st.audio_input("Record your voice")
    uploaded_audio = st.file_uploader("...or upload an audio file instead", type=["wav", "mp3", "m4a", "ogg"])

    audio_source = audio_value or uploaded_audio

    if audio_source and st.button("Transcribe", type="primary"):
        with st.spinner("Transcribing with Whisper (running locally)..."):
            try:
                filename = getattr(audio_source, "name", "recording.wav")
                transcript = transcribe_audio(audio_source.getvalue(), filename)
            except VoiceError as e:
                st.error(str(e))
                transcript = None

        if transcript:
            if not transcript.strip():
                st.warning("No speech detected in that audio.")
            else:
                st.session_state.voice_transcript = transcript
                st.text_area("Transcript", value=transcript, height=150)
                st.download_button("Download transcript (.txt)", data=transcript, file_name="transcript.txt")

    # Optional: send the transcript straight to the LLM, tying voice into the rest of the app
    if st.session_state.get("voice_transcript"):
        st.divider()
        if st.button("Ask AI about this transcript"):
            with st.spinner(f"Asking {provider}..."):
                try:
                    answer = generate(
                        prompt=st.session_state.voice_transcript,
                        provider=provider,
                        system="You are a helpful assistant. Respond concisely to the user's spoken request.",
                    )
                    st.write(answer)
                except LLMError as e:
                    st.error(f"AI request failed: {e}")

# --------------------------------------------------------------------------
# Text to Speech
# --------------------------------------------------------------------------
with tts_tab:
    st.caption("Type text and generate spoken audio.")

    text_input = st.text_area(
        "Text to speak",
        placeholder="Type something to hear it read aloud...",
        height=150,
    )

    lang = st.selectbox(
        "Language",
        options=["en", "hi", "es", "fr", "de", "ja", "zh-CN"],
        format_func=lambda code: {
            "en": "English", "hi": "Hindi", "es": "Spanish", "fr": "French",
            "de": "German", "ja": "Japanese", "zh-CN": "Chinese (Simplified)",
        }.get(code, code),
    )

    if st.button("Generate Speech", type="primary"):
        if not text_input.strip():
            st.warning("Type some text first.")
        else:
            with st.spinner("Generating audio..."):
                try:
                    audio_bytes = text_to_speech(text_input, lang=lang)
                except VoiceError as e:
                    st.error(str(e))
                    audio_bytes = None

            if audio_bytes:
                st.audio(audio_bytes, format="audio/mp3")
                st.download_button(
                    "Download Audio (.mp3)",
                    data=audio_bytes,
                    file_name="speech.mp3",
                    mime="audio/mp3",
                )