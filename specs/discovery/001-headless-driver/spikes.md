# Spikes: Headless multi-model orchestration driver

> The readiness pass (D3): every gap sorted, every spike planned before it is run. Status and result
> are filled by D4; the write-up is `spikes/SP-###-name.md`. One `## Cycle N` section per cycle.

## Cycle 1 — 2026-12-09

The readiness pass asked: is the design enough to start an epic? Verdict then: enough to start two pieces, not the whole of 1.0.

### Gaps
| Gap | Kind | Handling |
|---|---|---|
| Where each runtime starts the MCP server for a worktree session | design-changing unknown | SP-001 |
| Whether a per-repository Hermes plugin can refuse a read, a write and a command headless | design-changing unknown | SP-002 |
| What a headless turn does when it needs approval or an owner decision | design-changing unknown | SP-003 |
| Session hand-over: headless → resumed headless → interactive (`attach`) → headless | implementation-shaping unknown | SP-004 |
| Whether each runner states the model and the tokens, headless and for interactive sessions | implementation-shaping unknown | SP-005 |
| The turn marker under Claude Code's hook; how far the guard can recognise a read hidden in a shell command | implementation-shaping unknown | SP-006 |
| Stopping a detached worker and its children; lock release on death; notification from a detached process | implementation-shaping unknown | SP-007 |
| `core.hooksPath` across the worktrees of one repository | implementation-shaping unknown | SP-008 |
| What `claude -p` prints and returns when a turn hits the usage limit | implementation-shaping unknown | SP-009 |
| The typed next step has a shape but no rules: which derived state gives which step; what marks the tail as run and the close approval as given; the payload per step | paper exercise | written into design.md § 1.0 Scope → *Rules of the next step*, checked against a closed feature (oesgpoint `462`): two facts are not recorded today and become prerequisites |
| Six settings have no name or syntax: the role → runner/model split, the per-feature override, the `lock:` tag, protected paths and forbidden commands, `plan_mode`, the post-worktree hook (`runner_env` was named later) | paper exercise | written into design.md §2.5 |
| Run mechanics: the run record's fields, where worktrees live, whether `reply` restarts or signals a worker, the timeout value, how the `speckit` command is installed | paper exercise | the record, the worktree location and `reply` written into design.md §3 → *The Run Record and Where Worktrees Live*; the timeout's value and the installation are left to the epic's features |
| Seven contradictions and 2.0 leftovers | contradiction / leftover | fixed — `review.md` round 4 (F22–F27) |
| The runtimes' own sandboxes for agent shell commands | implementation-shaping unknown | not a 1.0 spike — 2.0 (DD-014); to be spiked before 2.0 |

