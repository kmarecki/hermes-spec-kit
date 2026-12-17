# Feature Specification: Blocked tasks, scoped questions and a stop rule

**Feature Branch**: feat/002-blocked-tasks-and-stop-rule · **Created**: 2026-12-12 · **Status**: Closed
**Size**: M — two layers (the server's derived state and lint; the skills' text), one additive artifact format (a tag on a task line, a kind of decisions.md row), ~15 files
**Input**: "implement fix 1 now as S feature, then fixes 2-6 as M separate PR" — fixes 2–6 of the postmortem analysis of 2026-12-11: an implementing agent stopped several times because (a) one task that could not complete meant HALT, (b) a blocking question had no rule for what may go on meanwhile, (c) nothing told it to bring up the environment its end-to-end tests need, (d) nothing told it when it may stop and what comes next, (e) the pipeline was first asked for at the close. The owner's instruction is the confirmation of this spec; the design choices it left open are assumptions in decisions.md.

## User Scenarios *(mandatory)*

### User Story 1 - One blocked task does not stop the feature (Priority: P1)

An implementing agent meets a task it cannot complete: a defect outside the feature's files, a question only the owner can answer, an environment that will not start. It marks the task as blocked with what it waits on, goes on with every task that does not depend on it, and stops only when nothing unblocked is left. The server shows what is blocked and on what. **Why this priority:** one halted task froze a whole feature for hours. **Independent test:** a tasks.md with one blocked and one open task derives a waiting list and a next step that names only the open task.

**Acceptance Criteria** (`spec-kit/references/acceptance.md`):
- **AC-001** (FR-001) Given a tasks.md whose open task carries `[BLOCKED: BUG-003]`, When the state is derived, Then that task is counted as blocked, the waiting list names it with `BUG-003`, and the phase card's task line says how many are blocked; a done task carrying the tag is not blocked — Verify: command (the unit suite; the suites write no JUnit result)
- **AC-002** (FR-002) Given a blocked task, When the artifacts are linted, Then a reference that names no bug of bugs.md, no row of decisions.md and is not `env` is an error, as is a malformed tag or a tag on a line that is not read as a task; the tag left on a done task, a reference already settled, and `env` without the saved output of the readiness check are warnings — Verify: command (the unit suite)
- **AC-003** (FR-005) Given a feature in phase 4, When the next actions are asked for, Then with an unblocked task open the answer says do not stop and names the tasks to implement, leaving the blocked ones out; with every open task waiting on an open question or the environment it says stop and lists each task with what it waits on; a task blocked on a bug, or on a reference already settled, does not stop it; with no task done yet it gives no answer — Verify: command (the unit suite)

### User Story 2 - A blocking question holds only what depends on it (Priority: P1)

A question of the blocking kind (a destructive operation, the data model, an external contract, the security model, scope nobody asked for) is asked once and recorded as an open question. The tasks that depend on the answer are marked blocked on it; everything else proceeds. **Independent test:** an open question that no task names is reported by lint.

**Acceptance Criteria:**
- **AC-004** (FR-003) Given a decisions.md row of kind `ask` without an answer, When the state is derived and linted, Then the waiting list names the question with the tasks blocked on it, and lint warns when no task is blocked on it; an answered `ask` is neither listed nor warned about — Verify: command (the unit suite)

### User Story 3 - The server says whether the agent may stop (Priority: P2)

After implement the agent asks for the next actions and gets one plain answer: go on, with the step and the skill that does it, or stop, with what is waited for. **Independent test:** a feature with every task done and no final review is told to go on with the final review; one whose review awaits the owner is told to stop.

**Acceptance Criteria:**
- **AC-005** (FR-005) Given a feature in phase 5, When the next actions are asked for, Then it says do not stop and names the next step while a bugfix, the final review, the acceptance round or the close is due, and says stop when the review is at its cap, awaits the owner or lacks a required approval — also with a bug open — or the acceptance round waits only for the user's words on manual criteria; an open bugfix task is implemented before the review — Verify: command (the unit suite)

### User Story 4 - The skills carry the rules (Priority: P2)

The implement skill and the shared pre-action checks say what the server now reports: the blocked-task rule in place of HALT, the environment step before the first end-to-end test, the pipeline step in the tail, the scoped question and the stop rule.

**Acceptance Criteria:**
- **AC-006** (FR-004, FR-006, FR-007, FR-008) Given the skill files, When the skills suite runs, Then the implement skill names the blocked-task, environment and pipeline blocks and each resolves in its procedure, the pre-action checks hold the scoped question and the stop rule, the task and decisions templates show the tag and the `ask` kind, and the Claude Code edition is in parity — Verify: command (the skills suite)

## Edge Cases

