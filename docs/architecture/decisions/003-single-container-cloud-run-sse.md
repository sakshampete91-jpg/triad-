# ADR-003: Single-Container Cloud Run Deployment with POST-Based SSE

- **Status:** Accepted
- **Context:** TRIAD needs real-time progress visibility during multi-agent execution without adding Redis, databases, or exposing `GEMINI_API_KEY` to the browser.
- **Decision:** Deploy a stateless FastAPI + Vite React SPA in a single multi-stage Docker container targeting Google Cloud Run, streaming real orchestration events over a POST-initiated `StreamingResponse` (`text/event-stream`).
- **Consequences:** Zero frontend secret exposure, no polling loops, minimal cold-start operational overhead, and clean horizontal statelessness. Cross-instance rate limiting relies on Cloud Run scaling limits / Cloud Armor rather than claiming in-memory rate limiting is global.
