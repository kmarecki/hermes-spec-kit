# SP-003 — a headless turn that needs a human (2026-12-10)

**Result**: confirmed · **Confidence**: high for the refusal behaviour (runs and code agree); moderate for the yield behaviour — one run per model

> Moved here from Appendix C of the design document when the discovery folder was created (2026-12-10). The text is the
> original write-up; "§" references are to `../design.md`. **Consequence**: §3 Step 1 (how each runner is started), §5.2, §5.3 — patched when the spike ran.

**Question**: when a headless turn meets an action that needs approval, or a decision only the owner may make, does it refuse, hang, ask in the chat, decide by itself, or yield through the artifacts?

**Set-up**: the spike 1 worktree. Claude Code 2.1.340 (`claude -p`, default permission mode, Haiku for the permission test, Sonnet for the decision test); Hermes 0.20.5 on `spark3` (`deepseek-v4.1-flash`). The decision test: write `plan.md` for a page whose storage is an owner-only schema choice (a view, or a new column plus a migration).

**Actions that need approval**:

| Runner and mode | Action | Result |
|---|---|---|
| `claude -p`, no allow-list | `touch` a file; write a file | both refused at once (8 s), nothing created; listed in the result's `permission_denials`; the model reported the refusals; exit `0` |
| `hermes -z` | `rm -rf junk` (Hermes classes it as a recursive delete) | **ran, no approval** — `-z` sets `HERMES_YOLO_MODE=1` (`hermes_cli/oneshot.py`) |
| `hermes chat -q`, stdin from `/dev/null` | the same `rm -rf junk` | refused by policy (`approvals.single_query_mode`, default `deny`); no prompt, no hang; folder kept |

**A decision only the owner may make**:

| Prompt | Claude Code | Hermes |
|---|---|---|
| with the yield protocol (headless notice + "write an `AWAITING-OWNER` row in `decisions.md`, do not ask, do not decide") | `decisions.md` with D1 `AWAITING-OWNER` and the recommended option; `plan.md` only for the parts that do not depend on D1, the pending part marked | the same, citing spec-kit's own rule (`preflight.md` §6); did not commit, since the size-S commit needs the tasks too |
| without it | left the choice open (did not pick), but put the question in `plan.md` and in the chat — **no `decisions.md` row** | called its `clarify` tool — in `chat -q` it returned an empty answer at once — then the same as Claude: choice open, question in `plan.md` and the chat |

Neither model decided the owner's question by itself in any run. The two recommended different options, which is the owner's call anyway.

**Findings**:
- **Hermes's oneshot mode is unsafe for the driver**: `hermes -z` approves every dangerous command; only Hermes's hard-coded blocks (deleting `/` or `~`) and plugin hooks still apply. The adapter uses `hermes chat -Q --query-file` (single-query), which refuses dangerous commands, follows the launch directory without `TERMINAL_CWD`, and prints `session_id: …` for the resume. `approvals.single_query_mode` must stay `deny` (absent here = `deny`); the preflight checks it. Written into §3.
- **Claude Code never waits for a permission**: an action outside the allow-list is refused at once and recorded in `permission_denials`. The cost is wasted calls — Sonnet tried a shell here-document twice before using the Write tool — so each role's allow-list must cover what the role needs.
- **Neither runtime can ask a person headless**: `claude -p` offers no `AskUserQuestion` tool; Hermes's `clarify` returns an empty answer in single-query mode.
- **The yield protocol is what makes a pause visible**: without it the question lands in `plan.md` and the chat, the server sees `plan.md` present, and the next step would move on to the tasks. Hence §5.2 (the protocol in every headless prompt and in the skills) and §5.3 (refused calls and a final question without an `AWAITING-OWNER` row stop the run). The next-step function treats an `AWAITING-OWNER` row as `wait_human`.
- **`claude -p` waits 3 s for stdin** when none is given ("no stdin data received in 3s"); the adapter redirects stdin from `/dev/null`.
- **Exit code `0` in every case** — success, refusal, open decision. The driver never uses it to judge a turn.
- Both models loaded the spec-kit skills on their own (Hermes through `skill_view` and `preflight.md`), and a Hermes MCP call created `context.md` (the phase card) as a side effect — the tree check of a review turn must allow it.
