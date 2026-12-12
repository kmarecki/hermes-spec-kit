# Feature Specification: Phase 4 holds while a planned task is open

**Feature Branch**: feat/001-phase-holds-with-bugs · **Created**: 2026-12-12 · **Status**: Closed
**Size**: S — one function of the derived state plus its tests and the lines of documentation it makes wrong; no new format, no seam
**Input**: "implement fix 1 now as S feature" — fix 1 of the postmortem analysis (2026-12-11): a `bugs.md` logged during implement moved the derived phase to 5 (test) while planned tasks were still open, and `advance_phase` to 5 then skipped the open-task check. The owner's instruction is the confirmation of this spec.

## User Scenarios

### User Story 1 - A bug logged mid-implement does not end the implement phase (Priority: P1)

An agent implementing a feature logs a bug it met (the skills tell it to log, not to fix inline). The server must keep reporting phase 4 (implement) until every planned task is done, so the phase card, the next actions and `advance_phase` keep describing the work that is really open.

**Acceptance Criteria** (`spec-kit/references/acceptance.md`):
- **AC-001** (FR-001, FR-002) Given a feature whose `tasks.md` has an open planned task (`T###`) and a `bugs.md`, When its state is derived and an advance to phase 5 is validated, Then the phase is 4 and the advance is refused naming the open tasks — Verify: command (the unit suite; the suites write no JUnit result)
- **AC-002** (FR-003) Given a feature whose planned tasks are all done, with a `bugs.md` holding an open bug and an open bugfix task (`BF-###`), When its state is derived, Then the phase is 5 as before — Verify: command (the unit suite)

## Requirements

- **FR-001**: The derived phase MUST be 4 (implement) while any planned task (`T###`) of `tasks.md` is open, whether or not `bugs.md` exists.
- **FR-002**: The validation of an advance to phase 5 MUST refuse while a planned task is open, whether or not `bugs.md` exists, and name the open tasks.
- **FR-003**: A feature whose planned tasks are all done MUST stay in phase 5 when `bugs.md` exists, with open bugfix tasks or none — the bugfix loop is unchanged; so are a closed, reopened or close-blocked feature.

## Success Criteria

- **SC-001**: All three suites pass; the one existing check that asserted the old rule ("bugs.md → phase 5" with planned tasks pending) is replaced by checks of the new one.

## Out of scope

- A blocked-task rule, a scoped blocking question, an environment step, a stop rule and a CI step in the tail (fixes 2–6 of the same analysis — a separate feature).
- Any guard that asks for evidence of the implement tail before phase 5.
