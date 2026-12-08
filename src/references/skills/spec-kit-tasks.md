# spec-kit-tasks — full procedure

> **Loaded on demand** — the one-screen SKILL.md is the entry point; this file holds only what it leaves out. Read the section you need.

## Context
Load plan, spec, data-model, contracts. `tasks.md` present and not bugfix mode → BLOCK (No
Complete Overwrite). Bugfix mode → load tasks, bugs, the plan's rounds; append only.

## TDD question
Decided by the constitution, not asked per feature (`spec-kit/references/rigor.md`): Principle 1
A / B or rigor regulated → TDD active · Principle 1 C → header `> **TDD**: test-after (Principle 1 C)`.
Only when the constitution has no Principle 1 (a constitution older than the principles): ASK
"Generate test tasks (TDD) or skip tests?"; skip → `> **TDD**: Bypassed by user request` (the
final review notes the weaker guarantee). Then offer, once: "Record this as Principle 1 in the
constitution (an amendment; version bump per the constitution procedure) so features stop asking?" — yes → `spec-kit-constitution`
amends only that principle; no → a `decisions.md` ruling, and the next feature asks again.

## Demo task (`demo_checkpoint`, merge-checklist)
`ui` — the feature has a `component`, `e2e` or `manual` AC, or touches a `trigger_paths` ui path ·
`always` — every feature · `off` / absent — none. Phase 1 is then the thinnest slice the user can
see running, and its last task is `T### [DEMO] Show <what> running to the user — <entry path>`.
Tasks whose shape depends on an assumption marked `Confirm at: demo` come after it. `demo_walk: e2e` →
the task reads `T### [DEMO] e2e walk of <what> — <e2e spec path>` and no assumption is marked `demo`.

## Layout
- S: one flat list, `[TEST]` tasks first, then code. M/L: Setup/Foundational → one phase per
  user story (its tests first) → Polish.
- `T### [P] [US#] [TEST] [AC-###] [SEAM] Description — exact/path.ext` — no task without a path.
- Tests are grouped by phase boundary, not 1:1 with code tasks: one test file may cover several
  tasks; one task may need several tests.

## Mapping
```
FOR each FR-### and user story: name the implementing task(s)
FOR each AC with level unit / integration / component / e2e:
  ≥ 1 "T### [TEST] [AC-###] … — <test file from the plan's Acceptance Test Strategy>"
  in the phase that delivers it; the test NAME carries the id (AC003_… / 'AC-003 …' / test_ac003_…)
FOR each command / probe AC: a task that writes the check, tagged [AC-###]
FOR each seam in the plan's External Seams: [SEAM] on the task that touches it
NEVER a task that needs this feature's own PR merged or deployed (acceptance.md §2)
mcp_spec_kit_lint_artifacts → no "[AC-###] has no [TEST] task" error
```

## Bugfix mode
Per open bug: `BF-### [TEST]` reproducing test + `BF-###` fix task, inserted BEFORE
`## Dependencies & Execution Order`; never delete or renumber; duplicate id → ASK. Then route
`spec-kit-implement` automatically.

## Ids, MCP, commit
`mcp_spec_kit_next_id(kind="T"|"BF")` (no MCP: highest + 1) · `mcp_spec_kit_update_artifact(tasks.md)`
· `mcp_spec_kit_advance_phase(from_phase=3)` · `mcp_spec_kit_lint_artifacts` · commit per
`spec-kit/references/commits.md`. Report: task count, phases, TDD mode, parallel and bugfix tasks.
