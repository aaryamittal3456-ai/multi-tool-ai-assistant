# 🧠 AI Productivity Hub

A multi-tool AI productivity suite built with Streamlit, combining several genuinely
distinct AI technologies (not just one LLM wearing different prompts) behind a
clean, provider-agnostic architecture.

**[Live Demo](#)** *(add your Streamlit Cloud URL here after deploying)*

## Features

| Tool | What it does | AI Technology |
|---|---|---|
| 📄 **Resume Analyzer** | Structured, ATS-aware resume feedback with line-by-line edit suggestions | LLM (structured JSON output) |
| ✉️ **Email & LinkedIn Writer** | Drafts emails and LinkedIn posts in any tone/length | LLM (prompt engineering) |
| 💬 **PDF Chat** | Ask questions about any uploaded document, grounded in its actual content | RAG — local embeddings (Sentence-Transformers) + FAISS vector search + LLM |
| 🎙️ **Voice I/O** | Speech-to-text and text-to-speech | Whisper (local, no API key) + gTTS |
| 🎤 **Interview Question Generator** | Realistic, role-specific practice questions | LLM (structured JSON output) |

Plus: user accounts (SQLite + salted password hashing), per-user history across all
tools, and light/dark theming.

## Tech Stack

- **Frontend/App:** Streamlit
- **LLM:** Google Gemini (`google-genai`), optional OpenAI — swappable via a single
  provider-agnostic `generate()` function
- **RAG:** `sentence-transformers` (local embeddings) + FAISS (vector search)
- **Voice:** `faster-whisper` (local speech-to-text), `gTTS` (text-to-speech)
- **Storage:** SQLite (users + history)
- **File parsing:** `pdfplumber`, `python-docx`

## Architecture
app/
├── main.py # Entry point: auth gate, theme, navigation
├── core/ # Business logic, no Streamlit imports -- testable in isolation
│ ├── llm_provider.py # Provider-agnostic LLM layer (Gemini / OpenAI)
│ ├── resume_analyzer.py
│ ├── content_writer.py
│ ├── rag.py # Chunking, embedding, FAISS indexing, retrieval
│ ├── voice.py
│ └── interview_questions.py
├── pages/ # One Streamlit page per tool (UI only)
├── utils/
│ ├── auth.py # Login/signup gate, used by every page
│ ├── db.py # SQLite: users + history
│ ├── theme.py # Light/dark CSS, shared UI components
│ └── file_reader.py # PDF/DOCX/TXT text extraction

Every feature follows the same separation: **UI page → core module → `llm_provider.generate()`**,
which is what makes it easy to add new tools or swap AI providers without touching
the UI layer.

## Running Locally

```bash
git clone <your-repo-url>
cd ai-productivity-hub
pip install -r requirements.txt
cp .env.example .env   # then paste your Gemini API key in
streamlit run app/main.py
```

You'll also need **ffmpeg** installed system-wide for the Voice tool (speech
transcription). See `packages.txt` for the Streamlit Cloud equivalent.

### Getting a free Gemini API key
1. Go to [aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey)
2. Create a key, paste it into `.env` as `GEMINI_API_KEY=...`

## Known Limitations

- SQLite storage is file-based -- on ephemeral hosting (e.g. Streamlit Community
  Cloud), user accounts and history reset on redeploy/restart.
- The keyless free tier of any given LLM provider is rate-limited; heavy usage
  will need a paid key.
- Voice transcription runs the Whisper "base" model locally, which favors speed
  over maximum accuracy -- swap the model size in `core/voice.py` if needed.

## License

MIT
