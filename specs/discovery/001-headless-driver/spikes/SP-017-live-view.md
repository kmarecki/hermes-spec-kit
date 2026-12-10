# SP-017 — Seeing inside a running headless turn (2026-12-10)

**Result**: confirmed · **Confidence**: almost certain — timed observations of both runtimes' own records during a turn

## Question
The owner must always be able to see what a headless session is doing while it runs (DD-043). Can each runtime's turn be watched live, **read-only** — without a second process on the session, which loses or forks turns (SP-004, SP-010)?
Hypothesis: yes, from what each runner writes as it works. Alternatives: a runtime writes nothing visible until the turn ends; only an interactive attach shows it.

## Set-up
The SP-001 worktree; a turn that makes three tool calls, each a script that sleeps eight seconds. Claude Code 2.1.341 (`claude -p --output-format stream-json --verbose`, Haiku); Hermes Agent 0.20.5 (`hermes chat -Q -q`, `spark3`). Every half second an outside process read the runner's standard output so far and the runner's own session record — Claude Code's transcript file under `~/.claude/projects/`, Hermes's `sessions` / `messages` tables in `~/.hermes/state.db`, opened read-only.

## Results
| Runtime | Standard output during the turn | The session record during the turn |
|---|---|---|
| Claude Code | each tool call appeared as it was made — at 2.5 s, 11.5 s, 20.6 s | the transcript grew with each call (every message written twice, as SP-005 found) |
| Hermes | **only the `session_id:` line** until the turn ended (`-Q`) | each tool result appeared as it landed — at 13.5 s, 22.5 s, 31.6 s |

## Findings
- **Both runtimes can be watched live and read-only**: Claude Code through the `stream-json` output the worker already captures; Hermes through its session record, since its quiet mode prints nothing until the end.
- Neither needs, or may use, an interactive attach for watching: attaching opens a second process on the session.
- What the view can show per event: the assistant's text, each tool call with its arguments, each tool result, the model — enough to follow a turn as it happens.

## Consequence
`design.md` §3 Step 4: `speckit watch <run>` (and `logs -f`) shows the current turn live from those two sources, read-only, at any time; SC-20 and DAC-18. Appendix C and `spikes.md` updated.

## Not covered
- A very long turn (the view's cost over hours).

## Addendum — round 14 (F123)
The first run counted only tool **results**, which would leave a long Hermes command invisible until it finished. Re-measured: a turn running a 20-second command — Hermes wrote the assistant's tool call (with the command) to `state.db` at 6.9 s, the command started at 7.4 s (process table) and ended about 27 s. So the call is visible **before** the command runs, and a long command can be followed while it runs. The design also reads the running command from the turn's scope, which needs neither runtime.

## Found on the way
- **Claude Code updated itself during this discovery** (2.1.340 → 2.1.341, during SP-004's interactive leg) although `~/.claude.json` says `"autoUpdates": false` — an undocumented key that native installs ignore (public reports; the documented switch is `DISABLE_AUTOUPDATER`). SP-001 to SP-003 ran on 2.1.340, the later spikes on 2.1.341. This is what DD-041 (vetted versions, no automatic update) addresses.
