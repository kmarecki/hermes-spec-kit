# Close: Blocked tasks, scoped questions and a stop rule

**Feature**: specs/002-blocked-tasks-and-stop-rule/ · **Date**: 2026-12-15 · **Mode**: close
**Change record**: `change-record.md` (the auditor's page — ticket, risk, approvals, rollback, timeline)

A task that cannot complete is tagged with what it waits on and no longer halts a feature; a blocking question holds only the tasks that depend on it; `get_next_actions` answers whether the agent may stop and what comes next; the implement skill gains an environment step and a pipeline step. Eight FRs and six criteria, all resolved.

## Facts

- Implemented by: claude
- CI: ci:48915092775, ci:48910529897
- Review rounds: 1 self-review by claude · claude-fable-5-2 · NOT READY @ bc35732; 2 self-review by claude · claude-fable-5-2 · NOT READY @ 618fbed; 3 self-review by claude · claude-fable-5-2 · AWAITING-OWNER @ 6470fd4; 4 self-review by claude · claude-fable-5-2 · READY-WITH-FOLLOWUPS @ 6470fd4
- Bugs verified by: no verified bug
- Open follow-ups: none
- Unconfirmed assumptions: none

- Gate: passed 2026-12-15T00:48:13+00:00 at e9dedbb

## Evidence

| Gate | Oracle | Reference |
|------|--------|-----------|
| Acceptance | `output:evidence/acceptance-r1.txt`, `output:evidence/acceptance-r1-AC-001.txt` … `AC-006.txt` · ci:48915092775 | round 1 PASS @ 48834ab |
| The failing run | `output:evidence/phase1-red.txt` | the new checks fail before the implementation |
| Final review | self-review by claude (fresh context: yes) · model claude-fable-5-2 | round 4 READY-WITH-FOLLOWUPS @ 6470fd4; rounds 1 and 2 NOT READY (Q1–Q8, all fixed); round 3 past the cap by the owner's decision (D-009) |
| External seams | none | — |

Implemented by claude; every review round was by a fresh-context sub-agent of the same model, so it is a self-review (`final_review: fresh`). The reviewer ran the server over 47,520 generated states and mutants of the new code; the implementer re-ran the same state run after the last fix (`evidence/feature-green.txt`).

## Artifact State

| Artifact | Status |
|----------|--------|
| `spec.md` / `plan.md` | ✅ current — Status set to Closed; the plan's Design section was patched after the pre-implement review and names what the fix batches changed |
| `tasks.md` | ✅ all done (T001–T015, BF-001–BF-008) · no `bugs.md` |
| `plan.md` Current Design | regenerated |
| `decisions.md` | ✅ three rulings; six assumptions, all confirmed by the owner |

## Gaps

Rows that are not "resolved as planned":

| Item | Planned | Actual | Verdict | Rationale / follow-up |
|------|---------|--------|---------|------------------------|
| FR-006 | the blocked-task rule defers the task's criterion | no criterion is deferred; phase 4 holds and the agent stops at once | ✅ resolved — intentional deviation | the owner's ruling D-006; the spec was changed before implement |
| FR-005 | the answer never contradicts the listed actions | holds in every generated state except one by design: the acceptance round that waits for the user's words on a manual criterion answers stop and lists `accept` — the action is that wait | ✅ resolved | review rounds 2 and 3 |
| SC-002 | a reader of the implement screen alone meets the three rules | met, in very few words: the skill set is 6 bytes under its 350 KB budget | ⚠️ acknowledged | the next addition to a skill or reference needs something removed, or the budget raised by the owner |

Follow-ups deferred from the final review (none is a defect; the owner chooses):
- No check holds that, in the default order, a round is still offered when one bug is held by a question and another is not (one surviving mutant).
- A bug id written in lower case in an `ask` row is not held; `[BLOCKEDX]` and `(BLOCKED: env)` are read as no tag and not linted.
- An open `ask` is a lint warning, not a problem of the close gate.
- The workflow screen says "never auto-close" while the stop answer says "go on — the close"; the close keeps its own confirmation.
- The fix batches rewrote `evidence/feature-green.txt` instead of saving one file per fix task as `evidence.md` names them; the first run is in git.
- Staleness after a code commit was not exercised by the reviewer's state run (temp directories without git).

Unverified claims: none. Open questions: none.

One correction to the record: the Date cell of ruling D-009 was first written as `2026-12-12T02:00:00Z`, a time typed by the implementer rather than read from the clock, and changed to `01:45:00Z` in the commit that recorded the owner's confirmations; that is also an estimate. The ruling's words are unchanged. The exact time of a decision is the time of the commit that records it; entries should take their time from the server's `timestamp`. The same holds for D-001…D-008, whose times are rounded.

## Architecture Decisions

| Decision | Source | ADR bar (why / why not) | Action | ADR |
|----------|--------|-------------------------|--------|-----|
| A task that cannot complete is tagged; the server answers whether the agent may stop; everything waiting → stop at once; the answer overrides no stop of a skill | decisions.md D-002, D-006, D-007, D-008; plan Design | cross-feature (every implement run), two artifact formats, re-litigable (the owner chose among three ways to stop) | new | docs/adr/0011-blocked-tasks-and-the-stop-answer.md |
| No stop answer before phase 4; no tail-evidence guard | D-004, D-005 | feature-local: both are omissions, easy to add later | feature-local | — |

**ADR index**: updated (0011) · **AGENTS.md**: updated with the change — the tool table (`get_next_actions`, `lint_artifacts`), the decisions row, the rule under Critical MCP Rules
**Seam findings**: n/a — no probe
