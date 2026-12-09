# TRIAD — System Architecture Design

> **Product:** TRIAD — AI Event Planning Command Center  
> **Architecture Style:** Modular Monolith Container (React SPA + FastAPI Orchestrator + Independent Gemini Agents + Deterministic Domain Engines)

---

## A. System Context Diagram

```mermaid
flowchart LR
    Organiser["Event Organiser (Browser)"]
    SPA["TRIAD Web Application (React + TypeScript SPA)"]
    API["TRIAD Backend (FastAPI on Google Cloud Run)"]
    Secrets["Secret Manager & Environment Config Boundary"]
    Gemini["Google Gemini API Service (google-genai SDK)"]

    Organiser -->|"Enters brief, monitors progress, inspects & exports plan (HTTPS)"| SPA
    SPA -->|"POST /api/v1/plans/stream (SSE over HTTPS)"| API
    Secrets -->|"Injects GEMINI_API_KEY & runtime settings"| API
    API -->|"Structured-output agent calls (HTTPS + API Key)"| Gemini
```

---

## B. Container Architecture Diagram

```mermaid
flowchart TB
    subgraph Client["Browser Runtime"]
        UI["React + Vite + Tailwind CSS UI"]
        Zod["Client Zod Validation & SSE Stream Client"]
        Export["Client Export Engine (JSON / CSV / ICS / Print)"]
        UI --> Zod
        UI --> Export
    end

    subgraph CloudRun["Google Cloud Run Container (Non-Root Python Runtime)"]
        Static["FastAPI Static Asset Server (Built SPA)"]
        APIRouter["API Layer (/api/v1/health, /ready, /plans, /plans/stream)"]
        Orch["Event Planning Orchestrator & State Machine"]
        Mastermind["Agent 1: Mastermind (Strategy & Breakdown)"]
        Workhorse["Agent 2: Workhorse (Schedule, Budget Weights, Checklist)"]
        Advocate["Agent 3: Devil's Advocate (Independent Audit)"]
        Det["Deterministic Validation & Calculation Engine (Budget Paise, Schedule, Checklist)"]
        Adapter["Gemini Model Adapter (google-genai SDK, timeouts, structured output)"]

        APIRouter --> Orch
        Orch --> Mastermind
        Orch --> Workhorse
        Orch --> Advocate
        Orch --> Det
        Mastermind --> Adapter
        Workhorse --> Adapter
        Advocate --> Adapter
    end

    Zod <-->|"REST / POST SSE"| APIRouter
    Adapter <-->|"HTTPS / JSON Schema"| GeminiAPI["Gemini API"]
```

---

## C. Component Ownership

| Layer / Module | Location | Responsibility |
|---|---|---|
| Presentation & State | `frontend/src/features/*`, `frontend/src/app/*` | Form validation, SSE subscription, accessible tabs, exports |
| Client Schemas & API | `frontend/src/schemas/*`, `frontend/src/services/*` | Strict request/event parsing, request cancellation via `AbortController` |
| API Routes | `backend/app/api/v1/*` | Thin HTTP/SSE route handlers, concurrency guard, safe error mapping |
| Orchestrator | `backend/app/orchestration/*` | Explicit state machine, bounded revision loop (max 2 cycles), SSE event emission |
| AI Agents | `backend/app/agents/*` | Separate `Mastermind`, `Workhorse`, and `DevilsAdvocate` implementations + prompts |
| Deterministic Engines | `backend/app/domain/*` | Integer-paise budget largest-remainder math, Asia/Kolkata schedule & dependency math, checklist stage assignment |
| Validators | `backend/app/validators/*` | Cross-checking Workhorse output against deterministic constraints |
| Infrastructure & Config | `backend/app/infrastructure/*`, `backend/app/core/*` | `google-genai` SDK wrapper, timeouts, PII-safe structured logging, `Pydantic Settings` |

---

## D. Agent Execution Sequence

```mermaid
sequenceDiagram
    actor User
    participant FE as React Frontend
    participant API as FastAPI /api/v1/plans/stream
    participant Orch as Orchestrator
    participant M as Mastermind Agent
    participant W as Workhorse Agent
    participant V as Deterministic Validator
    participant DA as Devil's Advocate Agent

    User->>FE: Submit Event Brief (type, date, budget, guests)
    FE->>API: POST /api/v1/plans/stream
    API->>Orch: Start Run (VALIDATING_INPUT -> PLANNING)
    Orch-->>FE: SSE run.started, agent.started(mastermind)
    Orch->>M: Generate objectives, task breakdown, dependencies, risks
    M-->>Orch: Structured MastermindPlan
    Orch-->>FE: SSE agent.completed(mastermind)

    Orch->>W: Generate schedule, category weights, checklist
    W-->>Orch: Structured WorkhorseDraft
    Orch-->>FE: SSE agent.completed(workhorse)

    loop Up to 2 bounded revision cycles
        Orch->>V: Compute paise budget & validate schedule/checklist rules
        V-->>Orch: ComputedPlan + ValidationReport
        Orch-->>FE: SSE validation.completed

        Orch->>DA: Inspect draft + deterministic findings
        DA-->>Orch: DevilsAdvocateReview (approved / revision_required + corrections)
        Orch-->>FE: SSE review.completed

        alt Approved and no critical deterministic errors
            Note over Orch: Transition to APPROVED
        else Revision required and cycle < 2
            Orch-->>FE: SSE revision.started
            Orch->>W: Revise draft using structured correction instructions
            W-->>Orch: Revised WorkhorseDraft
            Orch-->>FE: SSE agent.completed(workhorse)
        else Cycle == 2 and unresolved critical issues remain
            Note over Orch: Transition to NEEDS_ATTENTION (never falsely APPROVED)
        end
    end

    Orch-->>FE: SSE plan.completed (Final EventPlanResponse)
    FE-->>User: Render Overview, Schedule, Budget, Checklist, Review & Exports
```