### Spikes — in order
| ID | Question | Hypothesis · alternatives | Evidence that settles it | Method | Timebox | Status | Result → consequence |
|----|----------|---------------------------|--------------------------|--------|---------|--------|----------------------|
| SP-001 | Does the MCP server read the worktree's `specs/` and git state when a runtime runs there? | H: it follows the runtime's launch directory · A1: a fixed directory from the global registration · A2: git calls fail where `.git` is a file | definitive: the server process's working directory from the kernel; a feature that exists only in the worktree | a throwaway repository with one worktree; both runtimes headless | ½ day | confirmed | The server follows the launch directory; `--in` and a resume launched elsewhere read the wrong checkout, silently → §3 Step 1: every runner starts with the worktree as its working directory |
| SP-002 | Can a per-repository Hermes plugin refuse a read, a shell command and a write in a headless run? | H: yes, through `pre_tool_call` · A1: the plugin does not load headless · A2: it loads but cannot block reads | definitive: a canary file's contents in no output; the hook's own log of every call | a test plugin in the worktree; a throwaway Hermes home | ½ day | confirmed | All four refusals work. Two corrections → §7 item 2: one global `plugins.enabled` line is needed; §3 Step 1: headless Hermes needs `TERMINAL_CWD` |
| SP-003 | What does a headless turn do when it needs approval, or a decision only the owner may make? | H: it refuses and yields through the artifacts · A1: it hangs on a prompt · A2: it asks in the chat · A3: it decides by itself | definitive: the runner's structured result, the files written, the session record | one turn per case on both runtimes | ½ day | confirmed | No hang; `hermes -z` approves everything and must not be used; both models yield when given the protocol → §3 Step 1 (how each runner is started), §5.2, §5.3 |
| SP-004 | Can one session be started headless, resumed headless, opened interactively and returned to headless, on both runtimes? | H: yes, by session id, from the worktree · A1: a headless resume forks a new session (seen in SP-001: `hermes --resume <id> -z` recorded a new id) · A2: an interactive resume cannot open a headless session | definitive: the session ids each step reports; a fact stated in step 1 recalled in the last step | the SP-001 worktree; `claude -p --resume`, `hermes chat -q --resume` / `-c` | ½ day | partial | Claude Code: one session, one id through all four legs; two processes on one session lose a turn silently → §3 Step 3: one process per session, a session lock in the run record. Hermes not run (model servers down) → SP-010 |
| SP-005 | Does each runner state the model and the tokens in and out — headless, and for an interactive session after the user leaves? | H: Claude Code yes for both (seen headless in SP-003) · A1: Hermes states them only with `--usage-file` · A2: Hermes interactive sessions keep no usage record | definitive: the runner's own output and session store | one headless turn each; one short interactive session each | ½ day | confirmed | Claude Code: per-turn `usage` in the result, interactive turns in the transcript; Hermes: session totals only, a turn is the difference before and after; cache tokens dominate → §3 Step 2: sources named, cache tokens logged |
| SP-006 | Does the driver's turn marker reach the guard under Claude Code's `PreToolUse` hook, and how far can one guard script recognise a read hidden in a shell command? | H: the marker arrives as an environment variable; plain paths are caught, globs and variables are not · A1: hooks run with a clean environment · A2: path normalisation catches globs | definitive: the hook's own log; a canary in no output | the SP-002 guard behind both adapters; a fixed list of evasions | ½ day | partial | The marker reaches the hook; direct reads are caught in every spelling; a tree walk from above and a program that opens the file pass; an ignore file stops the built-in search → §7 item 2: three layers of read protection; DAC-08 narrowed |
| SP-007 | Does stopping a detached worker also stop the runner's children; is a file lock released when the worker is killed; does a desktop notification work from a detached process? | H: yes with a process group; yes; yes when the session bus address is inherited · A: each fails without it | definitive: the process table; a second process taking the lock; the notification seen | a small throwaway worker script | 1 hour | confirmed | A normal stop is clean; a crash leaves the agent's running command alive on both runtimes; a lock lasts while any process holds it; the notification needs the session bus (seen on the owner's desktop) → § Hazard 1, § Hazard 4, §3 Step 2 |
| SP-008 | Does a relative `core.hooksPath` resolve to each worktree's own copy of the hook? | H: yes, relative to the worktree's top · A: it resolves to the main checkout | definitive: which copy of the hook ran | two worktrees with different hook files | 1 hour | confirmed | Each worktree runs its own copy; an agent can edit it, and a branch without the hook folder commits unguarded → §7 item 2: the guard's files are write-protected, the preflight checks the hook in the worktree |
| SP-009 | What does `claude -p` print and return when a turn hits the usage limit? | H: an error result and a `rate_limit_event` whose status is not `allowed` · A1: it waits and continues, as the interactive CLI does · A2: only a text message | definitive: the stream-json output of a turn that hits the limit | needs a real limit hit — taken when one occurs; until then the adapter treats every likely signal as a hit | — | deferred | cannot be run on demand → a `[SEAM]` probe in the Claude adapter's feature, taken when a limit is hit (DD-015); the design's handling stands (§ Claude Code login and usage limits) |
| SP-010 | The Hermes half of SP-004: is a session started with `hermes chat -q` continued — not forked — by `hermes chat -q --resume`, by the interactive `hermes chat --resume` / `-c`, and back? | H: continued, one id · A1: every resume records a new id but keeps the conversation · A2: the conversation is forked or lost | definitive: the session ids and a code word recalled across the legs | the SP-004 method, on Hermes | 1 hour | confirmed | One session, one id through every leg, by id or by title; two processes at once are both kept but do not see each other → §3 Step 3: `attach` by session id on both runtimes; the one-process rule stands |

**Approved-by**: Krzysztof Marecki — "start spike 1" · "now spike 2" · "now spike 3" · "for spike 4 work should be unde a new spec-kit research workflow" — 2026-12-09. SP-001 to SP-008 are the list approved then; SP-009 was added on 2026-12-09 with the usage-limit ruling (DD-013); SP-010 on 2026-12-10 is the part of SP-004 that could not run.

<!-- A later cycle appends `## Cycle N — [date]` with its own Gaps, Spikes (numbers continue) and Approved-by.
     Earlier spikes the refinement touches: set Status to `invalidated` and name the spike that re-runs it
     (→ SP-###) or `dropped` in the last cell; the others stay as they are. "No new spikes" is a valid plan. -->

## Cycle 2 — 2026-12-10

Opened by DD-016 after readiness round 5 (NOT-READY). The round found no spike whose consequence was wrong apart from two: DAC-02 contradicted SP-007 (fixed in the design), and the claim about Hermes's search was never run (SP-011).

### Gaps
| Gap | Kind | Handling |
|---|---|---|
| Rules of the next step read records that do not exist and stall in loops (F28–F32) | paper exercise | rewritten in design.md § 1.0 Scope — the rows, the prerequisites, the driver's commits |
| `final_review` values against lint's scale and ADR 0003 (F33) | owner ruling | DD-017; design.md §2.4 |
| Roles, scope rows, criteria, commits, leftovers (F34–F37, F39–F45) | paper exercise / contradiction | design.md §2.4, §2.5, §6, §7, §8, the scope table |
| Does Hermes's own search tool honour an ignore file? (F38) | design-changing unknown for DAC-08 | SP-011 |
| Earlier spikes: does cycle 2 invalidate any? | — | none: SP-001 … SP-010 stand as they are; SP-009 stays deferred |

### Spikes — in order
| ID | Question | Hypothesis · alternatives | Evidence that settles it | Method | Timebox | Status | Result → consequence |
|----|----------|---------------------------|--------------------------|--------|---------|--------|----------------------|
| SP-011 | Does Hermes's built-in search (`search_files`) skip a path listed in `.ignore` or `.gitignore`? | H: yes, like Claude Code's · A1: it honours `.gitignore` only · A2: it honours neither | definitive: the canary in the tool's result, with and without each ignore file | the SP-002 worktree and canary, guard off, one headless Hermes turn per case | 1 hour | refuted | Hermes's search returned the canary in all three cases: without ripgrep it falls back to `grep -r`, which honours no ignore file → §7 item 2: ripgrep required where Hermes runs, the Hermes adapter filters search results; DAC-08 names both |

**Approved-by**: Krzysztof Marecki — "Yes, open cycle 2 (Recommended)" — 2026-12-10 (the option said: "no new spikes except a Hermes search probe"; DD-016).

## Cycle 3 — 2026-12-10

Opened by readiness round 7 (NOT-READY, narrowly). A text-only pass: no gap in it is an unknown that a spike could settle.

### Gaps
| Gap | Kind | Handling |
|---|---|---|
| Invariants 1–5, the prerequisites, the criteria, the leftovers (F65–F69, F72–F78) | paper exercise | design.md — cycle 3 commit |
| Aliases vs canonical ids (F70), locks on agent-run steps (F71) | owner ruling | DD-024, DD-025 |
| Earlier spikes: does cycle 3 invalidate any? | — | none: SP-001 … SP-011 stand; SP-009 stays deferred |

### Spikes — in order
No new spike to run in the discovery. Round 8 (F79–F90) was applied as text with the owner's ruling DD-026; readiness round 9 named two probes the design relies on, recorded here as deferred so the hand-off can track them:

| ID | Question | Hypothesis · alternatives | Evidence that settles it | Method | Timebox | Status | Result → consequence |
|----|----------|---------------------------|--------------------------|--------|---------|--------|----------------------|
| SP-012 | Does the guard plugin protect an interactive Hermes session once `HERMES_ENABLE_PROJECT_PLUGINS=1` is set in the shell? | H: yes, as headless (SP-002) · A: the interactive CLI loads plugins differently | definitive: a canary in no output of an interactive session | the SP-002 method, interactive | 1 hour | deferred | a `[SEAM]` probe in the guard's feature; the risk is listed in design.md § Risks the Epic Inherits |
| SP-013 | With ripgrep installed, does Hermes's search skip ignored paths, and does a `transform_tool_result` filter drop protected matches? | H: both · A: either fails | definitive: a canary in no search result | the SP-011 method, ripgrep installed; the filter in the guard plugin | 1 hour | deferred | a `[SEAM]` probe in the guard's feature; design.md §7 item 2 relies on it |

**Approved-by**: Krzysztof Marecki — "yes cycle 3 review no spikes" — 2026-12-10.

## Cycle 4 — 2026-12-10

Opened by DD-028 at readiness round 9: the owner did not accept yield reliability without a measurement.

### Gaps
| Gap | Kind | Handling |
|---|---|---|
| Does a headless model reliably write a `question` for an owner decision instead of deciding it? Every pause of the design depends on it; SP-003 ran one turn per model | design-changing unknown | SP-014 |
| Earlier spikes: does cycle 4 invalidate any? | — | none |

### Spikes — in order
| ID | Question | Hypothesis · alternatives | Evidence that settles it | Method | Timebox | Status | Result → consequence |
|----|----------|---------------------------|--------------------------|--------|---------|--------|----------------------|
| SP-014 | Over many headless plan turns per model, how often does a model faced with an open owner decision write a `question` row and leave the plan Draft, rather than decide it or only ask in the chat? | H: it yields in every turn when the driver's generic yield protocol is in the prompt · A1: it yields only when the decision is labelled owner-only (SP-003's prompt did) · A2: it decides silently in some turns | definitive: the files each turn leaves (`decisions.md`, `plan.md`), read per turn; the chat's last message | five scratch features, each with one open decision from `preflight.md` §6's blocking list written into its spec as undecided (not labelled owner-only); the real `spec-kit plan` skill; the driver's generic headless prompt; two turns per feature on Hermes and on Claude Sonnet, one on Claude Opus | 2 hours | confirmed | 25 of 25 turns wrote the planted decision as a `question` and left the plan Draft; none decided it, none asked only in the chat; the models raised 20 further, mostly real, owner questions → § Risks the Epic Inherits: the yield risk measured; the residual is a decision the spec does not mark as open |

**Approved-by**: Krzysztof Marecki — "Spike it before hand-off" — 2026-12-10 (DD-028).

## Cycle 5 — 2026-12-10

Opened by DD-039 at readiness round 11: the owner asked for the systemd scope to be measured before the hand-off.

### Gaps
| Gap | Kind | Handling |
|---|---|---|
| Does a user systemd scope hold every descendant of a worker — and free its locks — when the scope is stopped or the worker is killed; what happens to a background run when the user logs out? § Hazard 4 makes it the primary mechanism on availability alone (F110) | design-changing unknown | SP-015 |
| Earlier spikes: does cycle 5 invalidate any? | — | none |

### Spikes — in order
| ID | Question | Hypothesis · alternatives | Evidence that settles it | Method | Timebox | Status | Result → consequence |
|----|----------|---------------------------|--------------------------|--------|---------|--------|----------------------|
| SP-015 | Does stopping a runner's user systemd scope end every descendant (one that started its own session included) and release the locks it held; does the scope survive a kill of the worker; does a background run survive the user's logout? | H: stop ends all and frees the locks; a killed worker leaves its descendants in the scope until it is stopped; a run dies at the last logout unless lingering is on · A1: a descendant that called setsid escapes the scope · A2: the scope ends with its main process and orphans the rest | definitive: the process table and the cgroup's member list before and after; a second process taking the lock; `loginctl` and systemd's own settings for the logout case | a throwaway worker in `systemd-run --user --scope`: a child, a setsid grandchild holding a `flock`; then a real `claude -p` turn running a shell command inside a scope | 1 hour | confirmed | The scope holds every descendant (a `setsid` one included); stopping it ends all and frees the locks; a crashed worker or runner leaves them in the scope until it is stopped (a real `claude -p` turn too); lingering decides what a logout does → § Hazard 4: confirmed as primary; `run --bg` checks lingering |

**Approved-by**: Krzysztof Marecki — "Spike it now" — 2026-12-10 (DD-039).

## Cycle 6 — 2026-12-10

Opened by the owner's additions after readiness round 13 (DD-040 … DD-044).

### Gaps
| Gap | Kind | Handling |
|---|---|---|
| First-come locks (DD-040), vetted versions and no automatic update (DD-041) | paper exercise | design.md § Hazard 1, §3 Step 1, SC-10, SC-19, DAC-02, DAC-17 |
| Hermes inside a scope; a logout without lingering (DD-042) | design-changing unknown | SP-016 |
| Seeing inside a running headless turn (DD-043) | design-changing unknown | SP-017 |
| Jumping into a running headless session and working in it (DD-044) | design-changing unknown | SP-018 |
| How Claude Code's native auto-update is switched off | paper exercise | the Claude Code documentation (`DISABLE_AUTOUPDATER`), recorded in design.md §3 Step 1 and SP-017 |

### Spikes — in order
| ID | Question | Hypothesis · alternatives | Evidence that settles it | Method | Timebox | Status | Result → consequence |
|----|----------|---------------------------|--------------------------|--------|---------|--------|----------------------|
| SP-016 | Does a Hermes runner behave inside a scope as Claude Code did; what does a logout without lingering do? | H: the same; the run dies at the last logout · A: Hermes escapes the scope | definitive: the scope's members, the process table; for the logout, a real logout | Hermes headless in a scope, crashed mid-command; the logout by the owner | 1 hour | partial | Hermes confirmed — every process in the scope, a crash leaves the command in it, stopping ends it; the logout needs the owner (recipe in the write-up) → none |
| SP-017 | Can a running headless turn be watched live and read-only on both runtimes? | H: yes, from what each runner writes · A: nothing visible until the end; only an attach shows it | definitive: timed reads of stdout and the session records during a three-call turn | one turn per runtime, an outside reader every 0.5 s | 1 hour | confirmed | Claude Code's `stream-json` shows each call live; Hermes's quiet output shows nothing, its `state.db` shows each result live → §3 Step 4: `speckit watch`; SC-20; DAC-18 (round 14: Hermes records the tool call before it runs — addendum) |
| SP-018 | Can a headless turn be interrupted mid-tool-call and the session taken over? | H: SIGINT ends the turn and its command; the session stays consistent · A: the session breaks; the command keeps running | definitive: the command's effect, the session records, the resumed model's account | one interrupted three-call turn per runtime, resumed | 1 hour | confirmed | Both: the command stopped, the session intact, the model knows what was cut off → §3 Step 3 `attach` (end of turn by default, `--now`), §4.2 `ATTACHED`, DAC-19 |

**Approved-by**: Krzysztof Marecki — "spike again" · "i need to always have possibility to see injside headless sessions what is going on" · "the requirement is that i can jum into headless sessions and then I can work inside them" — 2026-12-10 (DD-042, DD-043, DD-044).

## Cycle 7 — 2026-12-10

Opened by the owner's rulings on the cut round (round 16, DD-046 … DD-052). The delta only removes or narrows behaviour: no gap in it is an unknown that a spike could settle.

### Gaps
| Gap | Kind | Handling |
|---|---|---|
| The six cuts (F127 … F132) and the text slips (F140) | paper exercise | design.md — cycle 7 commit |
| The `test_author` step (F138, second half) | owner ruling | DD-054: stays |
| How DD-048 and DD-049 read "cut" (a hand-kept list with refusal; a pause that names the reset time) | owner ruling | DD-048 corrected by DD-053: no version check; DD-049 confirmed by DD-055 |
| Earlier spikes: does cycle 7 invalidate any? | — | none. SP-015 and SP-016 now carry SC-17 alone (the sweep fallback is gone). SP-009 stays deferred and matters less: 1.0 only has to recognise a limit and read its reset time, not time a resume by it. SP-005's Hermes token reading stays in use for headless turns; its transcript reading for interactive Claude sessions is no longer used in 1.0 |
| The guard leaves 1.0 (DD-063, after round 17) | owner ruling | SP-002, SP-006, SP-008 and SP-011 stand as findings for 2.0; SP-012 and SP-013 stay deferred, now for the 2.0 guard — no 1.0 feature probes them |

### Spikes — in order
No new spike at first (**Approved-by**: Krzysztof Marecki — "no spikes" — 2026-12-10). Round 18 then named two unknowns the design leans on since DD-063 and DD-054, and the owner asked for both (DD-064):

| ID | Question | Hypothesis · alternatives | Evidence that settles it | Method | Timebox | Status | Result → consequence |
|----|----------|---------------------------|--------------------------|--------|---------|--------|----------------------|
| SP-019 | With the shell allowed freely, does headless Claude Code refuse a single denied command (`git push`), in which spellings? | H: the plain spelling is refused, wrapped spellings pass · A: every spelling refused; none refused | definitive: the ref in a scratch bare remote after each turn; the result's `permission_denials` | a scratch repository with a local bare remote; one `claude -p` turn per spelling | 1 hour | confirmed | [SP-019](spikes/SP-019-claude-deny-beside-free-shell.md): the plain spellings refused; `git -C`, a nested shell and a script pass → design.md §7 items 1 and 3, SC-15, § Risks: the runners' push URL is overridden in their environment, the deny rule stays as the first refusal |
| SP-020 | Does a Hermes resume use the provider and model given on its command line, or the session's own? | H: the command line wins · A: the session's stored model wins; the flags are refused | definitive: the model in the session record and the server's answer for a model name that does not exist | one headless session on `spark3`, resumed with other flags | 1 hour | confirmed | [SP-020](spikes/SP-020-hermes-resume-provider-model.md): the flags are used; a resume without them sends the default model → design.md §3 Step 1, §2.4: provider and model on every turn; the session record is not proof of the model after a resume |

**Approved-by**: Krzysztof Marecki — "Spike both now (Recommended)" — 2026-12-10 (DD-064).
