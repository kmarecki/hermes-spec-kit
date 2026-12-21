# Feature Specification: Fix in one step

**Feature Branch**: feat/005-fix-in-one-step · **Created**: 2026-12-21 · **Status**: Draft
**Size**: M — three layers (a new profile key the constitution proposes; a lint rule for a fix without its own failing run; the commit rules of the implement, test, review and workflow procedures), no server state, about 15 files
**Epic**: 001-leaner-loop
**Input**: "spec-kit specify for #2" — row #2 of epic `001-leaner-loop`: a bug's entry, plan reference, task and fix in one commit, by a project setting the constitution proposes; every fix shows its own test failing first (ED-010); a review or acceptance record needs no commit of its own (EAC-004, EAC-023, EAC-013, EAC-011).

## User Scenarios *(mandatory)*

### User Story 1 - A bug's fix is one commit (Priority: P1)

An acceptance round fails or the user reports a bug. Today the fix takes four commits — the bug log, the bugfix plan, the bugfix tasks, the fix — each through the pre-commit steps. In the consumer project that is about four bookkeeping commits per feature out of a mean of 32 (epic `## Evidence`). With the project setting on, the bug entry, its plan section, its task and the code go into one `fix:` commit; the documents still exist, and the gate reads them as before. Without the setting nothing changes; `quickfix` stays the explicit opt-in for one fix. **Why this priority:** it is the row's purpose and EAC-004. **Independent test:** a temp project where one commit carries a bug's entry, plan section, task, test and fix; the derived state, lint and the close gate answer as they do for the same fix in four commits.

**Acceptance Criteria** (`spec-kit/references/acceptance.md` — lowest level that proves it):
- **AC-001** (FR-001, FR-002) Given a project with the one-commit setting and a feature with a bug from an acceptance round, When the bug's entry, plan section, task, test and fix are committed together, Then the derived phase, the waiting list, lint and the close gate give the same answers as for the same fix committed in four steps — Verify: command (`test_workflow.py`, checks named `AC-001 …`)
- **AC-002** (FR-003) Given a project without the setting, When the profile is read, Then the setting reads per-step and the procedures keep today's commits; the setting written with a value it does not know is reported and read as absent — Verify: command (`test_units.py`, checks named `AC-002 …`)

### User Story 2 - Every fix shows its own test failing (Priority: P1)

Once a fix is one commit, nothing forces its test to have been seen failing, so a fix could ship with a test that cannot fail (ED-010). At the process levels that ask for a failing run today (P2, P3), every fix task records the failing run of its own test, taken before the fix or with it reverted, and lint reports a done fix task without one. **Why this priority:** without it the one-commit fix weakens the evidence floor. **Independent test:** lint on done fix tasks with and without their failing run.

**Acceptance Criteria:**
- **AC-003** (FR-004, FR-005) Given a feature at process level P2 with done `BF-###` tasks, When lint runs, Then a task with neither `evidence/BF-###-red.*` nor a failing-run file its line names is reported (an error under rigor regulated), a task with one is not, a task whose line says why it has no test (`no test — <reason>`) is not, and nothing is reported at P1, under test-after, or for a closed feature — Verify: command (`test_workflow.py`, checks named `AC-003 …`)

### User Story 3 - A review or acceptance round needs no commit of its own (Priority: P2)

Today every final-review round and every acceptance round is a commit of its own — 3 to 5 of the 7 to 13 commits of each feature closed in this repository. With the setting on, a round is committed with the fix batch that follows it, or, when nothing follows, with the owner's answer or the close; the gate reads it the same. **Why this priority:** about three commits per feature here, and the same in every project that turns the setting on. **Independent test:** a temp project whose rounds ride a fix commit and the close commit.

**Acceptance Criteria:**
- **AC-004** (FR-006) Given a NOT READY review round committed in the same commit as the fix batch that answers it, and a passing last review round and acceptance round committed with the close, When the gate, the derived status and `close_feature` read them, Then they answer as they do when each round had its own commit: the first round is stale, the last ones are fresh, the close passes — Verify: command (`test_workflow.py`, checks named `AC-004 …`)

### User Story 4 - The constitution proposes the setting; the skills carry it in both editions (Priority: P1)

A new project is offered the setting with the other profile keys, at the rigor that asks for it. The implement, test, review and workflow procedures and the commit table say what to commit when, each step in one line with the detail in one shared place. Both installed editions carry the change. **Independent test:** the profile and the skills suite.

