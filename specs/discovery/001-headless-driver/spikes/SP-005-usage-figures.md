# SP-005 — Model and token figures from each runner (2026-12-10)

**Result**: confirmed · **Confidence**: almost certain for headless turns on both runtimes and for interactive Claude Code (figures read and cross-checked); likely for interactive Hermes (its turn is inside the session totals that were read, not measured on its own)

## Question
Does each runner state the model and the tokens in and out — for a headless turn, and for an interactive session after the user leaves? The usage log of `design.md` §3 Step 2 (DD-011) depends on it.
Hypothesis: Claude Code yes for both. Alternatives: Hermes states them only through `--usage-file`; Hermes keeps no usage record for interactive sessions.

## Set-up
The sessions left by SP-004 and SP-010 (headless and interactive legs on one session each), plus one more headless Hermes turn. Claude Code 2.1.340 (`claude-haiku-5-5`); Hermes Agent 0.20.5 on `spark3` (`deepseek-v4.1-flash`). Everything was read, nothing changed: the JSON results of the headless Claude turns, the session transcript under `~/.claude/projects/`, and the `sessions` table of `~/.hermes/state.db` opened read-only.

## Results
| Source | What it holds | Checked how |
|---|---|---|
| Claude headless result — `usage` | this turn only: input, output, cache-read and cache-creation tokens | six turns: 100, 65, 15, 3, 3, 3 output tokens |
| Claude headless result — `modelUsage` | per model, **cumulative for the whole session**, including the interactive leg: input, output, thinking, cache tokens | 100 → 165 → 187 (= 165 + 7 interactive + 15) → 190 → 193 |
| Claude headless result — other | `duration_ms`, `duration_api_ms`, `num_turns`, `session_id` | present in every result |
| Claude session transcript (`<session>.jsonl`) | every assistant message with its model and usage, and `entrypoint`: `sdk-cli` headless, `cli` interactive | the interactive turn is there: 1 message, 7 output tokens |
| Claude transcript — a trap | a message appears on several lines with the same usage | summed raw: 361 output tokens; by message id: 196 |
| Hermes `-Q` output | `session_id:` and the reply only — no figures | — |
| Hermes `--usage-file` | a usage report, **oneshot (`-z`) only** | `--help`; `-z` is not used (SP-003) |
| Hermes session record (`state.db`, table `sessions`) | per session, cumulative: `model`, `input_tokens`, `output_tokens`, `cache_read_tokens`, `reasoning_tokens`, `api_call_count`, `started_at`, `ended_at` | before and after one turn ("count to 20"): input +309, output +41, calls +1 |
| Hermes messages | `token_count` per message | empty in every row |

## Findings
- **Claude Code gives a headless turn's figures directly** (`usage`), and the model in `modelUsage`. `modelUsage` must not be logged as the turn — it is the session's running total.
- **An interactive Claude session is in the transcript**, marked `entrypoint: cli`; the driver sums it by message id after the user leaves. The same number is the step in `modelUsage` at the next headless turn.
- **Hermes gives session totals, not turn figures.** A turn's tokens are the totals after minus the totals before, read from `state.db` (read-only) or `hermes sessions export`. This is exact only with one process per session — the rule SP-004 already set. The interactive leg is inside the same totals.
- **Cache tokens dominate**: a three-token reply read 50 000 cached input tokens. The log needs cache-read (and for Claude cache-creation) next to input and output, or it misleads.
- Run time: Claude reports `duration_ms`; for Hermes, and for interactive sessions on both, the driver measures it itself, as the design says.
- One Hermes session has one `model` field; a session that changes model mid-way would be logged under one name.

## Consequence
`design.md` §3 Step 2 (the usage log): the sources per runtime are named, cache tokens are added to the entry, and Hermes figures are deltas of the session totals. No change to the design's shape.

## Not covered
- A Hermes session whose model changes; figures after Hermes compresses a session; Claude sub-agent usage (`subagent_stats` exists in the result and was not exercised).
- The Hermes interactive turn measured on its own.

## Found on the way
- None.
