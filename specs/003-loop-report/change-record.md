# Change Record: Loop report

> One page, written at close, kept with the feature. Pending fields are written as `pending`, never left blank.

| Field | Value |
|-------|-------|
| **Feature / ticket** | specs/003-loop-report/ · no tracker · epic `001-leaner-loop` row #6 |
| **Branch → base** | feat/003-loop-report → initial-design · PR https://github.com/kmarecki/hermes-spec-kit/pull/15 |
| **Size / security level** | spec.md header (`**Size**:`, `**Security**:`) — not repeated here |
| **What changed** | A new module `speckit/loop.py` and the read-only tool `loop_report`: per closed feature rounds, bugs, commits by kind and lines by class from the feature's files and git, each figure with its source. `close_feature` and the change-record draft add a commits-by-kind line to the facts; the review module's round counter can count every cycle. The skill set's size limit is 400 KB; documents name the tool. Seam: the git CLI (log, diff --numstat, merge-base, for-each-ref), probed in `evidence/T001-probe-git.txt`. |
| **Why** | The epic `001-leaner-loop` needs to measure what each feature cost before it changes the loop. |
| **Security & Privacy impact** | none — the tool reads one local repository the caller already has, gives counts only (no author names or e-mails), adds no dependency; the feature name reaches git only after `--` |
| **Security scans / approval** | no `final-security_*` evidence · approver: none recorded in the latest review round |
| **Data / schema / config changes** | one added line in every later close document's facts (`- Commits by kind: …`); no schema or setting in the toolkit. This repository's merge checklist gained one lane `toolkit` (D-011); reversible by deleting the block |
| **Implemented by** | `close.md` § Facts (agents) · humans: none |
| **Reviewed by** | agent rounds, models and CI runs: `close.md` § Facts · human PR reviewer: pending |
| **Verification** | acceptance round 1 PASS @ fa677d5 · final review READY-WITH-FOLLOWUPS @ deca818 · probes: 1 |
| **Decisions** | rulings D-001, D-006, D-008, D-009, D-010, D-011 · ADRs: 0012 · unconfirmed assumptions: `close.md` § Facts |
| **Deployment approval** | none needed — users install by `scripts/install.sh`; the installers were not run for this feature |
| **Rollback** | revert the merge of PR #15; close documents that already carry the commits-by-kind line keep it as plain text |
| **Known follow-ups** | deferred findings: `close.md` § Facts · deferred ACs, open bugs: none · Q5 → epic FU-001; the lanes mismatch → FU-002 |

## Timeline

History is off for this feature; the rows are the branch's commits, before the merge.

| Date | Phase | By | Commit | Evidence |
|------|-------|----|--------|----------|
| 2026-12-19 | design | claude (owner: Krzysztof Marecki) | d043464 | — |
| 2026-12-19 | pre-implement review | claude (owner: Krzysztof Marecki) | 7e3b41d | — |
| 2026-12-19 | implement | claude (owner: Krzysztof Marecki) | 65d5cf9 | evidence/T001-probe-git.txt, evidence/feature-red.txt, evidence/feature-green.txt |
| 2026-12-19 | implement (pipeline note) | claude (owner: Krzysztof Marecki) | 8193ca7 | evidence/tail-ci.txt |
| 2026-12-19 | final review round 1 (NOT READY) | claude (owner: Krzysztof Marecki) | 8bf26a9 | evidence/final-*.txt |
| 2026-12-19 | fix batch BF-001 – BF-005 | claude (owner: Krzysztof Marecki) | deca818 | evidence/fix-r1-red.txt, evidence/fix-r1-green.txt |
| 2026-12-19 | final review round 2 (READY-WITH-FOLLOWUPS) | claude (owner: Krzysztof Marecki) | 2028ca0 | evidence/final-*.txt |
| 2026-12-19 | fix BF-006 (documents) | claude (owner: Krzysztof Marecki) | 6574392 | — |
| 2026-12-19 | merge checklist lane (D-011) | claude (owner: Krzysztof Marecki) | fa677d5 | — |
| 2026-12-19 | acceptance round 1 (PASS 7/7) | claude (owner: Krzysztof Marecki) | 9a6299f | evidence/acceptance-r1*.txt |

