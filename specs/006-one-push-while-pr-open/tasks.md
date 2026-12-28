# Tasks: One push while a pull request is open

**Input**: plan.md, spec.md · **TDD**: active
**Implemented-by**: claude (claude-opus-5-6)

## Phase 1: The rule and the server (US1, US2)

- [X] T001 [US1] [TEST] [AC-001] [AC-002] the commit rules define every value, the open pull request and the pipeline exception — spec-kit-mcp-server/test_skills.py
- [X] T002 [US1] [TEST] [AC-003] [AC-004] the four steps point at the rule; the template names the values and keeps `true` — spec-kit-mcp-server/test_skills.py
- [X] T003 [US2] [TEST] [AC-005] [AC-006] the stop answer per value — spec-kit-mcp-server/test_units.py
- [X] T004 [US1] The section `## Pushing` and the pointers — src/references/commits.md, src/references/preflight.md, src/references/skills/spec-kit-implement.md, src/references/skills/spec-kit-review.md, src/references/skills/spec-kit-summarize.md
- [X] T005 [US1] The template line — src/templates/git-conventions-template.md
- [X] T006 [US2] The stop rule accepts `until-pr` — spec-kit-mcp-server/speckit/state.py
- [X] T007 Docs the change makes wrong — spec-kit-mcp-server/README.md, user-guide.md, CHANGELOG.md

## Final review fixes (Round 1)

- [X] BF-001 [TEST] fix Q3 — whole cells and sentences are compared — spec-kit-mcp-server/test_skills.py
- [X] BF-002 fix Q1, Q4, Q6 — ask by branch; unpushed work is reported; which commits may be pushed for a run — src/references/commits.md
- [X] BF-003 fix Q2, Q5 — a missing line is the owner's push, in the template and the changelog; the close screen pushes before the pull request — src/templates/git-conventions-template.md, src/skills/spec-kit-summarize.md, user-guide.md, CHANGELOG.md
- [X] BF-004 [TEST] fix Q7 — the closing-commit bullet is limited to the values that let the agent push — src/references/commits.md, spec-kit-mcp-server/test_skills.py

## Dependencies & Execution Order

- T001 – T003 fail first, then T004 – T006; T007 last.
