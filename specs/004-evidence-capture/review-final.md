# Final Review: Evidence capture

> Merge-readiness review — phase 5.5, mandatory before close. One `## Round N` per run,
> appended, never edited. The close reads the LATEST round's Verdict and Reviewed-commit; a
> code commit after that sha makes the round stale. **Exceptions only**: the full AC → test
> matrix is in acceptance.md, the FR → task map in tasks.md — do not repeat them here.
> The round is the only copy of the reviewer's report: no report or notes file beside it; a round's
> evidence files hold command output only (captured — `spec-kit/references/evidence.md`).

## Round 1 — 2026-12-20 — self-review by claude (fresh context: yes) · model: claude-opus-5-5

**Verdict**: NOT READY
**Reviewed-commit**: 6d284bf
**Base**: origin/initial-design @ a868571
**Counts**: CRITICAL 0 · HIGH 2 · MEDIUM 3 · checklist failures 0 · awaiting owner 2

### 1. Spec conformance

Coverage: FR 8/11 ✅ (FR-006 withdrawn, D-004) · SC 2/3 ✅ (SC-001 counted at the close) · edge cases 9/10 ✅ · acceptance: pending — one round after this review. Frozen tests: `frozen_changed` and `changed_since_red` empty; the AC checks are the 39 of `feature-red.txt` plus 4 that passed there by design (old-form file, old hand-written RED, scripts paths, no report file) — no criterion weakened.

| ID | Requirement (short) | Verdict | Code / evidence | Why |
|----|---------------------|---------|-----------------|-----|
| FR-003 | within the limit, says how many lines left out | ⚠️ partial | `spec-kit-capture.sh:85-89`, `:93` | Q1, Q4 |
| FR-005 | commit line says the tree had changes | ⚠️ partial | `spec-kit-capture.sh:43` | Q2 |
| FR-011 | header words never count | ⚠️ unproven | `test_workflow.py:2020-2029` | Q3 — the code is right, no test fails if it is wrong |
| Edge: colour codes / CR → plain text | | ⚠️ partial | `spec-kit-capture.sh:93` | Q4 (no python3) |

Plan vs code: "a temporary file in the same folder, moved over the stub" (plan § Design, T009) is `mktemp` in `$TMPDIR` + `cat > "$out"` (`:30`, `:95`) — Q5. Unplanned behaviour: none.

### 2. Constitution, project rules, Security & Privacy

| Rule (source §) | Verdict | Evidence (`path:line`) |
|-----------------|---------|------------------------|
| Integration tests cover critical paths; docs with every change (constitution) | ✅ | `test_workflow.py:1898-2029`; CHANGELOG, AGENTS.md:356, user-guide.md:713-716 (design docs patched at close, plan § Documents) |
| P1 layering · P2 registries | ✅ — no new import, module or rule: a branch inside `_rule_tasks` | `lint.py:85-93`, `:254-262`; `review.py:316-321` |
| P3 one-screen ≤ 60, changed with references · P4 parity | ✅ | review 51 lines, test.md; `test_claude_edition_parity` in final-test.txt |
| P5 README / user-guide / AGENTS / CHANGELOG | ✅ | README lists no scripts |
| Epic: server runs no command · point at the rule · one line per step · floor stays · no comment rule | ✅ | the script is the agent's; form once in `evidence.md:21-36`; `rigor.md`, `compliance.md`, merge-checklist template point at it; lint only stricter |
| EAC-009 · EAC-011 · EAC-022 | ✅ (EAC-009 subject to Q1, Q2) | final-test.txt AC-001…AC-008 |
| S&P: name / feature id → path | ✅ | `spec-kit-capture.sh:8-10` refuses `/`, `.`, `..`, `-*`, empty |
| S&P: secrets not filtered, diff scan reads evidence | ✅ as specified | final-diff-scan.txt |

### 3. Findings (code quality, best practice, tests)

