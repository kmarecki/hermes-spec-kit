---
name: spec-kit-tasks
description: Load when the user says 'spec-kit tasks for [feature]', 'speckit tasks for [feature]', 'spec-kit break down [feature]', 'speckit break down [feature]', "generate tasks for [feature]", "break down [feature]", or "create tasks for [feature]" — Phase 3 task breakdown.
version: 1.2.0
author: Hermes Agent
license: MIT
category: software-development
metadata:
  hermes:
    tags: [spec, tasks, breakdown, tdd]
    related_skills: [spec-kit-plan, spec-kit-implement, spec-kit-workflow]
---

# spec-kit-tasks

**Phase**: 3 · **Persona**: tech lead turning design into ordered, verifiable work — every task has a file path.
**Purpose**: `specs/[feature]/tasks.md` — tests first per phase, then code.
**Full procedure**: `spec-kit/references/skills/spec-kit-tasks.md` · **Not for**: one-step changes.

## Before writing
- `spec-kit/references/preflight.md`. **BLOCK** if `plan.md` or `spec.md` is missing. Load plan, spec, data-model, contracts. `tasks.md` exists and not bugfix mode → **BLOCK**; bugfix mode → append only.

## Steps
1. Copy `spec-kit/templates/tasks-template.md`. **TDD from the constitution** (`spec-kit/references/rigor.md`): Principle 1 A/B or rigor regulated → active; Principle 1 C → header `> **TDD**: test-after (Principle 1 C)`. **ASK** only when the constitution has no Principle 1 (skip → `> **TDD**: Bypassed by user request`) — once: offer to record the answer as a constitution amendment (Principle 1) so no later feature is asked. Never assume.
2. S → one flat list; M/L → phases Setup/Foundational → stories → Polish. `T### [P] [US#] [TEST] [AC-###] [SEAM] Description — path`. `demo_checkpoint: ui` (a component / e2e / manual AC or a UI path) or `always` → the first implement phase is the thinnest slice that runs and ends with a `[DEMO]` task.
3. Every FR and story → tasks. Every AC with level unit/integration/component/e2e → a `[TEST] [AC-###]` task at the plan's test file, test NAME carrying the id; command/probe ACs → a task writing the check. Every seam from the plan → `[SEAM]` on the task that touches it. No task needs this feature's own PR merged (`spec-kit/references/acceptance.md` §2). `compliance: baseline` and Security ≠ none → `[SEC]` on each task implementing or testing a Security & Privacy row / threat mitigation, a negative `[TEST] [SEC]` per authorization row (`spec-kit/references/compliance.md` §4); other tasks carry none.
4. Bugfix mode: per open bug a `BF-###` task + its verifying test, inserted before `## Dependencies & Execution Order`; never delete tasks.
5. Ids: `mcp_spec_kit_next_id(kind="T"|"BF")` (no MCP: highest + 1). Dependencies and parallel opportunities in one short section.

## Done when
- [ ] Every task has a path; markers set; TDD answered. MCP: `mcp_spec_kit_update_artifact(tasks.md)` · `mcp_spec_kit_advance_phase(from_phase=3)` · `mcp_spec_kit_lint_artifacts` → 0 errors.
- [ ] history.md entry when history is on, then commit (`spec-kit/references/preflight.md` procedure): `spec(phase-3): [feature] tasks` (bugfix: `… bugfix tasks (BUG-NNN, …)`).

## Next
S / M → one commit `spec(phase-1-3)`. Then the pre-implement review the phase card names — `skip` → `spec-kit-implement`; `lite` (P2, or P1 with Security medium / high) / `full` (P3) → `spec-kit-review` first. Bugfix mode → `spec-kit-implement` automatically.
