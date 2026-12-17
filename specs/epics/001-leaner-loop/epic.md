# Epic: A leaner feature loop

**Id**: 001-leaner-loop
**Tracker**: none · **Status**: broken-down · **Owner**: Krzysztof Marecki · **Opened**: 2026-12-17
**Goal**: a feature goes from the end of implementation to a merge-ready state in fewer rounds, with fewer test lines and less written paperwork, while every confirmed defect is still fixed before the merge and no human has to check correctness.
**Feature defaults**: size ≤ M

> Stage E1 of `spec-kit-epic`. An epic is a body of work in *time*: many single-spec features
> towards one goal. This file is the epic's spec: WHAT and WHY. HOW across features is
> `plan.md`; the ordered features are `features.md`; reviews append to `review.md`.

## Problem and users *(why now)*

The user is an owner who runs features through this workflow and does not check the code by hand:
"I need workflow speedup and reduce token usage, but assume taht code shoudl be self testing, because
human will nott check correctnes and will rely on spec-kit workflow".

Measured on 30 closed features of one consumer project (15 L, 13 M, 2 S; `## Evidence` below), most of
a feature's cost falls after its implementation. The fix loop after the first final review takes 32% of
active time. Tests are 1.9 lines per product line and still 23% of review findings are weak tests. A
21-minute whole-suite check ran inside every review round. 65% of commits touch only `specs/`.

## Success metrics *(post-launch, lagging — measured after the epic closes)*

Directions only, no numeric target — the owner chose "Directions only" on 2026-12-17: the size of the saving is an estimate, not a measurement. Each
is measured on the consumer project's features that close after it installs this epic, against the figures in `## Evidence`.

| Metric | Today | Target | Measured how / when |
|--------|-------|--------|---------------------|
| Final-review rounds per feature (median) | 3 | lower | rounds in `review-final.md` + archive, first 10 features closed after install |
| Acceptance rounds per feature (median) | 3 | lower | rounds in `acceptance.md`, same features |
| Share of active time from the first final review to the last code commit | 32% | lower | commit times, gaps under 2 h, same features |
| Test lines added per product line added | 1.9 | lower | `git log --numstat`, same features |
| Review findings that are weak tests | 23% | lower | classification of the findings rows, same features |
| Commits per feature that touch only `specs/` (mean) | about 20 | lower | `git log --name-only`, same features |
| Confirmed defects left open at a close | 0 | stays 0 | close documents, same features |

## Alternatives considered

| Alternative | Why not (or: why not yet) |
|-------------|---------------------------|
| Do nothing | The cap of two review rounds is already set and 18 of 30 features went past it; the cost is in what a round is asked to do, not in the number allowed |
| Lower the caps, or defer every finding below HIGH | Ships defects. The owner: "I do not want mechanical rule that all medium are followups but i do now want spiraling into loop review bugfix -e2e tests - review couple times for feature" |
| Drop test-first for test-after by the implementer | The tests then describe the implementation. The owner: "wrting tests after code was implemented by the same agent seems to crete tests that only tests actual implementation" |
| Mutation testing as the proof of test quality | It adds a run and removes none. The owner: "mutation testing does not cut implemention nor token spending" |
| Shorten the skill text | A phase loads about 30 to 60 KB of instructions, roughly a twentieth of one fresh review round |
| A discovery first | Started and dropped at the owner's word ("actualy use spec-kit epic for 002-leaner-loop"). Nothing here needs a spike before it can be planned; two unverified assumptions become `[SEAM]` probes in their feature |

## Scope

- **Appetite**: six features, all `must`, none larger than size M (the owner: "i want all 6 in epic") — a feature added later displaces a row or needs an `ED-###` that raises it

- **In**
  - **Review loop.** Findings sorted by evidence, not severity; one fix batch per round; a later round reads only that batch; who runs it stays with `final_review`.
  - **Fix paperwork.** A fix with a failing test is recorded and committed in one step; review and acceptance records ride fewer commits.
  - **Tests.** A case list per criterion; a fresh author by default; one failing run per feature at every process level; rules for where and how a test is written; a phase is done when its criteria pass.
  - **Evidence and long checks.** A script captures a command's result without the model retelling it; a check timing that runs beside the first review; a review round is the only copy of the reviewer's report.
  - **Defaults for a new project.** Lanes, a formatter as a blocking phase check, acceptance results read from the pipeline.
  - **A measurement report.** The figures of `## Evidence`, reproducible per project.
- **Out (non-goals)**
  - What the first final-review round reads, the pre-implement review, and the close: measured as productive or small (`## Evidence`).
  - The time a feature waits between agent runs (82% of elapsed). It belongs to discovery `001-headless-driver`.
  - Parallel implementation of tasks by several agents.
  - Mutation testing; a `change` mode for work smaller than a feature.
  - Any rule that raises the amount of comments in code. The owner: "just not add more comments write thant it is now".
  - A consumer project's own rules. The epic names the ones that conflict; the project amends them.
- Stakeholders / owners of a ruling: Krzysztof Marecki decides scope and accepts.

## Epic acceptance criteria *(the done-when — measurable, verifiable at the end)*

