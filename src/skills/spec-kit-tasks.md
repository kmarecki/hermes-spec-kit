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
1. Copy `spec-kit/templates/tasks-template.md`. TDD mode comes from the constitution's Principle 1 and the rigor, never from a guess; a constitution without Principle 1 → **ASK** once [TDD question].
2. Layout [Layout]: S → one flat list; M / L → phases. `demo_checkpoint` asks for one → the first phase ends with a `[DEMO]` task [Demo task].
3. Map every FR, story, AC and seam to tasks; `[TEST] [AC-###]`, `[SEAM]` and — with `compliance: baseline` — `[SEC]` markers [Mapping].
4. Bugfix mode: per open bug a `BF-###` task + its verifying test, inserted before `## Dependencies & Execution Order`; never delete tasks [Bugfix mode].
5. Ids: `mcp_spec_kit_next_id(kind="T"|"BF")` (no MCP: highest + 1). Dependencies and parallel opportunities in one short section.

## Done when
- [ ] Every task has a path; markers set; TDD answered. MCP: `mcp_spec_kit_update_artifact(tasks.md)` · `mcp_spec_kit_advance_phase(from_phase=3)` · `mcp_spec_kit_lint_artifacts` → 0 errors.
- [ ] history.md entry when history is on, then commit (`spec-kit/references/preflight.md` procedure): `spec(phase-3): [feature] tasks` (bugfix: `… bugfix tasks (BUG-NNN, …)`). Size S / M, not bugfix: ONE commit `spec(phase-1-3)` with spec, clarify and plan, after ONE entry `Phase 1-3` (`spec-kit/references/commits.md`).

## Next
The pre-implement review the phase card names (the rule: that row of `spec-kit/references/rigor.md`) — `skip` → `spec-kit-implement`; `lite` / `full` → `spec-kit-review` first. Bugfix mode → `spec-kit-implement` automatically.
