# Security Policy — TRIAD

## Supported Versions
Only the latest commit on the `main` branch is actively supported with security updates.

## Reporting a Vulnerability
If you discover a security vulnerability in TRIAD (such as prompt-injection bypasses, secret-exposure paths, XSS vulnerabilities, or API abuse vectors):

1. **Do not open a public GitHub issue** containing exploit details or credentials.
2. Report the issue privately to the repository maintainer via GitHub Security Advisories ("Report a vulnerability" in the repository Security tab).
3. Include a clear description, affected component (`frontend/`, `backend/`, or container config), reproduction steps, and potential impact.

## Credential & Secret Handling
- `GEMINI_API_KEY` must exist strictly on the backend (`.env` locally or Google Cloud Secret Manager on Cloud Run).
- If a credential is ever suspected of exposure in a fork or commit history, revoke and rotate it immediately in Google AI Studio / Google Cloud Console; removing a file in a later commit does not purge Git history.

## Privacy & Data Transmission Notice
- Event brief parameters entered into TRIAD (`event_type`, `event_date`, `total_budget_inr`, `guest_count`, and optional venue/timing metadata) are sent over HTTPS to the backend FastAPI service and forwarded to the configured Google Gemini API to generate the event plan.
- TRIAD intentionally avoids collecting guest PII (names, emails, phone numbers) and does not persist submitted event briefs to a database.
