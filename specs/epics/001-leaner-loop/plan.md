# Epic plan: A leaner feature loop

**Epic**: epic.md · **Date**: 2026-12-17 · **Modules**: skills, process-rules, artifacts, settings, workflow-state, integrity, distribution

> Stage E2. HOW across features — the architecture the single features will implement
> piece by piece. Line-level design belongs to each feature's plan.md.

## Current state

- **Final review** (`src/references/skills/spec-kit-review.md`, `speckit/review.py`). A finding has an id, a severity (CRITICAL, HIGH or MEDIUM; LOW is not reported) and a place. A round after the first already reads only the commits since the last reviewed commit, and each round records that commit. Nothing says how a finding was established, and nothing keeps a later round from raising new speculative findings. `review_max_rounds` caps the rounds. *(Corrected in review round 1, F3: the first version said nothing records what a round read.)*
- **Fixes** (`src/references/skills/spec-kit-review.md`, `src/references/skills/spec-kit-workflow.md`, `src/references/commits.md`). With `premerge_findings: tasks`, which every profile sets, a CRITICAL or HIGH review finding is a `BF-###` task and all go into one fix batch. The bugfix chain of plan, tasks and implement, each with its own commit, applies to bugs in `bugs.md`: acceptance failures, user-reported bugs and everything after the first merge. `quickfix` puts them in one commit, only when the user asks. The failing-run check is per feature, so a fix's own test is never shown failing. *(Corrected in review round 1, F3.)*
- **Tests** (`src/references/rigor.md`, `src/references/acceptance.md`). Process level P3 asks for a failing and a passing run in every phase; rigor regulated fixes that. The plan's acceptance test strategy has one row per criterion and no list of cases. `test_author` is unset in every profile template (`speckit/settings.py`).
- **Checks and evidence** (`speckit/settings.py`, `speckit/review.py`, `src/references/evidence.md`). A check runs at `phase`, `tail` or `review`. Its evidence file holds a result on line 1 and no commit, so a pass never goes stale. The agent writes every evidence file by hand.
- **Size limit** (`spec-kit-mcp-server/test_skills.py`). Skills, references and templates are at 349,994 of 350,000 bytes.
- **Measurement.** No tool reports rounds, bugs or volume per closed feature. The server lists changed paths but counts no lines. A squash merge leaves one commit per feature on the base branch, so commits by kind and the time per stage survive only in a kept history or change record, or on a branch nobody deleted.
- **Size** (`src/references/sizing.md`). A feature's size is declared at specify, before any code, and never compared with the diff. Feature 002 was declared M at about 15 files and changed 36. A confirmation of assumptions took one more final-review round (round 4, on the commit round 3 had reviewed); such a round already does not count toward the cap, and the server already parses the `Confirm at` rows. *(Corrected in review round 2, F6: the first version said two rounds.)*

## Target architecture

Nothing new is introduced at the level of components. The same four parts keep their roles: the skills say what the agent does, the references hold the rules, the server reads files and reports, and a script does what must not depend on the agent's wording.

**After the epic, a feature runs like this:**
1. The plan lists, per criterion, the cases its tests must cover.
2. A fresh agent writes the acceptance tests from the spec and that list. They are run failing once and frozen.
3. Implementation proceeds phase by phase with a passing run each. *(Background checks are dropped — the owner, 2026-12-18.)*
4. The first final-review round reads the whole diff. Each finding is confirmed, with its reproduction, or unconfirmed.
5. The owner chooses the fix batch. Each fix is recorded and committed with its failing test in one commit.
6. A later round reads only the fix batch, as today. Unconfirmed findings outside it are not raised; a confirmed defect is valid anywhere. The owner's confirmations are recorded without a round.
   *(The measured size is dropped — the owner, 2026-12-18.)* A round's record is committed with the fix batch or the close.
7. One acceptance round on the final commit.
8. The report shows what the feature cost in rounds, commits and lines.

## Seams and contracts

