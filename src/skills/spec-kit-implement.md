---
name: spec-kit-implement
description: Load when the user says 'spec-kit implement [feature]', 'speckit implement [feature]', 'spec-kit start [feature]', 'speckit start [feature]', "implement [feature]", or "start implementing [feature]" — Phase 4 phase-level TDD execution.
version: 1.3.0
author: Hermes Agent
license: MIT
category: software-development
metadata:
  hermes:
    tags: [spec, implementation, tdd, coding]
    related_skills: [spec-kit-tasks, spec-kit-test, spec-kit-workflow, writing-plans]
---

# spec-kit-implement

**Phase**: 4 · **Persona**: disciplined engineer building to spec — no scope creep, no unrequested refactoring; builder, not designer.
**Purpose**: execute `tasks.md` phase by phase — the phase's tests RED, then code GREEN, then one commit. `BF-###` tasks (a bug's, or a final-review finding's) run the same cycle.
**Full procedure**: `spec-kit/references/skills/spec-kit-implement.md` — this screen is the order of steps; each step's detail is the block named in brackets. **Rules that bind**: `spec-kit/references/evidence.md` (your word is not evidence) · `spec-kit/references/rigor.md` (which evidence files, how often to lint and commit, at this process level) · `spec-kit/references/commits.md`.

## Before writing
- `spec-kit/references/preflight.md`. **BLOCK** if `tasks.md`, `plan.md` or `spec.md` is missing. The only phase that edits source code.
- Load tasks, plan, data-model, contracts, research, quickstart, constitution, bugs (as present).
- MCP: `mcp_spec_kit_get_next_actions` — read the phase card (process level, keys, history on / off) now and after every compaction.

## Per phase [The phase cycle]
0. **Environment** [Environment] — before the first e2e `[TEST]`: `acceptance_e2e_ready`, else `run_local`; still down → `[BLOCKED: env]`.
1. **RED** — the phase's `[TEST]` tasks, each failing for the right reason; then `mcp_spec_kit_acceptance_freeze(feature)`. Test-after or TDD bypassed → no RED (tasks.md header); a failing run is still provable by revert, and `test_author` may hand the tests to another agent.
2. **`[SEAM]`** — read-only probe of the real system before the fixture; the fixture names its probe.
3. **GREEN** — simplest code; this phase's tests; the build; then the project's `phase` checks [CHECKS].
4. Mark the phase's tasks `[X]`; fixed bugs → `claimed` + `Evidence:` (never `verified`).
5. Record who implemented (history entry when on, else the tasks.md `**Implemented-by**:` line), guard, lint, commit.
- A `[DEMO]` task ends the first phase [DEMO]: the running slice is walked by the user — or by an e2e run with `demo_walk: e2e`. Never tick it on your own word.
- No commits during RED; no per-task regression runs. A task that cannot complete [Blocked tasks] → `[BLOCKED: BUG-NNN | D-### | env]`, go on; halt only when nothing unblocked is left.
- New bug mid-fix → log it (`mcp_spec_kit_next_id(kind="BUG")`), do not fix inline. A question the user would decide → preflight 6.
- Bugfix and quickfix [Bugfix mode].

## After all phases [the tail]
6. **Tail**: sync with the base (`sync_before_review`), `regen`, the changed lanes' checks and the format check; `ci_before_pr: required` → [Pipeline].
7. MCP: `mcp_spec_kit_advance_phase(from_phase=4)` — the tail has already built and tested.
8. Route (`stop`, preflight 7): `acceptance_run: after-review` → the **final review**; else spec has ACs → `accept [feature]`; no ACs → the full regression. The review needs a PR → open the DRAFT now (`spec-kit/references/commits.md`).

## Done when
- [ ] Every phase committed with the evidence files its process level asks for and its implementer recorded; AC tests frozen after RED; every `[SEAM]` has its probe; fixed bugs `claimed`, none `verified` here; all tasks `[X]`; the tail is green.

## Next
The route of step 8, then `spec-kit-test` for user-found bugs and the **final review** (`spec-kit-review`). One PR; when it opens: `spec-kit/references/commits.md`.
