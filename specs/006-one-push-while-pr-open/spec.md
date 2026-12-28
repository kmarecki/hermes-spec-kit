# Feature Specification: One push while a pull request is open

**Feature Branch**: feat/006-one-push-while-pr-open · **Created**: 2026-12-29 · **Status**: Draft
**Size**: M — two layers (the server's stop rule; the commit rules and the procedures that push), about 12 files, no new dependency
**Input**: "add until-pr to hermes-spec-kit on its own branch using spec-kit workflow there" — after an agent, reading `always_push: true`, pushed to an open pull request in the middle of a bugfix round and started a pipeline run nobody wanted.

## User Scenarios *(mandatory)*

### User Story 1 - An open pull request gets one push (Priority: P1)

A pull request is open and work goes on: a reopened bug, review findings, close documents. Each push starts the pipeline, though the project runs its
checks locally. With `always_push: until-pr` the agent commits locally and pushes once, with the closing commit; without a pull request it pushes after
each commit, as a backup. **Why this priority:** it is the request. **Independent test:** read the rule, and follow each step that pushes to it.

**Acceptance Criteria**:
- **AC-001** (FR-001, FR-002) Given the commit rules, When an agent looks up when to push, Then one section defines `true`, `until-pr` and any other value, says that a draft counts as an open pull request, how to find out, and that not knowing means not pushing — Verify: command
- **AC-002** (FR-003) Given a project whose gate or review reads the pipeline, When a pull request is open under `until-pr`, Then the same section allows one push for the commit that pipeline must run on, besides the closing one — Verify: command
- **AC-003** (FR-004) Given the commit procedure, the implement tail, the final review's pipeline step and the close, When each reaches a push, Then it points at that section and holds no push rule of its own — Verify: command
- **AC-004** (FR-005) Given a new project, When its conventions file is made from the template, Then the line names the three values and the default is still `true` — Verify: command

### User Story 2 - The server knows the value (Priority: P1)

The close gate is shut only by a missing pipeline run. With `until-pr` the agent has leave to push for it, so the server must not stop and wait for the owner.
**Why this priority:** without it the new value reads as "the owner pushes". **Independent test:** the stop answer for each value.

**Acceptance Criteria**:
- **AC-005** (FR-006) Given the gate shut only by `ci_before_pr`, When `always_push` is `until-pr`, Then `stop` is false and the next step is to clear the gate, as with `true` — Verify: command
- **AC-006** (FR-006) Given the same gate, When `always_push` is absent, `false` or a value the server does not know, Then `stop` is true and the reason names the push as the owner's — Verify: command

## Edge Cases

- **A misspelt value** (`until_pr`) → nobody pushes: the safe side (AC-006).
- **The pull request is opened by the feature itself** (a draft at the end of implement) → from then on the branch has an open pull request.
- **The pull request was merged or abandoned** → no open pull request; push after each commit again.

## Requirements *(mandatory)*

- **FR-001**: `always_push` MUST accept `until-pr`: without an open pull request, push after each commit; with one, commit locally and push once, with the closing commit.
- **FR-002**: The push rule MUST live in one place, define every value, and say how an agent finds an open pull request. A draft counts; an unanswered question counts as open.
- **FR-003**: Under `until-pr` with an open pull request, a push for a pipeline run that `ci_before_pr: required` or `review_run: ci | pr` needs MUST be allowed, once per commit that needs it.
- **FR-004**: Every step that pushes MUST point at that rule.
- **FR-005**: The conventions template MUST name the values; the default and the meaning of existing files MUST NOT change.
- **FR-006**: The server MUST treat `until-pr` as leave to push where it decides whether to wait for the owner; every other value than `true` keeps today's answer.

## Security & Privacy *(mandatory — "None — because …" is a valid answer)*

None — because the change is a value of an existing setting; it adds no input, secret or surface. It can only reduce what is pushed.

## Success Criteria *(mandatory)*

- **SC-001**: A bugfix round on an open pull request with local checks starts one pipeline run, not one per commit.

## Out of scope

- Blocking a push technically (a git hook or a Claude Code hook): the rule is an instruction, as `always_push` is today.
- The server asking the host whether a pull request is open: it stays offline.
- Changing the value in this repository or in any consumer project, and installing the change.

## Assumptions *(scope and environment only — a question the user would decide is a `decisions.md` assumption, not a line here)*

- The agent has the host's command line (`gh`, `az`, `glab`) or the project's `pr_checks`; without one it does not know, so it does not push.
