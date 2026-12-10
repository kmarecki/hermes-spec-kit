# Discovery review: Headless multi-model orchestration driver

> One `## Round N` per devil's advocate pass, appended. D2 rounds attack the design; the D5 round gives
> the readiness verdict. Every finding is verified against its source before it gets an outcome.
> Rounds 1–3 were held before the discovery folder existed and are recorded from the session of
> 2026-12-08 / 09; the findings are summarised, the outcomes are what was applied to `design.md`.

## Round 1 — 2026-12-08 — cycle 1 — D2 design — devil's advocate: review:claude · model: claude-fable-5-2 (the design was drafted by another model, not recorded)

Numbering follows the original review; its finding 4 was not carried into the record.

| ID | Severity | Where (§) | Finding | Verified against | Outcome | Applied in |
|----|----------|-----------|---------|------------------|---------|------------|
| F1 | blocking | §6 | Parallel worktrees take the same ADR / epic numbers and edit the same shared files at close | `speckit/core.py` (`specs` relative to the working directory), `next_id` — true | owner ruling → DD-001, DD-002: accepted risk for V1, a lint for duplicate ADR numbers | § Hazard 5 |
| F2 | blocking | §6 | Port and build locks cover only the steps the driver runs; probes, the demo and builds run inside agent turns | the implement procedure — true | owner ruling → DD-003: wrapper command and enforcement optional | § Scope of Hazards 1 and 2 |
| F3 | blocking | §2 | Nothing makes the reviewer differ from the implementer on a manual run; "different" is undefined | `rigor.md` (`final_review`), `tasks.md` `**Implemented-by**:` — partly true: the agent is already recorded, only the model is missing (the reviewer's own claim was corrected) | owner ruling → DD-004: configurable, same family allowed, recorded in artifacts not commit trailers | §2.4 |
| F5 | major | §5 | The yield step "records a request through the MCP server", but the server stores nothing | ADR 0001 — true | accept: the question goes into `decisions.md` / `review-final.md` | §5.2 |
| F6 | major | §5 | A shorthand reply is a placeholder approval; approvals need who and when | the close gate's approval rules — true | accept | §5.4 |
| F7 | major | §4 | The plan stage has owner decisions; headless it either yields constantly or decides silently | the plan skill — true | owner ruling → DD-006: headless by default, interactive on request | §4.3 |
| F8 | major | §7 | A "read-only" reviewer still has to write its round | the review skill — true | accept (refined by round 2 F3) | §7 item 1 |
| F9 | minor | §4 | A persistent implementer session across phases meets compaction and weaker resumes | — (judgement) | reject: re-weighed at the owner's request against what current models handle; the session stays persistent, and every stage resumes from committed files | §4.1 stage 3 |
| F10 | major | §2, §6 | Concrete model names in repository files put one machine's set-up into a shared repository | — (judgement) | accept in part: a project may name runners and models; a missing runner falls back to the built-in default unless that breaks `final_review` | § Hazard 3 |
| F11 | major | §7 | Hook parity has no check and no criterion | — true | accept, with DD-005: hooks per repository, a preflight refuses a runtime without its adapter | §7 item 2, DAC-08 |
| F12 | major | §8 | No criterion checks the same gate as a manual close, the saving, or the fail-closed refusal | §8 — true | accept | DAC-06, DAC-07 |

**The author's own corrections this round**: the reviewer's claim "nothing records which model implemented the feature" was wrong — `**Implemented-by**:` records the agent; corrected in F3.
**Scope sweep**: n/a
**Open after this round**: none

## Round 2 — 2026-12-09 — cycle 1 — D2 design — devil's advocate: pasted by the owner from another model (not recorded)

| ID | Severity | Where (§) | Finding | Verified against | Outcome | Applied in |
|----|----------|-----------|---------|------------------|---------|------------|
| F13 | blocking | App. A | A.1 → A.2 breaks on worktrees: a size-M spec is uncommitted in the main checkout, and a branch checked out there cannot be given to a worktree | the tasks skill's single `spec(phase-1-3)` commit; git — true | accept → DD-009: the worktree comes first (`speckit new`) | §3 Step 1, A.1–A.2, DAC-09 |
| F14 | blocking | §2.4 | The added `review_separation` key contradicts `final_review` and splits one question over two files | `rigor.md` — true (the author's own addition in round 1 was wrong) | accept → DD-009: one key, `final_review`, with two new values | §2.4 |
| F15 | blocking | §7 | "Read-only by a tree check" rejects every pre-implement review and misses side effects outside the tree | the review skill — true | accept: three limits for a review turn | §7 item 1 |
| F16 | major | App. A | A.7 contradicts PR-triggered CI and `always_push: false`; the close documents are finalised before the approved patches | oesgpoint `specs/merge-checklist.md`, `git-conventions.md` — **partly false**: the finding assumed `review_run: pr` / `always_push: false`; the project has `review_run: local`, `always_push: true`, `ci_before_pr: required` | accept in part: stage 6 follows the project's keys; A.7 is written to the real settings; the close documents are finalised after the approval | §4.1 stages 6–7, A.7 |
| F17 | major | §7, §8 | The guard criterion tests writes only; the licensed-data rule is a read block | oesgpoint `CLAUDE.md` rule 8 — true | accept: read-protected and write-protected paths | §7 item 2, DAC-08 |
| F18 | minor | §4, §2, §5 | Sync mode contradicts Hazard 5; a per-task model override inside a phase is undefined; a shorthand approval should be echoed before it is recorded | the design — true | accept: merge-only sync; per-task routing moved to V2; `[Y/n]` under regulated | §4.1 stage 4, §2.1, §5.4 |

**The author's own corrections this round**: `review_separation` (added in round 1) and "read-only by verification" (round 1 F8) were replaced.
**Scope sweep**: per-task model routing → V2: §2.1, §2.2, § Hazard 3, the V1 scope table.
**Open after this round**: none

## Round 3 — 2026-12-09 — cycle 1 — D2 design — devil's advocate: pasted by the owner from another model (not recorded)

| ID | Severity | Where (§) | Finding | Verified against | Outcome | Applied in |
|----|----------|-----------|---------|------------------|---------|------------|
| F19 | major | §2, §6, §8 | Items moved to V2 are still described as active (the global build cap in a V1 criterion, the global config in §2 and §6) | the V1 scope table — true | accept → DD-010: marked V2 in place | §1 goal 4, §2, § Hazards 2–3, DAC-02 |
| F20 | major | § V1 Scope | The driver "runs over `get_next_actions`", which is not shaped for a driver | `server.py` `get_next_actions` — partly true: it returns structured `action` entries, not prose, but has no entry for the tail, a fix batch, a pause or "done" | accept: one new typed next step | § V1 Scope (prerequisite) |
| F21 | minor | App. A, §3 | A.7 should use `review_run: pr` for oesgpoint; `speckit new` should also cover bugfix and reopen | oesgpoint `specs/merge-checklist.md` — the first half is **false** (`review_run: local`); the second true | reject the first half (evidence: the project's own settings); accept the second | §3 Step 1 (`--bug`, `--reopen`) |

**The author's own corrections this round**: none
**Scope sweep**: done as F19.
**Open after this round**: none

## Round 4 — 2026-12-09 — cycle 1 — D2 design — devil's advocate: review:claude · model: claude-fable-5-2 (the author's own readiness pass — not an independent round)

| ID | Severity | Where (§) | Finding | Verified against | Outcome | Applied in |
|----|----------|-----------|---------|------------------|---------|------------|
| F22 | major | §3, §8 | `ps` shows cost and a criterion reports tokens, but cost is V2 | the V1 scope table — true | owner ruling → DD-011: no cost; model, tokens and run time per phase | §3 Step 2, DAC-06 |
| F23 | minor | §3, §4, §6 | V2 leftovers: `hermes send`, "spend cap exceeded", `speckit slot` | the V1 scope table — true | accept: marked V2 | §3 Step 2, §4.2, § Scope of Hazards 1 and 2 |
| F24 | minor | §5 | The pause is read from `get_next_actions`, against the scope section | § V1 Scope — true | accept | §5.2 |
| F25 | minor | §6 | Hazard 1 promises first-come-first-served; a plain file lock does not | — true | accept: no order promised | § Hazard 1 |
| F26 | major | §4 | Acceptance is called a zero-token driver step, but a manual criterion needs the owner's words; the CI commands are not in the server | `acceptance.md`, `merge-checklist-template.md` (`ci_jobs`, `ci_status`) — true | accept: a manual criterion pauses; the driver reads the project's CI keys | §4.1 stage 6 |
| F27 | major | §7 | "Restores the tree" after a rejected review round is destructive and has no method | — true | owner ruling → DD-012: save the stray changes, restore only those paths, one retry | §7 item 1 |

**The author's own corrections this round**: "rejected round" was the wrong name for a review turn that broke its limits; a review with findings goes to the fix path (§7 item 1).
**Scope sweep**: cost figures and budgets → V2: §2.2, § Hazard 3, §9.
**Open after this round**: none — the remaining gaps are unknowns and paper exercises, sorted in `spikes.md`.

## Round 5 — 2026-12-10 — cycle 1 — D5 readiness — devil's advocate: review:claude · model: claude-opus-5-5 (a fresh-context sub-agent; the design was written by claude-fable-5-2)

**Verdict**: NOT-READY

Is this enough to start an epic — what would the first feature have to invent? Not yet. The spikes hold (the reviewer found no spike whose consequence is wrong apart from F37 and F38); the weak part is the paper exercise the epic depends on most, the *Rules of the next step*: two of its rows read records that do not exist, its loops stall at an owner answer, a NOT READY verdict, a red tail or a stopped acceptance round, and `done` hides a reopen. The first feature would have to invent the owner-question format and how `reply` closes it, the pre-review record, who turns a NOT READY verdict into bugs or tasks, the routes out of a red tail and a stopped acceptance round, where push approval and conflicts are recorded, the close-approval marker, the `final_review` predicate under regulated (an ADR), the roles for test author, devil's advocate and closer, the driver's own commits, and feature-number allocation. **Riskiest assumption** (reviewer): that a headless model reliably writes the decisions row instead of deciding — SP-003 ran one turn per model, and its protocol contradicts today's rule (`preflight.md` §6: no human → an assumption). **Strongest case against V1 as designed**: the cost is in the prerequisites (new record kinds, gate and lint rules, skill changes, an ADR 0003 amendment), each of which also changes the manual workflow (ADR 0002).

| ID | Severity | Where (§) | Finding | Verified against | Outcome | Applied in |
|----|----------|-----------|---------|------------------|---------|------------|
| F28 | blocking | § V1 Scope rules, rows 2, 4 | The rules read an `AWAITING-OWNER` row in `decisions.md` and a feature `review.md`; neither exists — decisions have the kinds assumption / ruling / reversed and blocking questions never wait there; the pre-implement review writes a report | `decisions-template.md` (Kinds; "Blocking questions … never wait here"), `preflight.md` §6, `commits.md` ("review (pre) — review report"), `core.py` `TRACKED_ARTIFACTS` — true | accept → cycle 2: the missing records listed as prerequisites (a decisions kind for an owner question, the pre-review record) | cycle 2 |
| F29 | blocking | rules row 2; §3 Step 3 | After `reply` the latest final-review verdict stays AWAITING-OWNER until a reviewer appends Round N+1, and no row starts it; how an answered decisions row stops matching is unstated — a `wait_human` loop | `review.py` ("append a specs-only Round N+1") — true | accept → cycle 2 | cycle 2 |
| F30 | blocking | §7 item 1 vs rows 6, 8 | The final review turn may write only `review-final.md` and `evidence/final-*`, but the review skill turns blocking findings into bugs or `BF-###` tasks and appends history — the turn is invalid or row 6 never fires; a red tail has no row; SP-003's `context.md` is not an allowed write | `src/skills/spec-kit-review.md` step 8, step 4; SP-003 — true | accept → cycle 2 | cycle 2 |
| F31 | major | rules rows 9–10 | Under `after-review` (the profile default) a manual criterion without the owner's words is already an acceptance problem, so row 9 always wins and row 10 is unreachable; acceptance STOPPED and the round cap have no row; "rows 2, 5 and 10 are the only pauses" ignores `always_push: false` and a sync conflict, which leave no record | `review.py` `_acceptance_problem`, `settings.py` `_PROFILE_COMMON` — true | accept → cycle 2 | cycle 2 |
| F32 | major | rules row 1 | `done` keyed on the gate stamp: a reopened feature (stamp plus an open bug) returns `done`; a crash after the close commit returns `done` with the PR never opened | `state.py` (open bugs → `reopened` before the stamp) — true | accept → cycle 2: key on the derived status; make the PR state derivable | cycle 2 |
| F33 | major | §2.4 | The new `final_review` values sit inside a linear strength order that makes anything below `other-agent` a regulated lint error, contradicting "under regulated the owner may write other-model"; `other-agent` can pass with the same model on both runtimes; ADR 0003 names `review:<other-agent>` as the oracle; enforcement is lint today, not the gate | `lint.py` `_KEY_STRENGTH`, ADR 0003 — true | owner ruling → DD-017: amend ADR 0003; each value a rule of its own; the gate enforces it under regulated only | cycle 2 |
| F34 | major | §2.5 vs the typed step | `closer` is a runner role but not a step role, and row 12 gives `close_finalize` to the implementer; no role for `test_author: fresh / other-agent` or the P3 devil's advocate by a different agent | `rigor.md` (test_author, devil's advocate rows) — true | accept → cycle 2 | cycle 2 |
| F35 | major | scope table | V1 work with no SC row: the driver-owned push / PR / CI, the tail executor, review-turn limits with save-and-retry (DD-012), the orphan sweep, the credential preflight, and the `speckit/` prerequisites (typed step, recorded facts, the placeholder-approval rule, the yield protocol in skills) — the hand-off coverage check cannot see them | design.md § V1 Scope, §4.1, §7 — true | accept → cycle 2 | cycle 2 |
| F36 | major | §8 | No criterion for SC-07 (usage limits — cannot be shown on demand without a stub runner) or SC-08; none for `stop`, `clean`, `logs`, `--plan interactive`, `--bug`, `--reopen`; DAC-06 compares with a manual baseline the log never records | design.md §3 Step 2 ("a phase run in a session the driver did not start is not in the log") — true | accept → cycle 2 | cycle 2 |
| F37 | major | DAC-02 | "the lock is released when a worker dies" contradicts SP-007 and Hazard 1 (an orphaned command keeps the lock on purpose) | SP-007 — true | accept → cycle 2: released after the sweep | cycle 2 |
| F38 | major | §7 item 2, DAC-08 | The claim that Hermes's built-in search honours the ignore file was never run | SP-006 "Not covered" — true | accept → cycle 2: a spike, or DAC-08 narrowed to Claude Code | cycle 2 |
| F39 | major | §6, §7 | Accepted risks without owner or date: lock order, read protection bypassed by tree walks and scripts, no read protection in interactive Hermes, logins in files; Hazard 5 says 2026-12-09, DD-001 is 2026-12-08 | design.md — true | owner ruling → DD-018, DD-019, DD-020, DD-021: all four accepted for V1 | cycle 2 |
| F40 | major | — | No section says which commits the driver makes (reply rows, acceptance rounds, the tail record, the sync merge, `Implemented-by`), their messages, or how they meet `history_guard` and lint | `commits.md` — true | accept → cycle 2 | cycle 2 |
| F41 | minor | rules row 8 | The "tail record" duplicates `evidence/tail-<lane>.txt` and `final-check-<name>.txt`, which lack only the commit | the implement procedure — true | accept → cycle 2: add the commit to the existing files | cycle 2 |
| F42 | minor | §2.5 | `→ lock=` on a lane line becomes part of the command; on a check line today's parser marks the check invalid; `runners`, `locks` and the protected-path lists are blocks, not scalar keys | `settings.py` lanes and checks parsers — true | accept → cycle 2: name the parser change | cycle 2 |
| F43 | minor | §1, §2.1, §2.2 | Leftovers: goal 3 promises shared global limits (V2); "project turn budgets" (turn caps are V2); the per-feature override is in "spec.md / tasks.md" in §2.1 but only tasks.md in §2.5, which does not exist at the plan step | design.md — true | accept → cycle 2: scope sweep | cycle 2 |
| F44 | minor | Hazard 5 | "Spec numbers come from the tracker" does not hold for a project without a tracker — specify takes the next local number, so two worktrees take the same one | `spec-kit-specify` procedure ("with the next number") — true | accept → cycle 2: `speckit new` allocates the number | cycle 2 |
| F45 | minor | §3, §7 | Implementation detail against the brief's non-goal: file paths, state directories, a function name, the guard's path algorithm | judgement | accept in part → cycle 2: kept where it is a constraint the features must meet, moved to a "constraints for features" list otherwise | cycle 2 |

**The author's own corrections this round**: the *Rules of the next step*, written in this cycle by the author, are where most findings fall; "the two facts the files do not record" was an undercount (F28, F41).
**Open after this round**: F28–F30 blocking, to be settled in cycle 2 (DD-016); F33 and F39 ruled (DD-017 … DD-021).

## Round 6 — 2026-12-10 — cycle 2 — D2 design — devil's advocate: review:claude · model: claude-opus-5-5 (a fresh-context sub-agent, reviewing commit 2194501)

**Round 5 findings after the revision**: settled — F34, F35, F37, F39, F41, F42 (F38 by SP-011); partly — F28, F29, F30, F33, F36, F40, F43 (goal 1 still says "cross-model"), F44, F45; not settled — F31, F32. The revision fixed the bookkeeping (roles, scope rows, risks, parsers, DAC-02); the rules table still fails four of eight walks.

| ID | Severity | Where (§) | Finding | Verified against | Outcome | Applied in |
|----|----------|-----------|---------|------------------|---------|------------|
| F46 | blocking | rules rows 4, 5, 8 | Answering a pause does not end these rows: the cap is read from the latest round (`at_cap`), a refreeze ruling leaves the round STOPPED, and nothing marks a `[DEMO]` task done after `reply` — each row matches forever | `review.py` `_final_review` (`at_cap` from the latest verdict) — true | accept: the `question` row becomes the only pause row; each kind of answer maps to its next step | cycle 2, pass 2 |
| F47 | blocking | rules row 1 | A reopened feature reads `done` right after its fix turn: a `claimed` bug is not open, and the stamp check looks only at the latest verdict, tasks and acceptance result — no re-review, no new acceptance, no second close; rows 14–15 accept the first cycle's approval | `state.py` (`open_bugs` = open / in-progress), `review.py` `_gate_stamped` — true | accept: a reopen cycle is recognised (the close stamp's commit older than a later code commit); approvals must be newer than the latest review round | cycle 2, pass 2 |
| F48 | major | rules row 1 | `closed` is derived whenever a close document exists and the gate is clean — without the stamp or a commit — so a crash after `close.md` is written gives `done` | `state.py` (closed_on_disk branch) — true | accept: `done` needs the stamp and a committed close document | cycle 2, pass 2 |
| F49 | major | rules rows 12–13 | Under `after-review` an unconfirmed manual criterion keeps the round from PASS, so acceptance stays due and row 12 always wins — row 13 is unreachable; under `before-review` manual criteria go to the final review's owner rows, not the loop | `acceptance.md` §5 ("`after-review`: … unconfirmed `manual` also keep it from PASS") — true | accept | cycle 2, pass 2 |
| F50 | major | rules rows 11–12 | Two unbounded loops: a NOT READY verdict that leaves no bug or task (a check that cannot run, a deviation awaiting the owner) re-runs the review on the same commit, and those rounds do not count toward the cap; a red tail → bug → fix → red tail has no stop | `review.py` `_code_rounds` (a round on an unchanged commit does not count) — true | accept: nothing to fix → a pause; the same lane red twice → a pause | cycle 2, pass 2 |
| F51 | major | rules table | Gate problems no row owns — tests not frozen, a test that never failed, a verified bug without Verified-by, a missing `ci_before_pr` citation, an unknown bug status — leave every task done and both rounds fresh with no step | `review.py` `_gate_problems` — true | accept: a last row for any gate problem no row owns, and a test that maps each gate message to a row | cycle 2, pass 2 |
| F52 | major | rules row 14; §4.1 stage 7 | No step drafts the close-approval list; the closer appears only after the approval | design.md — true | accept: a `close_draft` step by the closer | cycle 2, pass 2 |
| F53 | major | rules table, commit table | Push, the draft PR and CI lost their place: only `done` publishes, but `commits.md` opens a draft PR after the tail when `review_run: pr`, and the review's CI run needs a pushed branch the reviewer may not push | `commits.md` ("a DRAFT PR is opened at the end of implement, after the tail") — true | accept: the remote actions are named in the `tail` and `accept` payloads; the PR is opened in one place | cycle 2, pass 2 |
| F54 | major | §2.4 | Labels and ids: a round by the implementing agent is labelled `self-review`, so a Sonnet review of Opus work (both `claude`) fails; the family prefix `o*` matches `opus-5.5`; `KEY_SPECS` and the bug oracle of ADR 0003 are not covered | `evidence.md`, `lint.py` (self-review label), design.md §2.4 — true | accept: canonical provider/model ids written by the runner, anchored prefixes, the labels redefined, the ADR amendment extended to bug verification | cycle 2, pass 2 |
| F55 | major | DAC-03, SC-11 | Both say the close gate refuses, without "under regulated"; §2.4 says standard keeps a lint warning | design.md — true | accept | cycle 2, pass 2 |
| F56 | major | rules row 7 | "No round for the current tasks" is undefined; BF lines and the bugfix chain edit `tasks.md`, so a pre-review could fire mid-bugfix; an open CRITICAL does not stop row 10 | the review procedure (pre-implement mode needs no implementation code) — true | accept: current = the tasks of the spec commit, BF lines excluded; an open CRITICAL → a question | cycle 2, pass 2 |
| F57 | minor | §7 item 1 | The allowed-write list is not "the Review row, nothing more": it adds `context.md`, history and question rows and drops approved spec / plan patches | the workflow skill's write table — true | accept: the write table changes too (SC-13) | cycle 2, pass 2 |
| F58 | minor | commit table | Scopes do not match `commits.md` (no `spec(decisions)`; regen is `chore: [feature] regenerate`); tail evidence cannot ride the reviewer's commit; `close_finalize` has no row | `commits.md` — true | accept | cycle 2, pass 2 |
| F59 | minor | rules notes | Push approval, credentials and sync conflicts written as owner questions contradict `preflight.md` §6 ("process logistics are never asked") and would fill the change record's rulings | `preflight.md` §6 — true | accept: logistics pauses live in the run record and the notification, not in `decisions.md` | cycle 2, pass 2 |
| F60 | minor | rules row 5 | "a fix that needs a spec change" and "a run that cannot execute" are judgements, not file states; the accept step logs bugs, so it is not a zero-token driver step | `acceptance.md` §6 — true | accept: the accept turn writes a question for those | cycle 2, pass 2 |
| F61 | minor | the typed step | One `role` field, but rows name two roles; the flags list four of six roles | design.md — true | accept | cycle 2, pass 2 |
| F62 | minor | Hazard 5 | The number scan misses branches without a worktree | — true | accept: scan every ref | cycle 2, pass 2 |
| F63 | minor | rules notes | `reply` writing into an existing acceptance round contradicts "rounds are appended, never edited" | `acceptance-template.md` — true | accept: the owner's words are a new round on the same commit | cycle 2, pass 2 |

**The author's own corrections this round**: the cycle-2 rules table (written by the author) is where F46–F53 fall; "row 13 after row 12 on purpose" had first-match backwards (F49).
**Open after this round**: F46, F47 blocking — a second pass of cycle 2 rewrites the rules table and proves it with a written walk-through of each case.
