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

## Round 2 — 2026-12-12 — self-review by claude (fresh context: yes) · model: claude-fable-5-2

**Verdict**: NOT READY
**Reviewed-commit**: 618fbed
**Base**: origin/initial-design @ 97c2dac (feature 001 is merged there; the merge 2372bb0 brings nothing outside `specs/` — `git diff bc35732..2372bb0 -- . ':(exclude)specs'` is empty)
**Counts**: CRITICAL 0 · HIGH 1 (Q7; Q1 and Q2 as found are fixed) · MEDIUM 1 (Q8) · checklist failures 0 · awaiting owner 5

Delta `bc35732..618fbed` outside specs: 19 files — `server.py`, `artifacts.py`, `state.py`, `lint.py`, the two test files, the implement procedure, CHANGELOG, server README, line references in 10 docs. Nothing already ✅ is re-derived. Acceptance: pending — one round after the review. This is the second code round of `review_max_rounds: 2`: with Q7 open the next step is the owner's (another fix round · defer Q7 by a ruling · accept the risk), quoted as `**Cap-decision**:` in the next round.

### 1. Spec conformance — the delta

| ID | Requirement (short) | Verdict | Code / evidence | Why |
|----|---------------------|---------|-----------------|-----|
| FR-005 | the answer never contradicts the listed actions | ⚠️ partial | `server.py:221-223` | Q7 — one family of states left, in the default order |

Frozen test file changed since RED (`test_units.py`, lint warns, `test_freeze: diff`) — read `git diff bc35732..618fbed`: 9 checks added (the held bug ×4, the word `answered` ×4, the regulated cap); two fixtures gain the `ruling` row the stricter rule asks for, one no-op `.replace` removed. No assertion is loosened and no check removed: nothing weakens a criterion. `test_skills.py` unchanged.
The fixes against "behaviour beyond the finding": the held bug (an open `ask` row that names `BUG-NNN`) and `e2e_env: preview` are the fixes Q1 and Q6 proposed, stated in plan.md "Final review, round 1"; no new key, tool or setting. One new output key, `held_bugs` (Q8).

### 2. Rules — the delta

P1 ✅ (`_held_bugs` in `artifacts.py`, `_owner_holds_review` in `state.py`; package-shape check passes) · P2 ✅ (`server.py` calls `_owner_holds_review`, holds no rule of its own beyond listing) · P3 ✅ (only the procedure changed; the screen needed no change) · P4 ✅ parity check passes · skill set 349 995 B ≤ 350 000 · P5 ✅ except the README sentence under Q7.

### 3. Findings

