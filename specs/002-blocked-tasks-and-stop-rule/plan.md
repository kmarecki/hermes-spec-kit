# Implementation Plan: Blocked tasks, scoped questions and a stop rule

**Branch**: feat/002-blocked-tasks-and-stop-rule | **Date**: 2026-12-12 | **Spec**: spec.md (size and security level are read there)
**Modules**: workflow-state, artifacts, process-rules, skills

## Summary

The server learns two facts that are already written in the files but that nothing reads: which open tasks wait and on what (a `[BLOCKED: <ref>]` tag on the task line), and which blocking questions have no answer (a decisions.md row of kind `ask`). From them it derives a waiting list, two lint findings and one answer to "may the agent stop?" in `get_next_actions`. The skills replace HALT by the rule the server now reports and gain three steps the postmortem missed: the environment before the first end-to-end test, the pipeline in the tail, and the scoped question in the pre-action checks.

## Current Design

Not yet built — see the sections below.

## Technical Context

Python 3.12; `speckit/artifacts.py` (parsers), `speckit/state.py` (derived state, phase card, the stop answer), `speckit/lint.py` (one new rule in `RULES`), `speckit/review.py` (the gate's task message), `server.py` (passes the answer through — no rule). Markdown: the implement skill and its procedure, `preflight.md`, `acceptance.md`, two templates. No new dependency, key or tool. Tests: `test_units.py`, `test_workflow.py`, `test_skills.py`.

## Constitution Check *(advisory gate)*

Principle 3 (modules import downwards, rules in registries): the lint rule is a function in `RULES`; the stop answer is a function of `state.py` fed with the action list — `server.py` holds no condition. Principle 4: no dependency. Principle 6: every document that lists the task format, the decisions kinds or the next-actions fields is updated in the same feature. No violation.

## External Seams

| Seam | Kind (DB function / HTTP contract / message / file / service) | Probe (what to query before writing the fixture) |
|------|------|------|
| none new | tasks.md and decisions.md are the toolkit's own artifact formats; both changes are additive and a file without them reads as before | — |

## Acceptance Test Strategy

| AC | Level | Harness | Test file | Needs | Result source |
|----|-------|---------|-----------|-------|---------------|
| AC-001 | command | `test_units.py` — checks named `AC-001 …` | spec-kit-mcp-server/test_units.py | none | `evidence/acceptance-r1-AC-001.txt` |
| AC-002 | command | `test_units.py` — `AC-002 …` | spec-kit-mcp-server/test_units.py | none | `evidence/acceptance-r1-AC-002.txt` |
| AC-003 | command | `test_units.py` — `AC-003 …` | spec-kit-mcp-server/test_units.py | none | `evidence/acceptance-r1-AC-003.txt` |
| AC-004 | command | `test_units.py` — `AC-004 …` | spec-kit-mcp-server/test_units.py | none | `evidence/acceptance-r1-AC-004.txt` |
| AC-005 | command | `test_units.py` — `AC-005 …` | spec-kit-mcp-server/test_units.py | none | `evidence/acceptance-r1-AC-005.txt` |
| AC-006 | command | `test_skills.py` — `AC-006 …` | spec-kit-mcp-server/test_skills.py | the mcp Python | `evidence/acceptance-r1-AC-006.txt` |

## Design *(M / L)*

**The tag.** `[BLOCKED: <ref>]` anywhere on an open task line; `<ref>` is `BUG-NNN`, `D-NNN` or `env`. `_parse_tasks` reads the rest of the line and adds `blocked` (the reference, or None; always None on a done task). Nothing else about the task pattern changes, so every reader of `done`, `kind` and `id` is untouched.

**The open question.** A decisions.md row whose Kind is `ask`. It is open until its last cell (Confirm at) starts with `answered` — the same convention as an assumption's `confirmed …`; the answer itself is a later `ruling` row, because the file is append-only. `_open_asks(fd)` returns the ids.

**The waiting list.** `state["waiting"]`: one entry per blocked task (`task`, `on`) and one per open question (`ask`, `tasks`: the tasks blocked on it). `state["tasks"]["blocked"]` is the count; the phase card's task line gains `· N blocked` when it is not zero (the card keeps its ten lines and their order).

**Lint** — `_rule_blocked` in `RULES`: a reference that is no bug of bugs.md (archive included), no row of decisions.md and not `env` → error; the tag on a done task → warning; an open `ask` no task is blocked on → warning (everything proceeds, or the tasks were not tagged).

**The stop answer** — `_stop_answer(state, actions)` in `state.py`, returned by `get_next_actions` as `stop` from phase 4 on (`None` before, and for a closed feature):

| Situation | Answer |
|---|---|
| phase 4, the review at its cap | stop — the owner decides |
| phase 4, an unblocked task open | go on — `spec-kit-implement`, the open task ids (blocked ones left out, counted) |
| phase 4, every open task blocked | stop — each task with what it waits on |
| phase 5, an open bug | go on — the bugfix chain (`spec-kit-workflow` bugfix) |
| phase 5, the review at its cap, awaiting the owner, or missing a required approval | stop — the review's own message |
| phase 5, the final review due | go on — `spec-kit-review` (final) |
| phase 5, the acceptance round due, waiting only for manual criteria's quoted words | stop — the criteria |
| phase 5, the acceptance round due otherwise | go on — `spec-kit-test` (accept) |
| phase 5, the close gate open | go on — `spec-kit-summarize` |
| phase 5, the gate shut for another reason | go on — "clear the gate", with the reason (a pipeline run, a lint error, a freeze are the agent's to fix) |

Phase 4 holds while tasks are blocked (D-003), so the tail, the review and the round are not offered for half a feature.

**The gate's message.** `tasks not done` names the blocked tasks with their references beside the existing sentence about dropping a task.

**Skills.** The implement screen: a step 0 `[Environment]`, the HALT line replaced by `[Blocked tasks]`, the tail gains `[CI]`; its procedure gets the three blocks. `preflight.md` check 6: ask once, record an `ask`, tag what depends on it, go on; a new check 7 STOP: stop only when the server's answer says so (no server: the same table in words). `acceptance.md` §5: a criterion whose task is blocked is `deferred` and cites the tag. Templates: the task format line and the decisions kinds.

## Rounds (ADR log)

> One dated section per bugfix / reopen round, appended, never edited.
