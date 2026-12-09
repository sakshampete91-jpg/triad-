# ADR-002: Deterministic Domain Engines for Currency and Time

- **Status:** Accepted
- **Context:** LLMs regularly make arithmetic mistakes in percentages, currency rounding, overlapping schedules, and dependency ordering.
- **Decision:** Workhorse outputs category allocation **weights** and proposed schedule items, while Python domain modules (`domain/budget.py`, `domain/schedule.py`, `domain/checklist.py`) perform exact integer-paise arithmetic via Hamilton largest-remainder allocation and explicit `zoneinfo` (`Asia/Kolkata` default) overlap/dependency validation.
- **Consequences:** Sum of budget category amounts is mathematically guaranteed to equal the user's total budget down to the last paisa; schedule overlaps and impossible timings are deterministically flagged even if an LLM misses them.
