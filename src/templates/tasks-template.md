# Tasks: [FEATURE NAME]

**Input**: plan.md, spec.md (+ data-model.md, contracts/ when present) · **TDD**: active
*(or `> **TDD**: test-after (Principle 1 C)` — from the constitution, `spec-kit/references/rigor.md` · or `> **TDD**: Bypassed by user request`)*

**Implemented-models**: [with `final_review: other-model` — the model id of every implementing agent, e.g. `claude-opus-5-5`; delete otherwise]

**Tests-by**: [only with `test_author: fresh | other-agent` — the agent that wrote the [AC-###] and [SEC] tests from the spec: `<agent>`, or `<agent> (fresh context: yes)` for a sub-agent of the implementer; delete otherwise]

**Format**: `- [ ] T### [P] [US#] [TEST] [AC-###] [SEAM] Description — exact/file/path.ext`
- `[P]` parallel (different files, no dependency) · `[US#]` user story
- `[TEST]` written and run RED before the phase's code (which evidence files are saved: the process level, `spec-kit/references/rigor.md`)
- `[AC-###]` on a `[TEST]` task: the test proves that criterion; its NAME carries the id (`AC003_…` / `'AC-003 …'`); frozen after RED
- `[SEC]` implements or tests a Security & Privacy row / threat mitigation (`compliance: baseline`, `spec-kit/references/compliance.md`); tasks without it need no security assessment
- `[SEAM]` touches an external seam — starts with a read-only probe saved as `evidence/<ID>-probe-<seam>.txt`; the fixture matches its shape and names that file
- `[BLOCKED: BUG-NNN | D-### | env]` on an open task that cannot complete — what it waits on; the others go on (implement: Blocked tasks)
- `[DEMO]` (`demo_checkpoint`) the last task of the first phase: the running slice is shown to the user, who confirms the assumptions marked `Confirm at: demo` — or (`demo_walk: e2e`) walked by an e2e run saved as `evidence/<ID>-demo-e2e.txt`

> Size S: one flat list instead of the phases below (the tasks.md row of `spec-kit/references/sizing.md`).

## Phase 1: Setup / Foundational

- [ ] T001 [SEAM] Probe + fixture for [seam] — tests/fixtures/[seam].json
- [ ] T002 [P] [TEST] [AC-001] [behaviour] — tests/[area]/[file].spec.ts

## Phase 2: User Story 1 — [Title] (P1)

**Goal**: [what this story delivers] · **Independent test**: [how]

- [ ] T003 [US1] [TEST] [AC-002] … — tests/…
- [ ] T004 [US1] Implement … — src/…

## Phase N: Polish

- [ ] T0XX Docs / AGENTS.md lines the change makes wrong — docs/…

## Dependencies & Execution Order

- Phase 1 blocks every story; stories run in parallel after it; Polish last.
- [other ordering constraints]
