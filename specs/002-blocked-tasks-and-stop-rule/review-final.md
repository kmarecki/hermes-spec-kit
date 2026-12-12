# Final Review: Blocked tasks, scoped questions and a stop rule

> Merge-readiness review — phase 5.5, mandatory before close. One `## Round N` per run, appended, never edited. Process level P2: ≤ 80 lines per round, exceptions only.

## Round 1 — 2026-12-12 — self-review by claude (fresh context: yes) · model: claude-fable-5-2

**Verdict**: NOT READY
**Reviewed-commit**: bc35732
**Base**: origin/feat/001-phase-holds-with-bugs @ e0d8533 (stacked on feature 001)
**Counts**: CRITICAL 0 · HIGH 2 · MEDIUM 4 · checklist failures 0 · awaiting owner 5

### 1. Spec conformance

Coverage: FR 6/8 ✅ · SC 2/2 ✅ · edge cases 5/6 ✅ · acceptance: pending — one round after this review. Frozen tests unchanged (`_frozen_changed` = [], `never_failed` = []). Rows not ✅:

| ID | Requirement (short) | Verdict | Code / evidence | Why |
|----|---------------------|---------|-----------------|-----|
| FR-005 | one stop answer that never contradicts the listed actions | ⚠️ partial | `state.py:151-155`, `server.py:212-219` | Q1, Q2 |
| Edge 3 | a defect the feature may not fix = a bug plus an `ask`; the task names the `ask` | ⚠️ | `state.py:151` | Q1 — that state answers "go on" |
| FR-003 | an `ask` is open until its last cell says answered **and names the ruling** | ⚠️ partial | `artifacts.py:95` | Q3 |
| FR-008 | no pipeline run on the head commit → noted for the review, not a block | ↔ deviates | `src/references/skills/spec-kit-implement.md:149`, `CHANGELOG.md:32` | Q4 |

Contracts vs code: plan.md Design names `state["tasks"]["blocked"]` and `_open_asks`; the code has `open_tasks.blocked` and `_asks` — for the close (Current Design). T015 lists 8 files the diff does not touch (`docs/design/skills.md`, `src/skills/spec-kit/SKILL.md`, `rigor.md`, the plan / tasks procedures, `docs/design/settings.md`, …); read: none states the task format, the kinds or the next-actions fields wrongly. Unplanned behaviour: Q4.

### 2. Constitution, project rules, Security & Privacy

| Rule (source §) | Verdict | Evidence (`path:line`) |
|-----------------|---------|------------------------|
| P1 imports downwards, no new deferred import | ✅ | `test_units.py` package shape; `state.py:11-14` imports `review` at top level |
| P2 rules in registries, none in `server.py` | ✅ | `lint.py:735` (`RULES`), `state.py:128`; `server.py:224` passes the answer through |
| P3 / P4 one screen + procedure, edition in parity | ✅ | implement screen 46 lines; `test_skills.py` exit 0 (skill set 349 995 B of 350 000) |
| P5 / Principle 6 documents | ✅ except Q4 | AGENTS.md, server README, user guide, CHANGELOG, design docs read against the code |
| Security & Privacy rows | n/a — none new | the tag's reference is matched by regex against ids, never executed (`core.py:74`) |

### 3. Findings (code quality, best practice, tests)