| ID | Severity | Category | `path:line` | Finding | Fix | Task | Fix commit | Verified by |
|----|----------|----------|-------------|---------|-----|------|------------|-------------|
| Q1 | HIGH | data | `src/scripts/spec-kit-capture.sh:85-89` | The further cut pops from the middle of `out` — the `[… N lines left out …]` markers and the kept failing lines included — then counts only the pops. 3000 lines of 200 chars with `FAILED tests/test_x.py::test_y` at 1500: the file says `[… 46 more lines left out …]` (2924 were) and keeps no failing line | cut what the markers do not stand for (narrow the width, shorten head / tail) and recount; a test with ≥ 200-char lines | BF-001 | | |
| Q2 | HIGH | data | `src/scripts/spec-kit-capture.sh:43` | Pathspec `.` counts only paths under the root; with `specs/` in a monorepo package (a spec edge case) a change elsewhere in the same tree reads clean: `pkg/specs/f`, `M other/a` → `commit: 6a8c213`, no count | top-level pathspec (`:/`) excluding the feature folder; a test | BF-002 | | |
| Q3 | MEDIUM | tests | `spec-kit-mcp-server/test_workflow.py:2020-2029` | Each branch of `lint.py:257-260` can be broken alone and the suite stays green (scratch copy, 0 failures each): judging the header (`raw` for `output` — pre-implement HIGH #2 back), no PASS branch, no could-not-run branch. Missing: a `RESULT: FAIL` run with no failing test but `Error` words in its header; a PASS run whose output matches the pattern | the two cases | follow-up? | | |
| Q4 | MEDIUM | errors | `src/scripts/spec-kit-capture.sh:56`, `:93`, `:95-96` | No python3 → `tail -c 16000`: starts mid-line, no count, colour codes kept. A python3 that fails (macOS shim without CLT) → the file keeps the interrupted stub while the script prints `RESULT: PASS — …` and exits 0 | head + tail + count in the fallback; print what the file holds | follow-up? | | |
| Q5 | MEDIUM | data | `src/scripts/spec-kit-capture.sh:30`, `:95` | T009 is `[X]` for "the atomic move", but the file is truncated and rewritten in place from `$TMPDIR`; a kill inside that copy can leave a partial file (window: the copy only — unconfirmed) | `mktemp` in `$dir`, `mv` | follow-up? | | |

Tests: AC-001…AC-008 assert behaviour through files and the server's tools; mutations of the stub (M9), the `specs/<feature>` exclusion (M7) and the middle-line keep (M8) each fail the suite. RED by hand before the script existed; GREEN captured.

### 4. Devil's advocate

| # | Objection (concrete input / scenario that breaks it) | Author's answer | Outcome |
|---|------------------------------------------------------|-----------------|---------|
| O1 | `'`, `$HOME`, `\`, a newline inside the command | written verbatim; a multi-line `$ …` is parsed by `_CAPTURED_RE` (re.S) | rebutted (run) |
| O2 | `cd /; exit 5`; stderr only; no trailing newline; 3 KB of `/dev/urandom`; a 5 MB single line | file under the root, FAIL exit 5; kept; newline added; replacement chars; line cut at 400 + `…` | rebutted (run) |
| O3 | 3000 lines of 200 chars over the budget | wrong count, failing line lost | accepted → BF-001 (Q1) |
| O4 | monorepo package, change outside it · detached HEAD · `git worktree` | false clean · sha given · root found | Q2 → BF-002 · rebutted |
| O5 | PATH without python3 · a failing python3 | FR-003 lost · stdout PASS vs file FAIL | accepted → Q4 |
| O6 | background child, `sleep 2`, 5 concurrent captures to one name, SIGTERM mid-run | returns at once (late output lost — the command's) · `took: 2s` · last writer, whole file · stub kept, temp files removed | rebutted (run) |
| O7 | name with spaces / `ż`; `x` vs `x.txt`; symlinked feature folder | written; `.txt` once; symlink → evidence counted as uncommitted (noise, never a false clean; symlinks not in the spec) | rebutted · deferred |
| O8 | lint: header words in a FAIL run, `cd nowhere && pytest`, hand-written `RESULT: FAIL\n$ …` with / without an exit line, PASS run printing `TypeError` | all judged right (direct `lint_artifacts`) | rebutted for the code; test strength → Q3 |
| O9 | kill during the final copy | not atomic, plan says it is | Q5 |
| O10 | `review.py:316` hint for a phase check is no runnable line (`<the phase's name>-check-x.txt (e.g. …)`, a `'` in the command) | a message; the agent builds the call from `evidence.md` | rebutted (nitpick) |
| O11 | SC-002: closed 001–003 at base vs head | same status, gate, lint counts; 003's warning now also lists `test_skills.py` (004 edits that suite) | rebutted |
| O12 | the opposite verdict: Q1, Q2 are rare → READY-WITH-FOLLOWUPS | both are an FR MUST with a demonstrated false record, one in a topology the spec names; ED-002: a confirmed defect is fixed before merge | rejected |

### 5. Merge checklist

| # | Item | Result | Evidence |
|---|------|--------|----------|
| G1 | Merges cleanly | ✅ behind 0, no conflict | output:evidence/final-diff-scan.txt |
| G3 | Full tests · `ci:50554967394` | ✅ three suites, exit 0, 6d284bf; CI test job success on 6d284bf | output:evidence/final-test.txt · evidence/final-ci.txt |
| G4 | Lint / format | n/a — no linter configured | — |
| G5 · G7 · G8 | secrets · TODO · unplanned files | ✅ none | output:evidence/final-diff-scan.txt |
| G6 | focused tests | ✅ — the scan's one error is prose `cut to fit (` at user-guide.md:716 matching `\bfit\s*\(` (`scan.py:22`), not a test | output:evidence/final-diff-scan.txt |
| G10 · G11 · G12 · G14 | format change documented · no dependency · installers copy `src/scripts/` unchanged (`install.sh:113`, `install-claude.sh:230`) · commit messages | ✅ | CHANGELOG `[Unreleased]`; git log |
| P1–P5 | | ✅ | §2 |

### 6. Outcome

- `BF-###` tasks: BF-001 (Q1), BF-002 (Q2) — one fix batch, then the delta round (round 1 of `review_max_rounds: 2`). Follow-ups Q3, Q4, Q5: the owner chooses defer / fix now / drop — "fix now" rides the same batch and the same delta round.
- Awaiting the owner: D-005 (Confirm at: final-review) — the code agrees: lint's failing-run check (`lint.py:254-262`) is the only reader of the header; the gate, the checks (`review.py`) and `acceptance_status` read line 1. Not confirmed by the owner yet.
- PR description: what / why per spec; verified by final-test.txt, ci:50554967394; risks Q1–Q5; rollback = revert, no state; strongest objections O3, O4, O12.
