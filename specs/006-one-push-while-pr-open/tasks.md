# Tasks: One push while a pull request is open

**Input**: plan.md, spec.md · **TDD**: active
**Implemented-by**: claude (claude-opus-5-6)

## Phase 1: The rule and the server (US1, US2)

- [ ] T001 [US1] [TEST] [AC-001] [AC-002] the commit rules define every value, the open pull request and the pipeline exception — spec-kit-mcp-server/test_skills.py
- [ ] T002 [US1] [TEST] [AC-003] [AC-004] the four steps point at the rule; the template names the values and keeps `true` — spec-kit-mcp-server/test_skills.py
- [ ] T003 [US2] [TEST] [AC-005] [AC-006] the stop answer per value — spec-kit-mcp-server/test_units.py
- [ ] T004 [US1] The section `## Pushing` and the pointers — src/references/commits.md, src/references/preflight.md, src/references/skills/spec-kit-implement.md, src/references/skills/spec-kit-review.md, src/references/skills/spec-kit-summarize.md
- [ ] T005 [US1] The template line — src/templates/git-conventions-template.md
- [ ] T006 [US2] The stop rule accepts `until-pr` — spec-kit-mcp-server/speckit/state.py
- [ ] T007 Docs the change makes wrong — spec-kit-mcp-server/README.md, user-guide.md, CHANGELOG.md

## Dependencies & Execution Order

- T001 – T003 fail first, then T004 – T006; T007 last.
