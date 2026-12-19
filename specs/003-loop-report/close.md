# Close: Loop report

**Feature**: specs/003-loop-report/ · **Date**: 2026-12-19 · **Mode**: close
**Change record**: `change-record.md` (the auditor's page — ticket, risk, approvals, rollback, timeline)

A read-only server tool, `loop_report`, reports what each closed feature cost — review and acceptance rounds, bugs, commits by kind, changed lines as paperwork, workflow documentation, test and product, declared against measured size — each figure with its source or the reason it has none. `close_feature` writes the commits by kind into the close facts, so a squash-merging project keeps them. The skill set's limit is 400 KB. Nine FRs and seven criteria; health 100 % (the server's figure).

## Facts

- Implemented by: claude
- CI: ci:50418817991, ci:50541636619
- Review rounds: 1 self-review by claude · claude-fable-5-2 · NOT READY @ 8193ca7; 2 self-review by claude · claude-fable-5-2 · READY-WITH-FOLLOWUPS @ deca818
- Bugs verified by: no verified bug
- Open follow-ups: none
- Unconfirmed assumptions: none
- Commits by kind: design 1 · pre-implement review 1 · implement 1 · final review 2 · fix 1 · bug log 0 · acceptance 1 · close 0 · ruling 0 · other 3 (before the close commit)

- Gate: passed 2026-12-19T21:55:22+00:00 at 9a6299f

## Evidence

| Gate | Oracle | Reference |
|------|--------|-----------|
| Acceptance | `output:evidence/acceptance-r1.txt`, `output:evidence/acceptance-r1-AC-001.txt` … `AC-007.txt` · ci:50541636619 | round 1 PASS 7/7 @ fa677d5 |
| The failing run | `output:evidence/feature-red.txt`, `output:evidence/fix-r1-red.txt` | the new checks fail before the implementation and before the fix batch |
| Final review | self-review by claude (fresh context: yes) · model claude-fable-5-2 | round 2 READY-WITH-FOLLOWUPS @ deca818; round 1 NOT READY (Q1, Q2 HIGH; Q3–Q6 MEDIUM) |
| External seams | `probe: evidence/T001-probe-git.txt` | the git output the report reads |

Implemented by claude; both review rounds were run by fresh-context sub-agents that did not see the implementation transcript (`final_review: fresh`), so they are self-reviews. The reviewers mutated the new code in scratch copies (36 mutations in round 2) and built throwaway repositories for squash, merge, reopen, shallow, rebase and integration-branch histories (`evidence/final-break-attempts.txt`).

## Artifact State

| Artifact | Status |
|----------|--------|
| `spec.md` | ✅ current — Status Closed; two edge cases marked "(Updated at close) not met" (Q5) |
| `plan.md` | ✅ Current Design regenerated |
| `tasks.md` | ✅ all done (T001–T013, BF-001–BF-006) · no `bugs.md` |
| `decisions.md` | ✅ six rulings (D-001, D-006, D-008 – D-011); assumptions D-004 and D-007 confirmed by the owner; D-002, D-003, D-005 reversed |
| Design docs | ✅ `portfolio.md` (the report, its git seam and limits), `workflow-state.md` (the facts line, the round counter), `skills.md` (change log) |
| Epic `001-leaner-loop` | ✅ row #6 closed; follow-ups FU-001, FU-002 added, Target for the owner to name |

## Gaps

Rows that are not "resolved as planned":

| Item | Planned | Actual | Verdict | Rationale / follow-up |
|------|---------|--------|---------|------------------------|
| Edge cases: shallow clone, rebase merge | the source says the history is cut or unsupported | a shallow clone deeper than one commit reads as `git`; a fast-forward or rebase landing reads as `direct commit …` — figures without a warning | ⚠️ acknowledged | final review Q5, deferred by the owner (D-009) → epic FU-001 |
| Landings | the commit that landed the feature | every base commit that changes the close document counts, with its whole diff | ⚠️ acknowledged | final review Q4; documented, behaviour kept by the owner's choice (D-009): the report's rules text, the user guide, the spec |
| FR-002 / active time | active time per stage | dropped | ✅ resolved — intentional deviation | the owner's ruling D-008, before implement |

Outcome of the review's other findings: Q1 (rounds that reviewed code undercounted after a close) and Q2 (the user guide and the module list) fixed in deca818; Q3 (weak tests) fixed as asked — 7 of 36 mutations still pass, each on a label or a rare input, not on a figure of an AC; Q6 (the facts line counted an earlier squash commit) fixed in deca818; Q7 (the documents said 21 tools, the server registers 22) fixed in 6574392 after round 2 by the owner's choice (D-010).

Process notes:
- The Q7 commit changed documents only, but without `lanes` the server treats any commit outside `specs/` as code, so it made round 2 stale. The owner had `lanes` set in the merge checklist (one lane, `toolkit`) rather than run a third round (D-011). The review procedure says a documentation commit keeps a round valid; the server agrees only with lanes → epic FU-002.
- CI starts only on pull-request events for branch names with a `/`; the draft PR #15 was opened for that.
- The tests were first committed together with the code, so the frozen test text before the failing run is not in git; both review rounds read what diff they could and found no criterion weakened.

The facts read "Open follow-ups: none" because the server counts a finding row as deferred only when it says "deferred"; Q5's row says "follow-up (D-009)". Q5 is deferred: epic FU-001.

Unverified claims: none. Open questions: none.

## Architecture Decisions

| Decision | Source | ADR bar (why / why not) | Action | ADR |
|----------|--------|-------------------------|--------|-----|
| What the loop costs is read from the files and git, each figure with its source; only the commit counts are written down (landings by what they change, the document classes, no active time) | D-004, D-006, D-008, D-009; plan Design | cross-feature (the epic's metrics, every later close writes the line), an artifact format in every close document, choices the owner made among real alternatives | new | docs/adr/0012-loop-cost-read-from-files-and-git.md |
| One lane `toolkit` in this project's merge checklist | D-011 | this repository's setting, not the toolkit's design | feature-local | — |

**ADR index**: updated (0012) · **AGENTS.md**: no change needed — the tool row, the `close_feature` row, the module line, the tool count and the size limit were patched with the change
**Seam findings**: promoted — `docs/design/portfolio.md`, the git seam row (squash messages need not name the feature; `--no-renames`; copies on other refs counted once)
**Changelog**: written with the change (`[Unreleased]`, "the loop report")
