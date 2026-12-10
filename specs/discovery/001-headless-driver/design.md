# Headless Multi-Model Orchestration Driver — Design (1.0 + 2.0/3.0 Roadmap)

> **Status:** discovery `001-headless-driver`, cycle 7 — design reviewed in twenty-one rounds (`review.md`), rulings in `decisions.md`, spikes in `spikes.md` and `spikes/`. High-level design of a thin headless orchestration driver over `speckit/`, managing parallel **Claude Code** and **Hermes Agent** sessions across projects and features on one machine. 1.0 is specified in full without code-level design; 2.0 and 3.0 are the roadmap. *(Moved from `research/headless-driver-design-2026-12.md` on 2026-12-10.)*

---

## 1. Purpose, Goals & Non-Goals

### Goals (1.0)
1. **Eliminate the "human as message bus" bottleneck**: Automatically drive the deterministic back half of `spec-kit` (pre-review → implement → sync and checks → a final review by a reviewer that satisfies `final_review` → fix batch → CI → close draft) while keeping collaborative discovery (`specify`, `clarify`, `[DEMO]`) interactive.
2. **True multi-model orchestration**: Assign different runners (`claude`, `hermes`) and models per role, per project and per feature (per individual task in 2.0) — enforcing the review separation `final_review` asks for (§2.4) by construction rather than by convention.
3. **Safe single-machine parallelism (3–4 concurrent runs)**: Isolate concurrent features in the same repository via Git worktrees and prevent port collisions through named OS-level locks. *(2.0: CPU/RAM and quota limits through shared global caps.)*
4. **One configuration shared by Claude and Hermes**: both runtimes read the same project settings, so nothing is duplicated between `~/.claude` and `~/.hermes`. *(2.0: a single user-level `spec-kit` config for machine-wide limits, concurrency caps and fallback defaults.)*
5. **Preserve all `spec-kit` guarantees**: Keep existing artifacts, `mvp | standard | regulated` profiles, fail-closed ISO/IEC 27001 gates (including `change-record.md` with its `## Facts` block and optional `compliance: baseline | none`), and repository safety hooks intact.

### Explicit Non-Goals (1.0)
- No central background daemon or database (independent worker processes + atomic state files eliminate single points of failure).
- No headless automation of `specify` or `clarify`. `plan` runs headless by default and interactively when the owner asks for it (§4.3).
- No desktop GUI or web dashboard (terminal `ps --watch` + live logs + notifications suffice for 3–4 concurrent runs).
- No automatic cross-feature dependency DAG scheduling (deferred to 3.0).

