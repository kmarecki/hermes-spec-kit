# Implementation Plan: Evidence capture

**Branch**: feat/004-evidence-capture | **Date**: 2026-12-20 | **Spec**: spec.md (size and security level are read there)
**Modules**: distribution, process-rules, skills, artifacts

## Summary

One bash script, `src/scripts/spec-kit-capture.sh`, runs a command for a feature and writes `specs/<feature>/evidence/<name>.txt`: the result from the exit code, the command, the exit code, the commit and whether the tree was clean, the UTC start time, and the output cut to fit the evidence budget. The references describe that file once (`evidence.md`) and every step that saves a command's output names the script in one line. The review procedure and its template say the round is the only copy of the reviewer's report. The server's readers keep reading line 1; lint's failing-run check reads the output below the header (FR-011); the check messages name the script.

## Current Design

`src/scripts/spec-kit-capture.sh <feature> <name> -- '<command>'` runs one command string for a feature and writes `specs/<feature>/evidence/<name>.txt`. It is installed with the other helper scripts by both installers and named, with its absolute path for each edition, in `src/references/evidence.md`; every step that saves a command's output points there.

- **Where it writes.** The nearest folder holding `specs/<feature>/`, then the git top level. A feature id or name that is empty, `.`, `..`, holds `/` or starts with `-`, a missing feature folder, or anything but one string after `--` is refused before any write.
- **The run.** `bash -o pipefail -c` with stdin closed, in the directory the script was called from. A stub (`RESULT: FAIL` … `interrupted`) replaces the file first; the finished file is written beside it as `.<name>.part` and renamed over it, so a reader sees the stub or the whole file, never an earlier result.
- **The file.** `RESULT: PASS | FAIL` from the exit code; `$ <command>`; `exit: <code>[ (the command could not run)] · commit: <sha>[ + N uncommitted paths] | no git | no commit · started: <UTC> · took: <s>s` — uncommitted paths counted over the whole repository, the feature's own folder left out; `---`; the output.
- **The output.** Colour codes, carriage-return overwrites and NUL bytes removed. Under 16 KB it is kept whole. Over it, `python3 -I` keeps the lines that match lint's failure pattern (up to half the budget), then as much of the start and the end as fits, each gap marked with its count. Without a working `python3` the shell keeps the first 40 and the last 80 lines, each cut to 400 bytes, with the count between.
- **Back to the caller.** One line: the result and the file's path.

Lint's failing-run check reads a captured file by what follows `---`: one whose command passed, could not run or did not finish is reported; a hand-written file is read as before. Every other reader reads line 1. The check messages of `_check_findings` name the script. The final-review round is the only copy of the reviewer's report; a round's evidence files hold command output only. Pipeline summaries (`tail-ci.txt`, `final-ci.txt`) and server tools' answers are written by the agent.

Known limits: without `python3` the shell's cut can pass the size limit; two captures to one name at the same moment can mix their files.

## Technical Context

A bash entry point (as `spec-kit-log.sh` and `spec-kit-history.sh`) that does the running in bash and the output handling in `python3 -I` (the Python the toolkit already needs — portable to macOS bash 3.2 and BSD tools, no `jq`, `timeout` or GNU `sed`), and `git`. Installed by the existing copy of `src/scripts/*.sh` in `scripts/install.sh` (with `chmod +x`) and the `spec-kit/scripts/` link of `scripts/install-claude.sh`; nothing to change in either. Tests: `test_workflow.py` runs the script in temporary git projects and reads the files through the server's tools; `test_skills.py` checks the text. No new setting, key, tool or dependency.

## Constitution Check *(advisory gate)*

Simplicity: one script, no option. The server runs no command (epic cross-feature rule; ED-006) — the script is the agent's tool, not the server's. No violation.

## External Seams

| Seam | Kind | Probe (what to query before writing the fixture) |
|------|------|------|
| ~~The pipeline status answer~~ | withdrawn with the pipeline mode (D-004) | — |

## Acceptance Test Strategy

The suites print checks and write no JUnit file, so every AC is `command` level, as in features 001–003.

