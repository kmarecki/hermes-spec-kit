# Headless Multi-Model Orchestration Driver — Design (V1 + V2/V3 Roadmap)

> **Status:** PROPOSED (2026-12-09) — architectural design for a thin headless orchestration driver over `speckit/`, managing parallel **Claude Code** and **Hermes Agent** sessions across multiple projects/features on a single machine. V1 is specified in full without code implementation details; V2 and V3 are summarized as the roadmap.

---

## 1. Purpose, Goals & Non-Goals

### Goals (V1)
1. **Eliminate the "human as message bus" bottleneck**: Automatically drive the deterministic back half of `spec-kit` (`pre-review → implement → sync/checks → cross-model final review → fix batch → CI → close draft`) while keeping collaborative discovery (`specify`, `clarify`, `[DEMO]`) interactive.
2. **True multi-model orchestration**: Assign different runners (`claude`, `hermes`) and models per role, per project, per feature, and down to individual tasks — enforcing fresh-context and cross-model review separation by construction rather than by convention.
3. **Safe single-machine parallelism (3–4 concurrent runs)**: Isolate concurrent features in the same repository via Git worktrees while preventing port collisions, CPU/RAM exhaustion, and quota drain through OS-level locks and shared global limits.
4. **One global configuration shared by Claude and Hermes**: All machine-level limits, concurrency caps, resource locks, adapters, and fallback defaults live in a single user-level `spec-kit` config shared across both runtimes.
5. **Preserve all `spec-kit` guarantees**: Keep existing artifacts, `mvp | standard | regulated` profiles, fail-closed ISO/IEC 27001 gates (including `change-record.md` with its `## Facts` block and optional `compliance: baseline | none`), and repository safety hooks intact.

### Explicit Non-Goals (V1)
- No central background daemon or database (independent worker processes + atomic state files eliminate single points of failure).
- No headless automation of `specify` or `clarify`. `plan` runs headless by default and interactively when the owner asks for it (§4.3).
- No desktop GUI or web dashboard (terminal `ps --watch` + live logs + notifications suffice for 3–4 concurrent runs).
- No automatic cross-feature dependency DAG scheduling (deferred to V3).

### V1 Scope — Decided 2026-12-09 (overrides the sections below where they differ)
**Build, not adopt.** The driver is built in this repository as a thin loop over `speckit/` (about 800–1,000 lines of Python). Stably Orca and VirtusLab Orca were compared (Appendix B); neither has the gates, the evidence or the recorded approvals, and both add a second unstable upstream on top of the Claude Code and Hermes CLIs.

**The rule that keeps it thin: the server decides, the driver executes.** The driver asks `speckit/` for the next action, runs it (a mechanical step, or one headless model turn), checks that the files changed, and repeats. It holds no stage order of its own, so a new kind of work — refactoring, test cleanup, infrastructure — is a new route in the skills and the server, with no driver change.

| In V1 | Moved to V2 |
|---|---|
| The run loop over `get_next_actions`, with the no-progress check | The global config file (`~/.config/speckit/config.yaml`) |
| Two runner adapters: `claude`, `hermes` (start, resume, attach) | Global build slots (`max_heavy_builds`) and the LLM session cap |
| Role → runner/model from the project file, with built-in defaults | Cost caps |
| `run` (`--worktree`, `--bg`, `--resume`, `--plan interactive`), `reply`, `attach`, `stop`, `clean`, `logs` | Fallback runners and automatic failover |
| `ps` and `ps --watch` — the live monitor | Per-task model routing (the V1 unit is the role, per project or per run) |
| Desktop notification (`notify-send`) | |
| Named resource locks: `speckit lock <name> -- <cmd>` | |
| `review_separation`, checked by the close gate | |
| The hook installer: `speckit hooks install` — one guard script, the Claude Code and Hermes adapters, the git hook, per repository | |

Without the global file, V1 keeps its few machine settings (runner paths, the notification command) as built-in defaults that environment variables override. Per-stage timeouts stay in V1 as a fixed default, so a hung turn ends as `WAITING_HUMAN`.

---

## 2. Unified Configuration Architecture (Shared Between Claude & Hermes)

All `spec-kit` components — the headless driver, the MCP server, Claude Code skills, and Hermes Agent skills — read from **one shared configuration hierarchy** so settings are never duplicated between `~/.claude` and `~/.hermes`.

