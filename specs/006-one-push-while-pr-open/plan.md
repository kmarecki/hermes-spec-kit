# Implementation Plan: One push while a pull request is open

**Branch**: feat/006-one-push-while-pr-open | **Date**: 2026-12-29 | **Spec**: spec.md (size and security level are read there)

## Summary

`always_push` gets a third value. The rule it stands for was never written down, so the agent guessed; it gets one section in `references/commits.md`, and
the four steps that push point at it. In the server one comparison changes.

## Current Design

- **The rule** is `references/commits.md` § Pushing: a table with a row per value of `always_push` and a column for "no open pull request" and "an open one"; the
  lookup by branch (`gh`, `az`, `glab`; unknown means no push); the pipeline exception; the closing commit; unpushed commits are reported.
- **Pointers**: the commit procedure in `preflight.md`, the implement tail, the review's CI RUN step, the close and its screen.
- **Server**: `state.py` `_stop_answer` reads `true` and `until-pr` as leave to push when only a missing pipeline run shuts the gate; every other value stops for the owner.
- **Default**: the template writes `true`; without the line the push is the owner's.

## Technical Context

Python 3.12 server without stored state; Markdown skills. `_conventions()` already reads the first word of the value, so a comment after it is safe.

## Constitution Check *(advisory gate)*

No violation: no new module, key, dependency or tool. `always_push` is not a `KEY_SPECS` entry today and does not become one: it has no rigor-dependent default.

## External Seams

None: the server stays offline.

## Acceptance Test Strategy

| AC | Level | Harness | Test file | Needs | Result source |
|----|-------|---------|-----------|-------|---------------|
| AC-001 – AC-004 | command | `test_skills.py` | spec-kit-mcp-server/test_skills.py | — | output file |
| AC-005, AC-006 | command | `test_units.py` | spec-kit-mcp-server/test_units.py | — | output file |

## Design *(M / L)*

- **`src/references/commits.md`**, new section `## Pushing`: a row per value; what counts as an open pull request and how to ask by branch (`gh pr list
  --head`, `az repos pr list --source-branch`, `glab mr list --source-branch`); the pipeline exception (D-004).
- **Pointers**: `preflight.md` commit procedure gets step 4; the implement tail's PUSH and READ lines, the review's CI RUN line and the close's Finish name the section.
- **`speckit/state.py`**: a set of the values that give leave to push, used in the one place that compares with `true`. The reason says "always_push gives no leave".
- **Docs**: the template line, the server README's stop table, `user-guide.md`, `CHANGELOG.md`.
- **Rollback**: revert the merge; a project that already wrote `until-pr` then gets "the owner pushes".

## Rounds (ADR log)

> One dated section per bugfix / reopen round, appended, never edited.
