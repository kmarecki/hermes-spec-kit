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