- **EAC-001** A final-review finding carries an evidence class, and a confirmed one its reproduction (an input and the wrong result, or a failing test); lint reports a finding that lacks either — Verify: feature ACs of the review-loop feature
- **EAC-002** With only unconfirmed findings open after a round, the next action offered is to defer them; a confirmed defect, at any severity and in any round, keeps the feature from closing until it is fixed — Verify: feature ACs of the review-loop feature
- **EAC-003** A round after the first names the range it read; lint reports one that does not — Verify: feature ACs of the review-loop feature
- **EAC-004** A fix that has a failing test is recorded (bug or task, plan reference) and committed with its code in one commit, and the close gate accepts it — Verify: feature ACs of the fix-paperwork feature
- **EAC-005** A plan for a feature with acceptance criteria holds a case list per criterion; lint reports a case that no test task names — Verify: feature ACs of the tests feature
- **EAC-006** A size L feature at rigor standard or regulated closes with one failing-run record for the feature and one passing run per phase — Verify: feature ACs of the tests feature
- **EAC-007** A new constitution at rigor standard or regulated proposes a fresh test author — Verify: feature ACs of the tests feature
- **EAC-008** A check with the timing `background`, started at the end of implement, shows as waiting while it runs, lets the review proceed, keeps the close gate shut until it passes, and is reported stale after a commit that touches its paths — Verify: feature ACs of the evidence feature
- **EAC-009** An evidence file written by the capture script holds the result line, the commit and the command's own output, and the gate reads it as it reads a hand-written one — Verify: feature ACs of the evidence feature
- **EAC-010** The skill set passes its size check, with the limit raised to 400,000 bytes, with every feature of the epic in place — Verify: command (`test_skills.py`)
- **EAC-011** Both installed editions (Hermes, Claude Code) carry every change and stay in parity — Verify: command (`test_skills.py`)
- **EAC-012** One feature of this repository, of size M or larger, is run through the changed workflow and closes with at most two final-review rounds and one acceptance round, or its close states why not — Verify: user, on that feature's close
- **EAC-013** A new constitution proposes lanes, a formatter as a blocking phase check and reading acceptance results from the pipeline where the repository shows they apply, and the new settings of this epic at the rigor that asks for them — Verify: feature ACs of the project-defaults feature
- **EAC-014** One command prints, for a project's closed features, the rounds, bugs, commits by kind, test and product lines and active time per stage that `## Evidence` holds — Verify: feature ACs of the loop-report feature, and the command run on this repository

## Cross-feature rules

Rules every feature in this epic must obey — the reviews check them like constitution MUSTs.

- **The floor stays.** Nothing removes the passing-run evidence, the probe per seam, one recorded acceptance round, the oracle rule or the final review (`src/references/rigor.md`).
- **A confirmed defect is never deferred by a rule.** Only the owner may defer one, in quoted words.
- **The server runs no command and stores no state.** It reads files (`AGENTS.md`, *MCP Server Integration*).
- **A new setting keeps today's behaviour when absent**, and is added the way `AGENTS.md` principle 6 describes.
- **A skill gets one line per step**; the detail goes to its reference or to a script (`AGENTS.md` principle 8).
- **`waiting` and `stop` are reused**, not replaced (`docs/adr/0011-blocked-tasks-and-the-stop-answer.md`).
- **No feature adds a rule that requires or checks comments in code.**

## Security & Privacy at epic level *("None — because …" is valid; with `compliance: baseline` no answer may stay empty — ISO/IEC 27001 A.5.8)*

| Question | Answer |
|----------|--------|
| New trust boundary, tenant path or external surface the epic introduces | None — because the epic changes instructions, lint rules and one local script; the script runs a command the project already wrote in its merge checklist |
| Personal data the epic starts to collect, display, export or log | None — because evidence files hold command output the project already saves |
| Secrets, dependencies, infrastructure the epic adds | None — because no dependency is added; the script is POSIX shell |

## Assumptions and open questions

- Assumption: a detached run behaves the same under Hermes and Claude Code — to be confirmed by a `[SEAM]` probe in the evidence feature.
- Assumption: a project's local stack can serve a background check while the reviewer runs its own checks — to be confirmed by a probe in the consumer project; the fallback is a check command that triggers a pipeline run.
- Ruled 2026-12-17 — the skill set is at 349,994 of 350,000 bytes: cut text elsewhere, or raise the limit? The owner chose "Raise the limit" (to 400,000 bytes).
- Ruled 2026-12-17 — who runs a round after the first: the same reviewer, `final_review` as today, or a new project setting? The owner chose "As final_review says". A later round therefore reads less but is not run by a cheaper reviewer.
- Ruled 2026-12-17 — the success targets: the owner chose "Directions only".

## Evidence

Thirty closed features of one consumer project, most from before its December 2026 settings. Timing covers 22 of them; tokens were not measured, and words and lines stand in for them.

| Measure | Figure |
|---|---|
| Final-review rounds per feature | mean 3.8, median 3, highest 10; 18 of 30 past the cap |
| Acceptance rounds per feature | mean 3.7, median 3, highest 9 |
| Later review rounds that re-read a fix batch | 70 of 83; 76% of their findings inside the batch; 29 found nothing new |
| HIGH findings | 21 of 27 in round 1; none later was a defect in code round 1 had read |
| Bugs caused by an earlier fix | 41 of 244 |
| Acceptance re-runs after a fix | 51 of 80 |
| Test lines per product line | 1.9; weak tests are 23% of review findings |
| Active time by stage | implement 39%, fix loop 32%, acceptance and close 14%, specify to tasks 9%, pre-implement review 6% |
| Bug log, bugfix plan and bugfix tasks commits | 12% of active time, about 4 commits per feature |
| Commits per feature | mean 32; 65% touch only `specs/` |
| Review prose per feature | 6,600 words in the final-review rounds and 8,300 in evidence reports, against 4,000 in the spec |
| Evidence per feature | mean 131 files, 6,900 lines; about 85% machine output, usually trimmed and annotated by the model |
| Pre-implement review | one round; 347 findings, 6 without a change — productive, left alone |
| Close | median 12 minutes — small, left alone |
| Waiting | 82% of elapsed time is gaps of two hours or more; 9 of 98 gaps end at a recorded owner ruling |
