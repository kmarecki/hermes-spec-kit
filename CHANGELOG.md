# Changelog

All notable changes to the Hermes Spec Kit project.

Format: [Keep a Changelog](https://keepachangelog.com/).

---

## [Unreleased]

### Added — `always_push: until-pr`: one push while a pull request is open
- Without an open pull request the agent pushes after each commit; with one (a draft counts) it commits locally and pushes
  once, with the closing commit. A pipeline run the gate or the review needs still gets its push. `true` stays the default.
- `references/commits.md` § Pushing is the one place that says when to push; the commit procedure, the implement tail, the
  review's pipeline step and the close point at it. The server's stop rule reads `until-pr` as leave to push.
- Written down, not changed: without an `always_push` line the push is the owner's, as the implement tail and the server
  already read it; the template's "absent → the defaults shown" does not apply to this key.

### Added — owner waivers: one lint rule lifted for one feature, never silently
- **A `waiver` kind in `decisions.md`.** Taken `rule: <id>[ · <subject>]`, Source `user (<date>): "<quoted words>"`.
  The rule's errors in that feature become warnings "waived by D-### (user: …)" — at every rigor, so a rule that cannot
  be met truthfully no longer leaves a regulated feature `close-blocked` or pushes the agent toward a false record.
  An `agent:` source or a row without quoted words lifts nothing, and lint warns about it.
- **Every lint finding names its `rule`** (the rule function without `_rule_`: `test_author`, `tasks`, …); diff_scan's
  existing `check` is its id. `diff_scan` honours the same rows.
- **Never waivable**: the record-integrity findings (malformed or duplicate ids, a round without Verdict / Commit,
  frozen tests changed, a test that passed in the failing run, an unknown rigor — marked `waivable: false`), merge
  conflicts and conflict markers, secrets and forbidden files, and the close gate's own checks.
- **Never silent**: `close_feature` returns `facts.waivers` and a `- Waivers:` line in `facts_md`; the drafted change
  record has a **Waivers** row. The `## Facts` block gains one line.

### Added — evidence capture: the agent no longer retells a command's output
- **`src/scripts/spec-kit-capture.sh`** runs one command for a feature and writes `evidence/<name>.txt`: `RESULT:
  PASS | FAIL` from the exit code, the command, `exit · commit (+ uncommitted paths outside the feature) · started ·
  took`, then the output — whole under 16 KB, else its start, its failure lines and its end. A run killed before it
  ends leaves `RESULT: FAIL … interrupted`, never the earlier result; stdin is closed; ids and names that leave the
  evidence folder are refused. Installed by both installers with the other scripts.
- The steps that save a command's output (failing and passing runs, probes, checks, lanes, demo, acceptance
  files, the review's commands and security scans) name the script; `evidence.md` describes the file once.
  Pipeline summaries (`tail-ci.txt`, `final-ci.txt`) and tool answers stay written by the agent.
- The final-review round is the only copy of the reviewer's report; a round's evidence files hold command output only.

### Changed
- Lint's failing-run check reads a captured file by its output: a failing-run file whose command passed, could not
  run or did not finish is reported; the header's own `RESULT: FAIL` and exit line never count as a failing test.

### Added — the loop report: what each closed feature cost
- **`loop_report`**, a read-only server tool (22 tools). Per closed feature, or one, and in total: final-review rounds
  (all, and those that reviewed code), acceptance rounds, bugs, commits by kind, lines by class — paperwork under
  `specs/`, workflow documentation (ADRs, design docs, the agents file, the changelog), test, product — the
  paperwork-to-product ratio, and the declared size against the size measured by changed product and test files.
  Every figure names its source; a figure without one says why (`no git`, `branch gone`, `no commits found`).
  Lines come from the commit that landed the feature, found by what it changes, so a squash commit whose message
  names neither the feature nor its branch is still found.
- **The close facts carry the feature's commits by kind** (`- Commits by kind: …`), read from git at the close, so a
  project that squash-merges keeps them after the branch is deleted; under rigor regulated the line is in the
  change record's facts.
- **Skill-set size limit raised to 400 KB** (from 350 KB), for the rows of epic 001-leaner-loop that add text.
- Active time per stage is not reported: measured from commit gaps it read 11 minutes for a whole feature.

### Added — a blocked task no longer stops a feature; the server says when the agent may stop
- **`[BLOCKED: BUG-NNN | D-### | env]` on an open task.** The implement skill no longer halts on one task that cannot
  complete: the task is tagged with what it waits on — a bug's fix, an open question, the environment — and every other
  task goes on. A bug reference is never a reason to stop (the bugfix chain fixes it); the agent halts only when every
  open task waits on an open question or the environment. A bug that an open question names — a defect the feature
  may not fix without the owner's word — is left by the bugfix chain until the question is answered. A task never to be done is `[X] … dropped — D-###`, which until
  now was written only in the close gate's error message.
- **A blocking question holds only what depends on it** (preflight 6). It is asked once and recorded in `decisions.md`
  as kind `ask`; the tasks that depend on the answer carry `[BLOCKED: D-###]`; everything else proceeds. What the
  question is about is not done while it is open. Answered: a `ruling` row, and the ask's last cell reads `answered D-###` — the word alone, or a row that is not a
  ruling, closes nothing.
- **`get_next_actions` → `stop` and `waiting`.** From phase 4 on, one answer computed from the files: go on, with the
  next step and its skill, or stop, with the reason — every open task waiting, the review at its cap or awaiting the
  owner, a missing approval, manual criteria waiting for the user's words, a gate that needs a push the agent may not
  make. `waiting` lists each blocked task with its reference (and whether that is already settled) and each open
  question; the phase card and `context.md` show it. Preflight 7 is the rule: finishing a step is never a reason to
  stop, and the answer overrides no BLOCK, STOP or ASK of a skill.
- **Lint** (`_rule_blocked`): a tag in another spelling, on a line that is not read as a task, or naming a bug or
  decision that does not exist is an error; a settled reference, the tag on a done task, `env` without
  `evidence/<task>-env.txt`, and an open `ask` no task waits on are warnings (the last an error under `regulated`).
- **The environment before the first end-to-end test** (implement step 0): `acceptance_e2e_ready`, else `run_local` —
  the key is the project's permission to start the stack — else the end-to-end tasks are `[BLOCKED: env]`.
- **The pipeline in the implement tail** when `ci_before_pr: required`: push (`always_push: true`), read `ci_status`
  of the head commit, save `evidence/tail-ci.txt`; a pipeline that starts only with a pull request is noted for the review (a draft PR
  only by the PR rule of `commits.md`).
- When every remaining task is blocked the agent stops at once: no tail, pipeline, review or acceptance round runs
  for half a feature (the owner's ruling, feature `002-blocked-tasks-and-stop-rule`, D-006).

### Fixed — a bug logged during implement no longer ends the implement phase
- **The derived phase stays 4 while a planned task (`T###`) is open, whether or not `bugs.md` exists.** Before, any
  `bugs.md` moved the feature to phase 5 (test), and `advance_phase` to 5 then skipped the open-task check — an agent that
  logged a bug mid-implement, as the skills tell it to, was shown the test phase with its tasks unfinished and the
  implement tail not run. With every planned task done, a `bugs.md` still means phase 5: bugfix tasks (`BF-###`) are
  worked there, as before. Closed, reopened and close-blocked features are unchanged. (feature `001-phase-holds-with-bugs`)

### Added — a reviewer on another model of the same family
- **`final_review: other-model`** — between `fresh` and `other-agent`: another agent, or a fresh-context sub-agent on a
  model that implemented nothing; another model of the same family counts (Sonnet reviewing Opus), the same model does
  not. The implementing models are tasks.md's new `**Implemented-models**:` line plus the Co-Authored-By trailers of the
  feature's `feat:`/`fix:` commits, compared as ids (`Claude Opus 5.5` = `claude-opus-5-5`). Lint: not a fresh context,
  no implementing model recorded, or the reviewer's model among them → error under regulated. Regulated allows it.

### Changed — a hand-off distils the design; a close leaves design documents clean
- **`spec-kit-discovery` D6 distils `design.md`.** Through its cycles a discovery design collects finding
  ids, rounds, the story of what was cut and mechanisms that moved to a later version; a reader who meets
  the old text beside the new builds the wrong thing. At the hand-off the annotated text moves to
  `design-history.md` (cold), `design.md` is written again as what is to be built — every `SC-##` and
  `DAC-##` kept, later versions a line each — `decisions.md` gains `## Superseded` (ruling, by, what still
  stands), and a reader other than the author checks the copy (`**Distilled**: … checked by …`).
  The epic reads the brief, the distilled design, the rulings in force and the spikes — not `review.md`
  or `design-history.md`.
- `discovery_status` checks it once `design-history.md` exists: a scope row or criterion lost from
  `design.md` is an error; a finding id left in it, no named checker, a reversed ruling missing from
  `## Superseded`, and a hand-off without a distilled design are warnings. A superseded ruling is no
  longer asked of the epic plan.
- **A feature close leaves design documents saying what is built now** (`spec-kit-summarize`): present
  tense, no bug / task / round ids, no replaced text beside the new. Lint warns when `## Current Design`
  of a closed feature cites a bug, a fix task or a round.
- **The close lists evidence that may leave the tree** (`archive_feature`, `references/evidence.md` Cold
  evidence). Measured on a regulated project with 79 features: 173 MB under `specs/`, 75 % of it committed
  screenshots. On a closed feature the tool returns `evidence_remove` — result files over 100 KB and images
  the project keeps outside git or that no document cites — for one line of the close's approval list. It
  changes and deletes no evidence file; text logs stay as written.
- **The close promotes what the seam probes found** (`spec-kit-summarize` [Seam findings]): for each probe
  of the feature, what the next agent would get wrong without it goes — in one to three lines, through the
  approval list — into the module design doc's seam row (a new *Traps* column) or AGENTS.md; `close.md`
  records `**Seam findings**:`. The probe file itself stays cold.
- **Under rigor regulated a text evidence log over 20 KB is a lint error** (a warning elsewhere): the log
  is summarised before it is committed. Probes stay exempt, and a closed feature is not judged again.
- The driver discovery (`specs/discovery/001-headless-driver`) is distilled: 213 finding and ruling tags
  down to rulings and spikes only, the 2.0 guard and clean-environment designs reduced to roadmap lines.

### Fixed — a discovery's record survives a squash and a late review
- A discovery's files no longer cite commits: `discovery_status` warns when the brief, the design, the
  review, the rulings or the spike plan name a commit hash or range — a squash merge would leave the
  reference pointing at nothing. The record names rounds, findings, rulings and sections.
- A design round recorded after the cycle's readiness round makes that verdict stale: the stage goes
  back to D5 until a readiness round covers the delta.

### Changed — discoveries, epics and specs may only grow by decision
The first discovery grew from 12 to 20 scope rows over six review cycles: every true finding was
accepted into 1.0, and no round asked what could leave.
- **Discovery**: the brief sets a goal sentence and an **appetite** (`**1.0 scope cap**: N rows`);
  `discovery_status` reports `scope` and errors when the `must` rows exceed it. Scope rows carry
  Priority (`must` / `could`), Origin and Cost. Findings gain the outcomes **defer** (the default for
  a true finding that does not change the design) and **accept-risk**. The devil's advocate is
  briefed with a fixed text (`discovery-da-brief-template.md`) that asks, every round and for the
  whole design, what can leave. From the third cycle a **cut round** (`D2 cut`) comes first. The
  hand-off check requires the `must` rows only.
- **Epic**: an appetite, `must` / `could` feature rows (the cut line), an added feature displaces a
  row or raises the appetite by an `ED-###`; the review asks which rows can go.
- **Spec**: an `## Out of scope` section; an acceptance-criteria budget per size (S 1–2, M ≤ 7); a
  review finding that asks for behaviour the spec does not contain is a follow-up, not a fix task.

### Added — `spec-kit-discovery`: a design worked out and spiked before an epic
- New optional workflow, a sibling of specify and epic, for projects that set `discovery_dir` in
  `specs/git-conventions.md`: **D1 frame** (`brief.md`) → **D2 design ⇄ devil's advocate**
  (`design.md`, `review.md`, `decisions.md`) → **D3 spike plan** (`spikes.md`) → **D4 spikes**
  (`spikes/SP-###-name.md`) → **D5 reconcile** (readiness verdict) → **D6 hand-off** to an epic.
- High-level design only: no code-level design in the document, and spike code is never committed.
- Every devil's advocate finding is verified against its source before it gets an outcome; the
  owner's rulings are quoted as `DD-###`. Who attacks the design is the new key `discovery_da`
  (`fresh` · `other-model` · `other-family` · `other-agent`; absent → by rigor).
- `spec-kit-epic` reads a discovery named in `**Discovery**:` and does not decide its rulings again.
- Five templates (`discovery-brief`, `discovery-design`, `discovery-review`, `discovery-spikes`,
  `discovery-spike`).
- **A discovery may loop.** A row in `brief.md` → `## Refinements` (the owner refines the design, adds a
  constraint, or the verdict was NOT-READY) opens the next cycle, which runs D2 → D5 on the delta;
  earlier spikes are kept and marked still valid or `invalidated`. No cap on cycles.
- A blocking finding that is accepted or ruled stays open until its `Applied in` cell names where it
  was applied, so `discovery_status` does not move past D2 before the design is changed.
- New tool **`discovery_status`**: the cycle, the stage, what comes next, spike counts, the next
  `SP-###` and discovery number, and lint — a finding without an outcome, a ruling not quoted, a
  finished spike without a write-up or a consequence, an invalidated spike with no successor,
  accepted without a READY verdict (regulated: without a named approver); code in `design.md` is
  a warning. **Hand-off coverage**: once an epic names the discovery, an acceptance criterion
  (`DAC-##`) missing from `epic.md`, or a 1.0 scope row (`SC-##`) or deferred spike that no feature
  row names, is an error unless the epic drops it by name; a ruling the plan does not cite is a
  warning. `project_status` lists the discoveries and hints at one that is ready but has no epic.

### Added — duplicate ADR numbers are caught
- `lint_artifacts` reports **"ADR files share a number"** as an error on every open feature, and
  `project_status` hints at it. Two features closed on parallel branches each take the next ADR
  number; the two files have different names, so git merges them without a conflict. A closed
  feature is not asked to renumber.

### Changed — the close gate, test integrity and a leaner dialogue (read `migration.md` before upgrading a project with features in flight)
- **One close gate** behind `advance_phase(5→6)`, `close_feature`, `get_next_actions` and the derived status:
  every task done, every bug `claimed | verified | superseded`, the acceptance tests frozen (unless
  `test_freeze: off`), no test that passed in the failing run, one recorded acceptance round **at every level**
  (the lightest level no longer closes on the user's word alone), the final review, `ci_before_pr`, and under
  `regulated` a clean lint. `acceptance_run: after-review`: a `deferred` criterion or an unconfirmed `manual`
  one keeps the round from passing. `regulated` needs `change-record.md` at every size.
- **Status `close-blocked`**: a close document whose gate is shut does not close the feature. `close_feature`
  hands out `- Gate: passed <time> at <commit>` with `facts_md`; a close that carries it stays closed when
  settings change later. Closes made before the `## Facts` block are untouched.
- **`regulated` cannot be weakened quietly**: a spec's lower `**Rigor**:` needs a `ruling` row naming Rigor;
  `final_review` or `ci_before_pr` written weaker than the regulated value, `test_freeze: off` (`diff` is allowed), a missing
  `**Security**:` line and requirements without acceptance criteria are lint errors. Header lines are read
  fail-closed (`**Size:** L`, unfilled template lines, an empty `**Approved-by**:`).
- **Tests are checked, not trusted**: `diff_scan` reports `skipped-test`, `tests-removed`, `test-file-deleted`;
  lint reads the `*-red*` file (no failing test in it is reported — an error under `regulated`) and asks for the `*-green*` file;
  `acceptance_freeze(red_results=…)` records the failing run per AC from JUnit / TRX — taken before the
  implementation or with it reverted, so test-after work, refactors and bugfixes can prove a test can fail;
  a test that passed there blocks the close.
- **`test_author: self | fresh | other-agent`** (optional; the constitution asks once): acceptance and security
  tests written by an agent that sees the spec, not the implementation; `**Tests-by**:` in tasks.md.
- **`checks:`** (merge checklist) — the project's own quality commands, whatever the language or tool:
  `name: phase | tail | review → command [→ block | warn] [→ paths=…]`. The output is saved with
  `RESULT: PASS | FAIL` on its first line; a failed or never-run `block` check keeps the close gate shut,
  a `warn` check is a lint warning, a path-scoped one is asked for by `diff_scan` when the diff touches it.
  The constitution proposes the block from the detected toolchain and the chosen principles.
- **`regulated` without the security profile**: a written `compliance: none` is honoured under `rigor: regulated`
  (it used to be ignored with a warning) — regulated change control without the per-feature security level,
  threat model, `[SEC]` tasks, scans and security approver. `project_status` and the phase card state it.
- **Epic skill split** into an index and `references/skills/spec-kit-epic.md`, like the phase skills.
- **Five gaps found against a real project**: `regulated` allows `test_freeze: diff` (only `off` is refused);
  a run's result file is read by the server, not committed — lint warns on a result file over 100 KB in
  `evidence/`, and the committed `final-ci.txt` stands for the passing run; for an HTTP / JSON seam the
  sanitised probe capture is the fixture; **`regulated` × size M is P2** (P3 is for size L; Security
  medium / high brings the full pre-implement review); under `regulated` the facts block lives in
  `change-record.md`, and the close's health figure is optional.
- **`ui_acceptance: e2e`**: UI criteria are accepted by the project's e2e platform (Playwright, Cypress) —
  `Verify: e2e` without a per-criterion reason or the limit of two; `manual` stays for what no tool can
  judge. Playwright example in the merge-checklist template.
- **Smaller evidence** (`references/evidence.md`): a JUnit / TRX result file is the proof — no text log beside
  it, and lint reads a RED result file; sizes S and M keep one RED and one GREEN for the whole feature;
  a text evidence file is a summary (lint warns above 20 KB; probes exempt).
- **The change record is drafted by the server** (`change_record_md` from `advance_phase(5→6)` and
  `close_feature`): fields the files answer are filled, the rest are `[FILL: …]` blanks.
- **Fewer turns**: the constitution shows its principles in one table and walks through the options
  (standard / regulated: every open row; mvp: the four key ones) without a separate rationale question;
  specify asks size and security in one prompt before writing the spec; the test skill infers its mode and
  logs bugs in one pass; the close has one approval list; a Not Done gap blocks the close instead of
  creating a bug that then blocks it; `adr_dir: none` records that no ADR directory is wanted.
- **PR timing** (`references/commits.md`): a draft PR opens at the end of implement when `review_run: pr` or
  the approval is a PR approval; otherwise after the close.
- **Server**: the logic lives in the `speckit/` package (`server.py` holds the tools); `test_units.py` added;
  the diff scan no longer misses non-ASCII paths or a `diff.noprefix` configuration; a tool crash returns
  an error with a hint.

### Changed — profiles `mvp` / `standard` / `regulated`; leanness from defaults, chaining and gates that fire on a trigger
Design and evidence: `research/lean-profiles-design-2026-12.md`. No skill, artifact or MCP tool was removed.
- **Names**: `rigor: mvp | standard | regulated`; `lean` and `strict` are read as aliases (also in `**Rigor**:`).
  `regulated` always carries `compliance: baseline`. Size budget of the skill set raised to 350 KB.
- **Keys, each optional — absent keeps the previous behaviour, except the close gate above** (`references/rigor.md`, templates carry them
  commented): `acceptance_run` (one acceptance round after the final review), `review_max_rounds` (the cap
  escalates to a person: `owner_decision`, `**Cap-decision**:`), `final_review` (+ the model in the round header),
  `premerge_findings: tasks` (findings as `BF-###` tasks with fix commit and Verified by), `test_freeze`
  (`hash` whitespace-insensitive · `diff` · `off`), `demo_checkpoint` (`[DEMO]` task), `lanes` (staleness by
  path), `trigger_paths` (`diff_scan` `missed-trigger`), `sync_before_review` + `regen` (implement tail;
  `diff_scan` `behind-base`), `ci_before_pr`, `evidence_images`.
- **Without a key**: sizes S and M chain specify → plan → tasks into one commit; with compliance the security
  row no longer raises the size and a P1 feature with Security medium / high still gets the lite pre-implement
  review; a `[SEAM]` fixture names its probe (lint); `decisions.md` gains `Confirm at` and only blocking
  questions are asked at once; a constitution without Principle 1 is asked once, with an offer to amend it.
- **Close**: `close_feature` returns `facts` / `facts_md` (CI ids, reviewer and model per round, who verified each
  bug, deferred findings, unconfirmed assumptions) for the `## Facts` block of close.md; the change record points at it.
- **`demo_walk: human | e2e`**: an e2e run of the slice (`acceptance_e2e`, saved as `evidence/<TASK>-demo-e2e.txt`)
  may stand in for the human walk at the `[DEMO]` task; assumptions then wait for the final review.
- **Delivery answered once**: the constitution asks about the pipeline, branches, deployment and end-to-end
  testing by project purpose (web, mobile, library, CLI, game, embedded, …) and writes `deploy`, `environments`
  (git-conventions), `e2e_env`, `run_local` (merge-checklist) beside the existing CI and acceptance keys;
  `project_status.delivery` lists what is unanswered; lint warns on an e2e AC nothing can run.
- **Contradictions removed** (audit of skills, references and templates): one base-branch key (`branch_source`;
  `base_branch` dropped from the merge checklist), the close gate, the `history.md` default, who runs the devil's
  advocate and that objections are not capped, when `**Approved-by**:` is required, the RED-file rule, the seam
  probe at rigor mvp, commit messages (one table, in `commits.md`), evidence file formats. Copies of size,
  security level, implementers and follow-ups in the review round, close and change record became pointers.
- **Derived, not hand-kept**: new `bugs.md` files have no Summary table, counters or file-level status — a bug's
  status lives in its entry and the counts come from the server (an existing table is still linted). The epics
  index keeps one static row per epic; `project_status.epics` reports status and progress from the feature
  folders; feature rows no longer copy PR, health and ADRs. The evidence per bug and per epic is unchanged.
- **Commit messages stay the agent's**: `commits.md` fixes only the subject prefix and says what the subject and
  body must carry (what and why, decision and alternative, how verified, what is left); nothing generates them.
- **Server restructured**: `server.py` (2,500 lines) is now the tool definitions only (700 lines) over the
  `speckit/` package — settings, artifact parsers, review gates, state, and `lint.py` / `scan.py` as registries
  of one function per rule or check. Behaviour unchanged (every integration check passes unmodified).
  `test_units.py` tests the package directly. Both installers copy and compare the package.
- **Skills are indexes**: review, implement, workflow, summarize, test, tasks and constitution list their steps
  in one line each and name the section of the full procedure that holds the detail; restated rules moved to
  their one home (skill text 61 KB → 49 KB). The workflow skill routes from the server's `available_actions`.
- **One source of truth**: a key is read from one file (lint warns when it is in the other); `regulated` implies
  baseline without a second key; the constitution does not restate rigor or branch settings; a finding is written
  once and cited by id.
- **Epic**: rigor scaling (mvp: E1–E3 in one pass), light epic for an MVP, `**Feature defaults**:`, `## Follow-ups`
  in features.md, compliance rows; `project_status` lists epics with open follow-ups.
- **Constitution**: amends a constitution older than the principles instead of halting (`project_status`
  `constitution_state`, `profile`); writes the profile's keys after one confirmation table; asks greenfield
  projects once for CI, base branch and merge style; proposes CI keys, lanes and trigger paths from a brownfield
  repository; records `Graduation:` for mvp.
- **Server**: `_keys()` parser for both files, `keys` / `pre_implement_review` / `assumptions` / `facts` in the
  state, the set keys on the phase card (still ten lines); `test_workflow.py` covers every key absent and present.

### Added — `context.md` per feature; the close makes the folder cold
- `get_next_actions` generates `specs/<feature>/context.md` (≤ 2 KB, no timestamp: phase-card facts, FR list, AC
  outcomes from the latest acceptance round, open assumptions, "Read next" with open tasks / bugs, the cold files).
  Preflight 5: read it first, open other artifacts only as the phase needs them, never a closed feature's folder.
- `archive_feature` (close step 3b, every level): history.md entries → `history-archive.md`, verified / superseded
  bugs → `bugs-archive.md`, earlier review rounds → `review-archive.md`; `Implemented-by` and `next_id` read the
  archives; closed features' context.md says **COLD**.

### Changed — process level P1 / P2 / P3 (size × rigor) scales the ceremony
- `references/rigor.md`: one table sets, per level, the RED evidence file (P1 none · P2 `[AC-]`/`[SEAM]` phases · P3 every
  phase), the devil's advocate (P1 final required inline, pre-implement optional · P2 pre-implement required, final
  optional · P3 both, by a different agent; objections never capped), commits and lint cadence, re-runs (cite CI),
  final-review length caps (30 / 80 / 150 lines; later rounds = the delta), close (P1/P2 health = the server's score),
  `history.md` (P3 only unless `history:` is set) and the archive step (`review-archive.md`, `bugs-archive.md`,
  `history-archive.md`). Sizing rows that moved there were removed from `sizing.md`.
- Server: `process` and `health` in the state and on the phase card; RED-file lint by level; line-cap and 40 KB archive
  warnings; `next_id` reads `bugs-archive.md`; the history default follows the level.

### Added — `review_run: pr`: the PR's required checks are the final review's evidence
- On projects whose PRs carry required checks, the final review reads them (`pr_checks`) on the reviewed commit and
  cites each as `ci:<run>/<job>` instead of re-running the suite; only the diff scan, probes, rulings and checks CI
  did not run stay local. A required approval may be the PR's (`**Approved-by**: <name> — pr:<id>`).
- Server: `review_run` in the state and on the phase card; lint warns when a `ci`/`pr` round cites no `ci:<run>`.

### Added — final review can run the checklist in CI (`review_run`)
- `specs/merge-checklist.md` is project-owned: every key, item and table may be edited or dropped; absent = default.
  `review_run: local` (default, unchanged behaviour) or `ci`: the review pushes, queues `ci_jobs` with the project's
  `ci_queue` / `ci_status` commands on the reviewed commit, cites each succeeded job as `ci:<run>/<job>` and runs
  skipped or unmapped checks locally (`templates/merge-checklist-template.md`, review full procedure *CI RUN*).
- The 8 full-procedure references no longer repeat the Hermes → Claude tool mapping (the Claude edition's SKILL.md note carries it).

### Changed — one PR per feature; no re-runs on CI-validated code; scoped AC matching
Lessons from a consumer feature that was merged after implement and then needed a second, docs-only PR
for accept / final review / close — where the full suites were re-run twice on unchanged code and
chased unrelated, load-induced timeouts.
- **One PR per feature** (`references/commits.md`): spec, code, evidence, acceptance, final review and close
  travel in one pull request, opened after the close. Implement no longer offers a PR; asked early, the agent
  warns that it splits the feature and records the ruling. Summarize opens THE PR.
- **Deployed-environment ACs are settled in the plan** (`references/acceptance.md` §2): pre-merge run (branch
  deploy — ask first — or a local/ephemeral stack), a lower level in the PR, or a post-deploy follow-up on the
  ticket (an SC, never a task). Tasks may not depend on the feature's own PR being merged or deployed. An AC
  proven by a whole existing suite is `command`, not `integration`.
- **No re-runs on CI-validated code**: when only specs/docs/evidence changed since a code commit whose `ci:<id>`
  ran the suites green, accept cites that run (`**Runs**: ci:<id>`) and the final review cites it for
  build/test/lint instead of re-running them (diff_scan and the merge-tree check still run).
- **Failures outside the feature**: one isolation re-run; passes → ask the owner; out of scope →
  `acceptance_status(flaky=…)` + a `**Flaky**:` line with the evidence and the quoted ruling. No bug in this
  feature, no environment chasing.
- **MCP `acceptance_status`**: AC matching is scoped to the files on the feature's `[TEST] [AC-###]` tasks
  (TRX `TestMethod className`, JUnit classname / testsuite file) — another feature's `AC-004` test no longer
  "passes" this feature's AC-004 (`foreign_ac_matches`, `scoped_to`); a foreign failing test is still a
  regression. New `flaky` parameter reports named regressions without blocking. Tests added.

### Added — agent commit trailer
- Every spec-kit commit carries `Spec-Kit-Agent: <agent>`; Hermes also adds a `Co-Authored-By: Hermes Agent` line
  (Claude Code keeps its own). Git history now shows which agent wrote each commit, and `Implemented-by` also reads
  the trailers of the feature's `feat:`/`fix:` commits (`references/commits.md`, `evidence.md`).

### Added — security compliance profile `baseline` (opt-in)

- Security level scales evidence **on top of** the process level (`compliance.md` §6): medium → `[TEST] [SEC]` keeps
  its RED file at every level, abuse cases in the final §4; high → the security pass of the devil's advocate by a
  different agent even at P1 / P2, approver (may be the PR's), change record required (close gate). Budget 260 KB.
- `compliance: baseline` in git-conventions turns on: a per-feature `**Security**: none | low |
  medium | high` level asked at specify (`none` skips the assessment); four extended Security &
  Privacy rows for medium/high; a `## Threat Model` (STRIDE) for high; `[SEC]` task marker with
  negative tests per authorization row; merge-checklist security scans (S1–S5); a named human
  `**Approved-by**:` for high, enforced by the close gate; `Security` field on bugs; security row in
  the change record. New reference `references/compliance.md`; lint warnings for the missing pieces.
- `docs/compliance.md` — ISO/IEC 27001:2022 Annex A, NIS2 Art. 21(2) and NIST SSDF mapping; the
  `formal` profile documented as a future upgrade (not implemented).
- Skill-set size budget raised from 250 KB to 256 KB (rigor + compliance together are ~255 KB).

### Added — project rigor (lean / standard / strict) and Hermes ↔ Claude Code parity checks

- **`references/rigor.md`**: `ceremony = rigor (project) × size (feature)`. The constitution asks
  **Level 0 — context** first (hobby / indie / team / platform / regulated) and recommends rigor,
  doc scale and compliance; `rigor:` goes into git-conventions (absent = standard), a spec can raise
  it (`**Rigor**:`), lowering needs a ruling. Principle defaults: matrix → rigor → traits.
- **lean**: trunk — commits on `main` (`blocked_branches: none`, preflight allows it); 4 principles
  asked; TDD from Principle 1 (C → `> **TDD**: test-after`, no RED files, freeze after GREEN);
  default size S; two commits per feature; no acceptance loop (the gate opens without
  acceptance.md); a self-check final round; change record optional; history never.
  **strict**: RED/GREEN always, other-agent review + human approver for L, change record
  required, history always. The floor never moves.
- TDD is no longer asked per feature — tasks reads Principle 1 (asks only when there is none).
- Constitution: **Engineering guidelines** section (layout and boundaries of the option, lint /
  format config, testing shape per purpose, coverage per rigor); in standard / strict every MUST
  becomes a merge-checklist P-item.
- Server: `rigor` in the state and on the phase card; history default from the rigor; lint skips
  RED-file warnings for test-after, probe and change-record warnings for lean, warns on a spec
  lowering the rigor without a ruling and on trunk outside lean.
- Gates that the rigor rules promise are mechanical: `diff_scan` on trunk (rigor lean, HEAD on the
  base) scans from the feature's spec commit instead of an empty merge-base range; strict + size L
  needs a named human `**Approved-by**:` in the latest final round (`_approval_required`, shared
  with the compliance profile); lean without `acceptance.md` lints the final round for its oracle;
  the test-after header regex is line-anchored (the tasks template's example text no longer
  switches RED warnings off); `history:` ships commented so the rigor decides it.
- **Parity**: `install-claude.sh` refuses to link a Hermes tree that differs from `src/` (run
  `install.sh` first, or `--from-src`); design's argument hint advertises `map`;
  `test_skills.py` generates the Claude edition in a temp dir and checks it against the Hermes
  sources (same skills and steps, no untranslated names, every named file present, references
  byte-identical) and that every `spec-kit/…` path in the Hermes sources exists.

### Added — project documents at setup: scale, `design map`, retroactive ADRs

- **Constitution Step 7 — project documents**: asks the scale (*small*: no ADR / design / epic
  dirs · *platform*: `adr_dir`, `design_dir`, `epics_dir`), writes the keys, points them at existing
  doc dirs, creates `AGENTS.md` from `AGENTS-template.md` (previously never installed) or patches
  its spec-kit block, then routes platform projects to `design map`.
- **`spec-kit design map`** (full procedure `references/skills/spec-kit-design.md`): brownfield —
  recover deployables / entry points / wiring / data owners / trust boundaries → `system.md` →
  proposed module split (5–12 modules; a deployable is not a module; god libraries are debt) →
  module docs (existing docs absorbed / linked / kept, never deleted) → index existing ADRs +
  ≤ 10 `Accepted (retroactive)` ADRs for undocumented de facto decisions → module map
  `[design_dir]/README.md` (`design-index-template.md`). Greenfield — target `system.md`,
  planned module map, ADRs 0001–0003 from the decision tree. Every step waits for approval.
- `project_status` hints `design map` when `design_dir` has no `system.md` / module map; the plan
  takes `**Modules**:` from the module map; ADR template gains `Accepted (retroactive)` + *Decided*;
  design-doc status `current | target`.

### Changed — constitution split by mode; coverage widened to 11 purposes / 44 options

- `constitution-tables.md` split into **`constitution-detection.md`** (brownfield only) and
  **`constitution-greenfield.md`** (free-text, wizard, architecture options — greenfield only); the
  free-text and wizard steps moved out of the full procedure. A brownfield setup loads ~57 KB
  instead of ~76 KB and never reads the greenfield tables.
- New purposes **J Systems Software** (kernel / driver, engine / runtime / compiler, HPC) and
  **K Business Platform** (low-code, platform code, marketplace apps); broadened **A Applications &
  Services** (+ A6 event-driven / workers / streams), **G Extensions & Integrations** (+ G4 IDE /
  Office / Figma / chat-bot / SaaS-marketplace plugins), **H Research, Data & ML** (+ H4 data
  platform, H5 ML training & serving), **D** (+ D4 smart contracts), **F Game / XR** (+ F4 XR /
  spatial), **I** (+ I4 connected fleet).
- **Level 1.5 project traits** (runs where · regulated domain · lifecycle) with trait rules on the
  defaults (safety-critical → strict testing / review / docs; regulated / personal data → suggests
  `compliance: baseline`; modernization → characterisation tests, strangler-fig, cut-over ADR).
- **Other** path: closest purpose + the agent's own options, marked *(not from the reference tables)*.
- Detection adds C / C++ (CMake, Meson, vcpkg, Conan), F#, PowerShell, Zig, Haskell / OCaml, Julia,
  Fortran / MPI, COBOL, kernel / eBPF, dbt, Spark / Databricks, ML pipelines, Salesforce, Power
  Platform, VS Code extensions, Office add-ins / Figma plugins, smart contracts, stream workers.
- Constitution template: a *Traits* line; the monorepo example's purpose letter fixed (was G, is C).

### Changed — architecture options refreshed to 2026

- New options **A5 AI-native / Agentic** (model gateway, retrieval, tools / MCP, eval harness) and
  **E5 MCP Server / Agent Tool** — 27 options; ⭐ default per purpose (A2 Modular Monolith, B1, C2,
  D2, E1, F1, G3, H2). A4 covers scale-to-zero containers; D2 adds provenance + SBOM; E4 OpenTofu,
  Pulumi, Bicep, dbt / Dagster; removed Gatsby, Cordova, eLua, MV2-migration notes; CRA note for
  devices / clients / libraries; a short 2026 baseline (OpenTelemetry, scanning + SBOM, passkeys,
  IaC, AI-agent governance) shown after Level 3 as recommendations.
- Level 3 brackets rewritten compactly; brownfield detection adds AI app, MCP server, .NET Aspire,
  Azure Functions, SSDT, Bicep, uv; Angular → Vitest; Remix → React Router 7; Bevy row fixed
  (was E1/E2, now F1). The purpose → principle defaults became one matrix.
- `git-conventions-template.md`: the document keys ship commented — the constitution's scale
  question writes them (copying the template no longer turns on ADR / design / epic dirs silently).

### Added — epics and module design docs (opt-in)

- **`spec-kit-epic`** — an epic is one body of work in *time*, run through the same shape as
  a feature in `[epics_dir]/NNN-name/` (NNN = the tracker's epic number, e.g. the ADO epic;
  else `next_id kind="EPIC"`): **E1 specify** `epic.md` (goal, scope and non-goals,
  `EAC-###` epic acceptance criteria with how each is verified, cross-feature rules, epic-level
  Security & Privacy) → **E2 plan** `plan.md` (current state, target architecture, seams
  today → after, `ED-###` cross-feature decisions, sequencing, rollout / rollback, risks) →
  **E3 breakdown** `features.md` (the epic's tasks are features: ordered rows with size,
  depends-on, modules, EACs, status) → **E3.5 review** `review.md` (coverage, fit, sequencing
  + **devil's advocate**: the case against the epic and the ~80 % alternative, a six-month
  pre-mortem, system-level abuse cases, the riskiest assumption; verdict GO / GO-WITH-CHANGES
  / NO-GO, required before the first feature) → **E4 build** (features run the normal
  workflow; `specify` fills the row, each close flips it) → **E6 close** (every EAC verified
  with evidence, close review round, `ED-###` through the ADR bar).
- **`spec-kit-design`** — a living module design doc (`design-doc-template.md` in
  `design_dir`): one bounded part of the system in *space* — purpose, components, data flow,
  seams, invariants and security (`path:line`), testing, debt, ADRs; ≤ 3–4 pages, patched in
  place, never copied to `-v2`. The plan names the modules it touches (`**Modules**:`); the
  feature close patches the affected sections with approval.
- Both are **opt-in**: `epics_dir` / `design_dir` in `specs/git-conventions.md`. A small
  project sets neither and nothing is ever created unprompted; `lint_artifacts` warns when a
  spec or plan names an epic / module the project does not keep, and `project_status` hints
  when 3+ specs share an epic or 3+ closed features share a module without the dir.

- **Epic as a PRD**: `epic.md` carries *Problem and users (why now)*, *Success metrics*
  (post-launch, lagging — today / target / measured how) and *Alternatives considered* (incl.
  do nothing) before Scope — the PR-FAQ shape for a programme.
- **Epics index** (`[epics_dir]/README.md`, `epics-index-template.md`) — the roadmap table, one
  row per epic (id · status · owner · tracker · features closed / planned), maintained by
  `spec-kit-epic` and by every feature close; `epics_index: on | off` in git-conventions.md
  (default on). `project_status` hints when it is missing.
- **`system.md`** — the reserved module name in `design_dir`: the one-page C4 L1/L2 system view
  (containers, stores, external systems, trust boundaries) every module doc links to.
- **Close widens "docs the diff makes wrong"** to runbooks (`runbooks_dir`) and adds one
  Keep-a-Changelog *Unreleased* line (`changelog`); both opt-in keys in git-conventions.md.

### Changed — leaner tiers, the change record, devil's advocate

- **Size tiers are progressively leaner in workflow and artifact length — never in evidence**
  (`references/sizing.md`, `references/evidence.md`). S is for a single bugfix or a small
  enhancement: a few-line spec (1–3 FRs, 1–2 ACs, one Security & Privacy line), a half-page
  plan, a flat task list, one commit for spec+plan+tasks, no pre-implement review. M runs a
  **lite** pre-implement review (coverage, underspecification, codebase fit, design soundness
  + devil's advocate), L the full one. Every tier saves RED/GREEN files per phase and a probe
  per seam, and ends with an acceptance round that documents every AC — automated where a
  harness exists, `manual` with the user's quoted confirmation where none can.
- **`change-record.md` at close** (`change-record-template.md`) — the one page an auditor
  reads: ticket, branch/PR, size, what/why, Security & Privacy impact, data/config changes,
  implemented-by, reviewed-by (agent + human PR reviewer), verification, decisions, deployment
  approval, rollback, follow-ups, and the timeline from git. `close_feature` requires it.
- **Security & Privacy section in spec.md** (authorization / tenant boundary, personal data,
  new surface, input validation, logging) — "None — because …" is a valid answer; the plan
  answers each non-empty row, the pre-implement review checks it, the final review §2 verdicts it.
- **`history.md` is a project setting, default `history: large`** (git-conventions.md:
  `always | large | never`; spec.md `**History**: on | off` overrides per feature). Size L keeps
  the per-phase record (entry before every commit, `history_guard` enforces); S/M do not — the
  close builds the change record's timeline from the branch's git log
  (`scripts/spec-kit-history.sh`, before the squash) and `Implemented-by` lives in the tasks.md
  header. The MCP server stores nothing: the setting is in the files, so both agents and every
  machine see the same answer and it travels with the PR. `init_feature` writes history.md only
  under `always`; `lint_artifacts` requires it only when on. `references/commits.md` replaces
  `auto-commit.md`. Commit hashes are still never recorded.
- **Final review is exceptions-only** (`review-final-template.md`): §1 is one coverage line +
  rows for ⚠️ / ❌ / ↔ / 👤 (the AC matrix lives in acceptance.md, the FR map in tasks.md). New
  verdict **`AWAITING-OWNER`** — no defect, owner confirmations pending; a specs-only Round
  N+1 with the owner's quoted answers turns it READY without a bugfix cycle. `close_feature`
  names the owner instead of sending the feature to bugfix.
- **Devil's advocate pass in both reviews** (§4 of the final round; a section of the
  pre-implement report): strongest case against + simpler alternative, pre-mortem, abuse cases
  per seam, riskiest assumptions; concrete break attempts and "would this test still pass if
  the code were wrong?" after implementation. ≤ 5 objections, each answered (accepted /
  rebutted with evidence / deferred); unanswered blocks READY for L, where it runs as a separate
  sub-agent. The final review reads code and spec **before** decisions.md.
- **One close template.** `implementation-summary-template.md` is gone; `close-template.md`
  carries the gap table at the depth the tier needs (M exceptions, L "summarize" full).
  `implementation-summary.md` is still recognised as a legacy close document.
- **Deduplicated skills.** One-screen SKILL.md files are ≤ 60 lines; `references/skills/*.md`
  hold only the delta (clarify and refresh need none). `preflight.md` 173 → 40 lines; the
  workflow procedure 331 → 70; the tasks template is a legend plus one example, not a
  greenfield scaffold; the umbrella and workflow skills no longer trigger on phase commands.
  Whole skill set: ~85k → ~45k tokens; `test_skills.py` enforces the budget.
- `decisions.md` records only questions the **user** would want to decide; design choices
  within the plan's remit stay in plan.md (preflight check 6).
- Installers: `install.sh` moves unshipped top-level references aside (`references/local/`)
  and removes superseded full procedures; the Claude edition note block is four lines.

## [Previous unreleased]

### Added

- **Acceptance criteria and the automatic acceptance loop** (`references/acceptance.md`).
  spec.md criteria are `**AC-###** (FR-…) Given/When/Then — Verify: <level>`, the level being
  the lowest that proves it (unit · integration · component · e2e (reason) · command · probe ·
  manual (reason)). The plan maps each AC to a harness and test file; tasks tag the tests
  `[TEST] [AC-###]` and test names carry the id. Implement freezes the acceptance tests after
  their RED run (`acceptance_freeze`). After implement, `accept [feature]` (spec-kit-test
  accept mode) runs the full fast suites plus only this feature's e2e specs (only when the
  stack is up — else deferred), builds the AC matrix from JUnit/TRX (`acceptance_status`),
  logs every failure as a bug and auto-chains the bugfix loop, round after round, until PASS
  or a stop condition (5 rounds, no progress, spec or frozen-test change, run cannot
  execute). `acceptance.md` rounds (Result + Commit) gate the final review and the close.
- **Final review (phase 5.5) — mandatory merge gate.** `spec-kit-review` final mode replaces
  the optional post-implement review: requirement-by-requirement spec conformance (code
  `path:line` + proving test), every applicable constitution MUST / project rule verdicted,
  code quality and best practice, test quality, and a merge checklist
  (`specs/merge-checklist.md`, template `merge-checklist-template.md`) whose commands run with
  saved evidence. Output: `review-final.md` rounds with `**Verdict**` and `**Reviewed-commit**`.
  CRITICAL/HIGH findings become bugs. Prefers the other agent or a fresh-context sub-agent.
- **ADRs and AGENTS.md at close.** `spec-kit-summarize` harvests decisions (decisions.md
  rulings, plan rounds, research, review findings, deviations), applies the ADR bar, and
  writes / supersedes / amends project ADRs (project template, else `adr-template.md`),
  updates the ADR index, and proposes targeted AGENTS.md patches. Close documents carry an
  `## Architecture Decisions` table.
- **Size tiers S / M / L** (`references/sizing.md`): specify always asks, recommendation
  first; `**Size**:` in spec.md. S trims the templates and auto-chains specify → plan → tasks
  into one commit; L requires the pre-implement review. Evidence, history and the final-review
  gate do not shrink with the tier.
- MCP: `diff_scan` tool (merge conflicts, secrets, forbidden files, focused tests, TODOs,
  unplanned files); `next_id(kind="ADR")`; `get_feature_state` reports `size` and
  `final_review` (verdict, reviewed commit, stale); `advance_phase(5)` and `close_feature`
  require a fresh READY final review, `close_feature` an Architecture Decisions section;
  `lint_artifacts` checks review-final rounds, the Size line and the ADR section;
  `project_status` reports the merge checklist and ADR directory.
- git-conventions template: `## Documentation locations` (`adr_dir`, `adr_index`,
  `agents_file`, `merge_checklist`).

### Fixed

- **install.sh / uninstall.sh corrupted `~/.hermes/config.yaml`** when the
  `spec-kit` MCP block was written with `args:` as a YAML list (4 lines): the
  line-count `sed` left a dangling `- …server.py` line and appended a second
  `mcp_servers:` key. Replaced by `scripts/hermes-mcp-config.py`, which edits
  by indentation, keeps other servers, reuses an existing `mcp_servers:` key
  and backs the file up first.

### Changed

- **Hygiene.** (1) Assumptions log: `decisions-template.md` and preflight
  check 6 — an ASK that no human answered is recorded as an *assumption* with
  the alternative not taken, never as a self-made ruling; real rulings quote
  the user; reviews read `decisions.md` first and the close lists open
  assumptions. (2) `--no-verify` removed everywhere: hooks are the project's
  guardrails. (3) Commit granularity: one commit per phase carrying its
  status-only document changes; spec-before-code only for requirement or
  design-intent changes.

- **TDD rules that can be checked.** The "Iron Law" (delete code written
  before the test) is replaced by file-based rules: a `[TEST]` task's RED run
  is saved under `specs/[feature]/evidence/` before implementation; a `[SEAM]`
  task (database function, HTTP contract, file format, external service) starts
  with a read-only probe of the real system and its fixture must match the
  probe's shape; legacy code gets a characterisation test first; GREEN and the
  regression runs are saved too. tasks template documents `[TEST]`/`[SEAM]`;
  `lint_artifacts` warns on `[SEAM]` done without a probe file and `[TEST]`
  done without a RED file.

- **plan.md: Current Design + ADR rounds.** The plan template gains a
  `## Current Design` section (≤ 1 page, what is built; regenerated at every
  close and by refresh — the only replaced section) and a `## Rounds (ADR log)`
  section where each bugfix/reopen round appends one dated entry (Context /
  Decision / Consequences / Plan Ref) naming what it supersedes. Append-only
  plans no longer contradict themselves across rounds. `lint_artifacts` warns
  when a closed feature's plan lacks the section.

- **history.md is a record, not a story.** Fixed-field entries (timestamp |
  phase | skill | agent; Artifacts, Tests, Evidence, Commit, Note ≤ 25 words;
  ≤ 60 words total), appended by the new `append_history` MCP tool or the
  shipped `spec-kit/scripts/spec-kit-log.sh` — both stamp the real UTC time.
  Narrative moves to implementation-summary.md. `history-tracking.md` and the
  template rewritten; the Shared Commit Procedure uses the appender.

- **Skill diet.** Every `src/skills/<skill>.md` is now a one-screen checklist
  (≈40 lines: phase, persona, purpose, before-writing, steps, done-when, next);
  the full procedure moved to `src/references/skills/<skill>.md` and is loaded on
  demand. Phase skills no longer ask to load `spec-kit-workflow` — preflight
  carries the guardrails and the MCP phase card carries the state. Per-phase
  instruction load drops from 6–10 k tokens to roughly 2.7 k (most of it the
  shared preflight). `test_skills.py`
  enforces the ≤ 110-line limit and the pointer to the full procedure; both
  installers ship `references/skills/`.

- **MCP server v3 — derive-and-enforce, no persisted state.** `state.json` was a
  second source of truth that drifted (30 of 34 features out of sync in one
  deployment) and conflicted on every merge. Every tool now derives the phase
  from `specs/<feature>/` on each call and writes nothing (`init_feature`
  creates the directory + history header only). `advance_phase`,
  `close_feature`, `update_artifact`, `project_set_constitution` validate
  against disk. New enforcement tools: `next_id`, `lint_artifacts`,
  `timestamp`, `history_guard`; `get_next_actions`/`get_feature_state` return a
  ten-line phase card to re-read after compaction. Legacy `state.json` is
  flagged and ignored; gitignore template ignores `specs/.spec-kit/`. Tests
  rewritten against real files in temp projects.

### Added

- **Evidence of Done** (`src/references/evidence.md`) — every gate needs an
  oracle the agent did not author (`user`, `ci:<run-id>`, `review:<other-agent>`)
  or evidence files (`output:`, `probe:` under `specs/[feature]/evidence/`).
  Bug status split `claimed` (agent's word) vs `verified` (+`Verified-by`);
  legacy `resolved`/`fixed` read as `claimed`. The implementing agent never
  sets `verified`; summarize never changes statuses and lists unverified
  claims. History records `Implemented-by`; review labels `review:<agent>` or
  `self-review`. External seams require a real-data `probe:` whose shape the
  test fixture must match.

- **Claude Code edition** (`scripts/install-claude.sh`) — installs the same
  skills for Claude Code from the same `src/skills/*.md` sources (generated
  `~/.claude/skills/<name>/SKILL.md` with Hermes tool names translated and a
  "Claude Code edition" header), symlinks `references/`, `templates/` and
  `mcp-server/` to the installed Hermes tree so both agents read identical
  shared files, and registers the spec-kit MCP server for Claude Code at user
  scope (`mcp__spec-kit__<tool>`). Enables dual-agent hand-offs on one `specs/`
  tree (e.g. Claude Code: specify → plan → tasks; Hermes: implement).
  `--no-mcp` and `--uninstall` flags.

## [2.0.0] — 2026-07-10

Version 2 adds an MCP server for deterministic workflow state management,
decouples the constitution from the per-feature phase cycle, and strengthens
the review skill with codebase architecture analysis and a nitpick filter.

### Added

- **MCP server** (`spec-kit-mcp-server/server.py`) — FastMCP stdio server with
  14 tools for deterministic workflow orchestration: `init_feature`,
  `get_feature_state`, `get_next_actions`, `advance_phase`, `project_status`,
  `project_set_constitution`, `list_features`, `reopen_feature`,
  `close_feature`, `update_artifact`, `auto_detect_features`.
  State stored in `specs/.spec-kit/state.json` per project.
- **Project-level state model** — `project {}` namespace in state separates
  constitution status from feature lifecycle. Features start at phase 1
  (specify). Constitution is tracked via `project_status` /
  `project_set_constitution` tools.
- **Workflow bootstrap gate** — `spec-kit-workflow` checks constitution once
  per session and routes to `spec-kit-constitution` if missing. No feature
  skill ever blocks on constitution.
- **Constitution context injection** — Workflow injects constitution principles
  as guidance (not gates) when routing to feature skills.
- **Review scope boundaries** — Pre-implement review has explicit IN/OUT
  scope rules. Project-level issues go to a "Project-Level Notes" section
  instead of blocking the feature.
- **Codebase architecture analysis** — Pre-implement review scans existing
  project structure to evaluate plan fit and integration risk.
- **Best-practice validation** — Pre-implement review researches current
  recommended practices for each technology in the plan.
- **Design soundness evaluation** — Pre-implement review assesses abstraction
  level, scalability, and data flow coherence.
- **Nitpick filter** — Both review modes explicitly skip cosmetic/style
  findings. Minimum bar: finding must harm correctness, security, performance,
  maintainability, or testability.
- **Workflow integration tests** (`test_workflow.py`) — 11 tests for happy
  path, prerequisite enforcement, reopen flow, project state, and error cases.
- **Skill validation tests** (`test_skills.py`) — 12 checks for frontmatter,
  phase coverage, reference/template existence, cross-skill links, preflight
  compliance.
- **CI workflow** — GitHub Action runs tests on every commit.
- **`uninstall.sh`** — full spec-kit removal including MCP config.
- **Auto-install** of `mcp` Python SDK in `~/.hermes-venv/` during setup.

### Changed

- **Constitution decoupled from features** — Was per-feature phase 0, is now
  project-level bootstrap. Skills no longer BLOCK/HALT/WARN on constitution.
  `advance_phase` refuses phase-0 transitions.
- **`init_feature` starts at phase 1** — No more per-feature constitution
  requirement.
- **Constitution skill uses `project_set_constitution`** — instead of
  `advance_phase(feature="[feature]", from_phase=0)`.
- **Review CRITICAL severity narrowed** — No longer includes constitutional
  alignment. Covers security, data integrity, architecture violations,
  and uncovered requirements only.
- **Review post-implement checks rewritten** — Focus on architecture
  conformance, layer boundaries, error handling chains, security,
  concurrency, structural duplication.
- **MCP server rewritten to FastMCP SDK** — replaces hand-rolled
  Content-Length framing with `mcp` Python SDK's stdio transport.
- **`install.sh` writes `config.yaml` directly** — avoids `hermes mcp add`
  timeout during headless install.
- **Auto-detection of legacy v1 state** — migrates to v2 format on load.

### Removed

- **`log_bug`, `set_bug_status`, `set_bug_plan_ref` MCP tools** — bug
  tracking is purely file-based (`bugs.md` is single source of truth).
  Determined redundant to file operations.
- **Constitution as per-feature prerequisite** — removed from all feature
  skills' prerequisite tables, validation blocks, and enforcement sections.
- **Per-skill constitution context sections** — removed from
  `spec-kit-specify.md` and `spec-kit-plan.md`. Workflow context injection
  handles this once at routing.
- **`spec_kit_` prefix from MCP tool names** — tools use bare names;
  Hermes adds `mcp_spec_kit_` at the client layer.

### Fixed

- LLM no longer suggests running `spec-kit-constitution` mid-feature in
  response to review findings.
- `install.sh` no longer corrupts `config.yaml` with `grep -v`.

---

## [1.0.0] — 2026-06-10

Version 1 is the full skill-based spec-driven development system without
MCP integration. 101 commits built the workflow over ~6 weeks.

### Skills (12)

| Skill | Phase | Purpose |
|-------|-------|---------|
| `spec-kit-workflow` | — | Orchestrator — routes to phase skills |
| `spec-kit-constitution` | 0 | Project principles (brownfield/free-text/wizard) |
| `spec-kit-specify` | 1 | Feature specification |
| `spec-kit-clarify` | 1.5 | Ambiguity resolution |
| `spec-kit-plan` | 2 | Implementation planning |
| `spec-kit-tasks` | 3 | Task breakdown |
| `spec-kit-review` | 3.5 / 5.5 | Quality gate (pre/post implement) |
| `spec-kit-implement` | 4 | Phase-level TDD execution |
| `spec-kit-test` | 5 | Bug tracking |
| `spec-kit-summarize` | 6 | Close/summary with health score |
| `spec-kit-refresh` | — | Artifact reconciliation |
| Umbrella `spec-kit/SKILL.md` | — | Overview and quick reference |

### Three Development Modes

- **Specify** (default): Constitution → Specify → [Clarify] → Plan →
  Tasks → [Review] → Implement → Test → Close
- **Bugfix**: Auto-chains Plan → Tasks → Implement → Test → Close
  (with separate per-phase commits or opt-in `quickfix` batching)
- **Reopen**: Bugfix branch from closed feature, preserves original close,
  additive-only edits, re-close required

### Constitution Decision Tree

- 3 modes: brownfield (auto-detect from 60+ patterns), free-text (describe
  project in a sentence), guided wizard (3-level interactive)
- 9 purpose types (A-I): User-Facing App, Content Site, Native/Desktop,
  Library/SDK, Infra/CLI, Game, Browser Extension, Research/Notebook,
  IoT/Embedded
- 25 architecture variants across all purposes
- 12 constitution principles with purpose-weighted defaults and 3 option
  levels (Strict/Pragmatic/Permissive)
- Monorepo support with per-sub-project purpose/architecture/tech

### Key Behaviors

- **Constitution mandatory** — specify and plan block without it
- **Design phases (0-3) commit individually** — each document change is
  checkpointed
- **Phase-level TDD** — all tests RED first, all code GREEN, one commit
  per phase (optional bypass)
- **Umbrella regression** — one BF-REGRESSION-001 task, not individual bugs
- **Additive-only editing** — spec artifacts never overwritten; mutations
  are append/insert/targeted-patch
- **Phase 6 mandatory** — feature cannot complete without close or summary
- **Spec health score** — computed at close: (resolved + acknowledged) /
  total FRs * 100
- **Branch guardrails** — blocks git operations on main/master
- **Pre-action self-check** (`preflight.md`) — branch, mode, workflow,
  history validation before every action
- **`history.md` append-only** — immutable process log per feature
- **Drift detection** — implementation-summary/close artifact state table
  flagged on stale artifacts
- **Natural language triggers** — skills respond to `spec-kit` prefix,
  `speckit` prefix, and plain NL phrases

### Templates (13)

spec, plan, tasks, constitution, bugs, close, implementation-summary,
data-model, research, history, AGENTS, git-conventions, gitignore.

### References (5)

preflight, auto-commit, history-tracking, constitution-principles,
constitution-tables.

### Filesystem State Detection

Phase determined by artifact presence in `specs/` directory (no MCP):

| Artifacts | Phase |
|-----------|-------|
| constitution.md | Ready to Specify |
| spec.md | Specified |
| clarify.md | Clarified |
| plan.md | Planned |
| tasks.md | Tasked |
| tasks.md with completions | Implementing |
| bugs.md with open bugs | Testing |
| bugs.md all verified | Must close |
| close.md / implementation-summary.md | Complete |

---

## Legend (skill versions)

| Skill | v1 | v2 |
|-------|----|----|
| spec-kit-constitution | 1.0.0 | 2.1.0 |
| spec-kit-implement | 1.0.0 | 1.2.0 |
| spec-kit-review | 1.0.0 | 1.2.0 |
| spec-kit-workflow | 1.0.0 | 1.1.0 |
| All other skills | 1.0.0 | 1.1.0 |
