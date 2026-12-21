# Feature Specification: Evidence capture

**Feature Branch**: feat/004-evidence-capture · **Created**: 2026-12-20 · **Status**: Closed (2026-12-21)
**Size**: M — two layers (one new script; the skill and reference text of every step that saves a command's output, the review procedure and its template), no server state, about 12–15 files
**Epic**: 001-leaner-loop
**Input**: "spec-kit specify for #4" — row #4 of epic `001-leaner-loop`: a script writes an evidence file from a command — result, commit, start time, the oracle of a pipeline result and a summary inside the size limit; the review round is the only copy of the reviewer's report (EAC-009, EAC-022, EAC-011; ED-006).

## User Scenarios *(mandatory)*

### User Story 1 - A command's result is recorded without being retold (Priority: P1)

The agent runs a test suite, a check, a probe or an acceptance command and needs its result as evidence. Today it reads the output and writes the file itself — the result line, the time, an excerpt — which costs tokens and turns, and nothing shows the file matches what ran. With this feature the agent hands the command to one script, which runs it and writes the evidence file: the result from the exit code, the command, the commit and the time it ran on, and the output cut to fit the evidence size limit. The gate, lint and the acceptance tools read that file exactly as they read a hand-written one. **Why this priority:** evidence is written at every phase of every feature, and about 85% of it is machine output the model trims and annotates (epic `## Evidence`). **Independent test:** run the script on a passing and a failing command in a temporary project and read the files with the server's readers.

**Acceptance Criteria** (`spec-kit/references/acceptance.md` — lowest level that proves it):
- **AC-001** (FR-001, FR-002) Given a feature folder and a command that exits 0, When the script runs it under an evidence name, Then `evidence/<name>.txt` starts with `RESULT: PASS` and holds the command, the exit code, the commit, the UTC start time and the output; with a command that exits non-zero the file starts with `RESULT: FAIL` and holds the exit code — Verify: command (`test_workflow.py`, checks named `AC-001 …`)
- **AC-002** (FR-003) Given a command whose output is larger than the evidence size limit, When the script records it, Then the file stays under the limit, keeps the beginning and the end of the output, and says how many lines were left out — Verify: command (`test_workflow.py`, checks named `AC-002 …`)
- **AC-003** (FR-004, FR-008) Given evidence files written by the script — a check's, a command criterion's, a demo's — When the close gate, lint and the acceptance status read them, Then each gives the same answer it gives for a hand-written file with the same first line; and files written by hand before this feature, without the new lines, still read as they did — Verify: command (`test_workflow.py`, checks named `AC-003 …`)
- **AC-004** (FR-005) Given a working tree with uncommitted changes, When the script records a command, Then the file's commit line says the tree was not clean — Verify: command (`test_workflow.py`, checks named `AC-004 …`) *(Updated 2026-12-20, pre-implement review: changes under the feature's own `specs/<feature>/` folder — the evidence being written — do not count; the line gives how many other paths are uncommitted)*

### User Story 2 - A pipeline result names its oracle *(withdrawn 2026-12-20 — D-004: pipeline files stay written by the agent)*

The tail and the final review read a pipeline's result for a commit. Today the agent writes `tail-ci.txt` and `final-ci.txt` from a status query by hand. With this feature the script records it: the result is the run's result (not the exit code of the query), and the file names the oracle `ci:<run-id>` and the commit the run was on, so a reader can tell whether it is evidence for the reviewed commit. **Why this priority:** `ci_before_pr: required` makes this the evidence every close cites. **Independent test:** feed the script a recorded status answer for a passing and a failing run.

**Acceptance Criteria:**
- ~~AC-005~~ *(withdrawn 2026-12-20 — D-004)* (FR-006) Given the answer of the project's pipeline status command for a finished run, When the script records it, Then the file starts with the run's result, and names `ci:<run-id>` and the run's commit; a run that has not finished is recorded as not finished, never as PASS — verified by nothing (`test_workflow.py`, checks named `AC-005 …`)

### User Story 3 - The review round is the only copy of the reviewer's report (Priority: P2)

