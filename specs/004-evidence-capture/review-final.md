# Final Review: Evidence capture

> Merge-readiness review — phase 5.5, mandatory before close. One `## Round N` per run,
> appended, never edited. The close reads the LATEST round's Verdict and Reviewed-commit; a
> code commit after that sha makes the round stale. **Exceptions only**: the full AC → test
> matrix is in acceptance.md, the FR → task map in tasks.md — do not repeat them here.
> The round is the only copy of the reviewer's report: no report or notes file beside it; a round's
> evidence files hold command output only (captured — `spec-kit/references/evidence.md`).

## Round 2 — 2026-12-20 — self-review by claude (fresh context: yes) · model: claude-opus-5-5

**Verdict**: READY-WITH-FOLLOWUPS
**Reviewed-commit**: 1459cdb
**Base**: origin/initial-design @ a868571
**Counts**: CRITICAL 0 · HIGH 0 · MEDIUM 2 · checklist failures 0 · awaiting owner 0 (the follow-up choice for Q6, Q7 is asked in §6)

Delta: `6d284bf..1459cdb` — `spec-kit-capture.sh` (BF-001, 002, 004, 005), `test_workflow.py` (`test_evidence_capture_round1`, BF-003), one line of `user-guide.md`; `fc7f967` is specs only. Lane: toolkit.

### 1. Spec conformance (delta)

Round 1's ⚠️ rows FR-003, FR-005, FR-011 and the colour-code edge are ✅ on the python3 path (Q1–Q4 below); FR-003 keeps a gap on the no-python3 path (Q6). Plan vs code: the final file now replaces the stub by `mv` from `evidence/.<name>.part` (`:30-32`, `:115-116`) — the plan's atomic move, with a fixed temporary name (Q7). D-005 confirmed by the owner — Round 1's awaiting item is closed. acceptance: pending — one round after this review (`acceptance_run: after-review`).
`test_freeze: diff` — `git diff 6d284bf..HEAD -- test_workflow.py`: 63 added lines (one new function) and its name added to `main()`'s list; no existing check removed, loosened or re-pointed — no criterion weakened (lint's "AC tests changed since RED" warning is answered here).

### 3. Findings