**Acceptance Criteria:**
- **AC-005** (FR-007, FR-008) Given each rigor, When the constitution's profile is read (`project_status`), Then it proposes the setting with that rigor's value; the merge-checklist template carries it as a commented line; and under rigor regulated a value weaker than regulated's is a lint error — Verify: command (`test_units.py`, checks named `AC-005 …`)
- **AC-006** (FR-009, FR-010) Given the skills, references and templates, When the skills suite runs, Then the commit table and the implement, test, review and workflow procedures name the setting where they say what is committed, the rule is written once, the Claude Code edition is in parity, and the skill set stays under its size limit — Verify: command (`test_skills.py`, checks named `AC-006 …`)

## Edge Cases

- A bug the user reports and does not ask to fix in the same session: its entry is committed alone at the end of the session rather than left uncommitted — the setting decides what rides, never that a record is left out of git.
- An AWAITING-OWNER round with no fix batch after it: it rides the commit of the owner's answer (a specs-only round) or the close.
- A review round that finds nothing and is the last: it rides the acceptance round and the close.
- A fix batch that answers a round and also fixes a bug: one commit for the batch; the round, the bug entries and the tasks ride it.
- A fix that changes documents only (no test can fail): its task line says `no test — <reason>`, and the failing-run rule does not ask for one.
- One failing run for a whole fix batch: a `*-red*` file the tasks' lines name counts for each of them.
- Features closed before this feature: never re-judged by the new rule.
- Reopen: the same commit rules apply to the reopened cycle. *(Updated in plan, 2026-12-21: lint's failing-run rule does not judge a feature with a close document — its earlier fix tasks predate the rule; the procedure still asks the new cycle's fixes for their failing run.)*

## Requirements *(mandatory)*

- **FR-001**: The project MUST be able to choose, by one optional setting, that a bug's fix — its entry, plan section, task, test and code — is committed in one commit.
- **FR-002**: A fix committed in one commit MUST be read by the derived state, lint and the close gate exactly as the same fix committed in steps.
- **FR-003**: Without the setting, the commits MUST stay as today; a value the setting does not know MUST be reported and read as absent.
- **FR-004**: At process levels P2 and P3, every done fix task (`BF-###`, from a bug or a review finding) MUST have a failing run of its own test — `evidence/BF-###-red.*`, or a failing-run file its task line names — unless its line says why it has no test.
- **FR-005**: Lint MUST report a done fix task that lacks it — an error under rigor regulated, a warning otherwise — and MUST NOT judge features closed before this feature, P1, or test-after.
- **FR-006**: With the setting on, a final-review or acceptance round MUST be committed with the fix batch that follows it, or with the owner's answer or the close when nothing follows; the gate MUST read it the same as a round with its own commit.
- **FR-007**: The constitution MUST propose the setting at each rigor, as the profile keys table says; the merge-checklist template MUST carry it as a commented line.
- **FR-008**: Under rigor regulated, the setting written weaker than regulated's value MUST be a lint error, as for every profile key.
- **FR-009**: The commit table and the implement, test, review and workflow procedures MUST say what is committed when under each value, each step in one line, the rule written once.
- **FR-010**: Both installed editions MUST carry the change, and the skill set MUST stay under its size limit.

**Key entities**: **The fix-commit setting** — a profile key in the merge checklist: one commit per fix (records riding with it) or one commit per step (today). **A fix's failing run** — the evidence that its test failed before the fix or with it reverted.

## Security & Privacy *(mandatory — "None — because …" is a valid answer)*

| Question | Answer |
|----------|--------|
| Authorization / tenant boundary — who may do this, and how is another tenant's data kept out? | None — because it changes when the agent commits files in one local repository |
| Personal data — collected, displayed, exported or logged? retention? | None — because no new data is read or written; the commits hold what they hold today |
| New external surface — endpoint, file upload, integration, secret, dependency? | None — one setting read from the merge checklist and one lint rule |
| Input reaching a sensitive operation — validated where? | None — the setting's value is checked against its allowed values like every profile key |
| Audit / logging — what must be recorded, what must never be logged? | The record of a fix stays complete — entry, plan section, task, failing run — only the number of commits changes; rigor regulated keeps one commit per step by default |

## Success Criteria *(mandatory)*

- **SC-001**: The next feature built with the setting on has no commit that holds only a review round, an acceptance round or a bug log — read from its commits by kind (`loop_report`).
- **SC-002**: The features already closed in this repository keep their status, gate and lint answers.
- **SC-003**: The skill set stays under 400,000 bytes.

## Out of scope

- Fewer review or acceptance rounds — only fewer commits for them (rows #1 and #7).
- One failing run per feature instead of per phase (row #7, ED-004).
- Changing how a round goes stale: a specs-only or close commit already keeps a round fresh, and a fix batch already makes the round it answers stale.
- Squashing or rewriting existing commits.
