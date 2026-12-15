# Change Record: Blocked tasks, scoped questions and a stop rule

> One page, written at close, kept with the feature. Pending fields are written as `pending`, never left blank.

| Field | Value |
|-------|-------|
| **Feature / ticket** | specs/002-blocked-tasks-and-stop-rule/ · no tracker |
| **Branch → base** | feat/002-blocked-tasks-and-stop-rule → initial-design · PR https://github.com/kmarecki/hermes-spec-kit/pull/13 |
| **Size / security level** | spec.md header (`**Size**:`) — not repeated here |
| **What changed** | The server reads a blocked tag on task lines and `ask` rows in decisions.md, derives a waiting list, and returns one stop answer in `get_next_actions`; a lint rule polices both formats. The implement skill, the pre-action checks and two templates carry the same rules, plus an environment step and a pipeline step. |
| **Why** | An implementing agent stopped repeatedly: one task that could not complete halted a feature, and nothing said what may proceed or what comes next. |
| **Security & Privacy impact** | none — the server reads local files of one repository; the tag's reference is matched against ids and never executed |
| **Data / schema / config changes** | two additive artifact formats (the `[BLOCKED: …]` tag in tasks.md, the `ask` kind in decisions.md); three added output keys (`open_tasks`, `waiting`, `held_bugs`) and `stop`; no setting; a project that uses neither format sees the same phase, card, lint and context.md — only `available_actions` changes: no review or round is offered while a task is open, and `owner_decision` is listed whenever only the owner can move the review |
| **Implemented by** | `close.md` § Facts (agents) · humans: none |
| **Reviewed by** | agent rounds, models and CI runs: `close.md` § Facts · human PR reviewer: pending |
| **Verification** | acceptance round 1 PASS @ 48834ab · final review READY-WITH-FOLLOWUPS @ 6470fd4 (round 4; rounds 1–2 NOT READY, round 3 past the cap by the owner's decision) · probes: 0 · manual checks: none |
| **Decisions** | rulings D-001, D-006, D-009 (Krzysztof Marecki) · assumptions D-002, D-004, D-005, D-007, D-008 confirmed by him on 2026-12-15 · ADR 0011 |
| **Deployment approval** | none needed — users install by `scripts/install.sh`; the installers were not run for this feature |
| **Rollback** | revert the merge of PR #13; tasks.md files that already carry a tag and decisions.md files with `ask` rows then read as plain text |
| **Known follow-ups** | deferred findings: `close.md` § Facts and § Gaps · deferred ACs, open bugs: none |

## Timeline

History is off for this feature; the rows are the branch's commits (`spec-kit-history.sh`), before the merge.

| Date | Phase | By | Commit | Evidence |
|------|-------|----|--------|----------|
| 2026-12-12 | design | claude (owner: Krzysztof Marecki) | 1fbc419 | — |
| 2026-12-12 | pre-implement review | claude (owner: Krzysztof Marecki) | a705dcd | — |
| 2026-12-12 | sync | claude (owner: Krzysztof Marecki) | 4cbbd38 | — |
| 2026-12-12 | implement | claude (owner: Krzysztof Marecki) | 6ff111a | evidence/phase1-red.txt, evidence/feature-green.txt |
| 2026-12-12 | implement | claude (owner: Krzysztof Marecki) | bc35732 | evidence/phase1-red.txt, evidence/feature-green.txt |
| 2026-12-12 | final review | claude (owner: Krzysztof Marecki) | 4e9f945 | — |
| 2026-12-12 | fix batch | claude (owner: Krzysztof Marecki) | 618fbed | evidence/feature-green.txt |
| 2026-12-12 | final review | claude (owner: Krzysztof Marecki) | 3155245 | — |
| 2026-12-12 | fix batch | claude (owner: Krzysztof Marecki) | 6470fd4 | evidence/feature-green.txt |
| 2026-12-12 | final review | claude (owner: Krzysztof Marecki) | 9e732f6 | — |
| 2026-12-15 | acceptance / owner round | claude (owner: Krzysztof Marecki) | 7e81579 | — |
| 2026-12-15 | final review | claude (owner: Krzysztof Marecki) | 48834ab | — |
| 2026-12-15 | acceptance / owner round | claude (owner: Krzysztof Marecki) | e9dedbb | — |
