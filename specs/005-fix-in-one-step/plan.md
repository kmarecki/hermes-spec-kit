# Implementation Plan: Fix in one step

**Branch**: feat/005-fix-in-one-step | **Date**: 2026-12-21 | **Spec**: spec.md (size and security level are read there)
**Modules**: settings, integrity, process-rules, skills, artifacts

## Summary

One new profile key, `fix_commits: per-step | one`, in the merge checklist (absent = `per-step`, today). With `one`, a bug's entry, plan section, task, test and code go into one `fix:` commit, and a final-review or acceptance round is committed with the fix batch that follows it, or with the owner's answer or the close. The rule is written once in `commits.md`; the procedures point at it. A new lint rule asks every done `BF-###` task at P2 / P3 for its own failing run. The server's gate and staleness reading are unchanged — the tests prove they already read riding records the same.

## Current Design

Not yet built — see the sections below.

## Technical Context

Python 3.12 (`speckit/settings.py`, `speckit/lint.py`), Markdown (`src/references/`, `src/skills/`, `src/templates/`). No new dependency, tool or module. Tests: `test_units.py` (the key, the profile, the regulated floor), `test_workflow.py` (a one-commit fix and riding rounds in temp git projects; the lint rule over stdio), `test_skills.py` (the text). The new key follows `AGENTS.md` principle 6: a `KEY_SPECS` entry with its absent value, a test for absent and present, a commented template line, a `rigor.md` row.

## Constitution Check *(advisory gate)*

No new mechanism: the key is one more profile key; the rule is one more registry function (`RULES`, P2 of the merge checklist). No violation.

## External Seams

None — git and the files under `specs/` only, already exercised by the suites.

## Acceptance Test Strategy

The suites print checks and write no JUnit file, so every AC is `command` level, as in features 001–004.

| AC | Level | Harness | Test file | Needs | Result source |
|----|-------|---------|-----------|-------|---------------|
| AC-001 | command | two temp git projects with the same feature and the same acceptance bug — one fixes it in four commits, one in one commit (`fix_commits: one`); `get_feature_state`, `get_next_actions`, `lint_artifacts`, `close_feature` compared | `test_workflow.py` | git | checks named `AC-001 …` |
| AC-002 | command | `settings._keys()` with the key absent, `one`, `per-step`, and an unknown value | `test_units.py` | — | `AC-002 …` |
| AC-003 | command | a P2 feature with done `BF-###` tasks: with `BF-001-red.txt`, with a red file named on the line, with `no test — …`, with nothing; P1; test-after; regulated; a closed feature | `test_workflow.py` | — | `AC-003 …` |
| AC-004 | command | a temp git project: round 1 NOT READY committed in the same commit as the fix batch; round 2 READY and acceptance round 1 PASS committed in the close commit; the gate, the derived status and `close_feature` | `test_workflow.py` | git | `AC-004 …` |
| AC-005 | command | `PROFILE_TEMPLATE` per rigor; the template's commented line; `_rule_regulated_keys` with `one` under regulated | `test_units.py` | — | `AC-005 …` |
| AC-006 | command | `commits.md` holds the rule once; the implement, test, review and workflow references and the plan and tasks skills point at it; the `rigor.md` row; parity; size | `test_skills.py` | — | `AC-006 …` |

## Design *(M / L)*

**The key.** `KEY_SPECS["fix_commits"] = ("merge-checklist", ("per-step", "one"), "per-step")`. Profiles (D-002): `mvp` and `standard` → `one`; `regulated` → `per-step`. `_KEY_STRENGTH["fix_commits"] = ("one", "per-step")`, so `one` under regulated is a lint error by the existing `_rule_regulated_keys`. The phase card's keys line already prints every set key. An unknown value is already reported in `keys["invalid"]` and read as absent.

**What rides, with `one`** (`commits.md`, one table and one rule):

| Record | `per-step` (today) | `one` |
|---|---|---|
| A bug's entry (`bugs.md`) | `spec(phase-5): [feature] bug log` | rides the fix commit; a bug not fixed in this session is committed alone at its end |
| Bugfix plan section, bugfix tasks | `spec(phase-2)` / `spec(phase-3)` … bugfix … | ride the fix commit |
| The fix | `fix: [feature] BF-### - …` | `fix: [feature] BF-### - …` (one commit for a batch) |
| A final-review round | `spec(review): … final review (verdict: X)` | rides the fix batch that answers it; else the owner's answer round or the close |
| An acceptance round | `spec(phase-5): … acceptance round N` | rides the fix batch after a FAIL; else the close |

`quickfix` stays the per-fix opt-in for a `per-step` project; with `one` it is the default and needs no keyword. History on: one entry for the commit, as quickfix does today.

**The failing run of a fix (ED-010).** New rule `_rule_fix_failing_run` in `speckit/lint.py`, registered in `RULES`. For a feature without a close document, at process P2 or P3, not test-after: every done `BF-###` task needs `evidence/BF-###-red.*`, or a `*-red*` evidence file its task line names (`(red: fix-r1-red.txt)` for a batch), or `no test — <reason>` on its line. Missing → a finding naming the task (warning; error under rigor regulated). Waivable as any rule (feature 004-owner-waivers). A reopened feature (close document present) is not judged — its old fix tasks predate the rule; its new ones still follow the procedure (the spec's reopen edge case is patched to say so). The implement reference's bugfix step 1 says: capture the failing run as `evidence/BF-###-red.txt` (the capture script).

**The gate — unchanged.** A round that rides the fix commit records the commit it reviewed (before the fix), so the fix's code makes it stale, as it should. A round that rides the close or an owner's answer is in a specs-only commit after its reviewed commit, so it stays fresh (`gitstate._stale_since`). The acceptance round's `**Commit**:` is the HEAD it ran on; the close commit adds no code. AC-004 proves this rather than changing it.

**The references.** `commits.md` holds the table above and the rule. One line each points at it: `spec-kit-implement.md` (bugfix mode step 4, the quickfix note), `spec-kit-workflow.md` (the bugfix chain: with `one` the plan and tasks skills write and do not commit), `spec-kit-test.md` (the bug log; the acceptance round's commit), `spec-kit-review.md` (Commit), `spec-kit-summarize.md` (the close commit carries the riding rounds). The plan and tasks skill screens already send the bugfix commit to `commits.md`; their bugfix line gains "`fix_commits: one`: no commit". `rigor.md` gets the key's row; the merge-checklist template a commented line; `user-guide.md` its profile-keys table row; `AGENTS.md` the Git Conventions lines on bugfix sub-rounds and quickfix.

**Security answers.** The key is validated like every profile key; no new input reaches a command or a path. The record of a fix stays complete; regulated keeps `per-step`.

**Size.** About 16 files: `settings.py`, `lint.py`, three test files, `commits.md`, `rigor.md`, five procedure references, two skill screens, the merge-checklist template, `user-guide.md`, `AGENTS.md`, `CHANGELOG.md`.

## Rounds (ADR log)

> One dated section per bugfix / reopen round, appended, never edited. At close, rounds that
> pass the ADR bar become project ADRs.