A final-review round in `review-final.md` already holds the findings. Today the reviewer may also write its report or its working notes into evidence files (in feature 003, `final-break-attempts.txt`), so the same prose exists twice and is read twice. With this feature the review procedure and its template say the round is the one place the report is written, and a round's evidence files hold command output only. **Why this priority:** review prose is 6,600 words per feature in the rounds and 8,300 in evidence reports (epic `## Evidence`). **Independent test:** read the review procedure and template.

**Acceptance Criteria:**
- **AC-006** (FR-007) Given the review procedure and the final-review template, When the skills suite reads them, Then they state that the round is the only copy of the reviewer's report and that a round's evidence files hold command output only, and no step asks for a report file — Verify: command (`test_skills.py`, checks named `AC-006 …`)

### User Story 4 - Every step that saves a command's output uses the script, in both editions (Priority: P1)

The steps that save output today — the failing and passing runs, the probes, the project's checks at each moment, the tail's lanes and pipeline, the acceptance round's fast run and command criteria, the demo's e2e run, the final review's mechanical checks and its pipeline summary — name the script instead of describing the file's lines, each in one line, with the detail in one shared place. Both installed editions carry the script and the text. **Independent test:** the skills suite. *(Updated 2026-12-20: the pipeline files `tail-ci.txt` and `final-ci.txt` and the server tools' outputs such as `final-diff-scan.txt` are not a command's output and stay written by the agent; security scans are among the steps.)*

**Acceptance Criteria:**
- **AC-007** (FR-009, FR-010) Given the skills, references and templates, When the skills suite runs, Then each step that saves a command's output names the script; the file form is described in one place; the script is in the source tree that both installers copy; the Claude Code edition is in parity; and the skill set stays under its size limit — Verify: command (`test_skills.py`, checks named `AC-007 …`)
- **AC-008** (FR-011, FR-012) *(added 2026-12-20, pre-implement review)* Given failing-run files written by the script — one that shows failing tests, one whose command passed, one whose command could not run — When lint runs, Then only the first is accepted as a failing run; and Given a re-run of an evidence name that is killed before it finishes, When the file is read, Then it is not the earlier result; and a command that asks for input ends instead of waiting; and the feature id `..` is refused — Verify: command (`test_workflow.py`, checks named `AC-008 …`)

## Edge Cases

- A command that cannot run (not found, not executable): the file says the command could not run and gives the exit code, so the review can mark the item unverified rather than failed.
- A run expected to fail (the failing run before the code): the file starts with `RESULT: FAIL`, and lint reads its failing tests as it reads a hand-written failing run.
- No git, or no commit yet: the commit line says so; the file is still written.
- The command changes directory or the agent calls the script from a subdirectory: the file is still written under the feature's `evidence/` folder of the project root.
- An evidence name that would leave the evidence folder (a path, `..`) or a feature folder that does not exist: refused, nothing written. *(Updated 2026-12-20: the feature id is checked the same way — `..` is a directory under `specs/` and is refused.)*
- A command that waits for input, or a run killed before it ends: covered by FR-012.
- A command passed as several words after `--`: refused — the command is one string, so its quoting is what the agent wrote.
- `specs/` inside a package of a monorepo: the nearest parent holding `specs/<feature>/` is the root, before the git top level.
- Output with terminal colour codes or carriage returns: written as plain text.
- The same name recorded twice (a check re-run after a fix): the new file replaces the old, as the procedures already ask.
- ~~A pipeline status answer the script cannot read: the file says so and is not PASS.~~ *(withdrawn — D-004)*

## Requirements *(mandatory)*

