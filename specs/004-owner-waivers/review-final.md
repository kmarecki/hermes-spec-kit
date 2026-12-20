# Final Review: Owner waivers for lint rules

> Merge-readiness review — phase 5.5. One `## Round N` per run, appended, never edited. Process level P1.

## Round 1 — 2026-12-20 — self-review by claude (fresh context: yes) · model: claude-opus-5-5

**Verdict**: AWAITING-OWNER
**Reviewed-commit**: 08a8a75
**Base**: origin/initial-design @ a8685714f96c
**Counts**: CRITICAL 0 · HIGH 0 · MEDIUM 3 · checklist failures 0 · awaiting owner 6

**§1 Spec** — FR 3/3 ✅ (`artifacts.py:334-380`, `lint.py:729-795`, `scan.py:267-286`, `review.py:75,93-99,377`) · SC-001 is oesgpoint's close, outside this repo · acceptance: pending — one round after this review · test_freeze: diff — both AC files drift from the RED digest; the drift is the sync merge 4259cf4 (+306 test lines from initial-design) and the RED-time content cannot be rebuilt byte-for-byte; the 16 + 9 AC check names equal feature-red.txt's, none weakened · 👤 D-005..D-008 (`Confirm at: final-review`) · unplanned behaviour: none.
**§2 Rules** — constitution P1 ✅ (new edge lint → scan, acyclic: test_package_shape) · P2 ✅ (`_rule_waivers` in `RULES`, server.py docstrings only) · P3 n/a (no phase skill changed) · P4 ✅ (test_skills parity) · P5 ✅ (README, user-guide, AGENTS.md, CHANGELOG, mcp README) · spec Security row ✅ (conflicts/secrets/forbidden in `scan.py:272`, gate untouched `review.py:401`, facts + change record list waivers).

| ID | Severity | Category | `path:line` | Finding | Fix | Task | Fix commit | Verified by |
|----|----------|----------|-------------|---------|-----|------|------------|-------------|
| Q1 | MEDIUM | tests | `test_units.py:513`, `test_units.py:523` | The guards are mostly unprotected: the `agent:` fixture has no quoted words, so it fails on the quote check and the user-source check (`artifacts.py:350`) is never exercised; only duplicate T ids are tested as non-waivable. 7 mutations survive both suites (accept `agent:` source; drop the review_rounds / acceptance_rounds / adr_numbers stamping `lint.py:792`; drop `waivable: False` on never-failed, frozen-changed, unknown rigor, BUG ids; list invalid rows in `facts.waivers`) | `agent:claude "ok"` fixture; one waived review_rounds / never-failed case; an invalid row absent from facts | owner: defer / fix now / drop | | |
| Q2 | MEDIUM | data | `artifacts.py:334` | Fails open: a subject written with any separator but ` · ` (`rule: tasks, T009`, `rule: tasks for T009`) is dropped silently, so the waiver becomes feature-wide and lint gives no warning (reproduced) | warn when text follows the rule id and no subject was parsed | owner: defer / fix now / drop | | |
| Q3 | MEDIUM | API | `scan.py:269` vs `scan.py:235` | `CHECK_IDS` lacks `check-failed`: `_rule_waivers` (`lint.py:733`) says such a waiver "lifts nothing" while `run_scan` lifts it (the gate still blocks via `_check_findings`), so the lint record is false | add `check-failed`; a test that every emitted check is in `CHECK_IDS` | owner: defer / fix now / drop | | |

Tests: AC-001/AC-002 behaviour is asserted (lint, regulated close, diff_scan over stdio, `close_feature` facts + change-record draft); RED and GREEN on file; T001 probes match the fixture rows.

**§4 Devil's advocate** (inline): O1 `agent:claude relaying user: "ok"` → invalid ✅ rebutted (probe) · O2 a `rigor` waiver lowers rigor? → only the lint line becomes a warning, `_rigor` stays regulated ✅ rebutted · O3 malformed rows (short row, `|` inside the words, another header, empty or binary file) → no crash, invalid + warning ✅ rebutted · O4 `rule: regulated_keys` lifts `test_freeze: off` and `final_review: self-check` for one feature → in the spec (D-003: everything but integrity), listed in the facts — rebutted · O5 subject typo widens the scope → accepted, Q2 · O6 "would the tests pass if the code were wrong?" → yes for 7 mutations, accepted, Q1 · O7 `check-failed` → accepted, Q3 · O8 `rule: test_author · AC-009` (no such AC) lifts the finding → by design (D-005), 👤.

**§5 Checklist** — G1 ✅ no merge-conflict, behind 0 (final-diff-scan.txt) · G3 ✅ local 376 + 442 + 362 passed, 0 failed (final-test.txt) · ci:<id> ❌ unverified: no run, the pipeline starts with the PR (final-ci.txt) 👤 · G5 ✅ the one `private-key` hit `test_workflow.py:1905` is the AC-001 fixture's PEM header line written to a temp project, no key body (read) · G6 ✅ · G7 ✅ (README.md:65 hit is the word in the docs) · G8 ✅ no unplanned file · G10 ✅ additive `rule` / `waived_by` / `facts.waivers`, CHANGELOG · G11 ✅ none · G12 n/a · G14 ✅ · G15 — at the PR · P1–P5 as §2. Oracle: "All unit tests passed!" · "All tests passed!" · "All checks passed!" (exit 0 each).

