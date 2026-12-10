# 0002 — One close gate: a single list of problems behind every tool that asks whether a feature may close

> **Status:** ADR — Accepted (retroactive) · **Date:** 2026-12-10 · **Deciders:** recorded by design map; original deciders unknown
> **Decided:** 2026-12-08 (`97bc85e`, gates fail closed)
> **Origin:** design map — recovered from the code, not from a feature

## Context

Four places need the same answer: `advance_phase` from 5 to 6, `close_feature`, `get_next_actions` and the derived status. If each kept its own checks, a feature could be closed by one and open by another.

## Decision

`_gate_problems` (`speckit/review.py:392`) is the one list: tasks left, bugs not closed or verified without an oracle, failed project checks, unfrozen or never-failing tests, the acceptance round, the final review, the CI citation. All four callers read it. A close that passed is marked by a stamp line in the close document and stays closed when settings change later (`review.py:253`); a status the parser does not know blocks.

## Alternatives considered

- Not recorded.

## Consequences

- + A new condition is added in one place and applies everywhere.
- + `close-blocked` is a status of its own, distinct from a reopen.
- − The gate reads today's settings; the stamp and the `fresh=False` path exist only to keep already-closed features closed.
- − The stamp is typed into `close.md` by the agent — as trustworthy as the rest of that document, not more.

## Evidence

`speckit/review.py:392`, `speckit/review.py:253`, `speckit/state.py:63`, `server.py:304`, `test_units.py:233`.

## Related

[workflow-state](../design/workflow-state.md)
