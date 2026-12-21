# Close: Evidence capture

**Feature**: specs/004-evidence-capture/ · **Date**: 2026-12-21 · **Mode**: close
**Change record**: `change-record.md` (the auditor's page — ticket, risk, approvals, rollback, timeline)

A script, `src/scripts/spec-kit-capture.sh`, now writes an evidence file from a command — the result from the exit code, the command, the commit and time it ran on, and the output cut to fit — and every step that saves a command's output names it. Lint judges a captured failing run by its output. The final-review round is the only copy of the reviewer's report. The pipeline mode was dropped by the owner before implement. Twelve FRs (one withdrawn) and eight criteria (one withdrawn); health 100 % (the server's figure).

## Facts

- Implemented by: claude
- CI: ci:50561422900
- Review rounds: 1 self-review by claude · claude-opus-5-5 · NOT READY @ 6d284bf; 2 self-review by claude · claude-opus-5-5 · READY-WITH-FOLLOWUPS @ 1459cdb
- Bugs verified by: no verified bug
- Open follow-ups: none
- Unconfirmed assumptions: none
- Commits by kind: design 1 · pre-implement review 1 · implement 1 · final review 2 · fix 1 · bug log 0 · acceptance 1 · close 0 · ruling 0 · other 1 (before the close commit)

- Gate: passed 2026-12-21T00:20:14+00:00 at 9899b8f

## Evidence

| Gate | Oracle | Reference |
|------|--------|-----------|
| Acceptance | `output:evidence/acceptance-r1.txt`, `output:evidence/acceptance-r1-AC-001.txt` … `AC-008.txt`, all captured by the script · ci:50561422900 | round 1 PASS 7/7 @ 1b3c9c9 |
| The failing run | `output:evidence/feature-red.txt` (by hand — the script did not exist yet), `output:evidence/fix-r1-red.txt` (captured) | the new checks fail before the implementation and before the fix batch |
| Final review | self-review by claude (fresh context: yes) · model claude-opus-5-5 | round 2 READY-WITH-FOLLOWUPS @ 1459cdb; round 1 NOT READY (Q1, Q2 HIGH; Q3–Q5 MEDIUM) |
| External seams | none — the one planned probe was withdrawn with the pipeline mode (D-004) | — |

Implemented by claude; both review rounds and the pre-implement devil's advocate were fresh-context sub-agents, so the reviews are self-reviews (`final_review: fresh`). The reviewers ran the script in scratch repositories (quoting, binary and huge output, monorepos, worktrees, kills at each step, no python3) and mutated lint's new branches in scratch copies.

**SC-001**: every evidence file that records a command's output after the script existed was written by it — `feature-green.txt`, `fix-r1-red.txt`, `fix-r1-green.txt`, `final-test.txt` and the eight acceptance files. By hand: `feature-red.txt` (before the script), `tail-ci.txt` and `final-ci.txt` (pipeline summaries), `final-diff-scan.txt` (a tool's answer) — as the spec says. **SC-002**: features 001–003 keep their status, gate and lint answers (review round 1). **SC-003**: the skill set stays under 400,000 bytes (`acceptance-r1-AC-007.txt`).

## Artifact State

| Artifact | Status |
|----------|--------|
| `spec.md` | ✅ current — Status Closed; FR-006, AC-005 and User Story 2 struck through (withdrawn, D-004); FR-003 marked "(Updated at close) not met when python3 is missing" (Q6) |
| `plan.md` | ✅ Current Design regenerated |
| `tasks.md` | ✅ all done (T001–T016, two of them withdrawn; BF-001–BF-005) · no `bugs.md` |
| `decisions.md` | ✅ rulings D-001, D-004, D-006, D-007; assumption D-005 confirmed by the owner; D-002, D-003 reversed |
| Design docs | ✅ `distribution.md`, `integrity.md`, `process-rules.md`; change-log lines in `artifacts.md`, `skills.md` |
| Epic `001-leaner-loop` | ✅ row #4 closed; follow-ups FU-003, FU-004 added, Target for the owner to name |

## Gaps

| Item | Planned | Actual | Verdict | Rationale / follow-up |
|------|---------|--------|---------|------------------------|
| FR-006, AC-005 | the pipeline result recorded by the script | withdrawn before implement | ✅ resolved — intentional deviation | the owner's ruling D-004: pipeline summaries stay written by hand |
| FR-003 without python3 | the file stays within the size limit | the shell fallback can pass it (120 lines × 400 bytes) | ⚠️ acknowledged | final review Q6, deferred by the owner (D-007) → epic FU-003 |
| Two captures to one name at once | — (not a spec scenario) | they share one partial file and can mix | ⚠️ acknowledged | final review Q7, deferred (D-007) → epic FU-004 |

The facts below read "Open follow-ups: none" because the server counts a finding row as deferred only when it says "deferred"; Q6 and Q7 are deferred — epic FU-003 and FU-004.

Process notes:
- The failing run before the implementation was written by hand: the script did not exist yet. Every later run used it, the fix batch's failing run included.
- Four checks passed in the first failing run by design — they guard that hand-written files read as before; the reviewer recorded them.
- Every file the script wrote during implement carried "+ N uncommitted paths": correct (the code is committed after the passing run), and absent from the review's and acceptance's files, which ran on committed code.

Unverified claims: none. Open questions: none.

## Architecture Decisions

| Decision | Source | ADR bar (why / why not) | Action | ADR |
|----------|--------|-------------------------|--------|-----|
| A command's output is captured by a script, never retold; lint reads a captured failing run by its output; pipeline summaries and tool answers stay hand-written; the review round is the only copy of the reviewer's report | D-004, D-005, D-006; ED-006; plan Design | cross-feature (every phase's evidence), an artifact format lint reads, choices the owner made among real alternatives (the pipeline mode) | new | docs/adr/0014-command-output-is-captured-not-retold.md |

**ADR index**: updated (0014 — first written as 0013; renumbered when the branch was synced with the base, where feature 004-owner-waivers had taken 0013) · **AGENTS.md**: no change needed — the scripts line of the codebase tour was patched with the change
**Seam findings**: none — the one planned probe was withdrawn with the pipeline mode
**Changelog**: written with the change (`[Unreleased]`, "evidence capture")