### 2.1 Four-Tier Precedence Model
Settings resolve from most specific to most general:

1. **Per-task / CLI run override** *(highest priority)* — individual task annotation in `tasks.md` (routing a specific complex, architectural, or security-sensitive task to a chosen runner/model) or explicit CLI flags on `speckit run`.
2. **Per-feature override** — optional routing or budget overrides declared in the feature's `spec.md` / `tasks.md` header.
3. **Per-project defaults** — declared in the repository's `specs/git-conventions.md` and `specs/merge-checklist.md` (project rigor, lanes, checks, resource locks, and **project-default model split**).
4. **Global `spec-kit` config** *(lowest priority, machine-wide)* — stored once in a standard user config location (`~/.config/speckit/config.yaml`), governing machine resources, shared concurrency caps, registered CLI backends, notification channels, and fallback role defaults.

### 2.2 Ownership Matrix

| Scope | Owned Settings |
|---|---|
| **Global (machine-wide, shared by Claude & Hermes)** | Global build/Docker concurrency limits (**Hazard 2**), global concurrent LLM session cap, named machine resource pools (e.g., `aspire-stack`, `docker-sql`), registered runner definitions (`claude`, `hermes` paths, hook policies, read-only tool profiles), notification backends (`notify-send`, `hermes send`), global fallback role-to-model routing, default timeouts and cost ceilings. |
| **Project (repository-level)** | Rigor profile (`mvp \| standard \| regulated`), compliance setting (`baseline \| none`), git/CI/delivery topology, path-scoped lanes and project `checks:`, resource lock requirements per lane/step (e.g., `[SEAM]` probes or E2E require `aspire-stack`), **project-default role-to-model split** (**Hazard 3**), and project cost/turn budgets. |
| **Feature & Individual Task** | Optional model/runner override for the whole feature or for a **single task** (e.g., routine UI wiring on a fast model, complex concurrency or authorization task on a flagship reasoning model). |

### 2.3 Fail-Closed Governance Rule
Under `rigor: regulated`, no project, feature, or task override may silently violate the project's review separation (§2.4) or disable repository safety hooks. Any attempted weakening fails closed before launching a worker.

### 2.4 Review Separation — a Project Setting
How different the final reviewer must be from the implementer is a project key, `review_separation`, in `specs/git-conventions.md` (its home is `references/rigor.md`, next to `final_review`):

| Value | The reviewer must differ from every implementer in | Example that passes |
|---|---|---|
| `session` | context only — a fresh session of the same model | Opus implements, a fresh Opus session reviews |
| `model` | model id — the same family is allowed | Opus implements, Sonnet reviews |
| `family` | model family / provider | Claude implements, GPT reviews |
| `agent` | runner | Claude Code implements, Hermes reviews |

- **Defaults**: `mvp` and `standard` → `session`; `regulated` → `model`. The owner may set any value; under `regulated` a value below `model` needs a recorded ruling, like any other lowered regulated key.
- **Where the implementer is recorded**: in the feature's artifacts, not in commit trailers — features merge by squash, and a squash drops the trailers of the commits it folds. The existing `**Implemented-by**:` line in the `tasks.md` header (and the `history.md` implement entries) gains the model: `claude/opus-5.5, hermes/gpt-5`. The driver writes it after every implement or fix turn; a manual run writes it as today. The reviewer is already named in the round header (`review:<agent> · model: <model>`).
- **Where it is enforced**: in the close gate (`_gate_problems`), which compares the two records by the configured value. The driver checks the same rule before launching a reviewer, so a mismatch stops early — but the gate is the authority, and a manual run meets the same check.

---

## 3. Daily User Experience & CLI Command Surface (V1)

Assume 4 parallel streams on one workstation: two features in the same repository (e.g., `oesgpoint` `463` and `464`), a `hermes-spec-kit` feature, and a separate MVP repository.

### Step 1 — Launch Each Feature in Isolation (`speckit run`)
After interactive `specify` (and `clarify` if needed):

