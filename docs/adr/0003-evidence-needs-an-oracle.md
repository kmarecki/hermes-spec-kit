# 0003 — Evidence needs an oracle other than the implementing agent

> **Status:** ADR — Accepted (retroactive) · **Date:** 2026-12-10 · **Deciders:** recorded by design map; original deciders unknown
> **Decided:** 2026-10-22 (`e35578d`, external oracle in every gate)
> **Origin:** design map — recovered from the code, not from a feature

## Context

An agent that implemented a change will also say that it works. A workflow whose gates accept that statement verifies nothing.

## Decision

The agent's own statement is never evidence. A bug moves `open → in-progress → claimed → verified`, and `verified` needs `**Verified-by**:` naming `user`, `ci:<run>` or `review:<other-agent>` (`speckit/core.py:66`); the implementing agent may only claim. A final review by an agent listed as an implementer is a self-review and is labelled so. A manual acceptance criterion carries the user's quoted words.

## Alternatives considered

- Not recorded.

## Consequences

- + Every closed feature names who or what, other than its author, saw it work.
- + Works across agents: the server reads implementers from history, `tasks.md` and commit trailers.
- − A solo owner must verify or run CI for each bug; a claimed bug is reported at close, not hidden.
- − The oracle is a written label; the server checks its form, not its truth.

## Evidence

`speckit/core.py:66`, `speckit/review.py:413`, `speckit/artifacts.py:142`, `src/references/evidence.md`.

## Related

[process-rules](../design/process-rules.md) · [workflow-state](../design/workflow-state.md)
