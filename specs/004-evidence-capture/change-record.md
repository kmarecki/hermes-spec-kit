# Change Record: Evidence capture

> One page, written at close, kept with the feature. Pending fields are written as `pending`, never left blank.

| Field | Value |
|-------|-------|
| **Feature / ticket** | specs/004-evidence-capture/ · no tracker · epic `001-leaner-loop` row #4 |
| **Branch → base** | feat/004-evidence-capture → initial-design · PR https://github.com/kmarecki/hermes-spec-kit/pull/16 |
| **Size / security level** | spec.md header (`**Size**:`, `**Security**:`) — not repeated here |
| **What changed** | A new helper script `src/scripts/spec-kit-capture.sh` runs one command for a feature and writes its evidence file (result, command, commit, time, the output cut to 16 KB). Lint's failing-run check reads a captured file by its output; the check messages name the script. The references, two skill screens and two templates name the script at each step that saves a command's output; the review round is the only copy of the reviewer's report. No external seam (the pipeline mode was withdrawn). |
| **Why** | The agent retold every command's output into evidence by hand — tokens, turns and no proof the file matched the run (epic `001-leaner-loop`, EAC-009, EAC-022). |
| **Security & Privacy impact** | none — the script runs the caller's command with the caller's rights in one local repository, writes only under `specs/<feature>/evidence/` (ids and names that leave it are refused), adds no network access and reads no author data; output is not filtered for secrets — the diff scan's secret check reads evidence files |
| **Security scans / approval** | no `final-security_*` evidence · approver: none recorded in the latest review round |
| **Data / schema / config changes** | none — no setting, key, tool or dependency; one new script installed by the existing copy of `src/scripts/`; evidence files gain a header that old readers still read by line 1 |
| **Implemented by** | `close.md` § Facts (agents) · humans: none |
| **Reviewed by** | agent rounds, models and CI runs: `close.md` § Facts · human PR reviewer: pending |
| **Verification** | acceptance round 1 PASS @ 1b3c9c9 · final review READY-WITH-FOLLOWUPS @ 1459cdb · probes: 0 |
| **Decisions** | rulings D-001, D-004, D-006, D-007 · ADRs: 0014 · unconfirmed assumptions: `close.md` § Facts |
| **Deployment approval** | none needed — users install by `scripts/install.sh`; the installers were not run for this feature |
| **Rollback** | revert the merge of PR #16; evidence files already captured keep their header and read as before (line 1) |
| **Known follow-ups** | deferred findings: `close.md` § Facts · deferred ACs, open bugs: none · Q6 → epic FU-003, Q7 → FU-004 |

## Timeline

History is off for this feature; the rows are the branch's commits, before the merge.

| Date | Phase | By | Commit | Evidence |
|------|-------|----|--------|----------|
| 2026-12-20 | design | claude (owner: Krzysztof Marecki) | 07cd791 | — |
| 2026-12-20 | pre-implement review | claude (owner: Krzysztof Marecki) | a74749c | — |
| 2026-12-20 | implement | claude (owner: Krzysztof Marecki) | 2ebbddb | evidence/feature-red.txt, evidence/feature-green.txt |
| 2026-12-20 | implement (pipeline) | claude (owner: Krzysztof Marecki) | 6d284bf | evidence/tail-ci.txt |
| 2026-12-20 | final review round 1 (NOT READY) | claude (owner: Krzysztof Marecki) | fc7f967 | evidence/final-*.txt |
| 2026-12-20 | fix batch BF-001 – BF-005 | claude (owner: Krzysztof Marecki) | 1459cdb | evidence/fix-r1-red.txt, evidence/fix-r1-green.txt |
| 2026-12-20 | final review round 2 (READY-WITH-FOLLOWUPS) | claude (owner: Krzysztof Marecki) | 1b3c9c9 | evidence/final-*.txt |
| 2026-12-20 | acceptance round 1 (PASS 7/7) | claude (owner: Krzysztof Marecki) | 9899b8f | evidence/acceptance-r1*.txt |
