# EduAdapt — AI-Powered Adaptive Learning & Assessment System

Team **RuntimeTerror** · IBM SkillsBuild AI Automation & Intelligent Solutions Internship
Architecture: modular monolith · FastAPI + PostgreSQL + React/Tailwind · IBM Granite (direct API, no LangChain/LangGraph)

## What it does
Teachers upload PDF/DOCX material → text is extracted, cleaned, chunked and grouped into topics → IBM Granite
generates MCQs (4 options, answer, explanation, difficulty) → teachers review/edit/approve → assessments are created and
assigned → students attempt them, get auto-evaluated results → the adaptive engine finds weak/strong topics, adjusts
difficulty and writes revision recommendations → dashboards for both roles.

## Quick start (Docker)
```bash
cp .env.example .env        # set SECRET_KEY; add Granite credentials (optional)
docker compose up --build
```
- App: http://localhost:3000  · API docs (Swagger): http://localhost:8000/docs · Health: http://localhost:8000/api/health

## Local development
```bash
# Backend (uses SQLite by default; set DATABASE_URL for PostgreSQL)
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload            # http://localhost:8000

# Frontend
cd frontend
npm install
npm run dev                          # http://localhost:5173 (proxies /api to :8000)
```

## IBM Granite
Set `GRANITE_API_KEY`, `GRANITE_PROJECT_ID` (and optionally `GRANITE_MODEL_ID`, `GRANITE_API_URL`) in `.env`.
The client (`backend/modules/question_generation/granite_client.py`) gets an IAM token and calls the watsonx.ai
text-generation endpoint with `httpx`, then parses and validates the JSON with Pydantic (invalid items are dropped;
a response with no valid questions returns a standardized `INVALID_AI_RESPONSE` error).
**With no API key the app falls back to an offline cloze-style generator** so the full workflow can be demoed and tested;
`/api/health` reports `ai_mode`. Questions from the fallback are simple fill-in-the-blank items, not Granite quality.

## Tests
```bash
cd backend && pytest
```
Covers: both complete workflows (teacher + student), auth rules, role/ownership enforcement, answer-key non-disclosure,
document validation, question editing, Granite response parsing, adaptive difficulty.
Postman: import `http://localhost:8000/openapi.json` to get every endpoint.

## Project layout (per TRD)
```
backend/
  main.py  database.py  config.py
  modules/{auth, document_processing, question_generation, assessment_management, learning_engine, analytics}/
      routes.py  service.py  [granite_client.py / similarity.py]  tests/
  shared/{models, schemas, utilities}
  tests/
frontend/src/{modules, components, services, hooks, App.jsx}
```

## API (all under `/api`)
| Area | Endpoints |
|---|---|
| Auth | POST `/auth/register`, `/auth/login`, `/auth/logout` · GET `/auth/me`, `/auth/students` (teacher) |
| Documents | POST `/documents/upload` · GET `/documents`, `/documents/{id}`, `/documents/{id}/chunks` · DELETE `/documents/{id}` |
| Questions | POST `/questions/generate` · GET `/questions`, `/questions/{id}` · PUT `/questions/{id}` · POST `/questions/{id}/approve`, `/reject` |
| Assessments | POST `/assessments` · GET `/assessments`, `/assessments/{id}` · POST `/assessments/{id}/assign`, `/assessments/{id}/submit` |
| Evaluation & learning | GET `/results/{attempt_id}`, `/performance/{student_id}`, `/learning/weak-topics`, `/learning/recommendations` |
| Analytics | GET `/analytics/overview`, `/analytics/topics`, `/analytics/assessments`, `/analytics/progress` |

Errors use one shape: `{"success": false, "error": {"code", "message", "details"}}`.

## Design decisions worth knowing
- **Security:** bcrypt hashes, JWT, role checks on every route, teachers only see their own documents/questions/
  assessments, students only their own records, and the answer key is never sent to a student before submission.
- **Adaptive logic:** per-topic accuracy accumulates across attempts; ≥80 % = strong (difficulty steps up),
  <60 % = weak (steps down); thresholds live in `config.py`.
- **Duplicate detection:** Sentence Transformers (`all-MiniLM-L6-v2`) cosine similarity; falls back to bag-of-words
  cosine if the model can't load. Duplicates are flagged for the teacher, not auto-removed.
- **Topics:** identified with keyword frequency over groups of chunks (no LLM call) — simple and offline.
- **Tables** are created on startup (`create_all`). For production schema changes add Alembic migrations.
- Teacher accounts are self-registered, as the PRD specifies; restrict this before any public deployment.

## Branch strategy
`main` · `develop` · `feature/auth` · `feature/document-processing` · `feature/question-generation` ·
`feature/assessment` · `feature/adaptive-learning` · `feature/analytics-integration`
