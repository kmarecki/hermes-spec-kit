# Feature Specification: Loop report

**Feature Branch**: feat/003-loop-report · **Created**: 2026-12-18 · **Status**: Closed (2026-12-19)
**Size**: M — two layers (a new read-only server tool with a line counter; the close facts and the skill and documentation text), one additive contract (the tool's output), about 12–15 files
**Epic**: 001-leaner-loop
**Input**: "spec-kit specify for #6" — row #6 of epic `001-leaner-loop`: a read-only server tool that reports, per closed feature and in total, rounds, bugs, commits by kind, test, product and paperwork lines and active time per stage, each figure with its source; the close writes commit counts by kind into its facts (EAC-014, EAC-021); the skill-set size limit raised to 400,000 bytes (ED-001); declared against measured size as a report figure only.

## User Scenarios *(mandatory)*

### User Story 1 - What did each closed feature cost (Priority: P1)

The project owner asks the agent what the feature loop costs. One read-only call lists every closed feature with its final-review rounds, acceptance rounds, bugs, commits by kind and lines by class, and the totals across features. Each figure says where it came from, so the owner can tell a measured figure from a missing one. **Why this priority:** every later row of the epic is judged by these figures; without them the epic cannot show it worked. **Independent test:** a temporary project with one closed feature and its branch; the report's figures equal a hand count.

**Acceptance Criteria** (`spec-kit/references/acceptance.md`):
- **AC-001** (FR-001, FR-002, FR-007) Given a project with a closed feature whose branch still exists, When the report runs, Then it lists for that feature the final-review rounds (all, and those that reviewed code), the acceptance rounds, the bugs, the commits by kind, the lines by class (product, test, documentation, paperwork), the paperwork-to-product ratio, each figure with its source *(active time withdrawn — D-008)*, plus totals across the closed features, and no file of the project changes — Verify: command (`test_workflow.py`, checks named `AC-001 …`)
- **AC-002** (FR-003) Given a closed feature merged by a squash commit and another merged by a merge commit, When the report runs, Then each feature's lines are counted from that commit and the source says which — Verify: command (`test_workflow.py`, checks named `AC-002 …`)

### User Story 2 - The figures survive a squash merge (Priority: P1)

A project that squash-merges loses a feature's commits once its branch is deleted. The close records the commit counts by kind in the close document's facts while the commits still exist, and the report reads them from there later. A feature with no source for a figure is still listed, with the reason. **Why this priority:** the consumer project squash-merges; without this the report shows nothing but rounds and bugs there. **Independent test:** close a feature in a temporary project, delete its branch, run the report.

**Acceptance Criteria:**
- **AC-003** (FR-004) Given a feature at the close with its commits on the branch, When the close facts are produced, Then they carry the commit counts by kind *(active time withdrawn — D-008)* — Verify: command (`test_workflow.py`, checks named `AC-003 …`)
- **AC-004** (FR-005, FR-006) Given two closed features whose branches are deleted, one with the new facts lines and one without, When the report runs, Then the first reads its commits from the close facts and the second is listed with "branch gone" for that figure and its rounds, bugs and lines still reported — Verify: command (`test_workflow.py`, checks named `AC-004 …`)

### User Story 3 - Declared against measured size (Priority: P2)

The owner wants to know whether declared sizes match what features really changed before deciding on any rule about size. The report shows, per feature, the size the spec declared and the tier its changed-file count falls in. **Why this priority:** the dropped measured-size rule may come back only on this data; the report adds no rule. **Independent test:** a feature declared S that changed 30 files shows S against L.

**Acceptance Criteria:**
- **AC-005** (FR-008) Given a closed feature declared S that changed more than 25 product and test files, When the report runs, Then it shows declared S beside measured L by file count, and changes no gate, lint result or phase — Verify: command (`test_units.py`, checks named `AC-005 …`)

### User Story 4 - Room in the skill set, and the report on this repository (Priority: P2)

The epic's later rows add text to skills and references, which are within six bytes of their size limit. The limit is raised once here. The report is run on this repository as the demo. **Independent test:** the skills suite and one run of the report.

**Acceptance Criteria:**
- **AC-006** (FR-009) Given the skills, references and templates, When the skills suite runs, Then it checks the total against 400,000 bytes and passes — Verify: command (`test_skills.py`)
- **AC-007** (FR-001, FR-005) Given this repository after the feature, When the report runs, Then it lists features 001 and 002 with every figure sourced, and the figures it shows for 002 equal the expected figures of SC-001, fixed before the code was written — Verify: command (the report run on this repository, saved as evidence)

## Edge Cases

- A closed feature never merged (the PR is open): lines come from the branch against its merge base, and the source says "branch, not merged".
- A reopened feature: every cycle's rounds, bugs and commits are counted; the report says how many closes it had.
- A directory under `specs/` with a close document but no commit naming it: listed with "no commits found", not an error. A directory without a close document (`bug-life`, `reopen-test` here) is not a closed feature and is not listed.
- No git, a shallow clone or a base branch that does not exist: the figures read from git carry the reason ("no git", "no commits found"), the figures read from the files are still reported. *(Updated at close) Not met for a shallow clone deeper than one commit: its figures read as "git" and the source does not say the history is cut — final review Q5, deferred by the owner (D-009).*
- A project that merges by rebase: not supported; its commits may be counted from the base branch only, and the source says so. *(Updated at close) Not met: a fast-forward or rebase landing reads as "direct commit …" and the source does not say the history is unsupported — final review Q5, deferred by the owner (D-009).*
- A commit that matches no kind: counted as "other", never dropped.
- A known limit (final review Q4, D-009 — documented, not changed): every commit on the base that changes the feature's close document counts as a landing with its whole diff. A later edit of that document together with other files, or one merge that carries several features, adds lines that are not the feature's. The report's rules text and the user guide say so.
- No closed feature: an empty list and zero totals, not an error.

## Requirements *(mandatory)*

- **FR-001**: System MUST offer one read-only report that lists every closed feature of the project, or one named feature, with the figures of FR-002, and totals across the features listed.
- **FR-002**: The report MUST give per feature: final-review rounds (all, and those that reviewed code), acceptance rounds, bugs, commits by kind, lines by class (paperwork under `specs/`; documentation, which is only what the workflow writes outside `specs/`: the ADR directory, the design-doc directory, the agents file and the changelog that `specs/git-conventions.md` names (D-006); test; and product, which is everything else), and the paperwork-to-product ratio. *(Active time per stage withdrawn — D-008: measured from commit gaps it read 11 minutes for feature 001 and 0 for every one-commit design.)*
- **FR-003**: System MUST count a feature's lines from its merge or squash commit on the base branch when there is one, from its branch against the merge base otherwise, and say which.
- **FR-004**: The close facts MUST carry the feature's commit counts by kind, computed from the feature's commits at the close, wherever the facts are kept (the close document, or the change record under rigor regulated).
- **FR-005**: Every figure MUST name its source: the feature's files (rounds, bugs), the merge or squash commit or the branch (lines), git or the close facts (commits).
- **FR-006**: A feature without a source for a figure MUST be listed with the reason ("branch gone", "no commits found", "no git") in place of that figure, never left out.
- **FR-007**: The report MUST write no file and run no command other than reading git.
- **FR-008**: The report MUST show per feature the declared size and the tier its count of changed product and test files (not paperwork, not documentation) falls in (the file-count row of `spec-kit/references/sizing.md`), and change nothing else.
- **FR-009**: The skills suite MUST check the skill set against a limit of 400,000 bytes (ED-001).

**Key entities**: **Feature figures** — one closed feature's rounds, bugs, commits by kind, lines by class, declared and measured size, each with a source. **Commit kind** — what a commit did, read from its subject prefix (`spec-kit/references/commits.md`): design, pre-implement review, implement, final review, fix, bug log, acceptance, close, ruling, other.

## Security & Privacy *(mandatory — "None — because …" is a valid answer)*

| Question | Answer |
|----------|--------|
| Authorization / tenant boundary — who may do this, and how is another tenant's data kept out? | None — because the report reads one local repository the caller already has |
| Personal data — collected, displayed, exported or logged? retention? | None — because the report and the facts lines give counts and durations only, never a commit's author name or e-mail |
| New external surface — endpoint, file upload, integration, secret, dependency? | None — because it is one more tool of the local stdio server and adds no dependency |
| Input reaching a sensitive operation — validated where? | The optional feature name reaches git only as a path filter; the plan names where it is checked against the existing feature directories |
| Audit / logging — what must be recorded, what must never be logged? | None — because nothing is logged; the output goes to the caller |

## Success Criteria *(mandatory)*

- **SC-001**: On this repository the report lists 001 and 002 with no figure unsourced, and its figures for 002 are the ones counted from git on 2026-12-18, before the code: 13 commits; lines from merge commit `e7a8942` — 60 files, of them 24 under `specs/` with 816 lines added and 1 removed, and 36 outside with 783 added and 106 removed.
- **SC-002**: A feature closed after this one keeps its commit counts in the report after its branch is deleted.
- **SC-003**: The report over 30 closed features returns in under 10 seconds.

## Out of scope

- Tokens: no source records them; words and lines stand in for them.
- Active time per stage (D-008): commit gaps do not measure it. A later feature may add it from a real timeline.
- Words of review prose and evidence (the `## Evidence` figures of the epic in words); lines only.
- Bugs caused by an earlier fix, findings per round, weak tests: not counted.
- Any rule, gate or lint that reads the report's figures, including a rule on measured size or a paperwork budget.
- Filtering by epic or by date, and comparing periods.

## Assumptions

- Commits name their feature in the subject, as `spec-kit/references/commits.md` asks; a commit that does not is not counted for the feature.
- The feature's branch is found by the project's branch prefixes (`feature_prefix`, `bugfix_prefix`, `reopen_suffix` in git-conventions), locally or on the push remote.