**§6 Outcome** — Bugs / BF tasks: none · Follow-ups: Q1, Q2, Q3 (the owner chooses defer / fix now / drop; fix now costs a delta round and a new acceptance round) · Awaiting the owner: D-005, D-006, D-007, D-008 confirmed or reversed; the CI run on the PR (ci:<id>) cited in the next round · then a specs-only Round 2 turns this into READY / READY-WITH-FOLLOWUPS.

## Round 2 — 2026-12-20 — self-review by claude (fresh context: yes) · model: claude-opus-5-5

**Verdict**: READY-WITH-FOLLOWUPS
**Reviewed-commit**: 26be362
**Base**: origin/initial-design @ a8685714f96c
**Counts**: CRITICAL 0 · HIGH 0 · MEDIUM 1 · checklist failures 0 · awaiting owner 0 (Q4's defer / fix now / drop is the owner's; defer is the default)

Delta: a7fc356 (Round 1), ec563a9 (owner answers, BF-001..BF-003), 26be362 (fix batch: `artifacts.py:351`, `scan.py:270`, `test_units.py:540-571`, `rigor.md:114`); lane `toolkit`. Owner round (Round 1's 👤): D-005 user: "D-005 subject rule" · D-006 user: "D-006 warning only" · D-007 user: "D-007 every rigor" · D-008 user: "D-008 function names" — all four confirmed · D-009 user: "Fix all three now (Recommended)" · D-010 user: "Not yet", reversed by D-011 user: "push and open PR" (draft PR #17).
**§1 Spec** — FR-001..FR-003 unchanged ✅ · acceptance: pending — one round after this review · test_freeze: diff — the delta to the AC files is additive (test_units.py: `re` import + 33 lines after the AC-001 checks; test_workflow.py untouched), no AC-001/AC-002 check removed or loosened · BF-002 is stricter than Q2 asked (text after a valid subject also voids the row) — fail-closed, documented at `rigor.md:114`, see O9 · unplanned behaviour: none.
**§2 Rules** — P1–P5 unchanged by the delta ✅ (test_package_shape, test_skills parity pass) · D-005..D-008 now rulings.

| ID | Severity | Category | `path:line` | Finding | Fix | Task | Fix commit | Verified by |
|----|----------|----------|-------------|---------|-----|------|------------|-------------|
| Q1 | MEDIUM | tests | `test_units.py:540-559` | (Round 1) guards unprotected — all 7 mutations now fail test_units (agent source, whole-rule stamp, BUG ids, never-failed, frozen, rigor, facts.waivers; re-run in a scratch copy) | as Round 1 | BF-001 | 26be362 | self-review (fresh context: yes) · output:evidence/final-test.txt |
| Q2 | MEDIUM | data | `artifacts.py:351` | (Round 1) subject fails open — text after `rule: <id>[ · <subject>]` makes the row invalid + lint warns; dropping the check fails 3 checks | as Round 1 | BF-002 | 26be362 | self-review (fresh context: yes) · output:evidence/final-test.txt |
| Q3 | MEDIUM | API | `scan.py:270` | (Round 1) `check-failed` missing — added; the AST test of every emitted check id fails when it is removed | as Round 1 | BF-003 | 26be362 | self-review (fresh context: yes) · output:evidence/final-test.txt |
| Q4 | MEDIUM | tests | `lint.py:252`, `lint.py:370` | Two `waivable: False` stamps are still untested: dropping it on "T ids not ascending" (`tasks`) or "AC ids not ascending" (`acceptance_criteria`) passes both suites (mutation, scratch copy) — a waiver could then lift an id-order error FR-001 says MUST NOT be waivable; the code is right today | add both to test_waivers' integrity table | follow-up (owner: defer / fix now / drop) | | |

**§4 Devil's advocate** (inline, delta): O9 a justification after the subject (`rule: test_author · AC-001 — because…`) now voids a waiver that worked before → rebutted: fails closed, lint names the row and why, the template keeps the why in Question; a stricter parse, not a new branch or setting · O10 the template's optional subject left as `rule: tasks ·` → invalid + warning, fails closed — rebutted (`artifacts.py:351`) · O11 "would the tests pass if the code were wrong?" → 12 mutations, 10 killed (incl. `NOT_WAIVABLE` in run_scan, by test_workflow), 2 survive → accepted, Q4 · O12 the BF-003 test reads only literal ids → every `"check"` in scan.py is a literal or a `_SCAN_LINE_PATTERNS` name (`scan.py:202`), both read — rebutted · O13 argue NOT READY: Q4 lets a guard regress unseen → the guards are correct at 26be362 and FR-001 holds; a test gap is MEDIUM, as Round 1 rated Q1.
**§5 Checklist** (lane `toolkit`) — G1 ✅ behind 0, no conflict (final-diff-scan.txt) · G3 ✅ local 390 + 442 + 362 passed, 0 failed (final-test.txt) · ci:50561891605/test ✅ success on 26be362, PR #17 (final-ci.txt) · G5 ✅ only the Round 1 fixture `test_workflow.py:1905`, untouched by the delta · G8 ✅ none unplanned · other items unchanged since Round 1. Oracle: "All unit tests passed!" · "All tests passed!" · "All checks passed!" (exit 0 each) · the PR check "test" SUCCESS.
**§6 Outcome** — BF tasks: none new · Follow-up: Q4 (defer by default; fix now = a code round past `review_max_rounds: 2`, which needs a **Cap-decision**, plus the acceptance round) · Awaiting the owner: none · next: the acceptance round (`acceptance_run: after-review`), then the close; PR #17 marked ready after the close.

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
