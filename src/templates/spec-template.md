# Feature Specification: [FEATURE NAME]

**Feature Branch**: [###-feature-name] · **Created**: [DATE] · **Status**: Draft
**Size**: [S | M | L] — [one-line reason; `spec-kit/references/sizing.md`]
**Epic**: [NNN-epic-name — the epic directory under `epics_dir`; delete the line when the project keeps none]
**Security**: [none | low | medium | high — reason; only with `compliance: baseline` (`spec-kit/references/compliance.md`); delete otherwise]
**History**: [on | off — only to override the project default (`history:` in git-conventions); delete otherwise]
**Input**: "[USER DESCRIPTION]"

> Size S: keep only what the spec.md row of `spec-kit/references/sizing.md` lists; delete every other section.

## User Scenarios *(mandatory)*

### User Story 1 - [Title] (Priority: P1)

[The journey in plain language.] **Why this priority:** [value]. **Independent test:** [how].

**Acceptance Criteria** (`spec-kit/references/acceptance.md` — lowest level that proves it):
- **AC-001** (FR-001) Given [state], When [action], Then [outcome] — Verify: unit | integration | component
- **AC-002** (FR-002) Given [state], When [action], Then [outcome] — Verify: e2e ([why no lower level can prove it])

### User Story 2 - [Title] (Priority: P2)

[…] **Acceptance Criteria:** - **AC-003** (FR-003) Given …, When …, Then … — Verify: [level]

## Edge Cases

- [boundary condition] · [error scenario] — an edge case that matters is an AC too.

## Requirements *(mandatory)*

- **FR-001**: System MUST [specific, testable capability]
- **FR-002**: Users MUST be able to [key interaction]
- **FR-003**: System MUST [behaviour] [NEEDS CLARIFICATION: …] *(max 3 markers)*

**Key entities**: **[Entity]** — [what it represents, key attributes, relations] (domain only).

## Security & Privacy *(mandatory — "None — because …" is a valid answer)*

| Question | Answer |
|----------|--------|
| Authorization / tenant boundary — who may do this, and how is another tenant's data kept out? | |
| Personal data — collected, displayed, exported or logged? retention? | |
| New external surface — endpoint, file upload, integration, secret, dependency? | |
| Input reaching a sensitive operation — validated where? | |
| Audit / logging — what must be recorded, what must never be logged? | |

*`compliance: baseline`*: `**Security**: none` → delete the table (that line is the answer) · `medium` / `high` → append the rows Secrets & cryptography · Availability & recovery · Third parties & dependencies · Data lifecycle (`spec-kit/references/compliance.md` §2).

The pre-implement review checks this table; the final review verdicts it under §2.

## Success Criteria *(mandatory)*

- **SC-001**: [measurable outcome, e.g. "a 1 000-row import completes in < 10 s"]
- **SC-002**: [user or business metric]

## Out of scope

- [what a reader would assume is in, but is not — at least one line; "nothing" is not an answer]

## Assumptions *(scope and environment only — a question the user would decide is a `decisions.md` assumption, not a line here)*

- [target users, scope boundaries, environment, dependencies on existing services]
