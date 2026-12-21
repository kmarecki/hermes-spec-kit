# Tasks: Evidence capture

**Input**: plan.md, spec.md · **TDD**: active

**Implemented-by**: claude

## Phase 1: The probe and the tests

- [X] T001 *(withdrawn 2026-12-20 — D-004: the pipeline mode is dropped, nothing to probe)* ~~Probe the pipeline status answer~~ — specs/004-evidence-capture/decisions.md
- [X] T002 [TEST] [AC-001] [AC-008] Checks named `AC-001 …`: the script on a command that exits 0 and on one that exits 1, in a temp git project; the file's first line, the command, exit code, commit, UTC start time and output; a command run through a pipe still fails when the first command fails; called from a subdirectory, the file lands in the feature's `evidence/`; refusals (missing feature, a name or feature id with `/` or `..`, more than one word after `--`) write nothing; exit 127 says the command could not run; the script prints one line back. Checks named `AC-008 …`: a re-run killed mid-way leaves the interrupted stub, not the earlier PASS; a command that reads stdin ends; feature `..` refused — spec-kit-mcp-server/test_workflow.py
- [X] T003 [TEST] [AC-002] Checks named `AC-002 …`: output larger than the budget — the file under 20,000 bytes, the first and last lines kept, failing lines of several runners from the middle kept (`FAIL`, `Failed`, `not ok`, `✗`), the count of lines left out; colour codes, carriage returns, NUL and invalid bytes handled; the script's failure pattern equals lint's `_FAIL_SIGNAL_RE` — spec-kit-mcp-server/test_workflow.py
- [X] T004 [TEST] [AC-003] Checks named `AC-003 …`: script-written `final-check-<name>.txt` (pass and fail), a phase check, `acceptance-r1-AC-001.txt`, a `<TASK>-demo-e2e.txt` and a failing run read by `close_feature`, `lint_artifacts` and `acceptance_status` exactly as hand-written files with the same first line; an old-form hand-written file reads as before — spec-kit-mcp-server/test_workflow.py
- [X] T005 [TEST] [AC-004] Checks named `AC-004 …`: an uncommitted change outside `specs/` → the commit line counts it; a new evidence file under the feature's folder does not; a directory without git and a repository with no commit → `no git` / `no commit`, file still written — spec-kit-mcp-server/test_workflow.py
- [X] T006 *(withdrawn 2026-12-20 — D-004: the pipeline mode is dropped)* ~~the pipeline-mode checks~~ — specs/004-evidence-capture/decisions.md
- [X] T007 [TEST] [AC-006] Checks named `AC-006 …`: the review procedure and the final-review template say the round is the only copy of the reviewer's report and that a round's evidence files hold command output only; no step asks for a report file — spec-kit-mcp-server/test_skills.py
- [X] T008 [TEST] [AC-007] Checks named `AC-007 …`: each step that saves a command's output (the list of plan § The references) names `spec-kit-capture.sh`; the file form is described only in `evidence.md` (`rigor.md`, `compliance.md`, the merge-checklist template point at it); the script is in `src/scripts/` and executable; the scripts' absolute paths resolve in both editions (`test_hermes_paths_resolve` covers `scripts/`); the server's check messages name it — spec-kit-mcp-server/test_skills.py

## Phase 2: The script and the server message

- [X] T009 The capture script: the root, refusals, the stub then the atomic move, the run under `bash -o pipefail` with stdin `/dev/null`, the header lines, the output handling in `python3 -I` within the budget — src/scripts/spec-kit-capture.sh
- [X] T010 The check messages name the script — spec-kit-mcp-server/speckit/review.py

## Phase 3: The references, the skills and the documents

- [X] T011 The file form, the script and its absolute paths described once; the rule "saved through the script, never retold"; the other places that restate the first line point at it — src/references/evidence.md, src/references/rigor.md, src/references/compliance.md, src/templates/merge-checklist-template.md
- [X] T012 Every step that saves a command's output names the script — src/references/skills/spec-kit-implement.md, src/references/acceptance.md, src/references/skills/spec-kit-test.md, src/skills/spec-kit-test.md
- [X] T013 The round is the only copy of the reviewer's report; the merge-checklist commands, review checks and security scans through the script (`final-diff-scan.txt`, `final-ci.txt` stay the agent's) — src/references/skills/spec-kit-review.md, src/templates/review-final-template.md, src/skills/spec-kit-review.md
- [X] T014 The documents: the scripts line of the codebase tour, the user guide where it tells how evidence is saved, the changelog — AGENTS.md, user-guide.md, CHANGELOG.md

## Phase 4: The failing-run check reads the output, not the header

- [X] T015 [TEST] [AC-008] Checks named `AC-008 …`: `lint_artifacts` on script-written failing-run files — one with failing tests (accepted), one whose command passed (`RESULT: PASS` → reported), one whose command could not run (reported); a hand-written failing-run file reads as today — spec-kit-mcp-server/test_workflow.py
- [X] T016 Lint's failing-run check reads only what follows the script's header — spec-kit-mcp-server/speckit/lint.py

## Final review findings (premerge_findings: tasks)

- [X] BF-001 fix Q1 — src/scripts/spec-kit-capture.sh
- [X] BF-002 fix Q2 — src/scripts/spec-kit-capture.sh
- [X] BF-003 fix Q3 — spec-kit-mcp-server/test_workflow.py
- [X] BF-004 fix Q4 — src/scripts/spec-kit-capture.sh
- [X] BF-005 fix Q5 — src/scripts/spec-kit-capture.sh

## Dependencies & Execution Order

- T001 and T006 withdrawn (D-004). Phase 1 is RED before Phase 2; T009 before T010. Phase 4 has its own RED (T015) before T016; it may run after Phase 2.
- Phase 3 after Phase 2; T011 before T012 and T013 (they point at it). From the moment T009 is green, this feature's own evidence files are written through the script (SC-001).