| ID | Severity | Category | `path:line` | Finding | Fix | Task | Fix commit | Verified by |
|----|----------|----------|-------------|---------|-----|------|------------|-------------|
| Q1 | HIGH | logic | `spec-kit-mcp-server/speckit/state.py:162-168` | fixed — a bug an open `ask` names is held: stop, task and bug listed, no `bugfix` offered | — | BF-001 | 618fbed | self-review by claude (fresh context): `targeted.py` re-run (the Round 1 case now `stop: true`, actions = the blocked advance only); `r2a.py`: held + another open bug → bugfix for 1; held alone, every task done → stop; the ask answered by a ruling → bugfix; `BUG-3` = `BUG-003`; mutants N1, N2, N3, N13 killed by AC-003 checks, N4 by the stdio check; ci:48910529897 |
| Q2 | HIGH | logic (FR-005 MUST) | `spec-kit-mcp-server/server.py:209-216` | fixed as found — no review and no round listed while a task is open; `owner_decision` listed where the owner holds the review (cap, AWAITING-OWNER, approval, cap decision). What is left in the other order is Q7 | — | BF-002 | 618fbed | same reviewer: `t2.py`, `t3.py` re-run (BF blocked on env / an `ask`: stop, actions = blocked advance + verify; regulated past the cap: `owner_decision`); fuzz 47 520 states: 0 with `final_review` or `close_feature` beside a stop, 0 with a review or round listed while a task is open, 0 "go on" naming a step not offered; mutants N7, N12 killed over stdio; ci:48910529897 |
| Q3 | MEDIUM | data | `spec-kit-mcp-server/speckit/artifacts.py:103` | fixed — only `answered D-<n>` with D-<n> a `ruling` row of the table closes a question; else it stays open and lint says why | — | BF-003 | 618fbed | same reviewer: `t3.py` and 21 spellings in `r2a.py` — `answered`, `answered D-099`, `answered D-002` (itself), a row of kind assumption or `ruling (owner)`, a ruling in another table, `answered D-0030` → still open; `Answered: D-003`, `**answered** D-3`, `answered (D-003)` → closed; mutants N5, N6, N10 killed; ci:48910529897 |
| Q4 | MEDIUM | skills | `src/references/skills/spec-kit-implement.md:150-151` | fixed — "noted for the review; a DRAFT PR only by the PR rule of commits.md"; CHANGELOG agrees | — | BF-004 | 618fbed | same reviewer: read against `commits.md:50-53` and FR-008 |
| Q5 | MEDIUM | tests | `spec-kit-mcp-server/test_units.py:406` | fixed — the regulated stop past the cap has its check; phase 5 is checked over stdio | — | BF-005 | 618fbed | same reviewer: the Round 1 survivor (N11) is now killed; 12 of 13 new mutants killed — N9 survives (nothing checks that `owner_decision` is listed when a task or bug is open in phase 5) |
| Q6 | MEDIUM | skills | `src/references/skills/spec-kit-implement.md:93` | fixed — "or e2e_env: preview (the pipeline's) → go on" | — | BF-006 | 618fbed | same reviewer: read against `acceptance.md:107-110`; byte count unchanged |
| Q7 | HIGH | logic (FR-005 MUST) | `spec-kit-mcp-server/server.py:221-223` | `stop: true` with an unblocked `accept` still listed, in the order `acceptance_run: before-review` — the value when the key is absent. (a) On the normal path, new with BF-001: every task done, the only open bug held by an open `ask`, no passing round yet → `stop.why` "everything open waits: BUG-003 on the open question that names it", actions = advance_to_close (blocked), **accept** (`r2a.py`, third case; also status reopened). (b) Off the normal path: the review held by the owner (cap, AWAITING-OWNER, approval) while the round is due → stop, `accept` listed, **no** `owner_decision` (156 fuzz states, also close-blocked). The server README now says the two "do not disagree" (`README.md:166-167`). Nothing wrong is written in these states: the agent stops while a round is on offer | in the `else` branch offer `accept` only when `stop` would not halt (no owner hold, not only held bugs), list `owner_decision` there; one check per case | BF-007 | | |
| Q8 | MEDIUM | docs | `src/skills/spec-kit-workflow.md:32` | `owner_decision` is now also listed for AWAITING-OWNER and a missing approval (a change for projects that never use the tag); the route still reads "the review cap is reached". `held_bugs` (`get_feature_state`) is in no document | reword within the byte budget (5 bytes left); name the key in the README table | BF-008 (fixed with BF-007) | | |

### 4. What was run for this round

