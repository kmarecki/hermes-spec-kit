---
name: spec-kit-plan
description: Load when the user says 'spec-kit plan [feature]', 'speckit plan [feature]', "plan [feature]", "plan the implementation for [feature]", or "design the architecture for [feature]" — Phase 2 technical planning for the feature.
version: 1.2.0
author: Hermes Agent
license: MIT
category: software-development
metadata:
  hermes:
    tags: [spec, planning, architecture, design]
    related_skills: [spec-kit-specify, spec-kit-tasks, spec-kit-workflow]
---

# spec-kit-plan

**Phase**: 2 · **Persona**: system architect — trade-offs, failure modes, smallest footprint on existing code.
**Purpose**: `specs/[feature]/plan.md` (+ `research.md`, `data-model.md`, `contracts/`, `quickstart.md` when the tier needs them) — HOW: architecture, data flow, boundaries, seams, acceptance test strategy. Approach, not line-level code.
**Full procedure**: `spec-kit/references/skills/spec-kit-plan.md` · **Not for**: trivial changes.

## Before writing
- `spec-kit/references/preflight.md`. **BLOCK** if `spec.md` is missing. Load `spec.md`, `specs/constitution.md` (guidance), the codebase's patterns; `**Epic**:` → the epic's `plan.md` `ED-###` decisions and cross-feature rules are rulings, not questions.
- `plan.md` exists and not bugfix mode → **BLOCK** (`bugfix` / `reopen`). Bugfix mode → append only.

## Steps
1. Copy `spec-kit/templates/plan-template.md`; Technical Context — only the lines that matter. `design_dir` kept → `**Modules**:` names the design docs the close will patch, taken from the module map `[design_dir]/README.md` by the paths the feature touches (read them first).
2. Which artifacts the tier needs [By tier]; a design bigger than the tier → stop, **ASK** to raise it.
3. Constitution gates (advisory) — violations justified in Complexity Tracking.
4. The sections that carry the plan [Sections that matter most]: **External Seams** (implement probes each), **Acceptance Test Strategy** per AC (`spec-kit/references/acceptance.md` §2 — deployed-environment ACs are settled from the project's `e2e_env` / `deploy` answers, not asked again), a design answer for each Security & Privacy row; `**Security**: high` → `## Threat Model` (`spec-kit/references/compliance.md` §3).
5. `research.md`: decision → rationale → alternatives, per real technology choice only.
6. Questions [Decisions]: blocking ones → **ASK** now, the rest → assumptions (preflight 6). Design choices within the plan's remit stay in plan.md. A schema / data migration → a rollback line.
7. Bugfix mode [Bugfix mode]: per open bug ONE dated round under `## Rounds (ADR log)`, then `Plan Ref` in `bugs.md`. Never edit earlier rounds or `## Current Design`.

## Done when
- [ ] Plan artifacts for the tier written; bugfix: appended only.
- [ ] MCP: `mcp_spec_kit_update_artifact(plan.md)` · `mcp_spec_kit_advance_phase(from_phase=2)` · `mcp_spec_kit_lint_artifacts` → 0 errors.
- [ ] history.md entry when history is on, then commit (`spec-kit/references/preflight.md` procedure): `spec(phase-2): [feature] plan` (bugfix: `… bugfix plan (BUG-NNN, …)`). Size S / M, not bugfix: no entry and no commit here — tasks commits once (`spec-kit/references/commits.md`).

## Next
`spec-kit-tasks` (bugfix mode and size S / M: automatically).
