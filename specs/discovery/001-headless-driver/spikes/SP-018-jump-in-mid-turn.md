# SP-018 — Jumping into a headless session in the middle of a turn (2026-12-10)

**Result**: confirmed · **Confidence**: high — one interrupted turn per runtime (n = 1 each), the commands' effects and the session records read directly; the interrupted session was resumed headless here, and the interactive resume is taken from SP-004 / SP-010 (F126)

## Question
The owner must be able to jump into a headless session and work inside it (DD-044). Handing a session over between turns works (SP-004, SP-010); two processes on one session at once do not. Can a turn be **interrupted mid-tool-call** and the session then taken over — does it stay consistent, and does the model know what was cut off?
Hypothesis: an interrupt (SIGINT, as Ctrl-C) ends the turn and its running command, the session keeps everything up to the cut, and a resumed session continues from it. Alternatives: the session is left inconsistent (a tool call with no result breaks the resume); the command keeps running after the interrupt.

## Set-up
The SP-001 worktree; a turn of three tool calls, each a script that sleeps ten seconds and appends `step-N-done` to a log. SIGINT to the runner four seconds into step 2; the log read twelve seconds later; the same session then resumed headless and asked, without running anything, which steps completed. Claude Code 2.1.341 (`claude -p --output-format stream-json`, Haiku); Hermes Agent 0.20.5 (`hermes chat -Q -q`, `spark3`).

## Results
| | Claude Code | Hermes |
|---|---|---|
| exit after SIGINT | 0 | 130 |
| step 2's command | stopped — never appended its line | stopped — never appended its line |
| the session record | same id; resumable | the user message, two assistant messages and step 1's tool result recorded |
| the resumed model's account | "Step 1 completed … Step 2 was the one cut off … never ran … Step 3 never started" | "1 verified done, 2 in unknown state, 3 not started … would need a re-run (and it may then execute a second time)" |

## Findings
- **Taking over mid-turn works on both runtimes**: the interrupt ends the turn and the command it was running, the session stays consistent, and a resumed session — interactive, as SP-004 / SP-010 showed, or headless — knows exactly where it was cut off.
- **The risk is in the cut command, not the session**: a command stopped half-way (a migration, a file write, a deploy) may leave partial effects the model cannot see; Hermes said so itself. So the default is to take over at the end of the current turn, and an immediate take-over is the owner's explicit choice.
- Claude Code reads the interrupt as a rejected tool call; Hermes as an unknown outcome. Either way the model does not assume success.

## Consequence
`design.md` §3 Step 3: `speckit attach <run>` takes the session over — at once when the run is between turns or paused; at the end of the current turn by default; immediately with `--now` (SIGINT). While attached, the run is `ATTACHED`: the driver starts no turn; when the owner leaves, the run continues headless (§4.2). DAC-19. Appendix C and `spikes.md` updated.

## Not covered
- An interrupt during a file write or a migration — what partial state looks like is the project's own matter; the design warns and defaults to the end of the turn.

## Found on the way
- None.