| ID | Severity | Category | `path:line` | Finding | Fix | Task | Fix commit | Verified by |
|----|----------|----------|-------------|---------|-----|------|------------|-------------|
| Q1 | HIGH | logic | `spec-kit-mcp-server/speckit/state.py:151` | The state the procedure itself prescribes for a defect the feature may not fix (`spec-kit-implement.md:103-104`: a bug AND an `ask`, task tagged `[BLOCKED: D-###]`) answers `{"stop": false, "next": "bugfix chain for the 1 open bug(s)…"}`: the agent is sent to fix the very bug the open question is about (preflight 6: "NOT done meanwhile"), or goes on for ever. Run: T001 done, `T002 [BLOCKED: D-002]`, BUG-003 open, D-002 open `ask`. No check holds a bug and an `ask` together | A bug an open `ask` row names does not count for row 4 (or another rule the owner picks with D-007); a check for the combination | BF-001 | | |
| Q2 | HIGH | logic (FR-005 MUST) | `spec-kit-mcp-server/server.py:212-219` | `stop: true` while the same answer lists an unblocked `final_review` / `accept`: phase 5, every open `BF-###` blocked on `env` or an open `ask`, bug claimed → `stop.why` "every open task waits: … on env", `available_actions` = advance_to_close (blocked), verify, **final_review** (`accept` with the default order). Also the regulated round past the cap: stop, with `final_review` listed instead of `owner_decision`. The only "never contradicts" check is phase 4 (`test_workflow.py:136`) | Do not list the review or the round while a task is open; list `owner_decision` where row 2 stops; extend the check to phase 5 | BF-002 | | |
| Q3 | MEDIUM | data | `spec-kit-mcp-server/speckit/artifacts.py:95` | The word `answered` alone closes an `ask`: last cell `answered`, or `answered D-099` with no such row, makes the blocked task `ready` ("take the task up") and lint says only "settled". The agent can close its own blocking question with no ruling on file | open until the cell names a `ruling` row that exists; else a lint error | BF-003 (fixed with the batch) | | |
| Q4 | MEDIUM | skills | `src/references/skills/spec-kit-implement.md:149` | "no run for that commit … → the DRAFT PR now": the spec says noted for the review; `commits.md:50-53` opens a draft only when the review needs the PR and asks for a green pipeline before a PR is opened. Read after "else the push is the owner's" it can open a PR — a push — without `always_push` | "→ noted for the review (a DRAFT PR only by the PR rule of commits.md)" — no bytes added; or the owner's ruling to keep it | BF-004 (fixed with the batch) | | |
| Q5 | MEDIUM | tests | `spec-kit-mcp-server/test_units.py:384` | 12 of 14 mutants are killed, each by a named AC check. Two survive: row 2 without `at_cap` (equivalent — the message carries "Cap-decision") and row 2 without the "Cap-decision" clause — the regulated stop past the cap has no check | one check (rigor regulated, a round past the cap) — with Q2's fix | BF-005 (fixed with the batch) | | |
| Q6 | MEDIUM | skills | `src/references/skills/spec-kit-implement.md:91-97` | The Environment block does not read `e2e_env`: with `preview` (`acceptance.md:107-110` — the pipeline runs the e2e) and no `run_local`, every e2e task is `[BLOCKED: env]`, phase 4 holds and (D-006) the pipeline that would run them never starts. Behaviour the spec does not contain (FR-007 is local only) | follow-up for the owner; any wording must cut elsewhere (5 bytes left) | BF-006 (fixed with the batch) | | |

Tests: the unit checks assert the answer, not the implementation; `test_workflow.py` killed none of the 14 mutants (it checks the pass-through only). Evidence files of P2 present: `phase1-red.txt` (the checks fail before the code), `feature-green.txt` (329 / 399 / 362 — the counts of my run). No `[SEAM]`.

### 4. Devil's advocate *(optional at P2 — the objections tested by running)*

