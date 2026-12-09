# TRIAD — AI Event Planning Command Center

**Three intelligent agents. One event plan. Fewer surprises.**  
*Plan it. Budget it. Validate it.*

TRIAD is a structured, full-stack three-agent event planning command center built with **React + TypeScript + Tailwind CSS** on the frontend and **FastAPI + Pydantic v2 + Google Gen AI SDK** on the backend.

---

## Problem Solved

Single-prompt LLM event planners frequently mix up arithmetic, create overlapping schedules, skip pre-event/post-event logistics, and leave organizers without an audit trail. TRIAD separates strategic breakdown, tactical execution, deterministic math/time validation, and independent skeptical review into bounded, observable workflows.

---

## Three Independent Agents

1. **Mastermind (Strategic Planner):** Interprets event requirements, breaks work into stage-ordered tasks, identifies dependencies, assigns roles, lists required resources, and surfaces initial risks.
2. **Workhorse (Tactical Execution):** Produces the chronological schedule (`setup`, `core`, `buffer`, `cleanup`), budget allocation **weights** (with explicit contingency reserve), and stage-grouped checklist (`before_event`, `event_day`, `after_event`), and revises drafts when instructed.
3. **Devil's Advocate (Independent Quality Review):** Audits the draft alongside deterministic validation output for timing conflicts, unrealistic durations, missing buffers/contingency, and operational risks. Approves only when checks pass; otherwise sends structured correction instructions back to Workhorse (bounded to **2 revision cycles max**; falls back honestly to `NEEDS_ATTENTION`).

---

## Deterministic Calculation & Validation

AI never computes final money totals or overrides time invariants:
- **Budget Engine (`backend/app/domain/budget.py`):** Converts budgets into integer **paise** and allocates across Workhorse weights via the Hamilton largest-remainder method so `sum(category_paise) == total_budget_paise` exactly. Computes remaining budget, contingency reserve, and cost per guest.
- **Schedule Engine (`backend/app/domain/schedule.py`):** Validates positive duration, chronological non-overlap, dependency completion ordering, cycle freedom, setup/cleanup blocks, and transition buffers using explicit IANA timezones (`Asia/Kolkata` default).
- **Checklist Engine (`backend/app/domain/checklist.py`):** Enforces `before_event`, `event_day`, and `after_event` due-date consistency and acyclic task dependencies.

---

## Architecture & Agent Sequence

See [`docs/architecture/system-design.md`](docs/architecture/system-design.md) for the full Context, Container, Component, State Machine (`IDLE` through `APPROVED` / `NEEDS_ATTENTION` / `FAILED` / `CANCELLED`), and Sequence diagrams.

```mermaid
sequenceDiagram
    actor User
    participant FE as React Frontend
    participant API as FastAPI SSE API
    participant M as Mastermind
    participant W as Workhorse
    participant V as Deterministic Validator
    participant DA as Devil's Advocate
    User->>FE: Event brief (type, date, budget, guests)
    FE->>API: POST /api/v1/plans/stream
    API->>M: Strategic plan
    API->>W: Schedule + budget weights + checklist
    loop Up to 2 revision cycles
        API->>V: Paise math + schedule/checklist invariants
        API->>DA: Independent audit
    end
    API-->>FE: plan.completed (APPROVED or NEEDS_ATTENTION)
```

---

## Directory Structure

```text
triad/
├── AGENTS.md
├── Dockerfile
├── SECURITY.md
├── backend/
│   ├── pyproject.toml
│   ├── uv.lock
│   ├── app/
│   │   ├── main.py
│   │   ├── api/v1/router.py
│   │   ├── agents/ (base, mastermind, workhorse, devils_advocate, prompts)
│   │   ├── orchestration/orchestrator.py
│   │   ├── domain/ (budget, schedule, checklist, state_machine)
│   │   ├── validators/plan_validator.py
│   │   ├── schemas/planning.py
│   │   ├── services/planning_service.py
│   │   ├── infrastructure/gemini_client.py
│   │   └── core/ (config, logging, security)
│   └── tests/ (unit, agent, integration, fixtures)
├── frontend/
│   ├── package.json
│   └── src/
│       ├── app/
│       ├── components/
│       ├── features/
│       ├── hooks/
│       ├── schemas/
│       ├── services/
│       ├── types/
│       └── utils/
├── tests/e2e/
├── docs/ (architecture, security, testing, deployment)
└── scripts/ (check-repository.ps1, check-repository.sh, verify-environment.py)
```

---

## Local Setup

1. Copy `.env.example` to `backend/.env` and enter your Gemini API key locally (never commit `.env`):
   ```bash
   cp .env.example backend/.env
   ```
2. Install and run backend:
   ```bash
   cd backend
   uv sync
   uv run uvicorn app.main:app --reload --port 8080
   ```
3. Install and run frontend (proxies `/api` to `http://127.0.0.1:8080`):
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

---

## Testing & Quality Commands

- **Backend:** `cd backend && uv run ruff check . && uv run ruff format --check . && uv run mypy app tests && uv run pytest --cov=app`
- **Frontend:** `cd frontend && npm run lint && npm run format:check && npm run typecheck && npm run test:run && npm run build`
- **E2E + Accessibility:** `cd frontend && npm run test:e2e`
- **Repository Check:** `pwsh -File scripts/check-repository.ps1` (or `./scripts/check-repository.sh`)

---

## Security & Privacy Notice

- **Backend-Only Credentials:** `GEMINI_API_KEY` stays strictly on the backend and is masked/scrubbed from logs.
- **Privacy Disclosure:** Event brief inputs (`event_type`, `event_date`, `total_budget_inr`, `guest_count`, optional timing/venue fields) are sent over HTTPS to the backend and forwarded to the configured Google Gemini API (`GEMINI_MODEL`, default `gemini-3.6-flash`). No guest names/emails are collected and no database stores plans.

---

## Deployment

See [`docs/deployment/cloud-run.md`](docs/deployment/cloud-run.md) for the multi-stage Docker build, Secret Manager setup, and Cloud Run deployment guide.

## Screenshots

- Workspace overview, timeline, budget breakdown, checklist, and Devil's Advocate review views are verified locally via Playwright (`npm run test:e2e`). Live production screenshots should be added after Cloud Run deployment.

## Known Limitations

- Stateless execution in v1: refreshing the browser clears the in-memory plan unless exported (`JSON`, `CSV`, `ICS`, or Print/PDF).
- Single-instance `asyncio.Semaphore` bounds concurrent runs per container; global rate limiting across scaled Cloud Run instances requires Google Cloud Armor / Load Balancer rules.
