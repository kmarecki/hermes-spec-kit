# 0001 — The server keeps no state; the files under specs/ are the only truth

> **Status:** ADR — Accepted (retroactive) · **Date:** 2026-12-10 · **Deciders:** recorded by design map; original deciders unknown
> **Decided:** 2026-10-22 (`a6b83f9`, the v3 server)
> **Origin:** design map — recovered from the code, not from a feature

## Context

The v2 server persisted `specs/.spec-kit/state.json`. It was a second source of truth beside the artifacts: in one deployment 30 of 34 features were out of sync with their files, and the file collided on every merge (`spec-kit-mcp-server/server.py:4`).

## Decision

Every tool call derives the feature's phase and status from the files under `specs/<feature>/` at that moment. The server stores nothing; `advance_phase`, `close_feature`, `reopen_feature` and `update_artifact` check and report. The files the server does write (`context.md`, history entries, the freeze record, archives) are artifacts in the consumer's repository, not server state.

## Alternatives considered

- **A persisted state file (v2)** — rejected because it drifted from the artifacts and conflicted on merge.

## Consequences

- + Two agents, two branches or two worktrees can never disagree with the server about a feature.
- + Nothing to migrate, back up or repair.
- − Every call re-reads and re-parses the files; accepted under the constitution's Principle 8.
- − What cannot be read from a file cannot be known: a fact must be written into an artifact to count (the gate stamp in `close.md` is the example).

## Evidence

`spec-kit-mcp-server/server.py:4`, `speckit/state.py:41`, `speckit/core.py:13` (the legacy file is only detected), `test_workflow.py:90`.

## Related

[workflow-state](../design/workflow-state.md) · [system](../design/system.md)