| ID | Severity | Category | `path:line` | Finding | Fix | Task | Fix commit | Verified by |
|----|----------|----------|-------------|---------|-----|------|------------|-------------|
| Q1 | HIGH | data | `src/scripts/spec-kit-capture.sh:82-106` | (Round 1) the further cut lost markers and failing lines | fixed: failure lines first (≤ half the budget), then head / tail shrunk by ¾ until it fits, gaps counted by `render` | BF-001 | 1459cdb | ci:50561422900 · self-review by claude (reproduced) |
| Q2 | HIGH | data | `src/scripts/spec-kit-capture.sh:44` | (Round 1) pathspec `.` missed changes outside a monorepo package | fixed: `':/'` minus `specs/<feature>` | BF-002 | 1459cdb | ci:50561422900 · self-review by claude (reproduced) |
| Q3 | MEDIUM | tests | `spec-kit-mcp-server/test_workflow.py:2063-2068` | (Round 1) lint's three branches not pinned | fixed: header-words, PASS and could-not-run cases | BF-003 | 1459cdb | ci:50561422900 · self-review by claude (mutation) |
| Q4 | MEDIUM | errors | `src/scripts/spec-kit-capture.sh:56-66`, `:67-113` | (Round 1) no / failing python3 | fixed: a failing python3 falls back; the fallback cuts at lines, counts, strips colour; the printed line matches the file | BF-004 | 1459cdb | ci:50561422900 · self-review by claude (reproduced) |
| Q5 | MEDIUM | data | `src/scripts/spec-kit-capture.sh:30-32`, `:115-116` | (Round 1) final write in place | fixed for one run: header + body into `.part`, `mv -f` over the stub | BF-005 | 1459cdb | ci:50561422900 · self-review by claude (reproduced) |
| Q6 | MEDIUM | data | `src/scripts/spec-kit-capture.sh:58-64` | New with the fix of Q4: the shell fallback does not keep the size limit — ≤ 120 lines are kept whole at 400 bytes each, so 120 lines of 5,000 chars → a 48 KB file (lint's 20 KB rule: warning, regulated error), cut without a mark; 3,000 lines of 300 chars → 19 KB body. Also: `[ -\/]` in the `sed` bracket is the range 0x20–0x5C, so `ESC[2KDownloading` → `wnloading` (a `FAILED` after such a code can vanish); invalid UTF-8 kept; the count is one short when the output has no final newline (3,000 lines → 120 kept + 2,879) | budget-bound fallback (`cut -c` narrower / fewer lines until ≤ 16,000 bytes), `[ -/]`, count from `wc -l` + a missing final newline | follow-up? | | |
| Q7 | MEDIUM | concurrency | `src/scripts/spec-kit-capture.sh:30-32`, `:115-116` | New with the fix of Q5: every run of one name shares `evidence/.<name>.part` and the start `rm -f`s it. 3 concurrent captures to one name, 30 trials: 15 whole files, 13 mixed (one run's header over another's output — `RESULT: PASS` of the run that exited 0 above the output of the run that exited 1), 1 headerless, 2 header-only, and runs print `could not be written`. The round-1 script (in-place copy from `$TMPDIR`): 30/30 whole (O6 rebutted then). Concurrent captures to one name are not a spec scenario | `mktemp "$dir/.$name.XXXXXX"` and clear the run's own leftovers | follow-up? | | |

Mutations (scratch copy of the tracked tree, `test_workflow.py`): lint judging the header (`raw` for `output`) → ✗ "words in its header … do not make it a failing run"; no PASS branch → ✗ "…whose command passed…"; no could-not-run branch → ✗ "…could not run…"; unmutated copy exit 0. `fix-r1-red.txt`: the Q1, Q2, Q4, Q5 checks fail on the round-1 script; the Q3 checks pass there by design (the code was right) and are proven by the mutations.

### 4. Devil's advocate (delta)

| # | Objection (concrete input / scenario that breaks it) | Author's answer | Outcome |
|---|------------------------------------------------------|-----------------|---------|
| O13 | Q1 loop: 200 / 250 / 400 / 2,000-char lines with `FAILED` at 1,500; 1,000 failing lines of 200 chars; 30,000 short lines a third failing; `FAILED` at the very first and last line; 5,000 lines of 1,000 emoji (4 bytes each); a 5 MB single line, with and without a newline; 2,000,000 lines; 300,000 failing lines | every file ≤ 14.9 KB body, kept + left-out = total in all, the middle / first / last failing line kept, no index rendered twice (a set); the loop ends at head = tail = 1, where failures ≤ 8 KB + two lines of ≤ 1.6 KB cannot exceed 16 KB; 2 M lines in 3.6 s | rebutted (run) |
| O14 | Q2: monorepo with a space in the package path, change in `other/`, untracked `other/new file`, another feature's folder, the feature's own folder; called from `specs/f`; top-level `specs/` with `src/` changed from `src/`; a `git worktree`; detached HEAD | `+ 1` / `+ 2 uncommitted paths` where due, clean when only the feature's folder changed, sha given detached | rebutted (run) |
| O15 | Q4: PATH of symlinked tools without python3; python3 exiting 1; a python3 that hangs | fallback written, printed line = file; a hanging python3 hangs the script with the stub in place — as a hanging command does (no timeout is specified) | rebutted · fallback size → Q6 |
| O16 | Q5: SIGTERM / SIGKILL during the run and during a 3 s `mv`; a leftover `.part`; SIGINT | TERM: stub, no stray file in `evidence/` or `$TMPDIR`; KILL: stub, a `.part` in `evidence/` only inside the final-write window (the next run removes it); the orphaned `mv` still lands the whole file; a reader sees the stub or the whole file | rebutted (run) · one name in parallel → Q7 |
| O17 | Round 1's rebutted O1, O2, O6, O7 rerun on 1459cdb: quoting (`'`, `"`, `$HOME`, `\`, newline), stderr only, no final newline, 3 KB urandom, background child, `cd /; exit 5` from `specs/f`, name with spaces / `ż`, `x.txt`, `..`, `../x`, several words after `--` | all as in Round 1 (valid UTF-8, newline added, refusals exit 2) | rebutted (run) |
| O18 | `user-guide.md:716` reworded ("cut to fit — see …") only to quiet the scan's `\bfit\s*\(` | the sentence says the same; docs only; the scan's prose match is the scan's, not this feature's | rebutted |

### 5. Merge checklist (delta)

| # | Item | Result | Evidence |
|---|------|--------|----------|
| G1 · G5–G8 | merges cleanly · secrets · focused tests · TODO · unplanned files | ✅ behind 0, errors 0, warnings 0 (Round 1's G6 prose hit gone) | output:evidence/final-diff-scan.txt |
| G3 | Full tests · `ci:50561422900` | ✅ three suites exit 0 at 1459cdb (clean tree); CI job test success on 1459cdb | output:evidence/final-test.txt · evidence/final-ci.txt |
| G4 · G10–G14 · P1–P5 | | ✅ unchanged — the delta adds no module, rule, key, dependency or skill text | Round 1 §2, §5 |
| lint | `lint_artifacts` | ✅ 0 errors; 1 warning (AC tests changed since RED — answered in §1) | — |

### 6. Outcome

- `BF-###` tasks: none — no CRITICAL / HIGH. Round 2 is the last under `review_max_rounds: 2`.
- Follow-ups Q6, Q7 (MEDIUM, both introduced by the fix batch): the owner chooses defer (default) / fix now / drop. "Fix now" is a code change past the cap: it needs a **Cap-decision** and a Round 3.
- Next: one acceptance round (`acceptance_run: after-review`), then `spec-kit-summarize`.
- PR description: what / why per spec; verified by final-test.txt, ci:50561422900; risks Q6, Q7 (no-python3 fallback, same-name concurrency); rollback = revert, no state; strongest objections O13, O16, Q7.
