# Tasks: Phase 4 holds while a planned task is open

**Input**: plan.md, spec.md · **TDD**: active

**Implemented-by**: claude

- [X] T001 [TEST] [AC-001] Checks named `AC-001 …`: open planned task + bugs.md → phase 4; the advance to 5 is refused and names the task — spec-kit-mcp-server/test_units.py
- [X] T002 [TEST] [AC-002] Checks named `AC-002 …`: planned tasks done + bugs.md with an open bug and an open BF task → phase 5; no tasks parsed + bugs.md → phase 5 — spec-kit-mcp-server/test_units.py
- [X] T003 [TEST] Replace the check of the old rule ("bugs.md → phase 5" with tasks pending) by the new one, over stdio — spec-kit-mcp-server/test_workflow.py
- [X] T004 Derive phase 4 while a planned task is open; validate the advance to 5 the same way — spec-kit-mcp-server/speckit/state.py
- [X] T005 Documents the change makes wrong: the artifact → phase table and the prerequisite graph, the design doc of the module, the server README, the changelog , the no-server phase table of the workflow skill, the line reference of merge-checklist P1 — AGENTS.md, docs/design/workflow-state.md, spec-kit-mcp-server/README.md, CHANGELOG.md, src/references/skills/spec-kit-workflow.md, specs/merge-checklist.md
- [ ] BF-001 fix Q1 — user-guide.md
