# Tasks: Loop report

**Input**: plan.md, spec.md · **TDD**: active

**Implemented-by**: claude

## Phase 1: The probes and the tests

- [X] T001 [SEAM] Probe the git output the report reads: the first-parent log limited to `specs/<feature>/` (merge commits of 001 and 002 with both parents), `diff --numstat --no-renames` on a merge commit (tab-separated, `-` for a binary), `log --all --no-merges --format=%H%x09%at%x09%s`, and the subject and body of a real squash landing — specs/003-loop-report/evidence/T001-probe-git.txt
- [X] T002 [TEST] [AC-001] Checks named `AC-001 …`: a temp git project with one closed feature on a branch merged by a merge commit; the report lists its final-review rounds (all and code), acceptance rounds, bugs, commits by kind, lines by class and the ratio, each with its source, equal to the counts the test builds; totals; `git status --porcelain` empty after the call; called without a feature — spec-kit-mcp-server/test_workflow.py
- [X] T003 [TEST] [AC-002] Checks named `AC-002 …`: a second feature landed by one squash commit; each feature's lines come from its landing commit and the source names `merge commit <sha>` / `squash commit <sha>`; the squash message names neither the feature nor its branch; a later commit that edits another file of the folder is no landing; a feature never merged reads `branch <name>, not merged` — spec-kit-mcp-server/test_workflow.py
- [X] T004 [TEST] [AC-003] Checks named `AC-003 …`: `close_feature` on a feature whose branch holds commits of known kinds and author times returns `facts_md` with the commits-by-kind line; under rigor regulated the change-record draft of `advance_phase` carries it — spec-kit-mcp-server/test_workflow.py
- [X] T005 [TEST] [AC-004] Checks named `AC-004 …`: the squash feature's branch deleted; the feature whose close facts carry the new lines reads commits from them (source `close facts`), also when the line is in `change-record.md`; the one without is listed with `branch gone` for commits, its rounds, bugs and lines still reported — spec-kit-mcp-server/test_workflow.py
- [X] T006 [TEST] [AC-005] Checks named `AC-005 …`: the measured tier by file count (6 → S, 7 and 25 → M, 26 → L); a feature declared S with 30 product and test files reads declared S, measured L; documentation and paperwork files are not counted; its derived phase and lint findings are the same with and without the report — spec-kit-mcp-server/test_units.py
- [X] T007 [TEST] [AC-006] Check named `AC-006 …`: the skill set is checked against 400,000 bytes — spec-kit-mcp-server/test_skills.py
- [X] T008 [TEST] Commit kinds by subject (every row of the plan's kind table, `bugfix plan` as fix, `other` for the rest), a subject naming the feature after its first word not counted, a copy of a commit on another ref counted once, the classes (paperwork, each documentation key, a key not set, test by `[TEST]` task and by name including `Foo.Tests/BarTests.cs`, product), the facts line read back, a missing source per reason (`no git`, a base that does not exist), 30 closed features reported in under 10 s; the package layering keeps `review` free of `loop` — spec-kit-mcp-server/test_units.py

## Phase 2: The server

- [X] T009 Commits of a feature, kinds, the line counter, landing commits found by what they change, the base ref, the branch fallback, classes, measured size, the facts line (write and read), `loop_report(feature)` — spec-kit-mcp-server/speckit/loop.py
- [X] T010 `_facts_md` takes the line; `close_feature` and the change-record draft of `advance_phase` pass it; the `loop_report` tool registered — spec-kit-mcp-server/speckit/review.py, spec-kit-mcp-server/server.py

## Phase 3: The documents and the run on this repository

- [X] T011 The size limit raised to 400,000 bytes, in the check, its label and every document naming the figure — spec-kit-mcp-server/test_skills.py, AGENTS.md, docs/design/skills.md, docs/adr/0006-one-screen-skills.md
- [X] T012 The tool in every list of tools and the close facts' new line where they are described: tool table and count (21), the umbrella skill's tool list, the server README, the epic close's metrics, the changelog — AGENTS.md, README.md, docs/design/system.md, src/skills/spec-kit/SKILL.md, spec-kit-mcp-server/README.md, src/references/skills/spec-kit-epic.md, src/references/skills/spec-kit-summarize.md, CHANGELOG.md
- [X] T013 Run the report on this repository and compare 002 with the expected figures of SC-001 (AC-007) — specs/003-loop-report/evidence/acceptance-r1-AC-007-report.json, specs/003-loop-report/evidence/acceptance-r1-AC-007.txt

## Final-review findings (round 1)

- [X] BF-001 fix Q1 — spec-kit-mcp-server/speckit/loop.py, spec-kit-mcp-server/test_units.py
- [X] BF-002 fix Q2 — user-guide.md, AGENTS.md
- [X] BF-003 fix Q3 — spec-kit-mcp-server/test_workflow.py, spec-kit-mcp-server/test_units.py
- [X] BF-004 fix Q6 — spec-kit-mcp-server/speckit/loop.py, spec-kit-mcp-server/test_units.py
- [X] BF-005 document Q4 (D-009: the behaviour stays) — spec-kit-mcp-server/speckit/loop.py, specs/003-loop-report/spec.md, user-guide.md
- [X] BF-006 fix Q7 (D-010) — AGENTS.md, README.md, CHANGELOG.md, docs/design/system.md

## Dependencies & Execution Order

- T001 before T002–T005 (the fixtures follow the probed shapes). Phase 1 is RED before Phase 2; T009 before T010.
- Phase 3 after Phase 2; T011 alone may go first (it touches no server code). T013 last, after the suites pass.
