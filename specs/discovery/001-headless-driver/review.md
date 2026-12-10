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