- A task blocked on a bug that is later fixed: the tag is removed when the task is taken up again; left on a done task it is a lint warning, not an error.
- Every open planned task is blocked: phase 4 holds (feature 001) and the agent stops at once — no tail, pipeline, review or acceptance round for half a feature (D-006, the owner's ruling). A blocked bugfix task in phase 5 is treated the same way by the stop answer.
- A task blocked on a bug: the bugfix chain fixes the bug, so this is never a reason to stop. A defect the feature may not fix is a bug plus an open question, and the task names the question (D-007).
- A tag written before the task id, in another spelling, or on a continuation line is a lint error — it is never silently read as "not blocked".
- A blocked task that will never be done: marked `[X]` with `dropped — D-###` naming the owner's ruling — the existing rule, now written in the skill.
- `[BLOCKED: env]` after the environment came up: the tag is removed and the task runs; nothing in the server remembers it.

## Requirements *(mandatory)*

- **FR-001**: An open task of tasks.md MAY carry `[BLOCKED: <ref>]`, where `<ref>` is a bug id of bugs.md, a row id of decisions.md, or `env`. The derived state MUST count blocked tasks, list each with its reference, and show the count on the phase card.
- **FR-002**: Lint MUST report as errors a blocked task whose reference resolves to nothing, a malformed tag, and a tag on a line that is not read as a task; and as warnings the tag on a done task, a reference that is already settled (a bug no longer open, an answered question), and `env` without `evidence/<task>-env.txt`.
- **FR-003**: decisions.md MAY hold rows of kind `ask` — a blocking question put to the owner. An `ask` is open until its last cell says it is answered and names the ruling. The derived state MUST list open questions with the tasks blocked on them; lint MUST warn about an open question no task is blocked on (an error under rigor regulated), unless the row says it blocks nothing.
- **FR-004**: The pre-action checks MUST say that a blocking question is asked once, recorded as an `ask`, that only the tasks depending on it are blocked — including tasks that read what the answer may change — and that everything else proceeds; what the question is about is not done while it is open, tagged or not. They MUST also say that finishing a step is never a reason to stop, and that the server's "go on" overrides no BLOCK, STOP or ASK of the checks or of the skill in hand (D-008).
- **FR-005**: From phase 4 on, the next actions MUST carry one answer to "may the agent stop?": no, with the next step and the skill that performs it; or yes, with what is waited for. Stop is the answer only when every open task waits on an open question or the environment, the final review is at its cap or awaits the owner, a required approval is missing, the acceptance round waits only for the user's words on manual criteria, or the close gate needs a push the project does not allow the agent. With no task done yet there is no answer (the pre-implement review and the owner's word to implement are not on disk). The answer is computed from the derived state alone and never contradicts the listed actions.
- **FR-006**: The implement skill MUST replace "a task that cannot complete → HALT" by the blocked-task rule (tag it, log the bug or the question, go on; halt only when nothing unblocked remains; a task never to be done is dropped with a ruling).
- **FR-007**: The implement skill MUST have an environment step before the first end-to-end test: check readiness with the project's `acceptance_e2e_ready`, start the stack with `run_local` when it is down, and block the end-to-end tasks on `env` — with the commands' output saved — when it stays down. A `run_local` in the merge checklist is the project's permission to run it.
- **FR-008**: With `ci_before_pr: required` the implement tail MUST push the branch when `always_push: true`, read the pipeline of the head commit with the project's `ci_status` and save its summary as `evidence/tail-ci.txt`, so a red pipeline is met before the review, not at the close. No run on the head commit (a pipeline that starts only with a pull request) is noted for the review, not a block.

**Key entities**: **Blocked task** — an open task and the one thing it waits on · **Open question** — an `ask` row of decisions.md, answered by a later ruling · **Stop answer** — stop or go on, with the reason or the next step.

## Security & Privacy *(mandatory — "None — because …" is a valid answer)*

| Question | Answer |
|----------|--------|
| Authorization / tenant boundary — who may do this, and how is another tenant's data kept out? | None — because the server reads local files of one repository and has no users. |
| Personal data — collected, displayed, exported or logged? retention? | None — because only task ids, bug ids and decision ids are read. |
| New external surface — endpoint, file upload, integration, secret, dependency? | None in the server. The tail step tells the agent to push and read the pipeline with the commands the project already wrote (`ci_status`); no new command or secret. |
| Input reaching a sensitive operation — validated where? | None — because the tag's reference is matched against ids and never executed. |
| Audit / logging — what must be recorded, what must never be logged? | What waits and on what is recorded in tasks.md and decisions.md, which are committed. |

## Success Criteria *(mandatory)*

- **SC-001**: All three suites pass with the new checks; no existing check is removed.
- **SC-002**: A reader who follows only the implement skill's one screen meets the blocked-task rule, the environment step and the pipeline step without opening the server's error messages.

## Out of scope

- Running the tail, the pipeline, the final review or the acceptance round for a feature with blocked tasks, and deferring a blocked task's criterion (D-006).
- A stop answer before phase 4: whether the owner confirmed a spec is not on disk.
- A standalone "change" mode for work smaller than a feature.

## Assumptions *(scope and environment only)*

- Feature 001 (phase 4 holds while a planned task is open) is merged first; this branch is stacked on it.
