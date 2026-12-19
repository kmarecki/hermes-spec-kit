# Tasks: Evidence capture

**Input**: plan.md, spec.md · **TDD**: active

## Phase 1: The probe and the tests

- [ ] T001 [SEAM] Probe the pipeline status answer: the merge checklist's `ci_status` command for this branch — a finished run, an unfinished one if one can be caught, no run; list or object, the fields present — specs/004-evidence-capture/evidence/T001-probe-ci-status.txt
- [ ] T002 [TEST] [AC-001] Checks named `AC-001 …`: the script on a command that exits 0 and on one that exits 1, in a temp git project; the file's first line, the command, exit code, commit, UTC start time and output; a command run through a pipe still fails when the first command fails; called from a subdirectory, the file lands in the feature's `evidence/`; refusals (missing feature, a name with `/` or `..`) write nothing; exit 127 says the command could not run — spec-kit-mcp-server/test_workflow.py
- [ ] T003 [TEST] [AC-002] Checks named `AC-002 …`: output larger than the budget — the file under 20,000 bytes, the first and last lines kept, a failing line from the middle kept, the count of lines left out; colour codes and carriage returns removed; `--grep` keeps matching lines and fails when none match — spec-kit-mcp-server/test_workflow.py
- [ ] T004 [TEST] [AC-003] Checks named `AC-003 …`: script-written `final-check-<name>.txt` (pass and fail), a phase check, `acceptance-r1-AC-001.txt` and a failing run read by `close_feature`, `lint_artifacts` and `acceptance_status` exactly as hand-written files with the same first line; an old-form hand-written file reads as before — spec-kit-mcp-server/test_workflow.py
- [ ] T005 [TEST] [AC-004] Checks named `AC-004 …`: an uncommitted change → the commit line says so; a directory without git and a repository with no commit → `no git` / `no commit`, file still written — spec-kit-mcp-server/test_workflow.py
- [ ] T006 [TEST] [AC-005] Checks named `AC-005 …`: `--ci` with a stand-in status command printing the probed shape (probe: evidence/T001-probe-ci-status.txt) — success → PASS with `ci:<id>` and the run commit; failure, cancelled, unfinished, empty list, not JSON, a failing query → FAIL with the reason, never PASS — spec-kit-mcp-server/test_workflow.py
- [ ] T007 [TEST] [AC-006] Checks named `AC-006 …`: the review procedure and the final-review template say the round is the only copy of the reviewer's report and that a round's evidence files hold command output only; no step asks for a report file — spec-kit-mcp-server/test_skills.py
- [ ] T008 [TEST] [AC-007] Checks named `AC-007 …`: each step that saves a command's output (the list of plan § The references) names `spec-kit-capture.sh`; the file form is described only in `evidence.md`; the script is in `src/scripts/` and executable; the server's check messages name it — spec-kit-mcp-server/test_skills.py

## Phase 2: The script and the server message

- [ ] T009 The capture script: root, refusals, the run under `bash -o pipefail`, the header lines, the output budget, `--grep`, `--ci` — src/scripts/spec-kit-capture.sh
- [ ] T010 The check messages name the script — spec-kit-mcp-server/speckit/review.py

## Phase 3: The references, the skills and the documents

- [ ] T011 The file form and the script described once; the rule "saved through the script, never retold" — src/references/evidence.md
- [ ] T012 Every step that saves a command's output names the script — src/references/skills/spec-kit-implement.md, src/references/acceptance.md, src/references/skills/spec-kit-test.md, src/skills/spec-kit-test.md
- [ ] T013 The round is the only copy of the reviewer's report; the mechanical checks and `final-ci.txt` through the script — src/references/skills/spec-kit-review.md, src/templates/review-final-template.md, src/skills/spec-kit-review.md
- [ ] T014 The documents: the scripts line of the codebase tour, the user guide where it tells how evidence is saved, the changelog — AGENTS.md, user-guide.md, CHANGELOG.md

## Dependencies & Execution Order

- T001 before T006 (its fixture copies the probed shape). Phase 1 is RED before Phase 2; T009 before T010.
- Phase 3 after Phase 2; T011 before T012 and T013 (they point at it). From the moment T009 is green, this feature's own evidence files are written through the script (SC-001).
