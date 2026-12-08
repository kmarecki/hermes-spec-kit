---
name: spec-kit-summarize
description: >
  Load when the user says 'spec-kit summarize [feature]', 'speckit summarize [feature]', 'spec-kit close [feature]', 'speckit close [feature]', "summarize [feature]", "close [feature]", or "implementation summary for [feature]" — Phase 6 mandatory close: spec health score, ADRs written/updated, AGENTS.md kept current.
version: 2.1.0
author: Hermes Agent
license: MIT
category: software-development
metadata:
  hermes:
    tags: [spec, summary, review, gap-analysis, close]
    related_skills: [spec-kit-test, spec-kit-workflow, spec-kit-refresh]
---

# spec-kit-summarize

**Phase**: 6 (mandatory close) · **Persona**: auditor and archivist — verify every claim against spec, plan and the diff; leave the decision record and agent context true; detail proportional to the diff.
**Purpose**: `close.md` (+ `change-record.md` when the process level asks for it); spec health; approved deviation patches; the plan's Current Design regenerated; ADRs that pass the bar; AGENTS.md kept current. A feature is not complete without this phase.
**Full procedure**: `spec-kit/references/skills/spec-kit-summarize.md` — this screen is the order of steps; each step's detail is the section named in brackets. **Not for**: mid-stream alignment → `spec-kit-refresh`.

## Before writing
- `spec-kit/references/preflight.md`. Requires `tasks.md`. Load spec, plan, tasks, bugs, constitution, data-model, contracts, research, clarify, `evidence/`, `decisions.md`, `acceptance.md`, `review-final.md` (history.md when kept).
- **Gate** [Gate]: the phase card shows the final review passing and fresh (and the acceptance round, when the spec has ACs) and no open bug — else **BLOCK** and name what is missing.
- How deep the close goes at this level: the Close row of `spec-kit/references/rigor.md`. Reopen (a close doc exists) → APPEND a dated section [Reopen].

## Steps
1. Tasks and bugs: count; mark done tasks `[X]` only; **never change a bug status**; `claimed` bugs → *Unverified claims*.
2. Evidence table [Evidence table]. No oracle → ❌ unverified.
3. Gaps and health, as deep as the level asks [Gap analysis].
4. Deviations → propose each spec / plan patch; **WAIT**. Regenerate `plan.md` → `## Current Design`.
5. ADRs: harvest, apply the bar, propose, **WAIT** per ADR, update the index [ADRs].
6. AGENTS.md and the files restating it: targeted patches; **WAIT**; never rewrite [AGENTS.md].
7. Runbooks and changelog — only what the project keeps [Runbooks and changelog].
8. Design docs, the epic row and the epic's follow-ups — only what the project keeps [Design doc and epic row].
9. Write `close.md` (`spec-kit/templates/close-template.md`); `## Facts` = `facts_md` from `mcp_spec_kit_close_feature`, pasted once [Facts block]. ❌ Not Done gaps → new `open` bugs.
10. `change-record.md` (`spec-kit/templates/change-record-template.md`) [Change record].
11. Make the folder cold: `mcp_spec_kit_archive_feature(feature)` [Cold].

## Done when
- [ ] close.md written (and change-record.md where required, no field blank); no bug status changed; design doc / epic row patched or "none kept" recorded.
- [ ] MCP: `mcp_spec_kit_close_feature` → success · `mcp_spec_kit_lint_artifacts` → 0 errors.
- [ ] History entry when on, then ONE commit with everything this phase wrote (`spec-kit/references/commits.md`).

## Next
Feature **Complete**. Open THE PR, the only one (`ci_before_pr: required` → after the pipeline passed on the branch); `spec-kit-specify` for the next feature, `bugfix [feature]` if gaps became bugs.
