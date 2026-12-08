# spec-kit-plan — full procedure

> **Loaded on demand** — the one-screen SKILL.md is the entry point; this file holds only what it leaves out. Read the section you need.

## By tier
The sections each size keeps: the plan.md row of `spec-kit/references/sizing.md` ("What each tier produces").
A design bigger than the tier: "Changing the tier" there — STOP, ASK.

## Sections that matter most
- **External Seams**: every DB function / view, HTTP contract, message, file format, external
  service — with what a read-only probe should query. Implement refuses a fixture without one.
- **Acceptance Test Strategy** (`spec-kit/references/acceptance.md` §2): per AC the level,
  harness, test file, environment (none / Docker / running stack), result source (TRX / JUnit
  path or command). A level with no harness yet → a Setup task, or ASK to change the level.
- **Security & Privacy** answers from the spec → where the check lives (policy, filter, validator,
  log scrubber) — one line each in Design.
- Constitution gates (simplicity, anti-abstraction, integration-first): violations justified in
  Complexity Tracking, never silently.

## Decisions
What is asked now and what becomes an assumption: `spec-kit/references/preflight.md` 6. Design choices inside the
plan's remit (which component, which helper, which test layout) are plan.md content — not
assumptions, not rulings.

## Bugfix mode
Per open bug: root cause from the code (not the report alone) → ONE dated round appended under
`## Rounds (ADR log)`: `### Round N — <date> — <BUG ids> — supersedes: <§ or nothing>` with
Context / Decision / Consequences / Plan Ref → set `Plan Ref` in `bugs.md`. Never edit earlier
rounds or `## Current Design` (the close regenerates it); a contradiction with the current
design → say so in *supersedes* and ASK. Then route `spec-kit-tasks` automatically.