```text
# Same repo (oesgpoint) — each gets its own Git worktree, zero branch collisions
speckit run 463-task-overview --worktree --bg
speckit run 464-board-view    --worktree --bg

# Separate repos — run directly in their own folders
speckit run 003-stripe-mvp    --repo ~/projects/side-mvp --bg
speckit run 012-runner-v1     --repo ~/projects/hermes-spec-kit --bg
```

- Each invocation spawns an independent detached worker process (so a crash in one never kills the other three) and writes atomic state updates to `~/.local/state/speckit/runs/<id>.json`.
- Optional CLI flags support per-run model overrides, custom spend limits, foreground execution, and `--resume`.

### Step 2 — Watch All Runs in One Terminal (`speckit ps --watch`)

```text
RUN                  PROJECT    STAGE          RUNNER          STATUS                  TIME   COST
463-task-overview    oesgpoint  final_review   hermes/gpt-5    RUNNING                 11m    $1.42
464-board-view       oesgpoint  implement      claude/opus     WAITING_HUMAN (2 Qs)    18m    $2.10
003-stripe-mvp       side-mvp   ci_wait        ci:1241         RUNNING                  4m    $0.38
012-runner-v1        spec-kit   close          —               DONE (PR #42)           22m    $0.95
```

- Whenever any run enters `WAITING_HUMAN`, `DONE`, or `FAILED`, the worker fires a desktop notification (`notify-send`) and/or an optional `hermes send` message (Slack/WhatsApp), eliminating manual terminal polling.

### Step 3 — Unblock Only the Run That Needs You
While the other 3 runs keep working uninterrupted:
- **Fast answers (`speckit reply <run>`)** — handles ~90% of pauses (owner decisions, `AWAITING-OWNER`, bulk confirmation of assumptions, deferring non-blockers):
  - Displays the pending numbered questions with `(Recommended)` highlighted.
  - Records the user's exact quoted words into `decisions.md` (or `review-final.md` / `acceptance.md`) inside that feature's worktree, then **automatically resumes** the background worker from its saved CLI session.
- **Deep interactive dive (`speckit attach <run>`)** — handles ~10% of pauses (`[DEMO]` walkthroughs, unexpected legacy seam behavior, design pivots):
  - Drops the terminal directly into the feature's worktree inside interactive `claude --resume <uuid>` or `hermes chat -c <name>`.
  - After exiting interactive chat, `speckit run <run> --resume --bg` returns control to the headless driver for the deterministic tail.

### Step 4 — Inspect, Stop & Reclaim
- **`speckit logs <run> [-f]`**: Streams concise stage ticks and agent output from the run's dedicated log file.
- **`speckit stop <run>`**: Gracefully terminates the worker and its child CLI process group while preserving resumable state.
- **`speckit clean <run>`**: Removes the feature's Git worktree and archives its run record after PR merge.

---

## 4. Workflow Execution Model & Stage Lifecycle

### 4.1 Deterministic Driver vs. Creative Agent
The driver executes **all mechanical steps directly** (zero LLM tokens), invoking Claude or Hermes strictly for creative reasoning, coding, and review:

| Stage | Executed By | Session Policy | Key Behavior |
|---|---|---|---|
| **0. Workspace Setup** | Driver (deterministic) | — | Creates/verifies Git worktree and runs any project post-worktree setup hook. |
| **1. Plan & Tasks** *(if absent)* | Configured Planner runner | New session | Produces `plan.md` / `tasks.md` (respecting S/M chaining). Headless by default at every rigor: reversible choices become assumptions, and the run pauses only on a hard-to-reverse decision. Interactive when asked (§4.3). |
| **2. Pre-Implement Review** *(when triggered)* | Configured Pre-Reviewer runner (**read-only**, §7.1) | **Fresh session** (never reused) | Runs Devil's Advocate & codebase fit; pauses only if blocking scope/security rulings are needed. |
| **3. Implementation Slices** | Configured Implementer runner *(or per-task override)* | **Persistent feature session** (reused across phases; per-task overrides use a scoped session) | Executes `[SEAM]` probes first (acquiring named resource lock if needed), then slices/tasks. Pauses at `[DEMO]` when `demo_walk: human` (or runs E2E automatically when `demo_walk: e2e`). Commits per phase per rigor rules. |
| **4. Mechanical Tail** | Driver (deterministic, **0 tokens**) | — | Executes `sync_before_review` (merge/rebase base branch), `regen` (derived contracts/clients), path-scoped local lane checks, project `checks:`, and `diff_scan`. Acquires a global build slot. |
| **5. Final Review & Convergence Loop** | Configured Final Reviewer + optional Devil's Advocate (**read-only**) | **Fresh session every round** (enforced different runner/model where configured) | Runs Round 1 review. Non-blocking findings default to `defer`. If blocking (`CRITICAL`/`HIGH`), invokes **one batched Fix turn** on the Implementer runner, re-runs mechanical tail, then runs Round 2 delta review. Hard-capped at `review_max_rounds`; escalates to `WAITING_HUMAN` if a blocker survives the cap. |
| **6. Acceptance & CI Oracle** | Driver (deterministic, **0 tokens**) | — | Pushes branch, triggers/polls configured CI pipeline (`ci_status` / `pr_checks`) or runs E2E under resource lock, records `ci:<id>` and acceptance matrix. |
| **7. Close Preparation** | Driver + Close runner | Scoped session | Verifies the close gate passes, drafts `close.md` and `change-record.md` (with `## Facts` and `ci:<id>`), and pauses once on `WAITING_HUMAN` for the single close approval list (ADRs, doc patches, PR creation). |

