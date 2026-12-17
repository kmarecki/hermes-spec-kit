# Implementation Plan: Blocked tasks, scoped questions and a stop rule

**Branch**: feat/002-blocked-tasks-and-stop-rule | **Date**: 2026-12-12 | **Spec**: spec.md (size and security level are read there)
**Modules**: workflow-state, artifacts, process-rules, skills

## Summary

The server learns two facts that are already written in the files but that nothing reads: which open tasks wait and on what (a `[BLOCKED: <ref>]` tag on the task line), and which blocking questions have no answer (a decisions.md row of kind `ask`). From them it derives a waiting list, two lint findings and one answer to "may the agent stop?" in `get_next_actions`. The skills replace HALT by the rule the server now reports and gain three steps the postmortem missed: the environment before the first end-to-end test, the pipeline in the tail, and the scoped question in the pre-action checks.

## Current Design

An open task of `tasks.md` may carry one tag on its own line — `[BLOCKED: BUG-<n>]`, `[BLOCKED: D-<n>]` or `[BLOCKED: env]` — saying what it waits on; a tag inside backticks is text. A `decisions.md` row of kind `ask` is a blocking question; it is open until its last cell reads `answered D-<n>` and that row is a `ruling`. A bug that an open question names is held: whether the feature fixes it is the owner's answer.

From these the derived state lists the open tasks as ready or blocked, each blocked task with its reference and whether that reference is already settled, each open question with its tasks, and the held bugs. The phase card's task line shows the number of blocked tasks, and `context.md` has a `waiting:` line.

`get_next_actions` returns `stop`, computed from the derived state alone (`state._stop_answer`): no answer before phase 4, for a closed feature, and until a first task is done; stop when only the owner can move the final review, when everything open waits on an open question or the environment, when the acceptance round waits only for the user's words on manual criteria, or when the close gate needs a push the project does not allow the agent; otherwise go on, with the next step and its skill — implement for a ready task, the bugfix chain for a bug nobody holds, then the review, the round and the close in the order `acceptance_run` sets. `available_actions` offers no review and no round in the states where the answer is stop, and lists `owner_decision` first whenever only the owner can move the review.

Lint (`_rule_blocked`) refuses a tag in another spelling, on a line that is not read as a task, or with a reference that resolves to nothing, and warns about a settled reference, a tag on a done task, `env` without its evidence file, a question said to be answered without a ruling, and an open question no task waits on.

The implement skill has an environment step before the first end-to-end test, the blocked-task rule in place of halting, and a pipeline step in the tail; the pre-action checks scope a blocking question to the tasks that depend on it (check 6) and hold the stop rule (check 7), which overrides no stop or ask of a skill.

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

**The tag.** One grammar: `[BLOCKED: BUG-<n>]`, `[BLOCKED: D-<n>]` or `[BLOCKED: env]` — upper case, on the task's own line, outside backticks (a task that quotes the tag in its description is not blocked by it); the first tag wins; bug and decision ids are compared by number. `_parse_tasks` adds `blocked` (the reference, or None; always None on a done task). Anything else that starts `[BLOCKED` outside backticks — another spelling, two references, a tag on a line `_TASK_RE` does not read as a task (before the id, on a continuation line) — is a lint error, never a silent "not blocked". The task pattern itself does not change.

**What a reference means** (D-007). `BUG-<n>`: the task waits for that bug's fix; the bugfix chain does it, so it is never a reason to stop. `D-<n>`: an open question (below). `env`: the environment did not come up; `evidence/<task>-env.txt` holds the output of the readiness and start commands. A reference is **settled** when the bug is no longer open or in-progress (or is only in the archive), or the decisions row is not an open `ask`; a task on a settled reference counts as unblocked — the answer is "remove the tag and take it up".

**The open question.** A decisions.md row whose Kind is `ask` (any case). It is open until the last cell of its row starts with `answered` (backticks and case ignored) — the convention of an assumption's `confirmed …`; the answer itself is a later `ruling` row. `_asks(fd)` reads the last cell, not the column name, so a table without `Confirm at` still closes a question. A row that says `blocks: nothing` in any cell is not expected to have tagged tasks.

**The waiting list.** `state["waiting"]`: one entry per blocked task — `task`, `on`, `settled` — and one per open question — `ask`, `tasks`. `state["open_tasks"]` lists the open tasks as `ready` or `blocked` (on an unsettled reference); the phase card's task line gains `· N blocked` after the BF count when it is not zero (ten lines, same order — `_context_md` picks them by index). context.md gains one `waiting:` line, since it is what an agent reads first after a compaction.

**Lint** — `_rule_blocked` in `RULES`: errors — an unresolved reference, a malformed tag, a tag on a line that is not a task; warnings — the tag on a done task, a settled reference, `env` without its evidence file, an `ask` row whose cell count differs from the header's, an open `ask` no task is blocked on and that does not say `blocks: nothing` (an error under rigor regulated).

**The stop answer** — `_stop_answer(state)` in `state.py`, computed from the derived state and the review / acceptance / gate functions (never from the action list `server.py` assembles), returned by `get_next_actions` as `stop`: `None`, or `{"stop": true, "why": …, "waiting": […]}`, or `{"stop": false, "next": …, "skill": …, "tasks": […]}`. First matching row:

| # | Situation | Answer |
|---|---|---|
| 1 | before phase 4 · closed · phase 4 with no task done | none — the owner's confirmations and the pre-implement review are not on disk |
| 2 | the final review at its cap, AWAITING-OWNER, or missing a required approval (phase 4 or 5, a bug open or not) | stop — the review's own message |
| 3 | an open task that is not blocked, or blocked on a settled reference | go on — `spec-kit-implement`, those task ids; `tasks` leaves the blocked ones out |
| 4 | a bug open or in-progress that no open question names | go on — the bugfix chain (`spec-kit-workflow`, bugfix) |
| 5 | every open task waits on an open `ask` or `env`, or the only open bugs are named by an open `ask` | stop — each task and bug with what it waits on |
| 6 | phase 5 — the final review due (none, stale, NOT READY) where it comes first | go on — `spec-kit-review` (final); a NOT READY round's findings are filed first |
| 7 | phase 5 — the acceptance round due; `after-review` and its latest round leaves only manual criteria without the user's words | stop — the criteria |
| 8 | phase 5 — the acceptance round due otherwise | go on — `spec-kit-test` (accept) |
| 9 | phase 5 — the close gate open | go on — `spec-kit-summarize` |
| 10 | phase 5 — the gate shut only by `ci_before_pr` and `always_push` is not `true` | stop — the push is the owner's |
| 11 | phase 5 — the gate shut for another reason | go on — clear the gate, with its reasons |

Whether the review or the round comes first in rows 6–8 follows `acceptance_run`, as in `get_next_actions`. Row 3 covers bugfix tasks too, in either phase, so a review is never the answer while a task is open. The answer overrides no BLOCK, STOP or ASK of a skill (D-008); the pre-action checks say so.

**The gate's message.** `tasks not done` names the blocked tasks with their references beside the existing sentence about dropping a task.

**Skills.** The implement screen: a step 0 `[Environment]` (`acceptance_e2e_ready`, `run_local` — the key is the permission to run it — else `[BLOCKED: env]` with the output saved), the HALT line replaced by `[Blocked tasks]`, the tail gains `[Pipeline]` (`ci_before_pr: required`: push when `always_push: true`, `ci_status` of the head commit, `evidence/tail-ci.txt`; no run → noted for the review). `preflight.md` check 6: ask once, record an `ask`, tag what depends on it — also tasks that read what the answer may change — and go on; the thing asked about is not done meanwhile. A new check 7 STOP: finishing a step is never a reason to stop; the server's answer says what is next; it overrides no BLOCK / STOP / ASK (no server: the same in words). The workflow skill's routing table points at `stop`. Templates: the task format line and the decisions kinds. `acceptance.md` is not changed: nothing is deferred for a blocked task (D-006).

## Pre-implement review — 2026-12-12 (lite, with a devil's advocate by a separate sub-agent)

No CRITICAL. Fourteen findings and five objections, each answered:

| Finding | Answer |
|---|---|
| F1 a tag on a fixed bug or an answered question stops the agent for nothing | accepted — `settled`; such a task counts as unblocked; lint warns |
| F2 blocked on the feature's own open bug: "stop" contradicts the offered bugfix | accepted — a bug reference never stops (D-007) |
| F3 phase 5: an open bug outranked the review cap | accepted — row 2 comes first |
| F4 no row for open bugfix tasks in phase 5 | accepted — row 3 covers both kinds and phases |
| F5 a closed stop list would override the skills' own stops and weaken check 6 | accepted — D-008; the wording in FR-004 |
| F6 "stop at once" contradicts deferring a blocked criterion; the tail's pipeline never runs for a blocked feature | put to the owner — D-006: stop at once; the deferral text is removed |
| F7 "go on — implement" for a tasks.md just written | accepted — row 1: no answer until a task is done |
| F8 a tag before the id hides the task and the phase jumps | accepted — lint error |
| F9 the grammar was not given | accepted — one grammar, outside backticks, first wins |
| F10 the `ask` row read through a table parser that shifts on odd rows | accepted — the last cell is read; cell-count warning; a `waiting:` line in context.md |
| F11 the manual-criteria row cannot be computed from the actions | accepted — computed from the round itself, `after-review` only |
| F12 half of the rule would live in `server.py` | accepted — `_stop_answer(state)`; a check that it never contradicts the actions |
| F13 shape of the answer, keys of FR-007 / FR-008, a gate that needs a push | accepted — the shape above, the keys named, row 10 |
| F14 coverage: approval, context.md, `[CI]` not resolved by the pointer test, the workflow skill, other documents naming the kinds | accepted — AC-005, T009, `[Pipeline]`, T012, T015 |
| O1 most of the value is wording; drop the server part | rebutted — the owner asked for the server to say whether to stop (fix 5); the wording alone is what failed before |
| O2 `env` used instead of starting the stack | accepted — the evidence file and its lint warning |
| O3 D-003 hurts most if wrong | settled by D-006 |
| O4 a bug only in the archive is settled by definition | accepted — F1 |
| O5 an `ask` can launder a blocking question | accepted — FR-004: tasks that read what the answer may change are tagged; the thing asked about is not done |

## Final review, round 1 — what the fix batch changed (2026-12-12)

- Q1: a defect the feature may not fix is a bug and an open question that names it; such a bug is **held** — rows 4 and 5 above, `state["held_bugs"]`, and the `bugfix` action leaves it out.
- Q2: `available_actions` offers no review and no round while a task is open, and puts `owner_decision` first whenever only the owner can move the review (cap, AWAITING-OWNER, approval, cap decision) — the same function decides both (`_owner_holds_review`).
- Q3: a question is closed by `answered D-<n>` where D-<n> is a `ruling` row; the word alone closes nothing and lint says so.
- Q4: no pipeline run for the head commit is noted for the review; a draft PR only by the PR rule of `commits.md`.
- Q5: checks for the regulated stop past the cap and, over stdio, for the cases of Q1 and Q2.
- Q6: `e2e_env: preview` needs no local stack — the environment step goes on.

## Rounds (ADR log)

> One dated section per bugfix / reopen round, appended, never edited.