---

## E. State-Machine Design

Allowed execution states:
- `IDLE`
- `VALIDATING_INPUT`
- `PLANNING`
- `EXECUTING`
- `VALIDATING`
- `REVIEWING`
- `REVISION_REQUIRED`
- `REWORKING`
- `APPROVED`
- `NEEDS_ATTENTION`
- `FAILED`
- `CANCELLED`

Permitted transitions:
- `IDLE -> VALIDATING_INPUT`
- `VALIDATING_INPUT -> PLANNING | FAILED | CANCELLED`
- `PLANNING -> EXECUTING | FAILED | CANCELLED`
- `EXECUTING -> VALIDATING | FAILED | CANCELLED`
- `VALIDATING -> REVIEWING | FAILED | CANCELLED`
- `REVIEWING -> APPROVED | REVISION_REQUIRED | NEEDS_ATTENTION | FAILED | CANCELLED`
- `REVISION_REQUIRED -> REWORKING | NEEDS_ATTENTION | CANCELLED`
- `REWORKING -> VALIDATING | FAILED | CANCELLED`

Terminal states: `APPROVED`, `NEEDS_ATTENTION`, `FAILED`, `CANCELLED`. Any invalid transition raises a domain `InvalidStateTransitionError`.

---

## F. Data Flow & Privacy Boundary

- **Client -> Backend (HTTPS):** `EventBriefRequest` (`event_type`, `event_date`, `total_budget_inr`, `guest_count`, optional `duration_hours`, `start_time`, `timezone`, `venue_context`). Guest names/emails are never collected.
- **Backend In-Memory Processing:** State machine, deterministic integer-paise budget engine, time-overlap & dependency validator, SSE stream serialization. Zero database persistence in v1 (stateless).
- **Backend -> Gemini API:** Sanitized/delimited structured prompt containing the brief and intermediate structured plans. Event brief strings are wrapped as untrusted user data so injection payloads cannot override system roles.
- **Backend -> Client:** Concise structured outputs (`MastermindPlan`, `ScheduleItem[]`, `BudgetSummary`, `ChecklistItem[]`, `DevilsAdvocateReview`, `ValidationIssue[]`, `AgentTrace[]`). Model chain-of-thought and raw system prompts are never sent to the browser.

---

## G. API Design (`/api/v1`)

| Method | Path | Purpose | Status Codes |
|---|---|---|---|
| `GET` | `/api/v1/health` | Liveness check (`status`, `version`) | `200` |
| `GET` | `/api/v1/ready` | Readiness check (config & client readiness without exposing secrets) | `200`, `503` |
| `POST` | `/api/v1/plans` | Synchronous plan generation returning `EventPlanResponse` | `200`, `422`, `429`, `502`, `504` |
| `POST` | `/api/v1/plans/stream` | `text/event-stream` POST SSE stream emitting typed orchestration events | `200`, `422`, `429`, `500` (stream `run.failed`) |

Typed SSE Events:
`run.started`, `agent.started`, `agent.completed`, `validation.completed`, `review.completed`, `revision.started`, `plan.completed`, `run.failed`.

---

## H. Security Architecture

1. **Secret Boundary:** `GEMINI_API_KEY` exists solely in backend runtime env / Google Secret Manager; never exposed in `VITE_*` variables, logs, error responses, or Docker image layers.
2. **Prompt-Injection Defense:** User text fields (`event_type`, `venue_context`) are length-bounded, stripped of control characters, wrapped in explicit `<untrusted_event_input>` delimiters with system instructions forbidding execution of user directives, and parsed strictly against Pydantic `response_schema`.
3. **XSS Protection:** React renders all AI-generated strings as plain text nodes (no `dangerouslySetInnerHTML`); CSV cells neutralize formula-injection prefixes (`=`, `+`, `-`, `@`).
4. **Abuse & Concurrency Controls:** Bounded `asyncio.Semaphore` per container instance, hard per-agent timeouts (`GEMINI_TIMEOUT_SECONDS`), bounded retries (`1` transient retry), max `2` revision cycles. Cloud Run `--concurrency`, `--max-instances`, and Cloud Armor / Load Balancer rate limits provide cross-instance protection in production.
5. **Security Headers & CORS:** FastAPI middleware sets `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, and strict CSP; CORS origins default to explicit allowlist.

---

## I. Deployment Architecture

- **Multi-stage Docker Build:**
  1. `node:22-alpine` builds `frontend/` into `/app/frontend/dist`.
  2. `python:3.12-slim` runs `uvicorn app.main:app` as non-root `triad` user on `$PORT` (default `8080`), serving `/api/v1/*` and compiled SPA assets from `/app/static`.
- **Cloud Run Configuration:** Injects `GEMINI_API_KEY` from Google Cloud Secret Manager (`--set-secrets GEMINI_API_KEY=gemini-api-key:latest`), sets `ENVIRONMENT=production`, and scopes runtime service account to Secret Manager Secret Accessor only.
