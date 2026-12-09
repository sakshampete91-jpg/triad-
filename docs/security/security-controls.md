# Security Controls — TRIAD

- **Backend-Only API Key:** `GEMINI_API_KEY` is read via Pydantic `Settings` solely on the backend and masked (`repr=False`) plus scrubbed from logs via `SecretRedactingFilter`.
- **Untrusted Input Handling:** `EventBriefRequest` uses `extra="forbid"`, strict numeric/date/timezone validation, control-character normalization, and XML-tag prompt wrapping (`<event_type>`, `<venue_context>`) with explicit directive-filtering patterns.
- **Output Validation & Safe Rendering:** Model responses are constrained to strict Pydantic schemas (`response_schema`), never executed, and rendered strictly as React text nodes (`dangerouslySetInnerHTML` is absent). CSV exports neutralize spreadsheet formula prefixes (`=`, `+`, `-`, `@`, `\t`, `\r`).
- **HTTP Security Headers & CORS:** FastAPI middleware enforces `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, and `Content-Security-Policy`; CORS allows only explicit configured origins.
- **Stateless Privacy Boundary:** Event brief data is sent to the configured Gemini model to produce the plan. No guest personal data is requested and no persistent event database is attached.
