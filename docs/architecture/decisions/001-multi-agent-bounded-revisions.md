# ADR-001: Multi-Agent Separation and Bounded Revision Loop

- **Status:** Accepted
- **Context:** TRIAD requires three distinct AI responsibilities (Mastermind, Workhorse, Devil's Advocate) rather than a single monolithic prompt pretending to be three personas. Unbounded self-review loops also risk infinite latency and quota exhaustion.
- **Decision:** Implement three independent agent classes (`MastermindAgent`, `WorkhorseAgent`, `DevilsAdvocateAgent`) with distinct system instructions, input/output Pydantic contracts, and separate Gemini SDK invocations coordinated by an explicit state machine capped at **2 revision cycles**.
- **Consequences:** Genuine separation of concerns, clear per-agent observability over SSE, deterministic upper bound on latency/cost (at most `1 + 1 + 2 + 1 + 2 = 7` calls worst-case, `3` calls typical), and honest `NEEDS_ATTENTION` fallback if critical issues persist after 2 revisions.