| # | Objection (concrete input / scenario that breaks it) | Author's answer | Outcome |
|---|------------------------------------------------------|-----------------|---------|
| O1 | `stop` raises, or is null / non-null in the wrong state: 35 640 combinations (12 task sets × bugs × `ask` × verdict × cap × acceptance round × both `acceptance_run` × no close / close / stamped close × Security high) through `server.get_next_actions` | 0 exceptions, 0 error answers, null exactly as row 1 says, the card always ten lines | rebutted |
| O2 | "go on" names a step the actions do not offer (review while only bugfix is offered; the close while the advance is blocked; go on at the cap) | 0 cases in the same run | rebutted |
| O3 | "stop" while something can be done | every-task-waits in phase 5 → Q2; a bug with an `ask` → Q1; the other cases are row 2 (owner / approval / cap), as the spec says "also with a bug open" | accepted → BF-001, BF-002 |
| O4 | grammar: 29 spellings and placements, the template's legend, 17 odd `ask` rows, 7 bug statuses, archive only | `[blocked:`, `ENV`, `bug-003`, a space before `]`, two tags, two references, before the id, a continuation line, `* [ ]`, an indented task → lint error; in backticks → text; `BUG-3` = `BUG-003` = `BUG-0003`; a tasks.md written from the template lints clean. Silent: `[BLOCKEDX]`, `(BLOCKED: env)`, a kind written `ask (blocking)` and a bug with an unknown status read as settled | deferred (follow-up, not required by the spec) |
| O5 | a project without the tag or the `ask` kind sees a change | base and head run on this repository's four feature folders and seven synthetic projects (all phases): `get_next_actions`, `get_feature_state`, `lint_artifacts`, `list_features` and context.md differ only by the keys `stop`, `waiting`, `open_tasks` | rebutted |
| O6 | the remapped `file.py:NNN` references point at other code | 278 references resolved: the 44 moved ones hold the same source line at base and at head; the 16 new ones name the right definitions. A few were stale before this feature (`server.py:161`, `lint.py:681`) | rebutted |
| O7 | the skills let an agent run past a stop | preflight 7 keeps every BLOCK / STOP / ASK / WAIT (read); "go on — the close" (row 9) against `spec-kit-workflow.md:42` "Never auto-close" — the close keeps its own WAIT; the close gate does not read an open `ask` (lint warning only) | deferred (follow-ups) |

### 5. Merge checklist

| # | Item | Result | Evidence |
|---|------|--------|----------|
| G1 · G5 · G6 · G7 · G8 | merges cleanly; no secrets, markers, focused tests, TODO; every file in scope | ✅ | `diff_scan` re-run at bc35732: 34 files, 0 errors, 0 warnings, behind base 0 — output:evidence/final-diff-scan.txt |
| G3 | all three suites; the CI run on the reviewed commit | ✅ | run by the reviewer: units 329 ✓, workflow 399 ✓, skills 362 ✓, each exit 0; ci:48907126268 (headSha bc35732, job `test` success, read with `gh run view` / `gh pr checks 13`; CI does not run `test_units.py`) |
| G4 · G11 · G12 | linter; dependencies; installer | n/a | no linter configured; no dependency; no installer or configuration change |
| G10 | format changes intentional and documented | ✅ | additive (tag, `ask` kind, three output keys): CHANGELOG `[Unreleased]`, server README "Blocked tasks and the stop answer"; nothing breaking, `migration.md` not needed |
| G14 · G15 | commit messages; PR description | ✅ | `git log` of the branch; draft PR #13 has what / why / how verified |
| P1 – P5 | project rules | ✅ (P5: Q4) | §2 |

Not written by the reviewer (one file only): `evidence/final-test.txt`, `evidence/final-ci.txt` — the implementer saves them; `lint_artifacts` on the feature at bc35732: 0 findings.

### 6. Outcome

- `BF-###` tasks (HIGH): BF-001 (Q1), BF-002 (Q2) — the implementer adds the two lines to tasks.md; until then lint warns that the rows name tasks not in tasks.md. ONE fix batch, then the delta round (Round 2 of `review_max_rounds: 2`).
- Follow-ups (MEDIUM — the owner chooses: defer / fix now / drop): Q3 and Q5 recommended with the batch (same functions); Q4 a wording change or a ruling; Q6 a follow-up. From §4: O4's silent spellings, O7's "Never auto-close" wording and the open `ask` at the close gate.
- Awaiting the owner: the assumptions marked `Confirm at: final-review` — D-002, D-004, D-005, D-007 (Q1 bears on it), D-008. D-003 is settled by the ruling D-006, but its cell does not say so.
- PR description: add the two findings and their fixes; the strongest objection (O1 / O2) and its answer: 35 640 states, no exception, no "go on" the actions do not offer.