### 4.2 Run State Machine
Every run moves through explicit persisted states:
- **`STARTING`** → initializing worktree and validating config/gates.
- **`RUNNING`** → executing a driver step or headless agent turn.
- **`QUEUED (<resource>)`** → waiting cleanly for a named local resource lock or global build slot.
- **`WAITING_HUMAN`** → paused at zero token cost awaiting `speckit reply` or `speckit attach`.
- **`DONE`** → feature closed and PR ready (or merged).
- **`FAILED`** → unrecoverable error (exhausted retries, spend cap exceeded, broken build past fix cap); preserves logs and worktree for inspection or `--resume`.
- **`STOPPED` / `CRASHED`** → user-halted or dead PID detected on `speckit ps`; safely resumable from the last committed checkpoint.

### 4.3 Plan: Headless by Default, Interactive When Needed
- **Headless (default)**: the planner writes `plan.md` and `tasks.md` in one turn. A hard-to-reverse choice (schema, public contract, security boundary, a new dependency) pauses the run as `WAITING_HUMAN` with the options in `decisions.md`.
- **Interactive on request**: `speckit run <feature> --plan interactive` opens the planner session in the terminal (the same as `speckit attach`); when the owner leaves it, the driver continues headless from the tasks. The owner may also plan in an ordinary session first — the driver skips the stage when `plan.md` and `tasks.md` exist.
- **Interactive on a pause**: a paused plan is answered with `speckit reply`, or opened with `speckit attach` when the decision needs a conversation.
- A project may make interactive the default with `plan_mode: interactive` in `specs/git-conventions.md`.

---

## 5. Human-in-the-Loop (HITL) Protocol

Because headless sessions run with no interactive stdin, human interaction follows a strict **Yield → Persist → Resume** contract:

1. **Minimized Interruptions**: Headless stage prompts enforce `spec-kit`'s assumption policy — reversible/logistical choices become assumptions (`Confirm at: demo | final-review`) so execution continues. Only genuine blockers (hard-to-reverse product/schema/security choices, `NEW — invented` scope, `[DEMO]`, `AWAITING-OWNER`, `review_max_rounds` cap, or unrecoverable environment/auth errors) pause the run.
2. **Yield Through the Existing Artifacts**: When an agent hits a blocker, it writes the question where spec-kit already keeps it — an `AWAITING-OWNER` row in `decisions.md` (numbered options, the recommended one marked) or an `AWAITING-OWNER` verdict in `review-final.md` — and exits. The driver reads the pause from those files and from `get_next_actions`. No new file, and no new server tool: the MCP server stays stateless.
3. **No-Progress Safety Net**: Exit code `0` alone is never trusted. After every agent exit, the driver compares before/after repository and `spec-kit` state. If an agent exited cleanly without advancing tasks, commits, review rounds, or leaving a question in the artifacts, the driver halts into `WAITING_HUMAN` and surfaces the agent's final output rather than blindly looping or advancing.
4. **SSOT-First Persistence**: `speckit reply` writes the user's **exact quoted words** directly into `decisions.md`, `review-final.md`, or `acceptance.md` *before* resuming the agent. This guarantees:
   - **Audit integrity**: human rulings and approvals are captured verbatim by the driver, never paraphrased by an LLM.
   - **Who and when**: every recorded reply carries the person (the git user for `speckit reply`) and the time. A shorthand reply (`1A, 2 defer`) is stored as the raw words plus the full text of each chosen option. Under `regulated` both are required — a bare option letter is a placeholder approval and the close gate rejects it; under `mvp` and `standard` the raw reply is enough.
   - **Session-loss resilience**: if a CLI session expired, hit context limits, or switched models, a fresh session reads the persisted ruling seamlessly from disk.

