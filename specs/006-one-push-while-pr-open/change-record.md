# Change Record: One push while a pull request is open

> One page, written at close, kept with the feature. Pending fields are written as `pending`, never left blank.

| Field | Value |
|-------|-------|
| **Feature / ticket** | specs/006-one-push-while-pr-open/ · no tracker |
| **Branch → base** | feat/006-one-push-while-pr-open → initial-design · PR https://github.com/kmarecki/hermes-spec-kit/pull/18 |
| **Size / security level** | spec.md header (`**Size**:`, `**Security**:`) — not repeated here |
| **What changed** | `always_push` accepts `until-pr`; `commits.md` § Pushing states when an agent may push for every value, and the steps that push point at it. The server's stop rule reads `until-pr` as leave to push. No external seam. |
| **Why** | The setting was never defined; an agent pushed in the middle of a bugfix round to an open pull request and started its pipeline. |
| **Security & Privacy impact** | none — text and one comparison in the server; no network access, data or secret |
| **Security scans / approval** | no `final-security_*` evidence · approver: none required at rigor standard |
| **Data / schema / config changes** | one new value of an existing key; the default and existing files keep their meaning |
| **Implemented by** | `close.md` § Facts (agents) · humans: none |
| **Reviewed by** | agent rounds, models and CI runs: `close.md` § Facts · human PR reviewer: pending |
| **Verification** | acceptance round 1 PASS @ 4f3ecd4 · final review READY-WITH-FOLLOWUPS @ 4f3ecd4 · probes: 0 |
| **Decisions** | rulings D-001, D-002, D-007 (by Krzysztof Marecki) · ADRs: none · unconfirmed assumptions: `close.md` § Facts |
| **Deployment approval** | none needed — users install by `scripts/install.sh`; the installers were not run for this feature |
| **Rollback** | revert the merge of PR #18; a project that wrote `until-pr` then gets "the owner pushes" |
| **Known follow-ups** | the checks cannot see a contradicting sentence added later (`close.md` § Gaps) · deferred ACs, open bugs: none |

## Timeline

History is off for this feature; the rows are the branch's commits, before the merge.

| Date | Phase | By | Commit | Evidence |
|------|-------|----|--------|----------|
| 2026-12-29 | design | claude (owner: Krzysztof Marecki) | 0292c19 | — |
| 2026-12-29 | implement | claude (owner: Krzysztof Marecki) | faa0774 | evidence/feature-red.txt, evidence/feature-green.txt |
| 2026-12-29 | final review round 1 (NOT READY) and its fix batch BF-001 – BF-003 | claude (owner: Krzysztof Marecki) | aaee6f5 | evidence/fix-r1-red.txt, evidence/fix-r1-green.txt |
| 2026-12-29 | final review round 2 (AWAITING-OWNER) | claude (owner: Krzysztof Marecki) | f57f2bc | evidence/final-test.txt, evidence/final-diff-scan.txt |
| 2026-12-29 | fix BF-004 | claude (owner: Krzysztof Marecki) | 4f3ecd4 | evidence/fix-r2-red.txt, evidence/fix-r2-green.txt, evidence/final-ci.txt |
| 2026-12-29 | acceptance round 1 (PASS 6/6) and close | claude (owner: Krzysztof Marecki) | the closing commit | evidence/acceptance-r1-AC-*.txt |
