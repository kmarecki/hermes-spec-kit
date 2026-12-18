# Tasks: Loop report

**Input**: plan.md, spec.md · **TDD**: active

## Phase 1: The probes and the tests

- [ ] T001 [SEAM] Probe the git output the report reads: the first-parent log limited to `specs/<feature>/` (merge commits of 001 and 002 with both parents), `diff --numstat --no-renames` on a merge commit (tab-separated, `-` for a binary), `log --all --no-merges --format=%H%x09%at%x09%s` — specs/003-loop-report/evidence/T001-probe-git.txt
- [ ] T002 [TEST] [AC-001] Checks named `AC-001 …`: a temp git project with one closed feature on a branch merged by a merge commit; the report lists its final-review rounds (all and code), acceptance rounds, bugs, commits by kind, lines by class, the ratio and active time per stage, each with its source, equal to the counts the test builds; totals; `git status --porcelain` empty after the call — spec-kit-mcp-server/test_workflow.py
- [ ] T003 [TEST] [AC-002] Checks named `AC-002 …`: a second feature landed by one squash commit; each feature's lines come from its landing commit and the source names `merge commit <sha>` / `squash commit <sha>`; a feature never merged reads `branch <name>, not merged` — spec-kit-mcp-server/test_workflow.py
- [ ] T004 [TEST] [AC-003] Checks named `AC-003 …`: `close_feature` on a feature whose branch holds commits of known kinds and author times returns `facts_md` with the commits-by-kind line and the active-time line, gaps of 2 h and more left out — spec-kit-mcp-server/test_workflow.py
- [ ] T005 [TEST] [AC-004] Checks named `AC-004 …`: the squash feature's branch deleted; the feature whose close facts carry the new lines reads commits and time from them (source `close facts`); the one without is listed with `branch gone` for commits and time, its rounds, bugs and lines still reported — spec-kit-mcp-server/test_workflow.py
- [ ] T006 [TEST] [AC-005] Checks named `AC-005 …`: the measured tier by file count (6 → S, 7 and 25 → M, 26 → L); a feature declared S with 30 files outside `specs/` reads declared S, measured L; its derived phase and lint findings are the same with and without the report — spec-kit-mcp-server/test_units.py
- [ ] T007 [TEST] [AC-006] Check named `AC-006 …`: the skill set is checked against 400,000 bytes — spec-kit-mcp-server/test_skills.py
- [ ] T008 [TEST] Commit kinds by subject (every row of the plan's kind table, `other` for the rest), a subject naming the feature after its first word not counted, the stage of `other`, the classes (paperwork, each documentation key, a key not set, test by `[TEST]` task and by name, product), the facts lines read back, a missing source per reason; the package layering keeps `review` free of `loop` — spec-kit-mcp-server/test_units.py

## Phase 2: The server

- [ ] T009 Commits of a feature, kinds, stages, active time, the line counter, landing commits, the branch fallback, classes, measured size, the facts lines (write and read), `loop_report(feature)` — spec-kit-mcp-server/speckit/loop.py
- [ ] T010 `_facts_md` and `_change_record_md` take the two lines; `close_feature` passes them; the `loop_report` tool registered — spec-kit-mcp-server/speckit/review.py, spec-kit-mcp-server/server.py

## Phase 3: The documents and the run on this repository

- [ ] T011 The size limit raised to 400,000 bytes — spec-kit-mcp-server/test_skills.py, AGENTS.md
- [ ] T012 The tool in every list of tools and the close facts' new lines where they are described: tool table and count, the umbrella skill's tool list, the server README, the epic close's metrics, the changelog — AGENTS.md, src/skills/spec-kit/SKILL.md, spec-kit-mcp-server/README.md, src/references/skills/spec-kit-epic.md, src/references/skills/spec-kit-summarize.md, CHANGELOG.md
- [ ] T013 Run the report on this repository and count 002 by hand from git (AC-007) — specs/003-loop-report/evidence/acceptance-r1-AC-007-report.json, specs/003-loop-report/evidence/acceptance-r1-AC-007-hand-count.txt

## Dependencies & Execution Order

- T001 before T002–T005 (the fixtures follow the probed shapes). Phase 1 is RED before Phase 2; T009 before T010.
- Phase 3 after Phase 2; T011 alone may go first (it touches no server code). T013 last, after the suites pass.
