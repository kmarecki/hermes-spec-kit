# Close: Phase 4 holds while a planned task is open

**Feature**: specs/001-phase-holds-with-bugs/ · **Date**: 2026-12-12 · **Mode**: close

One function of the derived state changed: an open planned task keeps a feature in phase 4 whether or not `bugs.md` exists, and the advance to phase 5 checks the same. Three FRs, two criteria, all resolved as planned; no deviation from the spec.

## Facts

- Implemented by: claude
- CI: ci:48904688160, ci:48904519868
- Review rounds: 1 self-review by claude · claude-fable-5-2 · NOT READY @ 1269474; 2 self-review by claude · claude-fable-5-2 · READY @ ffe63a4
- Bugs verified by: no verified bug
- Open follow-ups: none
- Unconfirmed assumptions: none

- Gate: passed 2026-12-12T00:19:53+00:00 at 942c794

## Evidence

| Gate | Oracle | Reference |
|------|--------|-----------|
| Acceptance | `output:evidence/acceptance-r1-AC-001.txt`, `output:evidence/acceptance-r1-AC-002.txt` · ci:48904688160 | round 1 PASS @ ae3e647 |
| The failing run | `output:evidence/T001-red.txt` | the three AC-001 checks fail before the change |
| Final review | self-review by claude (fresh context: yes) · model claude-fable-5-2 | round 2 READY @ ffe63a4 (round 1 NOT READY: Q1, fixed by BF-001) |
| External seams | none | — |

Implemented by claude; the reviewer was a fresh-context sub-agent of the same model, so the review is a self-review (`final_review: fresh`).

## Artifact State

| Artifact | Status |
|----------|--------|
| `spec.md` / `plan.md` | ✅ current — Status set to Closed |
| `tasks.md` | ✅ all done (T001–T005, BF-001) · no `bugs.md` |
| `plan.md` Current Design | regenerated |

## Gaps

None — every FR and SC is resolved as planned.

Unverified claims: none. Open questions: O3 of the final review — in phase 4 with an open bug, `get_next_actions` offers `bugfix` beside the planned tasks and does not say which comes first. Deferred to feature 002 (blocked tasks and a stop rule), which defines what the agent does next.

## Architecture Decisions

| Decision | Source | ADR bar (why / why not) | Action | ADR |
|----------|--------|-------------------------|--------|-----|
| An open planned task decides the phase before `bugs.md` does | plan Summary | feature-local: one condition of the derivation ladder, easy to reverse, already stated in `docs/design/workflow-state.md` | feature-local | — |

**ADR index**: n/a · **AGENTS.md**: updated with the change — the artifact → phase table and the prerequisite graph
**Seam findings**: n/a — no probe
