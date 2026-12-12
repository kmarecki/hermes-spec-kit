# 0004 — Acceptance tests are frozen after their failing run; a test that never failed blocks the close

> **Status:** ADR — Accepted (retroactive) · **Date:** 2026-12-10 · **Deciders:** recorded by design map; original deciders unknown
> **Decided:** 2026-10-26 (`8fb7e84`, the freeze) · 2026-12-08 (`568391b`, the failing-run record)
> **Origin:** design map — recovered from the code, not from a feature

## Context

The agent writes both the tests and the code. Nothing stops it from weakening a test until the code passes, or from writing a test that passes with no implementation at all.

## Decision

After the RED run `acceptance_freeze` records a digest of every file named on a `[TEST] [AC-###]` task and, from the result files, how often each criterion's tests failed and passed without the implementation. `test_freeze` sets what a later change means: `hash` refuses it, `diff` hands the diff to the reviewer, `off` keeps no guard. An AC whose tests passed in the failing run and never failed blocks the close.

## Alternatives considered

- Not recorded. The three `test_freeze` modes are the recorded range of strictness.

## Consequences

- + A green test means something: it was red once, and it is the same test.
- + A formatter does not trip the freeze under `diff` (the digest ignores spacing, keeps indentation).
- − Needs result files as JUnit XML or TRX; a runner that writes neither falls back to `command` criteria.
- − A legitimate test change needs a refreeze with the owner's reason.

## Evidence

`speckit/freeze.py`, `server.py:467`, `speckit/review.py:419`–`421`, `test_units.py:474`.

## Related

[integrity](../design/integrity.md)
