# Epic plan: A leaner feature loop

**Epic**: epic.md · **Date**: 2026-12-17 · **Modules**: skills, process-rules, artifacts, settings, workflow-state, integrity, distribution

> Stage E2. HOW across features — the architecture the single features will implement
> piece by piece. Line-level design belongs to each feature's plan.md.

## Current state

- **Final review** (`src/references/skills/spec-kit-review.md`, `speckit/review.py`). A finding has an id, a severity and a place. Round 2 and later are called the delta, but nothing records what a round read. `review_max_rounds` caps the rounds; `premerge_findings: tasks` turns a finding into a `BF-###` task.
- **Fixes** (`src/references/skills/spec-kit-workflow.md`, `src/references/commits.md`). The bugfix chain is plan, tasks, implement, each with its own commit. `quickfix` puts them in one commit, only when the user asks.
- **Tests** (`src/references/rigor.md`, `src/references/acceptance.md`). Process level P3 asks for a failing and a passing run in every phase; rigor regulated fixes that. The plan's acceptance test strategy has one row per criterion and no list of cases. `test_author` is unset in every profile template (`speckit/settings.py`).
- **Checks and evidence** (`speckit/settings.py`, `speckit/review.py`, `src/references/evidence.md`). A check runs at `phase`, `tail` or `review`. Its evidence file holds a result on line 1 and no commit, so a pass never goes stale. The agent writes every evidence file by hand.
- **Size limit** (`spec-kit-mcp-server/test_skills.py`). Skills, references and templates are at 349,994 of 350,000 bytes.
- **Measurement.** No tool reports rounds, bugs or volume per closed feature.

## Target architecture

Nothing new is introduced at the level of components. The same four parts keep their roles: the skills say what the agent does, the references hold the rules, the server reads files and reports, and a script does what must not depend on the agent's wording.

**After the epic, a feature runs like this:**
1. The plan lists, per criterion, the cases its tests must cover.
2. A fresh agent writes the acceptance tests from the spec and that list. They are run failing once and frozen.
3. Implementation proceeds phase by phase with a passing run each. At its end the agent starts the background checks through the capture script.
4. The first final-review round reads the whole diff. Each finding is confirmed, with its reproduction, or unconfirmed.
5. The owner chooses the fix batch. A failed background check is in it. Each fix is recorded and committed with its failing test in one commit.
6. A later round reads only the fix batch. Unconfirmed findings outside it are not raised; a confirmed defect is valid anywhere.
7. One acceptance round on the final commit. A background check is run again only when stale.
8. The report shows what the feature cost in rounds, commits and lines.

## Seams and contracts

| Seam | Today | After the epic | Owner feature |
|------|-------|----------------|---------------|
| A finding row in a final-review round | id, severity, place, fix | adds the evidence class, the reproduction for a confirmed one, and the outcome | #1 |
| The header of a round after the first | verdict, reviewed commit | adds the range of the fix batch it read | #1 |
| Next actions after a round | a fix round whenever a finding is open | defer offered when only unconfirmed findings are open | #1 |
| The record of a fix before the first merge | bug or task, plan section, fix: separate commits | one commit when the fix has a failing test and the project's setting says so | #2 |
| The plan's acceptance test strategy | one row per criterion | adds the case list per criterion; a test task names its cases | #3 |
| The process-level table, failing and passing runs | P3: both in every phase | every level: one failing run per feature; the passing run per phase stays | #3 |
| The profile template | `test_author` unset | `fresh` proposed at standard and regulated | #3 |
| A check's timing | `phase`, `tail`, `review` | adds `background` | #4 |
| A check's evidence file | result on line 1 | adds a running state, the commit and the start time; the old form stays valid | #4 |
| Who writes an evidence file | the agent | the capture script, where a command produces the evidence | #4 |
| The constitution's delivery proposals | asked per project | lanes, a formatter phase check and pipeline results proposed where the repository shows they apply | #5 |
| Figures per closed feature | none | a report script reading `specs/` and git | #6 |

## Cross-feature decisions