| Seam | Today | After the epic | Owner feature |
|------|-------|----------------|---------------|
| A finding row in a final-review round | id, severity, place, fix | adds the evidence class and the reproduction for a confirmed one, in columns placed before the task column so the existing fix-commit check keeps reading the last cells | #1 |
| Next actions after a round | a fix round whenever a finding is open | defer offered when only unconfirmed MEDIUM findings are open | #1 |
| The record of a bug's fix | bug entry, plan section, task, fix: separate commits | one commit where the project's setting says so; a failing run per fix | #2 |
| The plan's acceptance test strategy | one row per criterion | adds the case list per criterion; a test task names its cases | #3 |
| The process-level table, failing and passing runs | P3: both in every phase | P2 and P3: one failing run per feature; the passing run per phase stays; P1 and test-after unchanged | #7 |
| The profile template | `test_author` unset | `fresh` proposed at standard and regulated | #3 |
| A check's timing | `phase`, `tail`, `review` | unchanged — row #8 dropped | — |
| A check's evidence file | result on line 1 | adds the commit, the start time and the oracle when the result comes from a pipeline (`ci:<run-id>`) ; the old form stays valid | #4 |
| The reader of a check's evidence (`_check_runs`, `_check_findings`) | PASS, FAIL, or unreadable, which blocks | adds running; a file the script writes at launch is not read as unreadable — withdrawn with row #8 | — |
| The close document's facts | health, gate line | adds the commit counts by kind | #6 |
| Who writes an evidence file | the agent | the capture script, where a command produces the evidence | #4 |
| The constitution's proposals | a test author, a formatter check and lanes already proposed | each new setting of the epic proposed by the feature that adds it | #2, #3, #8 |
| Figures per closed feature | none | a read-only server tool that reuses the existing parsers | #6 |
| The size the late stages follow | the size declared at specify | unchanged — the measured-size rule is dropped | — |
| Where a review or acceptance record is committed | a commit of its own | with the fix batch that follows it, or the close | #2 |
| The reviewer's report | the round; other files may restate it | the round only | #4 |
| An owner's confirmation of assumptions | a final-review round with the verdict AWAITING-OWNER, then another on the same commit | the gate accepts the AWAITING-OWNER round once every `Confirm at` row is settled in `decisions.md`; `Approved-by` and deviations stay in a round | #9 |

## Cross-feature decisions

