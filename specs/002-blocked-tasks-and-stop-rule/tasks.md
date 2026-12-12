# Tasks: Blocked tasks, scoped questions and a stop rule

**Input**: plan.md, spec.md · **TDD**: active

**Implemented-by**: claude

## Phase 1: The tests

- [ ] T001 [TEST] [AC-001] Checks named `AC-001 …`: the tag is parsed, counted, listed and shown on the card; a done task is not blocked — spec-kit-mcp-server/test_units.py
- [ ] T002 [TEST] [AC-002] Checks named `AC-002 …`: an unresolved reference is a lint error, the tag on a done task a warning — spec-kit-mcp-server/test_units.py
- [ ] T003 [TEST] [AC-003] Checks named `AC-003 …`: the stop answer in phase 4 — spec-kit-mcp-server/test_units.py
- [ ] T004 [TEST] [AC-004] Checks named `AC-004 …`: an open `ask` is listed with its tasks; lint warns when nothing is blocked on it; an answered one is silent — spec-kit-mcp-server/test_units.py
- [ ] T005 [TEST] [AC-005] Checks named `AC-005 …`: the stop answer in phase 5 — spec-kit-mcp-server/test_units.py
- [ ] T006 [TEST] [AC-006] Checks named `AC-006 …`: the skill, the pre-action checks and the templates carry the rules — spec-kit-mcp-server/test_skills.py
- [ ] T007 [TEST] The stop answer and the waiting list over stdio — spec-kit-mcp-server/test_workflow.py

## Phase 2: The server

- [ ] T008 Parse the tag and the open questions — spec-kit-mcp-server/speckit/artifacts.py, spec-kit-mcp-server/speckit/core.py
- [ ] T009 Waiting list, blocked count, the card's task line, the stop answer — spec-kit-mcp-server/speckit/state.py
- [ ] T010 The lint rule in the registry — spec-kit-mcp-server/speckit/lint.py
- [ ] T011 The gate's task message names what blocked tasks wait on; `get_next_actions` returns the answer and the list — spec-kit-mcp-server/speckit/review.py, spec-kit-mcp-server/server.py

## Phase 3: The skills and the documents

- [ ] T012 The implement screen and its procedure: environment step, blocked-task rule, the pipeline in the tail — src/skills/spec-kit-implement.md, src/references/skills/spec-kit-implement.md
- [ ] T013 The scoped question and the stop rule; a blocked task's criterion is deferred — src/references/preflight.md, src/references/acceptance.md
- [ ] T014 The tag in the task format, the `ask` kind — src/templates/tasks-template.md, src/templates/decisions-template.md
- [ ] T015 Documents the change makes wrong: tool table and artifact rules, the server README, the design docs of the modules, the user guide, the changelog — AGENTS.md, spec-kit-mcp-server/README.md, docs/design/workflow-state.md, docs/design/artifacts.md, docs/design/process-rules.md, docs/design/skills.md, user-guide.md, CHANGELOG.md

## Dependencies & Execution Order

- Phase 1 before Phase 2 (one failing run for the feature); Phase 3 after Phase 2, since the skills name what the server returns.
