# Spikes: Headless multi-model orchestration driver

> The readiness pass (D3): every gap sorted, every spike planned before it is run. Status and result
> are filled by D4; the write-up is `spikes/SP-###-name.md`. One `## Cycle N` section per cycle.

## Cycle 1 — 2026-12-09

The readiness pass asked: is the design enough to start an epic? Verdict then: enough to start two pieces, not the whole of V1.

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
| The typed next step has a shape but no rules: which derived state gives which step; what marks the tail as run and the close approval as given; the payload per step | paper exercise | **open** — to be written into design.md § V1 Scope, walked against one closed feature |
| Six settings have no name or syntax: the role → runner/model split, the per-feature override, the `lock:` tag, protected paths and forbidden commands, `plan_mode`, the post-worktree hook (`runner_env` was named later) | paper exercise | **open** — to be written into design.md §2 |
| Run mechanics: the run record's fields, where worktrees live, whether `reply` restarts or signals a worker, the timeout value, how the `speckit` command is installed | paper exercise | **open** — the first two into design.md §3; the rest belongs to the epic's features |
| Seven contradictions and V2 leftovers | contradiction / leftover | fixed — `review.md` round 4 (F22–F27) |
| The runtimes' own sandboxes for agent shell commands | implementation-shaping unknown | not a V1 spike — V2 (DD-014); to be spiked before V2 |

### Spikes — in order
| ID | Question | Hypothesis · alternatives | Evidence that settles it | Method | Timebox | Status | Result → consequence |
|----|----------|---------------------------|--------------------------|--------|---------|--------|----------------------|
| SP-001 | Does the MCP server read the worktree's `specs/` and git state when a runtime runs there? | H: it follows the runtime's launch directory · A1: a fixed directory from the global registration · A2: git calls fail where `.git` is a file | definitive: the server process's working directory from the kernel; a feature that exists only in the worktree | a throwaway repository with one worktree; both runtimes headless | ½ day | confirmed | The server follows the launch directory; `--in` and a resume launched elsewhere read the wrong checkout, silently → §3 Step 1: every runner starts with the worktree as its working directory |
| SP-002 | Can a per-repository Hermes plugin refuse a read, a shell command and a write in a headless run? | H: yes, through `pre_tool_call` · A1: the plugin does not load headless · A2: it loads but cannot block reads | definitive: a canary file's contents in no output; the hook's own log of every call | a test plugin in the worktree; a throwaway Hermes home | ½ day | confirmed | All four refusals work. Two corrections → §7 item 2: one global `plugins.enabled` line is needed; §3 Step 1: headless Hermes needs `TERMINAL_CWD` |
| SP-003 | What does a headless turn do when it needs approval, or a decision only the owner may make? | H: it refuses and yields through the artifacts · A1: it hangs on a prompt · A2: it asks in the chat · A3: it decides by itself | definitive: the runner's structured result, the files written, the session record | one turn per case on both runtimes | ½ day | confirmed | No hang; `hermes -z` approves everything and must not be used; both models yield when given the protocol → §3 Step 1 (how each runner is started), §5.2, §5.3 |
| SP-004 | Can one session be started headless, resumed headless, opened interactively and returned to headless, on both runtimes? | H: yes, by session id, from the worktree · A1: a headless resume forks a new session (seen in SP-001: `hermes --resume <id> -z` recorded a new id) · A2: an interactive resume cannot open a headless session | definitive: the session ids each step reports; a fact stated in step 1 recalled in the last step | the SP-001 worktree; `claude -p --resume`, `hermes chat -q --resume` / `-c` | ½ day | partial | Claude Code: one session, one id through all four legs; two processes on one session lose a turn silently → §3 Step 3: one process per session, a session lock in the run record. Hermes not run (model servers down) → SP-010 |
| SP-005 | Does each runner state the model and the tokens in and out — headless, and for an interactive session after the user leaves? | H: Claude Code yes for both (seen headless in SP-003) · A1: Hermes states them only with `--usage-file` · A2: Hermes interactive sessions keep no usage record | definitive: the runner's own output and session store | one headless turn each; one short interactive session each | ½ day | confirmed | Claude Code: per-turn `usage` in the result, interactive turns in the transcript; Hermes: session totals only, a turn is the difference before and after; cache tokens dominate → §3 Step 2: sources named, cache tokens logged |
| SP-006 | Does the driver's turn marker reach the guard under Claude Code's `PreToolUse` hook, and how far can one guard script recognise a read hidden in a shell command? | H: the marker arrives as an environment variable; plain paths are caught, globs and variables are not · A1: hooks run with a clean environment · A2: path normalisation catches globs | definitive: the hook's own log; a canary in no output | the SP-002 guard behind both adapters; a fixed list of evasions | ½ day | planned | |
| SP-007 | Does stopping a detached worker also stop the runner's children; is a file lock released when the worker is killed; does a desktop notification work from a detached process? | H: yes with a process group; yes; yes when the session bus address is inherited · A: each fails without it | definitive: the process table; a second process taking the lock; the notification seen | a small throwaway worker script | 1 hour | planned | |
| SP-008 | Does a relative `core.hooksPath` resolve to each worktree's own copy of the hook? | H: yes, relative to the worktree's top · A: it resolves to the main checkout | definitive: which copy of the hook ran | two worktrees with different hook files | 1 hour | planned | |
| SP-009 | What does `claude -p` print and return when a turn hits the usage limit? | H: an error result and a `rate_limit_event` whose status is not `allowed` · A1: it waits and continues, as the interactive CLI does · A2: only a text message | definitive: the stream-json output of a turn that hits the limit | needs a real limit hit — taken when one occurs; until then the adapter treats every likely signal as a hit | — | planned | |
| SP-010 | The Hermes half of SP-004: is a session started with `hermes chat -q` continued — not forked — by `hermes chat -q --resume`, by the interactive `hermes chat --resume` / `-c`, and back? | H: continued, one id · A1: every resume records a new id but keeps the conversation · A2: the conversation is forked or lost | definitive: the session ids and a code word recalled across the legs | the SP-004 method, on Hermes | 1 hour | confirmed | One session, one id through every leg, by id or by title; two processes at once are both kept but do not see each other → §3 Step 3: `attach` by session id on both runtimes; the one-process rule stands |

**Approved-by**: Krzysztof Marecki — "start spike 1" · "now spike 2" · "now spike 3" · "for spike 4 work should be unde a new spec-kit research workflow" — 2026-12-09. SP-001 to SP-008 are the list approved then; SP-009 was added on 2026-12-09 with the usage-limit ruling (DD-013); SP-010 on 2026-12-10 is the part of SP-004 that could not run.

<!-- A later cycle appends `## Cycle N — [date]` with its own Gaps, Spikes (numbers continue) and Approved-by.
     Earlier spikes the refinement touches: set Status to `invalidated` and name the spike that re-runs it
     (→ SP-###) or `dropped` in the last cell; the others stay as they are. "No new spikes" is a valid plan. -->