| ID | Decision | Alternatives rejected | Why | ADR |
|----|----------|------------------------|-----|-----|
| ED-001 | The skill-set size limit is raised to 400,000 bytes, in feature #6, the first built (moved from #1 with the new order — the owner, 2026-12-18) | Cut text elsewhere in every feature; raise to 375,000 and cut | The owner, 2026-12-17: "Raise the limit". A phase loads a small part of the set | — |
| ED-002 | A finding is sorted by evidence, not severity: confirmed (an input and the wrong result, or a failing test) or unconfirmed. A confirmed defect is fixed before the merge in any round | A severity threshold; a lower round cap | The owner rejects a mechanical severity rule and rejects shipping defects (epic.md, *Alternatives*) | at close |
| ED-003 | A round after the first reads only the preceding fix batch. Who runs it stays with `final_review` | The same reviewer in every round; a new project setting | The owner, 2026-12-17: "As final_review says" | at close |
| ED-004 | *(narrowed in review round 1, F2: only where a failing run is asked today — P2 and P3; P1 and test-after are unchanged)* One failing run of the frozen acceptance tests per feature; the passing run per phase stays | A failing run per phase at P3; no failing run | The per-phase cycle was the measured cost; the failing run before any code is the stronger proof | at close |
| ED-005 | The case list lives in the plan's acceptance test strategy, under its criterion, built from one fixed checklist of five classes (downstream failure, UI state, concurrency, hostile input, role and tenant), each answered or marked not applicable with a reason | A separate file; a free-form list | One place the plan review, the test author and lint all read; the classes are the ones reviews kept finding | — |
| ED-006 | One script serves both evidence capture and background checks, and one evidence-file form serves both. The script is bash like the existing two and fixes the project root when it starts, so a detached run writes into the right tree (review round 3, H5) | A server tool that runs commands; two scripts | The server runs no command (epic.md, *Cross-feature rules*) | at close |
| ED-007 | Every changed default arrives as a setting whose absence keeps today's behaviour, proposed by the profile template for new projects: the one-commit fix, the `background` timing, the fresh test author, and whatever #9 changes | Change the behaviour for every installed project at once | `AGENTS.md` principle 6; an installed project must not change under its owner | — |
| ED-009 | An unconfirmed CRITICAL, HIGH or security finding is not deferred by default: the owner rules in quoted words, or the next round reads that finding's place, carried over by its id, and confirms or refutes it. Security means the category security or a place under `trigger_paths` security (review round 2, F7, F15) | Defer every unconfirmed finding | A reviewer could label a real defect unconfirmed and no check would catch it (review round 1, F1) | at close |
| ED-010 | *(narrowed in review round 2, F8: at P2 and P3 only)* Every fix shows its own test failing, taken before the fix or with it reverted | The feature's one failing run covers later fix tests | A one-commit fix could ship a test that never failed (F2) | — |
| ED-011 | *(withdrawn with row #8 — the owner, 2026-12-18)* A running background check has its own state, outside the `waiting` list that feeds the stop answer, and a time limit after which it reads as never finished. The limit makes that state depend on the clock, which no derived state does today — open for the owner (review round 2, F11). Staleness is the check's `paths=` matched (`_matching`) against the paths changed since the commit the run started at; `_stale_since` works on lanes and is not the primitive (corrected in review round 3, H2). A round's verdict waits for running checks, so a failure lands in the same fix batch (H4) | Reuse `waiting` | `waiting` would stop the agent before the review (ADR 0011, decision 5); a dead run would hold the gate for good (F5) | — |
| ED-012 | The loop report is a read-only server tool. It adds the one line counter the server lacks, which #9 reuses, and counts from commits, not from the feature folder, which the close makes cold (review round 3, H6, H8) | A shell script | It reuses the parsers of `speckit/artifacts.py` instead of a second parser (O5) | — |
| ED-013 | A new rule for review rounds applies to a round that carries the new columns; the review template carries them. No rule keys off an install date | Lint by date | The server stores nothing and knows no install date (F6) | — |
| ED-014 | *(withdrawn — the owner, 2026-12-18: "drop 8 and 10"; before that open — review round 2, F2 to F5: it would amend ADR 0005 and the no-downgrade rule of `sizing.md`; the declared size governs through implement; the measure is not defined; the risky paths are the existing `trigger_paths`, unset below regulated; it must arrive as a setting, ED-007)* The stages after implement follow the size the diff shows, not the size declared; review depth follows risk (paths the project marks, security level), not size | Keep the declared size throughout; shrink the review with the size | Feature 002: 327 product lines carried 815 lines of paperwork, yet held three HIGH logic defects | at close |
| ED-008 | A consumer project's own rules are not touched. Where one contradicts a changed rule (a failing test first in every phase, a coverage percentage), lint or the constitution's amendment says so | Override project rules | The constitution belongs to the project | — |

## Sequencing constraints and parallelism

- **Order ruled by the owner, 2026-12-18: #6 → #4 → #2 → #7 → #9 → #1 → #3.** The rows whose saving is certain come first; #1 and #3, whose saving depends on defects prevented, come after and #6 measures them. #8 is dropped. The bullets below that name another order are superseded; their reasons for building one row at a time still hold. #6 raises the size limit; #2 no longer needs #1's finding row, since ED-010 stands by itself.
- **#6 first** (review round 1, F9). It gives the baseline on features closed under today's settings. It is not a gate: the other rows proceed whatever it shows (the owner, 2026-12-17: "yes apply all").
- **#1 next.** It raises the size limit the others need, and #2 builds on its finding row.
- **#2 after #1.** The one-commit fix starts from a confirmed finding's failing test.
- **#3 after #2**, not beside it: both change the implement procedure, and two branches editing the same step conflict.
- **#7 after #3, #4 after #7, #8 after #4**, for the same reason; #8 needs the evidence-file form of #4.
- **#9 last.** It is the trial feature of EAC-012: by then every other row is installed, at the owner's word, since the installers run only when the owner asks.
- **#5 is dropped**: folded into the rows that add each setting.
- **If the epic must stop early**, #9 goes first, then #8. Each feature is complete by itself. The trial of EAC-012 is then the last row built. #9 as the trial measures #1 to #8, not its own rules (review round 2, F12).

## Rollout, migration, rollback

- **Rollout.** Each feature merges and is installed alone. With no new setting written, an installed project behaves as before (ED-007), except for the two rule changes that are not settings: the finding row and round header (#1) and the failing-run rule (#7).
- **Migration.**
  - Open features at the moment of install: a round written before #1 has no evidence columns and is not asked for them; a round that carries the columns is checked (ED-013).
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
| *(moot — row #8 dropped)* A detached run behaves differently under Hermes and Claude Code | #8 works in one edition only | A `[SEAM]` probe in #8 before its design is fixed | Krzysztof Marecki |
| *(moot — row #8 dropped)* A background check contends with the reviewer's own runs for a local stack | Flaky failures in either | Not verified; a probe in the consumer project. Fallback: the check triggers a pipeline run and its evidence names the oracle `ci:<run-id>` | Krzysztof Marecki |
| *(moot — row #8 dropped)* A background check outlasts the review and then fails | The fix stales the round: one more delta round and acceptance round | The verdict waits for running checks (ED-011), so the failure joins the first fix batch; the cost left is the wait | Krzysztof Marecki |
| The saving is smaller than expected | The epic costs more than it returns | Directions, not numbers, are the targets; #6 measures; each feature stands alone | Krzysztof Marecki |
| Making a confirmed MEDIUM defect block the close raises the number of rounds | The epic's main measure moves the wrong way | Not counted on the existing data (review round 1, O4); #6 measures it on the first features | Krzysztof Marecki |
| A row is larger than size M, as feature 002 was against its guess | A row takes four rounds | Two rows split in review round 1; #9 makes the late stages follow the real size | Krzysztof Marecki |
| The measured features mostly predate the consumer project's December 2026 settings | Some waste is already gone | Stated with the figures; #6 can re-count on later features | Krzysztof Marecki |
