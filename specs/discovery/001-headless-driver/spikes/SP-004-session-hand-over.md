# SP-004 — Session hand-over between headless and interactive (2026-12-10)

**Result**: partial · **Confidence**: almost certain for Claude Code — every leg was run and the session's own memory proved continuity; Hermes not run (both local model servers refused connections)

## Question
Can one session be started headless, resumed headless, opened interactively (`speckit attach`) and returned to headless, on both runtimes? `design.md` §3 Step 3 and Appendix A.5 depend on it.
Hypothesis: yes, by session id, from the worktree. Alternatives: a headless resume forks a new session (SP-001 saw `hermes --resume <id> -z` record a new id); an interactive resume cannot open a session that was created headless.

## Set-up
The SP-001 throwaway repository and its worktree, in the session scratch directory. Claude Code 2.1.340, model `claude-haiku-5-5`, the user's subscription login. Continuity was proved by memory, not by ids alone: a code word given in leg 1, a second one given in the interactive leg, both asked for in the last leg. The interactive leg drove the real terminal UI through a pseudo-terminal.
One change outside the scratch directory: answering the trust dialog wrote `hasTrustDialogAccepted` for the scratch repository's path into `~/.claude.json`. Session transcripts of these runs are in `~/.claude/projects/` under the scratch path.

## Results
| Leg (Claude Code, all started in the worktree) | What was measured | Result |
|---|---|---|
| 1 `claude -p` — "the first code word is PELICAN-42" | `session_id` in the JSON result | `468e7c38-…` |
| 2 `claude -p --resume <id>` — "what is the first code word?" | answer; `session_id` | `PELICAN-42`; the same id |
| 3 `claude --resume <id>` interactive (pseudo-terminal) — a second word, then `/exit` | the screen: earlier turns shown, the reply, the exit line | the two headless turns were listed; reply given; exit printed `claude --resume 468e7c38-…` — the same id |
| 4 `claude -p --resume <id>` — "list both code words" | answer; `session_id` | `PELICAN-42, HERON-77`; the same id |
| 5 two `claude -p --resume <id>` turns at the same moment ("reply A" / "reply B") | both results, then a turn asking which replies were given | both turns succeeded with the same id; afterwards the session knew only `B` |
| Hermes — all legs | — | not run: `192.168.50.83:8000` and `192.168.50.220:8000` refused connections |

## Findings
- **The hand-over works on Claude Code**: headless → headless → interactive → headless is one session with one id throughout, and nothing is lost between legs. A headless resume does not fork (there is a separate `--fork-session` flag for that).
- **Two processes on one session lose work silently**: both turns of leg 5 reported success, and one of them is gone from the session. Nothing warns. This is what happens if the owner attaches while the worker is mid-turn, or if two workers are started for one run.
- **A first interactive session in a new directory stops at a trust dialog** whose default answer is "No, exit". Headless turns never show it. The answer is stored for the **repository** (the main checkout's path), so a repository the owner already works in interactively needs nothing, and all its worktrees are covered; a repository only ever used headless would stop the first `attach`.
- The session id is in every headless result (`session_id`), and `claude --session-id <uuid>` exists to choose the id up front (seen in `--help`, not run).

## Consequence
`design.md` §3 Step 3 — one process per session: `attach` and `reply` first make sure the worker is not in a turn; the run record holds a session lock. The trust dialog is noted there. Appendix C and `spikes.md` updated. The design's hand-over itself holds for Claude Code.

## Not covered
- **Hermes** — every leg. The open question from SP-001 stands: whether `hermes --resume <id>` continues the conversation or forks it (a new id was recorded there under `-z`), now to be asked of `hermes chat -q --resume` and the interactive `hermes chat --resume` / `-c <name>`. Planned as SP-010; it needs a local model server.
- `--session-id` chosen by the driver; resuming after the session has been compacted.

## Found on the way
- None beyond the two findings above (the silent loss on a concurrent resume is Claude Code's behaviour, reported here for the owner; it is not something to fix in this repository).
