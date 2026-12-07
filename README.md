# InterviewGenius AI

Full-stack, real-time Generative AI Interview Preparation Assistant built with **Next.js (TypeScript, Tailwind CSS, Framer Motion, Recharts)**, **FastAPI (Python, WebSockets, SQLAlchemy, Pydantic)**, **OpenAI API (GPT, Whisper STT, TTS, Embeddings + RAG)**, **PostgreSQL / SQLite**, and **Redis**.

---

## Features

- **Authentication & Profile**: JWT auth (`register`, `login`, `refresh`, `forgot-password`, `reset-password`), profile & avatar upload, preferences, data export, and account deletion.
- **Premium AI Dashboard**: Readiness score, technical/communication/coding metrics, weekly progress & skill proficiency charts, recent activity, and practice goals.
- **AI Resume Analyzer**: PDF/DOCX/TXT extraction, ATS formatting observations, missing skills, resume-specific & project technical questions.
- **Job Description Analyzer**: Requirement extraction, resume-to-JD compatibility chart, missing skills report, and personalized roadmap.
- **Real-Time AI Mock Interview Engine**: WebSocket-powered live voice & text interviews, adaptive difficulty, animated AI interviewer avatar with real Web Audio API waveform, Whisper STT + OpenAI TTS (with browser Web Speech API fallback), optional Live Answer Copilot, and multilingual support (English, Hindi, Telugu, Spanish, French, German).
- **Isolated Coding Interview Sandbox**: Multi-language problem generation (Python, JavaScript, C++, Java), sample & hidden test execution in a restricted subprocess sandbox, and AI complexity/code review.
- **STAR Answer Builder & Learning Coach**: Behavioral STAR structuring without fabricating experiences, saved answers library, daily challenges, flashcards, and quizzes.
- **Analytics & PDF Reports**: Historical progression, skill gap analyzer, user-controlled interview memory, and downloadable PDF interview reports.

---

## Configuration (`.env`)

Copy `.env.example` to `.env` in the project root:

```bash
cp .env.example .env
```

Set your OpenAI API key in `.env`:

```env
AI_MODE=openai
OPENAI_API_KEY=sk-your-actual-openai-key
OPENAI_MODEL=gpt-4o-mini
```

> **Development Mock Mode**: If `AI_MODE=mock` or `OPENAI_API_KEY` is left unset/placeholder, the backend runs in deterministic mock mode (clearly labeled `"ai_mode_used": "mock"` in API responses) so you can develop and run tests without spending API credits.

---

## Local Development Setup

### 1. Backend (FastAPI)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

- Swagger / OpenAPI docs: `http://localhost:8000/docs`
- Health check: `http://localhost:8000/health`

### 2. Frontend (Next.js)

```powershell
cd frontend
npm install
npm run dev
```

- App URL: `http://localhost:3000`

---

## Running Tests

### Backend Integration & API Tests (Pytest)

```powershell
cd backend
.\.venv\Scripts\pytest.exe -v
```

### Frontend Production Build Check

```powershell
cd frontend
npm run build
```

---

## Production Deployment (Docker Compose)

```bash
cp .env.example .env
# Update OPENAI_API_KEY, SECRET_KEY, and PostgreSQL credentials in .env
docker compose up --build -d
```

Services started:
- `postgres` (PostgreSQL 16) on port `5432`
- `redis` (Redis 7) on port `6379`
- `backend` (FastAPI + Uvicorn) on port `8000`
- `frontend` (Next.js production server) on port `3000`