| AC | Level | Harness | Test file | Needs | Result source |
|----|-------|---------|-----------|-------|---------------|
| AC-001 | command | the script run with `subprocess` in a temp git project; the file read back | `test_workflow.py` | bash, git | checks named `AC-001 …` |
| AC-002 | command | a command printing more than the budget, with failing lines of several runners (`FAIL`, `Failed`, `not ok`, `✗`) in the middle | `test_workflow.py` | — | `AC-002 …` |
| AC-003 | command | script-written files for a check (`final-check-x.txt`, phase check), a command AC (`acceptance-r1-AC-001.txt`) and a demo e2e, read by `close_feature` / `lint_artifacts` / `acceptance_status` over stdio, against hand-written files with the same first line; a hand-written file of the old form | `test_workflow.py` | — | `AC-003 …` |
| AC-004 | command | an uncommitted file in the temp project; a directory without git | `test_workflow.py` | — | `AC-004 …` |
| ~~AC-005~~ | withdrawn (D-004) | | | | |
| AC-006 | command | text of `src/references/skills/spec-kit-review.md` and `src/templates/review-final-template.md` | `test_skills.py` | — | `AC-006 …` |
| AC-007 | command | every step that saves a command's output names `spec-kit-capture.sh`; the form only in `evidence.md`; the script in `src/scripts/`; parity; size; the scripts' paths resolve in both editions | `test_skills.py` | — | `AC-007 …` |
| AC-008 | command | `lint_artifacts` on script-written failing-run files (failing tests / passed / could not run); a re-run killed mid-way; a command reading stdin; feature `..` | `test_workflow.py` | — | `AC-008 …` |

## Design *(M / L)*

**The call.** `spec-kit-capture.sh <feature> <name> -- '<command>'` — exactly one string after `--` (more words are refused, so the quoting is what the agent wrote), run by `bash -o pipefail -c` with stdin from `/dev/null`, in the directory the script was called from. The references say: do not pipe into `head` (it ends the run with 141 under `pipefail`); the script trims. A pipe into `grep` or `sed` to scope one criterion's checks is fine — no match fails the run. The script prints one line back: the result and the file's path, never the file.

**The root.** The nearest parent of the current directory holding `specs/<feature>/`, then the git top level; the file is written there whatever directory the command changes to.

**Refusals, nothing written** (exit 2): fewer arguments than needed, or more than one after `--`; a feature id or a name that is empty, contains `/`, is `.` or `..`, or starts with `-`; a feature folder that does not exist. `.txt` is appended when missing.

**Never a stale result.** Before the run the file is replaced by a stub, `RESULT: FAIL` with "interrupted — the run did not finish"; the full file is written to a temporary file in the same folder and moved over the stub at the end. A run killed by the agent's own time limit leaves the stub, not an earlier PASS.

**The file.**
```
RESULT: PASS | FAIL
$ <command>
exit: <code> · commit: <short sha>[ + N uncommitted paths] · started: <UTC ISO> · took: <s>s
---
<output>
```
Line 1 is what every reader already reads; lines 2–3 match `evidence.md`'s "command, then the time". Uncommitted paths under `specs/<feature>/` are not counted (the evidence itself). `commit:` reads `no git` or `no commit` when that is so. Exit 126 / 127 add `(the command could not run)` to the exit line, so the review marks the item unverified, not failed.