### 1.0 Scope — Decided 2026-12-09 (overrides the sections below where they differ)
**Build, not adopt.** The driver is built in this repository as a loop over `speckit/`, **Linux-native** (DD-036). It is thin in its decisions, not in its size: 1.0 is two bodies of work — the server prerequisites (SC-13: new record kinds, typed problem codes, amendments of ADRs 0002, 0003 and 0009) and the driver itself (adapters, run loop and CLI, supervisor, locks, executors, the limit pause, usage) — nineteen scope rows under a cap of twenty (DD-072; the reviews' estimates in lines and weeks stay in `review.md`, the owner does not size 1.0 in them). SC-11 is useful to manual sessions too; round 9's order builds it alongside the next-step core (F104, DD-037: one block). Stably Orca and VirtusLab Orca were compared (Appendix B); neither has the gates, the evidence or the recorded approvals, and both add a second unstable upstream on top of the Claude Code and Hermes CLIs.

**File paths and names in this document** (`~/.local/state/speckit/…`, `specs/hooks/guard.py`, `<repo>.worktrees/`, function names of the server) are constraints the features must meet or may change with a reason, not an implementation plan.

**The rule that keeps it thin: the server decides, the driver executes.** The driver asks `speckit/` for the next action, runs it (a mechanical step, or one headless model turn), checks that the files changed, and repeats. It holds no stage order of its own, so a new kind of work — refactoring, test cleanup, infrastructure — is a new route in the skills and the server, with no driver change.

**Prerequisite in `speckit/`: one typed next step.** `get_next_actions` stays as it is — it serves an agent choosing among several actions, and it has no entry for the mechanical tail, a fix batch, a pause or "done". The driver reads a new function built on the same derived state, which returns exactly **one** step:

```text
{ "step": "plan" | "pre_review" | "implement" | "tail" | "final_review" | "fix" | "accept"
          | "close_approval" | "close_finalize" | "wait_human" | "done",
  "role": "planner" | "implementer" | "test_author" | "reviewer" | "devils_advocate" | "closer" | "driver" | "owner",
  "reason": "<why this step, from the state>",
  "payload": { … }        # e.g. the phase, the round number, the open questions, the checks that are due }
```

The driver never reads prose and never decides the order. A new kind of work adds step values there, with their tests.

#### Rules of the next step — the invariants *(cycle 2, DD-022)*
The exact table of states and steps is written, and tested against the real server, by the epic's first feature (SC-13). This discovery fixes the rules that table must obey:

1. **Every pause is a record.** An owner decision is a record in the feature's files (the `question` kind), so a restarted driver, a manual session and the server see the same pause. A pause about logistics — `always_push: false` before the first push, a credential that needs a prompt, a conflict at the sync, a Claude usage limit, an expired login — is not an owner decision (`preflight.md` §6: logistics are never asked as rulings): it lives in the run record and the notification, and `speckit ps` shows it again after a restart (F59, F67).
2. **Every answer ends its pause, and the interrupted phase resumes.** Each kind of pause names the record that ends it and the step that follows — a cap decision is carried by the next review round, a refreeze is an `acceptance_freeze`, a walked `[DEMO]` is a done task, an acceptance answer is a new round on the same commit. A plain `question` names, in its Phase column, the phase it interrupted; that phase stays due after the answer until its artifact is complete — an artifact written around an open question carries a `**Draft**:` line in its header naming the question, which the turn that completes it removes; the phase stays due while the line is there (F46, F63, F69, F80).
3. **Every refusal of a close maps to a step or a pause.** All three lists that can refuse a close — the close gate (`_gate_problems`), the close document's checks (`_close_doc_problems`) and, under `regulated`, the lint — report **typed problem codes** beside their messages (a prerequisite, SC-13). Each code has a named row in the table; the generic pause for an unknown code exists for safety, and the test that maps every code to a row counts that fallback as a failure (F51, F66).
4. **Nothing loops without a bound.** A turn made **progress** when, compared with the files before it, at least one of these changed: a new or changed phase artifact (committed or not — S and M plan turns do not commit), a task / bug / acceptance / review status, or a new record (a question, a ruling, a round, an evidence file); a commit counts only through what it changes, so a commit of `context.md` or a history entry alone is not progress (F85). A turn without progress is the no-progress case (§5.3); a review verdict that leaves nothing to fix, the same lane red twice, and the acceptance loop's own stops are pauses (F50, F60, F74). **The 1.0 bound** on a step that keeps making nominal progress (a stuck implement turn that writes a new evidence file each time): the per-stage timeout spans every consecutive turn of the same step and payload, not one turn — when it runs out, the run pauses (F94).
5. **A reopen cycle is recognised — by a marker in the files.** A closed feature stays closed until it is reopened, and **every** reopen now **writes a dated reopen marker** into the feature's files — `reopen_feature`, `speckit new --reopen`, and the usual route of logging a bug on a closed feature (`spec-kit-test`); a bug on a closed feature without a marker is a lint error (F91) (DD-026; today `reopen_feature` writes nothing, and a bug entry has no date, so the server cannot see a reopen). From the marker on, a new cycle runs: review rounds, acceptance rounds, the close approval and the gate stamp that come before the marker do not count — ordered by position in their file or by commit ancestry, not by calendar date (rounds are dated to the day; F92) — and the second close writes a new stamp after it. Commits of other features that a reopen branch carries from the base start nothing. **ADR 0002** ("a passed close stays closed") is amended to say so (F47, F65, F79).
6. **`done` means a committed close.** The stamp line in a committed close document, then idempotent publishing — the driver makes sure the pull request exists — ready, or still a draft when the owner said to keep it one — so a crash anywhere after the close commit ends with the PR on the next `--resume` (F48).
7. **One step, one role, one order.** A step names exactly one role; acceptance and the final review run in the order `acceptance_run` sets, including where a manual criterion waits for the owner's words (F49, F61).
8. **Remote actions belong to the step that needs them.** The push, the draft pull request and the CI run are named in that step's payload (a draft PR after the tail when `review_run: pr`; CI before the review that reads it); the pull request is opened in one place (F53).
9. **The close approval is drafted before it is asked.** A step by the closer writes the approval list into the feature's files; the owner approves that list (F52).

**The walks** — the first feature's acceptance tests (DAC-14): `spec.md` only → `done` under `after-review`, and under `before-review`; a NOT READY final review that leaves BF tasks; a red tail; an acceptance round that fails twice with the same assertion; a reopened feature; an AWAITING-OWNER final review answered by `speckit reply`; a crash right after the close commit — plus the problem-code test of invariant 3, over all three lists. The reopen walk must show its sequence, not only its end — under `acceptance_run: after-review`: reopen marker → `fix` → `tail` → `final_review` → `accept` → `close_draft` → `close_approval` → `close_finalize` (a new stamp) → `done` (F95). **The overrule walk** (DD-038): a plan turn records an assumption → the run goes on to `implement` → `speckit reply` reverses the assumption → after the current turn, `plan` is due again → the change applied → `implement` resumes (F114). **The Draft walk** (invariant 2): a plan turn writes a `question` and a `plan.md` with a `**Draft**:` line → `wait_human` → `speckit reply` → `plan` again → the Draft line removed → `pre_review` or `implement` (F96).

**What `speckit/` must gain before the driver can rely on these rows** (the prerequisites — SC-13):
- *The owner question*: a fourth kind, `question`, in `decisions.md` (beside assumption, ruling, reversed). It is answered by a later `ruling` row that names it — additive, as the file requires. Under a driver-marked turn, a **blocking** question of `preflight.md` §6, a change of the size tier and an exception to a constitution principle (DD-038) are written as a `question` and the turn ends; everything else stays an assumption, as today. `preflight.md` §6 and `sizing.md` gain the two new kinds. The skills and the headless prompts say so (the yield protocol, `spikes/SP-003`).
- *The final review's open questions*: an AWAITING-OWNER round writes one `question` row per owner item, so row 3 can see when all are answered.
- *The pre-implement review record*: `review.md` (the form oesgpoint already uses), added to the server's tracked artifacts with its round and verdict; it belongs to the tasks of the spec commit (BF lines excluded), and an open CRITICAL in it is an owner question (F56).
- *The review turn's write table*: the workflow skill's Review row gains what a headless review must also write — `context.md`, the history entry, `question` rows — and keeps the approved spec / plan patches (F57).
- *The tail's record*: the existing `evidence/tail-<lane>.txt` and `final-check-<name>.txt` files carry the commit they ran on and the `RESULT:` line; the server compares that commit with the lanes, as it does for review and acceptance rounds.
- *The close approval*: a `ruling` row whose Phase is `close-approval`, quoting the owner and listing what was approved; the close skill writes it in a manual session, `speckit reply` in a headless one.
- *The `final_review` rule per value* and its gate check under regulated (§2.4, ADR 0003 amended — DD-017).
- *The placeholder-approval rule* of §5.4 in the gate (a bare option letter is not an approval under regulated).
- *Typed problem codes* on the close gate, the close document's checks and the regulated lint (invariant 3) — one code per distinct problem, not per lint rule, and the regulated lint's list no longer cut off at eight (F86).
- *The devil's-advocate record*: the devil's advocate writes its own record (an evidence file tied to the reviewed commit, naming its agent and model), and the pre-implement or final review round cites it — review rounds are appended, never edited, so a separate step cannot write into one (F68, F90).
- *An overruled assumption* (DD-038): `speckit reply` on an assumption writes a `reversed` row naming it (the kind `decisions.md` already has); it does not stop the current turn and does not write into the worktree while a turn runs: the overrule is put into the run's **inbox** — one small file per reply in the run's state directory, written whole under a temporary name and then renamed, and never changed afterwards (DD-074). The worker takes the waiting files in order between two steps, appends and commits each row, and only then moves the file to the handled ones; `--resume` and `attach` do the same before anything else, so a reply made before a crash or a stop is never lost and never stays only in the driver's state (F172). Nothing is queued inside the run record, which several commands rewrite — so `reply` never races an agent's or the tail's git commands, and the rule that one process works on a session holds (F164). A `reversed` row **that no turn has marked as applied** makes the assumption's phase due again, and its next turn applies the change and marks the row (naming its commit) before the run moves on — the same rule as invariant 2, so the overrule is never a pause (F114). The rule reads the files only — not the run record's turn times, which a manual session or a lost run record does not have (F152). When the phase is the plan and implementation has begun, the same turn patches `tasks.md`: work the change invalidates becomes new tasks, nothing done is deleted, and a finished pre-implement review is due again only when the tier asks for one; the exact rows are SC-13's feature.
- *The interrupted phase* in a `question` row's Phase column, and the `**Draft**:` header line of an artifact written around an open question (invariant 2).
- *The skills in a driver turn* (F177): today the implement skill runs the tail itself (sync, regen, checks, lanes), resolves a sync conflict and opens the draft pull request, and the final-review skill pushes the branch and queues CI — all of which this design gives to the driver. In a turn the driver marks (`SPECKIT_TURN`) the skills say so: implement stops after its last phase, before the tail and the pull request; the review reads the driver's CI record and neither pushes nor queues. Without this an agent tries the driver's work, the push is refused, and the run stops on the refusal.
- *The reopen marker*: `reopen_feature` writes a dated marker (a reopen row in `decisions.md`) and the derivation, the stamp check and the round counting read it (invariant 5; ADR 0002 amended).

#### What the driver commits
Each commit follows `references/commits.md`, with `history_guard` and `lint_artifacts` run first, exactly as a manual session does. `commits.md` gains one row for what only the driver commits (F58):

| Driver step | Commit |
|---|---|
| `speckit reply` — an owner ruling, a close approval | `spec(decisions): [feature] …` — a new row in `commits.md` |
| `speckit reply` — the owner's words for a manual criterion | a new acceptance round on the same commit, as the accept skill commits a round |
| `tail` | `chore: [feature] sync with <base>` · `chore: [feature] regenerate` (`commits.md`, implement row); the tail's evidence in the same commit |
| `accept` | the round's commit, as the accept skill makes it |
| `close_finalize` | `spec(phase-6): [feature] close (health: N%)`, as the close skill makes it |
| `Implemented-by` after an implement or fix turn | rides that turn's own commit; the driver checks it is there |
| `done` (publishing) | none — push and pull request only |

#### A draft table — input for the epic's first feature, not binding
Round 6 found defects in it (F46–F53, F56, F60, F61, F63 in `review.md`); the feature settles them against the invariants above and proves the result with the walks.

| # | The files show | Step · role | Payload |
|---|---|---|---|
| 1 | derived status `closed` (the gate's stamp, and no open bug) | `done` · driver | the close commit |
| 2 | an open owner question: a `question` row in `decisions.md` that no later `ruling` row answers | `wait_human` · owner | the question, its options, the recommended one |
| 3 | the latest final-review verdict is AWAITING-OWNER and every question it raised has a ruling | `final_review` · reviewer | a specs-only round N+1 (it does not count against `review_max_rounds`) |
| 4 | the latest final-review verdict is NOT READY at `review_max_rounds` with a blocking finding open | `wait_human` · owner | the findings at the cap: another round, defer, or accept the risk (`**Cap-decision**:`) |
| 5 | the latest acceptance round is STOPPED, or a stop of the acceptance loop holds (`acceptance_max_rounds`, the same failure twice, a fix that needs a spec or frozen-test change, a run that cannot execute) | `wait_human` · owner | the stop and its options (revert or refreeze; another round; a spec change) |
| 6 | `spec.md` without `plan.md` or `tasks.md` | `plan` · planner | what is missing; the plan mode |
| 7 | a pre-implement review is due at this process level and `review.md` has no round for the current tasks | `pre_review` · reviewer (+ `devils_advocate` when the level requires a different agent) | lite or full |
| 8 | the next open task is a `[DEMO]` and `demo_walk: human` | `wait_human` · owner | the task and what to walk |
| 9 | open or in-progress bugs, or open `BF-###` tasks | `fix` · implementer | one turn runs the bugfix chain (`spec-kit bugfix`: a plan round, the tasks, the fix) for all of them |
| 10 | open tasks | `implement` · implementer, with `test_author` first for the `[TEST]` tasks when `test_author` is `fresh` or `other-agent` | the implement phase, its tasks, the seams to probe first |
| 11 | every task done; the tail's evidence is missing, older than the newest code commit that touches a lane, or red | `tail` · driver — red → the failing lane goes to `fix` as a bug | sync needed or not; the regen command; the lanes and checks that are due |
| 12 | acceptance or the final review is due, in the order `acceptance_run` sets | `accept` · driver, or `final_review` · reviewer (+ `devils_advocate` where required) | `accept`: the round, the criteria, which are manual, whether CI is due · `final_review`: the round, the commit the last round reviewed, who may review |
| 13 | an acceptance round whose automated criteria passed, with a manual criterion still without the owner's quoted words | `wait_human` · owner | the criteria to walk |
| 14 | the close gate reports no problem, and no close-approval ruling is recorded | `close_approval` · owner | the approval list: ADRs, document patches, follow-ups |
| 15 | a close-approval ruling is recorded and the close document carries no gate stamp | `close_finalize` · closer | the approved items; the facts block |

- A step is derived, never stored: after a turn the driver asks again; whether the turn made progress is invariant 4's definition (§5.3).
- *(Superseded by invariant 2: the owner's words for a manual criterion are a new acceptance round on the same commit, and the order of rows is the feature's to settle — F49, F63.)*
- *(Superseded by invariants 5 and 6: `done` means a committed close with its stamp, then idempotent publishing; a reopen is seen through its marker.)*
- *(Superseded by invariant 1: logistics pauses live in the run record, not in `decisions.md`.)*


| ID | In 1.0 | Moved to 2.0 |
|---|---|---|
| SC-01 | The run loop over one typed next step from `speckit/`, with the no-progress check | The global config file (`~/.config/speckit/config.yaml`) |
| SC-02 | Two runner adapters: `claude`, `hermes` (start, resume, attach) | Global build slots (`max_heavy_builds`) and the LLM session cap |
| SC-03 | Role → runner, provider and model from the project file, with built-in defaults; the driver starts each role's session on exactly that provider and model, on both runtimes (DD-054) | Cost figures and cost caps |
| SC-04 | `new` (branch + worktree + the specify session), `run` (`--bg`, `--resume`, `--plan interactive`), `reply`, `attach` (`--now`, `--keep-paused`), `watch`, `stop`, `clean`, `logs` | Fallback runners and automatic failover |
| SC-05 | `ps` and `ps --watch` — the live monitor | Per-task model routing (the 1.0 unit is the role, per project or per run) |
| SC-06 | Desktop notification (`notify-send`) | Messages through `hermes send` (Slack, WhatsApp) |
| SC-07 | Claude login and usage limits: the login preflight; a turn that hits a limit pauses the run with the reset time, and the owner resumes it (Hazard 3, DD-049) | Waiting for the reset and resuming without the owner; one shared limits record for all Claude runs |
| SC-08 | The runner's environment as the user's, with two changes: `ANTHROPIC_API_KEY` removed (subscription billing, § Hazard 3) and the remotes' push URL overridden (`spikes/SP-019`) (DD-068) | The clean environment: secret-looking variables removed by name pattern, the project's additions, a strict allow-list (`runner_env`); the runtimes' own sandboxes for agent shell commands (§7, item 4) |
| SC-09 | The usage log: model and run time for **every phase** of the workflow, tokens for every headless turn of both runtimes (§3, Step 2) — no cost figures | Tokens of interactive phases (DD-050) |
| SC-10 | Named resource locks: `speckit lock <name> -- <cmd>`; waiters get a released lock in the order the OS grants (DD-046); the locked command owns the stack's whole life — boot, use, teardown (DD-071) | First-come order for waiting runs, and the queue position in `ps`; a clean-up command per lock and the managed stack lifecycle |
| SC-11 | The `final_review` value `other-model` — any model other than the implementer's, the same provider or family allowed (DD-069); a review that does not satisfy the project's value is refused by the close gate under `regulated`, a lint warning under `mvp` and `standard` (§2.4) | `other-family` and the family table |
| SC-12 | — | The hook installer: `speckit hooks install` — one guard script, the Claude Code and Hermes adapters, the git hook, the ignore file for read-protected paths, per repository; `read_protected` / `write_protected` / `forbidden_commands`. *(Nothing in 1.0 — DD-063: 1.0 has no file protection of its own; a repository's own hooks keep working, because the driver never bypasses them.)* |
| SC-13 | The `speckit/` prerequisites: the typed next step; the `question` kind, the interrupted phase and the `**Draft**:` marker; the reopen marker (ADR 0002 amended); the rule that a reversed assumption re-opens its phase (DD-038); the `review.md` record; the devil's-advocate record; the tail evidence's commit; the close-approval ruling; typed problem codes on the gate, the close-document checks and the regulated lint; the `final_review` rule per value (ADR 0003 amended); the placeholder-approval rule in the gate; the yield protocol in the skills; the skills leaving the tail, the push, the pull request and CI to the driver in a driver turn (F177) | |
| SC-14 | The tail executor: merge-only sync, regen, the lanes and checks that are due, `diff_scan`, the tail evidence | |
| SC-15 | Remote operations owned by the driver: push, the pull request, CI through the project's `ci_*` / `pr_checks` commands; the runners' push URL overridden (`spikes/SP-019`); the credential preflight; git that never waits for a password (§7 item 3) | |
| SC-16 | Limits on what a turn may do: for review turns the allowed writes per stage and the tree check with save-restore-retry (§7 item 1, DD-012); for every Claude Code role its tool allow-list and deny rules (push, force-push, destructive resets) | The guard's rules — refusing a mutating command before it runs, on both runtimes (with SC-12) |
| SC-17 | Crash hygiene: the worker under the user manager and each turn's runner in its own user `systemd` scope — a user `systemd` manager is required (DD-047), the lingering / `KillUserProcesses` check at `run --bg`, the session lock (§ Hazard 4, §3 Step 3) | Running where no user `systemd` manager exists (a sweep of recorded descendants) |
| SC-18 | The acceptance executor: the suites, e2e under its lock, `acceptance_status`, the round, a bug per failing criterion, the loop's mechanical stops; a run that cannot execute is a logistics pause (§4.1 stage 6) | |
| SC-19 | No automatic update of a runner (`DISABLE_AUTOUPDATER`), and the runner's version recorded with every turn; no version is refused (DD-053) | A list of known versions with refusal; `speckit vet`: recorded real outputs per version, replayed through the adapter tests |
| SC-20 | The live view of a running turn: `speckit watch`, `logs -f`, the current tool call in `ps --watch` (DD-043, `spikes/SP-017`); taking a running session over: `attach` at the end of the turn or `--now`, the `ATTACHED` state (DD-044, `spikes/SP-018`); read-only while a review or `test_author` turn runs (DD-045) | |

Without the global file, 1.0 keeps its few machine settings (runner paths, the notification command) as built-in defaults that environment variables override. Per-stage timeouts stay in 1.0 as a fixed default; a timeout spans every consecutive turn of the same step and payload (invariant 4), so a hung or circling step ends as `WAITING_HUMAN`.

---

## 2. Unified Configuration Architecture (Shared Between Claude & Hermes)

All `spec-kit` components — the headless driver, the MCP server, Claude Code skills, and Hermes Agent skills — read from **one shared configuration hierarchy** so settings are never duplicated between `~/.claude` and `~/.hermes`. **In 1.0 there are three tiers; the fourth, the global config file, is 2.0.**

### 2.1 Precedence (three tiers in 1.0, four with 2.0's global file)
Settings resolve from most specific to most general:

1. **CLI run override** *(highest priority)* — explicit flags on `speckit run`. *(2.0 adds a per-task annotation in `tasks.md`; in 1.0 the smallest unit is the role.)*
2. **Per-feature override** — `**Runners**:` in the feature's `spec.md` header (§2.5), so it also reaches the planner.
3. **Per-project defaults** — declared in the repository's `specs/git-conventions.md` and `specs/merge-checklist.md` (project rigor, lanes, checks, resource locks, and **project-default model split**).
4. **Global `spec-kit` config** *(2.0 — lowest priority, machine-wide)* — stored once in a standard user config location (`~/.config/speckit/config.yaml`), governing machine resources, shared concurrency caps, registered CLI backends, notification channels, and fallback role defaults. In 1.0 the few machine settings (runner paths, the notification command) are built-in defaults that environment variables override.

### 2.2 Ownership Matrix

| Scope | Owned Settings |
|---|---|
| **Global (machine-wide, shared by Claude & Hermes)** — *2.0, except named resource locks, which are 1.0* | Global build/Docker concurrency limits (**Hazard 2**), global concurrent LLM session cap, named machine resource pools (e.g., `aspire-stack`, `docker-sql`), registered runner definitions (`claude`, `hermes` paths, hook policies, read-only tool profiles), notification backends (`notify-send`, `hermes send`), global fallback role-to-model routing, default timeouts and cost ceilings. |
| **Project (repository-level)** | Rigor profile (`mvp \| standard \| regulated`), compliance setting (`baseline \| none`), git/CI/delivery topology, path-scoped lanes and project `checks:`, resource lock requirements per lane/step (e.g., `[SEAM]` probes or E2E require `aspire-stack`), **project-default role-to-model split** (**Hazard 3**) *(turn and cost budgets: 2.0)*. |
| **Feature** *(a single task: 2.0)* | Optional model/runner override for the whole feature or, in 2.0, for a **single task** (e.g., routine UI wiring on a fast model, complex concurrency or authorization task on a flagship reasoning model). |

### 2.3 Fail-Closed Governance Rule
Under `rigor: regulated`, no project, feature, or task override may silently violate the project's `final_review` setting (§2.4) or disable repository safety hooks. Any attempted weakening of `final_review` fails closed before launching a worker; a hook switched off is not detected in 1.0 — that check came with the guard (2.0, DD-063).

### 2.4 Who May Review — One Key, `final_review`
`final_review` in `specs/merge-checklist.md` already answers "who runs the final review" (`references/rigor.md` is its home). It stays the only key and gains two values. **Each value is a rule of its own, not a step on one scale** *(cycle 2, DD-017)* — today's lint orders the values from weak to strong, and a model can run under either runtime, so "another runner" and "another model" are different questions:

| Value | The reviewer must differ from every implementer in | Example that passes |
|---|---|---|
| `self-check` | nothing — the implementing agent's checklist round | *(existing)* |
| `fresh` | context — the other agent or a fresh session, never the implementing context | Opus implements, a fresh Opus session reviews *(existing)* |
| `other-model` | model id — the same provider and the same family are allowed; this is what "a different model" means in 1.0 (DD-069) | Opus implements, Sonnet reviews *(new)* |
| `other-family` *(2.0 — DD-069)* | model family / provider | Claude implements, GPT reviews |
| `other-agent` | runner | Claude Code implements, Hermes reviews *(existing)* — it says nothing about the model: Hermes may run the same model |

- **One rule, two keys**: the "differs by model" rule is one implementation in `speckit/`, shared by `final_review` and the discovery workflow's `discovery_da` (PR #5) (F100). In 1.0 it compares model ids only; the family table and `other-family` come in 2.0 (DD-069) — until then `other-family` is not a value the driver or the gate accepts for `final_review`, and `discovery_da` keeps accepting it as it does today, as a statement the server does not check — the server checks no `discovery_da` value at all, so in 1.0 the rule has one user, `final_review` (F190).
- **The ids are canonical and written by the runner**: the adapter records the provider and model id the runner itself reports (Claude Code's result, Hermes's session record — `spikes/SP-005`), never an alias typed by a person. For a **resumed** Hermes session the record is not proof (`spikes/SP-020`: it kept the first model): there the id is the one the driver passed on the command line, which SP-020 showed is the one used, with the session record as a cross-check only (F167) — so a model substituted behind the provider on a resumed Hermes turn is not caught by the mismatch pause (DD-035) until the two-model probe shows whether Hermes reports the model per turn anywhere (F175). **The family** *(2.0 — DD-069)* is read from that id by a table of anchored prefixes in `speckit/` (`claude-` → Anthropic; `gpt-`, `o` followed by a digit → OpenAI; `deepseek-`; `qwen`; `glm-` …); an id the table does not know is *not shown to differ* (F54).
- **ADR 0003 is amended** (a new ADR at the close of the feature that builds this): the oracle of a review is `review:<agent> · model: <model>`, and a review satisfies the project's `final_review` value, not only `other-agent`. It also covers the bug oracle (`**Verified-by**: review:…`) and the labels: a round by a different model of the same runner is labelled `review:<agent> · model: <model>`, not `self-review`, when `final_review` is `other-model` (or, in 2.0, `other-family`). Without the amendment such a review would stay a self-review.

- **Defaults do not change**: by process level P1 `self-check` · P2 `fresh` · P3 `other-agent`; `regulated` → `other-agent`. A project that sets `other-agent` today (oesgpoint) behaves as before. Under `regulated` the owner may write `other-model` or `other-agent` (`other-family` with 2.0); `self-check` and `fresh` stay a lint error there — the regulated lint becomes a list of allowed values instead of a minimum on a scale.
- **Where the implementer is recorded**: in the feature's artifacts, not in commit trailers — features merge by squash, and a squash drops the trailers of the commits it folds. The existing `**Implemented-by**:` line in the `tasks.md` header (and the `history.md` implement entries) gains the model, as `runner/canonical-model-id`: `claude/claude-opus-5-5, hermes/deepseek-v4.1-flash`. In a driver turn the agent writes it, from the canonical id the driver passes in, in the turn's own commit; the driver checks it is there and matches what the runner reported. A manual run writes it as today. The `**Tests-by**:` line takes the same form and is read by the same parser, so `claude/claude-sonnet-5-5` is compared by its runner as `claude` is today — `test_author` stays a rule about agents in 1.0 (`self` / `fresh` / `other-agent`); which model writes the tests is set by the role's runner line, not required by a rule (DD-060; F142: today's lint does not split a name at `/`, and a `runner/model` entry would never match the implementer). The reviewer is already named in the round header (`review:<agent> · model: <model>`). Today the server also adds implementers from the `Spec-Kit-Agent:` / `Co-Authored-By:` trailers of `feat` / `fix` commits — a bare agent name without a model; the rule that compares models (`other-model`; in 2.0 also `other-family`) reads only the artifact records, and a trailer counts for the agent-only rules (F141, SC-13) — otherwise Claude Code's default trailer would make every Claude-implemented feature *not shown to differ*.
- **Old entries still read**: a bare agent name (`claude`) has no model. It satisfies `other-agent` by the agent alone; for `other-model` an entry without a model counts as *not shown to differ*, and the gate asks for the model to be recorded.
- **Canonical ids before launch** (DD-024): when `final_review` is `other-model`, **every place that names a runner** for the implementer, the reviewer or — when `test_author` is `fresh` or `other-agent` — the test author (F142) — `runners`, the feature's `**Runners**:`, the `speckit run` flags, the weekly-limit switch, and the built-in defaults — must name a canonical model id (`claude/claude-opus-5-5`, not `claude/opus`); an alias is refused at start. The driver checks the rule on those before it launches the reviewer; afterwards it checks **both** records — `Implemented-by` and the review round's header — against the ids the runners reported, and a mismatch pauses the run (F83).
- **Where it is enforced**: under `regulated`, in the close gate (`_gate_problems`), which compares the implementer's and the reviewer's records by the configured value; under `mvp` and `standard` it stays the lint warning it is today, so those projects close as before. The driver checks the same rule before launching a reviewer, so a mismatch stops early.

### 2.5 The Settings — Names and Where They Live
Every setting has one home, like the existing keys; an absent key keeps today's behaviour, and each is added the way `KEY_SPECS` entries are.

| Key | File | Values · example | Absent |
|---|---|---|---|
| `runners` | `specs/merge-checklist.md` | a block, one line per role: `planner: claude/opus` · `implementer: claude/opus` · `test_author: claude/sonnet` · `reviewer: hermes/gpt-5` · `devils_advocate: hermes/gpt-5` · `closer: claude/sonnet` — a runner, optionally `/model`, and for a runner that serves several providers `/provider/model` (`reviewer: hermes/spark3/deepseek-v4.1-flash`) — for Hermes a provider is always given with a model, as three parts, because a model id may itself contain `/` (`nvidia/GLM-5.3-NVFP4`); the model id is what follows the provider, compared whole (the family, matched on what follows the last `/`, is 2.0 — DD-069; F143); `claude` takes a model only (DD-058) | the built-in default per role |
| `**Runners**:` | the feature's `spec.md` header | `implementer=claude/sonnet` — a per-feature override of single roles; in `spec.md` so it also reaches the planner | the project's `runners` |
| `--planner` · `--implementer` · `--test-author` · `--reviewer` · `--devils-advocate` · `--closer` (one flag per role) | flags of `speckit run` | the same `runner/model` form, for one run | the feature's, then the project's |
| `→ lock=<name>` | a further arrow part on a `lanes` or `checks` line in `specs/merge-checklist.md`, like `→ paths=` | `e2e: tail → npm run e2e → block → lock=aspire-stack` | no lock |
| `locks` | `specs/merge-checklist.md` | the steps outside lanes and checks that need a resource: `aspire-stack: probe, demo, e2e`. For a step the agent runs itself (probe, demo) the driver's prompt tells the agent to run it through `speckit lock <name> -- <cmd>`; a step the driver runs (e2e, lanes, checks) is locked by the driver directly (DD-025) | no lock |
| `read_protected` · `write_protected` *(2.0 — DD-063)* | `specs/git-conventions.md` | globs: `read_protected: data/ecoinvent/**` | nothing protected — no guard is installed |
| `forbidden_commands` *(2.0 — DD-063)* | `specs/git-conventions.md` | patterns a guard refuses in any turn: `terraform apply, az * delete` | only the built-in list (force-push, `--no-verify`, remote operations in a driver turn) |
| `plan_mode` | `specs/git-conventions.md` | `headless` · `interactive` | `headless` |
| `runner_env` *(2.0 — DD-068)* | `specs/git-conventions.md` | `inherit`, `strict`, or the extra variable names a runner may see | 1.0 reads no such key: the runner gets the user's environment minus `ANTHROPIC_API_KEY` |
| `worktree_dir` | `specs/git-conventions.md` | where feature worktrees are created: `../{repo}.worktrees` | `../{repo}.worktrees` — beside the repository, not inside it |
| `worktree_setup` | `specs/git-conventions.md` | a command run once in a new worktree: `npm ci && dotnet restore` | nothing is run |

The role names are the `role` values of the typed next step. **Parser changes** (cycle 2): `lanes` lines gain the same arrow options as `checks` (`→ lock=`), and the `checks` parser accepts `lock=` — today it would mark such a check invalid and drop it from the gate; `runners` and `locks` are blocks (the protected-path lists too, with the guard in 2.0), read the way `checks` and `lanes` are, not scalar `KEY_SPECS` entries. Under `rigor: regulated` an override that would break `final_review` is refused (§2.3), whichever of the three places it comes from.

---

## 3. Daily User Experience & CLI Command Surface (1.0)

Assume 4 parallel streams on one workstation: two features in the same repository (e.g., `oesgpoint` `463` and `464`), a `hermes-spec-kit` feature, and a separate MVP repository.

### Step 1 — Create the Workspace, Specify in It, Launch (`speckit new`, `speckit run`)
The worktree comes **first**. Specify needs a feature branch, and for size S and M the spec is not committed until the tasks are written — so a spec written in the main checkout is neither in a commit a new worktree could start from, nor on a branch a worktree may check out (git refuses a branch that is checked out elsewhere).

```text
# Same repo (oesgpoint) — branch + worktree first, then the specify chat opens inside it
speckit new 463-task-overview        # creates feat/463-task-overview from branch_source, in its own worktree
speckit new 464-board-view           # a second worktree; the main checkout stays on dev

# After specify (and clarify): launch from anywhere
speckit run 463-task-overview --bg
speckit run 464-board-view    --bg

# Separate repos — the same two commands, with --repo
speckit new 003-stripe-mvp --repo ~/projects/side-mvp
speckit run 003-stripe-mvp --repo ~/projects/side-mvp --bg
```

- **Other kinds of work**: `speckit new <feature> --bug` cuts `{bugfix_prefix}/NNN-name`, and `speckit new <feature> --reopen` cuts `{prefix}/NNN-name{reopen_suffix}` for a closed feature — the names come from `specs/git-conventions.md`, never from the driver. The session opens with the matching skill (`spec-kit bugfix`, `spec-kit reopen`). Later kinds of work (refactoring, test cleanup, infrastructure) add a flag here and a route in the server.
- `speckit new` opens the interactive session (`claude` or `hermes chat`) in the worktree; the user specifies there and leaves. `--no-worktree` works in the main checkout, for one feature at a time.
- `speckit run` on a feature that was specified in the main checkout does not move files between checkouts: it runs there, or stops and says to commit first when `--worktree` is asked for.

- **Every runner process starts with the worktree as its working directory** (the worker's `cwd=`), for new and resumed sessions alike — never Hermes `--in` or `--worktree`, and never a resume that restores a recorded directory. Both runtimes start the spec-kit MCP server in the directory the runtime was launched from, and the server reads `specs/` relative to it (`spikes/SP-001`). **Hermes also gets `TERMINAL_CWD=<worktree>`**: `hermes -z` runs its terminal and file tools in the home directory (`spikes/SP-002`); `hermes chat -q`, which the adapter uses, follows the launch directory, and the variable is set as a safeguard.
- **How each runner is started headless** (`spikes/SP-003`): Claude Code as `claude -p` with stdin from `/dev/null`, `--output-format stream-json`, and the role's tool allow-list; Hermes as `hermes chat -Q --query-file <prompt>` (single-query mode), **never `hermes -z`** — the oneshot mode turns on `HERMES_YOLO_MODE` and approves every dangerous command without asking. In single-query mode Hermes's own approval policy refuses the commands it flags as dangerous (`approvals.single_query_mode`, default `deny` — measured for `rm -rf`, `spikes/SP-003`); the driver's preflight refuses a Hermes run when that setting is anything else, because since DD-063 it is the only check on Hermes that acts before a command runs (F179). Both exit `0` whether the turn worked, was refused or failed, so the driver reads the files and the structured output, never the exit code. **The role's model — and for Hermes its provider — are always passed on the command line** (DD-054; Claude Code has a model flag and no provider flag: in 1.0 a `claude` runner is `claude/<model>` on the subscription login, and a provider part on it is refused at start — DD-058, F143): a runner started without them uses its own default — measured in this discovery: a Hermes turn without the provider went to the default one, which was down — and the model the runner then reports is checked against the configured one (§2.4). This holds for **every turn, a resume included** (`spikes/SP-020`): a Hermes resume without the flags announced the session's model and sent the configured default, and the flags given on a resume were the ones used. A failed Hermes turn leaves its prompt in the session, so a retry says that it repeats, and retries are few — each one adds a copy (F175). Hermes's session record kept the first model throughout — it is not taken alone as proof of the model after a resume; a probe with two models belongs to the adapter's feature.
- **No version check, no automatic update** (DD-053, replacing DD-048 and DD-041): the driver runs whatever Claude Code and Hermes versions are installed — a list of known versions shipped with spec-kit would be stale on every fresh install and refuse a current runner. It records the runner's version with every turn in the usage log, so a run that starts to misbehave can be traced to a version change. Automatic updates stay off, so the version does not change under a run: Claude Code's native installer updates itself unless `DISABLE_AUTOUPDATER=1` is set — the toolkit's Claude installer (`scripts/install-claude.sh`) writes it into `~/.claude/settings.json` with the owner's confirmation, and the driver sets it in every runner's environment (`~/.claude.json`'s `autoUpdates: false` is not honoured by native installs — `spikes/SP-017`); Hermes updates only through `hermes update`. *(Later: a list of known versions with refusal, and `speckit vet` — recorded real outputs per version replayed through the adapter tests; cut from 1.0 by DD-048 and DD-053.)*
- Each invocation spawns an independent detached worker process (so a crash in one never kills the other three) and writes atomic state updates to `~/.local/state/speckit/runs/<id>.json`.
- Optional CLI flags support per-run model overrides, foreground execution, and `--resume`.

### The Run Record and Where Worktrees Live
- **Worktrees** are created under `worktree_dir` — by default a folder beside the repository (`<repo>.worktrees/<feature>/`), never inside it: a checkout nested in the repository would be walked by every search, test discovery and build of the main checkout.
- **The run record** (`~/.local/state/speckit/runs/<id>.json`, one per run; `<id>` = repository name + feature) is the driver's own memory, not a source of truth about the feature — the feature's state is always derived from its files. It holds only what the files cannot: the repository, the worktree and the branch; the run's state and the last step it was given, with the reason; the worker's process id and start time; per role the runner, the model and the session id; who holds the session lock; the names of the turns' scopes (stopped after a crash, § Hazard 4); what the run is waiting for; and the usage log. It is written whole and atomically, and **every change is a read-modify-write under the run's own lock** — the worker, `reply`, `attach` and `stop` all change it, and an atomic write alone would let a finishing worker overwrite an `ATTACHED` another command just set (F151). Losing it loses the session ids, the usage log, the logistics answers, the saved stray changes of an invalid review turn and the names of the turns' scopes (a reply waiting in the inbox is a file of its own and survives it) — none of them about the feature itself: `speckit run` starts again from the files with fresh sessions, and the owner is asked the logistics questions again.
- **A paused run has no process.** A worker that reaches `wait_human` writes the record and exits; `speckit reply` records the owner's words in the artifact and starts a new worker that resumes the saved session. Nothing has to be signalled, and a pause costs nothing.
- The log of a run is one file beside its record; `speckit clean` archives both.
- Left to the features of the epic: the timeout's value, and how the `speckit` command is installed next to the skills.

### Step 2 — Watch All Runs in One Terminal (`speckit ps --watch`)

```text
RUN                  PROJECT    STAGE          RUNNER          STATUS                  TIME   TOKENS
463-task-overview    oesgpoint  final_review   hermes/gpt-5    RUNNING                 11m    412k
464-board-view       oesgpoint  implement      claude/opus     WAITING_HUMAN (2 Qs)    18m    655k
003-stripe-mvp       side-mvp   accept         ci:1241         RUNNING                  4m    98k
012-runner-v1        spec-kit   done           —               DONE (PR #42)           22m    301k
```

- Whenever any run enters `WAITING_HUMAN`, `DONE`, or `FAILED`, the worker fires a desktop notification (`notify-send`), eliminating manual terminal polling. The worker keeps the user's session-bus variables for this (`DBUS_SESSION_BUS_ADDRESS`, `XDG_RUNTIME_DIR`) and reads the notifier's error output — its exit code is `0` even when nothing was sent (`spikes/SP-007`). *(2.0: a message through `hermes send`.)*
- After a plan, implement or fix turn that added `assumption` rows, a notification shows them — a fourth trigger beside `WAITING_HUMAN`, `DONE` and `FAILED` — and `speckit ps` marks the run (`RUNNING (3 A)`) until the owner has seen them; the run goes on (DD-038). "New" means after the last assumption the run record has shown, so a restarted driver shows exactly the unseen ones (F116).
- **The usage log — every phase, no cost**: the run record keeps one entry per phase of the workflow, from specify to close: the phase (and the round or implement phase number), the runner, the **model**, the **tokens** in and out and the cache tokens read (a short reply can read tens of thousands of cached tokens, so input and output alone mislead), the start time and the **run time**. `speckit ps` shows the run's totals; `speckit logs <run> --usage` prints the table per phase.
  - *Headless turns*: Claude Code states the turn's tokens in its result (`usage`; `modelUsage` there is the session's running total, not the turn). Hermes prints no figures: the adapter reads the session's totals from Hermes's session record before and after the turn and logs the difference — exact because one process works on a session at a time (`spikes/SP-005`).
  - *Interactive phases* (specify, clarify, an interactive plan, an `attach`): the driver starts the session, so it logs the runner, the model and the **run time**; tokens are not read for them in 1.0 (DD-050, narrowing DD-011) — reading Claude Code's transcript, each message once by its id, is the part left for later. A phase run in a session the driver did not start is not in the log.
  - *Driver steps* (the mechanical tail, CI wait, acceptance): run time only, zero tokens.
  - A runner that does not state its tokens gets `—`, never an estimate. No prices and no cost in 1.0 (2.0).

### Step 3 — Unblock Only the Run That Needs You
While the other 3 runs keep working uninterrupted:
- **Fast answers (`speckit reply <run>`)** — handles ~90% of pauses (owner decisions, `AWAITING-OWNER`, bulk confirmation of assumptions, deferring non-blockers):
  - Displays the pending numbered questions with `(Recommended)` highlighted.
  - Records the user's exact quoted words as a `ruling` row in `decisions.md` answering the open `question` (or, for a manual criterion, as a new round in `acceptance.md`) inside that feature's worktree, then **automatically resumes** the background worker from its saved CLI session.
- **Deep interactive dive (`speckit attach <run>`)** — handles ~10% of pauses (`[DEMO]` walkthroughs, unexpected legacy seam behavior, design pivots):
  - **Jumping in at any time — and working inside** (DD-044, `spikes/SP-018`): `attach` takes the session over. Between turns or at a pause it opens the session at once; during a turn it waits for the turn to end by default, and `attach --now` interrupts it (SIGINT, as Ctrl-C) — the session stays consistent and the model knows which tool call was cut off, but a command stopped half-way may leave partial effects, which is why `--now` is the owner's explicit choice. While attached the run is `ATTACHED`: the driver takes **no step at all** — no turn, and no driver step (sync, regen, checks, acceptance, push) on a worktree the owner may be editing. The run record holds the attach process's id, which `ps` checks: an attach that died (a dropped ssh connection) leaves the run `STOPPED (attach ended)`, resumable. `reply` and `run --resume` refuse an attached run and say who holds it; `stop` takes effect when the attach ends. When the owner leaves, the run continues headless from the files and the session, or is `STOPPED` with `attach --keep-paused` (F120).
  - **Leaving the session** (F121): a turn cut by `attach --now` is marked *interrupted* — the stop signals of §5.3 (a refused tool call, which is how Claude Code records the interrupt) and the progress check do not judge it; the attach resets the step's timeout — as every pause does, so a turn resumed after a limit's reset does not time out at once (F147); and *(2.0, with the guard)* if the owner changed a guard file while attached, the run shows the diff and asks to take the change as the new baseline before it continues.
  - **During a review turn attach is read-only** (DD-045): when the running turn is a review turn (pre-implement, final, devil's advocate) or a `test_author` turn, `attach` opens the session the way `watch` does — everything is visible, nothing can be changed — so the reviewer stays independent of the implementer and the owner alike, and the tree check never sees the owner's edits. To act, the owner waits for the round to end (`attach` then opens the session normally) or stops the run.
  - Drops the terminal directly into the feature's worktree inside interactive `claude --resume <id>` or `hermes chat --resume <id>` — by session id on both runtimes; a Hermes session's title is chosen by the model, so it is not used as the handle.
  - When the owner leaves the attached session, the run continues headless by itself; with `attach --keep-paused` it is `STOPPED` instead, and `speckit run <run> --resume` continues it later.
  - **One process per session**: `attach` and `reply` first make sure the run's worker is not in a turn (they wait for it to yield, or stop it), and the run record holds a lock on the session — two processes resuming one session both report success and on Claude Code one turn is lost without a warning (`spikes/SP-004`); on Hermes both are kept but neither saw the other (`spikes/SP-010`).
  - On Claude Code the hand-over is one session with one id from the first headless turn through the interactive session and back (`spikes/SP-004`), and the same holds on Hermes (`spikes/SP-010`).
  - A first interactive Claude Code session in a repository shows a trust dialog (default "No"); the answer is stored per repository and covers its worktrees. `attach` says so when the repository has only been used headless.

### Step 4 — Inspect, Stop & Reclaim
- **`speckit watch <run>`** and **`speckit logs <run> [-f]`** — **seeing inside a running headless turn, at any time** (DD-043, `spikes/SP-017`): the assistant's text, every tool call with its arguments and every tool result, as they happen. Read-only, from what each runner already writes — Claude Code's `stream-json` output, which the worker captures into the run log; Hermes's session record in `~/.hermes/state.db`, opened read-only, since its quiet mode prints nothing until the turn ends — it records each tool call before the command runs, so a long-running command is visible while it runs (`spikes/SP-017`, F123). The command actually running is also shown from the turn's scope (its `cgroup.procs` and each process's command line) — the same on both runtimes. Never by attaching: an attach opens a second process on the session (SP-004). `logs` also shows earlier turns and the driver's own steps; `ps --watch` shows each run's current tool call. The run log holds the turns' full tool output, so it is written with owner-only permissions (`0600`) and archived and pruned by `speckit clean`.
- **`speckit stop <run>`**: Gracefully terminates the worker and the runner's `systemd` scope (every descendant) while preserving resumable state.
- **`speckit clean <run>`**: Removes the feature's Git worktree and archives its run record after PR merge.

---

## 4. Workflow Execution Model & Stage Lifecycle

### 4.1 Deterministic Driver vs. Creative Agent
The driver executes **all mechanical steps directly** (zero LLM tokens), invoking Claude or Hermes strictly for creative reasoning, coding, and review:

| Stage | Executed By | Session Policy | Key Behavior |
|---|---|---|---|
| **0. Workspace Setup** | Driver (deterministic) | — | Creates/verifies Git worktree and runs any project post-worktree setup hook. |
| **1. Plan & Tasks** *(if absent)* | Configured Planner runner | New session | Produces `plan.md` / `tasks.md` (respecting S/M chaining). Headless by default at every rigor: reversible choices become assumptions, and the run pauses only on a hard-to-reverse decision. Interactive when asked (§4.3). |
| **2. Pre-Implement Review** *(when triggered)* | Configured Pre-Reviewer runner (**review turn** — §7, item 1) | **Fresh session** (never reused) | Runs Devil's Advocate & codebase fit; pauses only if blocking scope/security rulings are needed. |
| **3. Implementation Slices** | Configured Implementer runner | **Persistent feature session** (reused across phases) | Executes `[SEAM]` probes first (through `speckit lock` when the `locks` block names the probe — DD-025), then slices/tasks. Pauses at `[DEMO]` when `demo_walk: human` (or runs E2E automatically when `demo_walk: e2e`). Commits per phase per rigor rules. |
| **4. Mechanical Tail** | Driver (deterministic, **0 tokens**) | — | Executes `sync_before_review` by **merge** (a project that sets `rebase` is refused at start — Hazard 5), `regen` (derived contracts/clients), path-scoped local lane checks, project `checks:`, and `diff_scan`. |
| **5. Final Review & Convergence Loop** | Configured Final Reviewer + optional Devil's Advocate (**review turn** — §7, item 1) | **Fresh session every round** (a reviewer that satisfies `final_review`, §2.4) | Runs Round 1 review. Non-blocking findings default to `defer`. If blocking (`CRITICAL`/`HIGH`), invokes **one batched Fix turn** on the Implementer runner, re-runs mechanical tail, then runs Round 2 delta review. Hard-capped at `review_max_rounds`; escalates to `WAITING_HUMAN` if a blocker survives the cap. |
| **6. Acceptance & CI Oracle** | Driver (deterministic, **0 tokens**: it runs the suites, `acceptance_status`, appends the round and logs a bug per failing criterion in the test skill's entry format) — plus the owner for a manual criterion; a fix that needs a spec change is the **fix turn's** judgement and its `question`, and a run that cannot execute is a logistics pause in the run record (invariant 1) | — | Follows the project's keys, in their order: `always_push: false` → pauses as `WAITING_HUMAN` before any push; `review_run: pr` → opens the **draft** pull request first and reads its checks; `review_run: ci` → pushes and queues `ci_jobs`; `review_run: local` → runs the checks locally. Runs E2E under its resource lock, records `ci:<id>` and the acceptance matrix. The pipeline commands are the project's own, read by the driver from `specs/merge-checklist.md` (`ci_jobs`, `ci_queue`, `ci_status`, `pr_checks`) — the same lines an agent runs today; the driver adds only the parsing of those keys, and a project without them cannot use `review_run: ci` or `pr` headless. A **manual** criterion (`ui_acceptance: manual`, or anything no tool can judge) is not automated: the run pauses as `WAITING_HUMAN`, the owner walks it and answers with `speckit reply`, and the driver records the quoted words in `acceptance.md`. |
| **7. Close Preparation** | Driver + Close runner | Scoped session | Verifies the close gate passes and pauses once on `WAITING_HUMAN` for the single close approval list (ADRs, doc patches, the pull request). After the approval: the ADRs and doc patches are applied, then `close.md` and `change-record.md` (with `## Facts` and `ci:<id>`) are finalised — one `spec(phase-6)` commit, documents only, so it does not stale the recorded CI run. The pull request is opened, or the draft marked ready. |

### 4.2 Run State Machine
Every run moves through explicit persisted states:
- **`STARTING`** → initializing worktree and validating config/gates.
- **`RUNNING`** → executing a driver step or headless agent turn.
- **`QUEUED (<resource>)`** → waiting cleanly for a named local resource lock *(2.0: or a global build slot)*.
- **`WAITING_HUMAN`** → paused at zero token cost awaiting `speckit reply` or `speckit attach`.
- **`ATTACHED`** → the owner has taken the session over (`speckit attach`); no turn is started until the owner leaves (DD-044).
- **`DONE`** → feature closed and PR ready (or merged).
- **`FAILED`** → unrecoverable error (exhausted retries, broken build past fix cap; *2.0: spend cap exceeded*); preserves logs and worktree for inspection or `--resume`.
- **`STOPPED` / `CRASHED`** → user-halted or dead PID detected on `speckit ps`; safely resumable from the last committed checkpoint.

### 4.3 Plan: Headless by Default, Interactive When Needed
- **Headless (default)**: the planner writes `plan.md` and `tasks.md` in one turn. A hard-to-reverse choice (schema, public contract, security boundary, a new dependency) pauses the run as `WAITING_HUMAN` with the options in `decisions.md`.
- **Interactive on request**: `speckit run <feature> --plan interactive` opens the planner session in the terminal (the same as `speckit attach`); when the owner leaves it, the driver continues headless from the tasks. The owner may also plan in an ordinary session first — the driver skips the stage when `plan.md` and `tasks.md` exist.
- **Interactive on a pause**: a paused plan is answered with `speckit reply`, or opened with `speckit attach` when the decision needs a conversation.
- A project may make interactive the default with `plan_mode: interactive` in `specs/git-conventions.md`.

---

## 5. Human-in-the-Loop (HITL) Protocol

Because headless sessions run with no interactive stdin, human interaction follows a strict **Yield → Persist → Resume** contract:

1. **Minimized Interruptions**: Headless stage prompts enforce `spec-kit`'s assumption policy — reversible/logistical choices become assumptions (`Confirm at: demo | final-review`) so execution continues. Only genuine blockers (hard-to-reverse product/schema/security choices, a size-tier change, a constitution exception (DD-038), `NEW — invented` scope, `[DEMO]`, `AWAITING-OWNER`, `review_max_rounds` cap, or unrecoverable environment/auth errors) pause the run.
2. **Yield Through the Existing Artifacts**: Every headless prompt carries the yield protocol, and the skills state it too, for any turn the driver marks (`SPECKIT_TURN` — in 1.0 the variable is set for the skills and the prompt to read; the guard that also read it is 2.0) — without it the models still leave an owner decision open but put the question in `plan.md` and the chat, where the server does not see it (`spikes/SP-003`). When an agent hits a blocker, it writes the question where spec-kit already keeps it — a `question` row in `decisions.md` (numbered options, the recommended one marked) or an `AWAITING-OWNER` verdict in `review-final.md` — and exits. The driver reads the pause from the typed next step (`wait_human`, with the open questions in its payload — 1.0 Scope), which the server derives from those files. No new file, and no stored state: the MCP server stays stateless.
   - **What the protocol names as the owner's** (DD-038, `spikes/SP-014`): the blocking questions of `preflight.md` §6 — the data model, an external contract, the security model, a destructive operation, scope nobody asked for — **and** a change of the size tier (`sizing.md`: stop and ask) and an exception to a constitution principle. In SP-014 the models yielded on every decision the spec marked, but took the tier and a constitution exception as assumptions.
   - **Assumptions are surfaced, not paused on**: after every plan turn (and every implement or fix turn) the driver lists the new `assumption` rows of `decisions.md` in the notification and in `speckit ps`, so the owner can overrule one early with `speckit reply`; the run does not wait for it.
3. **No-Progress Safety Net**: Exit code `0` alone is never trusted. After every agent exit, the driver compares before/after repository and `spec-kit` state. If an agent exited cleanly without progress — as invariant 4 defines it — the driver halts into `WAITING_HUMAN` and surfaces the agent's final output rather than blindly looping or advancing. Two more signals count: a final message that asks the owner for an answer without a matching `question` row stops the run; **refused tool calls** (Claude Code lists them in `permission_denials`; the Hermes adapter reads the refusals in the session) stop it only when the turn made no progress or the refused call was a push or another remote operation — refusals are routine in a working turn (a here-document refused before the write tool is used, a long foreground wait, a deny rule: `spikes/SP-003`, `SP-015`, `SP-019`), so otherwise they are shown with the turn, as new assumptions are (F178).
4. **SSOT-First Persistence**: `speckit reply` writes the user's **exact quoted words** as a `ruling` row in `decisions.md` (an AWAITING-OWNER final review is then closed by a specs-only round N+1 that cites it) or as a new round in `acceptance.md` — rounds are appended, never edited — *before* resuming the agent. This guarantees:
   - **Audit integrity**: human rulings and approvals are captured verbatim by the driver, never paraphrased by an LLM.
   - **Who and when**: every recorded reply carries the person (the git user for `speckit reply`) and the time. A shorthand reply (`1A, 2 defer`) is stored as the raw words plus the full text of each chosen option. Under `regulated` both are required — a bare option letter is a placeholder approval and the close gate rejects it; under `mvp` and `standard` the raw reply is enough. Before a shorthand reply is written under `regulated`, `speckit reply` shows the expanded ruling and asks once (`[Y/n]`), so a mistyped letter is not recorded as an approval.
   - **Session-loss resilience**: if a CLI session expired, hit context limits, or switched models, a fresh session reads the persisted ruling seamlessly from disk.

---

## 6. Solving the Single-Machine Parallel Hazards

### Hazard 1: Shared Local Ports & Services (e.g., Aspire, SQL Server, Keycloak, Playwright)
Two worktrees of the same repository (e.g., `oesgpoint` `463` and `464`) cannot both boot Aspire on `localhost:15188` / `4201` / SQL `1433` simultaneously.
- **Solution — Named OS-level exclusive locks** (`~/.local/state/speckit/locks/<resource>.lock`):
  - Editing code, running unit tests (Vitest/jsdom, `Bff.UnitTests`), static linting, diff scans, and `final_review` acquire **no lock** → all 4 runs execute 100% in parallel.
  - Any lane, probe, `[DEMO]`, or E2E step tagged with a shared resource in `merge-checklist.md` (`→ lock=aspire-stack` on a lane or check line, or the `locks` block — §2.5) acquires that lock only for the duration of that step; the OS releases the lock when the last process holding it exits. The lock wrapper hands the lock to the command it runs, on purpose: a stack that outlives a crashed worker keeps the lock for as long as it keeps the ports (`spikes/SP-007`).
  - Contending runs show `QUEUED (aspire-stack)` in `speckit ps` and proceed one at a time, with zero port collisions. The order is the operating system's: a plain `flock` grants a released lock to whichever waiter the scheduler runs first, so a run may wait longer than one that asked after it (DD-046, the accepted risk of DD-018 again). The same lock serves the driver's own steps and `speckit lock` inside an agent turn. *(Later: first-come order by a ticket queue, with the position shown in `ps` — designed in cycle 6, DD-040, and cut from 1.0 by DD-046.)*

### Hazard 2: CPU, RAM & Container Saturation Across All Projects — 2.0
*Not built in 1.0. With three or four runs, 1.0 relies on named locks (Hazard 1) for the heavy shared stack; the caps below come with the global config file.*

Four simultaneous full builds, Testcontainers SQL instances, or bundler runs can OOM a workstation.
- **Solution — Machine-wide global concurrency pools** in `~/.config/speckit/config.yaml`, shared across **both Claude and Hermes** runs and across all repositories:
  - **Global heavy-build slots** (e.g., `max_heavy_builds: 2`): caps simultaneous compilation, full test suites, and Docker/Testcontainers runs via shared slot locks.
  - **Global active-LLM session cap** (e.g., `max_concurrent_llm_sessions: 4`): caps concurrent agent invocations machine-wide.
- **Result**: All 4 agents think and edit concurrently (network I/O bound) while heavy local builds queue smoothly behind the global cap.

#### Scope of Hazards 1 and 2: driver-run steps by default, agent-run steps by opt-in
The driver sees only the steps it runs itself (the mechanical tail, CI, E2E under stage 6). Seam probes, the `[DEMO]` walk, builds and unit tests inside an implement turn are the agent's own shell calls, which the driver cannot see.
- **Driver-run steps** (the tail's lanes and checks, e2e): the driver takes the lock itself *(slots are 2.0)*.
- **Agent-run steps** (probes, the demo) named in the `locks` block: the driver's prompt tells the agent to run them through `speckit lock <resource> -- <cmd>` (DD-025). An agent that ignores the prompt can still collide with another run — the agent reports the failed step and the run yields (a risk the epic inherits). A project may also write the wrapper into its own `lanes` / `checks` / probe commands.
- **Optional — enforcement**: a project may add a pre-tool hook (Claude Code `PreToolUse`, the Hermes equivalent) that refuses a listed heavy command run without the wrapper. Off unless the project configures it.

### Hazard 3: Provider Rate Limits, Spend Control & Granular Model Splitting
Multiple concurrent sessions hitting one provider trigger 429s and risk silent quota drain.
- **Per-project default, per-run override**:
  - Every project declares its default role-to-model split (e.g., `oesgpoint` defaults `implement` to Claude Opus and `final_review` to Hermes/GPT-5; an MVP repo defaults `implement` to Claude Sonnet and `final_review` to a fast fresh model). A run may override it with CLI flags.
  - *2.0*: an individual task in `tasks.md` overrides its runner and model. How a mid-phase override runs (the phase split into turns around the task, or overrides only at phase boundaries) is decided there.

- **Resilience & Spend Guardrails**:
  - Cross-provider role splitting spreads load across provider quotas naturally.
  - Transient provider failures (429 / 529 / network drops) trigger exponential backoff *(1.0)*; an optional fallback runner/model is *2.0*.
  - A project file may name concrete runners and models. When the named runner is not installed on this machine, the run refuses to start and names it — no other runner is substituted (fallback runners are 2.0, DD-008; F144).
  - A per-stage wall-clock timeout pauses cleanly into `WAITING_HUMAN` *(1.0, a fixed default)*; turn caps, cost figures and per-run cost caps are *2.0*.

#### Claude Code login and usage limits (1.0)
Hermes runs local models here and needs no login. Claude Code runs on the user's subscription; facts below were checked on this machine (Claude Code 2.1.340, a Team seat) and in the Claude Code documentation (`authentication`, `headless`, `errors`, `env-vars` pages, 2026-12-10).

- **One login serves every run**: `/login` stores the credentials once per config directory (`~/.claude/.credentials.json` on Linux), so every `claude` process of the user — headless or interactive, in any worktree — uses it. The driver therefore:
  - never sets a different `CLAUDE_CONFIG_DIR` and never passes `--bare` (bare mode ignores the subscription login);
  - removes `ANTHROPIC_API_KEY` from the runner's environment (always, in 1.0 — DD-058) — with the key present, `claude -p` always uses it and the subscription is silently bypassed.
- **The login has an end date**, and using Claude Code does not extend it (here: 2026-12-31). At `speckit run` the driver reads it (`claude auth status`, or `credential_expires_at` in every turn's result) and refuses to start a Claude run once it has passed. With under 10 days left it says so at start and in a notification.
- **Login expired mid-run** (`authentication_failed`, "OAuth session expired and could not be refreshed"): the run goes to `WAITING_HUMAN` with one instruction, and each other Claude run does the same at its own next turn (no run tells another — DD-049) — log in again (`claude`, then `/login`) — and continues with `speckit run <run> --resume` afterwards. Hermes runs are not affected.
- **Refresh race** ("another Claude Code process is refreshing it"): transient by the documentation; the driver retries the turn after a minute, at most three times.
- **Usage limits** — the 5-hour and the weekly window of the plan, shared by all Claude runs on the seat (and by the user's own chat):
  - The adapter runs turns with `--output-format stream-json`. Every turn reports a `rate_limit_event` with both windows' utilization and reset time as a Unix timestamp (measured: `five_hour` 0.39, `seven_day` 0.63, each with `resetsAt`).
  - **A turn that hits the limit** does not fail the run. The run pauses as `WAITING_HUMAN (claude limit, resets 01:20)` — a logistics pause in the run record, with a notification that names the reset time; the run's state keeps the session id, and after the reset the owner continues the **same session** with `speckit run <run> --resume` (DD-049, narrowing DD-013). The no-progress check still runs on the resumed turn.
  - **Other Claude runs** are not told: each pauses the same way at its own next turn, so four runs at a limit are four pauses and four resumes. Hermes runs continue. *(Later: one shared limits record, the wait for the reset and the resume without the owner — cut from 1.0 by DD-049; the real limit output has not been seen yet, SP-009.)*
  - **A weekly limit** can be days away: the run pauses the same way, and the notification names the date and the alternative — resume with another implementer runner (`speckit run <run> --resume --implementer hermes/<canonical-model-id>`), which the `final_review` check (§2.4) still governs: the switch is offered only when it would pass (with Claude implementing and Hermes reviewing under `other-agent`, a Hermes implementer would be reviewed by itself), and a switched role starts a fresh session (F188).
- **Retries are layered**: Claude Code itself retries 429 and 529 (up to 10 times, `CLAUDE_CODE_MAX_RETRIES`) and reports each retry as a `system/api_retry` event; the driver's own backoff applies only after Claude Code gives up.
- **Not yet verified** (SP-009, deferred to a probe in the Claude adapter's feature — DD-015): the exact output of a `claude -p` turn that hits the limit — the exit code, the result fields (`is_error`, `api_error_status`), and whether the `rate_limit_event` then says `rejected`. The documentation does not describe it. Until it is seen, the adapter treats any of these as a limit hit: a `rate_limit_event` whose status is not `allowed`, a final `api_retry` with `error: rate_limit`, or an error result with status 429 or the text "hit your … limit".

### Hazard 4: Crashed Workers, Orphans & Worktree Hygiene
- Each `~/.local/state/speckit/runs/<id>.json` records its OS PID, worktree path, branch, active stage, and CLI session IDs.
- `speckit ps` verifies PID liveness on every view so sleep-interrupted or crashed workers appear immediately as `CRASHED (resumable)`.
- Because every step is derived from the files (invariants 2 and 4: a phase with a `**Draft**:` line is not finished), `--resume` skips all finished stages and picks up cleanly at the interrupted step.
- `speckit clean` tears down merged worktrees and prunes stale lock/state records.
- **Stopping and crashes** (`spikes/SP-007`): `speckit stop` ends the runner normally, and both runtimes then end their own children. After a crash or a hard kill they do not — the command the agent was running (a booted stack, a build) keeps running, in a process group of its own. `stop`, `--resume` and `clean` therefore end whatever a turn left running — and at the end of every turn the driver **stops that turn's scope** once the runner has left it, which ends everything the turn left running and releases its locks — so a stack a probe left running does not hold the lock against the same run's later e2e (F82, F153); the `--bg` worker itself runs under the user's `systemd` manager, and **each turn's runner** starts in its own user scope named per turn (`speckit-<run>-<turn>`, `systemd-run --user --scope` — a name still in use is refused, so a per-run name would fail while a previous turn's stack lives; F118) — a cgroup which holds every descendant whatever session or process group it starts — stopping the scope ends them all and releases their locks; a user `systemd` manager is therefore **required** in 1.0: without one `speckit run` refuses to start and says so (DD-047; the sweep of recorded descendants that F106 added as a fallback is left for later). *Measured* (`spikes/SP-015`): a descendant that starts its own session stays in the scope; stopping the scope ends every process and releases every lock; a crash of the worker or the runner leaves the scope and its descendants alive until it is stopped. With lingering on, a background run outlives the user's sessions; without it, the user manager and its scopes stop at the last logout — `speckit run --bg` checks lingering and logind's `KillUserProcesses` and says what a logout will do; with the worker and its runners under the same user manager they share one fate (F117). `stop`, `--resume` and `clean` stop every scope with the run's prefix. **What a scope does not hold**: containers started through the Docker socket (an Aspire stack, a test database) run under the Docker service, outside the user's scope — stopping the scope would free the lock while the containers still hold their ports. DD-065 gave a named lock a **clean-up command** for this, run by the driver before the lock is freed. Round 19 showed it does not fit how the lock is held (F162): a stack started detached lets the wrapped command exit, so the lock is free in the middle of the turn while the containers keep the ports — before any end-of-turn clean-up; and the driver cannot tell which locks an agent's own `speckit lock` took, so a clean-up at turn end could tear down a stack another run holds. **Ruled (DD-071)**: in 1.0 **the locked command owns the stack's whole life** — boot, use and teardown are one command under the lock (a script that brings the stack up, runs the tests and brings it down), so the lock and the ports end together. For a step the **agent** runs against a stack (a probe over several tool calls, a `[DEMO]` walk) the stack itself is the locked command: started under the lock, kept running while the agent uses it, and ended by the agent or by the stop of the turn's scope. So that this also holds outside turns, **every session the driver starts** — `attach`, `--plan interactive`, `new` — runs in a scope of its own, stopped when the owner leaves (F180). There is no clean-up command in 1.0; a step that leaves a detached stack behind can collide with the next run, and that is the project's risk. The same holds when the turn is cut short — `stop`, `attach --now`, a timeout: containers live outside the scope, so they are torn down only if the project's command handles the termination signal, and the driver stops a scope with a signal and a grace period before it kills (F173). The managed stack lifecycle is 2.0.

### Hazard 5: Shared Numbers and Shared Files Across Worktrees — Accepted Risk (1.0)
Each worktree allocates ids from its own checkout (`next_id` scans the local ADR and epics directories), and every close patches the same project files (the ADR index, the epic's `features.md`, AGENTS.md, the module design docs). Two features closed in parallel can take the same ADR number and edit the same lines.
- **Decision (owner, 2026-12-08 — DD-001)**: accepted for 1.0. The first feature merged to the base branch wins; the second resolves the merge conflicts when it syncs. No machine-wide allocation lock in 1.0. Feature numbers: where a tracker gives them they do not collide; where it does not, `speckit new` takes the next number over **every ref and every worktree of the repository** (`git for-each-ref`, `git worktree list`) and `origin/<base>`, so two runs on one machine cannot take the same one — two machines still can, under the same accepted risk.
- **Guard**: two ADR files with one number but different names merge without a git conflict, so `lint_artifacts` reports "ADR files share a number" as an error on every open feature, and `project_status` hints at it. The check runs in the mechanical tail after the sync and at the close gate.
- **Renumbering** the later ADR includes every place that cites it: the ADR index, `close.md`, `change-record.md`, `plan.md`.
- **Sync is merge-only**: the driver never rebases — the freeze base, the RED evidence and the gate stamp name commit hashes. A conflict yields to a human.

---

### Risks the Epic Inherits
| Risk | Status |
|---|---|
| Parallel features take the same ADR / epic numbers and edit the same shared files | accepted for 1.0 — owner, 2026-12-08 (DD-001) |
| A locked step that leaves a detached stack (containers under the Docker service) frees the lock while the ports stay taken, and the next run collides | accepted — owner, 2026-12-10 (DD-071): the project writes the step as one command that also tears the stack down |
| Agent-run steps that boot a shared stack can collide unless the project wraps them | accepted, the wrapper optional — owner, 2026-12-08 (DD-003) |
| Lock order is the OS's, not first-come | accepted again — owner, 2026-12-10 (DD-046, reversing DD-040; DD-018 stands): a run can wait longer than one that asked after it |
| Tree walks and scripts can read protected data inside the worktree | accepted — owner, 2026-12-10 (DD-019) — *a 2.0 matter now: the guard left 1.0 (DD-063)* |
| Interactive Hermes has no read protection until the user sets the variable | accepted — owner, 2026-12-10 (DD-020) — *a 2.0 matter now: the guard left 1.0 (DD-063)* |
| **1.0 has no file protection of its own**: a model can read and write any file in the worktree, and on Hermes only its own approval policy refuses a command before it runs — destructive ones it flags (`spikes/SP-003`), not a push or a cloud CLI — Claude Code is held by its tool allow-list in roles without a free shell and by a text filter beside one (`spikes/SP-019`); a push to the remote is meant to fail on both runtimes through the runner's environment (measured in a shell, `spikes/SP-019`); a repository's own hooks keep working | accepted — owner, 2026-12-10 (DD-063): the hook installer moves to 2.0. For oesgpoint the owner states the six tracked `ecoinvent_*.sql` files are schema without data; its own Claude hook stays in force, and a Hermes runner there has no guard |
| A worker that crashes sends no notification — it is the notifier; `CRASHED` shows only in `speckit ps` | accepted — owner, 2026-12-10 (DD-073); `ps --watch` shows it |
| Logins stored in files stay usable | accepted — owner, 2026-12-10 (DD-021) |
| The runtimes load their own environment files (`~/.hermes/.env`, an `env` block in Claude's settings), so what they hold reaches the runner whatever the driver removes (F145) | accepted — owner, 2026-12-10 (DD-062); with DD-068 the driver removes only `ANTHROPIC_API_KEY`, so this matters again when the clean environment returns in 2.0 |
| The driver reads Hermes's private session database for the reported model, the tokens, the refusals and the live view, with no version check (DD-053) | accepted — owner, 2026-12-10 (DD-059); the adapter checks the tables and columns it reads at start and refuses when one is missing — a shape check, not a version check (F150) |
| The usage-limit output is unverified | deferred to the adapter's probe — owner, 2026-12-10 (DD-015) |
| An implementer or fixer that meets an unrecorded conflict mid-work may decide it instead of yielding — measured only for plan turns (`spikes/SP-014`, F159) | accepted — owner, 2026-12-10 (DD-066): the new assumptions are surfaced after every turn (DD-038), and the first features show how often it happens |
| A headless model may decide an owner question instead of yielding | **measured** (`spikes/SP-014`, DD-028): 25 of 25 headless plan turns on three models yielded on a decision the spec marks as open, under the generic protocol. **Residual — handled by DD-038** (the protocol names the tier and constitution exceptions; new assumptions are surfaced after every turn), **accepted for the rest** — owner, 2026-12-10: owner-class decisions the spec does not mark (the size tier, a constitution exception, a new table) were often recorded as assumptions, confirmed only at the demo or the final review; implement and fix turns were not tested (round 11, F108) |
| The review turn's deny list is not a sandbox: a reviewer can still cause side effects outside the tree | accepted — owner, 2026-12-10 (DD-029); sandboxes are 2.0 (DD-014) |
| Ripgrep becomes a machine dependency where Hermes runs (`spikes/SP-011`) | accepted — owner, 2026-12-10 (DD-030) — *a 2.0 matter now: the guard left 1.0 (DD-063)* |
| An agent ignores the prompt to wrap a lock step, and two runs collide on the shared stack | accepted — owner, 2026-12-10 (DD-031) |
| The guard under an interactive Hermes session was never run (only headless, `spikes/SP-002`) | accepted — owner, 2026-12-10 (DD-033); probed in the guard's feature (SP-012) — *a 2.0 matter now: the guard left 1.0 (DD-063)* |
| Ripgrep-based search and the `transform_tool_result` filter are unproven (`spikes/SP-011`) | accepted — owner, 2026-12-10 (DD-034); probed in the guard's feature (SP-013) — *a 2.0 matter now: the guard left 1.0 (DD-063)* |
| A runner reports a model id different from the configured one (e.g. a Hermes session that changes model mid-way, `spikes/SP-005`) | handled: a mismatch pauses the run (§2.4); the residual accepted — owner, 2026-12-10 (DD-035) |
| A logout without lingering was not tried (`spikes/SP-015`, `SP-016`; Hermes inside a scope confirmed by SP-016) | handled: `run --bg` warns; the owner's one-time logout test is in SP-016 |
| The headless flags and output of the Claude Code and Hermes CLIs change under the driver (both are young and release often) | accepted — owner, 2026-12-10 (DD-032, DD-053): no version is checked or refused; automatic updates are off and the version is recorded per turn, so a format change after a deliberate update is found by a misbehaving run and traced through the usage log |
| Cloud and service tokens set in the user's shell reach every runner (no clean environment in 1.0) | accepted — owner, 2026-12-10 (DD-068, reversing DD-051 and the 1.0 half of DD-014); the same exposure as a manual session, now unattended |
| Runs at a Claude limit wait for the owner: overnight they stay paused until morning | accepted — owner, 2026-12-10 (DD-049) |
| Interactive phases have no token figures in the usage log | accepted — owner, 2026-12-10 (DD-050) |

### Probes the Epic's Features Own
What this discovery leaves unmeasured, each with the scope row whose feature settles it — as a `[SEAM]` probe or as the feature's own contract (round 20). None is an open decision of the design.

| What is unsettled | Row | What that feature must show |
|---|---|---|
| The `ci_*` / `pr_checks` command and output contract (F156) | SC-15 | fixed placeholders, exit-code rules and the form of `ci:<id>`, against both `az` and `gh` |
| The push URL override under real runners (F168, `spikes/SP-019`) | SC-15 | neither runtime strips or replaces git's environment configuration before it starts a shell command |
| A project's own allow rules beside a role's allow-list (F165) | SC-16 | in a trusted repository, whether tracked allow rules widen a headless role's tools |
| A Hermes resume on a second real model; several readers of the session database (`spikes/SP-020`, F157) | SC-02 | context, token differences and the recorded model after the change; no stall with three or four writers and the live view reading |
| `attach --now` inside a scope, with a child that started its own session (F158) | SC-20 | the session intact, the child ended, its lock free |
| The real usage-limit output (`spikes/SP-009`) | SC-07 | recorded at the first real hit; the stub corrected to it |
| The exact step table, the applied mark, the test author's rhythm (DD-022, F149, F160, F170) | SC-13 | the rows, proven by the walks of DAC-14 |
| A refusal by Hermes's approval policy as it appears in the session record (§5.3, F184) | SC-02 | the adapter reads it; no spike read one |
| A notification from a worker started over ssh or under the user manager (F183, F184) | SC-06 | it arrives, or the run says it cannot notify |
| A logout without lingering (`spikes/SP-016`, the owner's step) | SC-17 | what happens to a background run, recorded once |
| `DISABLE_AUTOUPDATER` honoured by the installed Claude Code (documentation only so far) | SC-19 | the version unchanged across a run |

## 7. Security, Permissions & Safety in Headless Mode

1. **Role-Based Least Privilege**:
   - **Reviewer & Devil's Advocate runners — a review turn has three limits**:
     - *Allowed writes, per stage* — the Review row of the workflow skill's write table as SC-13 extends it: pre-implement review → `review.md`, `context.md`, the history entry, and the accepted fixes to `spec.md` / `plan.md` / `tasks.md` / `decisions.md`; final review → `review-final.md`, `evidence/final-*`, `context.md`, the history entry, new `bugs.md` entries, `BF-###` lines in `tasks.md` (`premerge_findings: tasks`), `question` rows in `decisions.md`, approved spec / plan patches, and the merge checklist on first use. No source file. A NOT READY verdict therefore leaves its bugs or BF tasks behind, and row 9 of the next step picks them up.
     - *Mutating commands during a review turn*: in 1.0 nothing of the driver's refuses them before they run (DD-063). Claude Code's headless mode refuses every tool the role's allow-list does not name (`spikes/SP-003`), so a Claude reviewer whose list names no shell cannot push or call a cloud CLI, as far as the role's list is the whole permission set — a repository's own `.claude/settings.json` may add allow rules (oesgpoint's allows `dotnet build`, `dotnet test` and read-only `git`), and whether those add to a headless role's list is unsettled: one run in a scratch repository refused a command the project's rule allowed, possibly because that workspace was never trusted (F165; a probe in SC-16's feature, in a trusted repository) — a role that needs the shell freely (the implementer, a reviewer that runs the tests) carries deny rules for single commands, which are a filter on the command's text: measured for `git push`, the plain spelling, a compound command, `env`, an absolute path and a variable were refused, and an option before the subcommand, a nested shell and a script passed (`spikes/SP-019`); a Hermes reviewer is held by the prompt, and by Hermes's own approval policy for the commands that policy flags (F179) — a push or a cloud CLI is not among those measured. *(2.0, with the guard: `git push`, `git commit` outside the allowed files, cloud and pipeline CLIs, database writes and any write outside the worktree are refused on both runtimes, the driver marking the turn as a review.)*
     - *The tree check is the backstop*: after the turn, the driver looks at what the reviewer changed. A change outside the allowed files means the reviewer **broke its limits** (for example it edited a source file to fix a finding itself) — the turn is **invalid**, whatever verdict it wrote. This is not a review that found problems: a verdict of NOT READY is a normal result and goes to the fix path (stage 2: the accepted fixes to spec / plan / tasks; stage 5: one fix batch by the implementer, or the bugfix chain).
       - An invalid turn does not count as a round. Nothing is thrown away: the driver saves the stray changes into the run's state directory (a patch of the tracked files, a copy of the new untracked ones) and puts back **only those paths** — never a whole-tree reset or clean. The saved patch is shown with the run, so a useful stray fix can be handed to the implementer.
       - The review is then run once more in a fresh session. A second invalid turn stops the run as `WAITING_HUMAN`.
       - **The tree is clean before a review turn and before the tail** (F154): an interrupted or crashed turn can leave uncommitted edits or a stale `.git/index.lock`. Before a tail, a review turn or a sync the driver requires a clean tree and otherwise pauses with the list of files — a plain pause, the owner decides what the leftovers are (attach and finish, commit, discard); the driver decides no ordering from it, because the server reads the files and an uncommitted change already counts there (F163). `context.md` is not a leftover: the server rewrites it on every `get_next_actions`, so the check ignores it and it rides the next commit as `commits.md` says; the typed next step itself writes nothing. An index lock is a plain file, not a held lock: `--resume` removes it when no process of the run's scopes is alive (F171).
       - If the reviewer made a **commit** that touches other files, the driver does not rewrite history: the run stops as `WAITING_HUMAN` and names the commit.
       - The check sees file edits only, and only after the turn — in 1.0 it is the one limit that holds on both runtimes.
   - **Implementer & Fixer runners** run with scoped edit/build/test permissions and explicit **hard-deny boundaries** (no writes to protected environments like `prod`, no force-push, no destructive git resets) — in 1.0 these are deny rules on the command's text for Claude Code roles and the prompt alone on Hermes (DD-063, `spikes/SP-019`); refusal on both runtimes comes with the guard in 2.0.
2. **Hook Parity Across Claude and Hermes — Installed Per Repository** — **moved to 2.0 (DD-063)**:
   - **1.0 has no file protection of its own**: no guard script, no adapters, no git hook, no ignore file, and the keys `read_protected`, `write_protected` and `forbidden_commands` are not read. What 1.0 keeps is the first line below — a repository's **own** hooks (a `PreToolUse` hook it commits, as oesgpoint's licensed-data guard; a Hermes plugin the user has enabled) run in headless turns as they do in a manual session. For Hermes that needs `HERMES_ENABLE_PROJECT_PLUGINS=1`: in 1.0 the driver does not set it — it would load code from the repository — and passes it on when it is set in the environment of the command that starts the worker — `run`, `reply` or `--resume`, each with its own environment; nothing of it is stored in the run record (F166, F183). Everything after that line describes the 2.0 guard, as designed and spiked in this discovery (`spikes/SP-002`, `SP-006`, `SP-008`, `SP-011`; SP-012 and SP-013 stay deferred with it).
   - The driver never invokes flags that bypass repository safety hooks.
   - **One guard script in the repository** (`specs/hooks/guard.py`) reads the rules from `specs/git-conventions.md`: **read-protected paths** (never opened, listed or searched — licensed data such as oesgpoint's ecoinvent tables), **write-protected paths**, and forbidden commands. Both runtimes call the same script, so the rules cannot drift apart; it resolves every path the way the shell would (relative, absolute, `..`, links, globs, simple variables, `cd`) before it matches.
   - **Read protection has three layers, and only the last is complete** (`spikes/SP-006`): (1) the guard refuses a **direct** read in any spelling; (2) the installer lists read-protected paths in an ignore file, which Claude Code's built-in search honours; Hermes's search honours it only when ripgrep is installed (it falls back to `grep -r`, which honours none — `spikes/SP-011`), so the installer requires ripgrep where Hermes runs and the Hermes adapter also drops search matches under read-protected paths (`transform_tool_result`) — without layer 2 a search over the repository root returns the protected content; (3) the data is kept **out of the worktree** (untracked data is not in a new worktree at all) — the only layer that holds against a command that walks the tree (`grep -r`, `find`, an archive) or a program that opens the file itself. The installer says which layers a repository has. That layers 1 and 2 leave tree walks and scripts open is an accepted risk for 1.0 — owner, 2026-12-10 (DD-019).
   - **Two committed adapters**: a `PreToolUse` entry in `<repo>/.claude/settings.json`, and a plugin in `<repo>/.hermes/plugins/spec-kit-guard/` that registers a `pre_tool_call` hook. The guard writes nothing to `~/.claude`; the one user-level line spec-kit writes there is `DISABLE_AUTOUPDATER` (DD-053), by the toolkit's installer, with the owner's confirmation. Hermes needs **one global line**, written once by `speckit hooks install` with the owner's confirmation: `plugins.enabled: [spec-kit-guard]` in `~/.hermes/config.yaml` — Hermes loads no plugin that is not on that list, and the list is read only from the global config (`spikes/SP-002`). It names the plugin, not a repository, so it serves every repository that ships the guard.
   - **A git hook as the base layer** (`core.hooksPath` pointing into the repository): it refuses a commit of protected data whichever agent or person made it. It sees commits only: it protects **writes**, and cannot stop a **read**. One setting serves every worktree, and each worktree runs its own copy of the hook (`spikes/SP-008`) — so the guard **write-protects its own files** (`specs/hooks/`, the `.claude/settings.json` hook entry, `.hermes/plugins/spec-kit-guard/`), and a commit with `--no-verify` is a forbidden command.
   - **Installed by spec-kit**: the constitution skill offers it when the project declares protected paths; `speckit hooks install` does the same later.
   - **The guard is checked before every turn**: its files — `specs/hooks/`, the two adapters, the ignore file, the guard's rule lines in `specs/git-conventions.md` (`read_protected`, `write_protected`, `forbidden_commands`), and `.claude/settings.local.json` (a local setting can switch every hook off — from the Claude Code documentation, not run) — must be identical to their version at the run's start, and no commit since then may touch them (a comparison with the base branch's tip would stop every run whenever another feature merges a guard change) — a turn that rewrote and committed them would otherwise pass, since the hook that should stop the commit is the worktree's own, edited copy (`spikes/SP-008`); a modified guard stops the run (F77, F81).
   - **Preflight**: the driver refuses to launch a runtime whose adapter is missing from a repository that declares guards, and checks that the hook file exists **in the run's worktree** — a branch cut before the guard was installed has no hook folder and would commit unguarded, without a warning (`spikes/SP-008`).
   - **Hermes caveat**: Hermes loads project plugins only with `HERMES_ENABLE_PROJECT_PLUGINS=1` (off by default — a project plugin is code from the repository), and only from `./.hermes/plugins` of the **launch directory**. The driver sets the variable for every headless run and launches in the worktree. An interactive Hermes session needs it set by the user (a shell alias or `direnv`); until then the git hook is the only guard there — which means **no read protection at all**. In a repository with read-protected paths, the installer says so and prints the line to add to the shell — accepted risk for 1.0, owner, 2026-12-10 (DD-020). *Verified headless on Hermes 0.20.5 (`spikes/SP-002`); the interactive session not yet run.*
3. **The remote belongs to the driver** (push, pull requests, CI):
   - In a headless run the driver performs every remote operation itself, as ordinary subprocesses outside any agent hook: `git push`, opening the draft pull request and marking it ready, queueing and reading CI — with the project's own commands (`ci_queue`, `ci_status`, `pr_checks`, the `gh` / `az` lines in `specs/merge-checklist.md`). The timing is the one `references/commits.md` already sets: the draft PR at the end of implement when the review reads the PR, otherwise after the close; `ci_before_pr` and `always_push` as written.
   - Implementers and fixers commit locally, the driver pushes. In 1.0 that is a rule of the prompt, held in two ways (`spikes/SP-019`): every runner, on both runtimes, starts with the **push URL of the repository's remotes overridden in its environment**, so a push to the remote fails in git whatever the spelling — measured **in a plain shell, not under a runner** (the plain command, an option before the subcommand, a nested shell and a script), while the driver's own environment pushes as before; the probe under both runners belongs to SC-15's feature, and a remote the agent adds in the turn is not covered (F168); the override covers every remote of the repository, is added to a git configuration the user's environment already carries instead of replacing it, and is set for every session the driver starts, an `attach` included — a session the owner starts by hand is untouched (F174); and Claude Code roles carry a deny rule for the push, which refuses the plain spellings first and says why. Neither stops a push to a URL typed out or a model that unsets the variables — both deliberate; a push an agent made anyway shows at the driver's own push. *(2.0, with the guard: in every turn the driver marks (`SPECKIT_TURN`), `git push`, `gh pr …`, `az repos pr …` and pipeline CLIs are refused on both runtimes.)* Interactive sessions keep today's behaviour.
   - The driver uses the user's own credentials (SSH agent or git credential helper, the `gh` / `az` logins). At `speckit run` it checks them (`git ls-remote` on the remote, `gh auth status` or `az account show`) and refuses to start a run that would fail at the push.
   - Nothing may wait for a password: git runs with `GIT_TERMINAL_PROMPT=0` and SSH in batch mode, so a credential that needs a prompt fails at once and the run goes to `WAITING_HUMAN`.
4. **What the model can still do — and how far 1.0 limits it**:
   - The driver owns the outward actions (item 3), the worktrees, the recorded human words and the gate. The model still runs shell commands of its own choosing in implement turns — builds, tests, local commits, the demo app, probes, package installs. In 1.0 nothing of the driver's stands between the model and those commands (DD-063); the guard of 2.0 (item 2) is a second layer even then: it matches paths and commands by text, so a glob, a script or a token read from a file passes it.
   - **The runner's environment — 1.0** (DD-068): the driver starts every runner with the user's environment, with two changes — `ANTHROPIC_API_KEY` is always removed — a `claude` runner is on the subscription login in 1.0 (DD-058, F182), and the push URL of the repository's remotes is overridden (item 3, `spikes/SP-019`). Nothing else is removed: cloud and service tokens set in the user's shell reach the runner, as they reach a manual session today. *(2.0: the clean environment designed in cycles 2 and 7 — variables removed by name pattern (`*_TOKEN`, `*_KEY`, `*_SECRET`, `*_PASSWORD`, the cloud prefixes) with the project's additions, and `runner_env: strict` as an allow-list; round 19 showed the patterns also remove private-registry tokens a build needs, and that the runtimes reload their own environment files behind it.)* Logins stored in files (`~/.azure`, `~/.config/gh`, `~/.aws`, `~/.kube`) stay usable as well: any CLI an agent runs can use them — accepted risk for 1.0, owner, 2026-12-10 (DD-021).
   - **The runtimes' own sandboxes — 2.0**: Claude Code's shell sandbox (filesystem and network limits) and Hermes's Docker terminal backend confine agent shell commands to the worktree and the allowed hosts. To be spiked before 2.0.
   - **A separate OS user or container per run — 3.0**: the only option that holds against a misbehaving model (no access to the user's home, logins or other repositories); it costs set-up per repository (toolchains, the local stack, shared ports).
5. **Permission Escalation = Yield, Never Hang**:
   - If an agent encounters a denied tool or requires an out-of-policy action (e.g., adding a dependency or running an admin command), it yields into `WAITING_HUMAN` rather than hanging on an invisible permission dialog.

---

## 8. 1.0 Acceptance Criteria

1.0 is considered complete when all nineteen behaviours are demonstrated end-to-end. Each criterion says how: *[auto]* — a test with stub runners or fixtures, in the plain-script suites (ADR 0009); *[live]* — a demonstration with the real runtimes on this machine, recorded as evidence; *[owner]* — the owner's quoted words (DAC-04's notification and DAC-12's `--plan interactive` session also need the owner at the screen). The driver's *[auto]* tests are a fourth plain-script suite — ADR 0009 names three, and is amended when the suite is added:
1. **DAC-01 — Parallel isolation** *[live]*: Two features in the same repository plus one feature in a second repository run concurrently via `speckit run --bg` with zero branch/file collisions and accurate live status in `speckit ps --watch`.
2. **DAC-02 — Named locking** *[auto: two stub runs, one lock]*: Two runs requesting a shared local stack (`aspire-stack`) serialize cleanly (`QUEUED (aspire-stack)` → `RUNNING`), whichever runtime each uses; after a worker is killed the lock is free once the turn's scope is stopped; at the end of a turn, a stack a probe left running is ended and the lock released (`stop`, `--resume` or `clean`). *(The global `max_heavy_builds` cap is 2.0.)* A waiter killed while it waits does not block the others. *(First-come order is not a 1.0 criterion — DD-046.)*
3. **DAC-03 — Model routing per role** *[auto: stub runners]*: a feature is implemented by one runner/model and — with `test_author: fresh` or `other-agent` — its `[TEST]` tasks written first by the `test_author` role's own session; each role's runner is started with the configured provider and model on its command line, on both runtimes; its final review runs in a fresh session of a reviewer that satisfies the project's `final_review` value, recorded with canonical ids in the `tasks.md` `**Implemented-by**:` line and the `review-final.md` round header; a reviewer that does not satisfy it is refused by the close gate under `regulated`, and reported by lint under `standard`.
4. **DAC-04 — HITL round-trip** *[live]* *[owner]*: A headless pause triggers a notification; `speckit reply` writes exact quoted rulings into SSOT and auto-resumes to completion; `speckit attach` opens the live session in the worktree and hands back by continuing headless when the owner leaves. Under `regulated`, a shorthand reply is shown expanded and confirmed before it is recorded, and a bare option letter is refused by the gate as a placeholder approval. After a plan turn that records assumptions, they appear in the notification and in `speckit ps` while the run continues, and `speckit reply` can overrule one; a size-tier change and a constitution exception are written as `question` rows, not assumptions. The same holds after an implement turn, and across a driver restart; a reversed assumption is applied by the next turn of its phase before the run moves on (the overrule walk of DAC-14).
5. **DAC-05 — Crash & no-progress recovery** *[auto: stub runners]*: Terminating a worker mid-run surfaces as `CRASHED` in `speckit ps` and resumes without repeating completed stages; an agent exiting `0` with an inline unanswered question is caught as `WAITING_HUMAN`.
6. **DAC-06 — Same gate, every phase logged** *[auto: stub runners, up to the close commit]* *[live: publishing]*: a feature run headless from `run` to the close commit passes `close_feature` and `lint_artifacts` with no error, and its usage log has an entry — runner, model, tokens, run time — for every phase; the interactive ones the driver started (`new`, `attach`, `--plan interactive`) carry the runner, the model and the run time, without tokens (DD-050); publishing to `done` is shown live with DAC-15. A failing acceptance criterion in that run leaves a bug entry written by the driver, and the tail evidence names the commit it ran on (F189). *(The comparison with a manual feature is a measurement for the owner, not a pass condition.)* *[live]*: the usage logs of the DAC-01 and DAC-09 runs carry the tokens each real runtime reported.
7. **DAC-07 — Fail-closed separation** *[auto]*: under `regulated`, a run whose reviewer does not satisfy `final_review` is refused before the reviewer starts, and the close gate refuses the same feature when it is closed by hand; an alias where a canonical id is required is refused at start, and a reviewer whose reported id differs from the configured one pauses the run.
8. **DAC-08 — Guards on both runtimes** — *moved to 2.0 with SC-12 (DD-063); not a 1.0 criterion.* What 1.0 shows instead *[live]*: in a repository that commits its own Claude Code hook, a headless turn is refused by that hook as a manual session is. *(The 2.0 criterion, as written before: a direct read of a read-protected path and a write to a write-protected path refused before the tool runs; the built-in search returning no read-protected content on both runtimes; a mutating command in a review turn refused; a run refused when an adapter is missing; the git hook and Hermes's one global line written by the installer; a changed guard file stopping the run.)*
9. **DAC-09 — The workspace comes first** *[live]*: two size-M features started with `speckit new` in one repository are specified, run and closed in their own worktrees, with the main checkout left on the base branch. `speckit new` takes a feature number no ref or worktree of the repository already uses.
10. **DAC-10 — Usage limits** *[auto: stub runner]*: with a stub runner that reports a usage limit, the run pauses as `WAITING_HUMAN (claude limit, resets …)` with a notification that names the reset time, and `speckit run --resume` continues the same session; an expired login pauses each Claude run at its next turn with the instruction to log in. *[live]*: the first real limit hit is recorded as the SP-009 probe, and the stub is corrected to it. A login that has expired is refused at start, and one ending within ten days is reported at start.
11. **DAC-11 — The runner's environment** *[auto]*: a runner started by the driver does not see `ANTHROPIC_API_KEY`, and a `git push` to the repository's remote from inside an agent's shell command fails while the driver's own push works. *(The clean-environment criterion — tokens and secret-looking names removed, `strict`, `inherit` — is 2.0, DD-068.)*
12. **DAC-12 — The lifecycle commands** *[auto]* *[owner: `--plan interactive`]*: `stop` leaves a run resumable; `clean` removes the worktree and archives the record; `logs` shows the run's turns; `--plan interactive` opens the planner and continues headless; `new --bug` and `new --reopen` cut the branch names from `git-conventions.md`. A project whose `sync_before_review` is `rebase` is refused at start.
13. **DAC-13 — Every pause is a record** *[auto: stub runners]*: each owner pause — an owner question, an AWAITING-OWNER final review, the review cap, an acceptance stop, a `[DEMO]`, a manual criterion, the close approval — appears in the feature's files; each logistics pause — `always_push: false`, a sync conflict, a credential prompt, a run that cannot execute, a Claude usage limit, an expired login — appears in the run record; a driver restarted during either shows the same pause in `speckit ps`.
14. **DAC-14 — The next step proves its invariants** *[auto: fixtures in test_workflow.py]*: the walks listed under *Rules of the next step* run as tests against the real server and each ends in `done` or the expected pause, with no step repeated on unchanged files; every typed problem code of the close gate, the close-document checks and the regulated lint maps to a named row (the generic pause counts as a failure), and the reopen walk shows its full sequence.
15. **DAC-15 — Remote operations** *[live: a scratch repository with a remote]*: the driver pushes, opens the draft or the final pull request and reads CI through the project's own commands, in the order the keys set; a missing credential is found at start; with an SSH key that needs a passphrase, git fails at once and the run pauses instead of waiting.
16. **DAC-16 — Review-turn limits and sessions** *[auto: stub runners]*: a review turn that edits a source file is invalid — its stray changes are saved, only those paths restored, the review run once more, and a second invalid turn pauses the run; while a worker is in a turn, `attach` and `reply` wait for it or stop it, and never open a second process on the session. With `loginctl` stubbed, `run --bg` reports what a logout would do for each combination of lingering and `KillUserProcesses`; `stop` ends every scope of the run, including one left by an earlier turn.
17. **DAC-17 — Runner versions** *[auto: stub version commands]*: a runner started by the driver has `DISABLE_AUTOUPDATER=1`, and every turn's usage entry carries the runner's version; no version is refused.
18. **DAC-18 — Seeing inside a running turn** *[live]* *[owner]*: while a headless turn of each runtime runs, `speckit watch` shows its tool calls and results as they happen, without a second process on the session; `ps --watch` shows each run's current tool call.
19. **DAC-19 — Jumping in** *[live]* *[owner]*: on each runtime, `speckit attach` during a turn takes the session over at the end of the turn, and `attach --now` interrupts it at once; in both cases the owner works in the same session with its history, the run shows `ATTACHED` and starts no turn, and after the owner leaves the run continues headless without losing a turn. During a review turn `attach` shows the session read-only, and the round is recorded as the reviewer's alone.

---

## 9. Roadmap Summary: 2.0 & 3.0

### 2.0 — Hardened Unattended & Async Operations
Evolves the local 1.0 workstation CLI into an unattended, remote-friendly workflow runner:
- **Moved from 1.0 (2026-12-09)**: the global config file shared by both runtimes, global build slots and the LLM session cap, cost figures and cost caps, fallback runners, per-task model routing.
- **Sandboxed agent shell commands (2026-12-10)**: Claude Code's shell sandbox and Hermes's Docker terminal backend for headless turns (§7, item 4) — spiked first.
- **Two-Way Async Notifications (Hermes Gateway)**: Push structured `WAITING_HUMAN` prompts to Slack, WhatsApp, or Telegram via Hermes and accept direct replies (e.g., `"464: 1A, 2 defer"`) that persist rulings to SSOT and automatically resume the run away from the desk.
- **Draft PR Review & Approval Bridge**: Open a Draft PR before final review, post `AWAITING-OWNER` questions and review findings as PR comments, and ingest human PR comments and approvals (`**Approved-by**: <name> — pr:<id>`) directly into `spec-kit` gates.
- **Managed Local-Stack Lifecycle**: Extend named resource locks (such as `aspire-stack`) with optional `start`, `healthcheck`, and `teardown` commands so the driver boots the shared stack on demand for queued probes or Playwright runs and shuts it down once the queue drains.
- **Quota-Aware Scheduling & Automatic Failover**: Track rolling provider usage windows across concurrent runs; automatically pace, pause, or fail over to a secondary provider/model under sustained throttling.
- **Unified Telemetry & Artifact Harvesting**: Per-feature and per-project cost, duration, and defect-yield rollups, plus automated archiving of Playwright traces and mutation-test reports outside git.

### 3.0 — Multi-Feature Epic Fleet & Ephemeral Environments
Scales from 3–4 manually launched features on one workstation to autonomous multi-feature epic delivery:
- **Epic DAG Orchestrator**: Reads `specs/epics/NNN/features.md` dependency graphs and dispatches independent epic rows in parallel automatically, holding dependent rows until upstream PRs merge and triggering automatic base-branch sync plus conflict escalation when shared files collide.
- **Ephemeral / Isolated Stack Environments**: Replaces single-machine shared-port locks with isolated per-worktree containerized stacks or cloud PR preview environments, enabling true parallel E2E walks and seam probes with zero queueing.
- **Isolated runs**: a separate OS user or container per run, so a model cannot reach the user's home, logins or other repositories (§7, item 4).
- **Pooled Credential & Multi-Account Scheduling**: Rotates cleanly across multiple provider accounts or enterprise endpoints when operating larger parallel agent fleets.
- **Optional Visual Control Plane (TUI / Local Web UI)**: Unified live log viewer, visual diff inspection, and one-click `reply`, `approve`, and `attach` controls across all active runs.
- **Build-vs.-Adopt, again for the fleet only** — including a durable workflow engine (Temporal, Hatchet, Prefect) for the plumbing once runs move from developer workstations to a shared server (round 10, F105): the 1.0 driver is built here (decided 2026-12-09, Appendix B). Before building 3.0's fleet UI and DAG scheduler, evaluate running the driver inside an existing multi-agent environment, so `spec-kit` stays focused on methodology, gates and compliance.

---

## Appendix A — A Typical Feature From the User's Side (1.0)

One feature, `463-task-overview`, in `oesgpoint` (`rigor: regulated`, size M, implemented by Claude Code, reviewed by Hermes). Each step says **where the user is typing**:

- **`[bash]`** — an ordinary terminal. `speckit …` commands are the driver proposed in this document.
- **`[Claude Code]`** / **`[Hermes]`** — an interactive chat session of that runtime. The `spec-kit …` phrases are the existing skills.
- **`(no user)`** — the driver or a headless model is working; the user is doing something else.

The times are the user's attention, not wall-clock time.

### A.1 Create the workspace and specify (10–20 min)

**`[bash]`** — create the branch and the worktree; the chat opens inside it:

```text
cd ~/work/esgpoint/oesgpoint
speckit new 463-task-overview          # add --runner hermes to specify in Hermes
```

The driver creates `feat/463-task-overview` from `dev` in its own worktree and starts the session there. The main checkout stays on `dev`.

**`[Claude Code]`** — write the spec with the model, as today:

```text
spec-kit specify 463-task-overview: a page listing the user's open tasks across entities …
```

The model asks its questions, the user answers in the chat, the spec is written. For size M it is not committed yet — the spec, the plan and the tasks become one commit when the tasks are written; that is why the session is already in the worktree. If something is still unclear:

```text
spec-kit clarify 463-task-overview
```

The user leaves the session (`/exit`). Nothing is running.

### A.2 Start the run (1 min)

**`[bash]`** — from any directory of the repository:

```text
speckit run 463-task-overview --bg
```

The driver finds the feature's worktree, prints the run id and the models it will use for each role, then returns the prompt. To plan in a chat first, use this instead:

```text
speckit run 463-task-overview --plan interactive
```

That opens **`[Claude Code]`** in the worktree with the plan skill loaded; when the user exits the session, the run continues in the background.

### A.3 Watch, or do not (0 min)

**`[bash]`** — optional, in a spare terminal:

```text
speckit ps --watch
speckit logs 463-task-overview -f
```

**`(no user)`** — the driver starts Claude Code headless for the plan and the tasks, then for each implementation phase; between turns it runs the project checks itself.

### A.4 A decision is needed (1–2 min)

A desktop notification arrives: *"463-task-overview is waiting: 1 question"*.

**`[bash]`**:

```text
speckit reply 463-task-overview
```

The driver shows what the model wrote into `decisions.md`:

```text
Q1  The task list needs a new column on v2.Tasks, or a view over the existing tables?
    A  view over existing tables (Recommended) — no migration, slower for > 10k rows
    B  new column + migration — faster, needs a deploy step
>
```

The user types the answer in their own words:

```text
> A — a view; we stay under 2k tasks per client
```

The driver writes those words, the user's name and the time into `decisions.md`, and restarts the model. The user is back at the prompt.

### A.5 The demo (5–15 min, or 0 with `demo_walk: e2e`)

A notification arrives: *"463-task-overview is waiting: [DEMO] T014"*.

**`[bash]`**:

```text
speckit attach 463-task-overview
```

This opens the run's own session, in its worktree — **`[Claude Code]`**:

```text
(the model has started the app and lists what to walk through)
> the filter by entity works; the empty state says "No data" — it should say "No open tasks"
```

The model fixes the wording, the user confirms, then leaves the session (`/exit`).

The run continues by itself when the user leaves the session (`attach --keep-paused` would keep it stopped). With `demo_walk: e2e` this whole step is **`(no user)`**: Playwright walks the slice and the result goes into the evidence.

### A.6 Review and fixes (0 min, unless a blocker survives)

**`(no user)`** — the driver syncs with the base branch (a merge), runs the checks and the diff scan, then starts **Hermes** headless for the final review. Blocking findings go back to Claude Code as one fix batch; Hermes reviews the delta. Findings that do not block are offered as deferred.

Only if a CRITICAL or HIGH finding is still open after the last allowed round does a notification arrive, answered like A.4:

```text
speckit reply 463-task-overview
```

### A.7 CI and the close approval (2–5 min)

**`(no user)`** — the driver follows the project's settings. In oesgpoint (`review_run: local`, `always_push: true`, `ci_before_pr: required`) it runs the merge checklist locally, pushes the branch, then queues the BuildValidations on the branch (`ci_jobs`) and waits for them with `ci_status` — they must pass **before** the pull request is opened. A project with `review_run: pr` would instead open a **draft** pull request first and read its checks; with `always_push: false` the driver would pause here and ask before pushing. It records the acceptance round and checks the close gate.

A notification arrives: *"463-task-overview is waiting: close approval"*.

**`[bash]`**:

```text
speckit reply 463-task-overview
```

```text
Close approval — 463-task-overview (gate: passed, ci:1241, review round 2 READY)
  1  ADR 0031 "Task overview reads a view, not a table"      write / skip
  2  Patch docs/architecture/system.md §4 (new data flow)     apply / skip
  3  2 deferred findings → follow-up rows in the epic         accept / change
  4  The pull request to dev is opened when the close is committed (invariant 6) — keep it a draft?   yes / no
>
```

```text
> 1 write, 2 apply, 3 accept, 4 yes — approved, Krzysztof
```

Under `regulated` the driver shows what it understood and asks once before recording it:

```text
Recording: 1 write ADR 0031 · 2 apply the system.md patch · 3 accept 2 follow-up rows · 4 open the pull request — approved by Krzysztof Marecki, 2026-12-09 14:32.  Correct? [Y/n]
```

Then, in this order: the model writes the ADR and applies the patch; `close.md` and `change-record.md` are finalised with them; one documents-only commit; the driver opens the pull request (with `review_run: pr`, it marks the draft ready).

### A.8 Merge and clean up (1 min)

The user reviews and merges the pull request in Azure DevOps or GitHub, as today. Then **`[bash]`**:

```text
speckit clean 463-task-overview
```

The worktree is removed and the run record archived.

### A.9 When something goes wrong

All **`[bash]`**:

```text
speckit ps                                   # a dead worker shows as CRASHED (resumable)
speckit logs 463-task-overview               # what the last turn did
speckit run 463-task-overview --resume --bg  # continue from the last finished stage
speckit stop 463-task-overview               # stop a run, keep it resumable
```

To look at the work or take over by hand, **`[bash]`**:

```text
speckit attach 463-task-overview             # opens [Claude Code] / [Hermes] in the worktree
```

Inside that session every existing skill works as today (`spec-kit status 463-task-overview`, `spec-kit review 463-task-overview`, …); the driver picks up whatever state the files are in on the next `--resume`.

### A.10 Summary of the user's time

| Step | Where | User's attention |
|---|---|---|
| Create the workspace, specify (+ clarify) | `[bash]` → `[Claude Code]` or `[Hermes]` | 10–20 min |
| Start the run | `[bash]` | 1 min |
| Plan, tasks, implementation | `(no user)` | 0 — or one `reply` per hard decision |
| Demo | `[bash]` → `[Claude Code]` → `[bash]` | 5–15 min; 0 with `demo_walk: e2e` |
| Review and fixes | `(no user)` | 0 — unless a blocker survives the round cap |
| Close approval | `[bash]` | 2–5 min |
| Merge, clean | tracker + `[bash]` | 1 min |

---

## Appendix B — Comparison With Existing Orchestrators (2026-12-09)

From the projects' READMEs; neither was installed or run.

| 1.0 component | Stably Orca (desktop app) | VirtusLab Orca (CLI, scripted flows) |
|---|---|---|
| Parallel runs in git worktrees | Yes | A feature branch per run |
| Run list, logs, attach to a live session | Yes | Partly (CLI output) |
| Notifications and replies away from the desk | Yes — mobile app; Slack, Linear and GitHub bots | No |
| Hermes as a runner | "Any CLI agent" — not tested | Not listed (Claude, Codex, OpenCode, Pi, Gemini) |
| Deterministic plan → implement → review → fix → PR | A coordinator agent runs workers | Yes — its purpose |
| Model per role | Per agent | Yes, in a settings file |
| Resume from the last commit | Not stated | Yes — each stage commits and is skipped on resume |

**What neither has**: a fail-closed close gate; the evidence trail (change record, RED-run proof, frozen acceptance tests, the owner's words with name and time); rigor profiles by size; review separation checked by a gate; living documents kept by each close; named locks for a shared local stack (not seen in either README).

**Why not adopt**: VirtusLab Orca's flows are Scala scripts, it does not list Hermes, and it auto-approves every agent tool call — against the regulated profile. Stably Orca is a fast-moving desktop product; the stage logic would live in a coordinator agent's prompt. Both are before version 1.0. The unstable upstream that cannot be avoided — the headless flags and output of the Claude Code and Hermes CLIs — is the same on every path; an own driver keeps it in two small adapter files.

**Taken from them as ideas**: stages that commit and are skipped on resume (VirtusLab); attach to a live session and reply from a notification (Stably).

Sources: <https://github.com/stablyai/orca> · <https://github.com/VirtusLab/orca>

---

## Appendix C — Spike Results

The write-ups are in `spikes/`; the plan and status of every spike are in `spikes.md`.

| Spike | Question | Result | Sections changed |
|---|---|---|---|
| [SP-001](spikes/SP-001-mcp-server-in-a-worktree.md) | when a runtime runs in a feature's worktree, does the spec-kit MCP server read that worktree's `specs/` and git state? Both runtimes register the serv… | confirmed | §3 Step 1 (launch rule), Appendix C |
| [SP-002](spikes/SP-002-hermes-guard.md) | does a per-repository Hermes plugin load, does its `pre_tool_call` hook fire in a headless run, and can it refuse a read, a shell command and a write? | confirmed | §3 Step 1 (TERMINAL_CWD), §7 item 2 (adapters, Hermes caveat) |
| [SP-003](spikes/SP-003-headless-turn-needs-a-human.md) | when a headless turn meets an action that needs approval, or a decision only the owner may make, does it refuse, hang, ask in the chat, decide by itse… | confirmed | §3 Step 1 (how each runner is started), §5.2, §5.3 |
| [SP-004](spikes/SP-004-session-hand-over.md) | Can one session be started headless, resumed headless, opened interactively and returned to headless, on both runtimes? | partial — Claude Code confirmed; the Hermes half is SP-010 | §3 Step 3 |
| [SP-005](spikes/SP-005-usage-figures.md) | Does each runner state the model and the tokens, headless and for an interactive session? | confirmed | §3 Step 2 |
| [SP-006](spikes/SP-006-guard-marker-and-limits.md) | Does the turn marker reach the guard under Claude Code's hook, and how far can the guard recognise a hidden read? | partial — marker and direct reads confirmed; tree walks and scripts pass | §7 item 2, DAC-08 |
| [SP-007](spikes/SP-007-worker-mechanics.md) | Does stopping a detached worker stop the runner's children; is a lock released on a kill; does a notification work detached? | confirmed | § Hazard 1, § Hazard 4, §3 Step 2 |
| [SP-008](spikes/SP-008-hook-path-across-worktrees.md) | Does a relative `core.hooksPath` resolve to each worktree's own copy of the hook? | confirmed | §7 item 2 |
| [SP-010](spikes/SP-010-hermes-session-hand-over.md) | The Hermes half of SP-004: is a session continued, not forked, across headless and interactive resumes? | confirmed | §3 Step 3 |
| [SP-011](spikes/SP-011-hermes-search-and-ignore-files.md) | Does Hermes's built-in search skip a path in `.ignore` or `.gitignore`? | refuted | §7 item 2, DAC-08 |
| [SP-014](spikes/SP-014-yield-reliability.md) | Over many headless turns, does a model write a `question` for an open owner decision instead of deciding it? | confirmed (25 of 25) | § Risks the Epic Inherits |
| [SP-015](spikes/SP-015-systemd-scope.md) | Does a user systemd scope hold and end every descendant and free its locks; what does a logout do? | confirmed | § Hazard 4 |
| [SP-016](spikes/SP-016-logout-and-hermes-in-a-scope.md) | Hermes inside a scope; a logout without lingering | partial — Hermes confirmed; the logout is an owner step | — |
| [SP-017](spikes/SP-017-live-view.md) | Can a running headless turn be watched live, read-only, on both runtimes? | confirmed | §3 Step 4, SC-20, DAC-18 |
| [SP-018](spikes/SP-018-jump-in-mid-turn.md) | Can a headless turn be interrupted mid-tool-call and the session taken over? | confirmed | §3 Step 3, §4.2, SC-20, DAC-19 |
| [SP-019](spikes/SP-019-claude-deny-beside-free-shell.md) | With the shell allowed freely, does headless Claude Code refuse a single denied command, in which spellings? | confirmed — plain spellings refused, wrapped ones pass; a push URL override in the environment stops them | §7 items 1 and 3, SC-15, § Risks |
| [SP-020](spikes/SP-020-hermes-resume-provider-model.md) | Does a Hermes resume use the provider and model on its command line? | confirmed — and a resume without them sends the default model | §3 Step 1, §2.4 (the id of a resumed Hermes session) |