| ID | Decision | Alternatives rejected | Why | ADR |
|----|----------|------------------------|-----|-----|
| ED-001 | The skill-set size limit is raised to 400,000 bytes, in feature #1 | Cut text elsewhere in every feature; raise to 375,000 and cut | The owner, 2026-12-17: "Raise the limit". A phase loads a small part of the set | — |
| ED-002 | A finding is sorted by evidence, not severity: confirmed (an input and the wrong result, or a failing test) or unconfirmed. A confirmed defect is fixed before the merge in any round | A severity threshold; a lower round cap | The owner rejects a mechanical severity rule and rejects shipping defects (epic.md, *Alternatives*) | at close |
| ED-003 | A round after the first reads only the preceding fix batch. Who runs it stays with `final_review` | The same reviewer in every round; a new project setting | The owner, 2026-12-17: "As final_review says" | at close |
| ED-004 | One failing run of the frozen acceptance tests per feature at every process level; the passing run per phase stays | A failing run per phase at P3; no failing run | The per-phase cycle was the measured cost; the failing run before any code is the stronger proof | at close |
| ED-005 | The case list lives in the plan's acceptance test strategy, under its criterion, built from one fixed checklist of five classes (downstream failure, UI state, concurrency, hostile input, role and tenant), each answered or marked not applicable with a reason | A separate file; a free-form list | One place the plan review, the test author and lint all read; the classes are the ones reviews kept finding | — |
| ED-006 | One script serves both evidence capture and background checks, and one evidence-file form serves both | A server tool that runs commands; two scripts | The server runs no command (epic.md, *Cross-feature rules*) | at close |
| ED-007 | Every changed default arrives as a setting whose absence keeps today's behaviour, proposed by the profile template for new projects: the one-commit fix, the `background` timing, the fresh test author | Change the behaviour for every installed project at once | `AGENTS.md` principle 6; an installed project must not change under its owner | — |
| ED-008 | A consumer project's own rules are not touched. Where one contradicts a changed rule (a failing test first in every phase, a coverage percentage), lint or the constitution's amendment says so | Override project rules | The constitution belongs to the project | — |

## Sequencing constraints and parallelism

- **#1 first.** It is the thinnest slice that can be shown, it raises the size limit the others need, and #2 builds on its finding row.
- **#2 after #1.** The one-commit fix starts from a confirmed finding's failing test.
- **#3 after #2**, not beside it: both change the implement procedure, and two branches editing the same step conflict.
- **#4 after #3**, for the same reason. It is the trial feature of EAC-012: by then #1 to #3 are installed, at the owner's word, since the installers run only when the owner asks.
- **#5 and #6 last, in parallel.** #5 changes the constitution skill and the profile template; #6 adds a script. Neither touches the other's files.
- **If the epic must stop early**, #6 goes first, then #5. Each feature is complete by itself.

## Rollout, migration, rollback

- **Rollout.** Each feature merges and is installed alone. With no new setting written, an installed project behaves as before (ED-007), except for the two rule changes that are not settings: the finding row and round header (#1) and the failing-run rule (#3).
- **Migration.**
  - Open features at the moment of install: a round written before #1 has no evidence class. Lint reports the missing class only for rounds dated after the install.
  - A P3 feature in progress keeps the failing-run files it already has; none is asked for again.
  - An existing check evidence file without a commit line stays valid for `phase`, `tail` and `review` checks.
- **Rollback.** Revert the feature's merge and run the installers. No stored state exists to migrate back.

## Risks

| Risk | Impact | Mitigation | Owner |
|------|--------|------------|-------|
| A defect in the original code that round 1 missed is not found by narrower later rounds | A defect ships | The case list (#3) is the cover; the measured later rounds found no such defect at HIGH. The rate below HIGH was not counted | Krzysztof Marecki |
| A reviewer labels a real defect unconfirmed, or pads a reproduction | A defect is deferred, or a round is wasted | The owner sees every unconfirmed finding and may pull it in; lint requires the reproduction | Krzysztof Marecki |
| A fresh reviewer reading only the fix batch lacks the context of round 1 (ED-003) | Later rounds save less than estimated, or misjudge a fix | The round header names the range and the round-1 findings the batch answers; #6 measures the result | Krzysztof Marecki |
| The case list becomes a ritual of "not applicable" | Tests no better than today, plus plan text | A reason is required; the pre-implement review reads the list | Krzysztof Marecki |
| A detached run behaves differently under Hermes and Claude Code | #4 works in one edition only | A `[SEAM]` probe in #4 before its design is fixed | Krzysztof Marecki |
| A background check contends with the reviewer's own runs for a local stack | Flaky failures in either | Not verified; a probe in the consumer project. Fallback: the check triggers a pipeline run | Krzysztof Marecki |
| The saving is smaller than expected | The epic costs more than it returns | Directions, not numbers, are the targets; #6 measures; each feature stands alone | Krzysztof Marecki |
| The measured features mostly predate the consumer project's December 2026 settings | Some waste is already gone | Stated with the figures; #6 can re-count on later features | Krzysztof Marecki |
