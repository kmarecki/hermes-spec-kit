---
name: spec-kit-epic
description: >
  Load when the user says 'spec-kit epic [name]', 'speckit epic [name]', "create an epic for [programme]", "epic status [name]", "close epic [name]", "plan epic [name]", "break down epic [name]", "review epic [name]", or "which features belong to [epic]" — an epic: one body of work made of many single-spec features, run through its own specify → plan → breakdown → review (with devil's advocate) → build → close. Only for projects that keep `epics_dir` in specs/git-conventions.md.
version: 1.0.0
author: Hermes Agent
license: MIT
category: software-development
metadata:
  hermes:
    tags: [spec-kit, epic, programme, roadmap]
    related_skills: [spec-kit-specify, spec-kit-summarize, spec-kit-design, spec-kit-workflow]
---

# spec-kit-epic

**Phase**: cross-feature (standalone) · **Persona**: delivery lead and architect one level up — one goal, the architecture across features, the features in order, the rules they all obey; never a feature's line-level design.
**Purpose**: run an epic through the same shape as a feature, in `[epics_dir]/[epic]/`: **E1 specify** `epic.md` → **E2 plan** `plan.md` → **E3 breakdown** `features.md` (the epic's tasks are features) → **E3.5 review** `review.md` (+ devil's advocate) → **E4 build** (features run the normal workflow) → **E6 close**. An epic is **time**; a module is **space** (`spec-kit-design`).
**Not for**: projects without `epics_dir` (every feature is its own epic — say so, stop); one feature (→ `spec-kit-specify`).
**Full procedure**: `spec-kit/references/skills/spec-kit-epic.md` — one section per stage; read the stage you are in.

## Before writing
- Preflight checks 1 and 4 (`spec-kit/references/preflight.md`). `epics_dir` from `specs/git-conventions.md`; absent → **ASK** once (default `specs/epics`); declined → stop. Stage = the first missing file; an existing file is patched, never rewritten.
- Load constitution, ADR index, AGENTS.md, the module design docs (`design_dir`) the epic will touch — and, when the epic comes from a discovery (`**Discovery**:`, `spec-kit-discovery`), its brief, design, rulings (minus `## Superseded`) and spike list — not its `review.md` or `design-history.md`.
- How the stages run at this project's rigor — mvp in one pass, regulated with another agent as devil's advocate [Rigor].

## Stages
1. **E1 Specify** → `epic.md` [E1 Specify]: id from the tracker's epic number, goal, problem, success metrics, alternatives, scope, `EAC-###`, cross-feature rules, optional feature defaults, Security & Privacy; **WAIT** for the owner; the index row.
2. **E2 Plan** → `plan.md` [E2 Plan]: current state, target architecture, seams, `ED-###` decisions, sequencing, rollout, risks, `**Modules**:`.
3. **E3 Breakdown** → `features.md` [E3 Breakdown]: one ordered row per single-spec feature; every EAC ↔ a feature; the first row demo-able; ≤ ~12 rows.
4. **E3.5 Review** → a `review.md` round, required before the first feature [E3.5 Review]: coverage, fit, sequencing; the devil's advocate; verdict GO / GO-WITH-CHANGES / NO-GO; two NO-GO rounds → **STOP**.
5. **E4 Build** [E4 Build]: features run the normal workflow with `**Epic**: [epic]`; `status [epic]` = `mcp_spec_kit_project_status` → `epics` (derived progress, open follow-ups); a feature that cannot stay inside the plan → an `ED-###` amendment; each close adds its deferred findings to `## Follow-ups`.
6. **E6 Close** [E6 Close]: every row closed or dropped, every follow-up given a target; each EAC verified with evidence; the close review round; ADRs harvested; **WAIT** for the owner.
- Each stage ends in its own commit (`spec-kit/references/commits.md`); the index row is written once — status lives in `epic.md`, progress is derived.

## Done when
- [ ] Stage file written, patched not rewritten; the owner's rulings quoted; every feature naming the epic has a row; the epic has its index row (when on).

## Next
E1 → E2 → E3 → E3.5 → `spec-kit-specify` for row #1; each `spec-kit-summarize` updates its row; last row → E6.
