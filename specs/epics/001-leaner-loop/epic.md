# Epic: A leaner feature loop

**Id**: 001-leaner-loop
**Tracker**: none · **Status**: reviewed · **Owner**: Krzysztof Marecki · **Opened**: 2026-12-17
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

- **Appetite**: seven features (the owner, 2026-12-18: row #8 and the measured-size rule dropped; the certain rows #6, #4, #2, #7, #9 first), all `must`, none larger than size M — six at first (the owner: "i want all 6 in epic"), eight after review round 1 split two rows, folded one and added one (the owner, 2026-12-17: "yes apply all") — a feature added later displaces a row or needs an `ED-###` that raises it

- **In**
  - **Review loop.** Findings sorted by evidence; an unconfirmed finding outside the fix batch is not raised in a later round; an unconfirmed CRITICAL, HIGH or security finding is never deferred by default; a fix searches for siblings. (A later round already reads only the fix commits, and findings already go into one fix batch — review round 1, F3.)
  - **Fix paperwork.** A bug from an acceptance failure or the user is recorded and committed with its fix in one step; every fix shows its test failing first; a review or acceptance record needs no commit of its own (EAC-023).
  - **Tests.** A case list per criterion; a fresh author by default; one failing run per feature where one is asked today (P2, P3); rules for where and how a test is written; a phase is done when its criteria pass.
  - **Evidence and long checks.** A script captures a command's result without the model retelling it; *(the check timing that runs beside the first review is dropped — the owner, 2026-12-18)*; the review round is the only copy of the reviewer's report (EAC-022; left out in review round 1, put back by the owner, 2026-12-18).
  - **Defaults for a new project.** Folded into the features that add each setting (review round 1): the constitution already proposes a test author, a formatter check and lanes.
  - **Ceremony follows the measured change.** Owner confirmations cost no review round; size is derived again from the diff at the end of implement; a shorter list of required artifacts and shorter templates for a small change; review depth follows risk, not size. *(The size and review-depth parts are dropped — the owner, 2026-12-18.)*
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
- **EAC-002** With only unconfirmed MEDIUM findings open after a round, the next action offered is to defer them; an unconfirmed CRITICAL, HIGH or security finding is never offered for deferral — the owner rules, or the next round confirms or refutes it; a confirmed defect, at any reported severity and in any round, keeps the feature from closing until it is fixed — Verify: feature ACs of the review-loop feature
- **EAC-003** In a round after the first, an unconfirmed finding names a place inside the commits since the last reviewed commit, or is carried over by its id from an earlier round (ED-009); lint reports one that does neither — Verify: feature ACs of the review-loop feature
- **EAC-004** A bug's fix is recorded (bug entry, plan reference, task) and committed with its code in one commit where the project's setting says so, and the close gate accepts it; at a process level that asks for a failing run today (P2, P3), a fix whose test has no failing run of its own is reported by lint — Verify: feature ACs of the fix-paperwork feature
- **EAC-005** A plan for a feature with acceptance criteria holds a case list per criterion; lint reports a case that no test task names — Verify: feature ACs of the tests feature
- **EAC-006** A feature at a process level that asks for a failing run today (P2, P3) closes with one failing-run record for the feature and the passing runs its level asks for today; P1 and test-after features are asked for nothing new — Verify: feature ACs of the tests feature
- **EAC-007** A new constitution at rigor standard or regulated proposes a fresh test author — Verify: feature ACs of the tests feature
- **EAC-008** *(withdrawn with row #8 — the owner, 2026-12-18: "drop 8 and 10")* A check with the timing `background`, started at the end of implement, shows as running in its own state, outside `waiting`, so the stop answer never stops on it (ED-011), lets the review proceed, keeps the close gate shut until it passes, and is reported stale after a commit that touches its paths; the check reader knows the running state and does not report it as an unreadable result, and a round's verdict is written only after every running background check has finished (review round 3, H3, H4) — Verify: feature ACs of the evidence feature
- **EAC-009** An evidence file written by the capture script holds the result line, the commit and a summary of the command's output inside the evidence size limit, and the gate reads it as it reads a hand-written one — Verify: feature ACs of the evidence feature
- **EAC-010** *(withdrawn in review round 1, F8 — raising the limit makes it pass by definition; the raise stays as ED-001)* The skill set passes its size check, with the limit raised to 400,000 bytes, with every feature of the epic in place
- **EAC-011** Both installed editions (Hermes, Claude Code) carry every change and stay in parity — Verify: command (`test_skills.py`)
- **EAC-012** The last feature of the epic is run with every earlier one installed and closes with at most two final-review rounds that reviewed code and one acceptance round; if the epic stops early, the last row built is the trial — Verify: its `review-final.md` and `acceptance.md`, and the loop report
- **EAC-013** A new constitution proposes each new setting of this epic at the rigor that asks for it — Verify: feature ACs of each feature that adds a setting
- **EAC-014** One read-only server tool reports, for a project's closed features, the rounds, bugs, commits by kind, test and product lines and active time per stage that `## Evidence` holds, and names the source of each figure: rounds, bugs and lines always (lines from the feature's merge or squash commit); the timeline where a history or change record was kept; commits by kind from the close document's facts (EAC-021) or from the feature's branch while it exists. A feature without a source for a figure is listed with "no timeline" or "branch gone", not left out (review round 3, H1) — Verify: feature ACs of the loop-report feature, and the command run on this repository *(amended 2026-12-18 in feature 003's pre-implement review: active time per stage is not reported — measured from commit gaps it read 11 minutes for feature 001 and 0 for a one-commit design; the owner: "Drop active time")*
- **EAC-015** The final-review procedure names the test-writing rules, and a round records a test that breaks one as a finding — Verify: feature ACs of the test-rules feature
- **EAC-016** Where the latest final-review round is AWAITING-OWNER only for assumptions (`Confirm at: final-review` rows of `decisions.md`, which the server already parses), the gate accepts it once every row is settled there, without another round; a round that needs `Approved-by` or rules on a deviation is unchanged — Verify: feature ACs of the measured-ceremony feature
- **EAC-017** *(withdrawn — the owner, 2026-12-18: the measured-size rule is dropped, and review depth by risk with it)* At the end of implement the server reports the size the diff shows beside the size the spec declared, and the stages after it follow the one the diff shows; a change in a path the project marks as risky keeps the full first review round whatever its size *(open — review round 2, F2 to F5: the measure of size is not defined, the declared size governs through implement, and the risky paths are the existing `trigger_paths`; not specified before the owner rules)* — Verify: feature ACs of the measured-ceremony feature
- **EAC-018** `src/references/sizing.md` names the artifacts a size S feature no longer needs, and such a feature closes without them; rigor regulated keeps its change record — Verify: feature ACs of the measured-ceremony feature
- **EAC-019** A fix task records where the same defect was searched for elsewhere, and the fix procedure asks for that search — Verify: feature ACs of the review-loop feature
- **EAC-020** A phase's done-when names the criteria that pass, and lint warns on a phase of one or two tasks — Verify: feature ACs of the test-rules feature
- **EAC-021** The close writes the feature's commit counts by kind into the close document's facts, before a squash merge removes the commits, and the loop report reads them — Verify: feature ACs of the loop-report feature
- **EAC-022** A final-review round is the one place the reviewer's report is written: the procedure asks for no second copy, and a round's evidence files hold command output only — Verify: feature ACs of the evidence feature
- **EAC-023** A review round or an acceptance round is committed with the fix batch that follows it or with the close, not in a commit of its own, and the gate reads it the same — Verify: feature ACs of the fix-paperwork feature

## Cross-feature rules

Rules every feature in this epic must obey — the reviews check them like constitution MUSTs.

- **The floor stays.** Nothing removes the passing-run evidence, the probe per seam, one recorded acceptance round, the oracle rule or the final review (`src/references/rigor.md`).
- **A confirmed defect is never deferred by a rule**, and neither is an unconfirmed CRITICAL, HIGH or security finding. Only the owner may defer one, in quoted words; lint checks the quote.
- **Every fix shows its own test failing first**, at the process levels that ask for a failing run today (P2, P3); P1 and test-after are asked for nothing new (review round 2, F8).
- **Where the toolkit already has a rule, a feature points at it** and does not state it again.
- **The server runs no command and stores no state.** It reads files (`AGENTS.md`, *MCP Server Integration*).
- **A new setting keeps today's behaviour when absent**, and is added the way `AGENTS.md` principle 6 describes.
- **A skill gets one line per step**; the detail goes to its reference or to a script (`AGENTS.md` principle 8).
- **`waiting` and `stop` are reused**, not replaced (`docs/adr/0011-blocked-tasks-and-the-stop-answer.md`). *(Row #8 is dropped, so no feature of the epic touches them now.)*
- **No feature adds a rule that requires or checks comments in code.**

## Security & Privacy at epic level *("None — because …" is valid; with `compliance: baseline` no answer may stay empty — ISO/IEC 27001 A.5.8)*

| Question | Answer |
|----------|--------|
| New trust boundary, tenant path or external surface the epic introduces | None — because the epic changes instructions, lint rules and one local script; the script runs a command the project already wrote in its merge checklist |
| Personal data the epic starts to collect, display, export or log | None — because evidence files hold command output the project already saves |
| Secrets, dependencies, infrastructure the epic adds | None — because no dependency is added; the script is bash, like the two existing scripts (corrected in review round 3, H5: the first version said POSIX shell) |

## Assumptions and open questions

- *(Moot — row #8 dropped, 2026-12-18.)* Assumption: a detached run behaves the same under Hermes and Claude Code — to be confirmed by a `[SEAM]` probe in the evidence feature.
- *(Moot — row #8 dropped, 2026-12-18.)* Assumption: a project's local stack can serve a background check while the reviewer runs its own checks — to be confirmed by a probe in the consumer project; the fallback is a check command that triggers a pipeline run, whose evidence file then names its oracle as `ci:<run-id>` (review round 3, H7).
- Ruled 2026-12-17 — the skill set is at 349,994 of 350,000 bytes: cut text elsewhere, or raise the limit? The owner chose "Raise the limit" (to 400,000 bytes).
- Ruled 2026-12-17 — who runs a round after the first: the same reviewer, `final_review` as today, or a new project setting? The owner chose "As final_review says". A later round therefore reads less but is not run by a cheaper reviewer.
- Ruled 2026-12-17 — the success targets: the owner chose "Directions only".

## Evidence

Thirty closed features of one consumer project, most from before its December 2026 settings. Timing covers 22 of them. The commits per feature were read from feature branches still present in the checkout: the project squash-merges, so its base branch holds one commit per feature (review round 3, H1). Tokens were not measured, and words and lines stand in for them.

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
| Paperwork against product lines | 2.5 in this repository's feature 002 (815 lines of artifacts and evidence for 327 of product); about 3.6 across the consumer project's features |
| Evidence per feature | mean 131 files, 6,900 lines; about 85% machine output, usually trimmed and annotated by the model |
| Pre-implement review | one round; 347 findings, 6 without a change — productive, left alone |
| Close | median 12 minutes — small, left alone |
| Waiting | 82% of elapsed time is gaps of two hours or more; 9 of 98 gaps end at a recorded owner ruling |