---

## 6. Solving the 4 Single-Machine Parallel Hazards

### Hazard 1: Shared Local Ports & Services (e.g., Aspire, SQL Server, Keycloak, Playwright)
Two worktrees of the same repository (e.g., `oesgpoint` `463` and `464`) cannot both boot Aspire on `localhost:15188` / `4201` / SQL `1433` simultaneously.
- **Solution — Named OS-level exclusive locks** (`~/.local/state/speckit/locks/<resource>.lock`):
  - Editing code, running unit tests (Vitest/jsdom, `Bff.UnitTests`), static linting, diff scans, and `final_review` acquire **no lock** → all 4 runs execute 100% in parallel.
  - Any lane, probe, `[DEMO]`, or E2E step tagged with a shared resource in `merge-checklist.md` (e.g., `lock: aspire-stack`) acquires that lock only for the duration of that step; the OS automatically releases the lock if a worker dies.
  - Contending runs cleanly show `QUEUED (aspire-stack)` in `speckit ps` and proceed in FIFO order with zero port collisions.

### Hazard 2: CPU, RAM & Container Saturation Across All Projects (Global, Shared Between Claude & Hermes)
Four simultaneous full builds, Testcontainers SQL instances, or bundler runs can OOM a workstation.
- **Solution — Machine-wide global concurrency pools** in `~/.config/speckit/config.yaml`, shared across **both Claude and Hermes** runs and across all repositories:
  - **Global heavy-build slots** (e.g., `max_heavy_builds: 2`): caps simultaneous compilation, full test suites, and Docker/Testcontainers runs via shared slot locks.
  - **Global active-LLM session cap** (e.g., `max_concurrent_llm_sessions: 4`): caps concurrent agent invocations machine-wide.
- **Result**: All 4 agents think and edit concurrently (network I/O bound) while heavy local builds queue smoothly behind the global cap.

#### Scope of Hazards 1 and 2: driver-run steps by default, agent-run steps by opt-in
The driver sees only the steps it runs itself (the mechanical tail, CI, E2E under stage 6). Seam probes, the `[DEMO]` walk, builds and unit tests inside an implement turn are the agent's own shell calls, which the driver cannot see.
- **Default (V1)**: locks and slots cover driver-run steps only. Two implement turns that both boot the shared stack can still collide; the agent reports the failed step and the run yields.
- **Optional — wrapper commands**: `speckit lock <resource> -- <cmd>` and `speckit slot -- <cmd>` take the same locks from inside an agent turn. A project opts in by writing them into its `lanes` / `checks` / probe commands.
- **Optional — enforcement**: a project may add a pre-tool hook (Claude Code `PreToolUse`, the Hermes equivalent) that refuses a listed heavy command run without the wrapper. Off unless the project configures it.

### Hazard 3: Provider Rate Limits, Spend Control & Granular Model Splitting
Multiple concurrent sessions hitting one provider trigger 429s and risk silent quota drain.
- **Per-project default + per-feature and per-task individual overrides**:
  - Every project declares its default role-to-model split (e.g., `oesgpoint` defaults `implement` to Claude Opus and `final_review` to Hermes/GPT-5; an MVP repo defaults `implement` to Claude Sonnet and `final_review` to a fast fresh model).
  - Any **individual task** in `tasks.md` (or run CLI flag) can override its runner, model, and reasoning effort — routing hard architectural or security tasks to flagship reasoning models while keeping routine tasks fast and inexpensive.
