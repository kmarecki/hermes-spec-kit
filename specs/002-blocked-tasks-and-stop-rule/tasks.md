# Tasks: Blocked tasks, scoped questions and a stop rule

**Input**: plan.md, spec.md · **TDD**: active

**Implemented-by**: claude

## Phase 1: The tests

- [X] T001 [TEST] [AC-001] Checks named `AC-001 …`: the tag is parsed, counted, listed and shown on the card; a done task is not blocked; a tag inside backticks is not one; the gate's message names the reference — spec-kit-mcp-server/test_units.py
- [X] T002 [TEST] [AC-002] Checks named `AC-002 …`: an unresolved reference, a malformed tag and a tag on a non-task line are lint errors; the tag on a done task, a settled reference and `env` without its evidence file are warnings — spec-kit-mcp-server/test_units.py
- [X] T003 [TEST] [AC-003] Checks named `AC-003 …`: the stop answer in phase 4: no answer before the first done task, go on, stop on `ask` / `env`, never on a bug or a settled reference — spec-kit-mcp-server/test_units.py
- [X] T004 [TEST] [AC-004] Checks named `AC-004 …`: an open `ask` is listed with its tasks; lint warns when nothing is blocked on it; an answered one is silent — spec-kit-mcp-server/test_units.py
- [X] T005 [TEST] [AC-005] Checks named `AC-005 …`: the stop answer in phase 5: cap, owner and approval before an open bug; an open bugfix task before the review; manual criteria; the close; a gate that needs a push — spec-kit-mcp-server/test_units.py
- [X] T006 [TEST] [AC-006] Checks named `AC-006 …`: the skill, the pre-action checks and the templates carry the rules — spec-kit-mcp-server/test_skills.py
- [X] T007 [TEST] The stop answer and the waiting list over stdio; the answer never contradicts the listed actions — spec-kit-mcp-server/test_workflow.py

## Phase 2: The server

- [X] T008 Parse the tag and the open questions — spec-kit-mcp-server/speckit/artifacts.py, spec-kit-mcp-server/speckit/core.py
- [X] T009 Waiting list, blocked count, the card's task line, the `waiting:` line of context.md, the stop answer from the state alone — spec-kit-mcp-server/speckit/state.py
- [X] T010 The lint rule in the registry — spec-kit-mcp-server/speckit/lint.py
- [X] T011 The gate's task message names what blocked tasks wait on; `get_next_actions` returns the answer and the list — spec-kit-mcp-server/speckit/review.py, spec-kit-mcp-server/server.py

## Phase 3: The skills and the documents

- [X] T012 The implement screen and its procedure: environment step, blocked-task rule, the pipeline in the tail; the workflow skill's routing points at the stop answer — src/skills/spec-kit-implement.md, src/references/skills/spec-kit-implement.md, src/skills/spec-kit-workflow.md, src/references/skills/spec-kit-workflow.md
- [X] T013 The scoped question and the stop rule — src/references/preflight.md
- [X] T014 The tag in the task format, the `ask` kind — src/templates/tasks-template.md, src/templates/decisions-template.md
- [X] T015 Documents the change makes wrong: tool table and artifact rules, the server README, the design docs of the modules, the user guide, the changelog — AGENTS.md, spec-kit-mcp-server/README.md, docs/design/workflow-state.md, docs/design/artifacts.md, docs/design/process-rules.md, docs/design/skills.md, user-guide.md, CHANGELOG.md, src/skills/spec-kit/SKILL.md, and where they name the decisions kinds or the task tags: src/references/rigor.md, src/references/skills/spec-kit-plan.md, src/references/skills/spec-kit-tasks.md, docs/design/settings.md; the code line references this change moved — docs/design/core.md, docs/design/distribution.md, docs/design/integrity.md, docs/design/portfolio.md, docs/design/system.md, docs/adr/0001-no-stored-state.md, docs/adr/0002-one-close-gate.md, docs/adr/0003-evidence-needs-an-oracle.md, docs/adr/0004-acceptance-tests-are-frozen.md, docs/adr/0005-ceremony-is-rigor-times-size.md, docs/adr/0008-rules-are-registries.md, specs/merge-checklist.md

## Final-review findings (round 1)

- [X] BF-001 fix Q1 — spec-kit-mcp-server/speckit/state.py, spec-kit-mcp-server/speckit/artifacts.py, spec-kit-mcp-server/test_units.py
- [X] BF-002 fix Q2 — spec-kit-mcp-server/server.py, spec-kit-mcp-server/speckit/state.py, spec-kit-mcp-server/test_workflow.py
- [X] BF-003 fix Q3 — spec-kit-mcp-server/speckit/artifacts.py, spec-kit-mcp-server/speckit/lint.py, spec-kit-mcp-server/test_units.py
- [X] BF-004 fix Q4 — src/references/skills/spec-kit-implement.md, CHANGELOG.md
- [X] BF-005 fix Q5 — spec-kit-mcp-server/test_units.py, spec-kit-mcp-server/test_workflow.py
- [X] BF-006 fix Q6 — src/references/skills/spec-kit-implement.md
- [X] BF-007 fix Q7 — spec-kit-mcp-server/server.py, spec-kit-mcp-server/test_workflow.py
- [X] BF-008 fix Q8 — src/skills/spec-kit-workflow.md, spec-kit-mcp-server/README.md, AGENTS.md

## Dependencies & Execution Order

- Phase 1 before Phase 2 (one failing run for the feature); Phase 3 after Phase 2, since the skills name what the server returns.
