# Implementation Plan: Phase 4 holds while a planned task is open

**Branch**: feat/001-phase-holds-with-bugs | **Date**: 2026-12-12 | **Spec**: spec.md (size and security level are read there)
**Modules**: workflow-state

## Summary

`speckit/state.py` derives phase 5 when every task is done **or `bugs.md` exists**, and `_validate_phase` checks open tasks on the way to phase 5 only when `bugs.md` is absent. Both conditions change to one rule: an open planned task (`kind == "T"` from `_parse_tasks`) keeps the feature in phase 4. With no planned task open, `bugs.md` still means phase 5, so the bugfix loop (open `BF-###` tasks in phase 5) is unchanged.

## Current Design

The phase of a feature with a `tasks.md` and no close document is decided by its planned tasks first. While a planned task (`T###`) is open the phase is 4 (implement), whether or not `bugs.md` exists (`_open_planned`, `speckit/state.py`). With no planned task open, the phase is 5 (test) when every task is done or a `bugs.md` exists — the tasks still open are then bugfix tasks (`BF-###`), worked in the bugfix loop — and 4 otherwise.

The validation of an advance to phase 5 follows the same rule: with a `bugs.md` it refuses while a planned task is open and names those tasks; without one it refuses while any task is open. Closed, reopened and close-blocked features are derived from the close document before this rule is reached.

## Technical Context

Python 3.12, `speckit/state.py` only; no new dependency, key, tool or artifact format. Tests: `test_units.py` (the derivation and the validation, called directly), `test_workflow.py` (the one check of the old rule, over stdio).

## External Seams

| Seam | Kind (DB function / HTTP contract / message / file / service) | Probe (what to query before writing the fixture) |
|------|------|------|
| none | — | — |

## Acceptance Test Strategy

| AC | Level | Harness | Test file | Needs | Result source |
|----|-------|---------|-----------|-------|---------------|
| AC-001 | command | `test_units.py` — checks whose names start with `AC-001` | spec-kit-mcp-server/test_units.py | none | `evidence/acceptance-r1-AC-001.txt` — the suite's output lines for AC-001 and its exit code |
| AC-002 | command | `test_units.py` — checks whose names start with `AC-002` | spec-kit-mcp-server/test_units.py | none | `evidence/acceptance-r1-AC-002.txt` |

## Rounds (ADR log)

> One dated section per bugfix / reopen round, appended, never edited.
