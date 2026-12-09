# TRIAD — Workspace Development Rules (`AGENTS.md`)

## 1. Project Identity
- **Product Name:** TRIAD
- **Subtitle:** AI Event Planning Command Center
- **Tagline:** "Three intelligent agents. One event plan. Fewer surprises."
- **Branding Rule:** Never include external event, organiser, competition, or team branding in source code, UI, docs, package metadata, comments, or commit messages.

## 2. Technology Stack
- **Frontend:** React, TypeScript (strict), Vite, Tailwind CSS, Lucide React, React Hook Form, Zod, Vitest, React Testing Library, Playwright, Axe accessibility testing.
- **Backend:** Python 3.12+, FastAPI, Pydantic v2, Pydantic Settings, official `google-genai` SDK (`>=3.8.0`), Pytest, Ruff, Mypy.
- **Default Gemini Model:** Configurable via `GEMINI_MODEL` (default `gemini-3.6-flash`). Never hardcode or invent unsupported model names.
- **Runtime & Deployment:** Multi-stage `Dockerfile` (Node build -> Python runtime serving FastAPI API + built static SPA) targeting Google Cloud Run with Secret Manager.

## 3. Architecture & Separation Rules
- Strictly separate Presentation (React UI), API (`api/v1/`), Orchestration (`orchestration/`), AI Agents (`agents/`), Prompts (`agents/prompts.py`), Domain Math (`domain/`), Validators (`validators/`), Infrastructure (`infrastructure/`), and Configuration (`core/`).
- The frontend **must never** call Gemini directly. All Gemini calls happen strictly on the backend.
- AI is never the source of truth for money, percentages, dates, or durations. All currency (integer paise, largest-remainder allocation) and schedule/time math (`Asia/Kolkata` default, explicit timezone) must run deterministically in Python.
- Three genuinely independent agent responsibilities (`Mastermind`, `Workhorse`, `Devil's Advocate`) with separate model calls, instructions, schemas, timeouts, and a bounded maximum of **2 revision cycles**.

## 4. Code Quality & Formatting
- Keep modules focused, small, and single-purpose with explicit types and clean error handling.
- Never minify source code, leave TODOs for mandatory features, add non-functional buttons, fake AI responses, duplicate business logic, or swallow exceptions broadly.
- Frontend formatting/lint: ESLint + Prettier + `tsc --noEmit`.
- Backend formatting/lint/types: `ruff check`, `ruff format --check`, `mypy`.

## 5. Security & No-Secret Policy
- `GEMINI_API_KEY` is backend-only and loaded via environment variables / Cloud Run Secret Manager.
- Never commit `.env`, API keys, service account JSON, credentials, or sensitive test fixtures.
- `.env.example` contains placeholders only.
- Treat all user text and model outputs as untrusted: enforce input size limits, prompt-injection delimiters/instructions, strict Pydantic schema validation, safe React text rendering (no raw HTML injection), CORS origin restrictions, and security headers.
- Explain clearly in UI/docs that event brief data is transmitted to the configured backend Gemini service (do not claim local-only AI processing).

## 6. Testing & Verification Commands
Run before any commit or push:
- Backend: `uv run ruff check . && uv run ruff format --check . && uv run mypy app tests && uv run pytest --cov=app`
- Frontend: `npm.cmd run lint && npm.cmd run format:check && npm.cmd run typecheck && npm.cmd run test:run && npm.cmd run build`
- E2E: `npx.cmd playwright test`
- Repository hygiene: `pwsh -File scripts/check-repository.ps1` (or `./scripts/check-repository.sh`)

## 7. GitHub & Branch Rules
- Single branch only: `main`. Do not create extra branches or Git worktrees.
- Public repository must stay comfortably below **10 MB**.
- Exclude `node_modules`, `.venv`, caches, `dist`, logs, and `.env` via `.gitignore` and `.dockerignore`.
- Never use force-push or blind `git add .` without inspecting `git status` and `git diff`.
