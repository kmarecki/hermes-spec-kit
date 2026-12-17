# Final Review: Blocked tasks, scoped questions and a stop rule

> Merge-readiness review — phase 5.5, mandatory before close. One `## Round N` per run, appended, never edited. Process level P2: ≤ 80 lines per round, exceptions only.

## Round 4 — 2026-12-15 — self-review by claude (fresh context: yes) · model: claude-fable-5-2

**Verdict**: READY-WITH-FOLLOWUPS
**Reviewed-commit**: 6470fd4
**Cap-decision**: Krzysztof Marecki — "One more fix round"
**Base**: origin/initial-design @ 97c2dac
**Counts**: CRITICAL 0 · HIGH 0 · MEDIUM 0 · checklist failures 0 · awaiting owner 0

Owner round, specs only: `git diff 6470fd4..HEAD -- . ':(exclude)specs'` is empty (HEAD 7e81579), so no new code is reviewed and Rounds 1 – 3 stand. Still the third code round of `review_max_rounds: 2`; the cap decision is the ruling D-009.

- **The owner's answer**, asked about the five assumptions as one list: user: "Confirm all five". Read in decisions.md: the Confirm-at cells of D-002, D-004, D-005, D-007 and D-008 now read `confirmed 2026-12-15 — user: "Confirm all five"`; the server derives no assumption still waiting.
- **Evidence for the reviewed commit**: ci:48915092775 (headSha 6470fd4, success) — recorded in `evidence/final-ci.txt`; `evidence/final-test.txt` holds the suites' run (338 / 406 / 362), the counts of the reviewer's run in Round 3.
- **Follow-ups carried to the close** (deferred, the default): a check that a round is still offered when one bug is held and another is not · a bug id in lower case in an `ask` row is not held · `BF-###-green.txt` per fix task instead of a rewritten `feature-green.txt` · the silent spellings `[BLOCKEDX]` / `(BLOCKED: env)` · "Never auto-close" in the workflow screen · an open `ask` at the close gate.
- **Noted, not judged**: the same commit changed the Date cell of the ruling D-009 from `2026-12-12T02:00:00Z` to `2026-12-12T01:45:00Z`. The words of the ruling are unchanged; why the time of a past entry was edited is not recorded — the close should say, and take such times from the server's `timestamp`.

The fix rows of Rounds 2 and 3 whose Verified-by named no run, repeated with it (nothing re-judged):

| ID | Severity | Category | `path:line` | Finding | Fix | Task | Fix commit | Verified by |
|----|----------|----------|-------------|---------|-----|------|------------|-------------|
| Q4 | MEDIUM | skills | `src/references/skills/spec-kit-implement.md:150-151` | fixed (Round 2) | — | BF-004 | 618fbed | self-review by claude (fresh context): read; ci:48910529897 |
| Q5 | MEDIUM | tests | `spec-kit-mcp-server/test_units.py:406` | fixed (Round 2) | — | BF-005 | 618fbed | self-review by claude (fresh context): mutants re-run; ci:48910529897 |
| Q6 | MEDIUM | skills | `src/references/skills/spec-kit-implement.md:93` | fixed (Round 2) | — | BF-006 | 618fbed | self-review by claude (fresh context): read; ci:48910529897 |
| Q8 | MEDIUM | docs | `src/skills/spec-kit-workflow.md:32` | fixed (Round 3) | — | BF-008 | 6470fd4 | self-review by claude (fresh context): read; ci:48915092775 |

- Acceptance: pending — one round on 6470fd4 after this review (`acceptance_run: after-review`).
