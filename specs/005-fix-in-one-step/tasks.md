# Tasks: Fix in one step

**Input**: plan.md, spec.md · **TDD**: active

## Phase 1: The tests

- [ ] T001 [TEST] [AC-001] Checks named `AC-001 …`: two temp git projects with the same feature and acceptance bug — fixed in four commits (`per-step`) and in one commit (`fix_commits: one`); `get_feature_state`, `get_next_actions`, `lint_artifacts` and `close_feature` give the same answers — spec-kit-mcp-server/test_workflow.py
- [ ] T002 [TEST] [AC-002] Checks named `AC-002 …`: `fix_commits` absent → `per-step`; `one` and `per-step` read as written; an unknown value reported in `invalid` and read as absent — spec-kit-mcp-server/test_units.py
- [ ] T003 [TEST] [AC-003] Checks named `AC-003 …`: at P2, done `BF-###` tasks with `BF-001-red.txt`, with a red file named on the line, with `no test — <reason>`, and with nothing (reported); under rigor regulated an error; at P1, under test-after and for a feature with a close document nothing — spec-kit-mcp-server/test_workflow.py
- [ ] T004 [TEST] [AC-004] Checks named `AC-004 …`: round 1 NOT READY committed with the fix batch, round 2 READY and acceptance round 1 PASS committed with the close — the gate, the derived status and `close_feature` answer as with separate commits — spec-kit-mcp-server/test_workflow.py
- [ ] T005 [TEST] [AC-005] Checks named `AC-005 …`: the profile per rigor (mvp and standard `one`, regulated `per-step`); the merge-checklist template's commented line; `one` under rigor regulated is a lint error — spec-kit-mcp-server/test_units.py
- [ ] T006 [TEST] [AC-006] Checks named `AC-006 …`: `commits.md` holds the rule once; the implement, test, review, workflow and summarize references and the plan and tasks skills point at it; the `rigor.md` row; parity and size by the existing checks — spec-kit-mcp-server/test_skills.py

## Phase 2: The key and the lint rule

- [ ] T007 `fix_commits` in `KEY_SPECS`, the profiles and `_KEY_STRENGTH` — spec-kit-mcp-server/speckit/settings.py, spec-kit-mcp-server/speckit/lint.py
- [ ] T008 `_rule_fix_failing_run`, registered in `RULES` — spec-kit-mcp-server/speckit/lint.py

## Phase 3: The rules and the documents

- [ ] T009 The rule and its table, written once — src/references/commits.md
- [ ] T010 The key's row; the template's commented line — src/references/rigor.md, src/templates/merge-checklist-template.md
- [ ] T011 The procedures point at the rule: bugfix mode (and its failing run as `BF-###-red.txt`), the bugfix chain, the bug log and the acceptance round, the review round, the close commit; the plan and tasks skills' bugfix commit line — src/references/skills/spec-kit-implement.md, src/references/skills/spec-kit-workflow.md, src/references/skills/spec-kit-test.md, src/references/skills/spec-kit-review.md, src/references/skills/spec-kit-summarize.md, src/skills/spec-kit-plan.md, src/skills/spec-kit-tasks.md
- [ ] T012 The documents: the profile-keys table, the Git Conventions lines, the changelog — user-guide.md, AGENTS.md, CHANGELOG.md

## Dependencies & Execution Order

- Phase 1 is RED before Phase 2; Phase 3 after Phase 2 (T009 before T010 and T011, which point at it).
