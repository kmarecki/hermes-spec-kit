# 0008 — Lint rules and diff checks are registries of functions; server.py registers tools

> **Status:** ADR — Accepted (retroactive) · **Date:** 2026-12-10 · **Deciders:** recorded by design map; original deciders unknown
> **Decided:** 2026-12-08 (`f0af334`)
> **Origin:** design map — recovered from the code, not from a feature

## Context

The server had grown into one file in which tools, rules and parsing were mixed; adding a rule meant editing a long function.

## Decision

The logic lives in the `speckit` package, whose modules import downwards only. A lint rule is a function of the lint context added to `RULES`; a diff check is a function of the scan context added to `CHECKS`; a setting is a `KEY_SPECS` entry. Adding one changes no existing one. `server.py` registers the tools behind one guard.

## Alternatives considered

- Not recorded.

## Consequences

- + A rule can be read, tested and removed alone.
- + The package can be imported and unit-tested without the MCP SDK.
- − Not finished: `archive_feature`, `next_id`, `history_guard` and the acceptance tools still carry their logic in `server.py`, and `state` reaches `lint` through an import inside a function.
- Follow-ups: the two gaps above are listed as debt in the design docs and in project rule P1.

## Evidence

`speckit/lint.py:683`, `speckit/scan.py:256`, `speckit/settings.py:151`, `test_units.py:43`.

## Related

[integrity](../design/integrity.md) · [workflow-state](../design/workflow-state.md) · [core](../design/core.md)
