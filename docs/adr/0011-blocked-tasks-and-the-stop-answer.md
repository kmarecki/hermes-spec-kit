# 0011 — A task that cannot complete is tagged, and the server answers whether the agent may stop

> **Status:** ADR — Accepted · **Date:** 2026-12-15 · **Deciders:** Krzysztof Marecki (owner)
> **Origin:** feature `002-blocked-tasks-and-stop-rule` — rulings D-006 and D-009, assumptions D-002, D-004, D-005, D-007, D-008 confirmed by the owner

## Context

An implementing agent stopped several times during one feature. The implement skill said that a task which cannot complete means halt; a blocking question had no rule for what may go on while it is open; nothing said which step came next or when stopping was allowed. One halted task froze the whole feature, and the way out — dropping a task by a ruling — was written only in an error message of the close gate.

## Decision

1. A task that cannot complete stays open and carries one tag on its own line saying what it waits on: a bug, an open question (`ask` row of `decisions.md`), or the environment. Every other task goes on.
2. A blocking question holds only the tasks that depend on it. It is closed by a ruling that quotes the owner, never by the word "answered" alone.
3. A bug reference never stops the agent — the bugfix chain fixes the bug — unless an open question names that bug; then it waits for the answer.
4. From the implement phase on, the server gives one answer to "may the agent stop?", computed from the files alone. The listed actions never offer a step in a state where the answer is stop.
5. When everything open waits, the agent stops at once: no tail, pipeline, review or acceptance round runs for half a feature.
6. The answer overrides no stop or ask written in a skill; it only says that finishing a step is not a reason to stop.

## Alternatives considered

- A fourth checkbox mark for blocked tasks — every reader of the task pattern would have to learn it.
- Letting blocked tasks through to the review and the acceptance round with their criteria deferred — a review round is spent on a partial feature and repeated when the rest lands (rejected by the owner, D-006).
- Running the tail and the pipeline before stopping (rejected by the owner, D-006).
- Wording only, with no server answer — the wording alone is what failed.
- A stop answer in the framing phases — whether the owner confirmed a spec is not on disk.

## Consequences

- + One blocked task no longer freezes a feature; the owner sees what waits on what.
- + The agent has one place to ask what comes next, also after a context compaction.
- − A feature with a task blocked for days gets no review until the task is done or dropped by a ruling.
- − Two additive artifact formats (the tag, the `ask` kind) that lint must police; a tag the parser cannot read is an error, because a hidden task would let the phase move on.
- Follow-ups: the ones listed in the feature's close.

## Evidence

`speckit/state.py` (`_stop_answer`, `_owner_holds_review`), `speckit/artifacts.py` (`_blocked_ref`, `_asks`, `_waiting`, `_held_bugs`), `speckit/lint.py` (`_rule_blocked`), `src/references/preflight.md` checks 6 and 7.

## Related

[workflow-state](../design/workflow-state.md) · [artifacts](../design/artifacts.md) · [process-rules](../design/process-rules.md) · [0001](0001-no-stored-state.md) · [0002](0002-one-close-gate.md)
