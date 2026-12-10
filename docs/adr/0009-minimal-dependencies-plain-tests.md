# 0009 — Minimal dependencies and plain-script tests

> **Status:** ADR — Accepted (retroactive) · **Date:** 2026-12-10 · **Deciders:** recorded by design map; original deciders unknown
> **Decided:** 2026-06-25 (`a1cf07b`, the first test script) · 2026-10-04 (`c8748de`, `mcp<2`)
> **Origin:** design map — recovered from the code, not from a feature

## Context

The server is installed on other people's machines by a shell script. `mcp` 2.x renamed `FastMCP` and broke the import in `server.py`.

## Decision

Two runtime dependencies — `mcp` pinned below 2, and `pyyaml` — and the standard library otherwise. The tests are three plain Python scripts run with `python3`, with no test framework; `test_units.py` runs even without the SDK and skips its tool-level checks.

## Alternatives considered

- Not recorded. pytest is the obvious alternative and is not used anywhere in the repository.

## Consequences

- + Nothing to install to run the unit tests; a small install on the user's machine.
- − The suites write no JUnit XML, so this project's own acceptance criteria cannot be read by `acceptance_status`.
- − A range pin, an unpinned `pyyaml`, no lock file and no audit — the constitution's stated exception to Principle 4.
- − No test selection, fixtures or reporting beyond what the scripts print.

## Evidence

`spec-kit-mcp-server/requirements.txt`, `spec-kit-mcp-server/test_units.py`, `test_workflow.py`, `test_skills.py`.

## Related

[distribution](../design/distribution.md) · `specs/constitution.md` Principles 1 and 4
