# Final Review: Owner waivers for lint rules

> Merge-readiness review — phase 5.5. One `## Round N` per run, appended, never edited. Process level P1.

## Round 3 — 2026-12-20 — self-review by claude (fresh context: yes) · model: claude-opus-5-5

**Verdict**: READY
**Reviewed-commit**: 2b6423f
**Base**: origin/initial-design @ a8685714f96c
**Cap-decision**: Krzysztof Marecki — "Fix now"
**Counts**: CRITICAL 0 · HIGH 0 · MEDIUM 0 open (Q4 fixed) · checklist failures 0 · awaiting owner 0

Delta: eb33c03 (Round 2), f9bf5c7 (owner answer D-012 user: "Fix now", BF-004), 2b6423f (fix: 2 rows in test_waivers' integrity table, `test_units.py:548-549`); lane `toolkit`. Past `review_max_rounds: 2` by D-012.
**§1 Spec** — FR-001..FR-003 unchanged ✅ · acceptance: pending — one round after this review · test_freeze: diff — the delta to test_units.py is two added rows in the BF-001 integrity table; no AC-001/AC-002 check removed or loosened, test_workflow.py untouched · unplanned behaviour: none — the fix is tests only, nothing beyond Q4.
**§2 Rules** — P1–P5 unchanged by the delta ✅ (no source file touched).

| ID | Severity | Category | `path:line` | Finding | Fix | Task | Fix commit | Verified by |
|----|----------|----------|-------------|---------|-----|------|------------|-------------|
| Q4 | MEDIUM | tests | `lint.py:252`, `lint.py:370` | (Round 2) the T-ids and AC-ids `waivable: False` stamps untested — both now in the integrity table; removing either fails test_units (the finding comes back 'warning', waived), as bf4-red.txt says; all 7 stamps in lint.py (50, 248, 252, 255, 370, 394, 652) now each kill a check (scratch copy, baseline 0 failing) | as Round 2 | BF-004 | 2b6423f | self-review (fresh context: yes) · output:evidence/final-test.txt |

**§4 Devil's advocate** (inline, delta): O14 only kind `T` is exercised, not `BF` → one stamp at `lint.py:252` serves both kinds in the same loop; splitting it would be new code — rebutted · O15 could the new rows pass vacuously (fixture fails to raise the finding)? → `hit and …` refuses an empty hit, and the mutation turns each row red — rebutted · O16 the duplicate-ids stamp (`lint.py:255`) → already killed by "AC-001 duplicate ids are not waivable" — rebutted · O17 argue NOT READY: CI does not run test_units.py, so these guard tests stay local → the pipeline's scope was the same before this branch (merge-checklist note), not this delta; the local run is the oracle — accepted as known, not a finding.
**§5 Checklist** (lane `toolkit`) — G1 ✅ behind 0, no conflict (final-diff-scan.txt; the private-key hit is the Round 1 fixture `test_workflow.py:1905`, untouched) · G3 ✅ local 392 + 442 + 362 passed, 0 failed (final-test.txt) · ci:50562528093/test ✅ success on 2b6423f, PR #17 (final-ci.txt) · G8 ✅ none unplanned · other items unchanged since Round 2. Oracle: "All unit tests passed!" · "All tests passed!" · "All checks passed!" (exit 0 each) · the PR check "test" SUCCESS.
**§6 Outcome** — BF tasks: none new · Follow-up: none · Awaiting the owner: none · next: the acceptance round (`acceptance_run: after-review`), then the close; PR #17 marked ready after the close.
