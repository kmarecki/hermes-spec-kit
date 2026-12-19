# Final Review: Loop report

> Merge-readiness review — phase 5.5, mandatory before close. One `## Round N` per run,
> appended, never edited. The close reads the LATEST round's Verdict and Reviewed-commit; a
> code commit after that sha makes the round stale. **Exceptions only**: the full AC → test
> matrix is in acceptance.md, the FR → task map in tasks.md — do not repeat them here.

## Round 2 — 2026-12-19 — self-review by claude (fresh context: yes) · model: claude-fable-5-2

**Verdict**: READY-WITH-FOLLOWUPS
**Reviewed-commit**: deca818
**Base**: origin/initial-design @ f56dbf3
**Counts**: CRITICAL 0 · HIGH 0 · MEDIUM 2 · checklist failures 0 · awaiting owner 0

Delta round: `8193ca7..deca818` (the fix batch BF-001 … BF-005; `8bf26a9` is round 1's specs-only commit). Round 2 of `review_max_rounds: 2`; no CRITICAL or HIGH is open, so the cap asks for no decision.

### 1. Spec conformance (delta)

Coverage: FR 9/9 ✅ · SC 3/3 ✅ (SC-001 re-run at deca818: 002 reads 13 commits, `e7a8942`, 60 files, 24 / 816 / 1 and 36 / 783 / 106) · acceptance: pending — one round after this review (`acceptance_run: after-review`).
Frozen tests (`test_freeze: diff`): `test_units.py` and `test_workflow.py` changed since RED; the diff `8193ca7..deca818` was read whole. Removed: one check, "AC-001 totals across the listed features" — its two assertions (4 features, 4 design commits) are kept inside the three checks that replace it, which also assert every other total. Changed fixture: the squash subject of `f3` now names the feature and `f5` gets one later commit; no existing expectation was edited. Added: 8 unit and 9 workflow checks. No change weakens a criterion.

| ID | Requirement (short) | Verdict | Code / evidence | Why |
|----|---------------------|---------|-----------------|-----|
| FR-002 · Edge: reopened feature | rounds that reviewed code, every cycle | ✅ (was ↔) | `speckit/loop.py:243` → `speckit/review.py:163`, `182` | Q1 fixed |
| AC-001 | totals across the closed features | ✅ (was ⚠️) | `test_workflow.py:1796`–`1804` | Q3 fixed |
| Edge: rebase merge · shallow clone | the source says so | ⚠️ partial | `speckit/loop.py:166`, `235` | Q5 — deferred by the owner (D-009) |

### 2. Rules (delta)

| Rule (source §) | Verdict | Evidence (`path:line`) |
|-----------------|---------|------------------------|
| P1 downward imports | ✅ | `loop.py:7` imports `review`; `review.py` gained a parameter and no import; layering checks pass |
| P2 no rule in `server.py` | ✅ | `server.py` untouched by the delta |
| P5 documents | ✅ for Q2 | `user-guide.md:1117` (22 rows = the 22 tools the server registers), `AGENTS.md:377`; one stated figure is off — Q7 |
| FR-007 read-only | ✅ | `_close_line` adds `for-each-ref`, `log`, `diff --name-status` only (`loop.py:102`–`103`, `154`, `161`) |

### 3. Findings

| ID | Severity | Category | `path:line` | Finding | Fix | Task | Fix commit | Verified by |
|----|----------|----------|-------------|---------|-----|------|------------|-------------|
| Q1 | HIGH | data | `spec-kit-mcp-server/speckit/loop.py:243` | fixed: the report counts every round whose Reviewed-commit differs from the one before (`every_cycle=True`); round 1's five sequences read 3, 3, 3, 2, 4. The cap's counter is unchanged: 3,000 random features, 0 differences against 8193ca7 in `_code_rounds(fd)` and `_final_review(fd)`; its one other caller is `review.py:208` | — | BF-001 | deca818 | self-review (reproduction) · ci:50418817991 |
| Q2 | HIGH | API (P5) | `user-guide.md:1117`, `AGENTS.md:377` | fixed: the tool's row and the module line are there and say what the code does | — | BF-002 | deca818 | self-review (read) · ci:50418817991 (the commit; the documents are read, not tested) |
| Q3 | MEDIUM | tests | `spec-kit-mcp-server/test_workflow.py:1792`–`1857`, `test_units.py:1180`–`1211` | fixed as asked (full totals, a squash subject naming the feature, a reopened fixture): of round 1's 14 surviving mutations 8 are now caught; 6 survive (code-fence strip, `_close_line` on every ref, `--no-renames`, the "direct commit" label, the dedup, "branch gone" against "no commits found"), and of 7 new mutations on the fix 6 are caught, the dedup in `_close_line` survives. What survives guards labels and rare inputs, not a figure of SC-001 or an AC | — | BF-003 | deca818 | self-review (36 mutations) · ci:50418817991 |
| Q4 | MEDIUM | data | `spec-kit-mcp-server/speckit/loop.py:31`–`32` | documented, behaviour unchanged (D-009): the limit is in the report's own `rules` text, in `user-guide.md:1117` and in the spec's edge cases; `_landings` without the new argument is as before (SC-001 figures identical) | — | BF-005 | deca818 | self-review (read) · ci:50418817991 (the commit; the documents are read, not tested) |
| Q5 | MEDIUM | errors | `spec-kit-mcp-server/speckit/loop.py:166`, `235` | open — fast-forward / rebase and shallow histories still give sourced figures without a warning | as round 1 | follow-up (D-009: "q5 not") | | |
| Q6 | MEDIUM | data | `spec-kit-mcp-server/speckit/loop.py:102`–`104` | fixed: a reopen's line in a squash project reads `fix 1` (was `implement 1 · fix 1`), a third close too; the report reads 6 for 6. Attacked: first close on the base or on a branch, merge-commit reopen, no base, never landed — the line is unchanged there. Side effects, none in a supported history: with commits straight on the base or a fast-forward landing the first cycle's close commit leaves a reopen's line; with no base ref, or a remote base behind the local one, the squash commit is still counted | — | BF-004 | deca818 | self-review (reproduction) · ci:50418817991 |
| Q7 | MEDIUM | API | `AGENTS.md:70`, `README.md:59`, `README.md:170`, `CHANGELOG.md:12` | new, outside the delta: the server registers 22 tools, these four lines say 21. The base registered 21 and said 20; the feature raised the figure by one and kept the difference. Nothing reads the figure | write 22 | follow-up — the owner's choice | | |

The fix adds no behaviour beyond its findings: one keyword argument in `review.py`, one in `_landings`, three lines in `_close_line`.

### 4. Devil's advocate *(inline; scenarios and output in `evidence/final-break-attempts.txt`, round 2)*

| # | Objection | Answer | Outcome |
|---|-----------|--------|---------|
| O9 | The new argument changes the review cap for some round sequence | 3,000 random sequences, with archives and close documents: identical to 8193ca7 | rebutted (evidence) |
| O10 | `closing_only` drops a commit a first close must count | first close on the base, on a branch, after a squash without a close document: unchanged | rebutted (evidence) |
| O11 | The line now loses the first close commit in a project that commits to the base or fast-forwards | true (6 → 5, 5 → 4); the spec does not support those histories and the report reads git there, never the line | deferred — no finding |
| O12 | "Would the new tests pass if the fix were undone?" | no — undoing Q1 fails 4 checks, undoing Q6 fails 1 | rebutted (evidence) |

### 5. Merge checklist (delta)

| # | Item | Result | Evidence |
|---|------|--------|----------|
| G1, G5, G6, G7, G8 | 0 behind, no secrets, markers, TODOs, unplanned files | ✅ | output:evidence/final-diff-scan.txt (17 files, 0 errors, 0 warnings) |
| G3 | three suites: 360 + 434 + 362 checks, 0 failed · `ci:50418817991` success on deca818 | ✅ | output:evidence/final-test.txt · output:evidence/final-ci.txt |
| G10, G11, G12, G14 | no new tool, key, dependency or installer change in the delta; the commit message follows the conventions | ✅ | `git show --stat deca818` |
| G15 | PR description | pending — draft PR #15, before it is marked ready | non-blocking |
| P5 | `user-guide.md` and `AGENTS.md` updated | ✅ (Q7 non-blocking) | §2 |

### 6. Outcome

- `BF-###` tasks: none new. BF-001 … BF-005 verified above.
- Follow-ups (MEDIUM): Q5 — deferred by the owner (D-009). Q7 — awaits the owner's choice: defer (default) / fix now (a documentation commit; it does not make this round stale) / drop.
- Assumptions confirmed by the owner, as `decisions.md` records them: D-004 and D-007 — `confirmed 2026-12-19 — user: "yes confirm"`. Nothing awaits the owner for the verdict.
- Next: the acceptance round (`acceptance_run: after-review`), then the close.
- Not verified: the frozen text before `65d5cf9` (as in round 1); a real squash-merging host; the owner's words themselves — read from `decisions.md`, not heard.