- **FR-001**: The toolkit MUST provide one script that runs a given command for a given feature and writes `specs/<feature>/evidence/<name>.txt` from it.
- **FR-002**: The file MUST start with `RESULT: PASS` (exit code 0) or `RESULT: FAIL` (any other), then hold the command, its exit code, the commit it ran on, the UTC start time and the output.
- **FR-003**: The file MUST stay within the evidence size limit (`evidence.md`, rule 3): output that does not fit keeps its beginning and end and says how many lines were left out. *(Updated at close) Not met when python3 is missing: the shell fallback keeps up to 120 lines of 400 bytes, which can pass the limit — final review Q6, deferred by the owner (D-007).*
- **FR-004**: A file written by the script MUST be read by the gate, lint and the acceptance tools as a hand-written file with the same first line is read; the server reads no new line. *(Updated 2026-12-20 — D-005: except lint's failing-run check, FR-011.)*
- **FR-005**: The commit line MUST say when the working tree had uncommitted changes, or when there is no git or no commit. *(Updated 2026-12-20: changes under `specs/<feature>/` do not count; the line gives how many other paths are uncommitted.)*
- ~~FR-006~~ *(withdrawn 2026-12-20 — D-004; nothing is built for it)*: ~~For a pipeline result the script MUST take the result from the run (not from the exit code of the query), name the oracle `ci:<run-id>` and the run's commit, and never record an unfinished or unreadable run as PASS.~~
- **FR-007**: The review procedure and the final-review template MUST state that the round is the only copy of the reviewer's report and that a round's evidence files hold command output only.
- **FR-008**: Evidence files written by hand before this feature MUST stay valid; nothing becomes stale, blocked or failing because a file lacks the new lines.
- **FR-009**: Every step of the skills and references that saves a command's output MUST name the script in one line; the evidence-file form is described once, in `evidence.md`.
- **FR-010**: The script MUST ship in both installed editions, and the skill set MUST stay under its size limit.
- **FR-011** *(added 2026-12-20, pre-implement review)*: Lint's failing-run check MUST judge a script-written file by its output, not by its header: a failing-run file whose first line is `RESULT: PASS`, or whose command could not run, is reported; the words of the header (`RESULT: FAIL`, the exit line) never count as a failing test.
- **FR-012** *(added 2026-12-20, pre-implement review)*: The script MUST NOT leave an earlier result in place when a run is interrupted, MUST NOT wait for input, and MUST refuse a feature id or an evidence name that would lead outside the feature's evidence folder.

**Key entities**: **Evidence file** — one file under `specs/<feature>/evidence/`: result line, command, exit code, commit, start time, output (or a pipeline run's oracle and commit). **Capture script** — runs a command for a feature and writes one evidence file.

## Security & Privacy *(mandatory — "None — because …" is a valid answer)*

| Question | Answer |
|----------|--------|
| Authorization / tenant boundary — who may do this, and how is another tenant's data kept out? | None — because the script runs a command the agent would run anyway, as the same user, in one local repository |
| Personal data — collected, displayed, exported or logged? retention? | None — because the file holds the output the project already saves as evidence; the script adds the commit and time, no author name or e-mail |
| New external surface — endpoint, file upload, integration, secret, dependency? | None — because it is a local shell script with no network access of its own and no new dependency |
| Input reaching a sensitive operation — validated where? | The feature and the evidence name become a file path: the plan names where a name that would leave the evidence folder is refused. The command is the caller's and runs as the caller would run it |
| Audit / logging — what must be recorded, what must never be logged? | A command's output can carry a secret; the script does not filter it, and the diff scan's secret check reads evidence files as it reads every added line |

## Success Criteria *(mandatory)*

- **SC-001**: In this feature's own run, every evidence file that records a command's output after the script exists is written by the script — counted at the close.
- **SC-002**: The features already closed in this repository (001, 002, 003) keep their status, gate and lint answers.
- **SC-003**: The skill set stays under 400,000 bytes.

## Out of scope

- Checks that run in the background, their running state and staleness by commit (row #8, dropped by the owner on 2026-12-18).
- The server reading the new lines — a check's pass does not go stale by its commit line.
- Evidence that is not a command's output: the user's quoted words, screenshots, the agent's probes made by reading files.
- Filtering secrets out of command output.

## Assumptions *(scope and environment only)*

- The script is bash, like `spec-kit-log.sh` and `spec-kit-history.sh`, and is installed by the existing copy of `src/scripts/` in both installers (ED-006).
- ~~The pipeline status command is the one the merge checklist names (`ci_status`); the projects in use report a run id, its commit and its result.~~ *(withdrawn — D-004)*