- **Resilience & Spend Guardrails**:
  - Cross-provider role splitting spreads load across provider quotas naturally.
  - Transient provider failures (429 / 529 / network drops) trigger exponential backoff and optional fallback runner/model.
  - A project file may name concrete runners and models. When the named runner is not installed on this machine, the run uses the global default for that role and says so at start — unless that would break `review_separation`, which stops the run.
  - Per-stage wall-clock timeouts, turn caps, and per-run cost caps pause cleanly into `WAITING_HUMAN` rather than silently exhausting quota.

### Hazard 4: Crashed Workers, Orphans & Worktree Hygiene
- Each `~/.local/state/speckit/runs/<id>.json` records its OS PID, worktree path, branch, active stage, and CLI session IDs.
- `speckit ps` verifies PID liveness on every view so sleep-interrupted or crashed workers appear immediately as `CRASHED (resumable)`.
- Because stages advance only on committed/verified state, `--resume` skips all finished stages and picks up cleanly at the interrupted step.
- `speckit clean` tears down merged worktrees and prunes stale lock/state records.

### Hazard 5: Shared Numbers and Shared Files Across Worktrees — Accepted Risk (V1)
Each worktree allocates ids from its own checkout (`next_id` scans the local ADR and epics directories), and every close patches the same project files (the ADR index, the epic's `features.md`, AGENTS.md, the module design docs). Two features closed in parallel can take the same ADR number and edit the same lines.
- **Decision (owner, 2026-12-09)**: accepted for V1. The first feature merged to the base branch wins; the second resolves the merge conflicts when it syncs. No machine-wide allocation lock in V1. Spec numbers come from the tracker and do not collide.
- **Guard**: two ADR files with one number but different names merge without a git conflict, so `lint_artifacts` reports "ADR files share a number" as an error on every open feature, and `project_status` hints at it. The check runs in the mechanical tail after the sync and at the close gate.
- **Renumbering** the later ADR includes every place that cites it: the ADR index, `close.md`, `change-record.md`, `plan.md`.
- **Sync is merge-only**: the driver never rebases — the freeze base, the RED evidence and the gate stamp name commit hashes. A conflict yields to a human.

---

## 7. Security, Permissions & Safety in Headless Mode

1. **Role-Based Least Privilege**:
   - **Reviewer & Devil's Advocate runners** are **read-only by verification**: after every review turn the driver checks the working tree, and a change outside `review-final.md` and the feature's `evidence/` rejects the round and restores the tree. One check for both runtimes, in place of a tool allowlist per runtime (a shell cannot be made read-only by a list).
   - **Implementer & Fixer runners** run with scoped edit/build/test permissions and explicit **hard-deny boundaries** (no writes to protected environments like `prod`, no force-push, no destructive git resets).
2. **Hook Parity Across Claude and Hermes — Installed Per Repository**:
   - The driver never invokes flags that bypass repository safety hooks.
   - **One guard script in the repository** (`specs/hooks/guard.py`) reads the protected paths and forbidden commands from `specs/git-conventions.md`. Both runtimes call the same script, so the rules cannot drift apart.
   - **Two committed adapters**: a `PreToolUse` entry in `<repo>/.claude/settings.json`, and a plugin in `<repo>/.hermes/plugins/spec-kit-guard/` that registers a `pre_tool_call` hook. Nothing is written to `~/.claude` or `~/.hermes`.
   - **A git hook as the base layer** (`core.hooksPath` pointing into the repository): it refuses a commit of protected data whichever agent or person made it.
   - **Installed by spec-kit**: the constitution skill offers it when the project declares protected paths; `speckit hooks install` does the same later.
   - **Preflight**: the driver refuses to launch a runtime whose adapter is missing from a repository that declares guards.
   - **Hermes caveat**: Hermes loads project plugins only with `HERMES_ENABLE_PROJECT_PLUGINS=1` (off by default — a project plugin is code from the repository). The driver sets it for every headless run. An interactive Hermes session needs it set by the user (a shell alias or `direnv`); until then the git hook is the only guard there. *To verify before building: the project-plugin hook was read in the Hermes source, not yet run end to end.*
3. **Permission Escalation = Yield, Never Hang**:
   - If an agent encounters a denied tool or requires an out-of-policy action (e.g., adding a dependency or running an admin command), it yields into `WAITING_HUMAN` rather than hanging on an invisible permission dialog.

---

## 8. V1 Acceptance Criteria

V1 is considered complete when all eight behaviors are demonstrated end-to-end:
1. **Parallel isolation**: Two features in the same repository plus one feature in a second repository run concurrently via `speckit run --bg` with zero branch/file collisions and accurate live status in `speckit ps --watch`.
2. **Global & named locking**: Two runs requesting a shared local stack (`aspire-stack`) serialize cleanly (`QUEUED (aspire-stack)` → `RUNNING`), and the global `max_heavy_builds` cap is respected across both Claude and Hermes runs.
3. **Per-project default + per-task model routing**: A single feature executes individual tasks on different models via task-level overrides and runs `final_review` in a fresh read-only session that satisfies the project's `review_separation`, reflected accurately in the `tasks.md` `**Implemented-by**:` line and the `review-final.md` round header; a reviewer that does not satisfy it is refused by the close gate.
4. **HITL round-trip**: A headless pause triggers a notification; `speckit reply` writes exact quoted rulings into SSOT and auto-resumes to completion; `speckit attach` opens the live session in the worktree and hands back cleanly to `--resume`.
5. **Crash & no-progress recovery**: Terminating a worker mid-run surfaces as `CRASHED` in `speckit ps` and resumes without repeating completed stages; an agent exiting `0` with an inline unanswered question is caught as `WAITING_HUMAN`.
6. **Same gate, measured saving**: a headless close passes the same `close_feature` gate and `lint_artifacts` as a manual close of a comparable feature, and the run reports tokens and wall-clock time against that manual baseline.
7. **Fail-closed separation**: under `regulated`, a run whose reviewer does not satisfy `review_separation` is refused before the reviewer starts, and the close gate refuses the same feature when it is closed by hand.
8. **Guards on both runtimes**: in a repository that declares protected paths, a write to one is refused under Claude Code and under Hermes, and a run is refused when an adapter is missing.

---

## 9. Roadmap Summary: V2 & V3

### V2 — Hardened Unattended & Async Operations
Evolves the local V1 workstation CLI into an unattended, remote-friendly workflow runner:
- **Moved from V1 (2026-12-09)**: the global config file shared by both runtimes, global build slots and the LLM session cap, cost caps, fallback runners, per-task model routing.
- **Two-Way Async Notifications (Hermes Gateway)**: Push structured `WAITING_HUMAN` prompts to Slack, WhatsApp, or Telegram via Hermes and accept direct replies (e.g., `"464: 1A, 2 defer"`) that persist rulings to SSOT and automatically resume the run away from the desk.
- **Draft PR Review & Approval Bridge**: Open a Draft PR before final review, post `AWAITING-OWNER` questions and review findings as PR comments, and ingest human PR comments and approvals (`**Approved-by**: <name> — pr:<id>`) directly into `spec-kit` gates.
- **Managed Local-Stack Lifecycle**: Extend named resource locks (such as `aspire-stack`) with optional `start`, `healthcheck`, and `teardown` commands so the driver boots the shared stack on demand for queued probes or Playwright runs and shuts it down once the queue drains.
- **Quota-Aware Scheduling & Automatic Failover**: Track rolling provider usage windows across concurrent runs; automatically pace, pause, or fail over to a secondary provider/model under sustained throttling.
- **Unified Telemetry & Artifact Harvesting**: Per-feature and per-project cost, duration, and defect-yield rollups, plus automated archiving of Playwright traces and mutation-test reports outside git.

### V3 — Multi-Feature Epic Fleet & Ephemeral Environments
Scales from 3–4 manually launched features on one workstation to autonomous multi-feature epic delivery:
- **Epic DAG Orchestrator**: Reads `specs/epics/NNN/features.md` dependency graphs and dispatches independent epic rows in parallel automatically, holding dependent rows until upstream PRs merge and triggering automatic base-branch sync plus conflict escalation when shared files collide.
- **Ephemeral / Isolated Stack Environments**: Replaces single-machine shared-port locks with isolated per-worktree containerized stacks or cloud PR preview environments, enabling true parallel E2E walks and seam probes with zero queueing.
- **Pooled Credential & Multi-Account Scheduling**: Rotates cleanly across multiple provider accounts or enterprise endpoints when operating larger parallel agent fleets.
- **Optional Visual Control Plane (TUI / Local Web UI)**: Unified live log viewer, visual diff inspection, and one-click `reply`, `approve`, and `attach` controls across all active runs.
- **Build-vs.-Adopt, again for the fleet only**: the V1 driver is built here (decided 2026-12-09, Appendix B). Before building V3's fleet UI and DAG scheduler, evaluate running the driver inside an existing multi-agent environment, so `spec-kit` stays focused on methodology, gates and compliance.

---

## Appendix A — A Typical Feature From the User's Side (V1)

One feature, `463-task-overview`, in `oesgpoint` (`rigor: regulated`, size M, implemented by Claude Code, reviewed by Hermes). Each step says **where the user is typing**:

- **`[bash]`** — an ordinary terminal. `speckit …` commands are the driver proposed in this document.
- **`[Claude Code]`** / **`[Hermes]`** — an interactive chat session of that runtime. The `spec-kit …` phrases are the existing skills.
- **`(no user)`** — the driver or a headless model is working; the user is doing something else.

The times are the user's attention, not wall-clock time.

### A.1 Specify — interactive, as today (10–20 min)

**`[bash]`** — open a chat session in the repository:

```text
cd ~/work/esgpoint/oesgpoint
claude                       # or: hermes chat
```

**`[Claude Code]`** — write the spec with the model:

```text
spec-kit specify 463-task-overview: a page listing the user's open tasks across entities …
```

The model asks its questions, the user answers in the chat, the spec is written and committed. If something is still unclear:

```text
spec-kit clarify 463-task-overview
```

The user leaves the session (`/exit`). Nothing is running.

### A.2 Start the run (1 min)

**`[bash]`**:

```text
speckit run 463-task-overview --worktree --bg
```

The driver prints the run id, the worktree path and the models it will use for each role, then returns the prompt. To plan in a chat first, use this instead:

```text
speckit run 463-task-overview --worktree --plan interactive
```

That opens **`[Claude Code]`** in the worktree with the plan skill loaded; when the user exits the session, the run continues in the background.

### A.3 Watch, or do not (0 min)

**`[bash]`** — optional, in a spare terminal:

```text
speckit ps --watch
speckit logs 463-task-overview -f
```

**`(no user)`** — the driver creates the worktree, starts Claude Code headless for the plan and the tasks, then for each implementation phase; between turns it runs the project checks itself.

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

**`[bash]`** — hand the run back to the driver:

```text
speckit run 463-task-overview --resume --bg
```

With `demo_walk: e2e` this whole step is **`(no user)`**: Playwright walks the slice and the result goes into the evidence.

### A.6 Review and fixes (0 min, unless a blocker survives)

**`(no user)`** — the driver syncs with the base branch (a merge), runs the checks and the diff scan, then starts **Hermes** headless for the final review. Blocking findings go back to Claude Code as one fix batch; Hermes reviews the delta. Findings that do not block are offered as deferred.

Only if a CRITICAL or HIGH finding is still open after the last allowed round does a notification arrive, answered like A.4:

```text
speckit reply 463-task-overview
```

### A.7 CI and the close approval (2–5 min)

**`(no user)`** — the driver pushes the branch, waits for the pipeline, records the acceptance round and drafts `close.md` and `change-record.md`.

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
  4  Open the pull request to dev                              yes / no
>
```

```text
> 1 write, 2 apply, 3 accept, 4 yes — approved, Krzysztof
```

The driver records the approval, the model writes the ADR and the patch, the driver opens the pull request.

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
| Specify (+ clarify) | `[Claude Code]` or `[Hermes]` | 10–20 min |
| Start the run | `[bash]` | 1 min |
| Plan, tasks, implementation | `(no user)` | 0 — or one `reply` per hard decision |
| Demo | `[bash]` → `[Claude Code]` → `[bash]` | 5–15 min; 0 with `demo_walk: e2e` |
| Review and fixes | `(no user)` | 0 — unless a blocker survives the round cap |
| Close approval | `[bash]` | 2–5 min |
| Merge, clean | tracker + `[bash]` | 1 min |

---

## Appendix B — Comparison With Existing Orchestrators (2026-12-09)

From the projects' READMEs; neither was installed or run.

| V1 component | Stably Orca (desktop app) | VirtusLab Orca (CLI, scripted flows) |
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
