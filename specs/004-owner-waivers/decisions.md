# Decisions and Assumptions: Owner waivers for lint rules

> Every question the workflow could not put to a human is an **assumption**, not a ruling.
> Record it here with the alternative not taken; a reviewer reads this file first. A real
> ruling quotes the user's words. Append only; close lists the assumptions still unconfirmed.

| ID | Date (UTC) | Kind | Phase | Question | Taken | Alternative not taken | Source | Confirm at |
|----|------------|------|-------|----------|-------|------------------------|--------|------------|
| D-001 | 2026-12-19T21:53:44+00:00 | ruling | Phase 1 | Size? (recommended M: server + skill docs, one additive format change) | S | M, L | user: "S" | — |
| D-002 | 2026-12-19T21:53:44+00:00 | ruling | Phase 1 | Epic? (001-leaner-loop has no row for waivers) | None — no `**Epic**:` line | a new row in 001-leaner-loop | user: "None (Recommended)" | — |
| D-003 | 2026-12-19T21:53:44+00:00 | ruling | Phase 1 | Which lint rules may a waiver lift? | Every lint error except record-integrity ones (malformed / duplicate ids, missing Verdict / Commit lines, frozen tests changed, a test that never failed, unknown rigor); the close gate's own checks stay unwaivable | an allow-list; test_author only | user: "All but integrity (Recommended)" | — |
| D-004 | 2026-12-19T21:53:44+00:00 | ruling | Phase 1 | Is diff_scan's `missed-trigger` waivable the same way? | Yes — diff_scan honours the same rows; merge conflicts, secrets and forbidden files never | lint only | user: "Yes, not secrets (Recommended)" | — |
| D-005 | 2026-12-19T21:53:44+00:00 | assumption | Phase 1 | What does a waiver without a subject cover? | Every finding of that rule in this feature; a subject (`AC-001`, `T004`, a file) narrows it to findings naming it — a finding that names no id of the subject's kind (e.g. test_author, a feature-wide header check) is covered, so `rule: test_author · AC-001` lifts it | a subject always required; a subject that must appear in the finding (would leave test_author unliftable) | agent:claude-opus-5-5 | confirmed 2026-12-20 — user: "D-005 subject rule" |
| D-006 | 2026-12-19T21:53:44+00:00 | assumption | Phase 1 | A waiver row naming an unknown or non-waivable rule, or without a quote? | Lifts nothing; lint warns about the row itself | lint error on the row | agent:claude-opus-5-5 | confirmed 2026-12-20 — user: "D-006 warning only" |
| D-007 | 2026-12-19T21:53:44+00:00 | assumption | Phase 1 | At which rigor are waivers read? | Every rigor — a lint error blocks a commit at every level, not only the regulated close | regulated only | agent:claude-opus-5-5 | confirmed 2026-12-20 — user: "D-007 every rigor" |
| D-008 | 2026-12-19T21:53:44+00:00 | assumption | Phase 1 | Where does the waiver's rule id come from? | Each lint finding gains a `rule` field (the rule's short name, e.g. `test_author`), listed in the lint output and the reference; diff_scan's existing `check` is its id | ids per message text | agent:claude-opus-5-5 | confirmed 2026-12-20 — user: "D-008 function names" |
| D-009 | 2026-12-20T00:46:09+00:00 | ruling | Phase 5 (final review round 1) | Q1, Q2, Q3 (MEDIUM): defer, fix now or drop? | Fix all three now — BF-001 to BF-003, then a delta round | defer as follow-ups; fix Q2 + Q3 only | user: "Fix all three now (Recommended)" | — |
| D-010 | 2026-12-20T00:46:09+00:00 | ruling | Phase 5 (final review round 1) | Open a draft PR now so CI runs (ci_before_pr: required)? | Not yet — no PR; the CI item stays unverified until one is opened | the draft PR now, as 003 did | user: "Not yet" | — |
| D-011 | 2026-12-20T00:54:15+00:00 | reversed | Phase 5 (final review) | D-010 — open the PR now? | D-010 reversed: draft PR #17 opened into initial-design, so CI runs on it; marked ready after the close | keep no PR | user: "push and open PR" | — |
| D-012 | 2026-12-20T01:00:15+00:00 | ruling | Phase 5 (final review round 2) | Q4 (MEDIUM): defer, fix now or drop — fix now goes past review_max_rounds: 2 | Fix now — BF-004, then a Round 3 delta review carrying this as its Cap-decision | defer as a follow-up (the default); drop | user: "Fix now" | — |

**Confirm at**: where an assumption gets its human answer — `demo` (the `[DEMO]` task: anything visible in the running slice) or `final-review` (the owner round). Blocking questions (`spec-kit/references/preflight.md` 6) are asked at once and never wait here.

**Kinds**: `assumption` (no human answered — to be confirmed or reversed), `ruling` (a human decided; quote them), `reversed` (a later entry overturns an earlier one — name it), `ask` (a blocking question still open — preflight 6: its tasks carry `[BLOCKED: D-###]`; answered by a later `ruling`, its last cell then `answered D-###`).
