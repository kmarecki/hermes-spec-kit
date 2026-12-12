# Decisions and Assumptions: Blocked tasks, scoped questions and a stop rule

> Every question the workflow could not put to a human is an **assumption**, not a ruling.
> Record it here with the alternative not taken; a reviewer reads this file first. A real
> ruling quotes the user's words. Append only; close lists the assumptions still unconfirmed.

| ID | Date (UTC) | Kind | Phase | Question | Taken | Alternative not taken | Source | Confirm at |
|----|------------|------|-------|----------|-------|------------------------|--------|------------|
| D-001 | 2026-12-12T00:20:00Z | ruling | Phase 1 | Is this work wanted, at what size, and separately from feature 001? | Fixes 2–6 as one size M feature with its own PR | One PR with fix 1 | user: "implement fix 1 now as S feature, then fixes 2-6 as M separate PR" | — |
| D-002 | 2026-12-12T00:20:00Z | assumption | Phase 1 | How is a blocked task written? | A tag on the open task line, `[BLOCKED: <ref>]`, beside `[TEST]` and `[SEAM]` | A fourth checkbox mark such as `[B]` — it would change the task pattern every tool reads | agent:claude | final-review |
| D-003 | 2026-12-12T00:20:00Z | assumption | Phase 1 | Do the tail, the review and the acceptance round run while tasks are blocked? | No — phase 4 holds; the agent finishes every unblocked task and stops with the waiting list | Let blocked tasks through to phase 5 and review the rest — the review and the round are repeated when the blocked tasks land | agent:claude | final-review |
| D-004 | 2026-12-12T00:20:00Z | assumption | Phase 1 | Is the stop answer given before phase 4? | No — from phase 4 on | An answer in phases 1–3 too — the server cannot see whether the owner confirmed a spec | agent:claude | final-review |
| D-005 | 2026-12-12T00:20:00Z | assumption | Phase 1 | Is a guard added that refuses phase 5 without evidence of the tail (item 5 of the postmortem)? | No — feature 001 removed the jump, and the tail's checks already save outputs the gate reads | A new evidence file per tail step | agent:claude | final-review |