**The output.** stdout and stderr together, in the order written. Decoded with replacement of invalid bytes; colour codes, carriage-return overwrites and NUL bytes removed. Budget 16,000 bytes of output (lint's `EVIDENCE_LOG_BUDGET` is 20,000 for the whole file). Under it, kept whole. Over it: the first 40 lines, the middle lines that match lint's own failure pattern (`_FAIL_SIGNAL_RE`, copied into the script; a test keeps the two equal) up to half the budget, the last 80 lines, and `[… N lines left out …]` where lines were dropped; cut further from the middle if still over.

**What the server reads** (D-005): line 1 everywhere, as today. One change: lint's failing-run check (`speckit/lint.py`, the text-RED branch) reads only what follows the `---` line of a file that has the script's header, and reports a failing-run file whose first line is `RESULT: PASS` or whose exit line says the command could not run (FR-011). Hand-written files are read as today. The check messages in `_check_findings` (`speckit/review.py:316`, `:320`) name the script.

**The references (FR-009).** `evidence.md` § Files describes the file form and the script once, with the script's absolute path in both editions (`~/.hermes/skills/spec-kit/scripts/`, `~/.claude/skills/spec-kit/scripts/` — references are not rewritten per edition, as `history-tracking.md` already shows); `rigor.md` (the `checks` row), `compliance.md` and `merge-checklist-template.md` point at it instead of describing the first line again; and the rule "a command's output is saved through the script, never retold". Each step that saves output names the script in one line and keeps its file name: `spec-kit-implement.md` (RED, probe, demo e2e, GREEN, phase checks, characterisation, env, BF green and probe, tail checks, lanes, pipeline, regression), `acceptance.md` §4–5 (the failing run, command criteria, the fast run), `spec-kit-review.md` (the merge-checklist commands, the project's review checks, security scans, a deferred e2e run — `final-diff-scan.txt` is a tool's output and `final-ci.txt` a pipeline summary: both stay written by the agent), `spec-kit-test.md` where it names the round's output. The one-screen skills keep their lines; `spec-kit-test.md` step 2 says "through the capture script". Probes that read the real system by a command go through the script as well; a probe made by reading files stays hand-written.

**One copy of the report (FR-007).** `spec-kit-review.md` (§3–4 and Commit) and the template's header: the round is the only place the reviewer's report, notes and break attempts are written; a round's evidence files hold command output only (`final-*.txt` through the script); a sub-agent reviewer returns its report into the round, not into a file. Existing `final-break-attempts.txt` files of closed features are left as they are.

**Documents.** `AGENTS.md` (the codebase tour's `src/scripts/` line), `README.md` / `user-guide.md` where they list the scripts or tell how evidence is saved, `CHANGELOG.md`. The design docs named under Modules are patched at the close.

**Security answers.** The name is checked before any write (refusals above); the file path is built only from the root, `specs/<feature>/evidence/` and the checked name. The command is the caller's and runs with the caller's rights; the script adds no network access. Output is not filtered for secrets — the diff scan's secret check reads evidence files as every added line.

**Size.** About 18 files: the script, `review.py`, `lint.py`, three test files (`test_skills.py`'s path check extended to `scripts/`), `evidence.md`, `acceptance.md`, three skill references, one or two skill screens, the review template, `rigor.md`, `compliance.md`, `merge-checklist-template.md`, `AGENTS.md`, `CHANGELOG.md`, `user-guide.md`.

## Pre-implement review — 2026-12-20 (lite, with a devil's advocate by a separate sub-agent)

No CRITICAL left open. Twelve objections, the key ones verified against this repository:

| # | Severity | Finding | Answer |
|---|----------|---------|--------|
| 1 | CRITICAL | `--ci` reads only this repo's `gh run list` answer; the toolkit proposes `gh run view … headSha,jobs`, `az pipelines runs show`, `glab ci get` (`constitution-detection.md:357-359`) and the review wants a line per job — a green pipeline would read FAIL elsewhere (verified) | the owner: "why i need this in a first place", then "yes drop it and apply all fixes" — D-004: dropped; FR-006, AC-005, T001, T006 withdrawn |
| 2 | HIGH | lint's failure pattern matches the script's own `RESULT: FAIL` and `exit: 127`, so any non-zero run counts as a failing run, and a RED run that passed is not flagged (verified) | accepted — FR-011, AC-008; D-002 reversed by D-005 |
| 3 | HIGH | in `--ci` mode the local commit line would satisfy the regulated `final-ci.txt` commit check for a run on another commit | moot — pipeline mode dropped |
| 4 | HIGH | the tree is nearly always dirty during implement and review (the evidence itself) | accepted — `specs/<feature>/` not counted; the count of other paths given |
| 5 | HIGH | references are linked, not rewritten, into the Claude edition: `spec-kit/scripts/…` from a consumer's directory is exit 127; the path test skips `scripts/` (verified `install-claude.sh:142`, `:224`) | accepted — absolute paths for both editions in `evidence.md`; the path test covers `scripts/` |
| 6 | HIGH | `--grep 'AC-001'` matches other features' `AC-001` checks in the same suite | accepted — `--grep` dropped; a scoping pipe in the command, as 002 and 003 did |
| 7 | MEDIUM | `pipefail` turns `… \| head` into exit 141 | accepted — the references say not to pipe into `head`; the script trims |
| 8 | MEDIUM | a prompt hangs the run; a killed re-run leaves the earlier PASS | accepted — stdin `/dev/null`; a FAIL stub first, moved over at the end (FR-012) |
| 9 | MEDIUM | several words after `--` lose their quoting | accepted — exactly one string |
| 10 | MEDIUM | the feature id is not checked (`specs/..` exists); the git top level first breaks a monorepo | accepted — the id checked like the name; nearest `specs/<feature>/` first |
| 11 | MEDIUM | `rigor.md`, `compliance.md`, the merge-checklist template restate the form; `final-diff-scan.txt` is a tool's output; security scans missing; the demo file missing from T004; the middle cut must keep lint's whole failure pattern; the script must not echo the file | accepted — each in the plan or the tasks |
| 12 | MEDIUM | macOS bash 3.2, BSD tools, NUL bytes | accepted — output handling in `python3 -I` |

Strongest case against the plan: a new seam for a small saving. Kept, smaller: one script, no option, the pipeline left out; the saving is the large machine output (suites, checks, failing runs, criterion files).

## Rounds (ADR log)

> One dated section per bugfix / reopen round, appended, never edited. At close, rounds that
> pass the ADR bar become project ADRs.