| # | Objection | Result | Outcome |
|---|-----------|--------|---------|
| O8 | the three suites and the pipeline at the new head | units 338 ✓, workflow 402 ✓, skills 362 ✓, each exit 0; ci:48910529897 (headSha 618fbed, job `test` success); `diff_scan` against origin/initial-design: 34 files, 0 errors, 0 warnings, behind base 0 | rebutted |
| O9 | a state still raises, or stop and the actions disagree: 47 520 states (the Round 1 grid + an `ask` naming the bug open / answered / "answered" without a ruling + a second open bug; no close, close, stamped close) | 0 exceptions, null as row 1 says; the only stop with a doable action listed is `accept`: 540 states = the user's words on manual criteria (the action is that wait — not a finding) and Q7 | accepted → BF-007 |
| O10 | removing the review / round offer changed projects that never use the tag: base (feature 001) and head on 7 920 untagged states | phase, status, card, lint and context.md identical. Actions differ in 4 192: no `accept` / `final_review` while a task is open (1 080 — right: the review's own prerequisite is every task `[X]`, the round belongs to the final code; an open `BF-###` in phase 5 used to get the offer and `advance_to_close` already said "tasks not done"), `owner_decision` added or in place of `final_review` / `accept` where the owner holds the review (3 004 — Q8), order only (108) | rebutted (Q8 for the wording) |
| O11 | the remapped line references | 278 resolved against bc35732: 67 moved, all hold the same source line | rebutted |
| O12 | spellings around the held bug | `bug-003` in lower case in the `ask` row is not held (the bugfix is offered); a claimed bug or one not in bugs.md is not held; two asks naming the bug, one answered → still held | deferred (follow-up: lower case) |

### 5. Merge checklist — the delta

G1 · G5 · G6 · G8 ✅ `diff_scan` re-run at 618fbed · G3 ✅ suites run by the reviewer + ci:48910529897 · G10 ✅ CHANGELOG and README carry the held bug and the ruling rule (Q8: the key name) · G14 ✅ · P1 – P5 ✅ (§2). Not saved by the reviewer (one file only): `evidence/final-test.txt`, `evidence/final-ci.txt`; `evidence/feature-green.txt` still records the run of 00:36 (329 / 399 / 362) — the fix batch has no saved GREEN, the pipeline run is its record.

### 6. Outcome

- `BF-###` tasks (HIGH): BF-007 (Q7) — not added by the reviewer; lint warns until it is in tasks.md. The cap is reached: **the owner decides** before any further fix or review.
- Follow-ups (MEDIUM — the owner chooses): Q8; N9's missing check; lower-case bug ids in an `ask` row; from Round 1: O4's silent spellings, "Never auto-close", an open `ask` at the close gate.
- Awaiting the owner: D-002, D-004, D-005, D-007, D-008 (`Confirm at: final-review`); D-003 is now marked confirmed.

## Round 3 — 2026-12-12 — self-review by claude (fresh context: yes) · model: claude-fable-5-2

**Verdict**: AWAITING-OWNER
**Reviewed-commit**: 6470fd4
**Cap-decision**: Krzysztof Marecki — "One more fix round"
**Base**: origin/initial-design @ 97c2dac
**Counts**: CRITICAL 0 · HIGH 0 (Q7 fixed) · MEDIUM 0 (Q8 fixed) · checklist failures 0 · awaiting owner 5

No defect is left. The verdict is AWAITING-OWNER and not READY only because five assumptions are marked `Confirm at: final-review` and nobody has confirmed them (§6); a specs-only Round 4 with the owner's words turns it into READY. The cap decision is the ruling D-009 (`decisions.md:17`, read by the reviewer: user: "One more fix round"). Delta `618fbed..6470fd4` outside specs: 13 files — `server.py` (13 lines), `test_workflow.py` (+20), the workflow screen's route row, server README, AGENTS.md, line references in 8 docs. `test_units.py` and `test_skills.py` are unchanged since Round 2. Acceptance: pending — one round after the review.

### 1. Spec conformance — the delta

FR-005 ✅ — the answer and the listed actions agree in every state tried (§4). No row is left that is not ✅. The fix adds no behaviour beyond Q7: two conditions in the listing (`server.py:209-216`), no key, tool or output.

### 2. Rules — the delta

P2 ✅ (`server.py` lists; the rule is `_owner_holds_review` in `state.py` and `held_bugs` of the derived state) · P3 ✅ — the workflow screen's one row changed, 46 lines; its procedure states nothing about `owner_decision`, so there is nothing to change with it · P4 ✅ parity check passes · skill set 349 994 B ≤ 350 000 · P5 ✅ README (`held_bugs`, the sentence of Q7), AGENTS.md row.

### 3. Findings

| ID | Severity | Category | `path:line` | Finding | Fix | Task | Fix commit | Verified by |
|----|----------|----------|-------------|---------|-----|------|------------|-------------|
| Q7 | HIGH | logic (FR-005 MUST) | `spec-kit-mcp-server/server.py:209-216` | fixed — no review and no round is listed while a task is open, while the only open bugs are held, or while the owner holds the review; `owner_decision` is then listed first, in phase 4 and 5 only | — | BF-007 | 6470fd4 | self-review by claude (fresh context): `r2a.py` — the Round 2 case (every task done, the held bug alone, default order) now lists the blocked advance only; `fuzz3.py` in both modes, run by the reviewer: 26 400 open-feature states → the only stop with a doable action listed is the wait for the user's words on a manual criterion (48 states; the `accept` action is that wait), 21 120 with a close document → none; 0 stops by the owner without `owner_decision`; 0 "go on" naming a step the actions do not offer; 0 exceptions; mutants R1, R3 – R8 killed by the stdio checks; ci:48915092775 |
| Q8 | MEDIUM | docs | `src/skills/spec-kit-workflow.md:32` | fixed — the route reads "the review waits on them"; `held_bugs` is in the README's output table; the AGENTS.md row names `owner_decision` | — | BF-008 | 6470fd4 | same reviewer: read against `server.py:209-212`; `test_skills.py` exit 0 (parity, ≤ 60 lines, byte budget) |

### 4. What was run for this round

| # | Objection | Result | Outcome |
|---|-----------|--------|---------|
| O13 | the suites and the pipeline at the new head | units 338 ✓, workflow 406 ✓, skills 362 ✓, each exit 0 — the counts of `evidence/feature-green.txt`; ci:48915092775 (headSha 6470fd4, success); `diff_scan` against origin/initial-design: 34 files, 0 errors, 0 warnings, behind base 0; lint: only the known freeze warning (judged in Round 2, the file is unchanged since) | rebutted |
| O14 | the fix changed a project that never uses the tag: base (feature 001) and head on 7 920 untagged states | phase, status, card, lint, context.md identical. Actions differ in 3 672: no `accept` / `final_review` while a task is open (1 080 — right, as in Round 2); where the owner holds the review `owner_decision` is added (1 360), or stands in place of `final_review` (584) or `accept` (492) — right: the same condition makes `stop` halt, and the workflow route now says so; order only (156). Against Round 2's head: `owner_decision` is no longer listed for a **closed** feature (640 states that 618fbed got wrong and Round 2 did not report) | rebutted |
| O15 | the new conditions are unproven: 8 mutants of `held_only`, the `owner` insert and the guard | 7 killed, all by `test_workflow.py`. Survivor: `held_only` without `fixable <= 0` — nothing checks that, in the default order, a round is still offered when one bug is held and another is not | deferred (follow-up) |
| O16 | the line references moved again | 278 resolved against 618fbed: 28 moved, all hold the same source line | rebutted |

### 5. Merge checklist — the delta

G1 · G5 · G6 · G8 ✅ `diff_scan` re-run at 6470fd4 · G3 ✅ suites run by the reviewer + ci:48915092775 · G10 ✅ · G14 ✅ · P1 – P5 ✅ (§2). `evidence/final-test.txt` and `evidence/final-ci.txt` are the implementer's to save.

### 6. Outcome

- Bugs / `BF-###` tasks: none new. Q1 … Q8 are fixed (BF-001 … BF-008).
- Follow-ups for the owner, one list (default: defer): the check O15 names · a bug id in lower case in an `ask` row is not held · the fix batches rewrote `evidence/feature-green.txt` where `evidence.md` names `BF-###-green.txt` (the first run is in git) · from Round 1: the silent spellings `[BLOCKEDX]` / `(BLOCKED: env)`, "Never auto-close" in the workflow screen, an open `ask` at the close gate.
- Awaiting the owner: the assumptions D-002 (the tag instead of a fourth checkbox mark), D-004 (no stop answer before phase 4), D-005 (no guard for the tail's evidence), D-007 (what a task may be blocked on, and that only `ask` and `env` stop — now with the held bug of Q1), D-008 (the stop answer overrides no BLOCK / STOP / ASK) — confirmed or reversed, quoted, in a specs-only Round 4.

## Round 4 — 2026-12-15 — self-review by claude (fresh context: yes) · model: claude-fable-5-2

**Verdict**: READY-WITH-FOLLOWUPS
**Reviewed-commit**: 6470fd4
**Cap-decision**: Krzysztof Marecki — "One more fix round"
**Base**: origin/initial-design @ 97c2dac
**Counts**: CRITICAL 0 · HIGH 0 · MEDIUM 0 · checklist failures 0 · awaiting owner 0

Owner round, specs only: `git diff 6470fd4..HEAD -- . ':(exclude)specs'` is empty (HEAD 7e81579), so no new code is reviewed and Rounds 1 – 3 stand. Still the third code round of `review_max_rounds: 2`; the cap decision is the ruling D-009.

- **The owner's answer**, asked about the five assumptions as one list: user: "Confirm all five". Read in decisions.md: the Confirm-at cells of D-002, D-004, D-005, D-007 and D-008 now read `confirmed 2026-12-15 — user: "Confirm all five"`; the server derives no assumption still waiting.
- **Evidence for the reviewed commit**: ci:48915092775 (headSha 6470fd4, success) — recorded in `evidence/final-ci.txt`; `evidence/final-test.txt` holds the suites' run (338 / 406 / 362), the counts of the reviewer's run in Round 3.
- **Follow-ups carried to the close** (deferred, the default): a check that a round is still offered when one bug is held and another is not · a bug id in lower case in an `ask` row is not held · `BF-###-green.txt` per fix task instead of a rewritten `feature-green.txt` · the silent spellings `[BLOCKEDX]` / `(BLOCKED: env)` · "Never auto-close" in the workflow screen · an open `ask` at the close gate.
- **Noted, not judged**: the same commit changed the Date cell of the ruling D-009 from `2026-12-12T02:00:00Z` to `2026-12-12T01:45:00Z`. The words of the ruling are unchanged; why the time of a past entry was edited is not recorded — the close should say, and take such times from the server's `timestamp`.

The fix rows of Rounds 2 and 3 whose Verified-by named no run, repeated with it (nothing re-judged):

| ID | Severity | Category | `path:line` | Finding | Fix | Task | Fix commit | Verified by |
|----|----------|----------|-------------|---------|-----|------|------------|-------------|
| Q4 | MEDIUM | skills | `src/references/skills/spec-kit-implement.md:150-151` | fixed (Round 2) | — | BF-004 | 618fbed | self-review by claude (fresh context): read; ci:48910529897 |
| Q5 | MEDIUM | tests | `spec-kit-mcp-server/test_units.py:406` | fixed (Round 2) | — | BF-005 | 618fbed | self-review by claude (fresh context): mutants re-run; ci:48910529897 |
| Q6 | MEDIUM | skills | `src/references/skills/spec-kit-implement.md:93` | fixed (Round 2) | — | BF-006 | 618fbed | self-review by claude (fresh context): read; ci:48910529897 |
| Q8 | MEDIUM | docs | `src/skills/spec-kit-workflow.md:32` | fixed (Round 3) | — | BF-008 | 6470fd4 | self-review by claude (fresh context): read; ci:48915092775 |

- Acceptance: pending — one round on 6470fd4 after this review (`acceptance_run: after-review`).
