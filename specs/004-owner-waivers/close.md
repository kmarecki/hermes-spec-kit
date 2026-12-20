# Close: Owner waivers for lint rules

**Feature**: specs/004-owner-waivers/ · **Date**: 2026-12-20 · **Mode**: close
**Change record**: none — optional at P1 (rigor standard, size S); the Facts below and the git timeline are the record

The owner can lift one lint rule or diff-scan check for one feature: a decisions.md row of kind `waiver`, Taken `rule: <id>[ · <subject>]`, Source the human's quoted words. That rule's errors become warnings naming the row; record-integrity findings, conflicts, secrets, forbidden files and the close gate's own checks are never lifted. Every lint finding now names its `rule`; the close facts and the drafted change record list every honoured waiver. Three FRs, two criteria; health 100 % (the server's figure).

## Facts

- Implemented by: claude
- CI: ci:50562528093/test
- Review rounds: 1 self-review by claude · claude-opus-5-5 · AWAITING-OWNER @ 08a8a75; 2 self-review by claude · claude-opus-5-5 · READY-WITH-FOLLOWUPS @ 26be362; 3 self-review by claude · claude-opus-5-5 · READY @ 2b6423f
- Bugs verified by: no verified bug
- Open follow-ups: none
- Unconfirmed assumptions: none
- Waivers: none
- Commits by kind: design 1 · pre-implement review 2 · implement 1 · final review 3 · fix 2 · bug log 0 · acceptance 1 · close 0 · ruling 0 · other 1 (before the close commit)

- Gate: passed 2026-12-20T19:56:06+00:00 at 955888d

## Evidence

| Gate | Oracle | Reference |
|------|--------|-----------|
| Acceptance | `output:evidence/acceptance-r1.txt`, `output:evidence/acceptance-r1-AC-001.txt`, `output:evidence/acceptance-r1-AC-002.txt` · ci:50562528093 | round 1 PASS 2/2 @ 236a3a2 |
| The failing run | `output:evidence/feature-red.txt`, `output:evidence/bf-red.txt`, `output:evidence/bf4-red.txt` | the new checks fail before the implementation and before each fix batch |
| Final review | self-review by claude (fresh context: yes) · model claude-opus-5-5 | round 3 READY @ 2b6423f; round 1 AWAITING-OWNER (Q1–Q3 MEDIUM), round 2 READY-WITH-FOLLOWUPS (Q4 MEDIUM) |
| External seams | `probe: evidence/T001-probe-decisions.txt`, `probe: evidence/T001-probe-findings.txt` | oesgpoint 273's D-008 row as the parser reads it; the finding keys before the change |

Implemented by claude; the three review rounds were run by fresh-context sub-agents (`final_review: fresh`), so they are self-reviews. The reviewers mutated the new guards in scratch copies; after BF-004 every `waivable: False` stamp in `lint.py` fails a check when removed (`evidence/final-test.txt`, `evidence/bf4-red.txt`).

## Artifact State

| Artifact | Status |
|----------|--------|
| `spec.md` | ✅ current — Status Closed |
| `plan.md` | ✅ Current Design regenerated; Summary notes the reinstall follows the merge (T011) |
| `tasks.md` | ✅ all done (T001–T011, BF-001–BF-004) · no `bugs.md` |
| `decisions.md` | ✅ rulings D-001 – D-004, D-009, D-012; D-010 reversed by D-011; assumptions D-005 – D-008 confirmed by the owner |
| Design docs | ✅ `integrity.md` (rule ids, the waiver rule, the scan's ids), `artifacts.md` (the waiver parser), `workflow-state.md` (the facts and the change-record row), `process-rules.md` (rigor.md § Waivers) |
| Epic | none — no `**Epic**:` line (D-002) |

## Gaps

Rows that are not "resolved as planned":

| Item | Planned | Actual | Verdict | Rationale / follow-up |
|------|---------|--------|---------|------------------------|
| SC-001 | oesgpoint 273 closes with D-008 as a `waiver` row | not yet: it needs this server installed | ⚠️ acknowledged | after the merge: `scripts/install.sh`, `scripts/install-claude.sh`, then 273 rewrites D-008. This branch's lint on a scratch copy of 273: the one `test_author` error becomes a waived warning and the regulated close finds no lint problem (`evidence/acceptance-r1-SC-001-probe.txt`) |
| T011 reinstall | both editions reinstalled on the branch | parity checked by `test_skills.py` in a temporary directory; the live reinstall follows the merge | ✅ resolved — intentional deviation | the installed server serves every project, so it gets the merged code only |

Outcome of the review's findings: Q1 (untested guards — 7 mutations survived), Q2 (a subject with another separator silently widened the waiver) and Q3 (`check-failed` missing from `CHECK_IDS`) fixed in 26be362 (BF-001 – BF-003, D-009); Q4 (two `waivable: False` stamps untested) fixed in 2b6423f past the review cap by the owner's choice (BF-004, D-012).

Process notes:
- The skill set was 949 bytes over the 350 KB limit; 003's merge raised it to 400 KB (ED-001), so the branch was synced with the base (4259cf4) instead of cutting docs.
- CI starts only on pull-request events for branch names with a `/`; draft PR #17 was opened for it (D-011). The pipeline does not run `test_units.py`; its results come from the local runs.
- The Facts are `facts_md` from this branch's `close_feature` (the installed server predates the `- Waivers:` line). Its "pre-implement review 2" are the two owner-answer commits (ec563a9, f9bf5c7): `spec(review): … owner answer` without "final review" in the message is counted as a pre-implement review. This size-S feature had no pre-implement review (P1).
- The first three commits lack the `Spec-Kit-Agent: claude` trailer; they were pushed before it was noticed. `**Implemented-by**:` in tasks.md names the implementer.

Unverified claims: none. Open questions: none.

## Architecture Decisions

| Decision | Source | ADR bar (why / why not) | Action | ADR |
|----------|--------|-------------------------|--------|-----|
| The owner lifts one rule for one feature by a quoted `waiver` row; findings carry rule ids; record integrity, conflicts, secrets, forbidden files and the gate's own checks are never waived; every waiver is listed at the close | D-003, D-004; assumptions D-005 – D-008 confirmed | cross-feature (every lint rule and scan check), an artifact format in decisions.md, choices among real alternatives a reader would re-litigate (allow-list, lint only, project-wide, regulated only) | new | docs/adr/0013-owner-waivers.md |
| The reinstall follows the merge | T011 | this repository's practice, already in AGENTS.md | feature-local | — |

**ADR index**: updated (0013) · **AGENTS.md**: no change needed — the decisions kinds, `close_feature`, `lint_artifacts` and `diff_scan` rows were patched with the change
**Seam findings**: none — both seams behaved as probed; the parser accepts 273's `user (2026-12-19): "…"` source form
**Changelog**: written with the change (`[Unreleased]`, "owner waivers")
