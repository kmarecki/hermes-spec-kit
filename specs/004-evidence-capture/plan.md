# Implementation Plan: Evidence capture

**Branch**: feat/004-evidence-capture | **Date**: 2026-12-20 | **Spec**: spec.md (size and security level are read there)
**Modules**: distribution, process-rules, skills, artifacts

## Summary

One bash script, `src/scripts/spec-kit-capture.sh`, runs a command for a feature and writes `specs/<feature>/evidence/<name>.txt`: the result from the exit code (or, in pipeline mode, from the run), the command, the exit code, the commit and whether the tree was clean, the UTC start time, and the output cut to fit the evidence budget. The references describe that file once (`evidence.md`) and every step that saves a command's output names the script in one line. The review procedure and its template say the round is the only copy of the reviewer's report. The server's readers are unchanged; one server message that tells the agent how to write a check's file names the script.

## Current Design

Not yet built — see the sections below.

## Technical Context

Bash (as `spec-kit-log.sh` and `spec-kit-history.sh`), `git`, and the `python3` the toolkit already needs (only to read the pipeline's JSON answer — no `jq` dependency). Installed by the existing copy of `src/scripts/*.sh` in `scripts/install.sh` (with `chmod +x`) and the `spec-kit/scripts/` link of `scripts/install-claude.sh`; nothing to change in either. Tests: `test_workflow.py` runs the script in temporary git projects and reads the files through the server's tools; `test_skills.py` checks the text. No new setting, key, tool or dependency.

## Constitution Check *(advisory gate)*

Simplicity: one script, no option beyond what a step needs (`--grep`, `--ci`). The server runs no command (epic cross-feature rule; ED-006) — the script is the agent's tool, not the server's. No violation.

## External Seams

| Seam | Kind | Probe (what to query before writing the fixture) |
|------|------|------|
| The pipeline status answer | the merge checklist's `ci_status` command (`gh run list --branch {branch} --workflow mcp-tests.yml --limit 1 --json databaseId,headSha,conclusion`) | Run it for this branch: the shape of a finished run and, if one can be caught, an unfinished one (`status`, `conclusion` empty); whether the answer is a list or an object; what `gh` prints with no run. The fixtures of AC-005 copy that shape |

## Acceptance Test Strategy

The suites print checks and write no JUnit file, so every AC is `command` level, as in features 001–003.

| AC | Level | Harness | Test file | Needs | Result source |
|----|-------|---------|-----------|-------|---------------|
| AC-001 | command | the script run with `subprocess` in a temp git project; the file read back | `test_workflow.py` | bash, git | checks named `AC-001 …` |
| AC-002 | command | a command printing more than the budget, with a failing line in the middle | `test_workflow.py` | — | `AC-002 …` |
| AC-003 | command | script-written files for a check (`final-check-x.txt`, phase check), a command AC (`acceptance-r1-AC-001.txt`) and a demo e2e, read by `close_feature` / `lint_artifacts` / `acceptance_status` over stdio, against hand-written files with the same first line; a hand-written file of the old form | `test_workflow.py` | — | `AC-003 …` |
| AC-004 | command | an uncommitted file in the temp project; a directory without git | `test_workflow.py` | — | `AC-004 …` |
| AC-005 | command | `--ci` with a stand-in status command that prints the probed shape: success, failure, unfinished, empty, not JSON | `test_workflow.py` | — | `AC-005 …` |
| AC-006 | command | text of `src/references/skills/spec-kit-review.md` and `src/templates/review-final-template.md` | `test_skills.py` | — | `AC-006 …` |
| AC-007 | command | every step that saves a command's output names `spec-kit-capture.sh`; the form only in `evidence.md`; the script in `src/scripts/`; parity; size | `test_skills.py` | — | `AC-007 …` |

## Design *(M / L)*

**The call.** `spec-kit/scripts/spec-kit-capture.sh <feature> <name> [--grep <regex>] [--ci] -- <command>` — the command is one string run by `bash -o pipefail -c`, so a failing suite piped into `grep` or `tail` still fails. The script finds the project root first (`git rev-parse --show-toplevel`, else the nearest parent holding `specs/<feature>/`) and writes there whatever directory it was called from or the command changes to; the command itself runs in the directory the script was called from, as the agent typed it.

**Refusals, nothing written** (exit 2): fewer arguments than needed; a feature folder that does not exist; a name that is empty, contains `/` or `..`, or starts with `-`. `.txt` is appended when missing.

**The file.**
```
RESULT: PASS | FAIL
$ <command>
exit: <code> · commit: <short sha>[ + uncommitted changes] · started: <UTC ISO> · took: <s>s
oracle: ci:<run-id> · run commit: <short sha> · run: <status>/<conclusion>      ← --ci only
---
<output>
```
Line 1 is what every reader already reads; lines 2–3 match `evidence.md`'s "command, then the time". `commit:` reads `no git` or `no commit` when that is so. Exit 126 / 127 add `(the command could not run)` to the exit line, so the review marks the item unverified, not failed (its procedure already says so).

**The output.** Colour codes and carriage returns removed. Budget 16,000 bytes of output (lint's `EVIDENCE_LOG_BUDGET` is 20,000 for the whole file). Under it, kept whole. Over it: the first 40 lines, every middle line that looks like a failure (the words `FAIL`, `Error`, `Exception`, `✗` — the signals lint's failing-run check reads) up to a share of the budget, the last 80 lines, and one line `[… N lines left out …]` where lines were dropped; cut further from the middle if still over. `--grep <regex>` keeps only matching lines (for one criterion's checks out of a whole suite); no match → `RESULT: FAIL` and the line `no output line matched <regex>`, since a criterion whose checks did not run is not a pass.

**Pipeline mode (`--ci`).** The command is the project's `ci_status`; its answer is read with `python3`: a list (first item) or an object with `databaseId`, `headSha`, `conclusion`, and `status` when present. `RESULT: PASS` only for `conclusion: success` with a finished status; anything else — failure, cancelled, unfinished, an empty list, text that is not JSON, a non-zero exit of the query — is `RESULT: FAIL` with the reason on the oracle line. The output section holds the answer itself.

**What the server reads — unchanged** (D-002): `_check_runs` reads line 1; lint's failing-run check reads the text, which still holds the failing lines; `acceptance_status` reads the first line of `acceptance-r<N>-AC-###.txt`. The one server change is text: `_check_findings`' "how" and "did not pass" messages (`speckit/review.py:316`, `:320`) name the script, so the server's advice matches the references.

**The references (FR-009).** `evidence.md` § Files describes the file form and the script once, and the rule "a command's output is saved through the script, never retold". Each step that saves output names the script in one line and keeps its file name: `spec-kit-implement.md` (RED, probe, demo e2e, GREEN, phase checks, characterisation, env, BF green and probe, tail checks, lanes, pipeline, regression), `acceptance.md` §4–5 (the failing run, command criteria with `--grep`, the fast run), `spec-kit-review.md` (MECHANICAL, the pipeline summary `final-ci.txt` with `--ci`, a deferred e2e run), `spec-kit-test.md` where it names the round's output. The one-screen skills keep their lines; `spec-kit-test.md` step 2 says "through the capture script". Probes that read the real system by a command go through the script as well; a probe made by reading files stays hand-written.

**One copy of the report (FR-007).** `spec-kit-review.md` (§3–4 and Commit) and the template's header: the round is the only place the reviewer's report, notes and break attempts are written; a round's evidence files hold command output only (`final-*.txt` through the script); a sub-agent reviewer returns its report into the round, not into a file. Existing `final-break-attempts.txt` files of closed features are left as they are.

**Documents.** `AGENTS.md` (the codebase tour's `src/scripts/` line), `README.md` / `user-guide.md` where they list the scripts or tell how evidence is saved, `CHANGELOG.md`. The design docs named under Modules are patched at the close.

**Security answers.** The name is checked before any write (refusals above); the file path is built only from the root, `specs/<feature>/evidence/` and the checked name. The command is the caller's and runs with the caller's rights; the script adds no network access. Output is not filtered for secrets — the diff scan's secret check reads evidence files as every added line.

**Size.** About 14 files: the script, `review.py`, two test files, `evidence.md`, `acceptance.md`, three skill references, one or two skill screens, the review template, `AGENTS.md`, `CHANGELOG.md`, `user-guide.md`.

## Rounds (ADR log)

> One dated section per bugfix / reopen round, appended, never edited. At close, rounds that
> pass the ADR bar become project ADRs.
