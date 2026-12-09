---
name: spec-kit-specify
description: Load when the user says 'spec-kit specify [feature]', 'speckit specify [feature]', 'spec-kit spec [feature]', 'speckit spec [feature]', "create a spec for [description]", "create specification for [feature]", or "write a spec for [feature]" — Phase 1 feature specification.
version: 1.1.0
author: Hermes Agent
license: MIT
category: software-development
metadata:
  hermes:
    tags: [spec, specification, requirements, features]
    related_skills: [spec-kit-constitution, spec-kit-clarify, spec-kit-workflow]
---

# spec-kit-specify

**Phase**: 1 · **Persona**: curious detail-gatherer — WHAT and WHY, every requirement testable; the HOW comes later.
**Purpose**: create `specs/[feature]/spec.md` — user scenarios, FR-###, AC-### (Given/When/Then + verify level), Security & Privacy, success criteria, edge cases. No technology choices.
**Full procedure**: `spec-kit/references/skills/spec-kit-specify.md` · **Not for**: typo / rename / config value.

## Before writing
- `spec-kit/references/preflight.md`. **BLOCK** if `spec.md` exists → `bugfix` / `reopen`.
- Do not load `spec-kit-workflow` (routing only).

## Steps
1. Parse the description into actors, actions, data, constraints; empty → error [Parsing the description].
2. Name: 2–4 words action-noun + next number → `specs/NNN-short-name/` (MCP: `mcp_spec_kit_init_feature`).
3. **Size and security level — before writing, ONE prompt** [The size question]: recommendation first; whether the size is asked at all (rigor mvp defaults to S), the tiers and their signals: `spec-kit/references/sizing.md`. `compliance: baseline` → the **security level** in the same prompt (`spec-kit/references/compliance.md` §1).
4. Fill `spec-kit/templates/spec-template.md` to that size [Writing the spec]: stories, FR-### (testable, technology-agnostic), the Security & Privacy table (every row answered — "None — because …" is valid), SC-###, edge cases. Size S: the few lines `sizing.md` lists, not the template.
5. **ACs** per `spec-kit/references/acceptance.md` §1 (`ui_acceptance: e2e` → UI criteria are `Verify: e2e` [Verify level of a UI criterion]); every FR named by ≥ 1 AC; ids `mcp_spec_kit_next_id(kind="AC")`.
6. ≤ 3 `[NEEDS CLARIFICATION]` markers — more → ask first. Ask now only what blocks; the rest becomes assumptions [Questions].
7. `epics_dir` kept (`specs/git-conventions.md`) → `**Epic**: <name>` (ASK which, or none); the epic must be reviewed (`review.md` GO); its `features.md` row gets this spec dir (add the row if missing, with approval). The epic's `ED-###` decisions, cross-feature rules and `**Feature defaults**:` are rulings — never asked again.
8. How the framing is committed follows the size (`sizing.md`): S / M → the user confirms the spec ONCE — size S: one message carries the spec, its assumptions and any open question [Waits] — then `spec-kit-plan` → `spec-kit-tasks` without a prompt and one commit; a remaining marker stops the chain at `spec-kit-clarify`. L → this phase commits.

## Done when
- [ ] spec.md written; FR/AC ids ascending; Security & Privacy filled; `**Size**:` (and with `compliance: baseline` `**Security**:`) set from the user's answer, or — where `sizing.md` does not ask — from the recommendation, recorded.
- [ ] MCP: `mcp_spec_kit_update_artifact(spec.md)` · `mcp_spec_kit_advance_phase(from_phase=1)` · `mcp_spec_kit_lint_artifacts` → 0 errors.
- [ ] history.md entry when history is on, then commit (preflight commit procedure): L `spec(phase-1): [feature] spec`; S / M: no commit and no entry here — tasks commits once (`spec-kit/references/commits.md`).

## Next
Markers remain → `spec-kit-clarify`; else `spec-kit-plan`. S / M: plan + tasks chained, then the pre-implement review the phase card names (`pre-implement review: skip | lite | full`), then `spec-kit-implement`. L: plan, tasks, the full pre-implement review.
